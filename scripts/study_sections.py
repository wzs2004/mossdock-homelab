#!/usr/bin/env python3
"""从 PDF 生成各目录节点的正文文本（给 AI 出题当上下文）→ /Volumes/NAS/Apps/study-progress/sections.json"""
import json, re
from pathlib import Path
import fitz

PDF = '/Users/a997/Zotero/storage/C86ILUFX/周永胜 等 - 2020 - 口腔修复学 第3版.pdf'
TOC = '/Users/a997/Documents/学习记录/二组/口腔修复学学习站/toc.json'
OUT = Path('/Volumes/NAS/Apps/study-progress/sections.json')
MAX_CHARS = 6000

tj = json.loads(Path(TOC).read_text(encoding='utf-8'))
chapters = tj['chapters']
doc = fitz.open(PDF)
npages = doc.page_count

nodes = []
def walk(lst, prefix):
    for i, n in enumerate(lst):
        nid = f'{prefix}.{i}' if prefix else str(i)
        nodes.append({'id': nid, 'title': n.get('title', ''), 'page': n.get('page') or 1, 'level': n.get('level', 1)})
        walk(n.get('children', []), nid)
walk(chapters, '')

out = {}
for i, n in enumerate(nodes):
    start = max(1, n['page'])
    # 结束页：下一个节点（任意层）的起始页 - 1；若下一个页码更小（跳回目录）用当前层级的下一节
    end = npages
    for j in range(i + 1, len(nodes)):
        if nodes[j]['page'] > start:
            end = nodes[j]['page'] - 1
            break
    end = max(start, end)
    txt = []
    total = 0
    for p in range(start, end + 1):
        if p > npages: break
        t = doc[p - 1].get_text('text') or ''
        t = re.sub(r'\n{3,}', '\n\n', t)
        txt.append(t)
        total += len(t)
        if total >= MAX_CHARS:
            break
    text = '\n'.join(txt)[:MAX_CHARS]
    out[n['id']] = {'title': n['title'], 'page': start, 'text': text}
OUT.write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
print('sections:', len(out), 'bytes:', OUT.stat().st_size)
