#!/usr/bin/env python3
"""把 115-Desktop 生成的 strm 里的本地地址，改写成公网可访问的 302 解析地址。

115-Desktop 的「生成 STRM」写出来的是 http://<内网IP>:11500/d/<pickcode>/<文件名>，
这个地址出了局域网就打不开。本脚本把它改写成

    https://<play 域名>/<path_secret>/d/<pickcode>/<文件名>

视频本体不会经过这台机器：播放器拿到 302 后直连 115 CDN，所以 4K 也不吃本机带宽。

用法:
    python3 scripts/strm_relink.py                 # 改写默认目录
    python3 scripts/strm_relink.py /path/to/media  # 指定目录
    python3 scripts/strm_relink.py --dry-run       # 只看会改什么
    python3 scripts/strm_relink.py --local http://192.168.0.106:11500   # 指定要被替换的地址

幂等：已经是公网地址的文件不会被重复改。建议配合定时任务，在 115-Desktop
定时生成 strm 之后跑一次。
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = json.loads((ROOT / 'site.json').read_text())
D, P = site['domains'], site['ports']

PLAY = site.get('play', {})
PUBLIC_HOST = PLAY.get('public_host') or D.get('play_tunnel') or f"play.{D['base']}"
SECRET = PLAY.get('path_secret', '')
PUBLIC_PREFIX = f"https://{PUBLIC_HOST}/{SECRET}" if SECRET else f"https://{PUBLIC_HOST}"
DEFAULT_LOCAL = f"http://*:{P.get('play', 11500)}"

def main():
    args = [a for a in sys.argv[1:]]
    dry = '--dry-run' in args
    args = [a for a in args if not a.startswith('--')]
    local = None
    if '--local' in sys.argv:
        local = sys.argv[sys.argv.index('--local') + 1]
        args = [a for a in args if a != local]
    target = pathlib.Path(args[0]) if args else pathlib.Path(site['site']['nas_root']) / 'WebDAV' / 'media'

    if not target.exists():
        sys.exit(f'目录不存在: {target}')

    # /d/<pickcode>/<任意文件名> —— 只认这个形态，避免误伤
    pattern = re.compile(r'^https?://[^/]+(?::\d+)?(/d/[A-Za-z0-9]+/.+)$')
    changed = scanned = 0
    for f in target.rglob('*.strm'):
        scanned += 1
        try:
            raw = f.read_text(encoding='utf-8', errors='replace').strip()
        except OSError:
            continue
        m = pattern.match(raw)
        if not m:
            continue
        new = PUBLIC_PREFIX + m.group(1)
        if new == raw:
            continue
        changed += 1
        if dry:
            print(f'[dry] {f.relative_to(target)}')
            print(f'      {raw[:90]}')
            print(f'   -> {new[:90]}')
        else:
            f.write_text(new + '\n', encoding='utf-8')
    print(f'{"[dry-run] " if dry else ""}扫描 {scanned} 个 strm，改写 {changed} 个 -> {PUBLIC_PREFIX[:60]}...')

if __name__ == '__main__':
    main()
