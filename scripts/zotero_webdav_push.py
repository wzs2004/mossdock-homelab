#!/usr/bin/env python3
"""把 Zotero 附件的最新本地文件推到 WebDAV（直接写 NAS 上 WebDAV root 的 zotero/ 目录）。

Zotero 的 WebDAV 存储约定（从 webdav.js 读出）：
  远程文件 <key>.zip 里装一个同名文件；<key>.prop 是
  <properties version="1"><mtime>毫秒时间戳</mtime><hash>md5</hash></properties>
用于在不依赖 Zotero 自动上传的情况下，保证云端与本地/Zotero DB 一致。
"""
from __future__ import annotations

import hashlib
import os
import time
import zipfile
from pathlib import Path

ZOTERO_DIR = Path('/Volumes/NAS/WebDAV/zotero')
ATTACH = {
    'oral-prosthodontics': {'key': '2F2DKQUQ', 'filename': '口腔修复学（学习站）.marginnotes'},
    'dental-materials': {'key': '9FXTY7VQ', 'filename': '牙科修复材料学（学习站）.marginnotes'},
}


def push(slug, mtime_ms=None):
    cfg = ATTACH[slug]
    src = Path.home() / 'Zotero/storage' / cfg['key'] / cfg['filename']
    data = src.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    mtime = int(mtime_ms if mtime_ms is not None else (os.path.getmtime(src) * 1000))
    ZOTERO_DIR.mkdir(parents=True, exist_ok=True)
    zpath = ZOTERO_DIR / (cfg['key'] + '.zip')
    tmpz = str(zpath) + '.tmp'
    with zipfile.ZipFile(tmpz, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(cfg['filename'], data)
    os.replace(tmpz, zpath)
    ppath = ZOTERO_DIR / (cfg['key'] + '.prop')
    tmp = str(ppath) + '.tmp'
    Path(tmp).write_text(f'<properties version="1"><mtime>{mtime}</mtime><hash>{md5}</hash></properties>', encoding='utf-8')
    os.replace(tmp, ppath)
    return {'slug': slug, 'key': cfg['key'], 'md5': md5, 'mtime': mtime, 'zip_size': zpath.stat().st_size}


if __name__ == '__main__':
    import sys
    for s in (sys.argv[1:] or ['oral-prosthodontics', 'dental-materials']):
        print(push(s))
