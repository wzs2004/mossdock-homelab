#!/usr/bin/env python3
"""MarginNote 5 本地库 → 学习站同步 JSON（只读 MN 库，不写回）。

每 N 秒（默认 10）：
  1. 把 MarginNotes.sqlite(+ -wal -shm) 复制到临时目录再读，避免锁库；
  2. 按 topic 标题匹配每本书对应的 notebook（如「口腔修复学」「牙科修复材料学」）；
  3. 解析脑图节点树（ZMINDLINKS 是管道分隔的子节点 ZNOTEID）与卡片文本；
  4. 与上次快照比较，有变化就原子写 /Volumes/NAS/Apps/study-progress/mn/<slug>.json
     （study-api 的 GET /mn/<slug> 直接读这个文件，网站也从它取数）。

用法：
  python3 scripts/mn_sync_watch.py --watch          # 常驻（nohup ... > /tmp/mn_sync_watch.log 2>&1 &）
  python3 scripts/mn_sync_watch.py --once
  python3 scripts/mn_sync_watch.py --test-title 引导 --out /tmp/mn-sync-test.json   # 拿样例验证解析
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import tempfile
import time
import sys
from datetime import datetime
from pathlib import Path

MN_DB = Path.home() / 'Library/Containers/QReader.MarginStudy.easy/Data/Library/Private Documents/MN4NotebookDatabase/0/MarginNotes.sqlite'
OUT_DIR = Path('/Volumes/NAS/Apps/study-progress/mn')
BOOKS = {
    'oral-prosthodontics': {'title': '口腔修复学', 'match': ['口腔修复学', '口腔修复']},
    'dental-materials': {'title': '牙科修复材料学', 'match': ['牙科修复材料学', '牙科材料学', '牙科修复材料']},
}
CORE_DATA_EPOCH = 978307200  # 2001-01-01
POLL = 60
SN_SITE = Path('/tmp/study-sync-snap')  # 临时快照目录；用完即删，不在网站目录留 .marginnotes
sys.path.insert(0, str(Path(__file__).resolve().parent))


def as_text(v):
    if isinstance(v, (bytes, bytearray)):
        return v.decode('utf-8', 'ignore')
    return str(v or '')


def norm(s):
    return ''.join(ch for ch in as_text(s) if ch.isalnum())


def read_db_copy(db_path):
    """复制 DB+WAL 到临时目录再打开，返回 sqlite3 连接（调用方负责关闭与清理目录）。"""
    tmp = tempfile.mkdtemp(prefix='mn-sync-')
    for suffix in ('', '-wal', '-shm'):
        src = Path(str(db_path) + suffix)
        if src.exists():
            shutil.copyfile(src, os.path.join(tmp, 'MarginNotes.sqlite' + suffix))
    conn = sqlite3.connect(os.path.join(tmp, 'MarginNotes.sqlite'))
    conn.row_factory = sqlite3.Row
    return conn, tmp


def note_text(n):
    # 笔记正文（答案/说明）只取 ZNOTES_TEXT；ZHIGHLIGHT_TEXT 存 PDF 摘录/标题，不能当正文
    return (as_text(n.get('ZNOTES_TEXT')) or '').strip()


def note_highlight(n):
    raw = as_text(n.get('ZHIGHLIGHT_TEXT')).strip()
    if raw.startswith('marginnote4app://') or raw.startswith('bplist'):
        return None
    return raw or None


CARD_TITLE_PREFIXES = (
    ('term', ('名词：', '名词:', '术语：', '术语:', '名解：', '名解:')),
    ('short', ('简答：', '简答:', '问答：', '问答:', '思考：', '思考:')),
)


def split_card_prefix(title):
    """兼容旧库标题前缀，返回 (term/short/None, 去前缀标题)。"""
    title = (title or '').strip()
    for kind, prefixes in CARD_TITLE_PREFIXES:
        for pre in prefixes:
            if title.startswith(pre):
                return kind, title[len(pre):].strip()
    return None, title


EXPLAIN_TITLE_PREFIXES = ('解释：', '解释:')
EXPLAIN_LINK_RE = re.compile(r'\n*\[解释[^\]]*\]\(marginnote4app://note/([0-9A-Fa-f-]{36})\)\s*$')


def strip_explain_marker(text):
    """卡片正文末尾的 `[解释](marginnote4app://note/<解释note>)` 不当作解释正文。"""
    text = as_text(text)
    m = EXPLAIN_LINK_RE.search(text)
    if m:
        return text[:m.start()].rstrip(), m.group(1).upper()
    return text, None


def build_book(conn, topic_ids):
    """把一个或多个 topic 下的笔记解析成 nodes / cards / explains。"""
    notes, nodes, cards, explains = {}, [], [], []
    for tid in topic_ids:
        for r in conn.execute('SELECT * FROM ZBOOKNOTE WHERE ZTOPICID=? ORDER BY Z_PK', (tid,)):
            notes[r['ZNOTEID']] = dict(r)
    # 父子关系：A.ZMINDLINKS 里管道分隔的 ZNOTEID 是 A 的子节点
    parent = {}
    for nid, n in notes.items():
        for ch in [x for x in (n.get('ZMINDLINKS') or '').split('|') if x.strip()]:
            parent[ch.strip()] = nid
    # MN 原生「目录→转化成脑图」结构：目录节点 ZTYPE=6（ZZINDEX=20480），父子也在
    # ZMINDLINKS；它们的父节点是目录根 note（ZTYPE=256、ZZINDEX=4096、标题=文档名）。
    # 根 note 不能混进网站 nodes；目录节点同级顺序取父节点 ZMINDLINKS 里的位置。
    # 必须带 ZSTARTPAGE：ZTYPE=6 一码两用，旧版物质卡也是 ZTYPE=6（ZZINDEX=150000+i、
    # annotation22、无页码），只凭 ZTYPE 会把物质卡误当目录。原生目录 ZZINDEX 实测
    # 20480（新建目录根时）或 16384（挂在已有子脑图根下时），故不锁定 20480。
    toc_nids = {nid for nid, n in notes.items()
                if int(n.get('ZTYPE') or 0) == 6 and n.get('ZSTARTPAGE') is not None}
    toc_roots = {parent[nid] for nid in toc_nids
                 if parent.get(nid) in notes and int(notes[parent[nid]].get('ZTYPE') or 0) != 6}
    toc_order = {}
    for nid in toc_nids:
        pid = parent.get(nid)
        if pid and pid in notes:
            sibs = [x.strip() for x in as_text(notes[pid].get('ZMINDLINKS')).split('|') if x.strip()]
            if nid in sibs:
                toc_order[nid] = sibs.index(nid)

    def used(n):
        if n.get('ZTYPE') in (3, 4):  # 3=页码定位辅助 4=分组辅助
            return False
        return bool(n.get('ZNOTETITLE') or note_text(n) or n.get('ZNOTES'))

    GROUP_TITLES = ('名词解释', '简答题', '物质')
    # 解释 note：标题「解释：…」且挂在某张卡下面的子节点（不当作卡片/目录节点）
    ex_notes = {
        nid: n for nid, n in notes.items()
        if as_text(n.get('ZNOTETITLE')).strip().startswith(EXPLAIN_TITLE_PREFIXES)
        and parent.get(nid) in notes
        and as_text(notes[parent[nid]].get('ZNOTETITLE')).strip() not in GROUP_TITLES
    }

    def group_of(nid):
        anc, seen = parent.get(nid), set()
        while anc and anc in notes and anc not in seen:
            at = as_text(notes[anc].get('ZNOTETITLE')).strip()
            if at == '名词解释':
                return 'term'
            if at == '简答题':
                return 'short'
            if at == '物质':
                return 'material'
            seen.add(anc)
            anc = parent.get(anc)
        return None

    for nid, n in notes.items():
        if nid in ex_notes:
            continue
        if nid in toc_roots:
            continue  # 目录根 note（标题=文档名）只做结构容器，不入 nodes/cards
        if not used(n):
            continue
        title = as_text(n.get('ZNOTETITLE')).strip()
        body = note_text(n)
        excerpt = note_highlight(n)
        # 只做分组的空根（名词解释/简答题）不进网站目录，也不当作题库卡片
        if title in GROUP_TITLES and not body:
            continue
        if body.startswith('marginnote4app://'):
            body = ''
        if not title:
            first = (body or as_text(n.get('ZNOTES'))).strip().splitlines()[0] if (body or as_text(n.get('ZNOTES'))) else ''
            title = first[:40]
        page = n.get('ZSTARTPAGE') if (n.get('ZSTARTPAGE') or 0) < 100000 else None
        ts = n.get('ZNOTE_DATE') or 0
        updated = int(CORE_DATA_EPOCH + float(ts)) if ts else 0
        pid = parent.get(nid)
        if pid not in notes:
            pid = None
        if pid in toc_roots:
            pid = None  # 顶层目录节点：父是目录根 note，输出时视为根，树结构与 PDF 书签一致
        # 卡片类型：优先旧标题前缀；否则按所在子脑图根（名词解释/简答题）判定，
        # 不再依赖 ZTYPE=5（新导入本里 MN 可能先把卡片留成 ZTYPE=256）
        t, card_title = split_card_prefix(title)
        if t is None:
            g = group_of(nid)
            if g:
                t = g
            elif int(n.get('ZTYPE') or 0) == 5:
                t = 'term' if as_text(n.get('ZHIGHLIGHT_STYLE')).rstrip().endswith('20') else 'short'
            else:
                t = 'note'
        else:
            title = card_title
        content = body or as_text(n.get('ZNOTES')).strip()
        if not content and t == 'material':
            # 物质卡经 MN 重存后正文会落到摘录文本（ZHIGHLIGHT_TEXT），与黄色术语卡不同
            content = excerpt or ''
        if content.startswith('marginnote4app://') or content.startswith('bplist'):
            content = ''
        explain_id = None
        is_card = t in ('term', 'short', 'material')
        if is_card:
            content, explain_id = strip_explain_marker(content)
            card_title = card_title or content[:40] or title
            cards.append({'id': nid, 'type': t, 'q': card_title, 'a': content,
                          'page': page, 'parent': pid, 'source': 'marginnote',
                          'evidence': excerpt, 'updatedAt': updated, 'deleted': False})
            continue
        nodes.append({'id': nid, 'parent': pid, 'title': title, 'page': page,
                      'type': int(n.get('ZTYPE') or 0),
                      'order': toc_order.get(nid, int(n.get('ZZINDEX') or 0)),
                      'updatedAt': updated, 'highlight': excerpt})
        if content:
            # 用户在 MN 里另写的普通笔记仍保留为 note 型卡片（不进名词/简答题库）
            cards.append({'id': nid, 'type': t, 'q': title, 'a': content,
                          'page': page, 'parent': pid, 'source': 'marginnote',
                          'evidence': excerpt, 'updatedAt': updated, 'deleted': False})

    for nid, n in ex_notes.items():
        pid = parent.get(nid)
        page = n.get('ZSTARTPAGE') if (n.get('ZSTARTPAGE') or 0) < 100000 else None
        ts = n.get('ZNOTE_DATE') or 0
        updated = int(CORE_DATA_EPOCH + float(ts)) if ts else 0
        sp = as_text(n.get('ZSTARTPOS')).strip() or None
        ep = as_text(n.get('ZENDPOS')).strip() or None
        explains.append({
            'id': nid, 'cardId': pid,
            'title': as_text(n.get('ZNOTETITLE')).strip(),
            # MN 导入后的黄色摘录 note 可能把 ZNOTES_TEXT 清空，此时正文退到摘录文本
            'text': note_text(n) or (note_highlight(n) or ''), 'highlight': note_highlight(n),
            'page': page, 'start': sp, 'end': ep,
            'located': bool(page and sp and ep),
            'updatedAt': updated,
        })
    ex_by_card = {e['cardId']: e['id'] for e in explains}
    for c in cards:
        eid = c.get('explainId') or ex_by_card.get(c['id'])
        if eid:
            c['explainId'] = eid
    nodes = [n for n in nodes if not str(n.get('title') or '').startswith(('名词：', '简答：', '术语：', '问答：'))]
    nodes.sort(key=lambda x: (x['page'] or 0, x['order']))
    explains.sort(key=lambda x: (x['page'] or 0, x['updatedAt'] or 0, x['id']))
    return nodes, cards, explains


def sync_bytes(conn, matches):
    conn.row_factory = sqlite3.Row
    topics = []
    for r in conn.execute('SELECT ZTITLE, ZTOPICID, ZDATE FROM ZTOPIC'):
        nt = norm(r['ZTITLE'])
        if any(bad in nt.lower() for bad in ('prober', 'test', '测试', '引导')):
            continue
        if any(norm(k) in nt for k in matches):
            if conn.execute('SELECT COUNT(*) FROM ZBOOKNOTE WHERE ZTOPICID=?', (r['ZTOPICID'],)).fetchone()[0] == 0:
                continue
            topics.append(dict(r))
    # 同名多本时取最近导入的那本（ZDATE），避免多本重复合并；用户删旧本后自动切到剩下的
    topics.sort(key=lambda t: t.get('ZDATE') or 0, reverse=True)
    topics = topics[:1]
    nodes, cards, explains, titles, dates = [], [], [], [], []
    for t in topics:
        ns, cs, xs = build_book(conn, [t['ZTOPICID']])
        # 同一 topic 合并（一般一本书一个 notebook）
        nodes += ns
        cards += cs
        explains += xs
        titles.append(t['ZTITLE'])
        for c in conn.execute('SELECT MAX(ZNOTE_DATE) m FROM ZBOOKNOTE WHERE ZTOPICID=?', (t['ZTOPICID'],)):
            if c['m']:
                dates.append(c['m'])
    return nodes, cards, explains, titles, dates


def write_sync(slug, nodes, cards, explains, titles, dates, out_dir):
    prev = None
    p = out_dir / (slug + '.json')
    if p.exists():
        try:
            prev = json.loads(p.read_text(encoding='utf-8'))
        except Exception:
            prev = None
    ts = int(time.time())
    data = {
        'schema': 'mn-sync/1',
        'book': slug,
        'notebookTitle': titles[0] if len(titles) == 1 else ' / '.join(titles),
        'notebooks': titles,
        'updatedAt': ts,
        'mnUpdatedAt': int(CORE_DATA_EPOCH + max(dates)) if dates else 0,
        'source': 'marginnote',
        'nodes': nodes,
        'cards': cards,
        'explains': explains,
        'stats': {'notes': len(nodes), 'cards': len(cards), 'explains': len(explains), 'materials': sum(1 for c in cards if c.get('type') == 'material')},
    }
    # 内容未变：不动文件（updatedAt 也不刷）
    sig_fields = ('notebookTitle', 'nodes', 'cards', 'explains', 'mnUpdatedAt')
    if prev and all(prev.get(k) == data.get(k) for k in sig_fields):
        return False, prev
    day = datetime.now().strftime('%Y%m%d')
    bak = out_dir / f'{slug}.{day}.bak.json'
    if prev is not None and not bak.exists():
        try:
            shutil.copyfile(p, bak)
        except Exception:
            pass
    tmp = str(p) + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)
    return True, data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--watch', action='store_true')
    ap.add_argument('--once', action='store_true')
    ap.add_argument('--interval', type=int, default=POLL)
    ap.add_argument('--maintenance-interval', type=int, default=600,
                    help='版本库/同名旧本清理的最小间隔秒数（默认 10 分钟；只在 MN 未运行时做）')
    ap.add_argument('--db', default=str(MN_DB))
    ap.add_argument('--out-dir', default=str(OUT_DIR))
    ap.add_argument('--test-title', default=None, help='拿匹配该标题的 notebook 做解析验证')
    ap.add_argument('--out', default=None, help='配合 --test-title 的输出 JSON')
    args = ap.parse_args()

    if args.test_title:
        conn, tmp = read_db_copy(args.db)
        try:
            nodes, cards, explains, titles, dates = sync_bytes(conn, [args.test_title])
        finally:
            conn.close()
            shutil.rmtree(tmp, ignore_errors=True)
        out = {'schema': 'mn-sync/1', 'notebookTitle': titles, 'updatedAt': int(time.time()),
               'nodes': nodes, 'cards': cards, 'explains': explains,
               'stats': {'notes': len(nodes), 'cards': len(cards), 'explains': len(explains)}}
        Path(args.out or '/tmp/mn-sync-test.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
        print(f"test title={args.test_title!r}: notebooks={titles} nodes={len(nodes)} cards={len(cards)} explains={len(explains)}")
        return

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    last_stat = {}
    seen_state = {}
    print(f'[mn-sync] watching {args.db} every {args.interval}s -> {out_dir}', flush=True)
    last_maint = float('-inf')
    while True:
        try:
            st = os.stat(args.db)
            sig = (st.st_mtime_ns, st.st_size, os.stat(str(args.db) + '-wal').st_mtime_ns)
        except FileNotFoundError:
            print('[mn-sync] db not found, waiting…', flush=True)
            sig = None
        if sig != last_stat and sig is not None:
            last_stat = sig
            try:
                conn, tmp = read_db_copy(args.db)
                try:
                    for slug, cfg in BOOKS.items():
                        nodes, cards, explains, titles, dates = sync_bytes(conn, cfg['match'])
                        if not titles or not (nodes or cards):
                            msg = 'no notebook matching' if not titles else f'notebooks={titles} empty (no notes)'
                            msg = msg if not titles else f'{msg} -> skipped'
                            if seen_state.get(slug) != msg:
                                print(f'[mn-sync] {slug}: {msg}', flush=True)
                                seen_state[slug] = msg
                            continue
                        changed, data = write_sync(slug, nodes, cards, explains, titles, dates, out_dir)
                        msg = f'notebooks={titles} nodes={len(nodes)} cards={len(cards)} explains={len(explains)} changed={changed}'
                        if seen_state.get(slug) != msg:
                            print(f'[mn-sync] {slug}: {msg}', flush=True)
                            seen_state[slug] = msg
                        if changed:
                            try:
                                import mn_build, zotero_mn_writeback
                                SN_SITE.mkdir(parents=True, exist_ok=True)
                                snap = SN_SITE / (slug + '.marginnotes')
                                tmp = str(snap) + '.tmp'
                                st = mn_build.build_from_mn(slug, out_dir / (slug + '.json'), tmp)
                                os.replace(tmp, snap)
                                for suffix in ('-wal', '-shm'):
                                    try:
                                        os.unlink(tmp + suffix)
                                    except OSError:
                                        pass
                                rec = zotero_mn_writeback.update_from_snapshot(slug, snap)
                                try:
                                    snap.unlink(missing_ok=True)
                                except Exception:
                                    pass
                                print(f'[mn-sync] {slug}: writeback snapshot nodes={st["nodes"]} cards={st["cards"]} zotero={rec}', flush=True)
                            except Exception as e:
                                print(f'[mn-sync] {slug}: writeback ERROR {type(e).__name__}: {e}', flush=True)
                finally:
                    conn.close()
                    shutil.rmtree(tmp, ignore_errors=True)
            except Exception as e:
                print(f'[mn-sync] ERROR {type(e).__name__}: {e}', flush=True)
        # 低频维护（默认每 10 分钟一次，不在每轮轮询里重复打开数据库/删文件）：
        # 1) 清理 MN 自动保存版本库（仅当 MN 未运行；MN 会自动重建）
        # 2) 同名旧本清理：从 Zotero 打开/重新导入会新建同名本，只在 MN 未运行时
        #    保留每本书 ZDATE 最新且有内容的那一本，删掉其余重复本（示例本不匹配）。
        now_m = time.monotonic()
        if args.maintenance_interval > 0 and now_m - last_maint >= args.maintenance_interval:
            last_maint = now_m
            try:
                import mn_version_cleanup
                mn_version_cleanup.cleanup()
            except Exception:
                pass
            try:
                import mn_duplicate_cleanup
                r = mn_duplicate_cleanup.cleanup()
                if r.get('changed') and seen_state.get('__dups__') != str(r):
                    print(f'[mn-sync] duplicate cleanup: {r}', flush=True)
                    seen_state['__dups__'] = str(r)
            except Exception as e:
                print(f'[mn-sync] duplicate cleanup ERROR {type(e).__name__}: {e}', flush=True)
        if not args.watch:
            break
        time.sleep(args.interval)


if __name__ == '__main__':
    main()
