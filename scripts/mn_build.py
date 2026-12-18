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
import json
import shutil
import sqlite3
import sys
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
STRUCT_KEYS = ('ZMINDCLOSE','ZUSNFTS','ZUSNPROPERTIES','ZBOOKMD5',
               'ZENDPOS','ZHIGHLIGHT_STYLE','ZMEDIA_LIST','ZSTARTPOS')
# MN5 卡片颜色编码（App 二进制内说明）：mbooks-annotation%d%1x 末位十六进制 = 颜色索引-1，
# 1=Light Yellow, 2=Light Green, 3=Light Blue, 4=Light Pink, 5=Bright Yellow, 6=Bright Green,
# 7=Bright Cyan, 8=Red, 9=Orange, 10=Dark Green, 11=Dark Blue, 12=Dark Red,
# 13=White, 14=Light Gray, 15=Dark Gray, 16=Light Purple。
# 节点/简答沿用模板默认 2f（16=Light Purple）；名词解释卡片用 20（1=Light Yellow）。
STYLE_DEFAULT = 'mbooks-annotation2f'
STYLE_TERM = 'mbooks-annotation20'
# MN5 子脑图根：ZBOOKNOTE.ZZINDEX 带 0x08000000 (134217728) 位（Prober 从
# WebViewerKernel 前端源码 kt(o,Eo) 反出，本地小库导入实测：菜单「主脑图」下拉
# 出现「名词解释」，子卡自动带 ZCHILDMAPNOTEID）。目录章节根不加此位。
CHILD_MAP_BIT = 1 << 27  # 134217728
# 按内容类型分组：目录章节保持独立根不变；名词解释/简答各自作为一个子脑图，
# 所有卡片以该根为父节点挂在它下面（成为一个整体，而不是散落的根级卡片）
TERM_ROOT_TITLE = '名词解释'
SHORT_ROOT_TITLE = '简答题'
_tpl_conn.close()
BOOKS = {
    'oral-prosthodontics': {
        'title': '口腔修复学（学习站）',
        'toc': HOME / 'Documents/学习记录/二组/口腔修复学学习站/toc.json',
        'quiz': Path('/Volumes/NAS/WebDAV/lr/study/oral-prosthodontics/quiz.json'),
    },
    'dental-materials': {
        'title': '牙科修复材料学（学习站）',
        'toc': HOME / 'Documents/学习记录/二组/牙科材料学学习站/toc.json',
        'quiz': Path('/Volumes/NAS/WebDAV/lr/study/dental-materials/quiz.json'),
    },
}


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


class Builder:
    def __init__(self, conn, topic_id):
        self.conn = conn
        self.tid = topic_id
        self.cols = table_cols(conn, 'ZBOOKNOTE')
        row = conn.execute('select * from ZBOOKNOTE where Z_PK=1').fetchone()
        self.tpl = dict(zip(self.cols, row)) if row else {}
        self.pk = 0
        self.notes = []  # (id, parent_id)

    def add(self, title, body='', page=None, parent=None, index=0, style=None):
        self.pk += 1
        note_id = str(uuid.uuid4()).upper()
        d = {c: None for c in self.cols}
        d.update({
            'Z_PK': self.pk, 'Z_ENT': NOTE_ENT, 'Z_OPT': 1,
            'ZTYPE': 256, 'ZNOTEID': note_id, 'ZTOPICID': self.tid,
            'ZNOTETITLE': (title or '')[:300], 'ZHIGHLIGHT_TEXT': body or '',
            # MN 导入器要求 ZBOOKMD5 等结构字段非空，否则只导入 topic、丢掉全部 notes
            'ZNOTES_TEXT': body or '', 'ZCHILDMAPNOTEID': '', 'ZGROUPNOTEID': None,
            'ZMINDLINKS': None, 'ZMINDPOS': ';;;900.000000,0.000000', 'ZZINDEX': index,
            'ZSTARTPAGE': page, 'ZENDPAGE': page, 'ZBOOKMD5': self.tpl.get('ZBOOKMD5'),
            'ZNOTE_DATE': 819209548.0, 'ZHIGHLIGHT_DATE': 819209548.0,
        })
        for k in STRUCT_KEYS:
            d[k] = NOTE_TEMPLATE.get(k)
        if style:
            d['ZHIGHLIGHT_STYLE'] = style
        insert_row(self.conn, 'ZBOOKNOTE', d)
        self.notes.append((note_id, parent))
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
            self.conn.execute('update ZBOOKNOTE set ZZINDEX=? where ZNOTEID=?', (i, pid))


