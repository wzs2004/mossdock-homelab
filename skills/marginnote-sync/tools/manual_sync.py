#!/usr/bin/env python3
"""学习站手动同步工具（Mac 本机，单文件，仅 Python3 标准库）。

用途：你在另一台 Mac 上打开 Zotero 里的学习站 `.marginnotes` 学习集、在 MarginNote 5
里编辑并关闭后，双击「学习站手动同步.command」→ 浏览器选刚编辑的那本 → 一键：
  1) 读本机 MarginNote 5 本地库，重建带「黄色名词解释卡 + 真子脑图」的 .marginnotes 快照；
  2) 本机 Zotero storage 里找到同名学习集附件，先备份旧文件；
  3) 用 Zotero 本地 API 覆盖同一附件（不新建条目），再触发 Zotero 同步；
  4) MarginNote 已退出时顺手清理同名旧本、自动保存版本库（先备份主库）。
不需要 ~/.dsh / homelab 仓库 / NAS；不假定 /Users/a997。

用法：双击 `学习站手动同步.command`，或 `python3 manual_sync.py [--port 8765] [--no-browser]`。
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import html
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unicodedata
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOME = Path.home()
MN_DB = HOME / 'Library/Containers/QReader.MarginStudy.easy/Data/Library/Private Documents/MN4NotebookDatabase/0/MarginNotes.sqlite'
ZOTERO_STORAGE = HOME / 'Zotero/storage'
BACKUP_ROOT = HOME / 'Documents/学习站同步备份'
KEY_DIR = HOME / '.config/study-sync-manual'
KEY_FILE = KEY_DIR / 'zotero_key'
SID_FILE = KEY_DIR / 'zotero_server_id'
ZOTERO_DB = HOME / 'Zotero/zotero.sqlite'
MN_DOCUMENTS = HOME / 'Library/Containers/QReader.MarginStudy.easy/Data/Documents'
ZOTERO_BASE = 'http://127.0.0.1:23119'
WEBDAV_DIR = Path(os.environ.get('ZOTERO_WEBDAV_DIR', '/Volumes/NAS/WebDAV/zotero'))
CORE_DATA_EPOCH = 978307200
STYLE_TERM = 'mbooks-annotation20'
CHILD_MAP_BIT = 1 << 27
TERM_ROOT_TITLE = '名词解释'
SHORT_ROOT_TITLE = '简答题'
TERM_PREFIXES = ('名词：', '简答：', '术语：', '问答：')
KNOWN_TITLES = ('口腔修复学', '牙科修复材料学')
SYNC_LOCK = threading.Lock()
MN_APP = '/Applications/MarginNote 5.app'
MN_PROC = 'MarginNote 5'


# ---------------------------------------------------------------- 通用
def as_text(v):
    if isinstance(v, (bytes, bytearray)):
        return v.decode('utf-8', 'ignore')
    return str(v or '')


def norm(s):
    return ''.join(ch for ch in as_text(s) if ch.isalnum())


def mn_running():
    try:
        r = subprocess.run(['pgrep', '-f', f'{MN_APP}/Contents/MacOS/{MN_PROC}'],
                           capture_output=True, text=True, timeout=5)
        return bool(r.stdout.strip())
    except Exception:
        return True


def find_template():
    cands = [
        HOME / 'Library/Application Support/study-sync/mn_template.marginnotes',
        Path('/Applications/MarginNote 5.app/Contents/Resources/MN4GuideNew/引导：你的第一个实验(2026-03-10-21-38-26).marginnotes'),
    ]
    tmp = HOME / 'Library/Containers/QReader.MarginStudy.easy/Data/tmp'
    if tmp.exists():
        cands += sorted(tmp.glob('*.marginnotes'), key=lambda p: p.stat().st_mtime, reverse=True)
    app_dir = Path('/Applications/MarginNote 5.app/Contents/Resources/MN4GuideNew')
    if app_dir.exists():
        cands += sorted(app_dir.glob('*.marginnotes'), key=lambda p: p.stat().st_mtime, reverse=True)
    for p in cands:
        try:
            if p.exists() and p.stat().st_size > 100000:
                return p
        except OSError:
            pass
    return None


def read_db_copy(db_path=MN_DB):
    tmp = tempfile.mkdtemp(prefix='manual-mn-')
    for suffix in ('', '-wal', '-shm'):
        src = Path(str(db_path) + suffix)
        if src.exists():
            shutil.copyfile(src, os.path.join(tmp, 'MarginNotes.sqlite' + suffix))
    conn = sqlite3.connect(os.path.join(tmp, 'MarginNotes.sqlite'))
    conn.row_factory = sqlite3.Row
    return conn, tmp


def note_text(n):
    # 仅取笔记正文（答案/说明）；ZHIGHLIGHT_TEXT 是 PDF 摘录，不能当正文
    return (as_text(n.get('ZNOTES_TEXT')) or '').strip()


def note_highlight(n):
    raw = as_text(n.get('ZHIGHLIGHT_TEXT')).strip()
    if raw.startswith('marginnote4app://') or raw.startswith('bplist'):
        return None
    return raw or None


CARD_TITLE_PREFIXES = (
    ('term', ('名词：', '名词:', '术语：', '术语:', '名解：', '名解:')),
    ('short', ('简答：', '简答:', '问答：', '问答:', '思考：', '思考:')),
)


def split_card_prefix(title):
    """兼容旧库标题前缀，返回 (term/short/None, 去前缀标题)。"""
    title = (title or '').strip()
    for kind, prefixes in CARD_TITLE_PREFIXES:
        for pre in prefixes:
            if title.startswith(pre):
                return kind, title[len(pre):].strip()
    return None, title


EXPLAIN_TITLE_PREFIXES = ('解释：', '解释:')
EXPLAIN_LINK_RE = re.compile(r'\n*\[解释[^\]]*\]\(marginnote4app://note/([0-9A-Fa-f-]{36})\)\s*$')


def strip_explain_marker(text):
    """卡片正文末尾的 `[解释](marginnote4app://note/<解释note>)` 不当作解释正文。"""
    text = as_text(text)
    m = EXPLAIN_LINK_RE.search(text)
    if m:
        return text[:m.start()].rstrip(), m.group(1).upper()
    return text, None


def build_book(conn, topic_id):
    """从 MN 本地库解析一个 topic 成 nodes / cards / explains（与学习站 watcher 同一口径）。"""
    notes, nodes, cards, explains = {}, [], [], []
    for r in conn.execute('SELECT * FROM ZBOOKNOTE WHERE ZTOPICID=? ORDER BY Z_PK', (topic_id,)):
        notes[r['ZNOTEID']] = dict(r)
    parent = {}
    for nid, n in notes.items():
        for ch in [x for x in (n.get('ZMINDLINKS') or '').split('|') if x.strip()]:
            parent[ch.strip()] = nid

    def used(n):
        if n.get('ZTYPE') in (3, 4):
            return False
        return bool(n.get('ZNOTETITLE') or note_text(n) or n.get('ZNOTES'))

    GROUP_TITLES = ('名词解释', '简答题')
    # 解释 note：标题「解释：…」且挂在某张卡下面的子节点（不当作卡片/目录节点）
    ex_notes = {
        nid: n for nid, n in notes.items()
        if as_text(n.get('ZNOTETITLE')).strip().startswith(EXPLAIN_TITLE_PREFIXES)
        and parent.get(nid) in notes
        and as_text(notes[parent[nid]].get('ZNOTETITLE')).strip() not in GROUP_TITLES
    }

    def group_of(nid):
        anc, seen = parent.get(nid), set()
        while anc and anc in notes and anc not in seen:
            at = as_text(notes[anc].get('ZNOTETITLE')).strip()
            if at == '名词解释':
                return 'term'
            if at == '简答题':
                return 'short'
            seen.add(anc)
            anc = parent.get(anc)
        return None

    for nid, n in notes.items():
        if nid in ex_notes:
            continue
        if not used(n):
            continue
        title = as_text(n.get('ZNOTETITLE')).strip()
        body = note_text(n)
        excerpt = note_highlight(n)
        if title in (TERM_ROOT_TITLE, SHORT_ROOT_TITLE) and not body:
            continue
        if body.startswith('marginnote4app://'):
            body = ''
        if not title:
            src = (body or as_text(n.get('ZNOTES'))).strip()
            title = src.splitlines()[0][:40] if src else ''
        page = n.get('ZSTARTPAGE') if (n.get('ZSTARTPAGE') or 0) < 100000 else None
        ts = n.get('ZNOTE_DATE') or 0
        updated = int(CORE_DATA_EPOCH + float(ts)) if ts else 0
        pid = parent.get(nid)
        if pid not in notes:
            pid = None
        # 卡片类型：优先旧标题前缀；否则按所在子脑图根（名词解释/简答题）判定
        t, card_title = split_card_prefix(title)
        if t is None:
            g = group_of(nid)
            if g:
                t = g
            elif int(n.get('ZTYPE') or 0) == 5:
                t = 'term' if as_text(n.get('ZHIGHLIGHT_STYLE')).rstrip().endswith('20') else 'short'
            else:
                t = 'note'
        else:
            title = card_title
        content = body or as_text(n.get('ZNOTES')).strip()
        if content.startswith('marginnote4app://') or content.startswith('bplist'):
            content = ''
        explain_id = None
        is_card = t in ('term', 'short')
        if is_card:
            content, explain_id = strip_explain_marker(content)
            card_title = card_title or content[:40] or title
            card = {'id': nid, 'type': t, 'q': card_title, 'a': content,
                    'page': page, 'parent': pid, 'evidence': excerpt, 'updatedAt': updated}
            if explain_id:
                card['explainId'] = explain_id
            cards.append(card)
            continue
        nodes.append({'id': nid, 'parent': pid, 'title': title, 'page': page,
                      'type': int(n.get('ZTYPE') or 0), 'order': int(n.get('ZZINDEX') or 0),
                      'updatedAt': updated, 'highlight': excerpt})
        if content:
            cards.append({'id': nid, 'type': t, 'q': title, 'a': content,
                          'page': page, 'parent': pid, 'evidence': excerpt, 'updatedAt': updated})
    for nid, n in ex_notes.items():
        pid = parent.get(nid)
        page = n.get('ZSTARTPAGE') if (n.get('ZSTARTPAGE') or 0) < 100000 else None
        ts = n.get('ZNOTE_DATE') or 0
        updated = int(CORE_DATA_EPOCH + float(ts)) if ts else 0
        sp = as_text(n.get('ZSTARTPOS')).strip() or None
        ep = as_text(n.get('ZENDPOS')).strip() or None
        explains.append({
            'id': nid, 'cardId': pid,
            'title': as_text(n.get('ZNOTETITLE')).strip(),
            # MN 导入后的黄色摘录 note 可能把 ZNOTES_TEXT 清空，此时正文退到摘录文本
            'text': note_text(n) or (note_highlight(n) or ''), 'highlight': note_highlight(n),
            'page': page, 'start': sp, 'end': ep,
            'located': bool(page and sp and ep), 'updatedAt': updated,
        })
    ex_by_card = {e['cardId']: e['id'] for e in explains}
    for c in cards:
        eid = c.get('explainId') or ex_by_card.get(c['id'])
        if eid:
            c['explainId'] = eid
    nodes = [n for n in nodes if not str(n.get('title') or '').startswith(TERM_PREFIXES)]
    nodes.sort(key=lambda x: (x['page'] or 0, x['order']))
    explains.sort(key=lambda x: (x['page'] or 0, x['updatedAt'] or 0, x['id']))
    return nodes, cards, explains


# ---------------------------------------------------------------- .marginnotes 快照构建（与 scripts/mn_build.py 同规则）
def _table_cols(conn, table):
    return [r[1] for r in conn.execute(f'pragma table_info({table})')]


def _insert_row(conn, table, values):
    cols = _table_cols(conn, table)
    d = {c: None for c in cols}
    d.update(values)
    conn.execute('insert or replace into ' + table + ' (' + ','.join(cols) + ') values (' + ','.join('?' * len(cols)) + ')',
                 [d[c] for c in cols])


_MN_MD5LONG_BY_STD = {
    '0344925e1e5e33cba96e3778977dde9c': '74151778f940cf94ee57d6444a90e73637b8f7a7f948fcd770ff8e2a6addebca',
    '08c78ea3569e5771099641af113b046f': '7239dac006e19049f891688159aff4d5183b4e49df760c7537ad8f755625143d',
}


def pdf_meta(pdf_path):
    p = Path(pdf_path).expanduser()
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    std = h.hexdigest()
    long = None
    sc = p.parent / ('.' + p.name + '.md5')
    try:
        v = sc.read_text(encoding='utf-8').strip().lower()
        if len(v) == 64 and all(c in '0123456789abcdef' for c in v):
            long = v
    except OSError:
        pass
    long = long or _MN_MD5LONG_BY_STD.get(std, std * 2)
    return {'path': p, 'filename': p.name, 'stem': p.stem, 'md5': long[:32],
            'md5long': long, 'std_md5': std}


def _norm_text(s):
    s = unicodedata.normalize('NFKC', str(s or '')).lower()
    return ''.join(ch for ch in s if ch.isalnum())


class PdfLocator:
    """PDF 页内证据文本 bbox → MN 坐标（左下原点）；找不到文本时框该页首行。"""

    def __init__(self, pdf_path):
        import fitz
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
        self._cache[pno] = (''.join(chars), boxes, H)
        return self._cache[pno]

    @staticmethod
    def _pos(boxes, idx, n, H):
        x0 = min(b[0] for b in boxes[idx:idx + n]); y0 = min(b[1] for b in boxes[idx:idx + n])
        x1 = max(b[2] for b in boxes[idx:idx + n]); y1 = max(b[3] for b in boxes[idx:idx + n])
        if x1 - x0 < 1: x1 = x0 + 1
        if y1 - y0 < 1: y1 = y0 + 1
        return f'{x0:.6f},{H - y0:.6f}', f'{x1:.6f},{H - y1:.6f}'

    def _all_pages(self):
        if self._pages is None:
            self._pages = [_norm_text(p.get_text()) for p in self.doc]
        return self._pages

    def locate_exact(self, text, near_page=None, highlight=None):
        """整本 PDF 里原样（归一化后）查找；取离 near_page 最近的命中页；不 fallback。"""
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
        return {'page': pno, 'highlight': hl, 'start': st, 'end': en, 'matched': str(text).strip(), 'level': 'a'}

    def locate(self, page_no, candidates, highlight=None, search_all=False):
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
                    starts = sorted(set([0, max(0, L // 4 - W // 2), max(0, L // 2 - W // 2),
                                         max(0, L - W)] + list(range(0, min(L - W + 1, 12)))))
                    for st in starts:
                        i = text.find(cn[st:st + W])
                        if i >= 0:
                            hits.append((i, W))
                            break
                    if hits:
                        break
            if hits:
                i, n = hits[0]
                st_pos, en_pos = self._pos(boxes, i, n, H)
                hl = (str(highlight).strip() if highlight is not None else cand)[:300]
                return {'page': pno, 'highlight': hl, 'start': st_pos, 'end': en_pos, 'matched': cand}
        page = self.doc[pno - 1]
        H = float(page.rect.height); W = float(page.rect.width)
        bbox = None
        for b in page.get_text('dict').get('blocks', []):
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
        if x1 - x0 < 1: x1 = x0 + 1
        if y1 - y0 < 1: y1 = y0 + 1
        hl = (str(highlight).strip() if highlight is not None else (cands[0] if cands else ''))[:300]
        return {'page': pno, 'highlight': hl, 'start': f'{x0:.6f},{H - y0:.6f}',
                'end': f'{x1:.6f},{H - y1:.6f}', 'matched': None}

    def close(self):
        try:
            self.doc.close()
        except Exception:
            pass


def find_pdf_for_topic(title):
    """在 Zotero storage 或 MN Documents 找这本书的 PDF。"""
    if '口腔修复学' in title:
        terms = ['口腔修复学']
    elif '牙科' in title:
        terms = ['牙科修复材料学', '牙科材料学']
    else:
        base = title.replace('（学习站）', '').replace('(学习站)', '')
        terms = [base]
    cands = []
    for src in ZOTERO_STORAGE.glob('*/*.pdf'):
        if src.is_file() and any(t in src.name for t in terms):
            cands.append(src)
    docs = MN_DOCUMENTS
    if docs.exists():
        for src in docs.glob('*.pdf'):
            if src.is_file() and any(t in src.name for t in terms) and src not in cands:
                cands.append(src)
    if not cands:
        return None
    cands.sort(key=lambda x: x.stat().st_size, reverse=True)
    return cands[0]


def ensure_pdf_in_mn(src):
    """把 PDF 复制进 MN 容器 Documents（同名/同大小已存在则跳过）。"""
    docs = MN_DOCUMENTS
    docs.mkdir(parents=True, exist_ok=True)
    dest = docs / src.name
    try:
        if dest.exists() and dest.stat().st_size == src.stat().st_size:
            return dest
    except OSError:
        pass
    tmp = docs / (src.name + '.manual.tmp')
    shutil.copyfile(src, tmp)
    os.replace(tmp, dest)
    return dest


def attach_pdf(conn, topic_id, pdf_info):
    md5, md5long = pdf_info['md5'], pdf_info['md5long']
    e = conn.execute('select Z_ENT from ZBOOK limit 1').fetchone()
    zbook_ent = e[0] if e else 1
    e = conn.execute('select Z_ENT from ZBOOKCONFIG limit 1').fetchone()
    cfg_ent = e[0] if e else 2
    conn.execute('delete from ZBOOK')
    conn.execute('delete from ZBOOKCONFIG')
    conn.execute('insert into ZBOOK (Z_PK,Z_ENT,Z_OPT,ZLASTVISIT,ZCURRENTTOPICID,ZFILE,ZMD5,ZMD5LONG,ZPATH) values (?,?,?,?,?,?,?,?,?)',
                 (1, zbook_ent, 1, 0, topic_id, pdf_info['filename'], md5, md5long, ''))
    conn.execute('insert into ZBOOKCONFIG (Z_PK,Z_ENT,Z_OPT,ZCURRPAGE,ZFONTSCALE,ZMD5,ZMD5LONG,ZTITLE) values (?,?,?,?,?,?,?,?)',
                 (1, cfg_ent, 1, 1, 1.0, md5, md5long, pdf_info['stem']))
    conn.execute('update ZTOPIC set ZLOCALBOOKMD5=?, ZTOPICFLAGS=0, ZSYNCMODE=0 where ZTOPICID=?',
                 (md5long, topic_id))


def build_snapshot(title, nodes, cards, template, out, pdf_info=None, explains=None):
    """把解析后的 nodes/cards/explains 生成为可导入/Zotero 附件用的 .marginnotes（带 PDF 绑定与摘录）。"""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(template, out)
    locator = PdfLocator(pdf_info['path']) if pdf_info else None
    book_md5long = pdf_info['md5long'] if pdf_info else None
    tpl = sqlite3.connect(str(template))
    note_ent = tpl.execute('select Z_ENT from ZBOOKNOTE limit 1').fetchone()[0]
    topic_ent = tpl.execute('select Z_ENT from ZTOPIC limit 1').fetchone()[0]
    ncols = [r[1] for r in tpl.execute('pragma table_info(ZBOOKNOTE)')]
    nrow = tpl.execute('select * from ZBOOKNOTE limit 1').fetchone()
    note_tpl = dict(zip(ncols, nrow)) if nrow else {}
    tcols = [r[1] for r in tpl.execute('pragma table_info(ZTOPIC)')]
    trow = tpl.execute('select * from ZTOPIC limit 1').fetchone()
    topic_tpl = dict(zip(tcols, trow)) if trow else {}
    tpl.close()
    struct_keys = ('ZMINDCLOSE', 'ZUSNFTS', 'ZUSNPROPERTIES', 'ZMEDIA_LIST')

    conn = sqlite3.connect(str(out))
    tid = str(uuid.uuid4()).upper()
    conn.execute('delete from ZTOPIC')
    conn.execute('delete from ZBOOKNOTE')
    conn.execute('delete from ZBOOKCONFIG')
    d = {c: None for c in _table_cols(conn, 'ZTOPIC')}
    d.update(topic_tpl)
    d.update({'Z_PK': 1, 'Z_ENT': topic_ent, 'ZTITLE': title, 'ZTOPICID': tid,
              'ZBOOKLIST': None, 'ZMINDLINKS': None, 'ZTAGLIST': None,
              'ZDELNOTES': None, 'ZTHUMBNAILS': None, 'ZEVERNOTEID': None,
              'ZEXPORTEVERNOTEID': None, 'ZFORUMID': None})
    _insert_row(conn, 'ZTOPIC', d)

    cols = _table_cols(conn, 'ZBOOKNOTE')
    pk = 0
    notes = []

    def add(ntitle, nbody, page, parent, index, style=None, highlight=None, startpos=None, endpos=None,
            note_id=None):
        nonlocal pk
        pk += 1
        nid = str(note_id or '').strip().upper() or str(uuid.uuid4()).upper()
        row = {c: None for c in cols}
        row.update({
            'Z_PK': pk, 'Z_ENT': note_ent, 'Z_OPT': 1,
            'ZTYPE': 256, 'ZNOTEID': nid, 'ZTOPICID': tid,
            'ZNOTETITLE': (ntitle or '')[:300], 'ZHIGHLIGHT_TEXT': (highlight if highlight is not None else (nbody or '')),
            'ZNOTES_TEXT': nbody or '', 'ZNOTE_DATE': 819209548.0, 'ZHIGHLIGHT_DATE': 819209548.0, 'ZCHILDMAPNOTEID': '', 'ZGROUPNOTEID': None,
            'ZMINDLINKS': None, 'ZMINDPOS': ';;;900.000000,0.000000', 'ZZINDEX': index,
            'ZSTARTPAGE': page, 'ZENDPAGE': page, 'ZBOOKMD5': (book_md5long or note_tpl.get('ZBOOKMD5')),
        })
        for k in struct_keys:
            row[k] = note_tpl.get(k)
        if style:
            row['ZHIGHLIGHT_STYLE'] = style
        if startpos and endpos:
            row['ZSTARTPOS'], row['ZENDPOS'] = startpos, endpos
        row['ZMINDPOS'] = ';;;900.000000,0.000000'
        _insert_row(conn, 'ZBOOKNOTE', row)
        notes.append((nid, parent))
        return nid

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

    def walk(lst, parent=None):
        nonlocal counter
        for n in sorted(lst, key=lambda x: (x.get('order') or 0)):
            counter += 1
            page = n.get('page')
            title = n.get('title', '')
            r = locator.locate(page, [n.get('highlight'), title]) if (locator and page) else None
            nid = add(title, '', page, parent, counter,
                      highlight=(r['highlight'] if r else (n.get('highlight') or None)),
                      startpos=(r.get('start') if r else None), endpos=(r.get('end') if r else None))
            idmap[str(n.get('id'))] = nid
            if not (n.get('parent') or '') and n.get('title') in (TERM_ROOT_TITLE, SHORT_ROOT_TITLE):
                group_root_ids.setdefault(n.get('title'), nid)
            walk(children.get(str(n.get('id')), []), nid)

    walk(roots)
    card_nids = []
    for i, c in enumerate(cards):
        t = c.get('type')
        prefix = '简答：' if t == 'short' else ''  # 名词卡不加前缀；简答卡保持原样
        pid = idmap.get(str(c.get('parent') or '')) or None
        if pid is None and t in ('term', 'short'):
            gtitle = TERM_ROOT_TITLE if t == 'term' else SHORT_ROOT_TITLE
            if gtitle not in group_root_ids:
                group_root_ids[gtitle] = add(gtitle, '', None, None, 90000 + len(group_root_ids))
            pid = group_root_ids[gtitle]
        page = c.get('page')
        r = locator.locate(page, [c.get('evidence'), c.get('q'), c.get('a')], highlight=c.get('evidence'), search_all=True) if (locator and page) else None
        use_page = (r.get('page') if r else None) or page
        a_clean = str(c.get('a') or '').strip()
        card_nids.append(add(prefix + str(c.get('q', '')), a_clean, use_page, pid, 100000 + i,
                             style=STYLE_TERM if t == 'term' else None,
                             highlight=(r['highlight'] if r else (c.get('evidence') or None)),
                             startpos=(r.get('start') if r else None), endpos=(r.get('end') if r else None)))
    # 解释 note：作为原卡片的子节点挂同一子脑图根；保留原 ZNOTEID，卡背链接指向它
    ex_by_card = {}
    for e in (explains or []):
        ex_by_card.setdefault(str(e.get('cardId') or ''), []).append(e)
    for i, c in enumerate(cards):
        exs = ex_by_card.get(str(c.get('id') or ''), [])
        if not exs and c.get('explainId'):
            exs = [e for e in (explains or []) if str(e.get('id')) == str(c.get('explainId'))]
        a_clean = str(c.get('a') or '').strip()
        for j, ex in enumerate(exs):
            located = bool(ex.get('located') and ex.get('page') and ex.get('start') and ex.get('end'))
            ex_text = str(ex.get('text') or a_clean).strip()
            ex_nid = add('解释：' + str(c.get('q', '')).strip(), ex_text,
                         (ex.get('page') if located else (ex.get('page') or c.get('page'))),
                         card_nids[i], 200000 + i * 10 + j,
                         style=STYLE_TERM,
                         highlight=((ex.get('highlight') or ex_text)[:300] if located else (ex_text[:300] or None)),
                         startpos=(ex.get('start') if located else None),
                         endpos=(ex.get('end') if located else None),
                         note_id=ex.get('id'))
            conn.execute('update ZBOOKNOTE set ZNOTES_TEXT=? where ZNOTEID=?',
                         (a_clean + f'\n\n[解释](marginnote4app://note/{ex_nid})', card_nids[i]))
    children_links = {}
    for nid, parent in notes:
        if parent:
            children_links.setdefault(parent, []).append(nid)
    for pid, kids in children_links.items():
        conn.execute('update ZBOOKNOTE set ZMINDLINKS=? where ZNOTEID=?', ('|'.join(kids), pid))
    for i, pid in enumerate(children_links.keys(), 1):
        conn.execute('update ZBOOKNOTE set ZZINDEX=? where ZNOTEID=?', (i, pid))
    for i, (gtitle, gid) in enumerate(group_root_ids.items(), 1):
        conn.execute('update ZBOOKNOTE set ZZINDEX=? where ZNOTEID=?', (CHILD_MAP_BIT | i, gid))
    conn.execute('update ZTOPIC set ZMINDLINKS=? where ZTOPICID=?',
                 ('|'.join(nid for nid, _ in notes), tid))
    if pdf_info:
        attach_pdf(conn, tid, pdf_info)
    conn.execute("update Z_PRIMARYKEY set Z_MAX=(select max(Z_PK) from ZBOOKNOTE) where Z_NAME='BookNote'")
    conn.execute("update Z_PRIMARYKEY set Z_MAX=(select max(Z_PK) from ZTOPIC) where Z_NAME='Topic'")
    conn.commit()
    conn.commit()
    conn.execute('vacuum')
    conn.close()
    if locator:
        locator.close()
    return {'size': out.stat().st_size, 'nodes': counter, 'cards': len(cards), 'explains': len(explains or []),
            'pdf': pdf_info['filename'] if pdf_info else None,
            'groups': {k: sum(1 for c in cards if (c.get('type') == 'term' and k == TERM_ROOT_TITLE) or (c.get('type') == 'short' and k == SHORT_ROOT_TITLE)) for k in (TERM_ROOT_TITLE, SHORT_ROOT_TITLE)}}


# ---------------------------------------------------------------- Zotero 本地 API
def local_keys():
    keys = []
    for p in sorted(glob.glob(str(HOME / 'Library/Application Support/Zotero/Profiles/*/localAPIKeys.json'))):
        try:
            d = json.loads(Path(p).read_text(encoding='utf-8'))
            for k in d.get('keys', []):
                v = k.get('key')
                if v and v not in keys:
                    keys.append(v)
        except Exception:
            pass
    try:
        v = KEY_FILE.read_text(encoding='utf-8').strip()
        if v and v not in keys:
            keys.insert(0, v)
    except OSError:
        pass
    env = os.environ.get('ZOTERO_API_KEY', '').strip()
    if env and env not in keys:
        keys.insert(0, env)
    return keys


def local_server_id():
    """Zotero 本地 API 写操作需要 Zotero-Server-ID；Zotero 把它存在 zotero.sqlite 的 settings 表。"""
    try:
        v = SID_FILE.read_text(encoding='utf-8').strip()
        if v:
            return v
    except OSError:
        pass
    env = os.environ.get('ZOTERO_SERVER_ID', '').strip()
    if env:
        return env
    if not ZOTERO_DB.exists():
        return ''
    tmp = tempfile.mkdtemp(prefix='manual-zotero-')
    try:
        for suffix in ('', '-wal', '-shm'):
            src = Path(str(ZOTERO_DB) + suffix)
            if src.exists():
                shutil.copyfile(src, os.path.join(tmp, 'zotero.sqlite' + suffix))
        c = sqlite3.connect(os.path.join(tmp, 'zotero.sqlite'))
        r = c.execute("SELECT value FROM settings WHERE setting='localAPI' AND key='serverID'").fetchone()
        c.close()
        return str(r[0]).strip() if r and r[0] else ''
    except Exception:
        return ''
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def save_key(key):
    KEY_DIR.mkdir(parents=True, exist_ok=True)
    KEY_FILE.write_text(key.strip(), encoding='utf-8')
    os.chmod(KEY_FILE, 0o600)


def zotero_ping():
    try:
        req = urllib.request.Request(ZOTERO_BASE + '/api/users/0/items?limit=1')
        with urllib.request.urlopen(req, timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def ensure_zotero(timeout=45):
    if zotero_ping():
        return True, 'already_running'
    try:
        subprocess.run(['open', '-a', 'Zotero'], capture_output=True, text=True, timeout=20)
    except Exception as e:
        return False, f'launch_failed: {e}'
    t0 = time.time()
    while time.time() - t0 < timeout:
        if zotero_ping():
            return True, 'launched'
        time.sleep(1.5)
    return False, f'zotero_local_api_timeout({timeout}s)'


def _call(method, path, data=None, headers=None, timeout=120):
    req = urllib.request.Request(ZOTERO_BASE + path, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode('utf-8', 'ignore')
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'ignore')
    except Exception as e:
        return 0, f'{type(e).__name__}: {e}'


def upload_to_zotero(key, data, filename, attachment_key, cur_md5, do_sync=True, sid=''):
    """覆盖 Zotero 同一附件（authorize → upload → register）并触发同步。"""
    md5 = hashlib.md5(data).hexdigest()
    if cur_md5 == md5:
        return {'ok': True, 'skipped': 'unchanged', 'md5': md5}
    mtime_ms = int(time.time() * 1000)
    h = {'Zotero-API-Key': key, 'Zotero-API-Version': '3'}
    if sid:
        h['Zotero-Server-ID'] = sid
    form = urllib.parse.urlencode({'md5': md5, 'filename': filename, 'filesize': len(data),
                                   'mtime': mtime_ms, 'params': '1'}).encode()
    s, b = _call('POST', f'/api/users/0/items/{attachment_key}/file?params=1', form,
                 dict(h, **{'Content-Type': 'application/x-www-form-urlencoded', 'If-Match': f'"{cur_md5}"'}))
    if s != 200:
        return {'ok': False, 'error': f'authorize {s} {b[:300]}', 'md5': md5}
    try:
        info = json.loads(b)
        upkey = info['uploadKey']
        up_url = info['url']
    except Exception as e:
        return {'ok': False, 'error': f'authorize bad json: {e}: {b[:200]}', 'md5': md5}
    boundary = '----manualWB' + upkey[:8]
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            'Content-Type: application/octet-stream\r\n\r\n').encode() + data + b'\r\n' + f'--{boundary}--\r\n'.encode()
    up_path = up_url[len(ZOTERO_BASE):] if up_url.startswith(ZOTERO_BASE) else up_url
    s, b = _call('POST', up_path, body,
                 dict(h, **{'Content-Type': f'multipart/form-data; boundary={boundary}'}))
    if s not in (200, 201):
        return {'ok': False, 'error': f'upload {s} {b[:300]}', 'md5': md5}
    s, b = _call('POST', f'/api/users/0/items/{attachment_key}/file',
                 urllib.parse.urlencode({'upload': upkey}).encode(),
                 dict(h, **{'Content-Type': 'application/x-www-form-urlencoded', 'If-Match': f'"{cur_md5}"'}))
    if s != 204:
        return {'ok': False, 'error': f'register {s} {b[:300]}', 'md5': md5}
    rec = {'ok': True, 'md5': md5, 'prev_md5': cur_md5, 'size': len(data), 'attachment': attachment_key}
    if do_sync:
        ok, msg = trigger_sync()
        rec['syncTriggered'] = ok
        if not ok:
            rec['syncMsg'] = msg
    return rec


def push_webdav_zotero(att_key, filename, data, mtime_ms):
    """Zotero 的 API 覆盖不会自动把附件传到 WebDAV（实测云端仍是旧版）；能访问到云端目录时直接写 zip+prop。

    目录优先取环境变量 ZOTERO_WEBDAV_DIR，默认 /Volumes/NAS/WebDAV/zotero（NAS 挂载）。
    """
    d = WEBDAV_DIR
    try:
        if not d.is_dir():
            return {'pushed': False, 'skipped': f'webdav dir not available: {d}'}
        md5 = hashlib.md5(data).hexdigest()
        zpath = d / (att_key + '.zip')
        tmpz = str(zpath) + '.tmp'
        with zipfile.ZipFile(tmpz, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr(filename, data)
        os.replace(tmpz, zpath)
        ppath = d / (att_key + '.prop')
        tmp = str(ppath) + '.tmp'
        Path(tmp).write_text(f'<properties version="1"><mtime>{mtime_ms}</mtime><hash>{md5}</hash></properties>', encoding='utf-8')
        os.replace(tmp, ppath)
        return {'pushed': True, 'dir': str(d), 'md5': md5, 'zip_size': zpath.stat().st_size}
    except Exception as e:
        return {'pushed': False, 'error': f'{type(e).__name__}: {e}'}


def trigger_sync():
    script = ('tell application "System Events" to tell process "Zotero" '
              'to click button "与 zotero.org 同步" of UI element 1 of window 1')
    try:
        r = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=20)
        if r.returncode == 0:
            return True, ''
        err = (r.stderr or r.stdout or '').strip()[:200]
        try:
            subprocess.run(['osascript', '-e', 'tell application "Zotero" to activate'],
                           capture_output=True, text=True, timeout=15)
            time.sleep(2)
        except Exception:
            pass
        r2 = subprocess.run(['osascript', '-e', script], capture_output=True, text=True, timeout=20)
        if r2.returncode == 0:
            return True, ''
        return False, ((r2.stderr or r2.stdout or '').strip()[:200] or err)
    except Exception as e:
        return False, f'{type(e).__name__}: {e}'


# ---------------------------------------------------------------- 附件查找 / 备份 / 清理
def find_attachment(title):
    """在 ~/Zotero/storage 里找该学习集对应的 .marginnotes 附件。返回 (key, path) 或 (None, None)。"""
    fn = title + '.marginnotes'
    hits = []
    for p in ZOTERO_STORAGE.glob('*/' + fn):
        if p.is_file():
            hits.append(p)
    if not hits:
        # 退一步：名字里包含标题的 .marginnotes（忽略“（学习站）”后缀差异）
        base = title
        for suf in ('（学习站）', '(学习站)'):
            if base.endswith(suf):
                base = base[:-len(suf)]
        cands = []
        for p in ZOTERO_STORAGE.glob('*/*.marginnotes'):
            if p.is_file() and (p.name.startswith(title) or p.name.startswith(base + '（学习站）')
                                or p.name.startswith(base + '.marginnotes')):
                cands.append(p)
        hits = cands
    if not hits:
        return None, None
    hits.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return hits[0].parent.name, hits[0]


def backup_dir(ts):
    d = BACKUP_ROOT / ts
    d.mkdir(parents=True, exist_ok=True)
    return d


def prune_backups(keep=10):
    try:
        dirs = sorted([d for d in BACKUP_ROOT.iterdir() if d.is_dir()], key=lambda d: d.name)
        for d in dirs[:-keep]:
            shutil.rmtree(d, ignore_errors=True)
    except OSError:
        pass


def cleanup_after_sync(selected_pk, selected_title, db_path, bdir):
    """MN 未运行时：删同名旧本（保留选中的那本）、清自动保存版本库。返回报告。"""
    if mn_running():
        return {'skipped': 'mn_running', 'note': 'MarginNote 5 正在运行，未清理旧本/版本库；关闭后重新点一次同步即可清理'}
    db = Path(db_path)
    if not db.exists():
        return {'skipped': 'db_missing'}
    DATA = db.parent
    # 备份主库
    mndir = bdir / 'MarginNotes-backup'
    mndir.mkdir(parents=True, exist_ok=True)
    for suffix in ('', '-wal', '-shm'):
        src = Path(str(db) + suffix)
        if src.exists():
            shutil.copyfile(src, mndir / (db.name + suffix))
    result = {'same_title_deleted': [], 'version_lib': {}}
    try:
        conn = sqlite3.connect(str(db))
        rows = conn.execute('SELECT Z_PK, ZTITLE, ZTOPICID FROM ZTOPIC ORDER BY Z_PK').fetchall()
        nt = norm(selected_title)
        for pk, ttl, tid in rows:
            if pk == selected_pk or norm(ttl) != nt:
                continue
            ncount = conn.execute('SELECT COUNT(*) FROM ZBOOKNOTE WHERE ZTOPICID=?', (tid,)).fetchone()[0]
            conn.execute('DELETE FROM ZBOOKNOTE WHERE ZTOPICID=?', (tid,))
            conn.execute('DELETE FROM ZTOPIC WHERE ZTOPICID=?', (tid,))
            result['same_title_deleted'].append({'pk': pk, 'title': ttl, 'notes': ncount})
        conn.commit()
        conn.close()
    except Exception as e:
        result['db_error'] = f'{type(e).__name__}: {e}'
    # 版本库
    freed = 0
    for p in (DATA / 'BackupSnapshots_v4.sqlite', DATA / 'BackupSnapshots_v4.sqlite-wal', DATA / 'BackupSnapshots_v4.sqlite-shm'):
        if p.exists():
            try:
                freed += p.stat().st_size
                p.unlink()
            except OSError:
                pass
    bs = DATA / 'BackupStorage'
    if bs.exists():
        try:
            for root, _, files in os.walk(bs):
                for f in files:
                    freed += os.path.getsize(os.path.join(root, f))
            shutil.rmtree(bs, ignore_errors=True)
        except OSError:
            pass
    result['version_lib'] = {'cleared_bytes': freed}
    return result


# ---------------------------------------------------------------- 笔记本列表
def list_notebooks():
    if not MN_DB.exists():
        return []
    conn, tmp = read_db_copy()
    try:
        rows = conn.execute('SELECT Z_PK, ZTOPICID, ZTITLE, ZDATE FROM ZTOPIC ORDER BY ZDATE DESC').fetchall()
        counts = {r[0]: (r[1], r[2]) for r in conn.execute(
            "SELECT ZTOPICID, COUNT(*), SUM(CASE WHEN (ZTYPE=5 OR ZNOTETITLE LIKE '名词：%' OR ZNOTETITLE LIKE '简答：%' OR ZNOTETITLE LIKE '术语：%' OR ZNOTETITLE LIKE '问答：%') AND ZNOTETITLE NOT LIKE '解释：%' AND ZNOTETITLE NOT LIKE '解释:%' THEN 1 ELSE 0 END) FROM ZBOOKNOTE GROUP BY ZTOPICID")}
        lastnote = {r[0]: r[1] for r in conn.execute('SELECT ZTOPICID, MAX(ZNOTE_DATE) FROM ZBOOKNOTE GROUP BY ZTOPICID')}
        out = []
        for pk, tid, title, zdate in rows:
            notes, cards = counts.get(tid, (0, 0))
            last = max(float(zdate or 0), float(lastnote.get(tid) or 0))
            ts = CORE_DATA_EPOCH + last if last else 0
            out.append({'pk': pk, 'topicid': tid, 'title': title, 'notes': int(notes or 0),
                        'cards': int(cards or 0), 'modified': ts,
                        'modified_str': time.strftime('%Y-%m-%d %H:%M', time.localtime(ts)) if ts else '',
                        'study': '学习站' in (title or '')})
        latest_pk = max(out, key=lambda x: x['modified'])['pk'] if out else None
        for n in out:
            n['latest'] = (n['pk'] == latest_pk)
        return out
    finally:
        conn.close()
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- 同步主流程
def _pick_key(keys, key_override=''):
    if key_override:
        k = key_override.strip()
        return [k] + [x for x in keys if x != k]
    return list(keys)


def sync_notebook(pk, key_override=''):
    with SYNC_LOCK:
        if not MN_DB.exists():
            return {'ok': False, 'error': '找不到 MarginNote 5 本地库（MN5 未安装或未打开过）'}
        template = find_template()
        if not template:
            return {'ok': False, 'error': '找不到 .marginnotes 模板（请先打开一次 MarginNote 5）'}
        conn, tmp = read_db_copy()
        try:
            row = conn.execute('SELECT Z_PK, ZTOPICID, ZTITLE FROM ZTOPIC WHERE Z_PK=?', (pk,)).fetchone()
            if not row:
                return {'ok': False, 'error': '找不到所选学习集（可能在 MN 里被删了）'}
            sel_pk, tid, title = row['Z_PK'], row['ZTOPICID'], row['ZTITLE']
            nodes, cards, explains = build_book(conn, tid)
        finally:
            conn.close()
            shutil.rmtree(tmp, ignore_errors=True)
        if not nodes and not cards and not explains:
            return {'ok': False, 'error': '所选学习集为空（0 条笔记）'}
        ts = time.strftime('%Y%m%d-%H%M%S')
        bdir = backup_dir(ts)
        work = Path(tempfile.mkdtemp(prefix='manual-snap-'))
        try:
            pdf_src = find_pdf_for_topic(title)
            if not pdf_src:
                return {'ok': False, 'error': f'找不到「{title}」的 PDF：请先在 Zotero 打开该书的 PDF 附件让它下载到本机（或已有 MN 文档），再重试。'}
            pdf_path = ensure_pdf_in_mn(pdf_src)
            pdf_info = pdf_meta(pdf_path)
            snap = work / (title + '.marginnotes')
            st = build_snapshot(title, nodes, cards, template, snap, pdf_info=pdf_info, explains=explains)
            data = snap.read_bytes()
            md5 = hashlib.md5(data).hexdigest()
            att_key, att_path = find_attachment(title)
            if not att_path:
                return {'ok': False, 'error': f'本机 Zotero storage 里找不到对应附件「{title}.marginnotes」。'
                                              '请先在 Zotero 里打开这本学习集的附件（让 Zotero 下载到本机），再重试。',
                        'backup_dir': str(bdir)}
            old_md5 = hashlib.md5(att_path.read_bytes()).hexdigest()
            bk = bdir / att_key
            bk.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(att_path, bk / att_path.name)
            result = {'ok': True, 'title': title, 'pk': sel_pk, 'snapshot': {**st, 'md5': md5},
                      'attachment': att_key, 'attachment_path': str(att_path),
                      'old_md5': old_md5, 'backup_dir': str(bdir), 'new_md5': md5}
            if old_md5 == md5:
                result['skipped'] = 'unchanged'
                result['syncTriggered'] = False
                result['note'] = '学习集内容与 Zotero 附件完全相同（快照 md5 一致），无需上传'
            else:
                if not zotero_ping():
                    launched, how = ensure_zotero()
                    if not launched:
                        return {'ok': False, 'error': f'Zotero 本地接口不可用（{how}）。请打开 Zotero 7 并启用本机 API，再重试。',
                                'backup_dir': str(bdir)}
                    result['zotero_launched'] = how
                keys = _pick_key(local_keys(), key_override)
                if not keys:
                    return {'ok': False, 'error': 'no_local_api_key: 本机没找到 Zotero 本地 API key。请在 Zotero 设置里开启本机 API 并生成 key，或在页面下方粘贴一个 key 后重试。',
                            'backup_dir': str(bdir), 'needs_key': True}
                sid = local_server_id()
                if not sid:
                    return {'ok': False, 'error': 'no_server_id: 本机 Zotero 数据库里读不到 localAPI/serverID。请先打开 Zotero 并启用本机 API（生成过 key 后会有），再重试。',
                            'backup_dir': str(bdir)}
                up = None
                last_err = None
                for k in keys[:6]:
                    up = upload_to_zotero(k, data, att_path.name, att_key, old_md5, sid=sid)
                    if up.get('ok'):
                        break
                    last_err = up.get('error')
                if not up or not up.get('ok'):
                    result['ok'] = False
                    result['error'] = last_err or 'upload failed'
                    result['upload'] = up
                else:
                    result['upload'] = up
                    # 本地落盘（旧文件已备份；随后 Zotero 同步会以云端为准）
                    try:
                        tmpf = str(att_path) + '.manual.tmp'
                        Path(tmpf).write_bytes(data)
                        os.replace(tmpf, att_path)
                        result['local_md5_after'] = hashlib.md5(att_path.read_bytes()).hexdigest()
                    except Exception as e:
                        result['local_write_error'] = f'{type(e).__name__}: {e}'
                    result['webdav'] = push_webdav_zotero(att_key, att_path.name, data, int(time.time() * 1000))
                    result['syncTriggered'] = up.get('syncTriggered')
                    if up.get('syncMsg'):
                        result['syncMsg'] = up['syncMsg']
            if result.get('ok'):
                try:
                    result['cleaned'] = cleanup_after_sync(sel_pk, title, MN_DB, bdir)
                except Exception as e:
                    result['cleaned'] = {'error': f'{type(e).__name__}: {e}'}
            prune_backups()
            return result
        finally:
            shutil.rmtree(work, ignore_errors=True)


# ---------------------------------------------------------------- Web UI
PAGE = r'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>学习站手动同步</title>
<style>
:root{--bg:#f5f7fb;--card:#fff;--line:#e5e7eb;--ink:#111827;--muted:#6b7280;--brand:#2563eb;--brand2:#1d4ed8;--ok:#059669;--warn:#b45309;--err:#dc2626}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 -apple-system,BlinkMacSystemFont,"PingFang SC","Helvetica Neue",Arial,sans-serif}
.wrap{max-width:880px;margin:0 auto;padding:28px 18px 60px}
h1{font-size:24px;margin:0 0 6px}.sub{color:var(--muted);margin-bottom:18px}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin-bottom:12px;box-shadow:0 1px 2px rgba(0,0,0,.03)}
.book{display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.book .t{font-size:16px;font-weight:600;margin-bottom:4px}
.meta{color:var(--muted);font-size:13px;display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.chip{display:inline-block;font-size:11px;padding:1px 8px;border-radius:999px;background:#eef2ff;color:#3730a3}
.chip.recent{background:#fef3c7;color:#92400e}.chip.study{background:#dcfce7;color:#166534}
button{border:1px solid var(--line);background:#fff;border-radius:10px;padding:8px 14px;font-size:14px;cursor:pointer}
button.primary{background:var(--brand);border-color:var(--brand);color:#fff;font-weight:600}
button.primary:hover{background:var(--brand2)}button:disabled{opacity:.5;cursor:wait}
input[type=password],input[type=text]{border:1px solid var(--line);border-radius:8px;padding:7px 10px;font-size:13px;min-width:260px;font-family:ui-monospace,Menlo,monospace}
pre{background:#0f172a;color:#e2e8f0;border-radius:12px;padding:14px;overflow:auto;font-size:12.5px;line-height:1.5;max-height:420px;white-space:pre-wrap;word-break:break-word}
.hint{font-size:12.5px;color:var(--muted)}.ok{color:var(--ok)}.err{color:var(--err)}.warn{color:var(--warn)}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
#res{margin-top:16px}.section-title{font-weight:600;margin:18px 0 8px}
</style></head><body><div class="wrap">
<h1>学习站手动同步</h1>
<div class="sub">在 MarginNote 5 里编辑并关闭后，选刚才编辑的那本，一键生成快照 → 覆盖 Zotero 同一学习集附件 → 触发同步 → 清理 MN 旧数据。</div>
<div class="bar"><span id="status" class="hint">读取中…</span><button onclick="load()">刷新列表</button></div>
<div id="list"><div class="card hint">加载中…</div></div>
<div class="card">
  <div style="font-weight:600;margin-bottom:6px">结果</div>
  <div id="msg" class="hint">尚未同步。</div>
  <pre id="res" style="display:none"></pre>
</div>
<div class="card">
  <div style="font-weight:600;margin-bottom:6px">Zotero 本地 API Key（可选）</div>
  <div class="hint" style="margin-bottom:8px">默认自动读取本机 Zotero 配置里的 key。如果找不到（或上传返回 401/403），在 Zotero 设置 → 高级 → 本机 API 里生成/查看一个 key，粘贴到这里保存（只存在本机 ~/.config/study-sync-manual/zotero_key，权限 600）。</div>
  <div class="row"><input id="keyin" type="password" placeholder="粘贴 Zotero local API key（留空不改）"><button onclick="saveKey()">保存 key</button><span id="keystat" class="hint"></span></div>
</div>
<div class="hint">数据备份位置：<code id="backupRoot"></code>（每次同步前自动备份旧 Zotero 附件与 MN 主库；只保留最近 10 次）。</div>
</div>
<script>
async function api(path, opts){
  const r = await fetch(path, opts);
  const j = await r.json().catch(()=>({ok:false,error:'bad json '+r.status}));
  return j;
}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
async function load(){
  document.getElementById('status').textContent='读取中…';
  const j = await api('/api/notebooks');
  if(!j.ok){ document.getElementById('status').innerHTML='<span class="err">'+esc(j.error||'读取失败')+'</span>'; return; }
  document.getElementById('backupRoot').textContent = j.backup_root || '';
  document.getElementById('keystat').textContent = j.has_custom_key ? '已保存自定义 key' : ('自动发现 '+j.key_count+' 个本地 key');
  document.getElementById('status').innerHTML = 'MarginNote：'+(j.mn_running?'<span class="warn">运行中（关闭后才能清理旧本/版本库）</span>':'<span class="ok">已退出（可清理）</span>')
    + ' ｜ Zotero 本地接口：'+(j.zotero_running?'<span class="ok">在线</span>':'<span class="warn">未运行（同步时会自动尝试启动）</span>');
  const list=document.getElementById('list');
  if(!j.notebooks.length){ list.innerHTML='<div class="card hint">没读到 MarginNote 本地库里的学习集。</div>'; return; }
  const books=[...j.notebooks].sort((a,b)=>((b.study?1:0)-(a.study?1:0))||(b.modified-a.modified));
  list.innerHTML='';
  for(const b of books){
    const d=document.createElement('div'); d.className='card book';
    d.innerHTML='<div><div class="t">'+esc(b.title)+'</div><div class="meta">'
      +(b.study?'<span class="chip study">学习站</span>':'')
      +(b.latest?'<span class="chip recent">最近修改</span>':'')
      +'<span>笔记 '+b.notes+' 条</span><span>卡片 '+b.cards+' 张</span><span>修改 '+esc(b.modified_str||'—')+'</span></div></div>';
    const btn=document.createElement('button'); btn.className='primary'; btn.textContent='同步这个';
    btn.onclick=()=>syncBook(b,btn); d.appendChild(btn); list.appendChild(d);
  }
}
async function syncBook(b,btn){
  const key=document.getElementById('keyin').value.trim();
  if(!confirm('把「'+b.title+'」同步覆盖到 Zotero 里同名学习集的 .marginnotes 附件？\n（会先备份旧文件）')) return;
  btn.disabled=true; btn.textContent='同步中…';
  const msg=document.getElementById('msg'), res=document.getElementById('res');
  msg.textContent='正在生成快照并上传 Zotero（可能需要等 Zotero 启动/同步，最长约 1 分钟）…'; res.style.display='none';
  try{
    const j=await api('/api/sync',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({topicid:b.topicid, key:key})});
    if(j.ok && j.skipped==='unchanged'){
      msg.innerHTML='<span class="ok">内容无变化，已跳过上传</span>';
    }else if(j.ok){
      let wd = j.webdav && j.webdav.pushed ? '并已更新 WebDAV 云端' : '<span class="warn">；但 WebDAV 云端未更新（WebDAV 目录不可用，见结果里的 webdav 字段）</span>';
      msg.innerHTML='<span class="ok">同步完成：已覆盖 Zotero 附件'+(j.syncTriggered?'并触发 Zotero 同步':'；但未能触发 Zotero 同步，请手动点一下「与 zotero.org 同步」')+wd+'</span>';
    }else{
      msg.innerHTML='<span class="err">失败：'+esc(j.error||'未知错误')+'</span>';
    }
    res.style.display='block'; res.textContent=JSON.stringify(j,null,2);
  }catch(e){ msg.innerHTML='<span class="err">请求出错：'+esc(String(e))+'</span>'; }
  btn.disabled=false; btn.textContent='同步这个';
  refreshStatusOnly();
}
async function refreshStatusOnly(){ const j=await api('/api/notebooks'); if(j.ok){ document.getElementById('status').innerHTML='MarginNote：'+(j.mn_running?'<span class="warn">运行中（关闭后才能清理旧本/版本库）</span>':'<span class="ok">已退出（可清理）</span>')+' ｜ Zotero 本地接口：'+(j.zotero_running?'<span class="ok">在线</span>':'<span class="warn">未运行</span>'); } }
async function saveKey(){
  const k=document.getElementById('keyin').value.trim();
  if(!k){ alert('请先粘贴一个 key'); return; }
  const j=await api('/api/key',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key:k})});
  document.getElementById('keystat').textContent = j.ok?'已保存自定义 key':'保存失败：'+(j.error||'');
  if(j.ok) document.getElementById('keyin').value='';
}
window.onload=load;
</script></body></html>'''


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, obj, code=200, ctype='application/json; charset=utf-8'):
        body = obj if isinstance(obj, bytes) else (obj.encode('utf-8') if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False).encode('utf-8'))
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        if p in ('/', '/index.html'):
            self._send(PAGE, ctype='text/html; charset=utf-8')
        elif p == '/api/notebooks':
            try:
                books = list_notebooks()
                self._send({'ok': True, 'notebooks': books, 'mn_running': mn_running(),
                            'zotero_running': zotero_ping(), 'key_count': len(local_keys()),
                            'has_custom_key': KEY_FILE.exists(), 'backup_root': str(BACKUP_ROOT)})
            except Exception as e:
                self._send({'ok': False, 'error': f'{type(e).__name__}: {e}'})
        else:
            self._send({'ok': False, 'error': 'not found'}, code=404)

    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        try:
            ln = int(self.headers.get('Content-Length', '0') or 0)
            payload = json.loads(self.rfile.read(ln).decode('utf-8')) if ln else {}
        except Exception:
            payload = {}
        if p == '/api/sync':
            try:
                pk = int(payload.get('topicid'))
            except Exception:
                self._send({'ok': False, 'error': 'topicid 无效'})
                return
            try:
                self._send(sync_notebook(pk, payload.get('key', '')))
            except Exception as e:
                self._send({'ok': False, 'error': f'{type(e).__name__}: {e}'})
        elif p == '/api/key':
            k = str(payload.get('key', '')).strip()
            if not k:
                self._send({'ok': False, 'error': 'key 为空'})
                return
            try:
                save_key(k)
                self._send({'ok': True})
            except Exception as e:
                self._send({'ok': False, 'error': f'{type(e).__name__}: {e}'})
        else:
            self._send({'ok': False, 'error': 'not found'}, code=404)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--no-browser', action='store_true')
    args = ap.parse_args()
    server = None
    port = args.port
    for p in range(args.port, args.port + 20):
        try:
            server = ThreadingHTTPServer(('127.0.0.1', p), Handler)
            port = p
            break
        except OSError:
            continue
    if server is None:
        print('无法绑定本机端口 8765..8784', file=sys.stderr)
        sys.exit(1)
    url = f'http://127.0.0.1:{port}/'
    print(f'学习站手动同步已启动：{url}  （Ctrl+C 退出）', flush=True)
    if not args.no_browser:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
