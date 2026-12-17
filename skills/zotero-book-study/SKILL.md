---
name: zotero-book-study
description: 把 Zotero 里的任意一本书做成可背诵的学习网页（全层级目录大纲 + 思维导图 + Anki 卡牌 + 登录跨设备同步进度），发布到用户自己的域名。当用户说「把这本书也这么学」「所有 Zotero 的书都做成这种网页」「提取全书目录做思维导图/背诵卡」时使用。覆盖 Zotero 定位书籍、PDF 目录三级级联提取（书签→文字层→OCR）、层级重建与 OCR 纠错、toc.js 生成、多书 slug 部署、复用 study-api 登录同步，以及本机踩过的坑。
---

# Zotero 书 → 可背诵学习网页

把一本书变成「先背目录大纲」的学习站：目录大纲（折叠 + 遮挡背诵 + 掌握标记）、思维导图（折叠 + 模糊背诵）、Anki 卡牌（翻面 + 只练不会），登录后进度跨设备同步。

## 什么时候用

- 用户指名 Zotero 里的某本书（或「所有书」），要求做成《口腔修复学》那种学习网页。
- 需要从 PDF 提取**最深层**的目录并重建树。
- 已有学习站要加新书、换目录数据。

不适用：单篇文章/论文（用 `zotero-literature-matrix`）；只要一份 Anki 牌组不要网页（`scripts/make_anki_deck.py`）。

## 产出形态（默认）

每个 slug 一个目录，挂在 `/Volumes/NAS/WebDAV/lr/study/<slug>/`：

```
lr/study/
├── index.html          # 书单入口（Coach 的多书版，fetch books.json）
├── books.json          # [{slug,title,edition,nodes,updated}]
├── toc.js.bak          # 旧单书版备份，别删
└── <slug>/
    ├── index.html      # 三视图网页，引用 ./toc.js
    └── toc.js          # window.BOOK_TOC = {book, edition, chapters:[...]}
```

访问：`https://play.mossdock.autos/<play_secret>/lr/study/<slug>/index.html`（IPv6 同路径换成 `dav6.mossdock.autos`）。`<play_secret>` 从 `site.local.json` 的 `play.path_secret` 读，**绝不写进任何交付文件**。

## 一、定位 Zotero 里的书

Zotero 本地 API（已实测 200），凭据在 `~/.dsh/bot/workspace/tools/.zotero_local_key` 与 `.zotero_local_sid`：

```bash
cd ~/.dsh/bot/workspace/tools
K=$(cat .zotero_local_key); S=$(cat .zotero_local_sid)
# 按标题找条目
curl -s -H "Zotero-API-Key: $K" -H "Zotero-Server-ID: $S" \
  'http://127.0.0.1:23119/api/users/0/items?limit=100&format=json' \
  | python3 -c 'import sys,json; [print(i["key"],i["data"].get("title","")) for i in json.load(sys.stdin) if "口腔修复" in i["data"].get("title","")]'
# 列附件
curl -s -H "Zotero-API-Key: $K" -H "Zotero-Server-ID: $S" \
  'http://127.0.0.1:23119/api/users/0/items/<ITEM_KEY>/children?format=json'
```

PDF 落在 `~/Zotero/storage/<ITEM_KEY>/<文件名>.pdf`（本次《口腔修复学》是 `C86ILUFX`）。若本地 API 失效：`POST http://127.0.0.1:23119/api/local/authorize` 重取 key。写入统一走 `python3 ~/.dsh/bot/workspace/tools/zotero_import.py`，分类挂 `学习/二组/…`。

## 二、目录提取三级级联（核心）

**目标：能到几级就到几级，最深层一定要到。** 不要因为书签只有章级就停手。

### 1) PDF 内置书签

```python
import fitz  # PyMuPDF 1.26.5 本机已装
doc = fitz.open(pdf)
toc = doc.get_toc()          # [[level, title, page], ...]
```

