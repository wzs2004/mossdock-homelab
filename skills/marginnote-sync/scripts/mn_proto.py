#!/usr/bin/env python3
"""MN5 .marginnotes 原型：生成可导入学习集 + 从本地库导出 JSON。只读/临时目录。

  python3 mn_proto.py build --out /tmp/test.marginnotes --toc oral/toc.json --defs oral/definitions.json
  python3 mn_proto.py read --db MarginNotes.sqlite --topic-title 口腔修复学 --out /tmp/export.json

原理：复制 MN5 导出的样例 .marginnotes（SQLite），改 ZTOPIC 标题/ID，
插入 ZTYPE=256（脑图节点）记录；注意层级编码尚未完全逆向，先用扁平节点验证导入。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import uuid
from pathlib import Path

TEMPLATE = Path.home() / "Library/Containers/QReader.MarginStudy.easy/Data/tmp/引导：你的第一个实验(2026-03-10-21-38-26).marginnotes"
_conn = sqlite3.connect(f"file:{TEMPLATE}?mode=ro", uri=True)
_NOTE_ENT = _conn.execute("select Z_ENT from ZBOOKNOTE limit 1").fetchone()[0]
_TOPIC_ENT = _conn.execute("select Z_ENT from ZTOPIC limit 1").fetchone()[0]
_conn.close()


def new_topic(conn, title):
    tid = str(uuid.uuid4()).upper()
    row = conn.execute("select * from ZTOPIC where Z_PK=1").fetchone()
    cols = [r[1] for r in conn.execute("pragma table_info(ZTOPIC)")]
    d = dict(zip(cols, row))
    d["ZTITLE"], d["ZTOPICID"], d["Z_PK"] = title, tid, 1
    d["Z_ENT"] = _TOPIC_ENT
    d["ZBOOKLIST"] = None
    for k in ("ZMINDLINKS","ZTAGLIST","ZDELNOTES","ZTHUMBNAILS","ZEVERNOTEID","ZEXPORTEVERNOTEID","ZFORUMID"):
        d[k] = None
    conn.execute("delete from ZTOPIC")
    conn.execute("insert into ZTOPIC (" + ",".join(cols) + ") values (" + ",".join("?" * len(cols)) + ")", [d[c] for c in cols])
    conn.execute("delete from ZBOOKNOTE")
    conn.execute("delete from ZBOOKCONFIG")
    return tid


def add_node(conn, topic_id, title, definition="", page=None, index=0, book_md5=""):
    cols = [r[1] for r in conn.execute("pragma table_info(ZBOOKNOTE)")]
    row = conn.execute("select * from ZBOOKNOTE where Z_PK=1").fetchone()
    template = dict(zip(cols, row)) if row else {}
    note_id = str(uuid.uuid4()).upper()
    d = {c: None for c in cols}
    d.update({
        "Z_PK": conn.execute("select coalesce(max(Z_PK),0)+1 from ZBOOKNOTE").fetchone()[0],
        "Z_ENT": _NOTE_ENT, "Z_OPT": 1,
        "ZTYPE": 256, "ZNOTEID": note_id, "ZTOPICID": topic_id,
        "ZNOTETITLE": title, "ZHIGHLIGHT_TEXT": definition or "",
        "ZNOTES_TEXT": "", "ZCHILDMAPNOTEID": "", "ZGROUPNOTEID": None,
        "ZMINDLINKS": None,
        "ZMINDPOS": ";;;900.000000,0.000000",
        "ZZINDEX": index,
        "ZSTARTPAGE": page, "ZENDPAGE": page,
        "ZBOOKMD5": book_md5 or template.get("ZBOOKMD5"),
        "ZNOTE_DATE": 819209548.0, "ZHIGHLIGHT_DATE": 819209548.0,
    })
    conn.execute("insert into ZBOOKNOTE (" + ",".join(cols) + ") values (" + ",".join("?" * len(cols)) + ")", [d[c] for c in cols])
    return note_id


def build(args):
    out = Path(args.out)
    shutil.copyfile(TEMPLATE, out)
    conn = sqlite3.connect(out)
    title = args.title or "口腔修复学 · PROBER 测试"
    tid = new_topic(conn, title)
    toc = json.loads(Path(args.toc).read_text(encoding="utf-8")) if args.toc else {"chapters": []}

    def walk(nodes, counter):
        for n in nodes:
            counter[0] += 1
            if counter[0] <= args.max_nodes:
                add_node(conn, tid, n.get("title", ""), "", n.get("page"), counter[0], "")
            walk(n.get("children") or [], counter)
    walk(toc.get("chapters") or [], [0])

    if args.defs and Path(args.defs).exists():
        defs = json.loads(Path(args.defs).read_text(encoding="utf-8"))
        for x in defs[: args.max_defs]:
            add_node(conn, tid, "名词：" + x["term"], x["definition"], x.get("page"), 1000 + defs.index(x), "")
    conn.commit()
    n = conn.execute("select count(*) from ZBOOKNOTE").fetchone()[0]
    conn.close()
    print(f"built {out}: topic={title!r} notes={n} size={out.stat().st_size}")


def read(args):
    p = Path(args.db)
    if p.suffix == ".sqlite":
        # 只读副本，避免锁
        tmp = Path("/tmp") / (p.name + ".readcopy")
        for suffix in ("", "-wal", "-shm"):
            src = Path(str(p) + suffix)
            if src.exists():
                shutil.copyfile(src, str(tmp) + suffix)
        p = tmp
    conn = sqlite3.connect(p)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("select Z_PK,ZTITLE,ZTOPICID from ZTOPIC where ZTITLE like ?", ("%" + args.topic_title + "%",)).fetchall()
    out = []
    for t in rows:
        notes = []
        for r in conn.execute("select ZNOTEID,ZNOTETITLE,ZHIGHLIGHT_TEXT,ZSTARTPAGE,ZTYPE,ZMINDPOS,ZGROUPNOTEID,ZZINDEX,ZNOTE_DATE from ZBOOKNOTE where ZTOPICID=? order by ZZINDEX", (t["ZTOPICID"],)):
            notes.append({k: r[k] for k in r.keys()})
        out.append({"title": t["ZTITLE"], "topicId": t["ZTOPICID"], "notes": notes})
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"read {len(out)} topics -> {args.out}; notes={sum(len(t['notes']) for t in out)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--out", required=True)
    b.add_argument("--toc")
    b.add_argument("--defs")
    b.add_argument("--title")
    b.add_argument("--max-nodes", type=int, default=20)
    b.add_argument("--max-defs", type=int, default=10)
    b.set_defaults(func=build)
    r = sub.add_parser("read")
    r.add_argument("--db", required=True)
    r.add_argument("--topic-title", required=True)
    r.add_argument("--out", required=True)
    r.set_defaults(func=read)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
