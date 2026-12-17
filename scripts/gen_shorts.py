#!/usr/bin/env python3
"""简答题生成与校验（按《简答题生成调研.md》的方案）。

流程（每个 chapter 取 sections 里最长的独有正文块）：
  1. LLM 生成 3 道简答题，强制输出 {q, a, evidence}（evidence 必须从原文逐字复制）；
  2. 程序硬校验：evidence 去空白后必须是该章节原文的子串；q/a 非空且长度合理；
     计算答案与 evidence 的字符 bigram 支撑度（support），过滤明显不支撑的；
  3. 去重（问题归一化后重复的丢弃）；
  4. 二次 LLM 四维 rubric（clarity / consistency / answerability / answer_consistency，1–3 分），
     只保留四项都 >= 2 的题；
  5. 产出 /Volumes/NAS/WebDAV/lr/study/<slug>/shorts.json + 报告数据。

用法：
  python3 scripts/gen_shorts.py --slug oral-prosthodontics
  python3 scripts/gen_shorts.py --slug dental-materials
  python3 scripts/gen_shorts.py --slug all
选项：--questions 3  --workers 3  --fresh（忽略缓存）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HOME = Path.home()
LLM_CFG = json.load(open('/Volumes/NAS/Apps/study-progress/llm.json', encoding='utf-8'))['llm']
CACHE_DIR = Path('/tmp/gen_shorts_cache')
CACHE_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR = HOME / 'Documents/学习记录/二组/_work'
SITE = Path('/Volumes/NAS/WebDAV/lr/study')
SECTIONS_DIR = Path('/Volumes/NAS/Apps/study-progress/sections')
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'

BOOKS = {
    'oral-prosthodontics': {'title': '口腔修复学', 'offset': 25, 'book_dir': HOME / 'Documents/学习记录/二组/口腔修复学学习站'},
    'dental-materials': {'title': '牙科修复材料学', 'offset': 16, 'book_dir': HOME / 'Documents/学习记录/二组/牙科材料学学习站'},
}


def norm_ws(s):
    return re.sub(r'\s+', '', str(s or ''))


def bigrams(s):
    t = re.sub(r'[^\w\u4e00-\u9fff]', '', str(s or ''))
    return {t[i:i + 2] for i in range(len(t) - 1)}


def support_score(a, evidence):
    bg = bigrams(a)
    if not bg:
        return 0.0
    return round(len(bg & bigrams(evidence)) / len(bg), 3)


def extract_json_array(txt):
    t = str(txt or '')
    t = re.sub(r'^```[a-zA-Z]*\s*', '', t.strip())
    t = re.sub(r'```$', '', t)
    # 找第一个 JSON 数组
    start = t.find('[')
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(t)):
        if t[i] == '[':
            depth += 1
        elif t[i] == ']':
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(t[start:i + 1])
                except Exception:
                    return None
    return None


def call_llm(messages, max_tokens=6000, temperature=0.3, retries=3):
    payload = {'model': LLM_CFG.get('model') or 'deepseek-v4.1-flash', 'messages': messages,
               'max_tokens': max_tokens, 'temperature': temperature}
    data = json.dumps(payload).encode('utf-8')
    headers = {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + LLM_CFG['api_key'], 'User-Agent': UA}
    headers.update(LLM_CFG.get('headers') or {})
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(LLM_CFG['base_url'].rstrip('/') + '/chat/completions', data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=240) as r:
                d = json.loads(r.read().decode('utf-8'))
            ch = (d.get('choices') or [{}])[0]
            content = ((ch.get('message') or {}).get('content') or '').strip()
            if content:
                return content
            last = 'empty content (finish=%s)' % ch.get('finish_reason')
        except Exception as e:
            last = f'{type(e).__name__}: {e}'
        time.sleep(2 + attempt * 3)
    raise RuntimeError(last or 'llm failed')


def chapter_chunks(slug, top=2):
    """每个章取 sections 里最长的 top 个独有文本块，并找到对应节点 id / 页码。"""
    secs = json.load(open(SECTIONS_DIR / (slug + '.json'), encoding='utf-8'))
    chapters = []
    for k, v in secs.items():
        if '.' in k:
            continue
        seen_text, chunks = set(), []
        for kk, vv in secs.items():
            if kk != k and not kk.startswith(k + '.'):
                continue
            text = (vv.get('text') or '').strip()
            if len(text) < 600 or text in seen_text:
                continue
            seen_text.add(text)
            chunks.append({'nodeId': kk, 'title': vv.get('title') or v.get('title') or '', 'page': vv.get('page'), 'text': text})
        chunks.sort(key=lambda c: -len(c['text']))
        chunks = chunks[:top]
        if not chunks:
            chunks = [{'nodeId': k, 'title': v.get('title') or '', 'page': v.get('page'), 'text': (v.get('text') or '').strip()}]
        chapters.append({'chapterId': k, 'chapterTitle': v.get('title') or chunks[0]['title'], 'chunks': chunks})
    return chapters


GEN_SYSTEM = '你是严谨的口腔医学教材命题老师，只依据给定原文命题，不引入原文以外的知识，只输出 JSON。'


def gen_prompt(ch, n):
    return (f"【教材章节】{ch.get('chapterTitle') or ch.get('title') or ''}\n【原文】\n{ch['text'][:6000]}\n\n"
            f"请只根据以上原文拟 {n} 道简答题，用于学生自测。要求：\n"
            "1. 每题必须是简答题（不能是选择题/填空题），能仅凭以上原文回答；\n"
            "2. 每题给出 q（问题）、a（参考答案，简洁，不超过 120 字）、evidence（支撑答案的原文原句，"
            "必须从以上原文逐字复制 1–2 句，不得改写、不得概括）；\n"
            "3. 题目覆盖该章不同要点，不要重复问同一个概念；\n"
            "4. 只输出 JSON 数组，格式：[{\"q\":\"...\",\"a\":\"...\",\"evidence\":\"...\"}]，不要输出解释或其他文字。")


def rubric_prompt(ch, items):
    lines = []
    for i, x in enumerate(items):
        lines.append(f"[{i}] Q: {x['q']}\nA: {x['a']}\nEvidence: {x['evidence']}")
    return (f"【教材原文（节选）】\n{ch['text'][:4000]}\n\n下面是据上文生成的简答题，请逐题按 4 个维度打分（1=差，2=中，3=好）：\n"
            "clarity（问题表述清晰、不歧义）、consistency（题干与答案不与原文矛盾、无编造）、"
            "answerability（仅凭原文能答出）、answer_consistency（参考答案与 evidence 一致、有 evidence 支撑）。\n"
            "只输出 JSON 对象：{\"0\":{\"c\":3,\"k\":3,\"an\":3,\"ac\":3}, ...}，key 是方括号编号；不要输出其他文字。\n\n"
            + '\n'.join(lines))


def validate_items(ch, raw_items, seen_q):
    text_norm = norm_ws(ch['text'])
    out, rejected = [], []
    for it in raw_items or []:
        if not isinstance(it, dict):
            continue
        q = str(it.get('q') or '').strip()
        a = str(it.get('a') or '').strip()
        ev = str(it.get('evidence') or '').strip()
        if len(q) < 6 or len(a) < 4:
            rejected.append({'reason': 'too_short', 'q': q}); continue
        evn = norm_ws(ev)
        if not evn or evn not in text_norm:
            rejected.append({'reason': 'evidence_not_substring', 'q': q, 'evidence': ev[:80]}); continue
        sup = support_score(a, ev)
        if sup < 0.1 and norm_ws(a) not in evn:
            rejected.append({'reason': 'answer_not_supported', 'q': q, 'support': sup}); continue
        key = norm_ws(q)
        if key in seen_q:
            rejected.append({'reason': 'duplicate_q', 'q': q}); continue
        seen_q.add(key)
        out.append({'q': q, 'a': a, 'evidence': ev, 'support': sup,
                    'chapter': ch.get('chapterTitle', ''), 'nodeId': ch.get('nodeId'), 'page': ch.get('page')})
    return out, rejected


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--slug', default='all', choices=['all'] + sorted(BOOKS))
    ap.add_argument('--questions', type=int, default=3)
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--fresh', action='store_true')
    ap.add_argument('--max-per-book', type=int, default=84)
    a = ap.parse_args()
    slugs = sorted(BOOKS) if a.slug == 'all' else [a.slug]

    for slug in slugs:
        cfg = BOOKS[slug]
        chs = chapter_chunks(slug)
        chunks = [(ch, i, c) for ch in chs for i, c in enumerate(ch['chunks'])]
        print(f'[{slug}] chapters={len(chs)} chunks={len(chunks)} -> {a.questions} questions each', flush=True)

        def gen_one(ch, ci, ck):
            key = hashlib.md5((slug + '|gen|' + ck['nodeId'] + '|' + str(a.questions)).encode()).hexdigest()
            cp = CACHE_DIR / f'{slug}-{key}.json'
            if cp.exists() and not a.fresh:
                return json.load(open(cp))
            txt = call_llm([{'role': 'system', 'content': GEN_SYSTEM},
                            {'role': 'user', 'content': gen_prompt(ck, a.questions)}], max_tokens=6000)
            arr = extract_json_array(txt)
            if arr is None:
                txt = call_llm([{'role': 'system', 'content': GEN_SYSTEM},
                                {'role': 'user', 'content': gen_prompt(ck, a.questions) +
                                 '\n\n注意：这次只输出 JSON 数组本身，不要解释。'}], max_tokens=6000)
                arr = extract_json_array(txt) or []
            res = {'chapterId': ch['chapterId'], 'chunkNode': ck['nodeId'], 'raw': arr}
            json.dump(res, open(cp, 'w', encoding='utf-8'), ensure_ascii=False)
            return res

        gens = {}
        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            futs = {ex.submit(gen_one, ch, i, ck): (ch, i, ck) for ch, i, ck in chunks}
            for f in as_completed(futs):
                ch, i, ck = futs[f]
                try:
                    r = f.result()
                    gens[ck['nodeId']] = r
                    print(f'  gen ch {ch["chapterId"]} chunk {ck["nodeId"]} ({ck["title"][:14]}): {len(r["raw"])} items', flush=True)
                except Exception as e:
                    print(f'  gen ch {ch["chapterId"]} chunk {ck["nodeId"]} FAILED: {e}', flush=True)
                    gens[ck['nodeId']] = {'raw': [], 'error': str(e)}

        # 校验 + 去重
        seen_q, kept, rej = set(), [], []
        for ch, i, ck in chunks:
            items, r = validate_items(ck, gens.get(ck['nodeId'], {}).get('raw', []), seen_q)
            for x in items:
                x['chapter'] = ch['chapterTitle']
            kept += items
            rej += [dict(x, chapter=ch['chapterTitle']) for x in r]
        print(f'[{slug}] after hard checks: kept={len(kept)} rejected={len(rej)}', flush=True)

        # rubric 复核（按 chunk）
        rubric = {}

        def rubric_one(ch, ck):
            its = [x for x in kept if x['nodeId'] == ck['nodeId']]
            if not its:
                return ck['nodeId'], {}
            key = hashlib.md5((slug + '|rub|' + ck['nodeId'] + '|' + norm_ws("".join(x['q'] for x in its))).encode()).hexdigest()
            cp = CACHE_DIR / f'{slug}-rub-{key}.json'
            if cp.exists() and not a.fresh:
                return ck['nodeId'], json.load(open(cp))
            txt = call_llm([{'role': 'system', 'content': GEN_SYSTEM},
                            {'role': 'user', 'content': rubric_prompt(ck, its)}], max_tokens=6000)
            m = re.search(r'\{.*\}', txt, re.S)
            obj = {}
            if m:
                try:
                    obj = json.loads(m.group(0))
                except Exception:
                    obj = {}
            obj = {str(k): v for k, v in obj.items()} if isinstance(obj, dict) else {}
            json.dump(obj, open(cp, 'w', encoding='utf-8'), ensure_ascii=False)
            return ck['nodeId'], obj

        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            futs = {ex.submit(rubric_one, ch, ck): ck for ch, i, ck in chunks}
            for f in as_completed(futs):
                ck = futs[f]
                try:
                    nid, obj = f.result()
                    rubric[nid] = obj
                    print(f'  rubric chunk {nid}: {len(obj)} scored', flush=True)
                except Exception as e:
                    print(f'  rubric chunk {nid} FAILED: {e}', flush=True)

        final, rejected_rubric = [], []
        for ch, i, ck in chunks:
            its = [x for x in kept if x['nodeId'] == ck['nodeId']]
            obj = rubric.get(ck['nodeId'], {})
            for i2, x in enumerate(its):
                r = obj.get(str(i2)) or {}
                vals = [int(r.get(k) or 0) for k in ('c', 'k', 'an', 'ac')]
                if len(vals) == 4 and min(vals) >= 2:
                    x = dict(x)
                    x['rubric'] = {'clarity': vals[0], 'consistency': vals[1], 'answerability': vals[2], 'answer_consistency': vals[3]}
                    final.append(x)
                else:
                    rejected_rubric.append(dict(x, rubric=r))
        # 每本上限：按 rubric 总分 + support 排，超出截断
        final.sort(key=lambda x: (-sum(x.get('rubric', {}).values()), -x.get('support', 0)))
        if a.max_per_book and len(final) > a.max_per_book:
            rejected_rubric += [dict(x, reason='over_max_per_book') for x in final[a.max_per_book:]]
            final = final[:a.max_per_book]
        final.sort(key=lambda x: (x.get('page') or 0))
        print(f'[{slug}] final after rubric: {len(final)} (rubric rejected {len(rejected_rubric)})', flush=True)

        out = [{
            'type': 'short', 'q': x['q'], 'a': x['a'], 'chapter': x['chapter'], 'nodeId': x['nodeId'],
            'page': x['page'], 'source': 'llm-from-section-verified', 'evidence': x['evidence'],
            'support': x['support'], 'rubric': x.get('rubric'), 'verified': True,
        } for x in final]
        site_out = SITE / slug / 'shorts.json'
        json.dump(out, open(site_out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump(out, open(cfg['book_dir'] / 'shorts.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        rep = {'slug': slug, 'chapters': len(chs), 'chunks': len(chunks),
               'raw_items': sum(len(v.get('raw') or []) for v in gens.values()),
               'after_hard_checks': len(kept), 'rejected_hard': rej, 'rubric_rejected': rejected_rubric,
               'final': len(out), 'items': out}
        json.dump(rep, open(HOME / f'Documents/学习记录/二组/_work/shorts-report-{slug}.json', 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        print(f'[{slug}] wrote {site_out} ({len(out)} items)', flush=True)


if __name__ == '__main__':
    main()