《口腔修复学》实测只有 21 条章级（无节），**不够用**，继续下一级。但书签里的「目录」条可给出目录页范围。

### 2) 目录页文字层

定位目录页：夹在「目录 / Contents」与正文第一章之间的页；或按书签中「目录」页往后数。本次是 PDF 第 18–25 页（0-based `doc[17]`–`doc[24]`）。

```python
for i in range(17, 25):
    text = doc[i].get_text("text")
```

先存原件到 `_work/<书名>-toc-raw.txt`，**再**清洗。清洗规则：

- 按全角/半角点线（`．．．` `.....` `……`）切分「标题」与「页码」；切不出来时页码写 `null`
- 折行：只在下一行明显是上一行续文（无编号、无点线、无页码）时拼接；拿不准就保留两行并在 notes 里标出
- OCR 误字表（本次实测）：`拾→𬌗`、`颗/颐/颜/颇/颠/颖/频→颞`、`全属→金属`、`洞拾→调𬌗`、`间题→问题`、`第一农→第一章`、`日求→目录`
- 英文副标题被拆散（如 `Introdu cti on`）能修就修，修不了保留原文并标注
- **绝不猜页码、绝不补不存在的标题**

### 3) 目录页是扫描图时

本机 `tesseract` / `ocrmypdf` / `pdftotext` / `mutool` **均未安装**，不要假设它们存在。

可选路径：
- 首选：让用户在 Zotero 里先 OCR 好 PDF（本次就是用户 OCR 后文字层可读），再走第 2 步
- 备选：macOS 15.8 自带 Vision 框架 + `swift`（均在位，但**本 skill 未实测**）。用 `VNRecognizeTextRequest` 逐页识别，需自行写 Swift 小工具；不要把它当成已验证命令
- 不要因为「本机没有 OCR 工具」就降级为只提 1 级目录

## 三、层级重建规则

按原书编号判定 level，不做「看起来像」的自由发挥：

| 编号形态 | level |
|---|---|
| 篇 / 章 / 第X章 | 1 |
| 节 / 第X节 | 2 |
| 一、二、三、 | 3 |
| （一）（二）… | 4 |
| 1. 2. / （1）（2） | 5 |

允许书里没有某一级（直接从章跳到 1.），**按实际编号的相对深度记 level，不强制补齐**。编号本身保留在 title 里（用户要照原书背）。

输出 JSON：

```json
{
  "book": "口腔修复学",
  "edition": "第3版（周永胜 主编，北京大学医学出版社 2020）",
  "stats": {"nodes": 0, "max_depth": 0},
  "chapters": [
    {"title": "第一章 绪论", "level": 1, "page": 26, "children": [
      {"title": "第一节 …", "level": 2, "page": 26, "children": []}
    ]}
  ],
  "notes": "OCR 修复过哪些、哪些页码存疑"
}
```

页号拿不到写 `null`。不要把「目录」页本身当节点。

## 四、生成网页数据

```bash
python3 scripts/build_study_site.py \
  --toc /Users/a997/Documents/学习记录/二组/口腔修复学学习站/toc.json \
  --slug oral-prosthodontics \
  --library /Volumes/NAS/WebDAV/lr/study \
  --template /Volumes/NAS/WebDAV/lr/study/oral-prosthodontics/index.html
```

脚本做四件事（只写文件，不改服务）：

1. 校验 toc.json（节点数、最大深度、唯一 slug、空标题/OCR 残留）
2. 写 `<library>/<slug>/toc.js`（`window.BOOK_TOC = …`）
3. 从 `--template` 复制 `index.html`（**不要从旧的单书版根目录模板复制**，它可能是老版）
4. 更新 `<library>/books.json`（按 slug upsert，不动其他书）

