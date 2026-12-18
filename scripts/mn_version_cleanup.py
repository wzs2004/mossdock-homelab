#!/usr/bin/env python3
"""清理 MarginNote 5 的自动保存「版本库」占用（BackupSnapshots_v4.sqlite + BackupStorage）。

只在 MarginNote 5 未运行时执行（打开时删它的库不安全）；MN 下次自动保存会重建。
主库 MarginNotes.sqlite 不动。由 mn_sync_watch.py 每轮调用，也可单独运行。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

DATA = Path.home() / 'Library/Containers/QReader.MarginStudy.easy/Data/Library/Private Documents/MN4NotebookDatabase/0'
LOG = Path('/tmp/mn_version_cleanup.log')


def mn_running():
    try:
        r = subprocess.run(['pgrep', '-f', '/Applications/MarginNote 5.app/Contents/MacOS/MarginNote 5'],
                           capture_output=True, text=True, timeout=5)
        return bool(r.stdout.strip())
    except Exception:
        return True  # 不确定时当运行中，宁可不删


def _du(p):
    try:
        if p.is_file():
            return p.stat().st_size
        total = 0
        for root, _, files in os.walk(p):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
        return total
    except OSError:
        return 0


def cleanup(force=False):
    if not force and mn_running():
        return {'ok': True, 'skipped': 'mn_running'}
    targets = [DATA / 'BackupSnapshots_v4.sqlite', DATA / 'BackupSnapshots_v4.sqlite-wal',
               DATA / 'BackupSnapshots_v4.sqlite-shm']
    freed = 0
    existed = False
    for p in targets:
        if p.exists():
            existed = True
            freed += _du(p)
            try:
                p.unlink()
            except OSError as e:
                return {'ok': False, 'error': f'{p.name}: {e}'}
    bs = DATA / 'BackupStorage'
    if bs.exists():
        existed = True
        freed += _du(bs)
        shutil.rmtree(bs, ignore_errors=True)
    if existed:
        try:
            with open(LOG, 'a', encoding='utf-8') as f:
                f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} cleared backup snapshots/storage freed={freed}\n')
        except OSError:
            pass
    return {'ok': True, 'cleared': existed, 'freed': freed}


if __name__ == '__main__':
    print(cleanup(force='--force' in __import__('sys').argv))
