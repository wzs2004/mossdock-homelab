#!/usr/bin/env python3
"""把一本书的 toc + quiz 生成为 MN5 可导入的 .marginnotes（扁平节点 + 层级前缀）。"""
import argparse, json, shutil, sqlite3, sys, uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mn_proto import TEMPLATE, new_topic, add_node

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book-dir", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--quiz", help="quiz.json path")
    ap.add_argument("--out-dir", default="/Volumes/NAS/WebDAV/lr/study/mn")
    args = ap.parse_args()

    bd = Path(args.book_dir)
    toc = json.loads((bd / "toc.json").read_text(encoding="utf-8"))
    quiz_path = Path(args.quiz) if args.quiz else bd / "quiz.json"
    quiz = json.loads(quiz_path.read_text(encoding="utf-8")) if quiz_path.exists() else []
    out = Path(args.out_dir) / f"{args.slug}.marginnotes"
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TEMPLATE, out)
    conn = sqlite3.connect(out)
    topic_id = new_topic(conn, args.title)
    note_ids = []
    idx = 0
    def walk(nodes, level=1):
        nonlocal idx
        for n in nodes:
            idx += 1
            pref = "　" * (level - 1) + f"[{level}] "
            nid = add_node(conn, topic_id, pref + str(n.get("title", "")), "",
                           n.get("page"), idx, "")
            note_ids.append(nid)
            walk(n.get("children") or [], level + 1)
    walk(toc.get("chapters") or [])
    node_count = idx
    for i, q in enumerate(quiz):
        typ = q.get("type", "term")
        label = "名词解释" if typ == "term" else "简答题"
        nid = add_node(conn, topic_id, f"【{label}】{q.get('q','')}", str(q.get("a", "")),
                 q.get("page"), 10000 + i, "")
        note_ids.append(nid)
    conn.execute("update ZTOPIC set ZMINDLINKS=? where ZTOPICID=?", ("|".join(note_ids), topic_id))
    conn.commit()
    total = conn.execute("select count(*) from ZBOOKNOTE").fetchone()[0]
    conn.close()
    print(f"{args.slug}: toc_nodes={node_count} quiz={len(quiz)} total={total} size={out.stat().st_size/1e6:.2f}MB -> {out}")

if __name__ == "__main__":
    main()
