#!/usr/bin/env python3
"""按 TMDB 把 115 里的影视目录整理成 VidHub 能刮削的命名。

    导出计划（不动 115）：
      TMDB_KEY=xxx python3 scripts/media_organize.py --only 电影 --plan /tmp/plan.csv
    人工过目后应用：
      TMDB_KEY=xxx python3 scripts/media_organize.py --only 电影 --apply --min-conf 0.8

命名规范：
    电影   电影名 (年份)/电影名 (年份).ext
    剧集   剧名 (年份)/Season 01/剧名 (年份) - S01E01.ext

TMDB 结果按 (查询词) 缓存到 $data_root/strm-sync/tmdb-cache.json，重跑不再请求。
"""
import argparse, csv, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = json.loads((ROOT / 'site.json').read_text())
S, P, STRM = site['site'], site['ports'], site.get('strm', {})
INV = pathlib.Path(S['data_root']) / 'strm-sync' / 'inventory.json'
CACHE = pathlib.Path(S['data_root']) / 'strm-sync' / 'tmdb-cache.json'
PROBE = pathlib.Path(S['data_root']) / 'strm-sync' / 'probe-cache.json'
MCP_URL = f"http://127.0.0.1:{P.get('mcp', 11502)}/mcp"
KEY = os.environ.get('TMDB_KEY', '').strip()
PROXY = os.environ.get('TMDB_PROXY', 'http://127.0.0.1:7897')
VIDEO = {'.mkv', '.mp4', '.avi', '.rmvb', '.ts', '.m2ts', '.mov', '.wmv', '.flv',
         '.webm', '.iso', '.mpg', '.mpeg', '.m4v'}
TV_ROOTS = {'电视剧', '动画', '综艺', '纪录片', '演唱会'}
MOVIE_TEMPLATE = ('{{title}} ({{year}}) - {{original_edition}}.{{videoFormat}}.{{resourceType}}.'
                  '{{effect}}.{{video_codec}}.{{frame_rate}}.{{audioCodec}}-{{fileExt}}')
TV_TEMPLATE = ('{{title}}.{{year}}.{{season_episode}}.{{original_edition}}.{{videoFormat}}.'
               '{{resourceType}}.{{effect}}.{{video_codec}}.{{audioCodec}}-{{fileExt}}')
MOVIE_ROOTS = {'电影'}

# ---------------- 名字解析 ----------------
YEAR_RE = re.compile(r'(19\d{2}|20\d{2})')
SEASON_RES = [
    re.compile(r'[Ss](\d{1,2})(?![Ee])'),
    re.compile(r'[Ss]eason\s*(\d{1,2})', re.I),
    re.compile(r'第\s*(\d{1,2})\s*季'),
    re.compile(r'Season\s*(\d{1,2})', re.I),
]
TAG_RES = [
    re.compile(r'\{tmdbid[-\s]*\d+\}', re.I),
    re.compile(r'www\.[\w.\-]+', re.I),
    re.compile(r'\b[a-z0-9][a-z0-9-]{1,}\.(?:com|net|org|cc|vip|top|xyz|info|site|club|live|tv|me)\b', re.I),
    re.compile(r'[『【\[][^』】\]]*(?:影视站|资源站|首发于|更多)[^』】\]]*[』】\]]'),
    re.compile(r'\[[^\]]*\]'), re.compile(r'【[^】]*】'),
    re.compile(r'\((?:19|20)\d{2}\)|（(?:19|20)\d{2}）'),
    re.compile(r'(19\d{2}|20\d{2})'),
    re.compile(r'\b(?:2160p|1080p|720p|480p|4K|UHD|BluRay|Blu-ray|WEB-?DL|WEBRip|HDTV|REMUX|H\.?26[45]|x26[45]|HEVC|AAC|DDP?|AC3|DTS|Atmos|10bit|HDR|DV|DoVi)\b', re.I),
    re.compile(r'\bS\d{1,2}(E\d{1,3})?\b', re.I),
    re.compile(r'\bE\d{1,3}\b', re.I),
    re.compile(r'(国语|粤语|日语|中字|简繁|简中|繁中|内嵌|外挂|合集|全集|完结)'),
]
EP_RE = [
    re.compile(r'[Ss](\d{1,2})[ ._\-]?[Ee](\d{1,3})'),
    re.compile(r'[Ee][Pp]?[ ._\-]?(\d{1,3})'),
    re.compile(r'第\s*(\d{1,3})\s*[集话話]'),
    re.compile(r'[\[\(（]\s*(\d{1,3})\s*[\]\)）]'),
    re.compile(r'(?:^|[\s._\-])(\d{1,3})(?:[\s._\-]|$)'),
]


