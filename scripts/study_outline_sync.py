#!/usr/bin/env python3
"""双向同步：Zotero/本地 PDF 书签 ↔ 学习站 toc.json / toc.js。

改动任一方，几秒内自动同步另一方：
  - 本地 PDF 编辑器改了书签 → 重建 toc.json + toc.js + 网页版本号
  - 改了 toc.json → 写回 PDF 书签（PyMuPDF set_toc + saveIncr）

用法:
  python3 scripts/study_outline_sync.py --once
  python3 scripts/study_outline_sync.py --watch      # 常驻（launchd 用）
"""
import argparse, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOKS = {
    'oral-prosthodontics': {
        'pdf': '/Users/a997/Zotero/storage/C86ILUFX/周永胜 等 - 2020 - 口腔修复学 第3版.pdf',
        'toc': '/Users/a997/Documents/学习记录/二组/口腔修复学学习站/toc.json',
    },
    'dental-materials': {
        'pdf': '/Users/a997/Zotero/storage/WPSDVMPQ/牙科修复材料学.pdf',
        'toc': '/Users/a997/Documents/学习记录/二组/牙科材料学学习站/toc.json',
    },
}
SITE = Path('/Volumes/NAS/WebDAV/lr/study')
BUILDER = ROOT / 'skills' / 'zotero-book-study' / 'scripts' / 'build_study_site.py'
STATE = Path.home() / '.study_outline_sync.json'
APPENDIX_TITLES = {'中英文专业词汇索引', '彩图'}


def h(obj):
    return hashlib.sha1(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def flat_from_toc(d):
    """toc.json → [[level,title,page], ...]（含 appendix）"""
    out = []

    def walk(nodes, lvl):
        for n in nodes or []:
            out.append([lvl, str(n.get('title', '')), int(n.get('page') or 1)])
            walk(n.get('children', []), lvl + 1)

    walk(d.get('chapters', []), 1)
    for a in d.get('appendix', []) or []:
        out.append([1, str(a.get('title', '')), int(a.get('page') or 1)])
    return out


def toc_from_flat(flat, base, offset=0):
    """[[level,title,page], ...] → toc.json 结构"""
    root = []
    stack = []
    for item in flat:
        lvl, title, page = int(item[0]), str(item[1]), int(item[2])
        node = {'title': title, 'level': lvl, 'page': page, 'children': []}
        if offset:
            node['printed_page'] = page - offset
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        if stack:
            stack[-1][1]['children'].append(node)
        else:
            root.append(node)
        stack.append((lvl, node))
    chapters, appendix = [], []
    for n in root:
        if n['title'] in APPENDIX_TITLES and not n.get('children'):
            appendix.append({'title': n['title'], 'level': 1, 'page': n['page'], 'children': []})
        else:
            chapters.append(n)
    d = dict(base)
    d['chapters'] = chapters
    if appendix:
        d['appendix'] = appendix
    nodes = count_nodes(chapters)
    d['stats'] = {'nodes': nodes, 'max_depth': max_depth(chapters)}
    return d


def count_nodes(nodes):
    n = 0
    for x in nodes or []:
        n += 1 + count_nodes(x.get('children', []))
    return n


def depth(nodes):
    if not nodes:
        return 0
    return 1 + max(depth(x.get('children', [])) for x in nodes)


def max_depth(nodes):
    return depth(nodes)


def read_pdf_flat(pdf):
    import fitz
    doc = fitz.open(pdf)
    toc = doc.get_toc(simple=True)
    doc.close()
    return [list(x) for x in toc]


def write_pdf_flat(pdf, flat):
    import fitz
    doc = fitz.open(pdf)
    doc.set_toc(flat)
    doc.saveIncr()
    doc.close()


def bump_version(slug):
    p = SITE / slug / 'index.html'
    if not p.exists():
        return
    t = p.read_text(encoding='utf-8')
    ts = str(int(time.time()))
    t2 = re.sub(r'toc\.js\?v=[^"]*', f'toc.js?v={ts}', t)
    if t2 != t:
        p.write_text(t2, encoding='utf-8')
        print(f'  version bumped → ?v={ts}')


def rebuild_site(slug, toc_path, toc_json):
    subprocess.run([sys.executable, str(BUILDER), '--toc', str(toc_path), '--slug', slug,
                    '--library', str(SITE)], check=True)
    bump_version(slug)


def load_state():
    try:
        return json.loads(STATE.read_text())
    except Exception:
        return {}


def save_state(st):
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1))


