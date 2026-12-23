---
name: marginnote-sync
description: 在 MarginNote 5 与学习站之间同步「目录脑图 + 黄色名词解释卡 + 简答题卡片」。覆盖 MN5 本地 SQLite 字段映射、卡片颜色编码、按内容分根的多脑图结构、生成可被 MN5 导入的 .marginnotes 整体库、从本地库只读导出 JSON、以及冲突与回滚策略。当用户说「MN 整体库」「在 MarginNote 里编辑并同步到网站」「把学习站的目录/卡片导入 MN」时使用。
---

# MarginNote 5 ↔ 学习站同步

## 何时用

- 用户要在 MN 里编辑学习站生成的目录/卡片，并让网站读到编辑结果。
- 要把 Zotero 书生成的目录 + 题库打包成一个 MN 可导入的整体库。
- 不适用：MN 版本 3/4（字段可能不同）、iPad 端（本机实测只覆盖 Mac 5.0.4）。

## 本机环境（实测）

- `/Applications/MarginNote 5.app`，5.0.4，bundle id `QReader.MarginStudy.easy`
- 沙盒库：`~/Library/Containers/QReader.MarginStudy.easy/Data/Library/Private Documents/MN4NotebookDatabase/0/MarginNotes.sqlite`（含 `-wal/-shm`）
- 样例导出：`Data/tmp/引导：你的第一个实验(2026-03-10-21-38-26).marginnotes`
- 插件目录：`Data/Library/MarginNote Extensions/`（已有官方 `mn.guide`，证明 addon 机制可用）

## 产出

- `<学习站>/mn/<slug>.marginnotes`：可导入的整体库
- `<学习站>/mn/README.md`：用户导入步骤
- 同步 JSON：由 `scripts/mn_sync_watch.py`（Scriber 维护）写 `/Volumes/NAS/Apps/study-progress/mn/<slug>.json`
  - watcher 轮询间隔默认 **60 秒**（`--interval` 可调；原 10 秒太频繁）；版本库/同名旧本清理是低频维护，默认每 **600 秒** 且只在 MN 未运行时做（`--maintenance-interval`）。`study_outline_sync.py` 默认也 60 秒。

## 一、MN5 字段映射（实测，类型语义为推断）

| 字段 | 含义 |
|---|---|
| `ZTOPIC.ZTOPICID / ZTITLE / ZLOCALBOOKMD5 / ZBOOKLIST` | 笔记本 ID、标题、主文档 md5、关联文档列表（`\|` 分隔） |
| `ZBOOK.ZMD5 / ZPATH / ZFILE` | 原书 PDF 的 md5/路径/文件名；标题在 `ZBOOKCONFIG.ZTITLE` |
| `ZBOOKNOTE.ZNOTEID` | 卡片/节点 UUID（跨表引用用这个） |
| `ZBOOKNOTE.ZTYPE` | 3=文档页文本框、4=脑图组、7=摘录卡、256=脑图节点（推断） |
| `ZNOTETITLE / ZHIGHLIGHT_TEXT` | 标题、正文/定义 |
| `ZSTARTPAGE / ZENDPAGE` | 页码定位；>60000 是文本框特殊编码 |
| `ZMINDPOS` | 脑图坐标 `x,y;;;width,height` |
| `ZMINDLINKS` | 在 `ZBOOKNOTE` 上是该节点的**直接子节点 noteId 列表**（`\|` 分隔；Coach 用样例主 topic 验证 39 notes/34 边/5 根/深度 3/无多父）。在 `ZTOPIC` 上是导入器决定导入哪些节点的全量列表，必须写全部 noteId，否则导入后 0 节点 |
| `ZGROUPNOTEID / ZCHILDMAPNOTEID / ZZINDEX` | 层级线索；`ZZINDEX` 高位 `0x1000xxxx` 疑似层级编码，未完全逆向；`ZCHILDMAPNOTEID` 在 `.marginnotes` 导入时会被 MN 清空（离线子脑图格式见调研报告第 17 节） |
| `ZHIGHLIGHT_STYLE` | 卡片颜色：`mbooks-annotation<fillType><colorIndex+1 的十六进制>`。实测 `2f`=默认淡紫，`20`=黄色填充（Light Yellow）；1=Light Yellow…5=Bright Yellow…16=Light Purple（App 二进制色表） |
| `ZNOTE_DATE / ZHIGHLIGHT_DATE` | Core Data 绝对秒，可用于冲突判断 |

## 二、生成整体库

统一生成器用 homelab `scripts/mn_build.py`（本 skill 的 `scripts/build_full.py`/`mn_proto.py` 保留作历史原型）：

```bash
python3 /Users/a997/Documents/Codex/mossdock-homelab/scripts/mn_build.py \
  --slug oral-prosthodontics --out /tmp/study-sync-build/oral-prosthodontics.marginnotes
python3 /Users/a997/Documents/Codex/mossdock-homelab/scripts/mn_build.py \
  --slug dental-materials --out /tmp/study-sync-build/dental-materials.marginnotes
```
- **默认带图（2026-12-23 19:10 起，v5 配方）**：`build()` 与 `build_from_mn()` 对配置了 `materials` 的书（牙科）默认写物质卡图片（产品 JPEG 自动转 PNG）；`--no-media` 可显式关；口腔无 materials 配置不受影响。详见文末「v5 配方并入 mn_build.py」。

- 模板固定用 `~/Library/Application Support/study-sync/mn_template.marginnotes`。从样例复制 SQLite，改 topic 标题/ID、清空旧链接字段；卡片标题**不带类型前缀**（名词卡=名词本身、简答卡=题干本身；新导入本里卡片可能是 `ZTYPE=256`，不上 `ZTYPE=5`，watcher 按所在子脑图根「名词解释/简答题」判定类型）；`finish_links()` 按 toc 父子写每个节点的 `ZMINDLINKS`，最后把全部 noteId 写回 `ZTOPIC.ZMINDLINKS`。**2026-12-23 起 `build()` 默认 `skip_toc=True` 不写目录（`--with-toc` 才是旧手写模式）**：目录改由 MN 原生「转化成脑图」从 PDF 书签生成（见本文「目录 → 转化成脑图」节）。
- **内容结构（2026-12-18 已验证，最终方案）**：目录章节的根节点保持原样（主脑图）。名词解释/简答题各自作为一个 **MN 子脑图**：根节点「名词解释」「简答题」的 `ZZINDEX = 0x08000000 | 序号`（即 134217729/134217730，bit 0x08000000 = 子脑图根），所有对应卡片用 `ZMINDLINKS` 挂在该根节点下（父子链接），不再作为根级散卡。导入后 MN 把根节点变成 `ZTYPE=1`，在顶部「主脑图」下拉里出现「简答题 / 名词解释」可切换；主脑图下拉截图与源码依据见调研报告第 18 节。以后改结构只需保持 `CHILD_MAP_BIT` 根 + 子卡父子关系。
- **注意**：`build_from_mn()`（Zotero 回写快照）也必须给这两个根写 `CHILD_MAP_BIT`；`mn_sync_watch.py` 跳过纯分组根不进网站目录/题库，所以两边结构一致。
- **框成整体**：通过子脑图根挂全部同类型卡片实现“一个整体”，卡片不再散落成根级节点；真正的 MN “框选/成组” 字段（`ZGROUPNOTEID` 0x400 位）尚未验证，未采用。
- **颜色**：名词解释卡 `ZHIGHLIGHT_STYLE='mbooks-annotation20'`（黄色）；简答卡和目录节点保持模板默认 `mbooks-annotation2f`（淡紫）。颜色只由该字段决定，不用改 `ZNOTES` bplist 或 `ZHIGHLIGHT_PIC`。
- **关键坑（四组实验定位）**：`Z_ENT` 必须为 ZTOPIC=11 / ZBOOKNOTE=5；`ZTOPIC.ZMINDLINKS` 留旧 ID 会导致 0 节点；**`ZBOOKNOTE.ZBOOKMD5` 为空会让 MN 只导入 topic、丢掉全部 notes**。还须补齐样例结构字段 `ZMINDCLOSE/ZUSNFTS/ZUSNPROPERTIES=0`、`ZENDPOS/ZSTARTPOS`、`ZHIGHLIGHT_STYLE`、`ZMEDIA_LIST`，并更新 `Z_PRIMARYKEY.Z_MAX`。缺 `ZBOOKMD5` 的实验复现 0 notes。模板路径含空格，`sqlite3.connect` 不要用 `file:...?mode=ro` URI（会打不开），直接传路径。
- v5 起层级用真实父子 `ZMINDLINKS`，标题干净无前缀；卡片不混入目录树。

