#!/usr/bin/env python3
"""把媒体库里所有视频文件统一成模板命名（按所在剧集/电影文件夹推导标题与年份）。

    python3 scripts/115_standardize_files.py            # 预览
    python3 scripts/115_standardize_files.py --apply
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
OUT = pathlib.Path(S['data_root']) / 'strm-sync' / 'unresolved-files.json'

VIDEO = {'.mp4', '.mkv', '.avi', '.rmvb', '.ts', '.m2ts', '.mov', '.wmv', '.flv', '.webm', '.iso', '.mpg', '.mpeg', '.m4v'}
STD_DIR = re.compile(r'^(.+) \((\d{4})\)(?: S(\d{2})(?:-S\d{2})?)?(?: \(副本\))?$')
STD_SEASON = re.compile(r'^Season (\d{2})$')
# 只认明确的分集标记：SxxEyy / 独立 Exx / 第N集；且必须处在分隔符边界
EP = re.compile(
    r'(?:^|[.\s_\-])[Ss](\d{1,2})[.\s_\-]?[Ee](\d{1,3})(?=[.\s_\-]|$)'
    r'|(?:^|[.\s_\-])[Ee][Pp]?[.\s_\-]?(\d{1,3})(?=[.\s_\-]|$)'
    r'|第\s*(\d{1,3})\s*[集话話]')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    inv = json.loads(INV.read_text())
    probe = json.loads(PROBE.read_text()) if PROBE.exists() else {}
    nodes = inv['nodes']
    root_fids = {r['cid'] for r in inv['roots']}

    def entity(fid):
        """向上找最近的标准目录，返回 (title, year, season)"""
        cur = nodes.get(str(nodes[fid].get('pid') or ''))
        season = None
        while cur:
            if STD_SEASON.match(cur['name']):
                season = int(STD_SEASON.match(cur['name']).group(1))
                cur = nodes.get(str(cur.get('pid') or ''))
                continue
            m = STD_DIR.match(cur['name'])
            if m:
                return m.group(1), m.group(2), (int(m.group(3)) if m.group(3) else season)
            if cur['fid'] in root_fids:
                return None, None, None
            cur = nodes.get(str(cur.get('pid') or ''))
        return None, None, None

    ren, unresolved, seen_names = {}, [], set()
    for n in nodes.values():
        if n['dir']:
            continue
        ext = os.path.splitext(n['name'])[1].lower()
        if ext not in VIDEO:
            continue
        title, year, season = entity(n['fid'])
        if not title:
            unresolved.append({'fid': n['fid'], 'name': n['name'], 'why': '找不到所属作品文件夹'})
            continue
        m = EP.search(n['name'])
        ep = None
        if m:
            g = m.groups()
            if g[0]:
                season = int(g[0]); ep = int(g[1])
            else:
                ep = int(next(x for x in g[2:] if x))
                if season is None:
                    # 认不出季号的分散剧集，交给人工
                    unresolved.append({'fid': n['fid'], 'name': n['name'], 'why': '认不出季号'})
                    continue
        tags = M.tags_for({'name': n['name'], 'pc': n.get('pc')}, probe)
        fields = dict(title=title, year=year, **tags)
        fields['fileExt'] = ''
        if ep is not None and season:
            fields['season_episode'] = f'S{season:02d}E{ep:02d}'
            new = M.render_name(M.TV_TEMPLATE, fields)
        elif season:
            unresolved.append({'fid': n['fid'], 'name': n['name'], 'why': '剧集但认不出集号'})
            continue
        else:
            new = M.render_name(M.MOVIE_TEMPLATE, fields)
        fext = ext.lstrip('.')
        new = new.rstrip('.- ') + '.' + fext
        if new != n['name']:
            key = (str(n.get('pid') or ''), new.lower())
            if key in seen_names:
                unresolved.append({'fid': n['fid'], 'name': n['name'], 'why': '同目录重名'})
                continue
            seen_names.add(key)
            ren[n['fid']] = (n['name'], new)

    print(f'文件待改名: {len(ren)}｜认不出: {len(unresolved)}')
    for fid, (old, new) in list(ren.items())[:8]:
        print(f'  {old[:46]} => {new[:56]}')
    OUT.write_text(json.dumps(unresolved, ensure_ascii=False, indent=1), encoding='utf-8')

    if a.apply and ren:
        m = M.MCP(f"http://127.0.0.1:{P.get('mcp', 11502)}/mcp")
        items = list(ren.items())
        ok = 0
        for i in range(0, len(items), 30):
            chunk = {fid: new for fid, (old, new) in items[i:i+30]}
            try:
                r = m.call('batch_rename', {'renames': chunk})
                ok += int(r.get('success', 0) or 0) or len(chunk)
            except Exception as e:
                print('  失败:', e)
            time.sleep(1)
        print('文件已改名:', ok)


if __name__ == '__main__':
    main()
