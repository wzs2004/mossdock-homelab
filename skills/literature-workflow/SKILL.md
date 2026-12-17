---
name: literature-workflow
description: 从检索到入库的文献工作流：PubMed/WoS 检索、筛选分片、全文抽取、Zotero 批量入库与回读校验、ZotMoov 附件校验、Zotero 同步 linkMode 报错修复、年份口径与补下载查重。当需要检索文献、批量筛选题录、导入 Zotero、核对文献年份/附件或修 Zotero 同步时使用。
---

# 文献工作流（检索→筛选→抽取→入库）

## 检索

- **PubMed 走 eutils 两步**：`esearch(db=pubmed&sort=relevance)` 拿 idlist → `esummary` 拿标题/期刊/年份/DOI/PMCID。
  **term 必须 `urllib.parse.quote` 编码**，带 `[tiab]`/`[ti]` 标签不编码会返回空。
- **WoS 只能导出制**：高级检索 → Record Content 选 Full Record+Abstract → Tab-delimited 导出。
  解析用 `wos_ingest.py`（Tab-delimited UTF-8，BOM 兼容）；检索式用 `TS=` + 排除词
  `NOT TS=(soybean OR postharvest OR spore OR bacillus OR asphalt OR oilfield)`；导出必须勾 Abstract（AB），分批 1–500。
  没勾 Abstract → 整批 AB 为空（上次 4 个文件全空就是这么来的）。
- Crossref 只做补 DOI / 验证，**不用来做主题检索**（相关性差，返回图表条目）；Europe PMC 本机曾 000 不可用。
- 网页/PMC 图片：`web_fetch https://pmc.ncbi.nlm.nih.gov/articles/PMCxxxxxxx/`，图是
  `https://cdn.ncbi.nlm.nih.gov/pmc/blobs/<hash>/<hash>/<name>.jpg` 绝对地址，敲进交付前必须 curl 验 200。

## 筛选（Sifter/Winnower/Gleaner/Culler 等）

- 定义 rubric 统一写进一个共用文件，四人同一口径；每条判定 `纳入 / 排除 / 需全文` 附理由。
- 摘要里**没有 soft/stiff 或 kPa 分组字样 → 一律「需全文」**（硬线）。
- 分片互不重叠（按 DOI 去重后再分）；合并前按 DOI 查重（曾 300+ 条重叠、四片纳入率 0.1%–0.8% 不可直接相加）。
- 筛选员只初判，最终纳入由主持人复核。

## 年份与元数据

- 生物医学文献年份用 **PubMed 的正式卷期年**（如 Nat Med 2016;22(1):78-83），不用 Crossref 在线首发年。
- 发现年份不一致只 PATCH 冲突字段并记录改前/改后，不悄悄改。

## Zotero 批量入库

- 工具 `~/.dsh/bot/workspace/tools/zotero_import.py`：导给定 DOI 清单，挂到指定分类。
- **只导给定清单**，不自行增改/替换 DOI；**必须回读三项核对**（DOI、标题、collections），
  写完 `GET /api/users/0/items/<key>`。
- 元数据冲突只 PATCH 冲突字段（返回 204），其余不动。
- 校验附件按机制分支：有 zotmoov 标签 → 查 **linked_file 的实际目标路径 + 字节数**，不查 storage（ZotMoov 已搬去 `~/115网盘/...` 并改名）；0 字节要报。

## Zotero 同步报错（Error 400 Cannot change attachment linkMode）

1. 先分清是数据同步还是文件同步（看日志 api.zotero.org 的 400 与 webdav 请求；WebDAV 栈 PROPFIND 健康与否）。
2. 抓日志：`/Applications/Zotero.app/Contents/MacOS/zotero -ZoteroDebugText > /tmp/zotero-debug.log` 重启，30 秒内看 Sync 流程。
3. 本地 linkMode 与服务器不一致时以服务器为准：用 Zotero 本地 API（`127.0.0.1:23119`，凭据在 `tools/.zotero_local_key` / `.zotero_local_sid`）
   `PATCH /api/users/<id>/items/<KEY>` 传 `{"linkMode":"imported_url"}`，**必须带 `If-Unmodified-Since-Version`**（否则 428），期望 204。
4. 验证：看自动同步 Done，查 `WHERE synced=0` 应为 0。

## 补下载/查重

- 补下载前先拉 **Zotero 库内清单**（标题 + 字节数），本地 MD5 去重只能防自己重复。
- 文件名和标题都会骗人：曾把「2023 数学（第二套）」实际是答案、差点误删；核对内容类型。
- 数量类断言（条数/文件数/页数）**自己先数一遍**再给他人；对方核出不一致立刻以实测为准。

## 全站抓取完整性

- 核查遗漏时扫描范围要卡到 sitemap 的最大 ID（时间轴最新端）+ 最早端，别只扫中间一段；
  判断标准用「各年份条目数是否均衡」，不要用“段内命中率”自证完整（曾据此得出“只漏 3 条”，实际漏 27 条）。

## 相关技能

- Zotero 分类树 → 汇总表：`zotero-literature-matrix`
- Zotero 书 → 学习网页：`zotero-book-study`
- 下载/抓取技巧：`web-download`