## 三、导入与验证

1. `open -a "MarginNote 5"` 打开 MN 后 `open -a "MarginNote 5" /tmp/study-sync-build/<slug>.marginnotes`：MN 会自动把 topic + notes 导入主库（实测 8–15 秒内出现新本，无需点确认）。同名导入是**新建一本**，不会覆盖旧本。**不要在同一个文件/同标题重复触发两次 open**，否则可能弹「替换/合并/取消」对话框；一旦弹框，先点取消并确认 MN 不在菜单/弹窗状态再重试。导入后等 10–30 秒，关 MN（确认进程消失），watcher 会自动删除旧同名本（保留 ZDATE 最新且 789/1775 等有内容的一本；示例本/引导/BOOKMARKS 不动），也可手动运行 `python3 scripts/mn_duplicate_cleanup.py`；再回读核对。
2. 从主库副本读回验证：
   ```bash
   python3 scripts/mn_proto.py read --db <MarginNotes.sqlite副本> \
     --topic-title '口腔修复学（学习站同步）' --out /tmp/export.json
   ```
3. 复制主库时**连同 `-wal/-shm` 一起复制**，否则读到过期数据。

## 四、同步方向

- **MN → 网站**：只读复制本地库 → 解析指定 notebook → 写同步 JSON → 网站读取。用户编辑保存后 WAL 更新触发增量。
- **网站 → MN**：重新生成 `.marginnotes` 并导入（手工确认）。全自动需 addon：官方 API 有 `writeJSON` / `readJSON` / `fetch(POST JSON)` / `MbBookNote.createWithTitle` / `addChild`；未签名插件有安全警告。

## 五、冲突与回滚

- 每条记录带 `updatedAt` + `source`（`marginnote` / `web`）；同节点两边都改默认较新者胜，旧版留 `.bak-<timestamp>`。
- 删除用墓碑，7 天后清理；每日快照到 NAS。
- 首次接入以 MN 为准（用户确认后全量覆盖）。

## 六、坑

- MN 导入会**新增**笔记本，重复导入会产生多个同名笔记本。watcher 现在每轮在 MN 未运行时调用 `scripts/mn_duplicate_cleanup.py`：对匹配书名的同名本只保留 ZDATE 最新且有内容的一本，删掉其余（先备份到 `/tmp/mn_dup_cleanup_backup/`，不动示例本/引导/BOOKMARKS），日志 `/tmp/mn_duplicate_cleanup.log`。
- 不要把 `play_secret` / Zotero key / LLM key 写进同步 JSON 或文档。
- 测试时只在 `/tmp` 生成文件，**不要写用户主库**；备份主库先。
- `python3 -m py_compile` 与从 staged 文件读回是低成本的导入前自检。

## 关联

- `skills/zotero-book-study/`：书 → 学习站完整 SOP
- `skills/definition-extraction/`：正文定义句抽取
- 实测报告：`~/Documents/学习记录/二组/_work/MarginNote互通调研.md`

## PDF 文档绑定与摘录（2026-12-19 实测）

- 快照生成器 `scripts/mn_build.py` 的 `build()` 与 `build_from_mn()` 都会写 PDF 绑定：`ZBOOK(ZFILE,ZMD5,ZMD5LONG,ZPATH='')`、`ZBOOKCONFIG(ZMD5,ZMD5LONG,ZTITLE=PDF stem)`、`ZTOPIC.ZLOCALBOOKMD5=ZMD5LONG,ZTOPICFLAGS=0,ZSYNCMODE=0`；每条 note 写 `ZBOOKMD5=ZMD5LONG`、`ZSTARTPAGE/ZENDPAGE`（1-based）、`ZSTARTPOS/ZENDPOS`（`x,页高-y` 左下原点）、`ZHIGHLIGHT_TEXT`（目录=标题；卡片=quiz 的 evidence/原句，PyMuPDF 在该页找 bbox，找不到就缩短窗口或框页首行）、`ZMINDPOS=';;;900.000000,0.000000'`。层级仍用 `ZMINDLINKS`，名词解释/简答题根保持 `ZZINDEX=0x08000000|i`。
- **正文/摘录分字段**：答案/说明在 `ZNOTES_TEXT`，PDF 摘录在 `ZHIGHLIGHT_TEXT`；`mn_sync_watch.py` / `manual_sync.py` 的 `note_text()` 只取 `ZNOTES_TEXT`（绝不能回退到 `ZHIGHLIGHT_TEXT`，否则目录节点全被当卡片：口腔会从 232 卡变 1773 卡）。`build_book` 输出 node `highlight`、card `evidence` 供重建。
- **大 PDF 的 MN MD5**：MN 对 >100MB PDF 的文档 ID（侧车 `Data/Documents/.<pdf>.md5` 的 64 hex，= `ZBOOK.ZMD5LONG`）不等于文件 MD5×2（小文件才相等）。`pdf_meta()` 必须优先读侧车，其次内置两本映射：标准 md5 `0344925e1e5e33cba96e3778977dde9c`→`74151778f940cf94ee57d6444a90e73637b8f7a7f948fcd770ff8e2a6addebca`；`08c78ea3569e5771099641af113b046f`→`7239dac006e19049f891688159aff4d5183b4e49df760c7537ad8f755625143d`。`ZMD5`=长 ID 前 32 位。用标准 md5 的后果：导入后「文档」标签为空。
- PDF 本体必须复制到 `~/Library/Containers/QReader.MarginStudy.easy/Data/Documents/<PDF 文件名>.pdf`；`manual_sync.py` 自动从 `~/Zotero/storage/*/*.pdf` 或已有 MN 文档找并复制（另一台电脑需先在 Zotero 打开 PDF 附件下载）。`mn_build.py` 读 `BOOKS[slug]['pdf']`。
- 实测：口腔 1775 notes（1541 目录+2 子脑图根+232 卡）、牙科 789 notes（474+2+313）；黄卡 186/235；带位置 1773/787；主题 `ZLOCALBOOKMD5` 与 `ZBOOK`/`ZBOOKCONFIG`/每条 note `ZBOOKMD5` 对齐。导入后 watcher 重建快照并回写；本机附件与 WebDAV zip/prop md5 一致（口腔 `131f3a…`、牙科 `aff1c0…`）。
- 未验证：摘录在 UI 里点开能否跳到对应 PDF 页/高亮；另一台电脑对新的大 PDF 首次如何生成侧车 ID（可先让 MN 打开该 PDF 一次，或补映射）。


