#!/usr/bin/env python3
"""全树标准化：把媒体库里的文件夹和文件统一成

    电影:  标题 (年份)/标题 (年份).参数.扩展名
    剧集:  标题 (年份) Sxx/Season NN/标题.年份.SxxEyy.参数.扩展名

不符合的全部重命名；认不出来的写进 unresolved.json 供人工确认。

    python3 scripts/115_standardize.py            # 预览 + 出 unresolved
    python3 scripts/115_standardize.py --apply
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
OUT = pathlib.Path(S['data_root']) / 'strm-sync' / 'unresolved.json'
MCP_URL = f"http://127.0.0.1:{P.get('mcp', 11502)}/mcp"

VIDEO = {'.mp4', '.mkv', '.avi', '.rmvb', '.ts', '.m2ts', '.mov', '.wmv', '.flv', '.webm', '.iso', '.mpg', '.mpeg', '.m4v'}
STD_DIR = re.compile(r'^.+ \((\d{4})(?:-(\d{4}))?\)(?: S\d{2}(?:-S\d{2})?)?$')
STD_SEASON = re.compile(r'^Season \d{2}$')
NOISE = re.compile(r'^No\.\d+\s*')
BRACKETS = re.compile(r'[《》【】\[\]]')
TMDBID = re.compile(r'\{tmdbid[-\s]*\d+\}', re.I)
DOTS = re.compile(r'[._]+')
SEASON_IN = re.compile(r'(?:^|[.\s_])(S\d{1,2})(?:[.\s_]|$)|第\s*(\d{1,2})\s*季|Season\s*(\d{1,2})', re.I)
EP_IN = re.compile(r'[Ss](\d{1,2})[ ._-]?[Ee](\d{1,3})|[Ee][Pp]?[ ._-]?(\d{1,3})|第\s*(\d{1,3})\s*[集话話]')

TECH = re.compile(r'(1080p|2160p|720p|480p|WEB-?DL|WEBRip|BluRay|Blu-?ray|REMUX|HDTV|x26[45]|H\.26[45]|HEVC|AAC|DDP|AC3|DTS|10bit|HDR|REPACK|PROPER|蓝光原盘|原盘|内封|简繁|中英双字|中字|国粤|合集|全集|完整版|未删减)', re.I)


def parse_dir(name):
    """返回 (title, year, season)；解析不出年份返回 year=None"""
    s = NOISE.sub('', name)
    s = TMDBID.sub(' ', s)
    s = BRACKETS.sub(' ', s)
    season = None
    m = SEASON_IN.search(s)
    if m:
        g = next(x for x in m.groups() if x)
        season = int(g[1:]) if g.lower().startswith('s') else int(g)
        s = s[:m.start()]
    year = M.find_year(s)
    s = re.sub(r'\b(19|20)\d{2}\b(-(19|20)\d{2})?', ' ', s)
    s = TECH.split(s)[0]
    s = DOTS.sub(' ', s)
    s = re.sub(r'\(\s*\d*\s*\)', ' ', s)      # 去掉 (1) 这类重复标记 / 空括号
    s = re.sub(r'\s{2,}', ' ', s).strip(' -–·()')
    if not s:
        return None, year, season
    return s, year, season


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    inv = json.loads(INV.read_text())
    nodes, children = inv['nodes'], inv['children']
    roots = inv['roots']

    # 计算每个目录的「标准名」，自顶向下继承标题
    newname = {}
    unresolved = []
    def walk(cid, parent_title, parent_year, parent_season):
        for child in children.get(cid, []):
            n = nodes[child]
            if not n['dir']:
                continue
            name = n['name']
            # 非媒体目录（种子、工具文件夹）不动
            if name in ('种子文件', '云下载') or name.lower().endswith('.torrent'):
                continue
            title, year, season = parse_dir(name)
            if STD_SEASON.match(name):
                newname[child] = name
                walk(child, parent_title, parent_year, int(name.split()[1]))
                continue
            if STD_DIR.match(name):
                newname[child] = name
                t, y, s = parse_dir(name)
                walk(child, t, y, s)
                continue
            # 不标准：继承父级标题；没有父级就用自己解析的
            t = title or parent_title
            y = year or parent_year
            s = season if season is not None else parent_season
            if not t:
                unresolved.append({'fid': child, 'name': name, 'why': '认不出标题'})
                continue
            if not y:
                unresolved.append({'fid': child, 'name': name, 'why': '认不出年份'})
                continue
            new = f'{t} ({y})' + (f' S{s:02d}' if s else '')
            newname[child] = new
            walk(child, t, y, s)

    for r in roots:
        walk(r['cid'], None, None, None)

    # 同一父目录里目标名已被占用就跳过，避免撞车
    taken = {}
    for fid, n in nodes.items():
        if n['dir']:
            taken.setdefault(str(n.get('pid') or ''), set()).add(n['name'])
    changes = []
    for fid in newname:
        new = newname[fid]
        old = nodes[fid]['name']
        if new == old:
            continue
        pid = str(nodes[fid].get('pid') or '')
        if new in taken.get(pid, set()):
            unresolved.append({'fid': fid, 'name': old, 'why': f'目标名冲突: {new}'})
            continue
        changes.append((fid, old, new))
    print(f'目录改名: {len(changes)}｜认不出: {len(unresolved)}')
    for fid, old, new in changes[:10]:
        print(f'  {old[:44]} => {new}')

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(unresolved, ensure_ascii=False, indent=1), encoding='utf-8')

    if a.apply and changes:
        m = M.MCP(MCP_URL)
        ok = 0
        for fid, old, new in changes:
            try:
                m.call('rename_file', {'file_id': fid, 'name': new}); ok += 1
            except Exception as e:
                print('  失败', old[:26], e)
            time.sleep(0.45)
        print('目录已改名:', ok)


if __name__ == '__main__':
    main()
