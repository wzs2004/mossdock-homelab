#!/usr/bin/env python3
"""把 115 影视目录整棵树抓成本地快照（JSON），供整理/改名脚本离线使用。

    python3 scripts/115_inventory.py                     # 默认扫 site.json 里的 strm.roots
    python3 scripts/115_inventory.py --out /tmp/inv.json

输出结构：{roots:[...], nodes:{fid:{...}}, children:{fid:[fid...]}}
反复跑不会动 115 上的任何东西，只是读。
"""
import argparse, json, random, sys, time, urllib.request
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = json.loads((ROOT / 'site.json').read_text())
S, P, STRM = site['site'], site['ports'], site.get('strm', {})
MCP_URL = f"http://127.0.0.1:{P.get('mcp', 11502)}/mcp"
DEFAULT_OUT = pathlib.Path(S['data_root']) / 'strm-sync' / 'inventory.json'


class MCP:
    def __init__(self, url):
        self.url, self.sid, self.n = url, None, 0
        self._post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                               "clientInfo": {"name": "inv", "version": "1"}}})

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

    def call(self, name, args, retries=2):
        for i in range(retries + 1):
            try:
                self.n += 1
                r = self._post({"jsonrpc": "2.0", "id": self.n, "method": "tools/call",
                                "params": {"name": name, "arguments": args}})
                return json.loads(r["result"]["content"][0]["text"])
            except Exception:
                if i == retries:
                    raise
                time.sleep(2 + 3 * i)
                self.__init__(self.url)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(DEFAULT_OUT))
    ap.add_argument('--qps', type=float, default=1.2)
    a = ap.parse_args()
    delay = 1.0 / max(a.qps, 0.1)
    m = MCP(MCP_URL)
    nodes, children = {}, {}
    stats = {'dirs': 0, 'files': 0, 'pages': 0}

    def walk(cid, path):
        stats['dirs'] += 1
        offset, page = 0, 200
        while True:
            got = m.call('list_files', {'cid': cid, 'limit': page, 'offset': offset}).get('data') or []
            time.sleep(delay + random.uniform(0, delay * 0.4))
            for d in got:
                fid = d['fid']
                nodes[fid] = {
                    'fid': fid, 'pid': d.get('pid'), 'name': d['fn'],
                    'dir': d.get('fc') == '0', 'pc': d.get('pc'),
                    'size': int(d.get('fs') or 0) if d.get('fs') else None,
                    'path': path,
                }
                children.setdefault(cid, []).append(fid)
                if d.get('fc') == '0':
                    walk(fid, path + '/' + d['fn'])
                else:
                    stats['files'] += 1
            if len(got) < page:
                break
            offset += page
            stats['pages'] += 1

    roots = STRM.get('roots', [])
    for r in roots:
        print(f'扫描 [{r["name"]}] ...', flush=True)
        walk(r['cid'], r['name'])

    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({'roots': roots, 'nodes': nodes, 'children': children,
                               'stats': stats}, ensure_ascii=False))
    print(f'目录 {stats["dirs"]} / 文件 {stats["files"]} / 翻页 {stats["pages"]} -> {out}')
    print(f'快照大小 {out.stat().st_size/1024/1024:.1f} MB')


if __name__ == '__main__':
    main()