## 卡片标题与 PDF 出处定位（2026-12-19 修）

- 名词解释卡与简答卡标题都不带类型前缀（2026-12-23 完成去「简答：」：口腔 46 / 牙科 78 改标题后重开校验；`mn_build.py` 的 `build()` 与 `build_from_mn()` 均已去掉 `简答：` 前缀）。`mn_sync_watch.py` 靠父节点所在子脑图根判定 term/short，不依赖标题前缀。
- `PdfLocator.locate(..., search_all=True)`：原 page 找不到摘录时，先在全 PDF 归一化文本中查 evidence（全精确→20/12/8 字前缀→12/8 字滑窗步长 4，命中后就近原页），再在原页/全页取 bbox；`_locate_for_page` 用于目录节点。`build_book` 解析卡片的 `ZSTARTPAGE` 现在用重定位后的页。
- 两本主库 545 张卡（口腔 232、牙科 313）全部重算：545 matched、545 更新、261 张卡页码改变；`ZSTARTPAGE/ZENDPAGE/ZSTARTPOS/ZENDPOS/ZHIGHLIGHT_TEXT` 已写入 MN 主库。快照/本机附件/WebDAV zip 最终 md5：口腔 `9d06620a51c7ac3d19bad6ab739329c8`，牙科 `504fae471a6b3dfa09b1cde0b18402ef`。
- UI 已见：口腔 PDF 跳到第 403 页，`种植修复体邻接触丧失` 的摘录文字黄色高亮在正确位置（截图 `~/Documents/学习记录/二组/_work/mn_highlight_p403.png`）。
- 操作前备份：`~/Documents/学习站同步备份/20261219-103941-mntitle/`（去前缀前）、`~/Documents/学习站同步备份/20261219-105705-mncoords/`（重算坐标前）。

## 卡片背面解释（黄色摘录 note + 卡间链接，2026-12-19 已落地）

- 每张 term/short 卡下挂一条解释 note：`ZNOTETITLE='解释：'+q`（q 不带「简答：」前缀）、`ZTYPE=256`、`ZNOTES_TEXT=a`、`ZHIGHLIGHT_STYLE='mbooks-annotation20'`（黄）、`ZCHILDMAPNOTEID` 复制所属卡的子脑图根 noteID、父节点=卡（写入卡的 `ZMINDLINKS`）。卡片 `ZNOTES_TEXT` 末尾追加 `[解释](marginnote4app://note/<EXNOTEID>)`。
- 定位分三档（`locate_explanation`）：`a` 全文原样命中（level=a）；`a` 不中则 `evidence`/`source_sentence` 全文原样命中（level=evidence，黄高亮证据原句，note 正文仍为 a）；都不中（口腔 9 张：聚合度/支托/解剖式牙/非解剖式牙/支持/早接触/缺牙间隙/即刻修复等）只建 note 写卡片所在页、不写坐标不硬造高亮。
- 正式两本结果：口腔 232 张（a 112 / evidence 111 / 未定位 9）；牙科 313 张（a 105 / evidence 208 / 未定位 0）；共 545 条解释 note。
- 落库方式：直接更新 MN 主库（先备份 + 退出 MN + 事务写入 + integrity_check；重启 MN 后验证），保留原目录节点与两本结构；watcher 新代码 `explains` 解析并通过 `build_from_mn` 重建快照回写 Zotero+WebDAV。**注意直接改 MN 库前必须退出 MarginNote**。
- 两个已修 bug：`mn_sync_watch.py` 与 `manual_sync.py` 中 `if 'marginnote4app://' in content` 会把带解释链接的卡片正文整段清空，已改为仅 `startswith('marginnote4app://')` 才清空；`build_book` 入口参数是 topic id 列表（传字符串会空解析）。
- 验证：NAS `mn/*.json` 中 `explains` 为 232/313，cards 的 `explainId` 全覆盖，`a` 空 0；MN UI 可见子脑图下拉出现「简答题/名词解释」，卡片列表显示「解释：…」卡，口腔名词解释子脑图有大量黄色解释卡。
- 备份：`~/Documents/学习站同步备份/20261219-131820-explain-live/`（写库前）。
- 仍未做/未验证：UI 里点击解释卡的跳转与黄高亮截图（下一步可按需验证）；解释卡在卡片列表中以独立卡片显示符合 MN 原生行为。

## 重开后退色修复、整本重建与幽灵本清理（2026-12-19 收尾实测）

- **现象**：直接往已有正式本写 `ZTYPE=256` 的解释 note 且 `ZHIGHLIGHT_STYLE='mbooks-annotation20'`，退出重开 MN 后 232/313 条解释 note 全部变回 `mbooks-annotation2f`（淡紫）；名词卡保持 20。
- **修法（实测保住 20）**：不要只给旧本补字段；用 `mn_build.py` 重新生成全新 `.marginnotes`（新 topic + **全新 UUID**，解释 note 以子节点挂在卡片 `ZMINDLINKS` 下）后整体导入，重开多次后仍保持 20。`build_from_mn` 已改为不沿用 JSON 里解释 note 的旧 `ZNOTEID`（会与旧本碰撞）。
- **无标题占位根**：watcher 导出的节点树可能缺少无标题父节点（牙科「目录」根，`title=''`），`build_from_mn` 现在对缺失 parent id 补 `{'title':'','parent':None,'highlight':'目录',...}` 占位节点（节点 474→475）；JSON/网站仍保持 474。
- **幽灵本清理**：只用 SQL 删除 `ZTOPIC/ZBOOKNOTE` 后，学习库网格仍出现已删本（「牙科修复材料学（颜色重建）」「颜色测试」）。根因是 `Library/Private Documents/MN4NotebookDatabase/0/mindbooks_uistatus.mdb`（NSKeyedArchiver 二进制 plist）的 `TopicStatusMap` / `MindMapScrollPosEx` 等字典里残留旧 topic UUID；删 `MNFTS0005.sqlite` 索引无效。修法：先备份该 plist、退出 MN，用 Python `plistlib` 遍历 NSKeyedArchiver 所有 `NS.keys/NS.objects` 字典删除含旧 UUID 的条目，重开 MN 后学习库只剩 3 本（口腔/牙科/引导）。示例脚本思路见本轮记录；删除任何库前先备份并确认。
- **UI 点验（已通过）**：学习库打开「口腔修复学（学习站）」→ 右侧列表搜索「比色」→ 黄色「解释：比色时医师的眼睛先注视蓝色背景有什么作用?」卡 → 点击弹出「文档位置：周永胜 等 - 2020 - 口腔修复学 第3版 / P103」→ 点击后 PDF 跳到 103/502，对应原句黄色高亮。截图存 `~/Documents/学习记录/二组/_work/mn_ui_verify_20261219/final_ui4..6.png`。卡背 `marginnote4app://note` 链接的点击仍未验证。
- **最终快照 md5（2026-12-19 15:32）**：口腔 `c2c8644d103c41504627e7f0ec59b783`（Zotero 附件 `2F2DKQUQ`），牙科 `fa8eda937b4308f9ba584c61290ed2a2`（`9FXTY7VQ`），WebDAV 同步 md5 一致。Zotero 未开时 `syncTriggered=False`（System Events 找不到 Zotero 窗口），附件文件仍写入成功；打开 Zotero 后手动同步或等下一次触发。
- **本轮备份**：`~/Documents/学习站同步备份/20261219-150440-colorfix-predelete/`、`...-clean-testdocs/`、`...-fts-ghostfix/`、`...-uistatus-ghost/`。

