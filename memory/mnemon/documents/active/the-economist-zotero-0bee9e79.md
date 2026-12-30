---
id: "0bee9e79-1a20-4946-8464-e2a458c8771a"
title: "The Economist 美国版按周补期：来源站、版本核对与 Zotero 入库流程"
description: "freemagazines.top 取当期《经济学人》→ 目录页判定 US/UK 版 → 断点续传与完整性校验 → 直连 zotero.sqlite 写入「英语 → abc」并回读核验的可复用流程、实测体量与已知坑。"
status: "active"
created_at: "2026-12-10T12:19:44.222Z"
updated_at: "2026-12-10T12:19:44.222Z"
content_hash: "0d5bfd05e024b9ff5610b456bb04ea6b6c27857f348130e2260a0cd23f0ade35"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-15b9a5a2-272a-4ad5-bb4b-6b7ebb2dbb01"
memory_body_ids:
  []
---

# The Economist 美国版按周补期：来源站、版本核对与 Zotero 入库流程

2026-12-10 首次执行：把 2026-10-17、10-24、11-07、11-21、11-28、12-05 共 6 期美国版补进 Zotero「英语 → abc」。结论：6 期全部来自 freemagazines.top，逐份核对为美国版后入库，改动前已备份。这是周期性任务（每周一期，下一期 12th/18th December 预计 12/11–12 上线）。

相关：Zotero 环境事实与本地 API 写入被拦（428 `Zotero-Server-ID not provided`）的旧结论见 `9a7e6f25-69bf-442b-9b03-da72198e0305`；本篇补的是这次实际走通的「直连 zotero.sqlite 写入 + 事后回读核验」路线与期刊侧流程。

## 1. 来源站

- 唯一可用来源：**freemagazines.top**（用户库里既有 Economist 条目的 URL 就是它）。
- 旧域 **freemagazinepdf.com 已失效**：访问会跳广告页。但下载页标题与文件名里仍带 `_freemagazinespdf.com` 字样，不能据文件名判断站点是否失效。
- 下载页形态：标题 `<文件名>.pdf — Preview`，页面标注 size，与文件实际大小一致即可信；code 200 后可直取 PDF 直链。
- 文件名形如 `The Economist - 21st27th November, 2026_freemagazinespdf.com.pdf`（连字符、`th` 序号常缺失或粘连）。**期号真值只取封面/目录页，不取文件名**。

## 2. 下载与完整性

- 正常体量：文字版一期 11–14 MB；**站点用 pdf-lib 重制的图片版一期 66–70 MB**；149.8 MB / 196 页那份是 11/21 正刊 +《The World Ahead 2027》92 页别册，不是"带音频版"（首轮此猜测已证伪）。
- 截断是常态：先看分片文件大小是否与页面标注一致（149.8 MB 的只下到 78 MB 就"完成"）。PyPDF2 会报 `PdfStreamError: Stream has ended unexpectedly` / `EOF marker not found`，同时文件尾部无 `%%EOF`。判定看头尾标记，只看大小不够。
- 续传用 `curl -C -`，多期并行开后台任务，慢的那期不阻塞后续期号。
- 工作目录示例 `/tmp/economist/`（`The-Economist-YYYY-MM-DD.pdf`），抽图目录 `/tmp/imgs*`；均为临时件。

## 3. 版本核对（US vs UK）——只认目录页

- 美国版目录含 `United States NN` 栏目段 + `Lexington` 专栏；英国版对应位置是 `Britain` + `Bagehot`。
- **不要用全文 token 计数**：美国版正文与 Leaders 里同样会出现 "Britain"、"Bagehot"（11/07 那期 p6 就命中）。首轮"US栏目=1 Britain=3 版本=需复核"的判定就是这种噪声，按 token 计数会误判成英版。
- 图片版没有文字层（前 12 页字符数为 0），必须把封面页（p1，期号如 `NOVEMBER 7TH–13TH 2026`）与 Contents 页（p5–p7）渲染成 JPG 目检；文字版直接抽 Contents 文本。

## 4. Zotero 入库（本机实测）

- 库文件 `~/Zotero/zotero.sqlite`；**写库前必须备份**，命名沿用 `zotero.sqlite.pre-econ-12102015`（改动前快照）。
- 目标集合：`英语 → abc`，`collections` 行 = `collectionID=26, collectionName='abc', key='AF3CXZX4', libraryID=14`。列名是 `collectionName`，写 `name` 会报 `no such column: name`。
- 条目类型 `blogPost` = `itemTypeID 6`；用到的 `fieldID`：1 title、2 abstractNote、6 date、10 url、11 accessDate、15 language。
- 附件走 `itemAttachments`（`itemTypeID 3`）：`contentType=application/pdf`、`path=storage:<文件名>.pdf`；文件落到 `~/Zotero/storage/<attachment key>/`。
- **去重按期号，不按标题**：11/07 那期库里已有条目（key `X48WRS7V`），本次只补 PDF 附件、未新建条目；其余 5 期新建。回读后 abc 顶层条目 19 条，无重复期号。
- 写入后必须联合 `items` / `itemAttachments` / `collectionItems` 回读核验：条目 key、集合归属（abc=True）、附文件名与大小。用 Zotero 本地 API 列条目时返回结构不一致会报 `TypeError: string indices must be integers`，取值按实际返回层级来，别套统一字段名。

入库结果：

| 期号 | 条目 key | 附件 key | 大小 | 类型 |
|---|---|---|---|---|
| 10/17–23 | `BS485MNH` | `8CPYGUZT` | 11.3 MB | 文字版 |
| 10/24–30 | `ICW2B55I` | `ZSL4DFYS` | 13.3 MB | 文字版 |
| 11/07–13 | `X48WRS7V` | `HWLZ5TXE` | 13.1 MB | 文字版（原条目只补附件） |
| 11/21–27 | `3HQBRDLE` | `J5R4NRPD` | 149.8 MB | 196 页，含 92 页别册 |
| 11/28–12/04 | `3862SRVW` | `KQRXBSH8` | 66.5 MB | 图片版 |
| 12/05–11 | `35BFKAIH` | `IEN4KCRE` | 68.7 MB | 图片版 |

## 5. 全文检索限制

11/21、11/28、12/05 是站点重制的图片版（PDF 元数据 Producer 与 Creator 均为 `pdf-lib`），**无文字层 → Zotero 全文索引搜不到正文**；10/17、10/24、11/07 为正常文字版。要可检索必须另行 OCR（当时挂起未做，用户已知情）。文字版抽取时 PyPDF2 会刷 fontTools 缺失导致 CFF Type1 字体编码无法解析的警告，属噪声，不影响取文本。

## 6. 交付与记录

- 记录文件：`/Users/a997/Documents/学习记录/三组/2026-12-10-经济学人美国版补期.md`
- 数据库备份：`/Users/a997/Zotero/zotero.sqlite.pre-econ-12102015`
- 存储占用示例：`storage/J5R4NRPD` 150M（11/21 别册）、`C86ILUFX` 252M、`JZVDKYSG` 289M 等，单期大文件会明显推高库体积。

## 7. 下次执行清单

1. 到 freemagazines.top 取新一期，后台并行下载，`curl -C -` 兜截断，核对大小与 `%%EOF`。
2. 期号取自封面/目录，不用文件名。
3. 文字版查 Contents 的 `United States` + `Lexington`；图片版渲染 p1 与 p5–p7 目检。
4. 备份 DB → 按期号去重 → 按上表 schema 写入 → 回读核验条目与附件。
5. 在记录 md 追加当期结果，并提示图片版是否需 OCR。
