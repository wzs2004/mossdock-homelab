#!/usr/bin/env python3
"""v2：以书末《中英文专业词汇索引》+ 章末术语表为种子，回正文定位定义句。

比 v1 提召回（种子来自 338 条索引）且提准（术语必须来自索引/术语表，
定义句必须含该术语与显式标记词）。原子写，每条保留 page/source_sentence。

  python3 extract_definitions_v2.py --pdf book.pdf --out definitions-v2.json \
      --index-pages 486-490 --page-offset 25 --toc toc.json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_definitions import clean, sentences, strip_term, plausible_term, good_definition  # noqa

MARKERS = ("指的是", "是指", "系指", "即是", "即为", "称为", "所谓", "指", "是")


def fix(t: str) -> str:
    t = t.replace("𬌗", "𬌗")
    for a, b in {"颗下颌": "颞下颌", "颐下颌": "颞下颌", "颜下颌": "颞下颌",
                 "颇下颌": "颞下颌", "颠下颌": "颞下颌", "颖下颌": "颞下颌",
                 "频下颌": "颞下颌", "颓下颌": "颞下颌", "祫": "𬌗", "拾": "𬌗",
                 "聘": "腭", "嵴": "嵴", "崝": "嵴", "峙": "嵴"}.items():
        t = t.replace(a, b)
    return t.strip()


def parse_index(doc, pages):
    seeds = []
    for pg in pages:
        if pg - 1 >= doc.page_count:
            continue
        lines = [l.strip() for l in doc[pg - 1].get_text().split("\n") if l.strip()]
        buf = []
        for l in lines:
            if re.fullmatch(r"[A-Z]", l):
                continue
            if re.fullmatch(r"[\dI\s,，]+", l) and re.search(r"\d", l):
                if buf:
                    name = clean("".join(buf))
                    name = re.sub(r"[（(].*$", "", name).strip()
                    name = fix(strip_term(name))
                    nums = [int(x) for x in re.findall(r"\d+", l)]
                    if plausible_term(name, "index_seed") and nums:
                        seeds.append({"term": name, "printed": nums[0], "index_page": pg})
                buf = []
            else:
                buf.append(l)
    # 去重
    seen, out = set(), []
    for s in seeds:
        if s["term"] in seen:
            continue
        seen.add(s["term"])
        out.append(s)
    return out


def find_def(doc, term, pdf_page, window=14, exclude_pages=()):
    """在印刷页附近找含 term 且带显式标记的定义句。"""
    cands = []
    lo, hi = max(0, pdf_page - 1 - window), min(doc.page_count, pdf_page + window)
    def search(prange):
        found = []
        for p in prange:
            if p + 1 in exclude_pages:
                continue
            text = fix(clean(doc[p].get_text("text")))
            t = fix(term)
            for s in sentences(text):
                if t not in s:
                    continue
                pos = s.find(t) + len(t)
                tail = s[pos:]
                # 标记必须紧跟术语（最多允许英文括注/虚词 6 字），且不用裸「是/指」
                m = re.match(r"[^。；]{0,6}?(?:是指|指的是|系指|即|即是|即为|称为)\s*([^。；]{8,300})", tail)
                if not m:
                    m2 = re.match(r"\s*[:：]\s*([^。；]{6,300})", tail)
                    if not m2 or not good_definition(m2.group(1)):
                        continue
                    d, method, conf = m2.group(1).strip(), "glossary_colon", 0.86
                else:
                    d, method, conf = m.group(1).strip(), "seed_marker", 0.92
                if not good_definition(d):
                    continue
                if re.match(r"^(目前|主要|也|将|对|有|其|该|在|当|如|可以|应|据|通过|为了|包括|以下|以下几种|都|均|又|还|同时|因此|所以|而且|并且|例如|即|指|是)", d):
                    continue
                if t in d[:4]:
                    d = d[len(t):].lstrip("：: ,，")
                found.append({"term": term, "definition": fix(d), "page": p + 1,
                              "source_sentence": s, "method": method, "confidence": conf})
        return found
    cands = search(range(lo, hi))
    if not cands:
        # 全书兜底：术语精确命中 + 显式标记，仍不出错页
        cands = search(range(doc.page_count))
    if True:
        pass
    if not cands:
        return None
    # 优先离印刷页更近、置信更高、定义长度适中的
    cands.sort(key=lambda x: (-x["confidence"], abs(x["page"] - pdf_page), -len(x["definition"])))
    return cands[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pdf", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--index-pages", required=True)
    ap.add_argument("--page-offset", type=int, default=0, help="PDF 页 = 印刷页 + offset")
    ap.add_argument("--v1", type=Path, help="可选：合并 v1 definitions.json 里高置信项")
    args = ap.parse_args()

    pages = []
    for part in args.index_pages.split(","):
        if "-" in part:
            a, b = part.split("-", 1)
            pages.extend(range(int(a), int(b) + 1))
        else:
            pages.append(int(part))
    doc = __import__("fitz").open(str(args.pdf))
    seeds = parse_index(doc, pages)
    print(f"index seeds: {len(seeds)}", flush=True)

    result, missing = [], []
    for i, s in enumerate(seeds, 1):
        pdf_page = s["printed"] + args.page_offset
        r = find_def(doc, s["term"], pdf_page, exclude_pages=set(pages))
        if r:
            r["printed_page"] = s["printed"]
            result.append(r)
        else:
            missing.append({"term": s["term"], "printed": s["printed"],
                            "reason": "在印刷页附近未找到含该术语的显式定义句"})
        if i % 50 == 0:
            print(f"  {i}/{len(seeds)}", flush=True)

    if args.v1 and args.v1.exists():
        have = {r["term"] for r in result}
        for r in json.loads(args.v1.read_text(encoding="utf-8")):
            if r["term"] in have:
                continue
            if r["method"] in ("glossary_en_paren", "marker_是指", "marker_指的是"):
                result.append(r)
                have.add(r["term"])

    result.sort(key=lambda x: (x["page"], x["term"]))
    out = args.out
    tmp = out.with_suffix(out.suffix + ".tmp")
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, out)
    miss_path = out.with_name(out.stem + "-candidates.json")
    miss_path.write_text(json.dumps(missing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    from collections import Counter
    print(f"kept {len(result)} -> {out}; missing {len(missing)} -> {miss_path}")
    print("methods:", dict(Counter(r["method"] for r in result)))


if __name__ == "__main__":
    main()