TECH = re.compile(
    r'\b(?:2160p|1080p|720p|480p|4K|UHD|BluRay|Blu-?ray|WEB-?DL|WEBRip|HDTV|HDCTV|REMUX|'
    r'H\.?26[45]|x26[45]|HEVC|AVC|AAC|DDP?|AC3|EAC3|DTS|Atmos|TrueHD|10bit|HDR10\+|HDR10|HDR|DV|DoVi|'
    r'mkv|mp4|avi|rmvb|flac)\b', re.I)


def clean_title(name):
    s = unicodedata.normalize('NFC', name)
    # 0) "Z[中文名]英文名" 这种带壳的：直接取方括号里的中文名
    m = re.match(r'^[A-Za-z]\[([^\]]+)\]', s)
    if m:
        s = m.group(1)
    # 1) 先去掉方括号里的发布组/字幕组信息
    s = re.sub(r'【[^】]*】', ' ', s)
    s = re.sub(r'\[[^\]]*\]', ' ', s)
    # 2) 再在第一个技术标记处截断（UHD/2160p/WEB-DL/... 之后都是参数）
    s = TECH.split(s)[0]
    # 3) 去掉年份、片名号、扩展名
    for r in TAG_RES:
        s = r.sub(' ', s)
    s = s.replace('《', ' ').replace('》', ' ').replace('_', ' ').replace('.', ' ')
    s = re.sub(r'\s+', ' ', s).strip(' -·')
    return s


def find_year(name):
    m = YEAR_RE.search(name)
    return int(m.group(1)) if m else None


def find_season(name):
    for r in SEASON_RES:
        m = r.search(name)
        if m:
            try:
                return int(m.group(1))
            except ValueError:
                pass
    return None


def find_episode(name):
    stem = os.path.splitext(name)[0]
    for r in EP_RE[:4]:
        m = r.search(stem)
        if m:
            try:
                return int(m.group(m.lastindex))
            except (ValueError, TypeError):
                pass
    return None


# ---------------- MCP（115-Desktop） ----------------
class MCP:
    def __init__(self, url):
        self.url, self.sid, self.n = url, None, 0
        self._post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                               "clientInfo": {"name": "organize", "version": "1"}}})

    def _post(self, payload):
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode(), method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json, text/event-stream")
        if self.sid:
            req.add_header("mcp-session-id", self.sid)
        with urllib.request.urlopen(req, timeout=40) as r:
            self.sid = r.headers.get("mcp-session-id", self.sid)
            body = r.read().decode("utf-8", "replace")
        for line in body.splitlines():
            if line.startswith("data: "):
                return json.loads(line[6:])
        raise RuntimeError('empty')

    def call(self, name, args):
        self.n += 1
        r = self._post({"jsonrpc": "2.0", "id": self.n, "method": "tools/call",
                        "params": {"name": name, "arguments": args}})
        return json.loads(r["result"]["content"][0]["text"])


