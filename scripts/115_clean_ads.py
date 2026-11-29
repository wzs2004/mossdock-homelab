#!/usr/bin/env python3
"""找出 115 里的广告/引流视频并删除（进回收站，可恢复）。

    python3 scripts/115_clean_ads.py            # 只列出，不删
    python3 scripts/115_clean_ads.py --delete   # 执行删除

判定：文件名里出现网址/域名，或命中多个引流话术，且文件体积偏小。
"""
import argparse, json, os, re, sys, time, urllib.request
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = json.loads((ROOT / 'site.json').read_text())
S, P = site['site'], site['ports']
INV = pathlib.Path(S['data_root']) / 'strm-sync' / 'inventory.json'
MCP_URL = f"http://127.0.0.1:{P.get('mcp', 11502)}/mcp"

# 只认「域名形状」的串：左边必须是纯 ASCII，避免 "封神榜.Top" 这种误判
URL_RE = re.compile(r'(https?://|www\.|(?<![^\s\W])[a-z0-9][a-z0-9-]{1,}\.(?:com|net|org|cc|vip|top|xyz|info|site|club|live|me|tv|cn)\b)', re.I)
PHRASES = ['更多', '请访问', '请关注', '加微信', '扫码', '二维码', '最新地址', '永久地址',
           '防失联', '获取更多', '免费观看', '高清资源', '资源站', '下载app', 'app下载',
           '福利', '公众号', '私信', '广告', '推广', 'telegram', 't.me', 'qq群',
           '微信', '看片', '最新网址', '高清下载', '关注我们', '免费下载', '第一资源']
SMALL = 150 * 1024 * 1024          # 广告都是短片段；正片即使名字带网址也远超这个体积


class MCP:
    def __init__(self, url):
        self.url, self.sid, self.n = url, None, 0
        self._post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                               "clientInfo": {"name": "clean", "version": "1"}}})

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


def score(name, size):
    s = 0
    low = name.lower()
    if URL_RE.search(low):
        s += 3
    s += sum(1 for p in PHRASES if p in low)
    if size and size < SMALL:
        s += 1
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--delete', action='store_true')
    ap.add_argument('--min-score', type=int, default=3)
    ap.add_argument('--include-files', action='store_true', help='连 .txt/.url/.jpg 这类一起处理')
    a = ap.parse_args()
    if not INV.exists():
        sys.exit('先跑 scripts/115_inventory.py')
    inv = json.loads(INV.read_text())
    nodes = inv['nodes']

    hits = []
    for n in nodes.values():
        if n['dir']:
            continue
        ext = os.path.splitext(n['name'])[1].lower()
        if not a.include_files and ext not in {'.mp4', '.mkv', '.avi', '.rmvb', '.ts', '.mov', '.wmv', '.flv', '.m2ts', '.mpg', '.mpeg'}:
            continue
        size = n.get('size') or 0
        # 规则一：体积小到不可能是正片（<10MB 的视频基本只能是广告/片头）
        if size and size < 10 * 1024 * 1024:
            hits.append((99, n))
            continue
        # 规则二：名字命中广告特征，且体积明显小于正片
        if size and size >= SMALL:
            continue
        sc = score(n['name'], size)
        if sc >= a.min_score:
            hits.append((sc, n))

    hits.sort(key=lambda x: -x[0])
    total = sum((n.get('size') or 0) for _, n in hits)
    print(f'命中 {len(hits)} 个，合计 {total/1024**2:.0f} MB')
    for sc, n in hits[:25]:
        tag = '极小' if sc == 99 else f'广告特征{sc}'
        print(f'  [{tag}] {n["name"][:60]}  {(n.get("size") or 0)/1024**2:.1f}MB')
    if len(hits) > 25:
        print(f'  ... 还有 {len(hits)-25} 个')

    # 另外报一下「体积异常小」的视频，广告基本都在这一堆里
    tiny = [n for n in nodes.values()
            if not n['dir'] and (n.get('size') or 0) < 60 * 1024 * 1024
            and os.path.splitext(n['name'])[1].lower() in {'.mp4', '.mkv', '.avi', '.rmvb', '.ts', '.mov', '.wmv', '.flv'}]
    tiny.sort(key=lambda x: x.get('size') or 0)
    print(f'体积 <60MB 的视频共 {len(tiny)} 个（广告通常就在里面）:')
    for n in tiny[:15]:
        print(f'  {(n.get("size") or 0)/1024**2:6.1f}MB  {n["name"][:56]}')

    if not a.delete:
        print('\n（未删除，加 --delete 执行；删除会进 115 回收站）')
        return

    m = MCP(MCP_URL)
    ok = fail = 0
    fids = [n['fid'] for _, n in hits]
    for i in range(0, len(fids), 50):
        chunk = fids[i:i + 50]
        try:
            r = m.call('delete_files', {'file_ids': chunk})
            ok += int(r.get('success', len(chunk)) or len(chunk))
        except Exception as e:
            print('  ! 删除失败:', e)
            fail += len(chunk)
        time.sleep(1)
    print(f'已删除 {ok}，失败 {fail}（在 115 回收站可恢复）')


if __name__ == '__main__':
    main()