## 卡片去「简答：」前缀（2026-12-23 实测）

- 用户硬性偏好：学习站与 MN 卡片标题一律不带类型前缀（名词卡=名词本身，简答卡=题干本身，不写「名词：」「简答：」「名词解释：」）。
- 改法（沿用 12-19 已验证的安全 patch 流程）：备份 MN 主库（`~/Documents/学习站同步备份/20261223-130031-prefix/`）→ `osascript -e 'tell application "MarginNote 5" to quit'` 等到进程退出 → 事务里 `UPDATE ZBOOKNOTE SET ZNOTETITLE=substr(ZNOTETITLE,4), ZNOTE_DATE=?, Z_OPT=Z_OPT+1 WHERE ZNOTETITLE LIKE '简答：%'`（口腔 46 + 牙科 78，共 124）→ `integrity_check` → `open -a "MarginNote 5"`。前缀「简答：」占 3 个 UTF-8 字符，SQLite `substr(s,4)` 正确去掉。**重开 MN 后不要立即写库，先复制库确认标题被保留。**
- 脚本：`mn_build.py` 第 502 行 `title = x.get('q','')`、第 608 行 `prefix = ''`；`mn_sync_watch.py` 仍保留旧前缀兼容剥离（读取时兼容旧 JSON/旧文本，不产生新前缀）。
- 验证（2026-12-23 13:02）：MN 主库 简答：标题 0 条；口腔 2007 / 牙科 1103 笔记数不变；`annotation20`（名词卡+解释卡）与 `annotation2f` 数量不变；`--once` 后 NAS `mn/*.json` 前缀 0、cards 232/313（short 46/78）；Zotero 附件与 WebDAV zip 已更新（口腔 `2F2DKQUQ` md5 `3771791071fc88ee39cd0467c609e499`，牙科 `9FXTY7VQ` md5 `20d010504cae0bc41018f303ba99abb6`）；Zotero 未运行所以 `syncTriggered=False`，附件落盘成功。
- 网站侧：`/Volumes/NAS/WebDAV/lr/study/` 与 `~/Documents/学习记录/二组/` 源站无任何「简答：」字样（题目标题本来就无前缀）。**注意**：git 里本次只提交脚本+skill；不要误提交 `stacks/edge/*.bak-*` 等无关未跟踪文件。

## 目录 → 转化成脑图（MN5 原生，2026-12-23 实测；两本正式本已切换）

- 入口：打开 PDF → 顶部「打开的书」图标（不是页+放大镜）→ 目录视图 → 面板底栏左侧 `…` →「折页 / 转化成脑图 / 重置目录 / AI 拆书」→「转化成脑图」→ 弹窗「你确定将目录树导入脑图么？」→ 是。
- 测试本（6 页 8 书签）结果：新增 1 个根 `ZTYPE=256,ZZINDEX=4096,ZNOTETITLE=文档名,ZHIGHLIGHT_STYLE='mbooks-annotation2',ZRECOGNIZE_TEXT='{"mapConfig":{"layoutMode":100}}'` + 8 个目录节点 `ZTYPE=6,ZZINDEX=20480,ZHIGHLIGHT_STYLE=NULL,Z_OPT=3,ZSTARTPAGE=ZENDPAGE=书签页,ZMINDLINKS=子节点UUID|...`（叶子为 NULL）；`ZTOPIC.ZMINDLINKS` 追加根；`ZTOPIC.ZFORUMOWNER.bookGroupNotes[docmd5×2]` 写入 `noteid`（根）、`tocEntrySources`（每节点 UUID→anchor/level/path/title）、`tocNoteIds`。再点一次无新增（幂等）。MN 5.0.4 没有 `ZTOCENTRY` 表，别按它校验。
- **正式本切换流程（12-23 跑通）**：退出 MN → 备份主库 + uistatus + JSON + Zotero 附件（`~/Documents/学习站同步备份/20261223-1435-native-toc/`）→ `python3 scripts/mn_build.py --slug <slug> --out /tmp/.../<slug>-native.marginnotes`（默认不写目录，只有卡片 + 名词解释/简答题/物质子脑图根）→ `open -a "MarginNote 5" <快照>` 得新本（新 ZTOPICID）→ 验证新本后退出 MN，SQL 删旧同书本（ZBOOKNOTE by 旧 ZTOPICID + ZTOPIC + `mindbooks_uistatus.mdb` plist 里含旧 topic UUID 的键值对；`/tmp/scriber_20261223/native/clean_old_topic.py <旧UUID> <label>`）→ 重开 MN → 在 MN 里点一次原生「转化成脑图」。
- **两种落点**：口腔重建后停在主脑图，MN 新建 4096 根，1543 节点全部正确（16 个一级章、层级 16/126/324/609/468，DFS 顺序与 PDF 书签完全一致）。**若当前停在某个子脑图**（牙科停在「物质」），MN 不建新根，而是把 21 个章节点 `ZMINDLINKS` 直接混进「物质」根、`bookGroupNotes.noteid` 指向「物质」根、目录节点 `ZZINDEX=16384`（不是 20480）。修复（退出 MN、备份后 SQL，见 `native/oral` 同法）：新建根 `ZTYPE=256,ZZINDEX=4096,ZNOTETITLE=PDF stem,Z_OPT=3,ZHIGHLIGHT_STYLE='mbooks-annotation2',ZRECOGNIZE_TEXT='{"mapConfig":{"layoutMode":100}}'`；把章节点从物质根 `ZMINDLINKS` 移出、按原顺序挂新根；物质根只留 83 张物质卡；`bookGroupNotes[md5].noteid` 改新根；`ZTOPIC.ZMINDLINKS` 追加新根；`Z_PRIMARYKEY.Z_MAX` 跟到新最大 PK；`integrity_check`；重开 MN 的脑图应显示 新根→21 章。修复后目录节点保持 `ZZINDEX=16384` 即可（MN 认父子结构）。
- **watcher 判目录必须加条件**：`ZTYPE==6` 一码两用（旧版物质卡也曾是 `ZTYPE=6`、无 `ZSTARTPAGE`、annotation22），所以 `toc_nids = {ZTYPE==6 且 ZSTARTPAGE is not None}`；`ZZINDEX` 16384/20480 都接受，别锁 20480。顶层节点的 parent 是目录根 note（4096），非目录节点但会被当卡，须在输出时置 `parent=None`（`if pid in toc_roots: pid=None`）；toc 顺序取父节点 `ZMINDLINKS` 顺序。`toc_roots` 同时用于排除该根不进 nodes/cards。
- **验证**：口腔 1543/1543 全一致（title/level/page 多重集与 DFS 序列）；牙科 474 对 473（多重集差 1 条末尾分号：MN 存 `调配,尸呐`，PDF 书签 `调配,尸呐;`）——MN 对书签标题会去尾分号，别当丢条。`build_from_mn` 对原生 JSON 的 roundtrip 已测：口腔 2010 notes（1543 目录+467 组/卡/解释，大小 4665344）、牙科 1187 notes（474+713，大小 3940352），与写回快照一致；快照根 = 4096 根 + 组根（口腔 2 组：名词解释 `0x08000001`、简答题 `0x08000002`；牙科 3 组含物质），`toc` 节点 index 20480。
- **返校**：`mn_sync_watch.py --once` 后 JSON（口腔 1543/232/232 md5 `560a1946…`，牙科 474/396/313 md5 `8656bd84…`）、Zotero 附件（2F2DKQUQ / 9FXTY7VQ 同 md5）、WebDAV zip 同步；网站 API `/study/api/mn/<slug>` 即新树（口腔首 第一章 绪论、末 彩图；牙科首 第一章修复材料的范围和历史、末 印模托盘及记录基托）。详见调研报告 §29。
- 点击工具：`/tmp/scriber_20261223/click2 x y`（Swift CGEvent 先 mouseMoved 再 down/up，逻辑坐标；窗口 (448,76) 偏移）；`osascript` 的 System Events 键盘/粘贴在此环境不可靠。
## 物质卡（材料化学）：网站 tab + MN「物质」子脑图（2026-12-23 实测）