# ---------------- TMDB ----------------
class TMDB:
    def __init__(self, key, proxy=None, cache_path=None):
        self.key, self.proxy = key, proxy
        self.cache_path = cache_path
        self.cache = {}
        if cache_path and cache_path.exists():
            try:
                self.cache = json.loads(cache_path.read_text())
            except Exception:
                self.cache = {}
        self.dirty = False

    def _get(self, path, params):
        url = 'https://api.themoviedb.org/3' + path + '?' + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={'Accept': 'application/json'})
        if self.proxy:
            op = urllib.request.build_opener(urllib.request.ProxyHandler(
                {'http': self.proxy, 'https': self.proxy}))
        else:
            op = urllib.request.build_opener()
        with op.open(req, timeout=25) as r:
            return json.loads(r.read().decode())

    def search(self, query, kind):
        key = f'{kind}|{query}'
        if key in self.cache:
            return self.cache[key]
        results, ok = [], False
        for attempt in range(3):
            try:
                if kind == 'movie':
                    d = self._get('/search/movie', {'api_key': self.key, 'language': 'zh-CN', 'query': query})
                elif kind == 'tv':
                    d = self._get('/search/tv', {'api_key': self.key, 'language': 'zh-CN', 'query': query})
                else:
                    d = self._get('/search/multi', {'api_key': self.key, 'language': 'zh-CN', 'query': query})
                results = d.get('results', [])
                ok = True
                break
            except Exception as e:
                wait = 1.5 * (attempt + 1)
                print(f'  ! TMDB 查询失败（{attempt+1}/3）{query}: {e}；{wait:.0f}s 后重试', file=sys.stderr)
                time.sleep(wait)
        if ok:
            # 只缓存成功的结果，避免把网络故障固化成"查不到"
            self.cache[key] = results
            self.dirty = True
        time.sleep(0.28)
        return results

    def save(self):
        if self.dirty and self.cache_path:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps(self.cache, ensure_ascii=False))


_VTRANS = [
    lambda s: re.sub(r'[·・]', ' ', s),
    lambda s: re.sub(r'[：:]\s*.+$', '', s),              # 去掉副标题
    lambda s: re.sub(r'\s*-\s*', ' ', s),
    lambda s: re.sub(r'\s+', '', s),
    lambda s: re.sub(r'(?<=[A-Za-z])(?=\d)', ' ', s),     # Toy Story2 -> Toy Story 2
    lambda s: re.sub(r'\s*\d{1,2}$', '', s),             # 毒液1 -> 毒液
    lambda s: re.sub(r'^([\u4e00-\u9fff][\u4e00-\u9fff·：、！？]*)[\s\S]*$', r'\1', s),
    lambda s: re.sub(r'[^\w\u4e00-\u9fff ·]+', ' ', s),
]


def variants(title):
    """同一标题的多种写法：标点/副标题/序号/中英混排都会影响能否搜到"""
    out = [title]
    for _ in range(2):
        for s in list(out):
            for f in _VTRANS:
                try:
                    c = f(s).strip()
                except re.error:
                    continue
                if c and c not in out and len(c) >= 2:
                    out.append(c)
    return out[1:]


def pick(results, kind, year, title):
    best, best_score = None, 0.0
    for r in results:
        mt = r.get('media_type') or kind
        if kind in ('movie', 'tv') and mt != kind:
            continue
        name = r.get('title') or r.get('name') or ''
        orig = r.get('original_title') or r.get('original_name') or ''
        y = (r.get('release_date') or r.get('first_air_date') or '')[:4]
        y = int(y) if y.isdigit() else None
        score = 0.30
        if year and y:
            d = abs(y - year)
            score += 0.45 if d == 0 else (0.22 if d == 1 else (-0.35 if d > 3 else 0))
        pop = min(r.get('popularity', 0) or 0, 100) / 100 * 0.10
        score += pop
        t = title.lower()
        for cand in (name.lower(), orig.lower()):
            if not cand:
                continue
            if cand == t:
                score += 0.25
            elif t and (t in cand or cand in t):
                score += 0.12
        if score > best_score:
            best, best_score = r, score
    return best, min(best_score, 1.0)



