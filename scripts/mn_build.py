#!/usr/bin/env python3
"""学习站 → MarginNote 5 整体库（.marginnotes）生成器。

基于 Prober 验证过的原型：复制 MN5 自带样例 .marginnotes（SQLite），
改写 ZTOPIC 标题/ID，写入 ZBOOKNOTE 节点（目录树）与卡片（名词解释/简答题）。

用法：
  python3 scripts/mn_build.py --slug oral-prosthodontics --out ~/Downloads/口腔修复学-学习站.marginnotes
  python3 scripts/mn_build.py --slug dental-materials    --out ~/Downloads/牙科修复材料学-学习站.marginnotes

说明：层级用 ZMINDLINKS（| 分隔子节点 ZNOTEID；在 MN 自带样例库里实测就是脑图父子链接）。
      导入需要在 MarginNote 5 界面里点确认，不能全自动。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import plistlib
import shutil
import sqlite3
import sys
import time
import unicodedata
import uuid
from pathlib import Path

HOME = Path.home()
MN_TEMPLATE_SRC = HOME / 'Library/Containers/QReader.MarginStudy.easy/Data/tmp/引导：你的第一个实验(2026-03-10-21-38-26).marginnotes'
TEMPLATE = HOME / 'Library/Application Support/study-sync/mn_template.marginnotes'
if not TEMPLATE.exists() and MN_TEMPLATE_SRC.exists():
    TEMPLATE.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(MN_TEMPLATE_SRC, TEMPLATE)
# MN5 实体 ID 必须从样例库读，主库 ZTOPIC=11 / ZBOOKNOTE=5，写错会被导入器忽略
_tpl_conn = sqlite3.connect(str(TEMPLATE))
NOTE_ENT = _tpl_conn.execute('select Z_ENT from ZBOOKNOTE limit 1').fetchone()[0]
TOPIC_ENT = _tpl_conn.execute('select Z_ENT from ZTOPIC limit 1').fetchone()[0]
_note_tpl_row = _tpl_conn.execute('select * from ZBOOKNOTE limit 1').fetchone()
_note_tpl_cols = [r[1] for r in _tpl_conn.execute('pragma table_info(ZBOOKNOTE)')]
NOTE_TEMPLATE = dict(zip(_note_tpl_cols, _note_tpl_row)) if _note_tpl_row else {}
STRUCT_KEYS = ('ZMINDCLOSE','ZUSNFTS','ZUSNPROPERTIES',
               'ZHIGHLIGHT_STYLE','ZMEDIA_LIST')
# MN5 卡片颜色编码（App 二进制内说明）：mbooks-annotation%d%1x 末位十六进制 = 颜色索引-1，
# 1=Light Yellow, 2=Light Green, 3=Light Blue, 4=Light Pink, 5=Bright Yellow, 6=Bright Green,
# 7=Bright Cyan, 8=Red, 9=Orange, 10=Dark Green, 11=Dark Blue, 12=Dark Red,
# 13=White, 14=Light Gray, 15=Dark Gray, 16=Light Purple。
# 节点/简答沿用模板默认 2f（16=Light Purple）；名词解释卡片用 20（1=Light Yellow）。
STYLE_DEFAULT = 'mbooks-annotation2f'
STYLE_TERM = 'mbooks-annotation20'
# 物质卡：Light Blue（颜色索引 3 → 十六进制 2），与名词/解释黄卡(20)、简答紫卡(2f) 区分
STYLE_MATERIAL = 'mbooks-annotation22'
# MN 原生「目录 → 转化成脑图」生成的节点：根 note（标题=文档名、ZZINDEX=4096）+
# 目录节点（ZTYPE=6、ZZINDEX=20480，父子关系写在 ZMINDLINKS；样式由 MN 自己给）
TOC_ROOT_ZZINDEX = 4096
TOC_NODE_ZZINDEX = 20480
TOC_NODE_TYPE = 6
TOC_ROOT_STYLE = 'mbooks-annotation2'
TOC_ROOT_RECOGNIZE = '{"mapConfig":{"layoutMode":100}}'
# MN5 子脑图根：ZBOOKNOTE.ZZINDEX 带 0x08000000 (134217728) 位（Prober 从
# WebViewerKernel 前端源码 kt(o,Eo) 反出，本地小库导入实测：菜单「主脑图」下拉
# 出现「名词解释」，子卡自动带 ZCHILDMAPNOTEID）。目录章节根不加此位。
CHILD_MAP_BIT = 1 << 27  # 134217728
# 按内容类型分组：目录章节保持独立根不变；名词解释/简答各自作为一个子脑图，
# 所有卡片以该根为父节点挂在它下面（成为一个整体，而不是散落的根级卡片）
TERM_ROOT_TITLE = '名词解释'
SHORT_ROOT_TITLE = '简答题'
MATERIAL_ROOT_TITLE = '物质'
# 子脑图根 ZZINDEX 低位的固定序号（1=名词解释 2=简答题 3=物质）
GROUP_INDEX = {TERM_ROOT_TITLE: 1, SHORT_ROOT_TITLE: 2, MATERIAL_ROOT_TITLE: 3}
MATERIAL_SITE_URL = 'https://play.mossdock.autos/study/dental-materials/#materials'
_tpl_conn.close()
BOOKS = {
    'oral-prosthodontics': {
        'title': '口腔修复学（学习站）',
        'toc': HOME / 'Documents/学习记录/二组/口腔修复学学习站/toc.json',
        'quiz': Path('/Volumes/NAS/WebDAV/lr/study/oral-prosthodontics/quiz.json'),
        'pdf': HOME / 'Zotero/storage/C86ILUFX/周永胜 等 - 2020 - 口腔修复学 第3版.pdf',
    },
    'dental-materials': {
        'title': '牙科修复材料学（学习站）',
        'toc': HOME / 'Documents/学习记录/二组/牙科材料学学习站/toc.json',
        'quiz': Path('/Volumes/NAS/WebDAV/lr/study/dental-materials/quiz.json'),
        'pdf': HOME / 'Zotero/storage/WPSDVMPQ/牙科修复材料学.pdf',
        'materials': HOME / 'Documents/学习记录/二组/牙科材料学学习站/materials-cards.json',
    },
}


# 这两本大 PDF 的 MN 文档 ID（ZMD5LONG）：MN 对 >100MB 的 PDF 生成的 64 位 ID
# 不等于「文件 MD5×2」（小文件才相等）；优先读 MN 写在 Documents 的 .<file>.md5 侧车，
# 侧车缺失时用这两本的实测值按标准 MD5 兜底。
_MN_MD5LONG_BY_STD = {
    '0344925e1e5e33cba96e3778977dde9c': '74151778f940cf94ee57d6444a90e73637b8f7a7f948fcd770ff8e2a6addebca',
    '08c78ea3569e5771099641af113b046f': '7239dac006e19049f891688159aff4d5183b4e49df760c7537ad8f755625143d',
}


def mn_md5long(pdf_path, std_md5):
    p = Path(pdf_path)
    sc = p.parent / ('.' + p.name + '.md5')
    try:
        v = sc.read_text(encoding='utf-8').strip().lower()
        if len(v) == 64 and all(c in '0123456789abcdef' for c in v):
            return v
    except OSError:
        pass
    return _MN_MD5LONG_BY_STD.get(std_md5, std_md5 * 2)


def pdf_meta(pdf_path):
    """PDF 元数据：ZMD5=MN 文档 ID 前 32 位、ZMD5LONG=MN 文档 ID（64 位，来自侧车/实测表）。"""
    p = Path(pdf_path).expanduser()
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    std = h.hexdigest()
    long = mn_md5long(p, std)
    return {'path': p, 'filename': p.name, 'stem': p.stem, 'md5': long[:32],
            'md5long': long, 'std_md5': std}


def _norm_text(s):
    s = unicodedata.normalize('NFKC', str(s or '')).lower()
    return ''.join(ch for ch in s if ch.isalnum())


class PdfLocator:
    """在 PDF 指定页上找证据文本的 bbox，换算成 MN 坐标（左下原点）。

    ZSTARTPOS = "x0,pageH-y0"；ZENDPOS = "x1,pageH-y1"（PyMuPDF 左上原点）。
    找不到精确文本时用更短窗口找；仍找不到则框该页第一行/页首区域（页码仍正确）。
    """

    def __init__(self, pdf_path):
        import fitz
        self.fitz = fitz
        self.doc = fitz.open(str(pdf_path))
        self.page_count = self.doc.page_count
        self._cache = {}
        self._pages = None

    def _index(self, pno):
        if pno in self._cache:
            return self._cache[pno]
        page = self.doc[pno - 1]
        H = float(page.rect.height)
        chars, boxes = [], []
        raw = page.get_text('rawdict')
        for b in raw.get('blocks', []):
            for l in b.get('lines', []):
                for sp in l.get('spans', []):
                    for ch in sp.get('chars', []):
                        for c in _norm_text(ch.get('c', '')):
                            chars.append(c)
                            boxes.append(ch['bbox'])
        text = ''.join(chars)
        self._cache[pno] = (text, boxes, H)
        return self._cache[pno]

    @staticmethod
    def _pos(boxes, idx, n, H):
        x0 = min(b[0] for b in boxes[idx:idx + n])
        y0 = min(b[1] for b in boxes[idx:idx + n])
        x1 = max(b[2] for b in boxes[idx:idx + n])
        y1 = max(b[3] for b in boxes[idx:idx + n])
        if x1 - x0 < 1:
            x1 = x0 + 1
        if y1 - y0 < 1:
            y1 = y0 + 1
        return f'{x0:.6f},{H - y0:.6f}', f'{x1:.6f},{H - y1:.6f}'

    def _all_pages(self):
        if self._pages is None:
            self._pages = [_norm_text(p.get_text()) for p in self.doc]
        return self._pages

    def locate_exact(self, text, near_page=None, highlight=None, level='a'):
        """整本 PDF 里原样查找 text（归一化后完全包含）；取离 near_page 最近的命中页。
        找不到返回 None（不会 fallback 到页首）。"""
        cn = _norm_text(text)
        if not cn:
            return None
        pages = self._all_pages()
        hit_pages = [i + 1 for i, t in enumerate(pages) if cn in t]
        if not hit_pages:
            return None
        try:
            hint = int(near_page or 1)
        except Exception:
            hint = 1
        hint = min(max(hint, 1), self.page_count)
        pno = min(hit_pages, key=lambda x: abs(x - hint))
        pt, boxes, H = self._index(pno)
        i = pt.find(cn)
        if i < 0:
            for p2 in hit_pages:
                pt, boxes, H = self._index(p2)
                i = pt.find(cn)
                if i >= 0:
                    pno = p2
                    break
        if i < 0:
            return None
        st, en = self._pos(boxes, i, len(cn), H)
        hl = (str(highlight).strip() if highlight is not None else str(text).strip())[:300]
        return {'page': pno, 'highlight': hl, 'start': st, 'end': en, 'matched': str(text).strip(), 'level': level}

    def locate(self, page_no, candidates, highlight=None, search_all=False):
        """返回 {'page','highlight','start','end','matched'}；无合法页返回 None。"""
        if not page_no or not (1 <= int(page_no) <= self.page_count):
            return None
        pno = int(page_no)
        cands = []
        for c in candidates:
            c = str(c or '').strip()
            if c and c not in cands:
                cands.append(c)
        global_pages = self._all_pages() if search_all else None
        for cand in cands:
            cn = _norm_text(cand)
            if not cn:
                continue
            # 卡片证据：不受题库旧 page 限制，先在全 PDF 找原文所在页（就近原页）
            global_sub = None
            if global_pages is not None:
                hit_pages = []
                for sub in (cn, cn[:20], cn[:12], cn[:8]):
                    if len(sub) < 5:
                        continue
                    hp = [i + 1 for i, t in enumerate(global_pages) if sub in t]
                    if hp:
                        hit_pages, global_sub = hp, sub
                        break
                if not hit_pages and len(cn) > 8:
                    # 证据含 OCR 异体字/符号时退到 12/8 字滑窗全 PDF 查找（步长 4）
                    for L in (12, 8):
                        for st in range(0, max(1, len(cn) - L + 1), 4):
                            sub = cn[st:st + L]
                            hp = [i + 1 for i, t in enumerate(global_pages) if sub in t]
                            if hp:
                                hit_pages, global_sub = hp, sub
                                break
                        if hit_pages:
                            break
                if hit_pages:
                    pno = min(hit_pages, key=lambda x: abs(x - int(page_no)))
            text, boxes, H = self._index(pno)
            hits = []
            idx = text.find(cn)
            if idx >= 0:
                hits.append((idx, len(cn)))
            if not hits and global_sub:
                idx = text.find(global_sub)
                if idx >= 0:
                    hits.append((idx, len(global_sub)))
            if not hits:
                L = len(cn)
                for W in (20, 12, 8, 5):
                    if L < W:
                        continue
                    # 先试开头，再试中间若干窗口
                    starts = sorted(set([0, max(0, L // 4 - W // 2), max(0, L // 2 - W // 2),
                                         max(0, L - W)] + list(range(0, min(L - W + 1, 12)))))
                    for st in starts:
                        sub = cn[st:st + W]
                        i = text.find(sub)
                        if i >= 0:
                            hits.append((i, W))
                            break
                    if hits:
                        break
            if hits:
                i, n = hits[0]
                start, end = self._pos(boxes, i, n, H)
                hl = (str(highlight).strip() if highlight is not None else cand)[:300]
                return {'page': pno, 'highlight': hl, 'start': start, 'end': end, 'matched': cand}
        # fallback：该页第一行（或页首固定区域）
        page = self.doc[pno - 1]
        H = float(page.rect.height)
        W = float(page.rect.width)
        bbox = None
        d = page.get_text('dict')
        for b in d.get('blocks', []):
            for l in b.get('lines', []):
                bb = l.get('bbox')
                if bb and bb[2] > bb[0] and bb[3] > bb[1]:
                    bbox = bb
                    break
            if bbox:
                break
        if not bbox:
            bbox = (72.0, 72.0, max(80.0, min(W - 72.0, 500.0)), 96.0)
        x0, y0, x1, y1 = [float(v) for v in bbox]
        if x1 - x0 < 1:
            x1 = x0 + 1
        if y1 - y0 < 1:
            y1 = y0 + 1
        hl = (str(highlight).strip() if highlight is not None else (cands[0] if cands else ''))[:300]
        return {'page': pno, 'highlight': hl,
                'start': f'{x0:.6f},{H - y0:.6f}', 'end': f'{x1:.6f},{H - y1:.6f}', 'matched': None}

    def close(self):
        try:
            self.doc.close()
        except Exception:
            pass


def attach_pdf(conn, topic_id, pdf_info, locator):
    """写 ZBOOK / ZBOOKCONFIG / ZTOPIC.ZLOCALBOOKMD5，把 PDF 绑定到学习集。"""
    md5, md5long = pdf_info['md5'], pdf_info['md5long']
    zbook_ent = conn.execute('select Z_ENT from ZBOOK limit 1').fetchone()
    zbook_ent = zbook_ent[0] if zbook_ent else 1
    cfg_ent = conn.execute('select Z_ENT from ZBOOKCONFIG limit 1').fetchone()
    cfg_ent = cfg_ent[0] if cfg_ent else 2
    conn.execute('delete from ZBOOK')
    conn.execute('delete from ZBOOKCONFIG')
    conn.execute('insert into ZBOOK (Z_PK,Z_ENT,Z_OPT,ZLASTVISIT,ZCURRENTTOPICID,ZFILE,ZMD5,ZMD5LONG,ZPATH) values (?,?,?,?,?,?,?,?,?)',
                 (1, zbook_ent, 1, 0, topic_id, pdf_info['filename'], md5, md5long, ''))
    conn.execute('insert into ZBOOKCONFIG (Z_PK,Z_ENT,Z_OPT,ZCURRPAGE,ZFONTSCALE,ZMD5,ZMD5LONG,ZTITLE) values (?,?,?,?,?,?,?,?)',
                 (1, cfg_ent, 1, 1, 1.0, md5, md5long, pdf_info['stem']))
    conn.execute('update ZTOPIC set ZLOCALBOOKMD5=?, ZTOPICFLAGS=0, ZSYNCMODE=0 where ZTOPICID=?',
                 (md5long, topic_id))


def table_cols(conn, table):
    return [r[1] for r in conn.execute(f'pragma table_info({table})')]


def insert_row(conn, table, values, template_row=None):
    cols = table_cols(conn, table)
    d = {c: None for c in cols}
    if template_row:
        d.update(template_row)
    d.update(values)
    conn.execute(f'insert or replace into {table} (' + ','.join(cols) + ') values (' + ','.join('?' * len(cols)) + ')',
                 [d[c] for c in cols])


def new_topic(conn, title):
    tid = str(uuid.uuid4()).upper()
    cols = table_cols(conn, 'ZTOPIC')
    row = conn.execute('select * from ZTOPIC where Z_PK=1').fetchone()
    d = dict(zip(cols, row)) if row else {c: None for c in cols}
    d.update({'Z_PK': 1, 'ZTITLE': title, 'ZTOPICID': tid, 'Z_ENT': TOPIC_ENT,
              'ZBOOKLIST': None, 'ZMINDLINKS': None, 'ZTAGLIST': None,
              'ZDELNOTES': None, 'ZTHUMBNAILS': None, 'ZEVERNOTEID': None,
              'ZEXPORTEVERNOTEID': None, 'ZFORUMID': None})
    conn.execute('delete from ZTOPIC')
    conn.execute('delete from ZBOOKNOTE')
    conn.execute('delete from ZBOOKCONFIG')
    insert_row(conn, 'ZTOPIC', d)
    return tid


# ── 物质卡内嵌图 v5（MN5 ZNOTES PaintNote + ZMEDIA）──────────────────────────
# 2026-12-23 UI 实测通过（Bis-GMA 两图显示、缩放、重启仍在；见 SKILL.md 终章）：
#   * 图片评论在 ZBOOKNOTE.ZNOTES：NSKeyedArchiver bplist，$objects[1] = NSMutableArray，
#     每张图一个 NSMutableDictionary：{type:'PaintNote', paint:<md5(png 内层字节)>,
#     size:NSValue{NS.sizeval:'{W, H}', NS.special:2}, mnCommentId:<大写UUID>,
#     mnCommentDisplay:{v:1, collapsed:False}}。同卡两张图时每条都必须各自带唯一的
#     mnCommentId + mnCommentDisplay，否则只显示第一张（v3/v4 失败，v5 通过）。
#   * 图片字节必须是 PNG：JPEG 即使内联、即使字段齐全也不显示（v4）；产品图 JPG 用 PIL
#     转 PNG（保留原像素尺寸），PNG 原字节不动。
#   * ZMEDIA 行：ZMD5=md5(png 内层字节)、ZDATA=make_media_zdata(png)（NSMutableData bplist）、
#     Z_ENT 同库内既有行、Z_OPT=1、ZTHUMBNAIL NULL。
#   * ZBOOKNOTE.ZMEDIA_LIST 只列真实图片 token：'<md5>-<md5>-'（不含模板占位 token）。
#   * 大图导入后 MN 会把 ZDATA 外置到 <db>.files/<md5> 并置空——这是 MN 的正常转存。
# 默认封装与活库真实 NSMutableData 行同构；'rawbytes' 可直接存字节（模板 PNG 行同构）。
MEDIA_ZARCHIVE_FORM = 'nsmutabledata'
MEDIA_IMAGE_KINDS = ('structure', 'product')


def make_media_zdata(raw):
    """把原始图片字节包成 MN5 接受的 ZMEDIA.ZDATA（NSKeyedArchiver 二进制 plist）。"""
    if MEDIA_ZARCHIVE_FORM == 'rawbytes':
        objects = ['$null', raw]
    else:
        objects = [
            '$null',
            {'$class': plistlib.UID(2), 'NS.data': raw},
            {'$classname': 'NSMutableData', '$classes': ['NSMutableData', 'NSData', 'NSObject']},
        ]
    return plistlib.dumps({
        '$version': 100000, '$archiver': 'NSKeyedArchiver',
        '$top': {'root': plistlib.UID(1)}, '$objects': objects,
    }, fmt=plistlib.FMT_BINARY, sort_keys=True)


def material_image_paths(mc, base_dir):
    """按 materials-cards.json 的 images.structure / images.product 解析本地图片（结构图→产品图）。"""
    im = (mc or {}).get('images') or {}
    out = []
    for kind in MEDIA_IMAGE_KINDS:
        v = im.get(kind)
        if not isinstance(v, dict):
            continue
        rel = str(v.get('path') or '').strip()
        if not rel:
            continue
        p = Path(rel)
        if not p.is_absolute():
            p = Path(base_dir) / p
        out.append((kind, p))
    return out


def make_znotes(paints):
    """paints: [{'paint': md5, 'w': W, 'h': H, 'comment_id': uuid}] → NSKeyedArchiver bplist。

    与 MN 原生「图片评论」ZNOTES 同构（NSMutableArray[NSMutableDictionary{PaintNote 五键}]），
    并按 v5 实测给每条补上独立的 mnCommentId + mnCommentDisplay{v:1, collapsed:False}。
    """
    objs = ['$null', None]

    def add(o):
        objs.append(o)
        return len(objs) - 1

    md_class = add({'$classname': 'NSMutableDictionary',
                    '$classes': ['NSMutableDictionary', 'NSDictionary', 'NSObject']})
    dict_ids = []
    for p in paints:
        di = add(None)
        dict_ids.append(di)
        ki = [add(k) for k in ('type', 'paint', 'size', 'mnCommentId', 'mnCommentDisplay')]
        vt = add('PaintNote')
        vp = add(str(p['paint']))
        sv = add(None)
        si = add('{%d, %d}' % (int(p['w']), int(p['h'])))
        sci = add({'$classname': 'NSValue', '$classes': ['NSValue', 'NSObject']})
        objs[sv] = {'NS.sizeval': plistlib.UID(si), 'NS.special': 2, '$class': plistlib.UID(sci)}
        vc = add(str(p['comment_id']))
        dv = add(None)
        dk1 = add('v')
        dk2 = add('collapsed')
        dv1 = add(1)
        dv2 = add(False)
        objs[dv] = {'NS.keys': [plistlib.UID(dk1), plistlib.UID(dk2)],
                    'NS.objects': [plistlib.UID(dv1), plistlib.UID(dv2)],
                    '$class': plistlib.UID(md_class)}
        objs[di] = {'NS.keys': [plistlib.UID(i) for i in ki],
                    'NS.objects': [plistlib.UID(i) for i in (vt, vp, sv, vc, dv)],
                    '$class': plistlib.UID(md_class)}
    arr = add({'$classname': 'NSMutableArray', '$classes': ['NSMutableArray', 'NSArray', 'NSObject']})
    objs[1] = {'NS.objects': [plistlib.UID(i) for i in dict_ids], '$class': plistlib.UID(arr)}
    return plistlib.dumps({'$version': 100000, '$archiver': 'NSKeyedArchiver',
                           '$top': {'root': plistlib.UID(1)}, '$objects': objs},
                          fmt=plistlib.FMT_BINARY, sort_keys=True)


_PNG_CACHE = {}


def to_png_image(path):
    """读本地图片 → (png_bytes, w, h)；PNG 原字节不动，其它格式（JPEG…）用 PIL 转 PNG
    （保留原像素尺寸，与正式牙科写入时同一转换，product_composite.jpg → f6a726c1…）。
    文件缺失/空/转换失败返回 None（调用方跳过该图，不影响其余卡）。"""
    p = Path(path)
    try:
        st = p.stat()
        raw = p.read_bytes() if st.st_size else b''
    except OSError:
        return None
    if not raw:
        return None
    key = (str(p.resolve()), st.st_mtime_ns, st.st_size)
    hit = _PNG_CACHE.get(key)
    if hit is not None:
        return hit
    if raw[:8] == b'\x89PNG\r\n\x1a\n':
        out = raw
        w = int.from_bytes(raw[16:20], 'big')
        h = int.from_bytes(raw[20:24], 'big')
    else:
        try:
            import io
            from PIL import Image
        except ImportError:
            sys.stderr.write(f'[mn_build] Pillow 不可用，无法把 {p} 转成 PNG（图片评论只认 PNG）\n')
            return None
        try:
            with Image.open(io.BytesIO(raw)) as im:
                w, h = im.size
                buf = io.BytesIO()
                im.convert('RGB').save(buf, 'PNG')
                out = buf.getvalue()
        except Exception as e:  # 坏图/未知格式：跳过该图，不中断整本书的构建
            sys.stderr.write(f'[mn_build] 图片转 PNG 失败 {p}: {e}\n')
            return None
    _PNG_CACHE[key] = (out, w, h)
    return _PNG_CACHE[key]


def _resolve_material(mc_by_key, title):
    """按标题（中文名（缩写）/ 中文名 / 缩写，先精确后归一化）反查物质卡记录。"""
    t = str(title or '').strip()
    if not t:
        return None
    if t in mc_by_key:
        return mc_by_key[t]
    nt = _norm_text(t)
    if not nt:
        return None
    for k, mc in mc_by_key.items():
        if k and _norm_text(k) == nt:
            return mc
    return None


class Builder:
    def __init__(self, conn, topic_id, book_md5long=None):
        self.conn = conn
        self.tid = topic_id
        self.book_md5long = book_md5long
        self.cols = table_cols(conn, 'ZBOOKNOTE')
        row = conn.execute('select * from ZBOOKNOTE where Z_PK=1').fetchone()
        self.tpl = dict(zip(self.cols, row)) if row else {}
        self.pk = 0
        self.notes = []  # (id, parent_id)
        self.keep_index = set()  # 不参与 finish_links 的 ZZINDEX 重排（原生目录根/节点）
        # 内嵌图：ZMEDIA 实体号 / 当前最大主键（逐张 +1，最后同步 Z_PRIMARYKEY Media Z_MAX）
        self.media_ent = conn.execute('select Z_ENT from ZMEDIA limit 1').fetchone()[0]
        self.media_pk = conn.execute('select max(Z_PK) from ZMEDIA').fetchone()[0] or 0
        self.media_added = 0   # 新插入 ZMEDIA 行数（按 md5 去重后）
        self.media_reused = 0  # 命中已有 ZMEDIA 行、未重复插入的次数

    def ensure_media(self, path):
        """把一张本地图片（PNG 原字节或转成 PNG 后）写进 ZMEDIA（按 md5 去重），
        返回 {'paint': md5, 'w': w, 'h': h}；文件缺失/为空/无法转 PNG 返回 None。"""
        got = to_png_image(path)
        if not got:
            return None
        raw, w, h = got
        md5 = hashlib.md5(raw).hexdigest()
        if self.conn.execute('select 1 from ZMEDIA where ZMD5=? limit 1', (md5,)).fetchone():
            self.media_reused += 1
            return {'paint': md5, 'w': w, 'h': h}
        self.media_pk += 1
        self.conn.execute(
            'insert into ZMEDIA (Z_PK,Z_ENT,Z_OPT,ZMD5,ZDATA,ZTHUMBNAIL) values (?,?,?,?,?,NULL)',
            (self.media_pk, self.media_ent, 1, md5, make_media_zdata(raw)))
        self.media_added += 1
        return {'paint': md5, 'w': w, 'h': h}

    def add_material_media(self, mc, base_dir):
        """给一张物质卡准备图片评论 paints（结构图在前、产品图在后，每条一个独立评论 UUID）；
        缺图字段自然跳过（13 张无图物质卡 ZNOTES 保持 NULL、ZMEDIA_LIST 不动）。"""
        paints = []
        for _kind, p in material_image_paths(mc, base_dir):
            m = self.ensure_media(p)
            if m:
                m = dict(m)
                m['comment_id'] = str(uuid.uuid4()).upper()
                paints.append(m)
        return paints

    def add(self, title, body='', page=None, parent=None, index=0, style=None,
            highlight=None, startpos=None, endpos=None, note_id=None,
            ztype=256, keep_index=False, recognize_text=None, media_paints=None):
        self.pk += 1
        note_id = str(note_id or '').strip().upper() or str(uuid.uuid4()).upper()
        d = {c: None for c in self.cols}
        d.update({
            'Z_PK': self.pk, 'Z_ENT': NOTE_ENT, 'Z_OPT': 1,
            'ZTYPE': ztype, 'ZNOTEID': note_id, 'ZTOPICID': self.tid,
            'ZNOTETITLE': (title or '')[:300], 'ZHIGHLIGHT_TEXT': (highlight if highlight is not None else (body or '')),
            # MN 导入器要求 ZBOOKMD5 等结构字段非空，否则只导入 topic、丢掉全部 notes
            'ZNOTES_TEXT': body or '', 'ZCHILDMAPNOTEID': '', 'ZGROUPNOTEID': None,
            'ZMINDLINKS': None, 'ZMINDPOS': ';;;900.000000,0.000000', 'ZZINDEX': index,
            'ZSTARTPAGE': page, 'ZENDPAGE': page, 'ZBOOKMD5': (self.book_md5long or self.tpl.get('ZBOOKMD5')),
            'ZNOTE_DATE': 819209548.0, 'ZHIGHLIGHT_DATE': 819209548.0,
        })
        for k in STRUCT_KEYS:
            d[k] = NOTE_TEMPLATE.get(k)
        if media_paints:
            # v5：ZMEDIA_LIST 只列真实图片 token（'<md5>-<md5>-'），不含模板占位 token；
            # ZNOTES 写与 golden 同构的 PaintNote 图片评论（两张图=同卡两条评论）。
            d['ZMEDIA_LIST'] = ''.join(str(p['paint']) + '-' for p in media_paints)
            d['ZNOTES'] = make_znotes(media_paints)
        if style:
            d['ZHIGHLIGHT_STYLE'] = style
        if startpos and endpos:
            d['ZSTARTPOS'], d['ZENDPOS'] = startpos, endpos
        d['ZMINDPOS'] = ';;;900.000000,0.000000'
        if recognize_text:
            d['ZRECOGNIZE_TEXT'] = recognize_text
        insert_row(self.conn, 'ZBOOKNOTE', d)
        self.notes.append((note_id, parent))
        if keep_index:
            self.keep_index.add(note_id)
        return note_id

    def finish_links(self):
        children = {}
        for nid, pid in self.notes:
            if pid:
                children.setdefault(pid, []).append(nid)
        for pid, kids in children.items():
            self.conn.execute('update ZBOOKNOTE set ZMINDLINKS=? where ZNOTEID=?', ('|'.join(kids), pid))
        # MN 导入器对 ZZINDEX >= 1024 的节点会丢弃 ZMINDLINKS（实测 1024 起丢层级），
        # 给所有「有子节点」的节点分配 1..K 的小序号，保证父子关系完整。
        for i, pid in enumerate(children.keys(), 1):
            if pid in self.keep_index:
                continue  # 原生目录根 4096 / 节点 20480 由 MN 约定，不能重排
            self.conn.execute('update ZBOOKNOTE set ZZINDEX=? where ZNOTEID=?', (i, pid))



def load_material_cards(path):
    """读取物质卡 JSON（materials-cards.json 或已发布 materials.json），补 name_en（candidates 兜底）。"""
    if not path or not Path(path).exists():
        return []
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    if isinstance(d, list):
        return d
    cands = {c.get('id'): c for c in (d.get('candidates') or [])}
    out = []
    for c in d.get('cards') or []:
        c = dict(c)
        if not c.get('name_en'):
            en = (cands.get(c.get('id')) or {}).get('name_en')
            if en:
                c['name_en'] = en
        out.append(c)
    return out


def material_title(c):
    """物质卡标题：中文名（缩写），不带「物质：」前缀。"""
    name = str(c.get('name_zh') or '').strip()
    ab = str(c.get('abbrev') or '').strip()
    if not ab or ab in name:
        return name
    return f'{name}（{ab}）'


def material_body(c):
    """物质卡卡背正文：英文名/缩写/类别/分子式/SMILES/反应式与原理/书内出处；图见学习站·物质卡。"""
    p = c.get('properties') or {}
    i = c.get('identifiers') or {}
    m = c.get('mechanism') or {}
    lines = []

    def kv(k, v, sep='：'):
        v = '' if v is None else str(v).strip()
        if v:
            lines.append(f'{k}{sep}{v}')

    kv('英文名', c.get('name_en'))
    kv('缩写', c.get('abbrev'))
    kv('类别', c.get('category'))
    kv('分子式', p.get('molecular_formula'))
    kv('分子量', p.get('molecular_weight'))
    cas = i.get('cas')
    kv('CAS', '、'.join(cas) if isinstance(cas, list) else cas)
    kv('PubChem CID', i.get('pubchem_cid'))
    kv('SMILES', p.get('connectivity_smiles'))
    kv('InChI', p.get('inchi'))
    kv('InChIKey', p.get('inchikey'))
    kv('IUPAC 名', p.get('iupac_name'))
    if any(m.get(k) for k in ('caption', 'equation', 'balance_note', 'source')):
        lines.append('')
        kv('反应/原理', m.get('caption'))
        kv('反应方程', m.get('equation'))
        kv('配平说明', m.get('balance_note'))
        kv('反应来源', m.get('source'))
    if c.get('in_book_usage'):
        lines.append('')
        kv('书内出处', c.get('in_book_usage'))
    if c.get('book_chapters'):
        kv('章节', '；'.join(c['book_chapters']))
    lines.append('')
    lines.append('结构图 / 产品图见学习站·物质卡：' + MATERIAL_SITE_URL)
    return '\n'.join(lines)


def _submap_zzindex(title, fallback_i):
    return CHILD_MAP_BIT | GROUP_INDEX.get(title, 10 + fallback_i)

def _quiz_candidates(x):
    """名词卡优先用定义证据/原句；简答卡用 evidence 原句；最后才用 q。"""
    cands = []
    for k in ('evidence', 'source_sentence', 'q', 'a'):
        v = x.get(k)
        if v and str(v) != 'None' and str(v).strip():
            cands.append(str(v).strip())
    return cands


def _locate_for_page(locator, page, cands, highlight=None, search_all=False):
    if locator is None or not page:
        return {'page': page, 'highlight': (str(cands[0]) if cands else '')[:300], 'start': None, 'end': None}
    r = locator.locate(page, cands, highlight=highlight, search_all=search_all)
    if not r:
        return {'page': page, 'highlight': (str(cands[0]) if cands else '')[:300], 'start': None, 'end': None}
    return r


def locate_explanation(locator, a, evidences, page_hint=None):
    """解释 note 定位：先整本原样找解释 a（level='a'）；不行再用 evidence 原句
    （locate 的 matched 必须非空才算命中，不取 fallback 页首；level='evidence'）。
    都找不到返回 None（不写坐标）。"""
    if locator is None:
        return None
    try:
        hint = int(page_hint or 1)
    except Exception:
        hint = 1
    hint = min(max(hint, 1), locator.page_count)
    a = str(a or '').strip()
    if a:
        r = locator.locate_exact(a, near_page=hint, level='a')
        if r:
            return r
    cands = []
    for e in evidences or []:
        e = str(e or '').strip()
        if e and e not in cands:
            cands.append(e)
    if cands:
        # 只用原句整句（归一化后）原样命中的结果；滑窗部分命中视为不可定位，不硬造高亮
        for cand in cands:
            r = locator.locate_exact(cand, near_page=hint, highlight=cand[:300], level='evidence')
            if r:
                return r
    return None


def _add_explain_note(b, card_nid, item_title, a, loc, page_hint, index, note_id=None):
    """在卡片下挂解释 note（黄色摘录，mbooks-annotation20），并返回 note id。
    loc None 时只建 note 不写坐标；note 正文=解释 a。"""
    a = str(a or '').strip()
    title = '解释：' + str(item_title or '').strip()
    if loc:
        return b.add(title, a, loc.get('page') or page_hint, card_nid, index, style=STYLE_TERM,
                     highlight=(loc.get('highlight') or a)[:300] if (loc.get('highlight') or a) else None,
                     startpos=loc.get('start'), endpos=loc.get('end'), note_id=note_id)
    return b.add(title, a, page_hint, card_nid, index, style=STYLE_TERM,
                 highlight=(a[:300] or None), note_id=note_id)


def build(slug, out, max_nodes=0, max_cards=0, skip_toc=True, with_media=True):
    # 2026-12-23 v5 实测通过后默认带图：物质卡写 ZNOTES PaintNote（PNG + 独立 mnCommentId +
    # mnCommentDisplay）+ ZMEDIA + ZMEDIA_LIST；排障/兜底可用 with_media=False 或 --no-media。
    cfg = BOOKS[slug]
    if not TEMPLATE.exists():
        sys.exit(f'template not found: {TEMPLATE}')
    out = Path(out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TEMPLATE, out)
    pdf_info = pdf_meta(cfg['pdf']) if Path(cfg.get('pdf', '')).exists() else None
    locator = PdfLocator(pdf_info['path']) if pdf_info else None
    conn = sqlite3.connect(out)
    b = Builder(conn, new_topic(conn, cfg['title']), pdf_info['md5long'] if pdf_info else None)
    counter = 0

    def walk(nodes, parent=None):
        nonlocal counter
        for n in nodes:
            counter += 1
            if max_nodes and counter > max_nodes:
                return
            page = n.get('page')
            title = n.get('title', '')
            r = _locate_for_page(locator, page, [title])
            nid = b.add(title, n.get('summary', '') or '', page, parent, counter,
                        highlight=(r['highlight'] if r.get('start') else None),
                        startpos=r.get('start'), endpos=r.get('end'))
            walk(n.get('children') or [], nid)

    if not skip_toc:
        # 旧模式：手写目录节点（与 MN 原生「转化成脑图」目录树不兼容，会重复）
        toc = json.loads(Path(cfg['toc']).read_text(encoding='utf-8'))
        walk(toc.get('chapters') or [])
    n_nodes = counter
    quiz = json.loads(Path(cfg['quiz']).read_text(encoding='utf-8')) if Path(cfg['quiz']).exists() else []
    n_cards = 0
    group_roots = {}

    def group_root(kind):
        title = {'term': TERM_ROOT_TITLE, 'short': SHORT_ROOT_TITLE, 'material': MATERIAL_ROOT_TITLE}.get(kind)
        if not title:
            return None
        if title not in group_roots:
            group_roots[title] = b.add(title, '', None, None, 90000 + len(group_roots))
        return group_roots[title]

    for x in quiz:
        if max_cards and n_cards >= max_cards:
            break
        if x.get('type') == 'term':
            title = x.get('q', '')  # 名词卡标题直接用名词本身（不加「名词：」前缀）
        elif x.get('type') == 'short':
            title = x.get('q', '')  # 简答卡标题直接用题目本身（不加「简答：」前缀）
        else:
            title = x.get('q', '')
        page = x.get('page')
        r = _locate_for_page(locator, page, _quiz_candidates(x), search_all=True)
        use_page = r.get('page') or page
        a = x.get('a', '') or ''
        card_nid = b.add(title, a, use_page, group_root(x.get('type')), 100000 + n_cards,
                         style=STYLE_TERM if x.get('type') == 'term' else None,
                         highlight=(r['highlight'] if r.get('start') else None),
                         startpos=r.get('start'), endpos=r.get('end'))
        # 每张卡在背面解释里加一条「解释」note：a 原样命中→高亮 a；否则 evidence/source_sentence；
        # 都找不到→只建 note 不写坐标。note 正文=解释 a，卡背链接指向该 note。
        a_clean = a.strip()
        loc = locate_explanation(locator, a_clean, [x.get('evidence'), x.get('source_sentence')], use_page)
        ex_id = _add_explain_note(b, card_nid, x.get('q', ''), a_clean, loc, use_page,
                                  200000 + n_cards)
        b.conn.execute('update ZBOOKNOTE set ZNOTES_TEXT=? where ZNOTEID=?',
                       (a_clean + f'\n\n[解释](marginnote4app://note/{ex_id})', card_nid))
        n_cards += 1
    materials = load_material_cards(cfg.get('materials'))
    mat_base = Path(cfg['materials']).parent if cfg.get('materials') else None
    n_materials = 0
    n_media_cards = 0
    for i, mc in enumerate(materials):
        if max_cards and n_cards + n_materials >= max_cards:
            break
        pages = mc.get('pdf_pages') or []
        page = pages[0] if pages else None
        # 物质卡内嵌图：structure / product 真实文件 → ZMEDIA + ZMEDIA_LIST（缺图跳过）
        paints = b.add_material_media(mc, mat_base) if (with_media and mat_base) else []
        if paints:
            n_media_cards += 1
        b.add(material_title(mc), material_body(mc), page, group_root('material'), 150000 + i,
              style=STYLE_MATERIAL, media_paints=paints)
        n_materials += 1
    b.finish_links()
    # 把名词解释/简答题/物质根标记为 MN5 子脑图根（ZZINDEX bit 0x08000000），其下卡片属于子脑图
    for i, (title, gid) in enumerate(group_roots.items(), 1):
        conn.execute('update ZBOOKNOTE set ZZINDEX=? where ZNOTEID=?', (_submap_zzindex(title, i), gid))
    # 导入器按 ZTOPIC.ZMINDLINKS 决定导入哪些节点：必须写全部 noteId
    conn.execute('update ZTOPIC set ZMINDLINKS=? where ZTOPICID=?',
                 ('|'.join(nid for nid, _ in b.notes), b.tid))
    if pdf_info:
        attach_pdf(conn, b.tid, pdf_info, locator)
    # Z_PRIMARYKEY.Z_MAX 必须跟上实际最大主键，否则导入器按旧上限截断
    conn.execute("update Z_PRIMARYKEY set Z_MAX=(select max(Z_PK) from ZBOOKNOTE) where Z_NAME='BookNote'")
    conn.execute("update Z_PRIMARYKEY set Z_MAX=(select max(Z_PK) from ZTOPIC) where Z_NAME='Topic'")
    # 关键：不同步 Media 的 Z_MAX，导入器会按旧上限 96 截断新增 ZMEDIA 行
    conn.execute("update Z_PRIMARYKEY set Z_MAX=(select max(Z_PK) from ZMEDIA) where Z_NAME='Media'")
    conn.commit()
    conn.execute('vacuum')
    conn.close()
    if locator:
        locator.close()
    extra = '' if pdf_info else ' (no PDF binding)'
    print(f'built {out} ({out.stat().st_size/1024/1024:.2f} MB): nodes={n_nodes} cards={n_cards} materials={n_materials} '
          f'media_cards={n_media_cards} media_rows={b.media_added} media_reused={b.media_reused} topic={cfg["title"]!r}{extra}')


def build_from_mn(slug, mn_json_path, out, title=None, with_media=True):
    """从 mn-sync JSON（MN 当前节点树 + 卡片）生成 .marginnotes 快照（回写 Zotero 用）。

    节点层级按 parent 重建；带回 PDF 文档绑定与摘录位置（节点用 title，卡片用 evidence/q）。
    写到 out（调用方负责原子替换）。默认带图（watcher 的 3 参调用也走此路径）：
    物质卡按标题反查 materials-cards.json，重建 PaintNote 图片评论（PNG + 独立
    mnCommentId + mnCommentDisplay）+ ZMEDIA + 只含真实 token 的 ZMEDIA_LIST。
    with_media=False 或 CLI --no-media 可退回无图快照。
    """
    data = json.load(open(mn_json_path, encoding='utf-8'))
    out = Path(out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    if not TEMPLATE.exists():
        sys.exit(f'template not found: {TEMPLATE}')
    shutil.copyfile(TEMPLATE, out)
    cfg = BOOKS[slug]
    if with_media is None:
        with_media = True  # 2026-12-23 v5 起默认带图（含 watcher 3 参调用）
    pdf_info = pdf_meta(cfg['pdf']) if Path(cfg.get('pdf', '')).exists() else None
    locator = PdfLocator(pdf_info['path']) if pdf_info else None
    conn = sqlite3.connect(out)
    b = Builder(conn, new_topic(conn, title or cfg['title']), pdf_info['md5long'] if pdf_info else None)
    nodes = data.get('nodes') or []
    # 物质卡内嵌图：mn-sync JSON 的卡片只有标题（中文名（缩写）），按标题反查 materials-cards.json
    mat_base = Path(cfg['materials']).parent if cfg.get('materials') else None
    mat_by_key = {}
    for mc in (load_material_cards(cfg.get('materials')) if cfg.get('materials') else []):
        for k in (material_title(mc), str(mc.get('name_zh') or '').strip(), str(mc.get('abbrev') or '').strip()):
            if k:
                mat_by_key.setdefault(k, mc)
    byid = {str(n.get('id')): n for n in nodes}
    # Watcher 输出只含「有内容」的节点；若父节点标题为空等被跳过， JSON 里子节点仍带它的
    # parent id。为保持树结构，给缺失父 id 补一个占位根（如牙科的未命名「目录」父节点）。
    missing = []
    for n in nodes:
        pid = str(n.get('parent') or '')
        if pid and pid not in byid and pid not in missing:
            missing.append(pid)
    for pid in missing:
        nodes.append({'id': pid, 'parent': None, 'title': '', 'page': None,
                      'order': -1, 'highlight': '目录', 'placeholder': True})
    byid = {str(n.get('id')): n for n in nodes}
    children, roots = {}, []
    for n in nodes:
        pid = str(n.get('parent') or '')
        if pid and pid in byid:
            children.setdefault(pid, []).append(n)
        else:
            roots.append(n)
    counter = 0
    idmap = {}
    group_root_ids = {}
    native_toc = any(int(n.get('type') or 0) == TOC_NODE_TYPE for n in nodes)
    toc_root_nid = None
    if native_toc:
        # 原生目录快照：合成 MN 的目录根 note（标题=PDF 文档名），目录节点以 ZTYPE=6 挂其下
        toc_root_nid = b.add(Path(cfg['pdf']).stem if cfg.get('pdf') else cfg['title'], '', None, None,
                             TOC_ROOT_ZZINDEX, style=TOC_ROOT_STYLE, ztype=256,
                             keep_index=True, recognize_text=TOC_ROOT_RECOGNIZE)

    def walk(lst, parent=None):
        nonlocal counter
        for n in sorted(lst, key=lambda x: (x.get('order') or 0)):
            counter += 1
            page = n.get('page')
            title = n.get('title', '')
            ztype = int(n.get('type') or 0) or 256
            is_toc = ztype == TOC_NODE_TYPE
            par = parent if parent is not None else (toc_root_nid if is_toc else None)
            cands = [n.get('highlight'), title]
            r = _locate_for_page(locator, page, [c for c in cands if c], highlight=n.get('highlight') or title)
            nid = b.add(title, '', page, par,
                        TOC_NODE_ZZINDEX if is_toc else counter,
                        ztype=ztype, keep_index=is_toc,
                        highlight=(r['highlight'] if r.get('start') else n.get('highlight') or None),
                        startpos=r.get('start'), endpos=r.get('end'))
            idmap[str(n.get('id'))] = nid
            if not (n.get('parent') or '') and par is None and n.get('title') in (TERM_ROOT_TITLE, SHORT_ROOT_TITLE, MATERIAL_ROOT_TITLE):
                group_root_ids.setdefault(n.get('title'), nid)
            walk(children.get(str(n.get('id')), []), nid)

    walk(roots)
    n_nodes = counter
    cards = data.get('cards') or []
    explains = data.get('explains') or []
    ex_by_card = {str(e.get('cardId') or ''): e for e in explains if e.get('cardId')}
    used_ex = set()
    n_media_cards = 0
    unresolved = []
    for i, c in enumerate(cards):
        t = c.get('type')
        prefix = ''  # 名词卡与简答卡都不加前缀（与 MN 实际标题一致）
        pid = idmap.get(str(c.get('parent') or '')) or None
        if pid is None and t in ('term', 'short', 'material'):
            gtitle = {'term': TERM_ROOT_TITLE, 'short': SHORT_ROOT_TITLE, 'material': MATERIAL_ROOT_TITLE}[t]
            if gtitle not in group_root_ids:
                group_root_ids[gtitle] = b.add(gtitle, '', None, None, 90000 + len(group_root_ids))
            pid = group_root_ids[gtitle]
        a_clean = str(c.get('a') or '').strip()
        if t == 'material':
            # 物质卡：直接挂在「物质」子脑图根下，无解释 note；颜色 Light Blue；按标题反查后内嵌图
            mc = _resolve_material(mat_by_key, prefix + str(c.get('q', ''))) if mat_by_key else None
            if with_media and mat_by_key and mc is None:
                unresolved.append(str(c.get('q', ''))[:40])
            paints = b.add_material_media(mc, mat_base) if (with_media and mc and mat_base) else []
            if paints:
                n_media_cards += 1
            b.add(prefix + str(c.get('q', '')), a_clean, c.get('page'), pid, 100000 + i, style=STYLE_MATERIAL,
                  media_paints=paints)
            continue
        page = c.get('page')
        cands = [c.get('evidence'), c.get('highlight'), c.get('q'), c.get('a')]
        r = _locate_for_page(locator, page, [x for x in cands if x], highlight=c.get('evidence'), search_all=True)
        use_page = r.get('page') or page
        card_nid = b.add(prefix + str(c.get('q', '')), a_clean, use_page, pid, 100000 + i,
                         style=STYLE_TERM if t == 'term' else None,
                         highlight=(r['highlight'] if r.get('start') else c.get('evidence') or None),
                         startpos=r.get('start'), endpos=r.get('end'))
        ex = ex_by_card.get(str(c.get('id') or ''))
        if ex:
            ex_located = bool(ex.get('located') and ex.get('page') and ex.get('start') and ex.get('end'))
            ex_loc = {'page': ex.get('page') or use_page, 'highlight': ex.get('highlight') or a_clean[:300],
                      'start': ex.get('start'), 'end': ex.get('end')} if ex_located else None
            # 不沿用 JSON 里的旧 note UUID（会与旧本碰撞）；导入必须用全新 UUID
            ex_id = _add_explain_note(b, card_nid, c.get('q', ''), ex.get('text') or a_clean, ex_loc,
                                      ex.get('page') or use_page, 200000 + i)
            ex_link = ex_id
            used_ex.add(str(c.get('id') or ''))
            b.conn.execute('update ZBOOKNOTE set ZNOTES_TEXT=? where ZNOTEID=?',
                           (a_clean + f'\n\n[解释](marginnote4app://note/{ex_link})', card_nid))
    # 兜底：JSON 里 explain 的 cardId 没匹配到已建卡片（如孤立解释 note）时仍建出来，挂到其所属子脑图根
    orphan_i = 0
    for ex in explains:
        if str(ex.get('cardId') or '') in used_ex:
            continue
        used_ex.add(str(ex.get('cardId') or ''))
        ex_located = bool(ex.get('located') and ex.get('page') and ex.get('start') and ex.get('end'))
        ex_loc = {'page': ex.get('page'), 'highlight': ex.get('highlight') or '', 'start': ex.get('start'),
                  'end': ex.get('end')} if ex_located else None
        _add_explain_note(b, None, ex.get('title', '').replace('解释：', ''), ex.get('text') or '',
                          ex_loc, ex.get('page'), 200000 + len(cards) + orphan_i)
        orphan_i += 1
    b.finish_links()
    for i, (title, gid) in enumerate(group_root_ids.items(), 1):
        conn.execute('update ZBOOKNOTE set ZZINDEX=? where ZNOTEID=?', (_submap_zzindex(title, i), gid))
    conn.execute('update ZTOPIC set ZMINDLINKS=? where ZTOPICID=?',
                 ('|'.join(nid for nid, _ in b.notes), b.tid))
    if pdf_info:
        attach_pdf(conn, b.tid, pdf_info, locator)
    conn.execute("update Z_PRIMARYKEY set Z_MAX=(select max(Z_PK) from ZBOOKNOTE) where Z_NAME='BookNote'")
    conn.execute("update Z_PRIMARYKEY set Z_MAX=(select max(Z_PK) from ZTOPIC) where Z_NAME='Topic'")
    conn.execute("update Z_PRIMARYKEY set Z_MAX=(select max(Z_PK) from ZMEDIA) where Z_NAME='Media'")
    conn.commit()
    conn.execute('vacuum')
    conn.close()
    if locator:
        locator.close()
    if unresolved:
        sys.stderr.write(f'[mn_build] ⚠️ {len(unresolved)} 张物质卡没匹配到 materials-cards.json（无图）：'
                         + '、'.join(unresolved[:5]) + ('…' if len(unresolved) > 5 else '') + '\n')
    return {'nodes': n_nodes, 'cards': len(cards), 'size': out.stat().st_size,
            'media_rows': b.media_added, 'media_reused': b.media_reused,
            'media_cards': n_media_cards, 'media_unresolved': len(unresolved)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--slug', required=True, choices=sorted(BOOKS))
    ap.add_argument('--out', required=True)
    ap.add_argument('--max-nodes', type=int, default=0)
    ap.add_argument('--max-cards', type=int, default=0)
    ap.add_argument('--from-mn', default=None, help='从 mn-sync JSON 重建快照（不重建题目）')
    ap.add_argument('--with-toc', action='store_true',
                    help='旧模式：手写目录节点；默认不写目录节点，由 MN 原生「转化成脑图」从 PDF 书签生成')
    ap.add_argument('--with-media', action='store_true', default=True,
                    help='兼容旧参数：默认就带图（ZNOTES PaintNote v5 配方），可省略')
    ap.add_argument('--no-media', action='store_true',
                    help='不带图（不写 ZNOTES PaintNote / ZMEDIA，仅排障兜底用）')
    a = ap.parse_args()
    use_media = not a.no_media
    if a.from_mn:
        st = build_from_mn(a.slug, a.from_mn, a.out, with_media=use_media)
        print(f'built from mn {a.out}: nodes={st["nodes"]} cards={st["cards"]} size={st["size"]} '
              f'media_rows={st["media_rows"]} media_reused={st["media_reused"]} media_cards={st.get("media_cards")}')
    else:
        build(a.slug, a.out, a.max_nodes, a.max_cards, skip_toc=not a.with_toc, with_media=use_media)


if __name__ == '__main__':
    main()
