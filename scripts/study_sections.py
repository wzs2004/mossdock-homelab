#!/usr/bin/env python3
"""从 PDF 生成各目录节点的正文文本（给 AI 出题当上下文）。
多书：每本按 slug 存 /Volumes/NAS/Apps/study-progress/sections/<slug>.json；
口腔修复学另外写一份旧路径 sections.json 保持向后兼容。
用法: python3 scripts/study_sections.py [slug]   # 省略则全部
"""
import json, os, re, sys
from pathlib import Path
import fitz

BASE = Path('/Volumes/NAS/Apps/study-progress')
BOOKS = [
    {'slug': 'oral-prosthodontics',
     'pdf': '/Users/a997/Zotero/storage/C86ILUFX/周永胜 等 - 2020 - 口腔修复学 第3版.pdf',
     'toc': '/Users/a997/Documents/学习记录/二组/口腔修复学学习站/toc.json'},
    {'slug': 'dental-materials',
     'pdf': '/Users/a997/Zotero/storage/WPSDVMPQ/牙科修复材料学.pdf',
     'toc': '/Users/a997/Documents/学习记录/二组/牙科材料学学习站/toc.json'},
]
MAX_CHARS = 6000


def build_book(slug, pdf_path, toc_path):
    tj = json.loads(Path(toc_path).read_text(encoding='utf-8'))
    chapters = tj['chapters']
    doc = fitz.open(pdf_path)
    npages = doc.page_count
    nodes = []

    def walk(lst, prefix):
        for i, n in enumerate(lst):
            nid = f'{prefix}.{i}' if prefix else str(i)
            nodes.append({'id': nid, 'title': n.get('title', ''),
                          'page': n.get('page') or 1, 'level': n.get('level', 1)})
            walk(n.get('children', []), nid)

    walk(chapters, '')
    out = {}
    for i, n in enumerate(nodes):
        start = max(1, n['page'])
        end = npages
        for j in range(i + 1, len(nodes)):
            if nodes[j]['page'] > start:
                end = nodes[j]['page'] - 1
                break
        end = max(start, end)
        txt = []
        total = 0
        for p in range(start, end + 1):
            if p > npages:
                break
            t = doc[p - 1].get_text('text') or ''
            t = re.sub(r'\n{3,}', '\n\n', t)
            txt.append(t)
            total += len(t)
            if total >= MAX_CHARS:
                break
        out[n['id']] = {'title': n['title'], 'page': start, 'text': '\n'.join(txt)[:MAX_CHARS]}
    dest = BASE / 'sections' / (slug + '.json')
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(dest) + '.tmp'
    Path(tmp).write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, dest)
    return len(out), dest


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for b in BOOKS:
        if only and b['slug'] != only:
            continue
        if not (Path(b['pdf']).exists() and Path(b['toc']).exists()):
            print(b['slug'], 'skip (missing pdf/toc)')
            continue
        n, dest = build_book(b['slug'], b['pdf'], b['toc'])
        print(b['slug'], 'sections:', n, '->', dest)
        if b['slug'] == 'oral-prosthodontics':
            Path(BASE / 'sections.json').write_text(dest.read_text(encoding='utf-8'), encoding='utf-8')


if __name__ == '__main__':
    main()
