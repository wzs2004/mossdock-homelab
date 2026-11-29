#!/usr/bin/env python3
"""读取 115 上视频文件的头部元信息（分辨率/编码/音轨/帧率/HDR），供改名模板填充。

    python3 scripts/media_probe.py --only 电影 --limit 5
    python3 scripts/media_probe.py --only 电影          # 全量，结果缓存

原理：MKV 的 Segment Info + Tracks 都在文件开头，下 1MB 就能解析；
结果按 pickcode 缓存在 $data_root/strm-sync/probe-cache.json，重复跑不会再下载。
"""
import argparse, json, os, re, struct, subprocess, sys, time
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = json.loads((ROOT / 'site.json').read_text())
S = site['site']
PLAY = site.get('play', {})
SECRET = PLAY.get('path_secret', '')
HOST = PLAY.get('public_host') or site['domains'].get('play_tunnel')
BASE = f"https://{HOST}/{SECRET}/d/" if SECRET else f"https://{HOST}/d/"
INV = pathlib.Path(S['data_root']) / 'strm-sync' / 'inventory.json'
CACHE = pathlib.Path(S['data_root']) / 'strm-sync' / 'probe-cache.json'
FOLDER_CACHE = pathlib.Path(S['data_root']) / 'strm-sync' / 'probe-folders.json'
VIDEO = {'.mkv', '.mp4', '.avi', '.rmvb', '.ts', '.m2ts', '.mov', '.wmv', '.flv', '.webm', '.iso', '.m4v'}

EBML = {
    0x18538067: 'Seg', 0x1549A966: 'Info', 0x1654AE6B: 'Tracks', 0xAE: 'TE',
    0x1F43B675: 'Cluster', 0xB0: 'PixelWidth', 0xBA: 'PixelHeight',
    0x86: 'CodecID', 0x83: 'TrackType', 0xE1: 'Audio', 0xE0: 'Video', 0x9F: 'Channels',
    0x6D80: 'ContentEnc', 0x23E383: 'DefaultDuration', 0x2EB524: 'ColourSpace',
    0x55B0: 'Colour', 0x55BA: 'Transfer', 0x55B9: 'Matrix',
    0x76A4: 'MasterMeta', 0x22B59C: 'Lang', 0x536E: 'Name', 0x4489: 'Dur',
    0x54B0: 'DisplayWidth', 0x54BA: 'DisplayHeight',
}


def vint(buf, p, keep):
    b = buf[p]
    n = 1
    for i in range(8):
        if b & (0x80 >> i):
            n = i + 1
            break
    v = b if keep else (b & (0xFF >> n))
    for k in range(1, n):
        v = (v << 8) | buf[p + k]
    return v, p + n


def parse_mkv(buf):
    out = {'tracks': [], 'width': None, 'height': None, 'fps': None, 'hdr': False}

    def read_track(s, e):
        tr = {'lang': '', 'name': '', 'codec': '', 'type': None, 'channels': None}
        p = s
        while p < e:
            try:
                eid, p2 = vint(buf, p, True)
                if eid == 0x1F43B675:
                    break
                sz, p3 = vint(buf, p2, False)
            except (IndexError, struct.error):
                break
            if p3 + sz > e:
                sz = e - p3
            nm = EBML.get(eid)
            if nm == 'CodecID':
                tr['codec'] = buf[p3:p3 + sz].decode('ascii', 'replace')
            elif nm == 'TrackType' and sz == 1:
                tr['type'] = buf[p3]
            elif nm == 'Channels':
                tr['channels'] = int.from_bytes(buf[p3:p3 + sz], 'big')
            elif nm == 'Lang':
                tr['lang'] = buf[p3:p3 + sz].decode('ascii', 'replace')
            elif nm == 'Name':
                tr['name'] = buf[p3:p3 + sz].decode('utf-8', 'replace')
            elif nm == 'DefaultDuration' and sz <= 8:
                ns = int.from_bytes(buf[p3:p3 + sz], 'big')
                if ns:
                    out['fps'] = round(1e9 / ns, 3)
            elif nm in ('Video', 'Audio', 'Colour'):
                # 子元素：直接读里面关心的字段
                q = p3
                while q < p3 + sz:
                    try:
                        sid, q2 = vint(buf, q, True)
                        ssz, q3 = vint(buf, q2, False)
                    except (IndexError, struct.error):
                        break
                    snm = EBML.get(sid)
                    if snm == 'PixelWidth':
                        out['width'] = int.from_bytes(buf[q3:q3 + ssz], 'big')
                    elif snm == 'PixelHeight':
                        out['height'] = int.from_bytes(buf[q3:q3 + ssz], 'big')
                    elif snm == 'DefaultDuration' and ssz <= 8:
                        ns = int.from_bytes(buf[q3:q3 + ssz], 'big')
                        if ns:
                            out['fps'] = round(1e9 / ns, 3)
                    elif snm == 'Channels':
                        tr['channels'] = int.from_bytes(buf[q3:q3 + ssz], 'big')
                    elif snm == 'Transfer':
                        if int.from_bytes(buf[q3:q3 + ssz], 'big') in (16, 18):
                            out['hdr'] = True
                    q = q3 + ssz
            p = p3 + sz
        out['tracks'].append(tr)

    def walk(s, e, depth=0):
        p = s
        while p < e and depth < 8:
            try:
                eid, p2 = vint(buf, p, True)
                if eid == 0x1F43B675:
                    return
                sz, p3 = vint(buf, p2, False)
            except (IndexError, struct.error):
                return
            if p3 + sz > e:
                sz = e - p3
            nm = EBML.get(eid)
            if nm == 'TE':
                read_track(p3, p3 + sz)
            elif nm in ('Seg', 'Info', 'Tracks', 'Audio', 'Colour', 'MasterMeta'):
                walk(p3, p3 + sz, depth + 1)
            elif nm == 'PixelWidth':
                out['width'] = int.from_bytes(buf[p3:p3 + sz], 'big')
            elif nm == 'PixelHeight':
                out['height'] = int.from_bytes(buf[p3:p3 + sz], 'big')
            elif nm == 'DefaultDuration' and sz <= 8:
                ns = int.from_bytes(buf[p3:p3 + sz], 'big')
                if ns:
                    out['fps'] = round(1e9 / ns, 3)
            elif nm == 'Transfer':
                if int.from_bytes(buf[p3:p3 + sz], 'big') in (16, 18):
                    out['hdr'] = True
            p = p3 + sz
    walk(0, len(buf))
    return out