- **数据源**：`~/Documents/学习记录/二组/牙科材料学学习站/materials-cards.json`（20 张，键：name_zh/abbrev/category/summary/in_book_usage/book_chapters/book_pages_printed/pdf_pages/identifiers/properties/images/mechanism/related_terms/sources；卡里**没有** name_en，需从 `materials-candidates.json` 按 id 合入）。
- **网站（权威目录只有 NAS）**：`/Volumes/NAS/WebDAV/lr/study/dental-materials/`，线上 `https://play.mossdock.autos/study/dental-materials/`；`~/Documents/学习记录/二组/牙科材料学学习站/` 只有数据、没有 index.html，别改错地方。发布：生成 `materials.json`（schema `dental-materials/1`，20 张，合入 name_en）+ `assets/materials/`（20 结构式 PNG + 12 产品 JPG，约 1.7 MB）后直接改 NAS 的 `index.html`：tab「物质卡」、卡片网格（中文名+缩写+类别）、分类 chip + 搜索、详情弹层（英文名/缩写/分子式/分子量/CAS/PubChem/SMILES/InChI/结构图/产品图+caption+许可+来源/概要/机制/书内出处 zotero 深链/关联术语/来源）、图片放大、`#materials` 深链、`materials.json?v=` 防缓存。验证：`curl` 出 200（index 65.6 KB、json 81 KB、图片 200），无头 Chrome dump-dom 数 `mat-card`=20；题库过滤 `c.type !== 'material'`（物质卡不进名词/简答题）。
- **MN 子脑图**：`mn_build.py` 新增 `STYLE_MATERIAL='mbooks-annotation22'`（浅蓝，与术语/解释黄区分）、`MATERIAL_ROOT_TITLE='物质'`、`GROUP_INDEX={'名词解释':1,'简答题':2,'物质':3}`、`load_material_cards()/material_title()/material_body()`；`BOOKS['dental-materials']['materials']` 指向 materials-cards.json。`build()` 与 `build_from_mn()` 都建「物质」根（`ZZINDEX=0x08000000|3=134217731`），卡 `index=150000+i`、style=22，不建解释 note；标题「中文名（缩写）」，正文写全字段 + 「结构图 / 产品图见学习站·物质卡：https://play.mossdock.autos/study/dental-materials/#materials」。CLI：`python3 -m mn_build` 无 `--slug all` 批量；用 `build_from_mn(slug, json, out)` 或 `--from-mn JSON`，先写 /tmp 构建验证再导入。
- **流程（12-23 跑通）**：退出 MN → 备份 DB（`学习站同步备份/<时间>-materials/`）→ 用「旧 JSON + 20 物质卡」在 /tmp 构建快照 → `open -a "MarginNote 5" <快照>` 得新本（牙科 Z_PK 76 / 8E17DCAF…，1124 notes=475 节点+78 简答+235 名词+313 解释+3 根；样式 2f 556 / 20 548 / 22 20）→ 退出 MN → 删旧同书本（ZBOOKNOTE/ZTOPIC + 指向测试本的 ZBOOK/ZBOOKCONFIG；toc-test 空本连 md5 a23984… 一起；uistatus plist 里旧 UUID 条目也删）→ 重开 MN 校验（口腔 2007 不变、牙科 1124）→ `mn_sync_watch.py --once`（JSON、Zotero 附件、WebDAV zip）。
- **重要坑（MN 重存漂移）**：全新导入的蓝色物质卡重开 MN 后 `ZTYPE` 由 256→5、正文从 `ZNOTES_TEXT` 漂到 `ZHIGHLIGHT_TEXT`（`ZNOTES_TEXT` 为空）。`mn_sync_watch.py` 必须保留特例：`if not content and t == 'material': content = excerpt or ''`（只对 material），否则同步 JSON 里 20 张卡正文变空。
- **图片**：MN 卡内嵌结构式/产品图未做（实测 `ZMEDIA` 61 条里 38 条是 NSKeyedArchiver bplist，非图片文件，无公开快照格式），按预案卡背写 URL 指向网站；要内嵌得再研究 ZMEDIA 归档格式，别在不了解的字段上试。
- **watcher 常驻**：LaunchAgents `com.mossdock.mn-sync` 在 launchd 里读容器 DB 报 `PermissionError: Operation not permitted`（TCC），不要反复重试；直接 bootout 后在当前会话 `nohup python3 ~/Library/Application Support/study-sync/scripts/mn_sync_watch.py --watch >> /tmp/mn_sync_watch.log 2>&1 &`。改完 homelab 的 `mn_build.py`/`mn_sync_watch.py` 要同步到 `~/Library/Application Support/study-sync/scripts/`（launchd 与手动 watcher 读的是那份副本）。Zotero 没窗口时 `syncTriggered=False`；`open -a Zotero` 后调用 `zotero_mn_writeback.trigger_sync()` 返回 True。
- **细节**：牙科卡背面含 Zotero PDF 深链 `zotero://open-pdf/library/items/WPSDVMPQ?page=N`；截图存 `~/Documents/学习记录/二组/_work/mn_ui_verify_20261223/`（site_materials/site_modal/mn_material_submap/mn_material_fullmap/mn_material_zoom.png）。


