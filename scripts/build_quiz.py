#!/usr/bin/env python3
"""把 definitions-semantic-merged.json + shorts.json 合成两本书的 quiz.json。

- term 条目：来自 Prober 的 definitions-semantic-merged.json（已过硬校验），只做「明显损坏」过滤
  （OCR 乱码、非术语长句、出版社页、重复词拼接、泛词等），并记录剔掉多少；
  同术语去重时优先 semantic-llm（LLM 语义抽取）再比 confidence。
- short 条目：来自 scripts/gen_shorts.py 的 shorts.json（evidence 原文子串硬校验 + LLM 四维 rubric 通过）。
- chapter 按 page 映射 toc（印刷页 = PDF 页 - offset）。

用法：python3 scripts/build_quiz.py [--dry]
"""
from __future__ import annotations

import argparse
import json
import os
import re
from collections import Counter

HOME = '/Users/a997'
BOOKS = {
    'oral-prosthodontics': {
        'defs': f'{HOME}/Documents/学习记录/二组/口腔修复学学习站/definitions-semantic-merged.json',
        'toc': f'{HOME}/Documents/学习记录/二组/口腔修复学学习站/toc.json',
        'short_report': f'{HOME}/Documents/学习记录/二组/_work/shorts-report-oral-prosthodontics.json',
        'offset': 25,
        'site': '/Volumes/NAS/WebDAV/lr/study/oral-prosthodontics/quiz.json',
    },
    'dental-materials': {
        'defs': f'{HOME}/Documents/学习记录/二组/牙科材料学学习站/definitions-semantic-merged.json',
        'toc': f'{HOME}/Documents/学习记录/二组/牙科材料学学习站/toc.json',
        'short_report': f'{HOME}/Documents/学习记录/二组/_work/shorts-report-dental-materials.json',
        'offset': 16,
        'site': '/Volumes/NAS/WebDAV/lr/study/dental-materials/quiz.json',
    },
}

STOP_TERMS = {
    '口腔修复学', '口腔材料学', '口腔医学', '材料', '过程', '方法', '结果', '作用', '特点', '原因', '定义',
    '理论', '技术', '应用', '性质', '性能', '分类', '组成', '结构', '用途', '优点', '缺点', '意义', '原则',
    '要求', '步骤', '操作', '目的', '发展', '历史', '概述', '总结', '结论', '检查', '诊断', '治疗', '修复',
    '患者', '临床', '情况', '问题', '影响', '关系', '一般', '一些', '一个', '经常', '形成', '答案', '所得硬度值',
    '转化率', '铸造', '聚合', '室内', '包装', '使用', '温度', '压力', '时间', '颜色', '尺寸', '密度', '强度',
}
BAD_START = ('通过', '在', '由于', '因为', '但是', '而且', '所以', '如果', '当', '对于', '关于', '根据', '按照',
             '一般', '各种', '每', '各', '其', '此', '这', '那', '它', '我们', '它们', '他们', '本章', '本节',
             '以下', '下列', '上述', '这种', '图', '表', '答案', '术语', '一种', '一种', '一', '是', '为', '对',
             '将', '把', '经', '由', '可', '能', '有', '无', '不', '未', '已')
BAD_IN = ('它们', '我们', '他们', '之所以', '本章', '本节', '以下', '下列', '上述', '这种', '成为', '包括', '属于',
          '进行', '通过', '由于', '因为', '以及', '或者', '所得', '物质的', '材料的', '过程', '现象现象')
BAD_DEF = ('ISBN', '出版社', '图书在版编目', '版权所有', '定价', '—北京')

_BRACKETS = re.compile(r'[（(][^（）()]*[）)]?$')


def norm_ws(s):
    return re.sub(r'\s+', '', str(s or '')).strip()


def clean_term(t):
    t = norm_ws(t)
    t = _BRACKETS.sub('', t)  # 去掉尾部英文/中文括注（含残缺括号）
    return t.strip('（()）·.。 ')


def is_abbrev(t):
    return bool(re.fullmatch(r'[A-Za-z][A-Za-z0-9\-]{1,9}', t))


