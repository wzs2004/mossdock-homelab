#!/usr/bin/env python3
"""按 TMDB 修正剩下那些「发布组命名」的文件夹。

    python3 scripts/fix_folder_names.py            # 出清单（confident/uncertain 两份）
    python3 scripts/fix_folder_names.py --apply    # 执行 confident 部分
"""
import argparse, json, os, re, sys, time, urllib.parse, urllib.request
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import media_organize as M

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = json.loads((ROOT / 'site.json').read_text())
S, P = site['site'], site['ports']
INV = pathlib.Path(S['data_root']) / 'strm-sync' / 'inventory.json'
OUT = pathlib.Path(S['data_root']) / 'strm-sync' / 'folder-fix.json'
KEY = os.environ.get('TMDB_KEY', '')
PROXY = os.environ.get('TMDB_PROXY', 'http://127.0.0.1:7897')

BAD = re.compile(r'(1080p|2160p|720p|480p|WEB-?DL|WEBRip|BluRay|Blu-?ray|REMUX|HDTV|x26[45]|H\.26[45]|HEVC|AAC|DDP|AC3|DTS|10bit|HDR|REPACK|PROPER|\.torrent|^tv\d+|【|『|www\.|蓝光原盘|原盘|内封|简繁|中英|双字|中字|国粤|合集|全集)', re.I)
GOOD = re.compile(r'^Season \d+$', re.I)
BRACKET_CN = re.compile(r'[ZY]\[([^\]]+)\]')
CJK_RUN = re.compile(r'[\u4e00-\u9fff][\u4e00-\u9fff0-9：:·、！？\- ]*')


SEASON_RE = re.compile(r'[.s_](S\d{1,2})(?:[.s_]|$)', re.I)


def parse(name):
    """返回 (标题, 年份, 季号)；季号非空表示这是剧集的某一季目录"""
    stem = re.sub(r'\.(mkv|mp4|avi|rmvb|ts|m2ts)$', '', name)
    season = None
    m = SEASON_RE.search(stem)
    if m:
        season = int(m.group(1)[1:])
        stem_head = stem[:m.start()]
        tail = stem[m.end():]
        year_in_head = M.find_year(stem_head)
    else:
        stem_head, tail, year_in_head = stem, '', None
    cn = BRACKET_CN.search(stem_head)
    if cn:
        title = cn.group(1).strip()
    else:
        c = CJK_RUN.search(stem_head)
        title = c.group(0).strip(' -：:') if c else ''
    if not title:
        title = M.clean_title(stem_head)
    year = year_in_head or M.find_year(stem)
    return title.strip(), year, season


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    if not KEY:
        sys.exit('缺少 TMDB_KEY')
    inv = json.loads(INV.read_text())
    tmdb = M.TMDB(KEY, PROXY, pathlib.Path(S['data_root']) / 'strm-sync' / 'tmdb-cache.json')

    rows = []
    for n in inv['nodes'].values():
        if not n['dir'] or GOOD.match(n['name']) or not BAD.search(n['name']):
            continue
        title, year, season = parse(n['name'])
        if not title:
            rows.append({'name': n['name'], 'fid': n['fid'], 'new': '', 'conf': 0, 'why': '解析不出标题'})
            continue
        kind = 'tv' if season else 'movie'
        best, conf = M.pick(tmdb.search(title, kind), kind, year, title)
        if conf < 0.6:
            for alt in M.variants(title):
                b2, c2 = M.pick(tmdb.search(alt, kind), kind, year, alt)
                if c2 > conf:
                    best, conf = b2, c2
                if conf >= 0.75:
                    break
        if not best:
            rows.append({'name': n['name'], 'fid': n['fid'], 'new': '', 'conf': 0, 'why': 'TMDB 查不到'})
            continue
        name = best.get('title') or best.get('name')
        # 片名精确匹配（只差年份）也认为可信：年份由 TMDB 提供
        orig = best.get('original_title') or best.get('original_name') or ''
        def norm(s):
            return re.sub(r'[^0-9a-z\u4e00-\u9fff]+', '', str(s).lower())
        cands = {norm(name), norm(orig)}
        exact = norm(title) in cands and len(norm(title)) > 2
        if exact and conf >= 0.5:
            conf = max(conf, 0.8)
        y = (best.get('release_date') or best.get('first_air_date') or '')[:4]
        newname = f'{name} ({y})' if y else name
        if season:
            newname += f' S{season:02d}'
        rows.append({'name': n['name'], 'fid': n['fid'], 'new': newname,
                     'conf': round(conf, 2), 'why': ''})
    tmdb.save()

    ok = [r for r in rows if r['conf'] >= 0.75 and r['new']]
    bad = [r for r in rows if not (r['conf'] >= 0.75 and r['new'])]
    print(f'可自动修: {len(ok)}｜需要你确认: {len(bad)}')
    for r in ok[:8]:
        print(f"  [{r['conf']}] {r['name'][:44]} => {r['new']}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({'ok': ok, 'bad': bad}, ensure_ascii=False, indent=1))
    print('清单位置:', OUT)

    if a.apply and ok:
        m = M.MCP(f"http://127.0.0.1:{P.get('mcp', 11502)}/mcp")
        done = 0
        for r in ok:
            try:
                m.call('rename_file', {'file_id': r['fid'], 'name': r['new']})
                done += 1
            except Exception as e:
                print('  失败', r['name'][:30], e)
            time.sleep(0.7)
        print('已改名:', done)


if __name__ == '__main__':
    main()