## 物质卡 20→83 扩展与易踩坑（2026-12-23 14:06 实测）

- **数据链路**：`materials-cards.json`（83 张，已含全部字段但无 name_en）→ 发布脚本/手工把 `materials-candidates.json` 的 `name_en` 与 `abbrev_or_aliases`（→`aliases`）按 `id` 合入 → 写 `/Volumes/NAS/WebDAV/lr/study/dental-materials/materials.json`（`schema_version:1.0`，`card_count:83`）+ 全量复制 `assets/materials/`（95 个文件，83 个被引用）。图片路径用 `assets/materials/<file>`；页面已是 `fetch('materials.json?v='+Date.now())`，图片 src 追加 `?v=20261223b` 即可破缓存。
- **重建命令**：`python3 ~/Documents/Codex/mossdock-homelab/scripts/mn_build.py --slug dental-materials --out /tmp/scriber_20261223/dental-83.marginnotes` → 输出「nodes=474 cards=313 materials=83」整本 1186 notes（新增本 Z_PK=78 / ZTOPICID 80818EE0-CFB5-438E-9437-018358A9858A）。重开 MN 后校验：牙科 annotation20 548（235 名词+313 解释）/ annotation22 83 / annotation2f 555；口腔 68 仍 2007；`mn_sync_watch.py --once` → cards 396（235/78/83），watcher writeback md5 `f51fbfadc8eee02ad2a1dae1375b157d`，Zotero 9FXTY7VQ 与 WebDAV `.prop` hash 同步。
- **删旧本/删测试本的正确做法（13:20 只删 DB 不够）**：只删 `ZTOPIC/ZBOOKNOTE/ZBOOK/ZBOOKCONFIG` 后，MN 每次启动仍会从 `mindbooks_uistatus.mdb` 的 stale 状态复活测试本：`TopicStatusMap`/`BookViewStatus` 里 key `CBDAE0FB-E98F-4777-8A22-A0F65091CB35` → md5 `a23984…`（toc-test），`MindMapScrollPosEx` 里同前缀键，以及 `Documents/toc-test.pdf`+`.toc-test.pdf.md5`。彻底清理 = DB 删 md5 `a23984…` 与标题 toc-test 的行 + 删 Documents 里 PDF 与侧车 + 备份并改 plist（用 `plistlib.UID` 解引用 NS.keys/NS.objects，删键/值含 `a23984…`/`CBDAE0FB…`/`2CB326EA…` 的键值对，本次 7 对）。清理后重开学习库只剩 口腔/牙科/引导 三本。
- **学习站 SLUG bug（口腔与牙科两页都有）**：`index.html` 里 `const SLUG = PATH_PARTS[PATH_PARTS.length-2]` 在 `/study/<slug>/`（无 index.html）时得到 `study`，导致 `/study/api/mn/study` 404、进度/记录 API 串本；改成 `PATH_PARTS = location.pathname.split('/').filter(p => p && p !== 'index.html'); const SLUG = PATH_PARTS[PATH_PARTS.length-1] || 'default'`。验证：`api/mn/dental-materials` 200，headless 控制台只余未登录 401 `/study/api/me`。
- **测试**：`/tmp/scriber_20261223/cdp_test3.mjs`（headless Chrome :9333，83 卡、13 chips、弹窗两图 300×300/960×720、搜索「银」10/83、类别「金属元素与合金相」20/83）；83 个图片 URL `curl` 全部 200。截图：`mn_ui_verify_20261223/{site_materials83,site_modal83,mn_reopen83,mn_materials_submap}.png`。

## 物质卡内嵌图：v2（ZMEDIA/ZMEDIA_LIST）UI 验收 FAIL + 字段真相（2026-12-23 17:10 实测）

- **结论**：`mn_build.py --slug dental-materials`（fe3fdd5）产出的带图快照离线字段全对（见前节），但**导入 MN 后在脑图卡片、行内编辑、卡片编辑器里都不显示图片**。v2 快照（`_work/mn_image_test_20261223_v2/` 的 samplebook 与 newpdf 两版）同样不显示 → **UI 验收不合格，正式牙科 80 的图片不要用现有 mn_build 输出导库**。
- **为什么学习集列表看不到（根因）**：`ZTOPIC.ZMINDLINKS` 顶层必须指向脑图节点（`ZBOOKNOTE.ZTYPE=256` 等），不能直接指向卡片（`ZTYPE=6`）。v2 快照只让 topic.ZMINDLINKS 指向唯一的物质卡（ZTYPE=6）→ 笔记在库里（proper note Z_PK 25908，893 字 ZNOTES_TEXT 正确）但选集不计入。修复：补一条 `ZTYPE=256` 的根节点（ZTYPE 256、ZMINDLINKS=卡 ZNOTEID、ZMINDPOS=';;;900.000000,0.000000'、ZNOTEID 新 UUID、ZTOPICID 同本、ZNOTETITLE='Bis-GMA 物质卡'、ZHIGHLIGHT_STYLE='mbooks-annotation1c'、Z_PK=自增、ZZINDEX=0）→ `UPDATE ZTOPIC SET ZMINDLINKS='<新UUID>' WHERE Z_PK=83`；`Z_PRIMARYKEY BookNote Z_MAX=新Z_PK`；重开 MN → 学习集 9，出现「物质卡图片内嵌测试」。正式本 80/81 的顶层链接本来就全是 256/type1，不受影响。
- **字段真相**：`ZBOOKNOTE.ZMEDIA_LIST` 是「评论/摘录里媒体」的派生缓存，不是图片显示开关。实测在「添加评论」写一条 `TextNote` 后，app 立即把 `ZMEDIA_LIST` 清空、`ZNOTES` 写入 bplist `NSMutableArray[ NSMutableDictionary{type:'TextNote', text:'…'} ]`、`ZNOTES_TEXT`=评论文本。`ZMEDIA` 只是媒体字节表（md5→NSMutableData bplist 或 raw）。要显示图片 = 评论对象里的图片，按 MN 文档 `MbBookNote.comments`：`PaintComment` 为 `{type:'PaintNote', paint:'<md5>', size: NSValue\{…\}}`（size 例 `"{1120, 292}"`），`LinkComment` 为 `{type:'LinkNote', q_hpic:{paint,size,selLst}, …}`。全库只有 2 条 LinkNote 且无 PaintNote 实物可抄 → 归档结构仍属**推断，未验证**。
- **试过但不确定**：手工给测试卡 25908 塞一条猜测的 PaintNote（paint=f1e0ae29…结构图 md5，size NSValue "{300, 300}"）+ ZMEDIA_LIST 指向 md5 → 重开 MN 后文档视图正常但脑图右栏空白（连卡片分组看板仍能列出），无法判断是 PaintNote 不合法还是视图状态；已把 DB 还原到「文本评论后」备份，未再试。照片库路线触发 TCC「访问照片图库」已拒绝，未走通。
- **回滚/现场**：测试本 82/83/85（另有 84 空本、86 TMP-CUA-测试）**仍在库里未删**；`ZBOOK 17`（样本文档）ZCURRENTTOPICID 被改到 AA6C…，ZBOOK 25=Bis-GMA-image-embed-test.pdf；uistatus/BackupSnapshots 未清。正式 80/81 未改：80=1187 notes（null 474/20 548/22 83/2f 81/2 1），81=2010（null 1543/20 418/2f 48/2 1）。备份：`/tmp/scriber_20261223/v2verify/backup_before_topic83_fix/`、`backup_before_paintnote/`，旧正式备份 `~/Documents/学习站同步备份/20261223-1509-pre-image-test/`。
- **下一步（待 Prober 探测）**：在 MN 里用评论图片功能亲手插一张图→拆 `ZNOTES` 的 PaintNote bplist 完整键与 NSValue 序列化→再实现 `Builder.add_comment_image`；`Batch`/`LinkNote` 同理。验证判据：导入、重开、卡片背/编辑器都能见两图并可缩放。
- **教训（已过时，见文末「v5 配方并入 mn_build.py」节）**：`mn_build.py` 的 `--with-media` 默认带图，**当时仅通过离线校验，不具备可展示性**；在 PaintNote 格式被证实前，正式同步请用 `--no-media` 或先回退到 12-23 14:00 的无图版本；不要仅凭 ZMEDIA/ZMEDIA_LIST 字段断言「图片已嵌入」。

