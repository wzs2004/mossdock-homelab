#!/usr/bin/env python3
"""把 toc.json 写入学习站 <slug>/toc.js，并可复制网页模板、更新 books.json。

纯标准库，只写文件，不改服务、不碰 Caddy。

用法：
  python3 build_study_site.py --toc toc.json --slug my-book \
      --library /Volumes/NAS/WebDAV/lr/study \
      --template /Volumes/NAS/WebDAV/lr/study/<existing-slug>/index.html

仅校验不写：
  python3 build_study_site.py --toc toc.json --slug my-book --check
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# 常见 OCR 残留：命中只警告，不阻断（有些学科 genuinely 会用到这些字）
SUSPICIOUS = ("第一农", "日求", "拾", "间题", "全属", "洞拾")


def walk(nodes, depth=1):
    for n in nodes:
        if not isinstance(n, dict):
            raise ValueError(f"非对象节点 @level {depth}: {n!r}")
        yield n, depth
        yield from walk(n.get("children", []), depth + 1)


def validate(toc, slug):
    problems, warnings = [], []
    if not isinstance(toc, dict):
        raise ValueError("toc.json 顶层必须是对象")
    if not toc.get("book"):
        problems.append("缺少 book")
    chapters = toc.get("chapters")
    if not isinstance(chapters, list) or not chapters:
        problems.append("chapters 为空或不是数组")
        return problems, warnings, 0, 0, {}

    nodes = list(walk(chapters))
    count = len(nodes)
    max_depth = max(d for _, d in nodes)
    per_level = {}
    for n, d in nodes:
        per_level[d] = per_level.get(d, 0) + 1
        if not str(n.get("title", "")).strip():
            problems.append(f"level {d} 存在空标题")
        if "目录" == str(n.get("title", "")).strip():
            problems.append("「目录」页本身被当成节点")
        p = n.get("page")
        if p is not None and (not isinstance(p, int) or p < 1):
            warnings.append(f"页码可疑: {p!r} @ {n.get('title')}")

    # 只检查节点标题，不看 notes（notes 里会写「intended fix: 拾→𬌗」这类说明，会误报）
    titles = [str(n.get("title", "")) for n, _ in nodes]
    for w in SUSPICIOUS:
        hits = [x for x in titles if w in x]
        if hits:
            warnings.append(f"可能残留 OCR 误字「{w}」@ {hits[:3]}，请人工核对")

    declared = (toc.get("stats") or {}).get("nodes")
    if declared is not None and declared != count:
        warnings.append(f"stats.nodes={declared} 与实际 {count} 不一致（脚本会重写）")
    return problems, warnings, count, max_depth, per_level


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--toc", required=True, type=Path, help="toc.json 路径")
    ap.add_argument("--slug", required=True, help="小写短横线英文，如 oral-prosthodontics")
    ap.add_argument("--library", type=Path, default=Path("/Volumes/NAS/WebDAV/lr/study"))
    ap.add_argument("--template", type=Path, help="可选的 index.html 模板（同书现有目录里的）")
    ap.add_argument("--check", action="store_true", help="只校验不写文件")
    args = ap.parse_args()

    if not SLUG_RE.match(args.slug):
        sys.exit(f"slug 不合法：{args.slug}（只允许小写字母数字与单个短横线）")
    toc = json.loads(args.toc.read_text(encoding="utf-8"))
    problems, warnings, count, max_depth, per_level = validate(toc, args.slug)

    print(f"节点 {count} / 最大深度 {max_depth} / 各层 {per_level}")
    for w in warnings:
        print(f"  ⚠ {w}")
    for p in problems:
        print(f"  ✗ {p}")
    if problems:
        sys.exit("校验未通过，未写任何文件")
    if args.check:
        print("校验通过（--check，未写文件）")
        return

    toc["stats"] = {"nodes": count, "max_depth": max_depth,
                    "per_level": {str(k): v for k, v in sorted(per_level.items())}}
    book_dir = args.library / args.slug
    book_dir.mkdir(parents=True, exist_ok=True)
    (book_dir / "toc.js").write_text(
        "// 由 skills/zotero-book-study/scripts/build_study_site.py 生成，勿手改\n"
        "window.BOOK_TOC = " + json.dumps(toc, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8")
    print("写入", book_dir / "toc.js")

    if args.template:
        if not args.template.is_file():
            sys.exit(f"模板不存在：{args.template}")
        dst = book_dir / "index.html"
        if args.template.resolve() == dst.resolve():
            print("模板与目标相同，跳过复制 →", dst)
        else:
            shutil.copyfile(args.template, dst)
            print("复制模板 →", dst)

    books_json = args.library / "books.json"
    books = json.loads(books_json.read_text(encoding="utf-8")) if books_json.exists() else []
    if not isinstance(books, list):
        sys.exit("books.json 顶层必须是数组")
    entry = {"slug": args.slug, "title": toc.get("book", ""),
             "edition": toc.get("edition", ""), "nodes": count,
             "updated": date.today().isoformat()}
    books = [b for b in books if isinstance(b, dict) and b.get("slug") != args.slug]
    books.append(entry)
    books_json.write_text(json.dumps(books, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("更新", books_json, "→", len(books), "本书")


if __name__ == "__main__":
    main()
