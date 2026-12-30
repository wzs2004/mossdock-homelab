---
id: "472cc0cf-22f7-4612-81e1-47cc2ef06b98"
title: "MarginNote 原生目录对账与物质卡内嵌图片调研：ZTOCENTRY 基线、四层校验脚本、ZMEDIA bplist 格式（2026-12-23）"
description: "原生目录 1543/474 对账基线、四层只读校验脚本、watcher ZTYPE=6 误判风险，以及物质卡 ZMEDIA NSKeyedArchiver bplist 写入格式与占位对陷阱；承接 6a1d9158 运维文档"
status: "active"
created_at: "2026-12-23T06:46:53.579Z"
updated_at: "2026-12-23T06:46:53.579Z"
content_hash: "76eb20787e7ccaff59f40106d196192a71f36c4bd970ffba99d7e0bbe779e518"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-b6d89f95-73dc-48a5-b1f9-dbe29f38d1e1"
memory_body_ids:
  []
---

# MarginNote 原生目录对账与物质卡内嵌图片调研（2026-12-23）

承接既有文档 `6a1d9158-3342-47a6-b298-3779d5c7b1cd`（83 卡上线 + MN 子脑图重建 + Zotero/WebDAV 运维，其中记「图片未嵌入 MN」）、`d6033535-340f-4d29-9f1f-37a884844073`（第二批 63 卡取证）与 `478a9c75-f9e6-44aa-bd8b-474c10e8f083`（首批 20 卡）。本轮是**只读副本调查**：未写活库、未点 UI、未改 Zotero/WebDAV。

## 1. 产物路径

均在 `/Users/a997/Documents/学习记录/二组/_work/`：

| 文件 | 用途 |
|---|---|
| `toc_native_baseline_20261223.json` | 原生目录对账基线（PDF 书签 vs NAS JSON） |
| `verify_toc_native_20261223.py` | 四层对账脚本：ZTOCENTRY / MN 原生目录 note / NAS JSON / 站点 HTML；只读副本，退出码 0/1 |
| `toc_native_verification_plan_20261223.md` | 原生目录转化与验证方案 |
| `mn_image_embed_spec_20261223.md` | 物质卡内嵌图片方案 |
| `mn_embed_media_copy.py` | 副本 ZMEDIA 写入/回读脚本，拒绝活库路径，支持 dry-run 与 `--apply` |

## 2. 原生目录基线与差异

- `oral-prosthodontics`：PDF 书签 **1543** 条（层级 1–5）；NAS `/Volumes/NAS/Apps/study-progress/mn/oral-prosthodontics.json` 现 **1541** 条，缺 2 条 appendix：`中英文专业词汇索引` p486、`彩图` p492。根因：`~/Library/Application Support/study-sync/scripts/mn_build.py:561` 只 walk `chapters`。
- `dental-materials`：PDF 书签 **474** 条，与 `/Volumes/NAS/Apps/study-progress/mn/dental-materials.json` **474** 条完全一致（`exact_match: True`）。
- 测试副本中 `ZTOCENTRY` 尚未生成，对账脚本正确输出 `pass: false` / `table_exists: false`；须在 Scriber 原生转化后再跑。

## 3. watcher 风险（待修）

`~/Library/Application Support/study-sync/scripts/mn_sync_watch.py:118-121` 仅凭 `ZTYPE==6` 判目录，而牙科 topic 78 有 **83 张同样 `ZTYPE=6` 的物质卡**（`ZZINDEX=150000+i`、`ZHIGHLIGHT_STYLE='mbooks-annotation22'`、无 `ZSTARTPAGE`）。建议收紧判据为 `ZTYPE=6 AND ZZINDEX=20480 AND ZSTARTPAGE IS NOT NULL`。

## 4. 物质卡图片与 ZMEDIA 写入格式

- `/Users/a997/Documents/学习记录/二组/牙科材料学学习站/materials-cards.json` 共 83 张：53 张各带 structure + product，共 106 个真实图片文件且全部存在；30 张无图，多带留空说明（如 PubChem 无单一 CID、无合适授权图）。图片资产 54 个 PNG + 52 个 JPG，总计约 5.57 MB。
- 官方 [插件开发指南](https://docs-addon.marginnote.cn/guide/) 明示不推荐直接操作 SQLite，且无插入图片 API；故首选 MN UI 插入，批量写库仅作测试本最小验证候选。社区参考 [getMediaByHash 帖](https://bbs.marginnote.com.cn/t/topic/17233)。
- 实测格式：38/38 条非空 `ZMEDIA.ZDATA` 为 NSKeyedArchiver（`version 100000`、`$top={'root': UID(1)}`），满足 `md5(bplist.$objects[1]) == ZMD5`；`ZTHUMBNAIL` 全 NULL；`ZDATA` 内可为 PNG 或矩形 JSON 的 NSData。已用 `mn_embed_media_copy.py` 在副本上 dry-run + `--apply` 完成一条 INSERT + `ZBOOKNOTE.ZMEDIA_LIST` 追加并回读校验。
- **关键陷阱**：`991c0a6269404bfb4530cafea25e9bc1`（1×1 PNG，2553 refs）与 `87393bd9853ddd50e98a3475dbf97007`（矩形 JSON，2551 refs）是全库通用占位 token，不是卡片配图；不得当作素材重复嵌入。

## 5. 未确认 / 风险

- 转化后 `ZTOCENTRY` 在正式书的真实列名与字段语义：尚未出现；脚本已兼容 `ZTITLE`/`ZPAGE`，需转化后实测确认。
- `ZMEDIA` 是否按 notebook 归属、UI 是否仅凭 `ZMEDIA_LIST` + `ZMEDIA` 渲染：MN 5.0.4 二进制 strings 未命中相关符号，须在测试本做最小验证。
- 原生转化对已有卡片 / 子脑图 / 物质卡的副作用未实测；Scriber 操作前须备份活库快照。