## 图片评论 PaintNote 黄金样本 + with_media 默认关（2026-12-23 17:28 实测）

- **怎么在 MN 5 里插图片评论（唯一跑通的路径）**：Preview 打开 `materials-cards.json` 的源 PNG → ⌘A → ⌘C → MN 打开卡片编辑器 → 底部工具栏右侧「…」→ **粘贴**。截图 `01_editor_comment_with_image.png`（编辑器评论里见结构图）、`02_card_back_with_image.png`（卡背见结构图）。**不要**试：评论输入框里直接 ⌘V（无效，试过 osascript PNG 剪贴板和 Preview 拷贝两种）、Finder 拖文件进评论框（无效）、相机→照片库（macOS TCC 拒绝，toast「照片添加已取消或失败」）。相机→「相机」未试。
- **ZNOTES（632B，NSKeyedArchiver bplist）**：`$objects[1]` = NSMutableArray{NS.objects:[UID2(root of text comment), UID8(PaintNote)], $class UID17}；PaintNote 字典 = `{type:'PaintNote', paint:'5cd556e0cbe2cb991d3dc1b34b071a1e', size: NSValue}`，NSValue = `{NS.sizeval:'{300, 300}', NS.special:2, $class: NSValue}`。类清单同模板：NSMutableDictionary/NSDictionary/NSObject、NSValue/NSObject、NSMutableArray/NSArray/NSObject。属 `$objects` 里的 NSDictionary 键值 UID 表。
- **与 ZMEDIA / md5 的关系**：粘贴时 MN 把 300×300 P 源 PNG（1797B, md5 f1e0ae29…）重编码为 300×300 RGBA PNG（5873B, md5 5cd556e0…）；`paint == ZMEDIA.ZMD5 == md5(ZDATA 内层 NS.data)`。ZMEDIA 新行 Z_PK 320 / Z_ENT 9 / Z_OPT 1 / ZDATA 6131B = NSKeyedArchiver NSMutableData bplist（同 `make_media_zdata`）；`Z_PRIMARYKEY Media Z_MAX 319→320`。`ZMEDIA_LIST` 由空变 `5cd556e0…-`（只含图片评论哈希）。`ZNOTES_TEXT` 仍为文本评论「测试评论abc」；`ZHIGHLIGHT_TEXT` 893 字正文不变；ZNOTE_DATE 更新；Z_OPT 5→6。
- **造 PaintNote 的判断**：每个图片评论一个 dict `{type:'PaintNote', paint:<md5 of bytes stored in ZMEDIA>, size:<NSValue>}`，追加到 ZNOTES 的 NSMutableArray；ZMEDIA 行用现有 `make_media_zdata(raw)`（md5(raw) 当 paint/ZMD5 即可，不必用 MN 重编码后的那 5873B）；size 的 NS.sizeval 写成 `'{w, h}'`、NS.special=2。待 v3（build 时给卡片写 ZNOTES PaintNote）在测试本验证后，才可上正式 70 张卡。
- **黄金样本**：`~/Documents/学习记录/二组/_work/mn_golden_paintnote_20261223/`（golden_ZNOTES_25908.plist、golden_ZNOTES_25908_structure.json、golden_ZMEDIA_320_ZDATA.plist、golden_paint_image_300x300.png、golden_meta.json、golden_readback.sqlite、README.md、截图 01/02）。
- **止血（已过时：v5 起恢复默认带图，见文末「v5 配方并入 mn_build.py」节）**：`mn_build.py` `build()` 与 `build_from_mn()` 当时默认 `with_media=False`（`None` 也当 False）；CLI 新增 `--with-media` 显式开，`--no-media` 兼容。实测 from-mn 默认 → 1187 notes / ZMEDIA 96 / 3,940,352B（=现 Zotero 附件）；`--with-media` → 179 ZMEDIA / 83 rows / 70 卡带图。运行副本已同步（md5 d06d051d…），watcher 重启（pid 13813）日志 changed=False、err 空。

## 物质卡内嵌图落地：v5 配方 + 正式牙科 70 卡（2026-12-23 18:39–19:05 实测）