# ---------------- 发行标签解析（对应 115-Desktop 的 TMDB 模板占位符） ----------------
_RE_FORMAT = re.compile(r'\b(2160p|1080[pi]|720p|576p|480p)\b', re.I)
_RE_TYPE = [
    (re.compile(r'\bREMUX\b', re.I), 'REMUX'),
    (re.compile(r'\b(ULTRAHD|UHD)\b.*?\bBlu-?ray\b', re.I), 'UHD BluRay'),
    (re.compile(r'\bBlu-?ray\b|\bBDRip\b|\bBDMV\b', re.I), 'BluRay'),
    (re.compile(r'\bWEB-?DL\b', re.I), 'WEB-DL'),
    (re.compile(r'\bWEBRip\b', re.I), 'WEBRip'),
    (re.compile(r'\bHDTV\b|\bHDCTV\b', re.I), 'HDTV'),
    (re.compile(r'\bDVDRip\b|\bDVD\b', re.I), 'DVDRip'),
]
_RE_EFFECT = [
    (re.compile(r'\bDoVi\b|\bDolby\s*Vision\b|\bDV\b'), 'DV'),
    (re.compile(r'\bHDR10\+\b', re.I), 'HDR10+'),
    (re.compile(r'\bHDR10\b', re.I), 'HDR10'),
    (re.compile(r'\bHDR\b', re.I), 'HDR'),
]
_RE_CODEC = [
    (re.compile(r'\bx265\b|\bH\.?265\b|\bHEVC\b', re.I), 'x265'),
    (re.compile(r'\bx264\b|\bH\.?264\b|\bAVC\b', re.I), 'x264'),
    (re.compile(r'\bAV1\b', re.I), 'AV1'),
]
_RE_FPS = re.compile(r'\b(23\.976|24|25|29\.97|50|59\.94|60)\s*(?:fps)?\b')
_RE_EDITION = [
    (re.compile(r"\bDirector'?s?\s*Cut\b", re.I), "Director's Cut"),
    (re.compile(r'\bExtended\b', re.I), 'Extended'),
    (re.compile(r'\bUncut\b', re.I), 'Uncut'),
    (re.compile(r'\bIMAX\b', re.I), 'IMAX'),
    (re.compile(r'\bREPACK\b', re.I), 'REPACK'),
]
_RE_AUDIO = [
    (re.compile(r'\bTrueHD[ .]?Atmos\b|\bAtmos\b', re.I), 'TrueHD Atmos'),
    (re.compile(r'\bDDP[ .]?([257])\.([01])\b', re.I), None),
    (re.compile(r'\bDD\+[ .]?([257])\.([01])\b', re.I), None),
    (re.compile(r'\bAC3[ .]?([257])\.([01])\b', re.I), None),
    (re.compile(r'\bDTS-?HD[ .]?MA\b', re.I), 'DTS-HD MA'),
    (re.compile(r'\bDTS[ .]?([257])\.([01])\b', re.I), None),
    (re.compile(r'\bAAC[ .]?([257])\.([01])\b', re.I), None),
    (re.compile(r'\bTrueHD\b', re.I), 'TrueHD'),
]


def release_tags(name):
    stem = os.path.splitext(os.path.basename(name))[0]
    t = {'original_edition': '', 'videoFormat': '', 'resourceType': '', 'effect': '',
         'video_codec': '', 'frame_rate': '', 'audioCodec': ''}
    m = _RE_FORMAT.search(stem)
    if m:
        v = m.group(1).lower()
        t['videoFormat'] = '1080p' if v == '1080i' else v
    for rx, val in _RE_TYPE:
        if rx.search(stem):
            t['resourceType'] = val
            break
    for rx, val in _RE_EFFECT:
        if rx.search(stem):
            t['effect'] = val
            break
    for rx, val in _RE_CODEC:
        if rx.search(stem):
            t['video_codec'] = val
            break
    m = _RE_FPS.search(stem)
    if m:
        t['frame_rate'] = m.group(1)
    for rx, val in _RE_EDITION:
        if rx.search(stem):
            t['original_edition'] = val
            break
    for rx, val in _RE_AUDIO:
        m = rx.search(stem)
        if m:
            if val:
                t['audioCodec'] = val
            else:
                t['audioCodec'] = m.group(0).replace('+', 'P')
            break
    # 音轨补声道：TrueHD/DTS 后面常跟 7.1 / 5.1
    if t['audioCodec'] and not re.search(r'\d\.\d', t['audioCodec']):
        ch = re.search(r'\b([257])\.([01])\b', stem)
        if ch:
            t['audioCodec'] = f"{t['audioCodec']}.{ch.group(1)}.{ch.group(2)}"
    # 标签内部空格换成点，避免文件名里出现 "TrueHD Atmos"
    for k, v in list(t.items()):
        t[k] = v.replace(' ', '.') if v else ''
    return t


