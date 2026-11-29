#!/usr/bin/env python3
"""把还带《》/ {tmdbid} 的老格式文件名，按用户模板重写。

模板（与 115-Desktop 的 TMDB 重命名一致）：
  电影  {{title}} ({{year}}) - {{original_edition}}.{{videoFormat}}.{{resourceType}}.{{effect}}.{{video_codec}}.{{frame_rate}}.{{audioCodec}}-{{fileExt}}
  剧集  {{title}}.{{year}}.{{season_episode}}.{{original_edition}}.{{videoFormat}}.{{resourceType}}.{{effect}}.{{video_codec}}.{{audioCodec}}-{{fileExt}}

    python3 scripts/115_normalize_names.py            # 只预览
    python3 scripts/115_normalize_names.py --apply
"""
import argparse, json, os, re, sys, time
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import media_organize as M

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = json.loads((ROOT / 'site.json').read_text())
S, P = site['site'], site['ports']
INV = pathlib.Path(S['data_root']) / 'strm-sync' / 'inventory.json'
PROBE = pathlib.Path(S['data_root']) / 'strm-sync' / 'probe-cache.json'
MCP_URL = f"http://127.0.0.1:{P.get('mcp', 11502)}/mcp"
VIDEO = {'.mp4', '.mkv', '.avi', '.rmvb', '.ts', '.m2ts', '.mov', '.wmv', '.flv', '.webm', '.iso', '.mpg', '.mpeg', '.m4v'}

JUNK = re.compile(r'[《》]|\{tmdbid[-\s]*\d+\}', re.I)
EP = re.compile(r'[Ss](\d{1,2})[ ._\-]?[Ee](\d{1,3})|[Ee][Pp]?[ ._\-]?(\d{1,3})|第\s*(\d{1,3})\s*[集话話]')


def parse(name):
    stem, ext = os.path.splitext(name)
    year = M.find_year(stem)
    season = ep = None
    m = EP.search(stem)
    if m:
        if m.group(1):
            season, ep = int(m.group(1)), int(m.group(2))
        else:
            ep = int(next(g for g in m.groups()[2:] if g))
    # 标题 = 去掉季集标记之前的部分
    head = stem[:m.start()] if m else stem
    title = M.clean_title(head)
    return title, year, season, ep, ext.lstrip('.').lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    inv = json.loads(INV.read_text())
    probe = json.loads(PROBE.read_text()) if PROBE.exists() else {}
    nodes = inv['nodes']
    roots = [r['name'] for r in inv['roots']]

    tv_roots = {'电视剧', '动画', '综艺', '纪录片', '演唱会'}
    ren, seen_names, dup = {}, set(), 0
    for n in nodes.values():
        if n['dir']:
            continue
        ext = os.path.splitext(n['name'])[1].lower()
        if ext not in VIDEO:
            continue
        if not JUNK.search(n['name']):
            continue
        title, year, season, ep, fext = parse(n['name'])
        if not title:
            continue
        tags = M.tags_for({'name': n['name'], 'pc': n.get('pc')}, probe)
        # 从路径里补年份/季号
        path = n.get('path') or ''
        if not year:
            year = M.find_year(path)
        if season is None:
            season = M.find_season(path) or 1
        fields = dict(title=title, year=year or '', **tags)
        fields['fileExt'] = ''
        root = path.split('/')[0] if path else ''
        if root in tv_roots and ep is not None:
            fields['season_episode'] = f'S{season:02d}E{ep:02d}'
            new = M.render_name(M.TV_TEMPLATE, fields)
        else:
            new = M.render_name(M.MOVIE_TEMPLATE, fields)
        new = new.rstrip('.- ') + '.' + fext
        if new and new != n['name']:
            key = (str(n.get('pid') or ''), new.lower())
            if key in seen_names:
                dup += 1
                continue
            seen_names.add(key)
            ren[n['fid']] = new

    print(f'待规整文件: {len(ren)}（同目录重名跳过 {dup} 个）')
    for fid, new in list(ren.items())[:10]:
        print('  ->', new[:76])
    if a.apply and ren:
        m = M.MCP(MCP_URL)
        items = list(ren.items())
        ok = 0
        for i in range(0, len(items), 30):
            try:
                r = m.call('batch_rename', {'renames': dict(items[i:i+30])})
                ok += int(r.get('success', 0) or 0) or len(items[i:i+30])
            except Exception as e:
                print('  失败:', e)
            time.sleep(1)
        print('已改名:', ok)


if __name__ == '__main__':
    main()
