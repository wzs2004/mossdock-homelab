#!/usr/bin/env python3
"""把 115 网盘里的影视目录同步成 strm 文件，供 VidHub / Emby 直接读。

和 strm_generate.py 的区别：这个脚本**可重复运行**，是「同步」而不是「一次性生成」：
  - 新文件      -> 补 strm
  - 改了文件名  -> 改写 strm（pickcode 不变，地址跟着变）
  - 网盘里删了  -> 删掉对应 strm，并清理空目录
  - 内容没变    -> 跳过，不碰文件

配置在 site.json 的 strm 段（roots / qps）；状态存在 <data_root>/strm-sync/state.json。

用法：
    python3 scripts/strm_sync.py                # 正常同步
    python3 scripts/strm_sync.py --dry-run      # 只看会做什么
    python3 scripts/strm_sync.py --only 电影    # 只同步一个根
    python3 scripts/strm_sync.py --qps 0.5      # 放慢，风控敏感时用

依赖本机运行中的 115-Desktop（MCP 127.0.0.1:11502）。App 没开时会直接报错退出。
"""
import argparse, json, os, random, sys, time, urllib.parse, urllib.request
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = json.loads((ROOT / 'site.json').read_text())
D, P, S = site['domains'], site['ports'], site['site']
PLAY = site.get('play', {})
STRM = site.get('strm', {})
SECRET = PLAY.get('path_secret', '')
HOST = PLAY.get('public_host') or D.get('play_tunnel')
BASE = f"https://{HOST}/{SECRET}/d/" if SECRET else f"https://{HOST}/d/"
MCP_HOST = os.environ.get('STRM_MCP_HOST', '127.0.0.1')   # 容器里跑时指向 host.docker.internal
MCP_URL = f"http://{MCP_HOST}:{P.get('mcp', 11502)}/mcp"
OUT_ROOT = pathlib.Path(S['nas_root']) / 'WebDAV' / 'media'
STATE = pathlib.Path(S['data_root']) / STRM.get('state_dir', 'strm-sync') / 'state.json'

VIDEO_EXT = {'.mkv', '.mp4', '.avi', '.rmvb', '.ts', '.m2ts', '.mov', '.wmv',
             '.flv', '.webm', '.iso', '.mpg', '.mpeg', '.m4v'}


class MCP:
    def __init__(self, url):
        self.url, self.sid, self.n = url, None, 0
        self._post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                               "clientInfo": {"name": "strm-sync", "version": "1"}}})

    def _post(self, payload):
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode(), method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Accept", "application/json, text/event-stream")
        if MCP_HOST != '127.0.0.1':
            # 115-Desktop 的 MCP 会校验 Host，容器里访问必须伪装成本机
            req.add_header("Host", f"127.0.0.1:{P.get('mcp', 11502)}")
        if self.sid:
            req.add_header("mcp-session-id", self.sid)
        with urllib.request.urlopen(req, timeout=40) as r:
            self.sid = r.headers.get("mcp-session-id", self.sid)
            body = r.read().decode("utf-8", "replace")
        for line in body.splitlines():
            if line.startswith("data: "):
                return json.loads(line[6:])
        raise RuntimeError("MCP 返回为空")

    def call(self, name, args, retries=2):
        for attempt in range(retries + 1):
            try:
                self.n += 1
                r = self._post({"jsonrpc": "2.0", "id": self.n, "method": "tools/call",
                                "params": {"name": name, "arguments": args}})
                return json.loads(r["result"]["content"][0]["text"])
            except Exception:
                if attempt == retries:
                    raise
                time.sleep(2 + attempt * 3)
                self.__init__(self.url)


