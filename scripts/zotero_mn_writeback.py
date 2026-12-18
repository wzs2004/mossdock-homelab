#!/usr/bin/env python3
"""把 MN 快照 .marginnotes 回写到 Zotero 附件（本地 API 上传，走同一附件 key）。

流程：
  1. 快照文件 md5 vs Zotero storage 里当前文件 md5，相同则跳过；
  2. 本地 API authorize（If-Match 当前 md5）→ multipart 上传 → register；
     Zotero 更新 attachmentSyncedHash / modificationTime，随后同步会把它当改动上传；
  3. 可选触发同步（AppleScript 点「与 zotero.org 同步」）；
  4. 记录到 /Volumes/NAS/Apps/study-progress/mn/zotero-writeback.json。

用法（独立测试）：
  python3 scripts/zotero_mn_writeback.py --slug oral-prosthodontics --file /path/to/x.marginnotes [--no-sync]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HOME = Path.home()
BASE = 'http://127.0.0.1:23119'
KEYFILE = HOME / '.dsh/bot/workspace/tools/.zotero_local_key'
SIDFILE = HOME / '.dsh/bot/workspace/tools/.zotero_local_sid'
ATTACH = {
    'oral-prosthodontics': {'key': '2F2DKQUQ', 'filename': '口腔修复学（学习站）.marginnotes'},
    'dental-materials': {'key': '9FXTY7VQ', 'filename': '牙科修复材料学（学习站）.marginnotes'},
}
RECORD = Path('/Volumes/NAS/Apps/study-progress/mn/zotero-writeback.json')


def creds():
    try:
        return KEYFILE.read_text().strip(), SIDFILE.read_text().strip()
    except OSError:
        return '', ''


def _headers(key, sid, extra=None, ctype=None):
    h = {'Zotero-API-Key': key, 'Zotero-Server-ID': sid, 'Zotero-API-Version': '3'}
    if ctype:
        h['Content-Type'] = ctype
    if extra:
        h.update(extra)
    return h


def _call(method, path, data=None, headers=None, timeout=120):
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode('utf-8', 'ignore')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'ignore')


def trigger_sync():
    """AppleScript 点 Zotero 工具栏「与 zotero.org 同步」。

    Zotero 进程还在但主窗口关闭/不可用时，window 1 会报无效索引；先激活 Zotero
    打开窗口再重试一次。失败只记日志，不影响 WebDAV 直推与本地附件回写。
    """
    script = ('tell application "System Events" to tell process "Zotero" '
              'to click button "与 zotero.org 同步" of UI element 1 of window 1')
    try:
        r = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=20)
        if r.returncode == 0:
            return True, ''
        first_err = (r.stderr or r.stdout or '').strip()[:200]
        # 尝试激活 Zotero 打开主窗口后重试一次
        try:
            subprocess.run(['osascript', '-e', 'tell application "Zotero" to activate'],
                           capture_output=True, text=True, timeout=15)
            time.sleep(2)
        except Exception:
            pass
        r2 = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=20)
        if r2.returncode == 0:
            return True, ''
        return False, ((r2.stderr or r2.stdout or '').strip()[:200] or first_err)
    except Exception as e:
        return False, f'{type(e).__name__}: {e}'


def update_from_snapshot(slug, snapshot_path, do_sync=True):
    key, sid = creds()
    if not key:
        return {'ok': False, 'error': 'zotero local creds missing'}
    cfg = ATTACH[slug]
    data = Path(snapshot_path).read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    dest = HOME / 'Zotero/storage' / cfg['key'] / cfg['filename']
    cur_md5 = None
    if dest.exists():
        cur_md5 = hashlib.md5(dest.read_bytes()).hexdigest()
    if cur_md5 == md5:
        return {'ok': True, 'skipped': 'unchanged', 'md5': md5, 'attachment': cfg['key']}
    if not cur_md5:
        # 附件文件不在 storage：直接写文件（少见）
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = str(dest) + '.tmp'
        open(tmp, 'wb').write(data)
        os.replace(tmp, dest)
        return {'ok': True, 'skipped': 'direct_file_write', 'md5': md5, 'attachment': cfg['key']}
    mtime_ms = int(time.time() * 1000)
    form = urllib.parse.urlencode({
        'md5': md5, 'filename': cfg['filename'], 'filesize': len(data),
        'mtime': mtime_ms, 'params': '1'}).encode()
    s, b = _call('POST', f"/api/users/0/items/{cfg['key']}/file?params=1", form,
                 _headers(key, sid, {'If-Match': f'"{cur_md5}"'}, 'application/x-www-form-urlencoded'))
    if s != 200:
        return {'ok': False, 'error': f'authorize {s} {b[:200]}', 'md5': md5, 'attachment': cfg['key']}
    info = json.loads(b)
    upkey = info['uploadKey']
    boundary = '----zoteroWB' + upkey[:8]
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{cfg["filename"]}"\r\n'
            'Content-Type: application/octet-stream\r\n\r\n').encode() + data + b'\r\n' + \
           f'--{boundary}--\r\n'.encode()
    s, b = _call('POST', info['url'].replace(BASE, ''), body,
                 _headers(key, sid, {'Content-Type': f'multipart/form-data; boundary={boundary}'}))
    if s not in (200, 201):
        return {'ok': False, 'error': f'upload {s} {b[:200]}', 'md5': md5, 'attachment': cfg['key']}
    s, b = _call('POST', f"/api/users/0/items/{cfg['key']}/file",
                 urllib.parse.urlencode({'upload': upkey}).encode(),
                 _headers(key, sid, {'If-Match': f'"{cur_md5}"'}, 'application/x-www-form-urlencoded'))
    if s != 204:
        return {'ok': False, 'error': f'register {s} {b[:200]}', 'md5': md5, 'attachment': cfg['key']}
    # 同时直接推到 WebDAV 云端（Zotero 未必会自动上传新版本；云端 zip+prop 与本地一致）
    try:
        import zotero_webdav_push
        wd = zotero_webdav_push.push(slug, mtime_ms=mtime_ms)
    except Exception as e:
        wd = {'error': f'{type(e).__name__}: {e}'}
    rec = {'ok': True, 'slug': slug, 'attachment': cfg['key'], 'md5': md5, 'size': len(data),
           'prev_md5': cur_md5, 'updatedAt': int(time.time()), 'webdav': wd, 'syncTriggered': False}
    if do_sync:
        ok, msg = trigger_sync()
        rec['syncTriggered'] = ok
        if not ok:
            rec['syncMsg'] = msg
    try:
        old = json.loads(RECORD.read_text(encoding='utf-8')) if RECORD.exists() else {}
    except Exception:
        old = {}
    old[slug] = rec
    RECORD.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(RECORD) + '.tmp'
    json.dump(old, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, RECORD)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--slug', required=True, choices=sorted(ATTACH))
    ap.add_argument('--file', required=True)
    ap.add_argument('--no-sync', action='store_true')
    a = ap.parse_args()
    print(json.dumps(update_from_snapshot(a.slug, a.file, do_sync=not a.no_sync), ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