def tags_for(f, probe):
    """探测到的真实参数优先，缺失的再用文件名里的发行标签补"""
    by_name = release_tags(f['name'])
    got = probe.get(f.get('pc') or '', {})
    out = {}
    for k in ('original_edition', 'videoFormat', 'resourceType', 'effect',
              'video_codec', 'frame_rate', 'audioCodec'):
        # 文件名里的信息更可信（探测是按文件夹抽样，混装目录会张冠李戴）
        out[k] = by_name.get(k) or got.get(k) or ''
    return out


def render_name(template, fields):
    """按 '.' 切段渲染：某一段的占位符全为空就整段丢掉，避免出现 '..' 或 '-.'"""
    segs = []
    for seg in template.split('.'):
        for k, v in fields.items():
            seg = seg.replace('{{%s}}' % k, str(v or ''))
        seg = re.sub(r'\s{2,}', ' ', seg).strip(' -')
        if seg:
            segs.append(seg)
    out = '.'.join(segs)
    out = re.sub(r'\.{2,}', '.', out)
    return out.strip(' .-')


# ---------------- 树 -> 实体 ----------------
def load_inv():
    if not INV.exists():
        sys.exit(f'没有快照 {INV}，先跑 scripts/115_inventory.py')
    return json.loads(INV.read_text())


def entities(inv, root_name):
    nodes, children = inv['nodes'], inv['children']
    root = next((r for r in inv['roots'] if r['name'] == root_name), None)
    if not root:
        sys.exit(f'快照里没有根 {root_name}')
    out = []

    def has_video(fid, depth=0):
        if depth > 4:
            return False
        for c in children.get(fid, []):
            n = nodes[c]
            if n['dir']:
                if has_video(c, depth + 1):
                    return True
            elif os.path.splitext(n['name'])[1].lower() in VIDEO:
                return True
        return False

    def looks_like_season(name):
        return bool(re.search(r'^(S\d{1,2}|Season\s*\d{1,2}|第\s*\d{1,2}\s*季|Specials?|SP)$', name.strip(), re.I))

    def collect(fid, depth):
        kids = children.get(fid, [])
        direct = [nodes[c] for c in kids if not nodes[c]['dir'] and os.path.splitext(nodes[c]['name'])[1].lower() in VIDEO]
        subdirs = [nodes[c] for c in kids if nodes[c]['dir']]
        if direct or not subdirs:
            out.append(fid)
            return
        # 子目录全是季目录 -> 当前这层才是剧集条目（剧名/Season 1/...）
        if subdirs and all(looks_like_season(sd['name']) for sd in subdirs):
            out.append(fid)
            return
        # 否则（电影/系列/某片/ 这种）继续下探
        for sd in subdirs:
            if has_video(sd['fid'], 0):
                collect(sd['fid'], depth + 1)

    for c in children.get(root['cid'], []):
        n = nodes[c]
        if n['dir']:
            collect(c, 0)
        elif os.path.splitext(n['name'])[1].lower() in VIDEO:
            out.append(c)  # 直接散在根下的视频
    return out


def files_of(inv, fid):
    nodes, children = inv['nodes'], inv['children']
    res = []
    stack = [fid]
    while stack:
        cur = stack.pop()
        for c in children.get(cur, []):
            n = nodes[c]
            if n['dir']:
                stack.append(c)
            elif os.path.splitext(n['name'])[1].lower() in VIDEO:
                res.append(n)
    return res