def build(slug, out, max_nodes=0, max_cards=0):
    cfg = BOOKS[slug]
    if not TEMPLATE.exists():
        sys.exit(f'template not found: {TEMPLATE}')
    out = Path(out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TEMPLATE, out)
    conn = sqlite3.connect(out)
    b = Builder(conn, new_topic(conn, cfg['title']))
    toc = json.loads(Path(cfg['toc']).read_text(encoding='utf-8'))
    counter = 0

    def walk(nodes, parent=None):
        nonlocal counter
        for n in nodes:
            counter += 1
            if max_nodes and counter > max_nodes:
                return
            nid = b.add(n.get('title', ''), n.get('summary', '') or '', n.get('page'), parent, counter)
            walk(n.get('children') or [], nid)

    walk(toc.get('chapters') or [])
    n_nodes = counter
    quiz = json.loads(Path(cfg['quiz']).read_text(encoding='utf-8')) if Path(cfg['quiz']).exists() else []
    n_cards = 0
    group_roots = {}

    def group_root(kind):
        title = TERM_ROOT_TITLE if kind == 'term' else (SHORT_ROOT_TITLE if kind == 'short' else None)
        if not title:
            return None
        if title not in group_roots:
            group_roots[title] = b.add(title, '', None, None, 90000 + len(group_roots))
        return group_roots[title]

    for x in quiz:
        if max_cards and n_cards >= max_cards:
            break
        if x.get('type') == 'term':
            title = '名词：' + x.get('q', '')
        elif x.get('type') == 'short':
            title = '简答：' + x.get('q', '')
        else:
            title = x.get('q', '')
        b.add(title, x.get('a', ''), x.get('page'), group_root(x.get('type')), 100000 + n_cards,
              style=STYLE_TERM if x.get('type') == 'term' else None)
        n_cards += 1
    b.finish_links()
    # 把名词解释/简答题根标记为 MN5 子脑图根（ZZINDEX bit 0x08000000），其下卡片属于子脑图
    for i, (title, gid) in enumerate(group_roots.items(), 1):
        conn.execute('update ZBOOKNOTE set ZZINDEX=? where ZNOTEID=?', (CHILD_MAP_BIT | i, gid))
    # 导入器按 ZTOPIC.ZMINDLINKS 决定导入哪些节点：必须写全部 noteId
    conn.execute('update ZTOPIC set ZMINDLINKS=? where ZTOPICID=?',
                 ('|'.join(nid for nid, _ in b.notes), b.tid))
    # Z_PRIMARYKEY.Z_MAX 必须跟上实际最大主键，否则导入器按旧上限截断
    conn.execute("update Z_PRIMARYKEY set Z_MAX=(select max(Z_PK) from ZBOOKNOTE) where Z_NAME='BookNote'")
    conn.execute("update Z_PRIMARYKEY set Z_MAX=(select max(Z_PK) from ZTOPIC) where Z_NAME='Topic'")
    conn.commit()
    conn.execute('vacuum')
    conn.close()
    print(f'built {out} ({out.stat().st_size/1024/1024:.2f} MB): nodes={n_nodes} cards={n_cards} topic={cfg["title"]!r}')



def build_from_mn(slug, mn_json_path, out):
    """从 mn-sync JSON（MN 当前节点树 + 卡片）生成 .marginnotes 快照（回写 Zotero 用）。

    节点层级按 parent 重建，卡片作为根级节点；写到 out（调用方负责原子替换）。
    """
    data = json.load(open(mn_json_path, encoding='utf-8'))
    out = Path(out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    if not TEMPLATE.exists():
        sys.exit(f'template not found: {TEMPLATE}')
    shutil.copyfile(TEMPLATE, out)
    conn = sqlite3.connect(out)
    b = Builder(conn, new_topic(conn, BOOKS[slug]['title']))
    nodes = data.get('nodes') or []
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
            nid = b.add(n.get('title', ''), '', n.get('page'), parent, counter)
            idmap[str(n.get('id'))] = nid
            if not (n.get('parent') or '') and n.get('title') in (TERM_ROOT_TITLE, SHORT_ROOT_TITLE):
                group_root_ids.setdefault(n.get('title'), nid)
            walk(children.get(str(n.get('id')), []), nid)

    walk(roots)
    n_nodes = counter
    cards = data.get('cards') or []
    for i, c in enumerate(cards):
        t = c.get('type')
        prefix = '名词：' if t == 'term' else ('简答：' if t == 'short' else '')
        pid = idmap.get(str(c.get('parent') or '')) or None
        if pid is None and t in ('term', 'short'):
            gtitle = TERM_ROOT_TITLE if t == 'term' else SHORT_ROOT_TITLE
            if gtitle not in group_root_ids:
                group_root_ids[gtitle] = b.add(gtitle, '', None, None, 90000 + len(group_root_ids))
            pid = group_root_ids[gtitle]
        b.add(prefix + str(c.get('q', '')), c.get('a') or '', c.get('page'), pid, 100000 + i,
              style=STYLE_TERM if t == 'term' else None)
    b.finish_links()
    for i, (title, gid) in enumerate(group_root_ids.items(), 1):
        conn.execute('update ZBOOKNOTE set ZZINDEX=? where ZNOTEID=?', (CHILD_MAP_BIT | i, gid))
    conn.execute('update ZTOPIC set ZMINDLINKS=? where ZTOPICID=?',
                 ('|'.join(nid for nid, _ in b.notes), b.tid))
    conn.commit()
    conn.execute('vacuum')
    conn.close()
    return {'nodes': n_nodes, 'cards': len(cards), 'size': out.stat().st_size}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--slug', required=True, choices=sorted(BOOKS))
    ap.add_argument('--out', required=True)
    ap.add_argument('--max-nodes', type=int, default=0)
    ap.add_argument('--max-cards', type=int, default=0)
    a = ap.parse_args()
    build(a.slug, a.out, a.max_nodes, a.max_cards)


if __name__ == '__main__':
    main()