VC = [('V_MPEGH/ISO/HEVC', 'x265'), ('V_MPEG4/ISO/AVC', 'x264'), ('V_AV1', 'AV1'),
      ('V_MPEG2', 'MPEG2'), ('V_MPEG4/ISO/ASP', 'XviD')]
AC = [('A_EAC3', 'DDP'), ('A_AC3', 'AC3'), ('A_AAC', 'AAC'), ('A_DTS', 'DTS'),
      ('A_TRUEHD', 'TrueHD'), ('A_FLAC', 'FLAC'), ('A_OPUS', 'Opus')]


def digest(info):
    t = {'videoFormat': '', 'video_codec': '', 'effect': '', 'audioCodec': '',
         'frame_rate': '', 'channels': ''}
    h = info.get('height') or 0
    if h >= 2000:
        t['videoFormat'] = '2160p'
    elif h >= 1000:
        t['videoFormat'] = '1080p'
    elif h >= 700:
        t['videoFormat'] = '720p'
    elif h:
        t['videoFormat'] = f'{h}p'
    for tr in info.get('tracks', []):
        codec = tr.get('codec') or ''
        if tr.get('type') == 1:
            for pre, name in VC:
                if codec.startswith(pre):
                    t['video_codec'] = name
                    break
            if info.get('hdr'):
                t['effect'] = 'HDR'
        elif tr.get('type') == 2:
            for pre, name in AC:
                if codec.startswith(pre):
                    ch = tr.get('channels') or 0
                    mp = {1: '1.0', 2: '2.0', 6: '5.1', 8: '7.1'}
                    suffix = mp.get(ch, '')
                    sep = '' if name in ('DDP', 'AAC', 'Opus') else '.'
                    t['audioCodec'] = (name + sep + suffix) if suffix else name
                    t['channels'] = suffix
                    break
    if info.get('fps'):
        f = info['fps']
        for std in (23.976, 24, 25, 29.97, 30, 50, 59.94, 60, 23.98):
            if abs(f - std) < 0.05:
                t['frame_rate'] = str(std)
                break
    return t


def fetch_head(url, nbytes=524288):
    p = '/tmp/probe_head.bin'
    subprocess.run(['curl', '-s', '-m', '40', '-L', '-A', 'probe/1.0',
                    '-H', f'Range: bytes=0-{nbytes-1}', '-o', p, url], check=False)
    try:
        return open(p, 'rb').read()
    except OSError:
        return b''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default=None)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--qps', type=float, default=2.0)
    a = ap.parse_args()
    if not INV.exists():
        sys.exit('先跑 scripts/115_inventory.py')
    inv = json.loads(INV.read_text())
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    folders = json.loads(FOLDER_CACHE.read_text()) if FOLDER_CACHE.exists() else {}

    nodes, children = inv['nodes'], inv['children']
    roots = [r for r in inv['roots'] if not a.only or r['name'] == a.only]
    todo = []
    for r in roots:
        stack = [r['cid']]
        while stack:
            cur = stack.pop()
            for c in children.get(cur, []):
                n = nodes[c]
                if n['dir']:
                    stack.append(c)
                elif os.path.splitext(n['name'])[1].lower() in VIDEO and n.get('pc'):
                    todo.append(n)
    if a.limit:
        todo = todo[:a.limit]
    print(f'待探测 {len(todo)} 个文件，已有缓存 {len(cache)}', flush=True)
    done = 0
    for n in todo:
        pc = n['pc']
        pid = str(n.get('pid') or '')
        if pc in cache:
            folders.setdefault(pid, cache[pc])
            continue
        if pid in folders:
            # 同目录已探过一集，参数直接复用（同一部剧编码一致）
            cache[pc] = folders[pid]
            continue
        ext = os.path.splitext(n['name'])[1].lower()
        url = BASE + pc + '/' + urllib.parse.quote(n['name'])
        buf = fetch_head(url)
        info = parse_mkv(buf) if buf[:4] == b'\x1a\x45\xdf\xa3' else {}
        if buf[:4] == b'\x1a\x45\xdf\xa3' and not info.get('tracks'):
            # 头部有封面/附件时 Tracks 会更靠后，退回大块重试
            buf = fetch_head(url, 3 * 1048576)
            info = parse_mkv(buf)
        d = digest(info)
        d['ext'] = ext
        cache[pc] = d
        if pid:
            folders.setdefault(pid, d)
        done += 1
        if done % 25 == 0:
            CACHE.parent.mkdir(parents=True, exist_ok=True)
            CACHE.write_text(json.dumps(cache, ensure_ascii=False))
            print(f'  已探测 {done}（缓存 {len(cache)}）', flush=True)
        time.sleep(1.0 / max(a.qps, 0.1))
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False))
    FOLDER_CACHE.write_text(json.dumps(folders, ensure_ascii=False))
    print(f'完成，本轮探测 {done} 个文件（覆盖 {len(folders)} 个目录），缓存共 {len(cache)}')


if __name__ == '__main__':
    import urllib.parse
    main()
