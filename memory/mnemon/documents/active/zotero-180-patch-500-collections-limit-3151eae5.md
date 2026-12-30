---
id: "3151eae5-28d9-4a49-b6aa-473a5a6d929c"
title: "Zotero 批量入库 180 篇的四个实测坑（附件被当题录、PATCH 500、collections limit、批量耗时）"
description: "zotero_import.py 在本机 Zotero 库批量写入 180 条（38 已有 + 142 新建）时暴露的坑与修法：同名 PDF 附件被查重命中导致题录未建、附件 PATCH 返回 500 需改挂父条目、collections 列表 limit 写死 100 会重复建分类树、200 条 dry-run/写入耗时与失败零容忍核对方式。"
status: "active"
created_at: "2026-12-10T02:47:03.067Z"
updated_at: "2026-12-10T02:47:03.067Z"
content_hash: "352262bc31401143d21b23506a25247031db592f57dd1e3bae5db1e224cb39b0"
source_paths:
  - "tools/zotero_import.py"
  - "zotero-ecm-senescence/sr-2026-12/out2/交付3_最终纳入汇总表_v3_179篇_20261210.xlsx"
  - "zotero-ecm-senescence/sr-2026-12/out2/刚度分类表_本轮179篇_20261210.xlsx"
session_ids:
  - "mnemon-review-v1-f2fcdad7-789a-445f-b31a-fe425e833a80"
memory_body_ids:
  []
---

# Zotero 批量入库：`zotero_import.py` 四个实测坑（2026-12-10，180 篇）

本机 Zotero 文献库批量写入的**踩坑与修法**增量记录。写入链路本身（sqlite `settings.localAPI` 取 Server-ID → `POST /api/local/authorize` 换长期 key → 带 `Zotero-API-Key` 读写、DELETE 要 `If-Unmodified-Since-Version`、Crossref 单字段作者按最后空格切分）见 `95e370c4-10b7-434e-bd79-bfb3c421ff80`，此处不重复。被写入的那批文献的筛选与表格口径见 `2e91d939-14d0-4eec-8323-4382ae3be029`。

## 场景与实测数字

`zotero-ecm-senescence/sr-2026-12` 本轮纳入 180 条（171 有 DOI、9 无）一次性写入新分类 `材料基质刚度与细胞衰老/本轮纳入_180篇_20261210`（原分类 209 条不动）。

- `--dry-run` 全量查重：**38 条库里已有 / 142 条待新建**，耗时约 6 分钟（180 条逐条 Crossref 补全 + 查重），必须后台跑，单次前台调用会被 60 s 超时切走。
- 正式写入 exit 0：`{'exists': 38, 'created': 142}`，失败 0。
- 写后核对：分类内顶层题录 180；按类型 journalArticle 163 / document 9 / preprint 5 / thesis 2 / conferencePaper 1；171 条 DOI 逐一比对，缺 0。

结论：**每条都要写后反查**（按 DOI 在分类内清点），不能只信脚本的 `ok`。

## 坑 1：同名 PDF 附件被查重命中 → 题录没建、附件挂不上分类

`find_existing()` 走 `qmode=everything` 按 DOI/规范化题名搜索，结果里**可能先返回 attachment**。附件是文件名当 title、没有 DOI、也没有 `collections` 字段，于是脚本判定「已存在」，接着对附件 PATCH 分类失败——最终这批文献在新文件夹里**空位**。

识别：写入结果里 `created + exists` 对得上、但分类内题录数少 N 条，且少的那几条在库里其实只有附件。

修法（两步）：
1. `GET /items/<ATTACH_KEY>` 取 `data.parentItem`；
2. 对**父条目** `PATCH /items/<PARENT_KEY>`，把新 collection key 追加进 `collections`（返回 204 即成功）。

`find_existing()` 应对 `itemType == "attachment"` 直接跳过（现有代码只跳了 `note`）——这是最省事的根治。

## 坑 2：PATCH 附件一定失败，返回 500

`PATCH /items/<ATTACHMENT_KEY>` → `500`、body 为空；带 `version`、不带 `version`、裸 PATCH 都一样。附件不是可编辑的顶层题录，**永远改它父条目**。同一次运行里父条目 PATCH 返回 204。

## 坑 3：`collections?limit=100` 会让分类树重复

`ensure_collection()` 靠「按名字 + parentCollection 匹配」逐级查找，列表只取到 100 条时，超过 100 个分类的库会查不到已有分类而**重复建同名节点**。本地 API 实测 `limit=1000` 可用，已写死 1000（代码注释里明确标了这个理由）。

## 坑 4：Crossref 对本轮 171 个 DOI 大量 404

stderr 全是 `Crossref 查询失败（HTTP Error 404: Not Found），用你给的手填字段继续`。新 DOI（2026 预印本、`10.64898/...` 等）Crossref 无记录属正常，**手填字段必须完整**（title/authors/year/venue/abstract），否则条目会缺字段；脚本此时的 `itemType` 回落为 `journalArticle`（有 DOI）/`webpage`（只有 URL）。

## 收尾口径

- 「已有」条目不重建，只**补挂新分类**：原分类里的笔记、PDF、标签都保留。
- 同一工作的正式版 + 预印本会各占一条（本轮 `10.1242/bio.039453` vs `10.1101/364059`）。删预印本走 DELETE + `If-Unmodified-Since-Version` → 204，进回收站 30 天可恢复；删后分类内 180 → 179，交付表同步出 v3（原 v2 不动），并在说明页写去重依据。
- 库里只有预印本、没有正式版的（本轮剩 4 条 preprint）不要顺手删。

## 证据

- 工具：`tools/zotero_import.py`（`find_existing` / `ensure_collection` / `import_one` / `build_item`）
- 产出：`zotero-ecm-senescence/sr-2026-12/out2/交付3_最终纳入汇总表_v3_179篇_20261210.xlsx`、`out2/刚度分类表_本轮179篇_20261210.xlsx`
- 反查：`GET /collections/ILISANR3/items/top` → 180，DOI 清点 171/171