def safe(name):
    return name.replace('/', '／')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--only', default=None)
    ap.add_argument('--qps', type=float, default=float(STRM.get('qps', 1.0)))
    a = ap.parse_args()
    delay = 1.0 / max(a.qps, 0.1)

    # NAS 没挂载就退出：否则会在系统盘上凭空造出目录
    nas_root = pathlib.Path(S['nas_root'])
    if not (nas_root.exists() and os.path.ismount(nas_root)):
        sys.exit(f'NAS 未挂载（{nas_root}），本轮跳过')
    lock = STATE.parent / 'sync.lock'
    if lock.exists():
        age = time.time() - lock.stat().st_mtime
        if age < 20 * 60:      # 一轮全量约 13 分钟；超过 20 分钟视为上次异常退出留下的死锁
            sys.exit(f'上一轮还在跑（锁 {age/60:.0f} 分钟），本轮跳过')
        lock.unlink(missing_ok=True)
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(str(os.getpid()))

    roots = STRM.get('roots', [])
    if a.only:
        roots = [r for r in roots if r['name'] == a.only]
    if not roots:
        sys.exit('site.json 里没有可用的 strm.roots')

    try:
        m = MCP(MCP_URL)
        m.call('list_files', {'cid': roots[0]['cid'], 'limit': 1})
    except Exception as e:
        sys.exit(f'连不上 115-Desktop 的 MCP（127.0.0.1:{P.get("mcp", 11502)}）：{e}\n请确认 115-Desktop 正在运行。')

    state = {}
    if STATE.exists():
        try:
            state = json.loads(STATE.read_text())
        except Exception:
            state = {}
    seen, stats = {}, {'dirs': 0, 'files': 0, 'new': 0, 'updated': 0, 'same': 0,
                       'deleted': 0, 'pages': 0, 'collide': 0}

    def walk(cid, root_name, rel):
        stats['dirs'] += 1
        offset, page = 0, 200
        data = []
        while True:
            got = m.call('list_files', {'cid': cid, 'limit': page, 'offset': offset}).get('data') or []
            data.extend(got)
            time.sleep(delay + random.uniform(0, delay * 0.4))
            if len(got) < page:
                break
            offset += page
            stats['pages'] += 1
        # 先按目标 strm 归并：同目录下同名不同后缀（如 1080p/.mkv 与 720p/.mp4）
        # 只保留体积最大的那个，其余记录后跳过，避免每轮互相覆盖
        grouped = {}
        for d in data:
            name = d['fn']
            if d.get('fc') == '0':
                walk(d['fid'], root_name, rel / safe(name))
                continue
            if os.path.splitext(name)[1].lower() not in VIDEO_EXT:
                continue
            target = OUT_ROOT / root_name / rel / (os.path.splitext(safe(name))[0] + '.strm')
            grouped.setdefault(target, []).append(d)

        for target, cands in grouped.items():
            stats['files'] += len(cands)
            if len(cands) > 1:
                cands.sort(key=lambda x: int(x.get('fs') or 0), reverse=True)
                for extra in cands[1:]:
                    stats['collide'] += 1
                    collide_log.append(f'{target.relative_to(OUT_ROOT)}  丢弃 {extra["fn"]}')
            d = cands[0]
            url = BASE + d['pc'] + '/' + urllib.parse.quote(d['fn'])
            seen[str(target)] = url
            if target.exists():
                old = target.read_text(encoding='utf-8', errors='replace').strip()
                if old == url:
                    stats['same'] += 1
                    continue
                stats['updated'] += 1
                if not a.dry_run:
                    target.write_text(url + '\n', encoding='utf-8')
            else:
                stats['new'] += 1
                if not a.dry_run:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(url + '\n', encoding='utf-8')
            if (stats['new'] + stats['updated']) % 100 == 0:
                print(f'  ... 新增 {stats["new"]} / 更新 {stats["updated"]}', flush=True)

    collide_log = []
    for r in roots:
        print(f'扫描 [{r["name"]}] ...', flush=True)
        walk(r['cid'], r['name'], pathlib.Path())

    # 删除网盘里已经不存在的
    root_names = [r['name'] for r in roots]
    if not a.only:
        for f in OUT_ROOT.rglob('*.strm'):
            rel = f.relative_to(OUT_ROOT)
            if rel.parts[0] not in root_names:
                continue
            if str(f) in seen:
                continue
            stats['deleted'] += 1
            if a.dry_run:
                print(f'  [del] {rel}')
            else:
                f.unlink(missing_ok=True)
        # 清空目录
        if not a.dry_run:
            for d in sorted(OUT_ROOT.rglob('*'), key=lambda p: -len(p.parts)):
                if d.is_dir() and d.relative_to(OUT_ROOT).parts[0] in root_names:
                    try:
                        d.rmdir()
                    except OSError:
                        pass

    if not a.dry_run:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps({'updated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                                     'roots': roots, 'count': len(seen)},
                                    ensure_ascii=False, indent=1))

    tag = '[dry-run] ' if a.dry_run else ''
    if collide_log:
        log = STATE.parent / 'collisions.txt'
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text('\n'.join(collide_log), encoding='utf-8')
        print(f'  {len(collide_log)} 个同名冲突，已记录到 {log}')
    print(f'{tag}目录 {stats["dirs"]}（翻页 {stats["pages"]}）/ 视频 {stats["files"]} / 新增 {stats["new"]} / '
          f'更新 {stats["updated"]} / 未变 {stats["same"]} / 删除 {stats["deleted"]} / 冲突 {stats["collide"]}')
    print(f'输出 {OUT_ROOT}')
    # 顺带刷新「学习库」网页（asbplayer 入口）
    try:
        import subprocess
        subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve().parent / 'lr_index.py')],
                       check=False, timeout=300)
    except Exception as exc:
        print(f'  （学习库页面刷新跳过: {exc}）')
    lock.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
