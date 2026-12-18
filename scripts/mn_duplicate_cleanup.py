#!/usr/bin/env python3
"""清理 MarginNote 5 里同一本书的多余同名笔记本（只留 ZDATE 最新且有 notes 的那一本）。

背景：从 Zotero 打开/重新导入 .marginnotes 时 MN 会新建同名本，不会覆盖；
watcher 读取时本来就按 ZDATE 最大取最新，但旧本会长期占用磁盘。这里在
MarginNote 5 未运行时，对匹配书名的同名（规范化标题相同）notebook 只保留最新
有内容的一本，删除其余 topic 及其 ZBOOKNOTE 记录。示例本/引导/BOOKMARKS 不匹配，
不会被删。删除前先备份主库；由 mn_sync_watch.py 每轮调用，也可单独运行。
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

DATA = Path.home() / 'Library/Containers/QReader.MarginStudy.easy/Data/Library/Private Documents/MN4NotebookDatabase/0'
DB = DATA / 'MarginNotes.sqlite'
LOG = Path('/tmp/mn_duplicate_cleanup.log')
BACKUP_DIR = Path('/tmp/mn_dup_cleanup_backup')
BOOKS = {
    'oral-prosthodontics': {'match': ['口腔修复学', '口腔修复']},
    'dental-materials': {'match': ['牙科修复材料学', '牙科材料学', '牙科修复材料']},
}
BAD = ('prober', 'test', '测试', '引导')


def norm(s):
    return ''.join(ch for ch in str(s or '') if ch.isalnum())


def mn_running():
    try:
        r = subprocess.run(['pgrep', '-f', '/Applications/MarginNote 5.app/Contents/MacOS/MarginNote 5'],
                           capture_output=True, text=True, timeout=5)
        return bool(r.stdout.strip())
    except Exception:
        return True  # 不确定时当运行中，宁可不删


def _log(msg):
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {msg}\n')
    except OSError:
        pass


def _backup():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = time.strftime('%Y%m%d-%H%M%S')
    dst = BACKUP_DIR / ts
    dst.mkdir(parents=True, exist_ok=True)
    for suffix in ('', '-wal', '-shm'):
        src = Path(str(DB) + suffix)
        if src.exists():
            shutil.copyfile(src, dst / ('MarginNotes.sqlite' + suffix))
    # 备份只留最近 2 份，避免每次重复清理把 /tmp 越攒越大
    try:
        dirs = sorted([d for d in BACKUP_DIR.iterdir() if d.is_dir() and d.name[:8].isdigit()], key=lambda x: x.name)
        for old in dirs[:-2]:
            shutil.rmtree(old, ignore_errors=True)
    except OSError:
        pass
    return dst


def plan(conn):
    """返回 [(slug, title_norm, keep_row, [delete_rows...])]，只挑同名重复项。"""
    rows = []
    for r in conn.execute('SELECT Z_PK, ZTITLE, ZDATE, ZTOPICID FROM ZTOPIC ORDER BY Z_PK'):
        rows.append({'pk': r[0], 'title': r[1] or '', 'zdate': float(r[2] or 0), 'tid': r[3]})
    counts = {r[0]: r[1] for r in conn.execute('SELECT ZTOPICID, COUNT(*) FROM ZBOOKNOTE GROUP BY ZTOPICID')}
    for r in rows:
        r['notes'] = int(counts.get(r['tid'], 0))
    plans = []
    for slug, cfg in BOOKS.items():
        groups = {}
        for r in rows:
            nt = norm(r['title'])
            if not nt or any(bad in nt.lower() for bad in BAD):
                continue
            if not any(norm(k) in nt for k in cfg['match']):
                continue
            groups.setdefault(nt, []).append(r)
        for nt, items in groups.items():
            with_notes = [x for x in items if x['notes'] > 0]
            if not with_notes:
                continue
            keep = max(with_notes, key=lambda x: x['zdate'])
            dels = [x for x in items if x['pk'] != keep['pk']]
            if dels:
                plans.append((slug, nt, keep, dels))
    return plans


def cleanup(dry_run=False):
    if mn_running():
        return {'ok': True, 'skipped': 'mn_running'}
    if not DB.exists():
        return {'ok': True, 'skipped': 'db_missing'}
    conn = sqlite3.connect(str(DB))
    try:
        plans = plan(conn)
        if not plans:
            return {'ok': True, 'changed': False, 'deleted': 0}
        summary = [{'slug': s, 'title': k['title'], 'keep_pk': k['pk'], 'keep_notes': k['notes'],
                    'delete_pks': [d['pk'] for d in ds]} for s, _, k, ds in plans]
        if dry_run:
            return {'ok': True, 'dry_run': True, 'plans': summary}
        bdir = _backup()
        for slug, nt, keep, dels in plans:
            for d in dels:
                conn.execute('DELETE FROM ZBOOKNOTE WHERE ZTOPICID=?', (d['tid'],))
                conn.execute('DELETE FROM ZTOPIC WHERE ZTOPICID=?', (d['tid'],))
        conn.commit()
        _log(f'deleted duplicates {summary} backup={bdir}')
        return {'ok': True, 'changed': True, 'deleted': sum(len(x[3]) for x in plans),
                'plans': summary, 'backup': str(bdir)}
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        _log(f'ERROR {type(e).__name__}: {e}')
        return {'ok': False, 'error': f'{type(e).__name__}: {e}'}
    finally:
        conn.close()


if __name__ == '__main__':
    r = cleanup(dry_run='--dry-run' in sys.argv)
    print(r)
    sys.exit(0 if r.get('ok') else 1)
