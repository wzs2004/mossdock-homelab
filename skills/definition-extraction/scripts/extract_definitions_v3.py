#!/usr/bin/env python3
"""v3：按 SciDef（arXiv:2602.05413）路线做 LLM 语义抽取 + 证据校验。

PDF 正文分块 → LLM 抽 {term, definition, evidence} → evidence 必须是原文子串
→ 相关性复核 → 去重 → JSON。不依赖用户给的句式例子作为唯一判据。

用法：
  python3 extract_definitions_v3.py --pdf book.pdf --out definitions-semantic.json \
      --start-page 26 --workers 6
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import fitz

SYS1 = """你是教材「名词解释」抽取器。只依据我给的教材原文分块，找出其中被定义或解释的术语。
输出严格 JSON 数组，不要解释、不要 markdown：
[{"term":"术语","definition":"简明中文定义","evidence":"从原文逐字复制的定义句或短语"}]
规则：1) term 必须是原文中的名词/术语，不要句子、编号、页码；2) definition 必须来自 evidence，不得编造；
3) evidence 必须从输入原文逐字复制，不能改写、不能拼接不同句子；4) 只收真正被定义/解释的术语，
不收举例、操作步骤、检查结果、普通叙述；5) 每块最多 15 条。"""
SYS2 = """你是审稿人。判断每条候选是否真的在定义该术语（不是举例/操作/叙述/无关）。
只输出 JSON 数组，元素 {"i":序号,"ok":true/false}。不要解释。"""


def llm_cfg():
    src = Path.home() / ".cc-switch/cc-switch.db"
    tmp = Path("/tmp/ccsw-v3.db")
    shutil.copyfile(src, tmp)
    c = sqlite3.connect(tmp)
    d = json.loads(c.execute("select settings_config from providers where id='cc-switch-open-code-go'").fetchone()[0])
    return (d["baseURL"].rstrip("/") + "/chat/completions",
            d["options"].get("apiKey") or d.get("apiKey"),
            d["headers"]["x-opencode-session"])


URL, KEY, SID = llm_cfg()


def call_llm(sysprompt, user, max_tokens=6000):
    body = json.dumps({"model": "deepseek-v4.1-flash",
                       "messages": [{"role": "system", "content": sysprompt},
                                    {"role": "user", "content": user}],
                       "max_tokens": max_tokens, "temperature": 0.1}).encode()
    req = urllib.request.Request(URL, data=body, method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + KEY,
                                          "x-opencode-session": SID,
                                          "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=220) as r:
        raw = json.loads(r.read().decode("utf-8"))["choices"][0]["message"]["content"]
    return parse_json(raw)


def parse_json(raw):
    raw = raw.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(raw)
    except Exception:
        m = re.search(r"\[[\s\S]*\]", raw)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                pass
    return []


def norm(s):
    return re.sub(r"\s+", "", s or "")


def chunk_pages(doc, start, chunk_chars, skip_pages):
    chunks, buf, pages = [], [], []
    size = 0
    for i in range(start - 1, doc.page_count):
        if (i + 1) in skip_pages:
            continue
        text = doc[i].get_text("text")
        if not text.strip():
            continue
        buf.append(text); pages.append(i + 1); size += len(text)
        if size >= chunk_chars:
            chunks.append(("\n".join(buf), pages[0], pages[-1]))
            buf, pages, size = [], [], 0
    if buf:
        chunks.append(("\n".join(buf), pages[0], pages[-1]))
    return chunks


def process(chunk, p1, p2, book):
    text, a, b = chunk, p1, p2
    nt = norm(text)
    try:
        arr = call_llm(SYS1, f"书名：{book}\n原文（PDF {p1}-{p2} 页）：\n{text[:11000]}")
    except Exception as e:
        return [], f"extract failed: {type(e).__name__}"
    if not isinstance(arr, list):
        return [], "not json array"
    valid = []
    for x in arr:
        if not isinstance(x, dict):
            continue
        term = str(x.get("term") or "").strip()
        definition = str(x.get("definition") or "").strip()
        evidence = str(x.get("evidence") or "").strip()
        if not (2 <= len(term) <= 30 and len(definition) >= 5 and len(evidence) >= 5):
            continue
        if norm(evidence) not in nt:      # 硬校验：必须是原文子串
            continue
        if norm(term) not in norm(evidence):  # 术语必须真的出现在证据句里
            continue
        valid.append(dict(term=term, definition=definition, evidence=evidence,
                          page=p1, source="semantic-llm", method="llm_chunk_evidence",
                          confidence=0.7))
    if not valid:
        return [], "no evidence-valid candidates"
    # 相关性复核（SciDef 指出的 over-generation 过滤）
    batch = [{"i": i, "term": x["term"], "definition": x["definition"],
              "evidence": x["evidence"][:400]} for i, x in enumerate(valid)]
    try:
        verdict = call_llm(SYS2, json.dumps(batch, ensure_ascii=False), max_tokens=3000)
    except Exception:
        verdict = []
    ok = {v.get("i") for v in verdict if isinstance(v, dict) and v.get("ok")} if isinstance(verdict, list) else set()
    return [x for i, x in enumerate(valid) if i in ok] if ok else [], ""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pdf", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--book", default="教材")
    ap.add_argument("--start-page", type=int, default=26)
    ap.add_argument("--chunk-chars", type=int, default=8000)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit-chunks", type=int, default=0)
    ap.add_argument("--skip-pages", default="")
    args = ap.parse_args()

    doc = fitz.open(str(args.pdf))
    skip = {int(x) for x in args.skip_pages.split(",") if x.strip()}
    chunks = chunk_pages(doc, args.start_page, args.chunk_chars, skip)
    if args.limit_chunks:
        chunks = chunks[: args.limit_chunks]
    print(f"chunks={len(chunks)} pages={doc.page_count} start={args.start_page}", flush=True)

    all_rows, errors = [], []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(process, c, p1, p2, args.book): (p1, p2)
                for c, p1, p2 in chunks}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                rows, err = f.result()
            except Exception as e:
                rows, err = [], f"{type(e).__name__}: {str(e)[:100]}"
            all_rows.extend(rows)
            if err:
                errors.append({"pages": futs[f], "error": err})
            if i % 10 == 0:
                print(f"  {i}/{len(chunks)} kept={len(all_rows)} errors={len(errors)}", flush=True)

    # 去重：术语归一化，保留 definition+evidence 最完整的一条
    best = {}
    for r in all_rows:
        k = norm(r["term"])
        if k not in best or len(r["definition"]) + len(r["evidence"]) > len(best[k]["definition"]) + len(best[k]["evidence"]):
            best[k] = r
    result = sorted(best.values(), key=lambda x: (x["page"], x["term"]))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.out.with_suffix(args.out.suffix + ".tmp")
    tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, args.out)
    epath = args.out.with_name(args.out.stem + "-errors.json")
    epath.write_text(json.dumps(errors, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"FINAL {len(result)} -> {args.out}; errors={len(errors)} -> {epath}")


if __name__ == "__main__":
    main()