def write_json_atomic(path, obj):
    tmp = str(path) + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def toc_is_valid(d):
    """拒绝把原书书签（封面/目录/版权 等）当成学习站目录写进 toc.json。"""
    chs = d.get('chapters') or []
    if count_nodes(chs) < 50:
        return False
    def titles(nodes):
        for n in nodes:
            yield str(n.get('title', '')).strip()
            yield from titles(n.get('children', []))
    return '目录' not in set(titles(chs))


def sync_once(verbose=True):
    st = load_state()
    changed = False
    for slug, cfg in BOOKS.items():
        pdf, tocp = Path(cfg['pdf']), Path(cfg['toc'])
        if not pdf.exists() or not tocp.exists():
            if verbose:
                print(f'[{slug}] 缺少文件，跳过')
            continue
        pdf_flat = read_pdf_flat(pdf)
        tj = json.loads(tocp.read_text(encoding='utf-8'))
        toc_flat = flat_from_toc(tj)
        ph, th = h(pdf_flat), h(toc_flat)
        rec = st.get(slug, {})
        lph, lth = rec.get('pdf'), rec.get('toc')

        if lph is None:
            # 首次：以 toc.json 为准写进 PDF
            if pdf_flat != toc_flat:
                write_pdf_flat(pdf, toc_flat)
                pdf_flat = toc_flat
                ph = h(pdf_flat)
                if verbose:
                    print(f'[{slug}] 首次：toc.json → PDF 书签 ({len(toc_flat)} 条)')
                changed = True
        elif ph != lph and th == lth:
            # PDF 被改了 → 重建站点（先校验像不像学习站目录）
            po = tj.get('page_offset') or 0
            offset = po.get('offset', 0) if isinstance(po, dict) else int(po or 0)
            base = {k: tj.get(k) for k in ('book', 'edition', 'source', 'notes', 'page_offset') if k in tj}
            newj = toc_from_flat(pdf_flat, base, offset)
            if not toc_is_valid(newj):
                # 不像我们的目录（例如被换回原书书签）→ 用 toc.json 覆盖回去
                write_pdf_flat(pdf, toc_flat)
                ph = h(toc_flat)
                if verbose:
                    print(f'[{slug}] PDF 书签不像有效目录（{len(pdf_flat)} 条）→ 已用 toc.json 覆盖回 PDF')
            else:
                write_json_atomic(tocp, newj)
                rebuild_site(slug, tocp, newj)
                th = h(flat_from_toc(newj))
                if verbose:
                    print(f'[{slug}] PDF 书签变了 → 重建 toc.json + toc.js ({len(pdf_flat)} 条)')
            changed = True
        elif th != lth and ph == lph:
            # toc.json 被改了 → 写回 PDF + 重建网站
            write_pdf_flat(pdf, toc_flat)
            ph = h(toc_flat)
            rebuild_site(slug, tocp, tj)
            if verbose:
                print(f'[{slug}] toc.json 变了 → 写回 PDF 书签 ({len(toc_flat)} 条) + 重建网站')
            changed = True
        elif ph != lph and th != lth:
            # 两边都改：以 toc.json 为准
            write_pdf_flat(pdf, toc_flat)
            ph = h(toc_flat)
            if verbose:
                print(f'[{slug}] 两边都变了 → 以 toc.json 为准写回 PDF')
            changed = True
        st[slug] = {'pdf': ph, 'toc': th}
    if changed:
        save_state(st)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--once', action='store_true')
    ap.add_argument('--watch', action='store_true')
    ap.add_argument('--interval', type=float, default=60.0)
    a = ap.parse_args()
    if a.once:
        sync_once()
        return
    if a.watch:
        print('watching…', flush=True)
        while True:
            try:
                sync_once()
            except Exception as e:
                print('err', type(e).__name__, e, flush=True)
            time.sleep(a.interval)
    ap.print_help()


if __name__ == '__main__':
    main()