def mcp_batch(m, mapping, qps):
    """mapping: {fid: new_name}，分批重命名"""
    ok = fail = 0
    items = list(mapping.items())
    for i in range(0, len(items), 40):
        chunk = dict(items[i:i + 40])
        try:
            # MCP.call 返回的已经是解析后的结果体，不要再取 ['result']
            d = m.call('batch_rename', {'renames': chunk})
            ok += int(d.get('success', 0) or 0)
            fail += int(d.get('failed', 0) or 0)
        except Exception as e:
            print(f'  ! 批量改名失败: {e}', file=sys.stderr)
            fail += len(chunk)
        time.sleep(1.0 / max(qps, 0.1))
    return ok, fail


def apply_plan(plan_path, min_conf, qps):
    if not plan_path.exists():
        sys.exit(f'清单不存在: {plan_path}')
    rows = list(csv.DictReader(plan_path.open(encoding='utf-8-sig')))
    m = MCP(MCP_URL)
    file_ren, dir_ren = {}, {}
    skipped = 0
    for r in rows:
        if float(r.get('conf') or 0) < min_conf or r.get('match') in ('', 'NO_MATCH'):
            skipped += 1
            continue
        for item in (r.get('files') or '').split(';'):
            item = item.strip()
            if not item or item.count('|') < 2:
                continue
            fid, old, new = item.split('|', 2)
            if new == 'REVIEW' or not new or new == old:
                continue
            file_ren[fid] = new
        if r.get('fid') and r.get('new_folder'):
            dir_ren[r['fid']] = r['new_folder']
    print(f'待改文件 {len(file_ren)}，文件夹 {len(dir_ren)}，跳过 {skipped}（低置信）')
    ok1, f1 = mcp_batch(m, file_ren, qps)
    print(f'  文件改名完成 {ok1}，失败 {f1}')
    ok2, f2 = mcp_batch(m, dir_ren, qps)
    print(f'  文件夹改名完成 {ok2}，失败 {f2}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', required=True)
    ap.add_argument('--plan', default=None)
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--min-conf', type=float, default=0.75)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--qps', type=float, default=1.0)
    ap.add_argument('--threads', type=int, default=8)
    ap.add_argument('--filter', default=None, help='只处理名字匹配该正则的条目')
    a = ap.parse_args()

    if a.apply:
        if not a.plan:
            sys.exit('--apply 需要 --plan 指定的清单文件')
        return apply_plan(pathlib.Path(a.plan), a.min_conf, a.qps)
    if not KEY:
        sys.exit('缺少 TMDB_KEY 环境变量')
    inv = load_inv()
    probe = json.loads(PROBE.read_text()) if PROBE.exists() else {}
    if probe:
        print(f'  已加载 {len(probe)} 条文件探测信息（优先于文件名解析）', flush=True)
    tmdb = TMDB(KEY, PROXY, CACHE)
    kind = 'movie' if a.only in MOVIE_ROOTS else 'tv'
    ents = entities(inv, a.only)
    if a.filter:
        rx = re.compile(a.filter, re.I)
        ents = [f for f in ents if rx.search(inv['nodes'][f]['name'])]
        print(f'  按 --filter 过滤后剩 {len(ents)} 个条目', flush=True)
    if a.limit:
        ents = ents[:a.limit]
    print(f'[{a.only}] 识别到 {len(ents)} 个条目，类型 {kind}', flush=True)

    # 并发预取 TMDB 结果（走代理单线程太慢），再顺序匹配
    from concurrent.futures import ThreadPoolExecutor
    queries = []
    for fid in ents:
        nm = inv['nodes'][fid]['name']
        t = clean_title(nm)
        if not t:
            continue
        queries.append((t, kind))
        for alt in variants(t):
            queries.append((alt, kind))
        # 目录名是垃圾（如 tv123.torrent）时，用里面第一个文件名反查
        fl0 = files_of(inv, fid) if inv['nodes'][fid]['dir'] else [inv['nodes'][fid]]
        if fl0:
            t2 = clean_title(fl0[0]['name'])
            if t2 and t2 != t:
                queries.append((t2, kind))
                for alt in variants(t2):
                    queries.append((alt, kind))
    if a.threads > 1:
        print(f'  并发预取 {len(queries)} 个查询（线程 {a.threads}）...', flush=True)
        with ThreadPoolExecutor(max_workers=a.threads) as ex:
            list(ex.map(lambda q: tmdb.search(*q), queries))
        tmdb.save()

    rows, review = [], 0
    for i, fid in enumerate(ents, 1):
        n = inv['nodes'][fid]
        base = n['name']
        title = clean_title(base)
        year = find_year(base)
        season = find_season(base)
        fl = [n] if not n['dir'] else files_of(inv, fid)
        if not title:
            continue
        best, conf = pick(tmdb.search(title, kind), kind, year, title)
        if conf < 0.75:
            for alt in variants(title):
                b2, c2 = pick(tmdb.search(alt, kind), kind, year, alt)
                if c2 > conf:
                    best, conf = b2, c2
                if conf >= 0.75:
                    break
        if conf < 0.5:
            b3, c3 = pick(tmdb.search(title, kind), kind, None, title)
            if c3 > conf:
                best, conf = b3, c3
        if conf < 0.5 and fl:
            t2 = clean_title(fl[0]['name'])
            if t2 and t2 != title:
                b4, c4 = pick(tmdb.search(t2, kind), kind, year, t2)
                if c4 < 0.75:
                    for alt in variants(t2):
                        bx, cx = pick(tmdb.search(alt, kind), kind, year, alt)
                        if cx > c4:
                            b4, c4 = bx, cx
                        if c4 >= 0.75:
                            break
                if c4 > conf:
                    best, conf = b4, c4
        if not best:
            review += 1
            rows.append(dict(root=a.only, fid=fid, kind=kind, old=base, tmdb_id='', match='NO_MATCH',
                             year='', conf=0, season='', new_folder='', files=''))
            continue
        name = best.get('title') or best.get('name')
        y = (best.get('release_date') or best.get('first_air_date') or '')[:4]
        new_folder = f'{name} ({y})' if y else name
        detail = []
        if kind == 'movie':
            for f in fl:
                ext = os.path.splitext(f['name'])[1].lstrip('.').lower()
                fields = dict(title=name, year=y, **tags_for(f, probe))
                fields['fileExt'] = ''
                new = render_name(MOVIE_TEMPLATE, fields)
                new = new.rstrip('.- ') + '.' + ext
                detail.append(f"{f['fid']}|{f['name']}|{new}")
        else:
            ent_path = inv['nodes'][fid].get('path') or ''
            for f in fl:
                ep = find_episode(f['name'])
                # 季号优先级：所在目录(Season 2/S02) > 文件名 > 条目名 > 1
                rel = (f.get('path') or '')[len(ent_path):] if ent_path else ''
                sm = find_season(rel) or find_season(f['name']) or season or 1
                if ep is None:
                    review += 1
                    detail.append(f"{f['fid']}|{f['name']}|REVIEW")
                    continue
                ext = os.path.splitext(f['name'])[1].lstrip('.').lower()
                fields = dict(title=name, year=y, season_episode=f'S{sm:02d}E{ep:02d}',
                              **tags_for(f, probe))
                fields['fileExt'] = ''
                new = render_name(TV_TEMPLATE, fields)
                new = new.rstrip('.- ') + '.' + ext
                detail.append(f"{f['fid']}|{f['name']}|{new}")
        rows.append(dict(root=a.only, fid=fid, kind=kind, old=base, tmdb_id=best['id'],
                         match=name, year=y, conf=round(conf, 3), season=season or '',
                         new_folder=new_folder, files='; '.join(detail)))
        if i % 50 == 0:
            tmdb.save()
            print(f'  已匹配 {i}/{len(ents)}', flush=True)

    tmdb.save()
    if a.plan:
        out = pathlib.Path(a.plan)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open('w', newline='', encoding='utf-8-sig') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ['root'])
            w.writeheader()
            w.writerows(rows)
        print(f'计划写入 {out}（{len(rows)} 行，需复核 {review}）')
    else:
        for r in rows:
            print(f"{r['conf']:>5}  {r['old'][:40]:<42} -> {r['match']} ({r['year']})")


if __name__ == '__main__':
    main()
