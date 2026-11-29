#!/usr/bin/env python3
"""把公网 strm 库镜像成 Jellyfin 专用库（内部 HTTP 地址）。

背景：
  Jellyfin（.NET）在容器里访问 Cloudflare 的 https://play.mossdock.autos 时
  TLS 握手会异常（unexpected EOF），但访问 Docker 网络内的
  http://mossdock-accelerator:8084 正常。Jellyfin 播放 strm 时是服务端代理，
  客户端并不直接访问 strm 里的地址，所以 Jellyfin 库用内部地址最稳。

  公网库 /Volumes/NAS/WebDAV/media 保持不动，VidHub / Infuse 继续用。

用法:
    python3 scripts/strm_jellyfin_mirror.py
    python3 scripts/strm_jellyfin_mirror.py --dry-run
"""
import json
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = json.loads((ROOT / 'site.json').read_text())
SECRET = site.get('play', {}).get('path_secret', '')
ACCEL_PORT = site.get('ports', {}).get('accel_play', 8084)

SRC = pathlib.Path('/Volumes/NAS/WebDAV/media')
DST = pathlib.Path('/Volumes/NAS/Apps/Jellyfin/media')
TARGET = f'http://mossdock-accelerator:{ACCEL_PORT}/{SECRET}'.rstrip('/')

# 只改写 [/<path_secret>]/d/<pickcode>/<文件名> 形态，避免误伤
PAT = re.compile(r'^https?://[^/]+(?:/[A-Za-z0-9]+)?(/d/[A-Za-z0-9]+/.+)$')


def main():
    dry = '--dry-run' in sys.argv
    if not SRC.is_dir():
        sys.exit(f'源目录不存在: {SRC}')
    # 保护：115 同步进行中时不要删镜像文件
    lock = pathlib.Path('/Volumes/NAS/Apps/strm-sync/sync.lock')
    if lock.exists() and not dry:
        sys.exit(f'检测到 strm 同步锁 {lock}，本次跳过，等同步结束后再跑')
    DST.mkdir(parents=True, exist_ok=True)
    seen = set()
    rewritten = copied = 0
    for src in SRC.rglob('*'):
        if not src.is_file() or src.name == '.DS_Store':
            continue
        rel = src.relative_to(SRC)
        dst = DST / rel
        seen.add(dst)
        if src.suffix.lower() == '.strm':
            raw = src.read_text(encoding='utf-8', errors='replace').strip()
            m = PAT.match(raw)
            if not m:
                if '--verbose' in sys.argv:
                    print(f'跳过（非 /d/ 形态）: {rel}')
                continue
            out = TARGET + m.group(1)
            old = dst.read_text(encoding='utf-8', errors='replace').strip() if dst.exists() else None
            if old != out:
                if not dry:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_text(out + '\n', encoding='utf-8')
                rewritten += 1
        else:
            if not dst.exists() or dst.stat().st_size != src.stat().st_size:
                if not dry:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                copied += 1

    dst_total = sum(1 for _ in DST.rglob('*.strm'))
    if not dry and dst_total > 100 and len(seen) < dst_total * 0.8:
        sys.exit(f'源库 strm 数量异常（源 {len(seen)} / 镜像 {dst_total}），疑似同步进行中，中止删除')

    removed = 0
    for dst in sorted(DST.rglob('*'), reverse=True):
        if dst.is_file() and dst not in seen:
            if not dry:
                dst.unlink()
            removed += 1
        elif dst.is_dir() and dst != DST:
            try:
                if not any(dst.iterdir()):
                    if not dry:
                        dst.rmdir()
            except OSError:
                pass

    print(f'{"[dry-run] " if dry else ""}strm 改写 {rewritten} 个，其他文件复制 {copied} 个，清理 {removed} 个 -> {DST}')


if __name__ == '__main__':
    main()
