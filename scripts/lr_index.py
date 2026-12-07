#!/usr/bin/env python3
"""生成「学习库」网页（分类 → 作品 → 季 → 集），供 asbplayer 使用。

    python3 scripts/lr_index.py

产物：<NAS>/WebDAV/lr/index.html
访问：https://<play.public_host>/<play_secret>/lr/index.html
"""
import json, os, re, urllib.parse
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = json.loads((ROOT / 'site.json').read_text())
MEDIA = pathlib.Path(site['site']['nas_root']) / 'WebDAV' / 'media'
OUT_DIR = MEDIA.parent / 'lr'
CATS = ['电影', '电视剧', '纪录片', '动画', '综艺', '演唱会']
PLAYABLE = {'.mp4', '.m4v', '.webm', '.mov'}
BASE = f"https://{site['play']['public_host']}/{site['play']['path_secret']}"
REMUX = BASE + "/remux/stream?u="
OPEN = BASE + "/remux/open?u="
FILE = BASE + "/remux/file?u="
ABS = "https://app.asbplayer.dev/?video="

SEASON_IN_WORK = re.compile(r'^(.*?)\s+S(\d{1,2})$')
SEASON_DIR = re.compile(r'^Season\s+(\d{1,2})$')


def video_ext(url):
    try:
        tail = urllib.parse.unquote(url.rsplit('/', 1)[-1])
    except Exception:
        tail = url
    return os.path.splitext(tail)[1].lower()


def size_map():
    """pickcode -> 字节数（来自 115 快照）"""
    inv = MEDIA.parent.parent / 'Apps' / 'strm-sync' / 'inventory.json'
    try:
        nodes = json.loads(inv.read_text())['nodes']
    except Exception:
        return {}
    out = {}
    for n in nodes.values():
        if not n.get('dir') and n.get('pc'):
            out[n['pc']] = int(n.get('size') or 0)
    return out


def pickcode_of(url):
    m = re.search(r'/d/([0-9a-zA-Z]+)/', url)
    return m.group(1) if m else ''


def collect():
    sizes = size_map()
    items = []
    for cat in CATS:
        base = MEDIA / cat
        if not base.is_dir():
            continue
        for dirpath, _, files in os.walk(base):
            for fn in files:
                if not fn.endswith('.strm'):
                    continue
                p = pathlib.Path(dirpath) / fn
                try:
                    url = p.read_text().strip()
                except Exception:
                    continue
                if not url.startswith('http'):
                    continue
                parts = str(p.parent.relative_to(MEDIA)).split('/')
                work = parts[1] if len(parts) > 1 else cat
                season = None
                m = SEASON_IN_WORK.match(work)
                if m:
                    work, season = m.group(1), int(m.group(2))
                if len(parts) > 2:
                    ms = SEASON_DIR.match(parts[2])
                    if ms:
                        season = int(ms.group(1))
                ext = video_ext(url)
                ok = ext in PLAYABLE
                quoted = urllib.parse.quote(url, safe='')
                items.append({
                    'cat': cat,
                    'work': work,
                    'season': season,
                    'title': fn[:-5],
                    'sub': '/'.join(parts[2:]),
                    'ext': ext or '?',
                    'ok': ok,
                    'url': url,
                    'play': url if ok else REMUX + quoted,
                    'size': sizes.get(pickcode_of(url), 0),
                # 大于 3GB 的片子默认只转前 15 分钟，避免"转了半小时还没好"
                'learn': (ABS + quoted) if ok else (
                    OPEN + quoted + '&m=' + ('15' if sizes.get(pickcode_of(url), 0) > 3 << 30 else '0')),
                })
    return items

