#!/usr/bin/env python3
"""生成 asbplayer 用的 Anki 牌组模板（字段与 asbplayer 挖掘设置一一对应）。

    python3 scripts/make_anki_deck.py

产物：/Volumes/NAS/WebDAV/lr/asbplayer.apkg（在学习库页面旁边可下载）
"""
import json
import pathlib
import sys

import genanki

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = json.loads((ROOT / 'site.json').read_text())
OUT = pathlib.Path(site['site']['nas_root']) / 'WebDAV' / 'lr' / 'asbplayer.apkg'

FIELDS = [
    'Word',            # 生词
    'Sentence',        # 句子
    'Sentence Audio',  # 句子音频
    'Sentence Image',  # 截图
    'Definition',      # 释义
    'Source',          # 出处（片名）
    'Url',             # 视频位置
    'Track',           # 音轨/字幕轨
]

FRONT = """<div class="word">{{Word}}</div>"""
BACK = """<div class="word">{{Word}}</div>
<div class="sentence">{{Sentence}}</div>
<div class="audio">{{Sentence Audio}}</div>
<div class="image">{{Sentence Image}}</div>
<div class="def">{{Definition}}</div>
<div class="src">{{Source}} {{Track}}</div>"""

CSS = """.card {
  font-family: -apple-system, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 20px; text-align: left; color: #eee; background: #1a1d21; padding: 16px;
}
.word { font-size: 30px; font-weight: 600; margin-bottom: 10px; }
.sentence { font-size: 20px; margin: 10px 0; }
.def { font-size: 18px; color: #9fd0ff; margin-top: 10px; }
.src { font-size: 13px; color: #7c848c; margin-top: 14px; }
img { max-width: 100%; border-radius: 6px; margin-top: 8px; }
"""


def main():
    model = genanki.Model(
        1607392319,
        'asbplayer',
        fields=[{'name': n} for n in FIELDS],
        templates=[{'name': 'Recognition', 'qfmt': FRONT, 'afmt': BACK}],
        css=CSS,
    )
    deck = genanki.Deck(2059400110, 'asbplayer 生词本')
    # 一条示例卡，方便确认字段映射是否对
    note = genanki.Note(model=model, fields=[
        'serendipity',
        'It was pure serendipity that we met.',
        '',
        '',
        '意外发现珍奇事物的本领；机缘巧合',
        '示例影片',
        '',
        '',
    ], tags=['asbplayer', 'sample'])
    deck.add_note(note)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    genanki.Package(deck).write_to_file(str(OUT))
    print('写出', OUT)
    print('字段:', ', '.join(FIELDS))


if __name__ == '__main__':
    main()