def is_clean_term(t):
    if not (2 <= len(t) <= 14):
        return False
    if t in STOP_TERMS:
        return False
    if t.startswith(BAD_START):
        return False
    if any(x in t for x in BAD_IN):
        return False
    if '的' in t:
        return False
    if re.search(r'[，。；：、（）()\n]', t):
        return False
    if re.search(r'\d', t):
        return False
    # OCR 乱码：拉丁字母混排（纯缩写除外）
    if re.search(r'[A-Za-z]', t) and not is_abbrev(t):
        return False
    if not re.fullmatch(r'[\u4e00-\u9fff\u3400-\u4dbfA-Za-z0-9\-]+', t):
        return False
    # 重复词拼接：光反射率光反射率RI、热导率物质的热导率
    if len(t) >= 6 and (t[:4] in t[4:] or t[:3] in t[3:]):
        return False
    # 只剩单个汉字尾缀等明显残词
    if len(t) <= 2 and t in {'所得', '硬度', '一次', '两个', '三种'}:
        return False
    return True


def clean_def(d):
    d = re.sub(r'\s+', ' ', str(d or '')).strip()
    if len(d) < 6 or len(d) > 400:
        return ''
    if any(x in d for x in BAD_DEF):
        return ''
    return d


def build(slug, dry=False):
    cfg = BOOKS[slug]
    toc = json.load(open(cfg['toc'], encoding='utf-8'))
    offset = cfg['offset']
    chs = []
    for i, c in enumerate(toc['chapters']):
        pp = c.get('printed_page')
        if pp is None and c.get('page'):
            pp = c['page'] - offset
        chs.append({'i': i, 'title': c['title'], 'pp': pp if pp is not None else 0})
    chs.sort(key=lambda x: x['pp'])

    def chap(pg):
        printed = pg - offset
        t = None
        for x in chs:
            if x['pp'] <= printed:
                t = x
            else:
                break
        return t

    defs = json.load(open(cfg['defs'], encoding='utf-8'))
    seen, terms, dropped = {}, [], []

    def prio(x):
        return (1 if x.get('source') == 'semantic-llm' else 0, float(x.get('confidence') or 0))

    for x in sorted(defs, key=prio, reverse=True):
        raw_term = x.get('term')
        term = clean_term(raw_term)
        d = clean_def(x.get('definition'))
        if not is_clean_term(term) or not d:
            dropped.append({'term': str(raw_term)[:40], 'reason': 'bad_term_or_def'})
            continue
        if term in seen:
            dropped.append({'term': term, 'reason': 'duplicate'})
            continue
        try:
            page = int(x.get('page'))
        except Exception:
            page = None
        c = chap(page) if page else None
        item = {
            'type': 'term', 'q': term, 'a': d,
            'chapter': c['title'] if c else '', 'nodeId': str(c['i']) if c else '',
            'page': page, 'source': x.get('source') or 'textbook-definition',
            'evidence': x.get('evidence'), 'source_sentence': x.get('evidence') or x.get('source_sentence'),
            'method': x.get('method'), 'confidence': x.get('confidence'),
            'verified': x.get('source') == 'semantic-llm',
        }
        terms.append(item)
        seen[term] = item
    terms.sort(key=lambda x: (x['page'] or 0))

    shorts, short_info = [], {}
    sp = cfg['short_report']
    if os.path.exists(sp):
        rep = json.load(open(sp, encoding='utf-8'))
        shorts = list(rep.get('items') or [])
        short_info = {'raw': rep.get('raw_items'), 'after_hard': rep.get('after_hard_checks'),
                      'rubric_rejected': len(rep.get('rubric_rejected') or []), 'final': rep.get('final')}
    items = terms + shorts
    print(f'[{slug}] defs_in={len(defs)} dropped={len(dropped)} terms={len(terms)} '
          f'(semantic={sum(1 for t in terms if t["source"]=="semantic-llm")}) shorts={len(shorts)} total={len(items)} '
          f'drop_reasons={dict(Counter(d["reason"] for d in dropped))} short_info={short_info}')
    if not dry:
        tmp = cfg['site'] + '.tmp'
        json.dump(items, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        os.replace(tmp, cfg['site'])
        rep_out = HOME + f'/Documents/学习记录/二组/_work/quiz-build-report-{slug}.json'
        json.dump({'defs_in': len(defs), 'dropped': dropped, 'term_count': len(terms),
                   'short_count': len(shorts), 'short_info': short_info,
                   'sources': dict(Counter(t['source'] for t in terms))},
                  open(rep_out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'[{slug}] wrote {cfg["site"]}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--slug', default='all', choices=['all'] + sorted(BOOKS))
    a = ap.parse_args()
    for slug in (sorted(BOOKS) if a.slug == 'all' else [a.slug]):
        build(slug, a.dry)


if __name__ == '__main__':
    main()