HTML = """<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>学习库 · asbplayer</title>
<style>
:root{--bg:#141618;--card:#1c1f22;--line:#2b3036;--fg:#e6e8ea;--dim:#8b9299;--acc:#4dabf7;--ok:#51cf66;--warn:#ffa94d}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,"Segoe UI",system-ui,sans-serif}
header{position:sticky;top:0;background:rgba(20,22,24,.97);backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:12px 18px;z-index:5}
h1{margin:0 0 10px;font-size:16px;font-weight:600;display:flex;align-items:center;gap:10px}
input[type=search]{width:100%;background:#0f1113;border:1px solid var(--line);color:var(--fg);border-radius:8px;padding:9px 12px;font:inherit;outline:none}
input[type=search]:focus{border-color:var(--acc)}
.crumbs{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-top:10px;font-size:13px;color:var(--dim)}
.crumbs a{color:var(--acc);cursor:pointer;text-decoration:none}
.crumbs span.sep{color:#3a4048}
main{padding:14px 18px 60px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:10px}
.card:hover{border-color:var(--acc)}
.card .n{font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.card .c{color:var(--dim);font-size:12px;flex-shrink:0}
.item{display:flex;gap:12px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin-bottom:8px}
.item .meta{flex:1;min-width:0}
.item .t{font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.item .p{color:var(--dim);font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.badge{font-size:11px;padding:2px 7px;border-radius:999px;border:1px solid var(--line);color:var(--dim);margin-left:8px}
.badge.ok{color:var(--ok);border-color:#2b4a33}
.badge.warn{color:var(--warn);border-color:#4a3d2b}
.acts{display:flex;gap:6px;flex-shrink:0}
a.btn{text-decoration:none;background:#22272d;border:1px solid var(--line);border-radius:8px;padding:7px 11px;color:var(--fg);font-size:13px}
a.btn:hover{border-color:var(--acc);color:var(--acc)}
a.btn.primary{background:var(--acc);color:#0b1013;border-color:var(--acc);font-weight:600}
.note{color:var(--dim);font-size:12px;background:#191d21;border:1px solid var(--line);border-radius:8px;padding:8px 12px;margin:0 0 12px}
.note b{color:var(--fg)}
.setup{margin:0 0 14px;border:1px solid var(--line);border-radius:8px;padding:10px 14px;background:#171a1e;font-size:13px}
.setup summary{cursor:pointer;color:var(--acc);font-weight:600}
.setup ol{margin:10px 0 0 18px;padding:0}
.setup li{margin:6px 0;line-height:1.7}
.setup code{background:#0f1113;border:1px solid var(--line);border-radius:4px;padding:1px 5px;font-size:12px}
.setup a{color:var(--acc)}
.empty{color:var(--dim);padding:40px 0;text-align:center}
h2.sec{font-size:13px;color:var(--dim);font-weight:600;margin:18px 0 8px}
</style></head>
<body>
<header>
  <h1>学习库 · asbplayer<span style="font-weight:400;color:var(--dim);font-size:12px" id="total"></span></h1>
  <input id="q" type="search" placeholder="直接搜索片名 / 剧集 / 文件名…（留空按文件夹浏览）">
  <div class="crumbs" id="crumbs"></div>
</header>
<main>
  <details class="setup">
    <summary>第一次用？点这里完成 Anki 生词本配置（约 3 分钟）</summary>
    <ol>
      <li><b>导入牌组</b>：下载 <a href="asbplayer.apkg" download>asbplayer.apkg</a>，Anki 里「文件 → 导入」。</li>
      <li><b>装 AnkiConnect</b>：Anki →「工具 → 插件 → 获取插件」，代码 <code>2055492159</code>，重启 Anki（保持开着）。</li>
      <li><b>asbplayer 设置</b> → Anki：URL <code>http://127.0.0.1:8765</code>，Deck <code>asbplayer 生词本</code>，Note type <code>asbplayer</code>，
          字段 Word / Sentence / Sentence Audio / Sentence Image / Definition / Source / Url / Track 一一对应。</li>
      <li><b>挖词</b>：播放时点单词 → 选句 → <code>Ctrl+Shift+A</code>（Mac <code>Cmd+Shift+A</code>）入卡，句子音频和截图自动带上。</li>
    </ol>
  </details>
  <div class="note" id="hint"><b>点「asbplayer 学习」才会进播放器</b>（可查词、挖句）；「预览」只是浏览器看一眼。MKV 首次点击会先转封装（页面显示进度，大文件需几分钟，之后秒开）。</div>
  <div id="view"></div>
</main>
<script>
const DATA = __DATA__;
const state = {cat:null, work:null, season:null, q:''};
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

const byCat = {};
for (const d of DATA) {
  byCat[d.cat] = byCat[d.cat] || {};
  const w = byCat[d.cat];
  w[d.work] = w[d.work] || {};
  const k = d.season == null ? '' : d.season;
  (w[d.work][k] = w[d.work][k] || []).push(d);
}

function fmtSize(b) {
  if (!b) return '';
  const gb = b / 1073741824;
  return gb >= 1 ? gb.toFixed(1) + ' GB' : Math.round(b / 1048576) + ' MB';
}
function itemRow(d) {
  const tag = d.ok ? '可直接学' : (d.size > 3 * 1073741824 ? '首次只转前 15 分钟' : '首次需转封装');
  return '<div class="item"><div class="meta">' +
    '<div class="t">' + esc(d.title) + '<span class="badge ' + (d.ok ? 'ok' : 'warn') + '">' + esc(d.ext) + ' ' + tag + '</span>' +
    (d.size ? '<span class="badge">' + fmtSize(d.size) + '</span>' : '') + '</div>' +
    '<div class="p">' + esc(d.cat + ' / ' + d.work + (d.sub ? ' / ' + d.sub : '')) + '</div></div>' +
    '<div class="acts">' +
      '<a class="btn primary" href="' + esc(d.learn) + '" target="_blank" rel="noopener" title="在 asbplayer 里打开">asbplayer 学习</a>' +
      '<a class="btn" href="' + esc(d.play) + '" target="_blank" rel="noopener" title="仅浏览器预览">预览</a>' +
      '<button class="btn cp" data-u="' + esc(d.play) + '">复制</button>' +
    '</div></div>';
}

function cards(list) {
  return '<div class="grid">' + list.map(x =>
    '<div class="card" data-k="' + esc(x.key) + '"><span class="n">' + esc(x.name) + '</span><span class="c">' + x.count + '</span></div>'
  ).join('') + '</div>';
}

function renderCats() {
  const list = Object.keys(byCat).map(cat => {
    let n = 0;
    for (const w of Object.values(byCat[cat])) for (const s of Object.values(w)) n += s.length;
    return {key: cat, name: cat, count: n + ' 集'};
  });
  $('#view').innerHTML = '<h2 class="sec">分类</h2>' + cards(list);
}

function renderWorks(cat) {
  const works = Object.entries(byCat[cat] || {}).map(([name, seasons]) => {
    let n = 0; for (const s of Object.values(seasons)) n += s.length;
    const sk = Object.keys(seasons).filter(k => k !== '');
    const extra = sk.length > 1 ? ' · ' + sk.length + ' 季' : (sk.length === 1 && sk[0] ? ' · S' + String(sk[0]).padStart(2, '0') : '');
    return {key: name, name: name, count: n + extra};
  }).sort((a, b) => a.name.localeCompare(b.name, 'zh'));
  $('#view').innerHTML = '<h2 class="sec">' + esc(cat) + ' · ' + works.length + ' 部</h2>' + cards(works);
}

function renderSeasons(cat, work) {
  const seasons = byCat[cat][work];
  const keys = Object.keys(seasons).sort((a, b) => (a === '' ? -1 : b === '' ? 1 : Number(a) - Number(b)));
  if (keys.length === 1) { state.season = keys[0]; return renderItems(cat, work, keys[0]); }
  const list = keys.map(k => ({key: k, name: k === '' ? '（未分季）' : 'Season ' + String(k).padStart(2, '0'), count: seasons[k].length + ' 集'}));
  $('#view').innerHTML = '<h2 class="sec">' + esc(work) + '</h2>' + cards(list);
}

function renderItems(cat, work, season) {
  const items = (byCat[cat][work][season] || []).slice().sort((a, b) => a.title.localeCompare(b.title, 'zh'));
  $('#view').innerHTML = '<h2 class="sec">' + esc(work) + (season === '' ? '' : ' · Season ' + String(season).padStart(2, '0')) +
    ' · ' + items.length + ' 集</h2>' + items.map(itemRow).join('');
  bindCopy();
}

function renderSearch(q) {
  const qq = q.toLowerCase();
  const rows = DATA.filter(d => (d.title + ' ' + d.work + ' ' + d.cat + ' ' + d.sub).toLowerCase().includes(qq));
  $('#view').innerHTML = '<h2 class="sec">搜索「' + esc(q) + '」· ' + rows.length + ' 条' +
    (rows.length > 300 ? '（只显示前 300）' : '') + '</h2>' + rows.slice(0, 300).map(itemRow).join('');
  bindCopy();
}

function bindCopy() {
  document.querySelectorAll('.cp').forEach(b => b.onclick = async () => {
    try { await navigator.clipboard.writeText(b.dataset.u); b.textContent = '已复制'; setTimeout(() => b.textContent = '复制', 1200); }
    catch (e) { prompt('复制这个链接', b.dataset.u); }
  });
}

function crumbs() {
  const c = $('#crumbs');
  const parts = ['<a data-l="cats">全部</a>'];
  if (state.cat) parts.push('<span class="sep">/</span><a data-l="works">' + esc(state.cat) + '</a>');
  if (state.work) parts.push('<span class="sep">/</span><a data-l="seasons">' + esc(state.work) + '</a>');
  if (state.season !== null && state.work) parts.push('<span class="sep">/</span><span>' + (state.season === '' ? '未分季' : 'S' + String(state.season).padStart(2, '0')) + '</span>');
  c.innerHTML = parts.join('');
  c.querySelectorAll('a').forEach(a => a.onclick = () => {
    const l = a.dataset.l;
    if (l === 'cats') { state.cat = state.work = null; state.season = null; }
    if (l === 'works') { state.work = null; state.season = null; }
    if (l === 'seasons') { state.season = null; }
    paint();
  });
}

function paint() {
  $('#total').textContent = '　共 ' + DATA.length + ' 条';
  if (state.q) { crumbs(); return renderSearch(state.q); }
  crumbs();
  if (!state.cat) return renderCats();
  if (!state.work) return renderWorks(state.cat);
  if (state.season === null) return renderSeasons(state.cat, state.work);
  renderItems(state.cat, state.work, state.season);
}

$('#view').addEventListener('click', e => {
  const card = e.target.closest('.card');
  if (!card) return;
  if (!state.cat) { state.cat = card.dataset.k; state.work = state.season = null; }
  else if (!state.work) { state.work = card.dataset.k; state.season = null; }
  else { state.season = card.dataset.k; }
  paint();
});

$('#q').oninput = e => { state.q = e.target.value.trim(); paint(); };

// 锚点路由：#cat=电视剧&work=xxx&season=1，方便直接收藏某一季
function readHash() {
  const h = new URLSearchParams(location.hash.slice(1));
  state.cat = h.get('cat') || null;
  state.work = h.get('work') || null;
  const s = h.get('season');
  state.season = (s === null || s === '') ? null : (s === '-' ? '' : Number(s));
  state.q = h.get('q') || '';
  $('#q').value = state.q;
}
function writeHash() {
  const h = new URLSearchParams();
  if (state.q) h.set('q', state.q);
  if (state.cat) h.set('cat', state.cat);
  if (state.work) h.set('work', state.work);
  if (state.season !== null) h.set('season', state.season === '' ? '-' : String(state.season));
  const s = h.toString();
  history.replaceState(null, '', s ? '#' + s : location.pathname);
}
const _paint = paint;
paint = function () { writeHash(); _paint(); };
window.addEventListener('hashchange', () => { readHash(); paint(); });

readHash();
paint();
bindCopy();
</script>
</body></html>
"""


def render(items):
    payload = json.dumps(items, ensure_ascii=False).replace('</', '<\\/')
    return HTML.replace('__DATA__', payload)


def main():
    items = collect()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / 'index.html').write_text(render(items), encoding='utf-8')
    ok = sum(1 for i in items if i['ok'])
    print(f'条目 {len(items)}｜可直接播 {ok}｜需转封装 {len(items) - ok}')
    print('输出', OUT_DIR / 'index.html')


if __name__ == '__main__':
    main()