**多书进度隔离**：前端 `LS_PREFIX` 与服务端进度 key 目前按目录节点层级编号（`0.1.2` 这种）。换书或换目录结构后**必须换命名空间/清一次进度**，否则不同书的进度会串。这个改动在前端/API 侧，不在本脚本里。

## 五、部署与验证

文件放在 NAS 静态目录即生效；`file_server` 读目录，**不需要改 Caddy、不需要 reload**：

```bash
curl -s -o /dev/null -w '%{http_code}\n' \
  "https://play.mossdock.autos/$(python3 -c 'import json;print(json.load(open("/Users/a997/Documents/Codex/mossdock-homelab/site.local.json"))["play"]["path_secret"])')/lr/study/<slug>/index.html"
```

期望 `200`。IPv6 域名同路径再测一次。

## 六、登录进度（不用重建）

`stacks/study-api/` 容器已上线：Python 标准库 + SQLite，数据在 `/Volumes/NAS/Apps/study-progress/study.db`；接口 `register / login / logout / me / progress(GET|PUT)`；Caddy 同源反代 `/<play_secret>/lr/study/api/*` → `study-api:8000`，**该块必须在 `/lr/*` 静态块之前**。

换书不要动 API。只改 `toc.js`，并确认进度 key 已按 slug 隔离。

## 质检清单（交付前逐项过）

- [ ] 节点总数、最大深度、各深度节点数写进回复
- [ ] 从目录页抽查 5 处对照原文（标题文字 + 页码）
- [ ] 没有「目录」页本身当节点；没有编造的标题/页码
- [ ] 常见 OCR 误字已清；剩余存疑项在 `notes` 里列明
- [ ] `toc.js` 里 `window.BOOK_TOC` 可被浏览器解析（`node -e` 或直接看）
- [ ] URL 两个域名都 200
- [ ] 文件里没有 play_secret、Zotero key、任何密码

## 踩坑清单

- **目录页是扫描图**：先确认文字层；没有 OCR 工具就让用户先 OCR，别猜目录
- **书签只有 1 级**：不能停，继续从目录页文字层提更深层级
- **OCR 点线/折行**：按点线切标题与页码；折行拿不准就分两行，不硬拼
- **单文件 bind mount 换 inode**：用 Python `write_text` 改 `stacks/edge/Caddyfile` 会让加速器容器报文件不存在；要么原地改写保持 inode，要么改完 `docker restart`。IPv6 那份挂的是目录，没事
- **render 漂移**：用户手改过 ipv6 的 play 端口（11503）和 cloudflared 的 dav4 域名。跑 `render.py` 前先备份并 diff，冲掉就恢复
- **slug 冲突**：`books.json` 按 slug upsert；中文书名不要直接当 slug，用短横线小写英文
- **play_secret 泄露**：只在命令里从 `site.local.json` 读，不落盘、不写文档
- **进度错位**：换书/换目录结构后层级编号变了，旧进度对不上；换命名空间或清一次
- **Cloudflare 缓存**：`play.mossdock.autos` 走 CF 隧道，`toc.js` 这类静态文件会被 CF 缓存旧版（`dav6.mossdock.autos` 直连则是新的）。更新 toc.js 后要在 `index.html` 的 `<script src="toc.js?v=...">` 版本号上加一档，否则用户看到的还是旧目录。`books.json` 已带 `?t=Date.now()`，不受影响
- **标题里的 OCR 重复前缀**：如「一、一初诊」「一、一主诉」「一、一𬌗架」「一、一调𬌗」，去掉重复的那个「一」；但注意别过度清洗——「一、一般口腔临床检查」的「一般」是词本身，不能删

## 关联

- Anki 牌组模板：`scripts/make_anki_deck.py`（`docs/LEARNING_LIBRARY.md`）
- 学习库架构：`docs/LEARNING_LIBRARY.md`、`docs/ARCHITECTURE.md`
- 用户偏好：每次汇报带进度条与 ETA；交付物里的链接必须可点开
