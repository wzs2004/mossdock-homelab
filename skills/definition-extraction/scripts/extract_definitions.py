#!/usr/bin/env python3
"""从教材 PDF 正文抽取定义句（名词解释）。

输入 PDF（需文字层）→ OCR 噪声清洗 → 分句 → 模式匹配 → 术语/定义抽取
→ 打分过滤 → 去重 → JSON。每条都带 page 与 source_sentence，可追溯原文。

用法：
  python3 extract_definitions.py --pdf book.pdf --out definitions.json
  python3 extract_definitions.py --pdf book.pdf --out d.json --toc toc.json --min-confidence 0.7

不调用 LLM；可选 LLM 校验由调用方另做（见 SKILL.md）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import fitz
except ImportError:
    sys.exit("需要 PyMuPDF：pip install pymupdf")

# OCR 常见误字（只修高置信、低歧义的；不改动 source_sentence 原文）
FIX = {
    "第一农": "第一章", "日求": "目录", "间题": "问题", "全属": "金属",
    "拾": "𬌗", "洞拾": "调𬌗", "用千": "用于", "由千": "由于",
    "排跟": "排龈", "殆架": "𬌗架", "胎架": "𬌗架", "祫架": "𬌗架",
    "颗下颌": "颞下颌", "顾下颌": "颞下颌", "修复冶疗": "修复治疗",
    "王诉": "主诉", "枯接": "粘接", "牙蜗": "牙龈",
}
LEAN = re.compile(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])")
SENT_SPLIT = re.compile(r"(?<=[。！？；])")
EN_PAREN = re.compile(r"[（(]\s*[A-Za-z][^)）]{0,120}\s*[)）]")

# 标记强弱：数值为基准置信度
MARKS = [
    ("是指", 0.82), ("指的是", 0.82), ("系指", 0.82), ("所谓", 0.78),
    ("称为", 0.76), ("即为", 0.72), ("即是", 0.72), ("亦即", 0.72),
    ("指", 0.58), ("是", 0.45),
]
NOISE = ("上述", "这种", "该", "此过程", "本研究", "本书", "我们", "结果表", "见图", "见表")
NARRATIVE = ("研究表明", "结果发现", "临床观察", "一般认为", "可以认为", "应注意", "需根据", "例如", "比如")
NUM_PREFIX = re.compile(r"^\s*(?:[（(]?[\dlI]{1,3}[)）]?\s*[.．、]?\s*|[一二三四五六七八九十]{1,3}\s*[、.．)）]\s*)+")
BAD_TERM_END = ("被", "可", "均", "也", "则", "就", "而", "的", "不仅", "应", "又", "还")
METAPHOR = ("标志", "里程碑", "创始人", "第三副牙齿", "奠基", "开端", "发端")
GENERIC = ("颜色", "数目", "缺点", "优点", "边缘", "方法", "步骤", "结果", "目的", "任务",
           "情况", "特点", "应用", "作用", "意义", "设计", "选择", "制取", "制作", "检查",
           "另一种", "这一现象", "这一", "上述", "以下", "几种", "类型", "包括", "主要有", "如下", "下列")


def clean(t: str) -> str:
    t = t.replace("\ufeff", "")
    t = t.replace("\n", " ")  # OCR 行断开句，先接回来
    t = LEAN.sub("", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    for a, b in FIX.items():
        t = t.replace(a, b)
    return t.strip()


def sentences(t: str):
    for s in SENT_SPLIT.split(t):
        s = s.strip()
        if 8 <= len(s) <= 600:
            yield s


def strip_term(t: str) -> str:
    t = t.strip(" ，,。；;：:、（）()“”\"'")
    t = re.sub(r"^[＠@＊*]+", "", t)
    t = re.sub(r"[（(]\s*图\s*[^)）]*$", "", t).strip()
    t = re.sub(r"^[一二三四五六七八九十]{1,3}\s*[)）]\s*", "", t)
    t = re.sub(r"^(上述|这种|该类|该|此|其|即|则|也|均|就|而|因此|所以|其中|所谓)+", "", t)
    t = NUM_PREFIX.sub("", t)  # 去掉 OCR/列表编号 1) 3． （一）
    t = re.sub(r"^.{0,12}?\s*[\dlI]\s*[)）]\s*", "", t)  # 章名 + 2) 项目号
    t = t.strip(" ，,、：:")
    # 取最后一个短语，避免把整句当术语
    parts = re.split(r"[，,；;]", t)
    if parts:
        t = parts[-1].strip()
    while t.endswith(BAD_TERM_END) and len(t) > 3:
        t = t[:-1].strip()
    t = re.sub(r"^第[一二三四五六七八九十百\d]+章\s*", "", t)
    t = re.sub(r"^.*?[（(][一二三四五六七八九十]+[)）]\s*", "", t)
    t = re.sub(r"^(.+?)\1$", r"\1", t)  # 固位固位 → 固位
    return t[:40]


def good_definition(d: str) -> bool:
    d = d.strip(" ，,。；;：:")
    if len(d) < 5 or len(d) > 400:
        return False
    if any(x in d[:8] for x in NARRATIVE):
        return False
    if re.match(r"^(图|表|见|参见)", d):
        return False
    if re.match(r"^(是指|指的是|系指|即|就是|称为)\s", d):
        return False
    if re.match(r"^(用|将|把|取|取适量|调和|关闭|磨除|放入|放置|采用|应|为了|通过|在[^，。]{0,12}上\s)", d):
        return False
    if "图3-" in d or "图6-" in d or re.search(r"[（(]\d+[)）]\s*选择", d):
        return False
    if d.count("。") >= 2:
        return False
    weird = sum(not (ch.isalnum() or "\u4e00" <= ch <= "\u9fff" or ch in " ，,。；;：:（）()·、°~-%“”——\"'？?！!#") for ch in d)
    if weird / max(1, len(d)) > 0.12:
        return False
    return True


def plausible_term(t: str, method: str) -> bool:
    if not (2 <= len(t) <= 30):
        return False
    if t.startswith(("这", "另", "其", "该", "此")):
        return False
    if any(x in t for x in GENERIC) and method != "glossary_en_paren":
        return False
    if NUM_PREFIX.match(t):
        return False
    if any(n in t for n in ("上述", "前述", "这种", "本研究", "本书", "我们")):
        return False
    if re.search(r"[0-9]", t) and method != "glossary_en_paren":
        return False
    return True


def title_terms(toc_path: str | None):
    if not toc_path:
        return set()
    d = json.loads(Path(toc_path).read_text(encoding="utf-8"))
    out = set()
    def walk(nodes):
        for n in nodes or []:
            t = n.get("title", "")
            out.add(t)
            # 拆掉编号前缀，增加短术语命中
            out.add(re.sub(r"^第[一二三四五六七八九十百]+[章节篇].*?[\s　]*", "", t))
            walk(n.get("children") or [])
    walk(d.get("chapters") or [])
    return {x for x in out if 2 <= len(x) <= 40}


def score(term, definition, method, base, titles):
    s = base
    if EN_PAREN.search(term):
        s += 0.16
    if any(t and t in term or term in t for t in titles if len(t) >= 3):
        s += 0.10
    if len(term) > 20:
        s -= 0.30
    if len(term) < 2:
        s -= 0.40
    if any(n in term for n in NOISE):
        s -= 0.25
    if len(definition) < 10:
        s -= 0.15
    if definition.startswith(("如", "例如", "比如", "包括")):
        s -= 0.12
    return round(max(0.0, min(1.0, s)), 3)


def extract_sentence(sent, page, titles):
    """返回 (term, definition, method, base) 或 None。"""
    out = []
    # 1) 带英文括号 + 冒号（术语表）
    m = re.match(r"^([^：:]{2,60}?)\s*([（(][^）)]{2,120}[）)])\s*[:：]\s*(.+)$", sent)
    if m and good_definition(m.group(3)):
        term = strip_term(m.group(1) + m.group(2))
        d = m.group(3).strip()
        lead = re.match(r"^(是指|指的是|系指|即|就是)\s*", d)
        if lead:
            d = d[lead.end():].strip()
        # 术语表定义多为英文；正文里的中文定义也可，但必须像定义句
        ascii_ratio = sum(c.isascii() and c.isalpha() for c in d) / max(1, len(d))
        han = sum("\u4e00" <= c <= "\u9fff" for c in term)
        if han >= 2 and plausible_term(term, "glossary_en_paren") and (ascii_ratio > 0.4 or len(d) < 300):
            out.append((term, d, "glossary_en_paren", 0.95))
    # 2) 中文冒号定义
    m = re.match(r"^([^：:，。；]{2,30})\s*[:：]\s*(.+)$", sent)
    if m and good_definition(m.group(2)):
        term = strip_term(m.group(1))
        if plausible_term(term, "colon"):
            d = m.group(2).strip()
            lead = re.match(r"^(是指|指的是|系指|即|就是)\s*", d)
            if lead:
                out.append((term, d[lead.end():].strip(), "marker_是指", 0.82))
            elif not re.match(r"^[（(]?\d", d) and len(d) >= 8:
                out.append((term, d, "colon", 0.68))
    # 3) 标记式：X是指Y / X称为Y / X即Y / X是Y
    for mark, base in MARKS:
        for m in re.finditer(r"([^，。；：？！]{2,40}?)\s*" + re.escape(mark) + r"\s*([^。]{5,400})", sent):
            raw_term = m.group(1).strip()
            if mark == "所谓" and m.start() > 0:
                continue
            term = strip_term(m.group(1))
            definition = m.group(2).strip(" ，,。；;：:")
            if not good_definition(definition):
                continue
            if not plausible_term(term, "marker_" + mark):
                continue
            # 「X被称为/也可称为/又被称为 Y」不是 X 的定义，跳过
            if mark in ("称为", "即", "是") and re.search(r"(被|可|也|又|均|则)$", raw_term):
                continue
            if mark == "指" and re.match(r"(示|导|标|出|定|针|南|数|明|向)", definition):
                continue
            if mark in ("称为", "是", "即", "即为") and any(x in definition for x in METAPHOR):
                continue
            method = "marker_" + mark
            # 句首术语更可信；句中「此过程即为复查」需要特殊处理
            if m.start() > 20 and mark in ("是", "即", "即为"):
                continue
            out.append((term, definition, method, base))
        if out:
            break
    # 4) 反向定义：……即为/称为 X(English)。
    m = re.search(r"(?:此过程|该过程|这种(?:情况|方法|过程))\s*(?:即|就是|称为)\s*([^，。；：]{2,30})", sent)
    if m:
        term = strip_term(m.group(1))
        definition = sent[:m.start()].strip(" ，,。；;：:")
        if good_definition(definition) and len(definition) >= 10 and plausible_term(term, "reverse_clause"):
            out.append((term, definition, "reverse_clause", 0.74))
    if not out:
        return None
    # 选置信最高的一个
    cands = [(score(t, d, meth, base, titles), t, d, meth, base) for t, d, meth, base in out]
    cands.sort(key=lambda x: -x[0])
    conf, t, d, meth, base = cands[0]
    if not t or not d or not plausible_term(t, meth):
        return None
    return t, d, meth, conf


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pdf", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--toc", type=Path, help="可选：toc.json，用于给出现在目录里的术语加分")
    ap.add_argument("--min-confidence", type=float, default=0.75)
    ap.add_argument("--pages", help="可选：页码范围，如 26-120 或 26,56,184")
    ap.add_argument("--include-colon", action="store_true",
                    help="保留「术语：说明」型候选（噪声较多，默认只写单独文件供人工复核）")
    args = ap.parse_args()

    titles = title_terms(str(args.toc) if args.toc else None)
    doc = fitz.open(str(args.pdf))
    if args.pages:
        pages = []
        for part in args.pages.split(","):
            if "-" in part:
                a, b = part.split("-", 1)
                pages.extend(range(int(a) - 1, int(b)))
            else:
                pages.append(int(part) - 1)
    else:
        pages = range(doc.page_count)

    records = []
    for p in pages:
        if p < 0 or p >= doc.page_count:
            continue
        raw = doc[p].get_text("text")
        for idx, sent in enumerate(sentences(clean(raw))):
            r = extract_sentence(sent, p + 1, titles)
            if not r:
                continue
            term, definition, method, conf = r
            records.append({
                "term": term, "definition": definition, "page": p + 1,
                "source_sentence": sent, "method": method, "confidence": conf,
            })

    # 去重：同术语保留最高置信；长定义优先
    best = {}
    for r in records:
        if r["confidence"] < args.min_confidence:
            continue
        if r["method"] == "colon" and not args.include_colon:
            continue
        k = r["term"]
        if k not in best or (r["confidence"], len(r["definition"])) > (best[k]["confidence"], len(best[k]["definition"])):
            best[k] = r
    result = sorted(best.values(), key=lambda x: (x["page"], x["term"]))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"pages={doc.page_count} raw_candidates={len(records)} kept={len(result)} -> {args.out}")
    if not args.include_colon:
        colons = [r for r in records if r["method"] == "colon" and r["confidence"] >= args.min_confidence]
        if colons:
            side = args.out.with_name(args.out.stem + "-colon-candidates.json")
            side.write_text(json.dumps(colons, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"colon candidates (not in main output): {len(colons)} -> {side}")
    from collections import Counter
    print("methods:", dict(Counter(r["method"] for r in result)))


if __name__ == "__main__":
    main()