- **v3 失败**（只有 PaintNote，产品图用原始 JPEG 960×720 字节，无 mnCommentId）：结构 PNG 正常显示、产品 JPEG 只转圈。**v4 也失败**（把 ZMEDIA_LIST 精简成只列 2 个真实 token 后仍只有结构图）→ 排除 ZMEDIA_LIST token 顺序问题，也排除 .files 外置缺文件（`.files/576a73ec…` 在，123698B）。
- **v5 唯一通过（多图配方）**：① 产品图用 PIL 转成 PNG（960×720，md5 `f6a726c1b09a41ae385f1ad04bd9a0f3`），不要直接塞 JPEG；② 每条 PaintNote 字典必须带 `mnCommentId`（大写 UUID 字符串，一条评论一个）+ `mnCommentDisplay` = `{v:1, collapsed:False}`；③ `ZMEDIA_LIST` 只列这两条 paint（`f1e0ae29…-f6a726c1…-`）；④ 快照换新 ZTOPICID 避免导入时弹「替换/合并」。导入后结构图 + 产品图都在、可缩放，quit 重开持久。注：UI 里手工粘贴的黄金样本不带 mnCommentId/mnCommentDisplay 也显示第一张——三件套是「多图」的必要条件。
- **正式写入（18:39）**：备份 `~/Documents/学习站同步备份/20261223-183934-pre-formal-images`；quit → SQL 写 topic 80；脚本 `~/Documents/学习记录/二组/_work/mn_image_v3_20261223/install_formal_dental_images_20261223.py`（manifest `formal_install_manifest_20261223.json`）。83 张 annotation22 物质卡按 title 匹配；70 张有图写 ZNOTES（结构+产品两条 PaintNote）与 ZMEDIA_LIST，13 张无图不动；新增 ZMEDIA 81 行（70 产品 PNG + 结构补行；复用 53 结构行中已有的）→ ZMEDIA 148 / Z_MAX 414，`Z_PRIMARYKEY Media Z_MAX=414`，integrity ok。重开验证：牙科 1187 notes、annotation22 83 张中 70 张有 ZNOTES；口腔 2010 不变；Bis-GMA（Z_PK 22808）ZNOTES 957B、ZMEDIA_LIST `f1e0ae29…-f6a726c1…-`；UI 搜索定位 Bis-GMA 卡（`/tmp/scriber_20261223/formal_bis5_crop.png`）结构图+产品图可见；物质子脑图 83 卡缩略图带图（`dental_wuzhi_after_cleanup.png`）。
- **同步侧**：watcher（pid 13814）轮询结果 oral changed=False / dental changed=False（SQL 只改图评论，不改 sync 签名）→ 三端未变：NAS `dental-materials.json` 600603B md5 `803b5882…`；Zotero 附件 9FXTY7VQ 3,940,352B md5 `8656bd84…`；WebDAV/记录同（`/Volumes/NAS/Apps/study-progress/mn/zotero-writeback.json`）。`mn_build` 默认 with_media=False → 同步快照仍是**无图版**，图片目前只在 MN 活库。要把 v5 配方（PNG+mnCommentId+mnCommentDisplay）写进 mn_build 才能让三端带图（待办）。
- **清理（18:55）**：备份 `~/Documents/学习站同步备份/20261223-185500-post-formal-pre-cleanup`；quit；SQL 删 ZBOOKNOTE（测试 14 条）/ ZTOPIC 82–90 / ZBOOK 25 / ZBOOKCONFIG 55,59 / 未被 ZMEDIA_LIST 引用的 ZMEDIA 4 条；ZBOOK 17 的 ZCURRENTTOPICID 还原 `0629455A…`（topic 20）；Z_PRIMARYKEY 按 max(Z_PK) 重算（BookNote 25906 / Topic 81 / Book 19 / BookConfig 52 / Media 414）。重开：学习集只剩 口腔/牙科/引导 三本（另有 4 张灰「只有历史版本」= 更早删过的旧本快照），牙科 80 = 1187 notes、70 张带图完好。⚠️ 重启后 MN 按释放出的 Z_PK 自建了 topic 82 `Bis-GMA-image-embed-test`（ZMINDLINKS NULL、0 笔记；来自已删 ZBOOK 25 的残留状态）——下次清理要把它和 uistatus 里那条一起清。**19:08 已再删该 ghost ZTOPIC 82（0 笔记）+ Topic Z_MAX 归 81，重开后未复活，ZTOPIC 只剩 16/19–25/80/81。**
- **读图排障经验**：重启后首屏脑图右栏可能长时间空白只见蓝虚线（等待 1 分钟仍有）——**不是数据坏**，切到别的学习集再切回并选「脑图 ▾ → 主脑图」即恢复；「脑图 ▾」菜单里的 主脑图/简答题/名词解释/物质 就是各子脑图入口。


## v5 配方并入 mn_build.py：默认带图（2026-12-23 19:10–19:25 实测）

- **代码（homelab `scripts/mn_build.py`，md5 `a22f4bbbf6960b9f5e62aa576c1694a3`；运行副本 `~/Library/Application Support/study-sync/scripts/mn_build.py` 已同步）**：`build(with_media=True)` 与 `build_from_mn(..., with_media=True)` 默认带图，`--no-media`（`with_media=False`）保留；无 `materials` 配置的书（口腔）自动零媒体，ZNOTES/ZMEDIA 不变。`make_znotes(paints)` 建 NSKeyedArchiver NSMutableArray[NSMutableDictionary]，每条 `{type:'PaintNote', paint:<md5>, size:NSValue{NS.sizeval:'{W, H}', NS.special:2}, mnCommentId:<uuid4().upper()>, mnCommentDisplay:{v:1, collapsed:False}}`；顺序结构图→产品图。`to_png_image()`：PNG 原字节 + IHDR 读 W/H；非 PNG 用 PIL `Image.open().convert('RGB').save(PNG)`（保留原像素尺寸），md5 自算。
- **ZMEDIA_LIST**：每张带图卡写 `''.join(md5+'-' for md5 in paints)`（如 `f1e0ae29…-f6a726c1…-`，只列真实 paint）；13 张无图物质卡 ZNOTES 保持 NULL、ZMEDIA_LIST 保持模板默认占位 `87393bd9…-991c0a62…-`（与活库逐字一致，不回填真实 token）。模板占位 md5 本来就在模板 ZMEDIA 里占 4 行，不算新写入。
- **实测产物**：`build_from_mn('dental-materials', /Volumes/NAS/Apps/study-progress/mn/dental-materials.json)` → 24,776,704B，md5 `2577a1ace30d30cbb0bfcf6af2f8fbd4`；nodes=474 cards=396 media_rows=83 media_reused=23 media_cards=70；笔记 1187（474 目录 ZTYPE6 + 713 卡片），ZMEDIA 179（96 模板 + 83 新）Z_MAX=179，annotation22 83 张→70 张有 ZNOTES（36 双图 + 34 单图 = 106 条 PaintNote，106 个唯一 UUID），13 张无图未动。`build()` 路径同验 70/106（712 notes：313 题卡 + 313 解释 + 83 物质 + 3 根）。口腔 from-mn 默认：2010 notes / ZMEDIA 96 / ZNOTES 0。
- **离线复核**（`~/Documents/学习记录/二组/_work/mn_image_v5_work/verify_v5_snapshot.py <snapshot>`）：解 NSKeyedArchiver 后逐条断言 5 键、NS.special=2、尺寸与 PNG 一致、ZMD5==md5(内层 PNG)、PNG 魔数、ZMEDIA_LIST 精确等于 paint 串、cid 全库唯一、70 卡 paints 与活库 topic 80 零差异、83 卡 ZMEDIA_LIST 零差异 → `ALL_PASS`。
- **回写**：19:19 `zotero_mn_writeback.update_from_snapshot('dental-materials', final_writeback_dental_v5.marginnotes)` 强制更新（JSON 没变，watcher changed=False 不会自动重写，属正常）；旧附件/zip/prop/record 备份在 `~/Documents/学习记录/二组/_work/mn_image_v5_work/backup_pre_v5_writeback_20261223/`。结果：Zotero storage 9FXTY7VQ 与 WebDAV zip 内文件均 24,776,704B、md5 `2577a1ac…`（旧 3,940,352B / 8656bd84…），`9FXTY7VQ.prop` hash 同步，zip 22,584,081B；`zotero-writeback.json` 记录一致，`syncTriggered=True`。
- **watcher**：改完先同步运行副本再重启（旧 pid 13814 → 新 pid 23773）。`mn_sync_watch.py --once`：oral nodes=1543 cards=232 changed=False / dental nodes=474 cards=396 explains=313 changed=False；常驻日志同；err 空。
- **坑**：`build_from_mn` 的 JSON 是**整本**数据，`--slug dental-materials` 必须配 `dental-materials.json`（口腔配 `oral-prosthodontics.json`）；拿错 JSON 会静默生成另一本书的快照（19:19 踩过一次，靠核对 notes/标题发现，未写入 Zotero）。**写完先跑 verify 再 update_from_snapshot。**
