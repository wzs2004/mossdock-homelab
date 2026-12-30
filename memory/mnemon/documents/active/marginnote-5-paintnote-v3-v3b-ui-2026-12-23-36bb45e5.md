---
id: "36bb45e5-e00c-4c06-98af-f3a9a92bcdf6"
title: "MarginNote 5 多 PaintNote 图片渲染失败：v3/v3b UI 实测与止损（2026-12-23）"
description: "v3/v3b 的 MN UI 双图实测失败：只渲染首条 PaintNote，app 改写与止损状态、下一步黄金样本"
status: "active"
created_at: "2026-12-23T10:11:56.095Z"
updated_at: "2026-12-23T10:11:56.095Z"
content_hash: "97835eea29a49561da97cb67554aeb031227f4c0ebf7cad3db924012bac60271"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-80daa03a-33c7-4bde-8d56-5d13982c2d55"
memory_body_ids:
  []
---

# MarginNote 5 多 PaintNote 图片渲染失败：v3/v3b UI 实测与止损（2026-12-23）

承接 `178c69fb-17e0-4261-b3d0-a3c578b2d1d4`（黄金样本与 v3 构造，当时 UI 未验）、`31c6f9e5-ea18-4c0f-b153-b8c1d23fb720`（PaintNote 字段调研）和 `3142a2fd-0cb5-4b81-a033-8070e4050369`（v2 实测）。本文只补后续 UI 验证结果与止损状态。

## 1. 结论

**v3 与原字节对照未通过 MarginNote UI 验收：同一个 ZNOTES 数字数组中放两个 PaintNote，只显示第一张结构图；产品图始终不显示，脑图区一直转圈。** 正式学习库未写入本方案。

- **v3（原图字节）**：新导 topic **87**（`63FA17BF-7610-4112-8F43-C4DCBFFF8544`）。学习集可打开，256 根节点指向 Bis-GMA 卡片，893 字正文完整，300×300 结构图正常显示；960×720 产品图空白并转圈。
- **应用外置不是唯一原因**：MN 把 v3 的 124006 B 产品图外置到 `MarginNotes.sqlite.files/<md5>`，对应 ZDATA 置 NULL。
- **v3b（小图内联对照）**：产品图重编码为 560×420 JPEG q65，24,736 B，md5 `e10516d8c9ab200ff3376b1b095f4204`，内联 ZDATA 24,994 B，写入新导 topic **88**（`5783EF76-3153-4C71-873F-D6EBEAB57248`）。结果仍是只显示结构图、产品图不显示，ZNOTES 保持导入时 666 B 原样。⇒ **失败与“大图被外置”无关。**

## 2. ZNOTES 与 MN 改写证据

- 两个测试本都用手工构造的 NSKeyedArchiver `NSMutableArray`，其中含两条 PaintNote：`{type: PaintNote, paint: <ZMD5>, size: NSValue{...}, NS.special: 2}`；正文不是图片评论文本。
- v3 在 MN 打开卡片编辑器后，应用**只给第一条 PaintNote** 添加 `mnCommentId D803FE23-797B-4501-B322-EC4CB786E52A` 和 `mnCommentDisplay`，第二条没有这些键。编辑器显示“评论 1 · 图片”，展开后评论区域空白。
- v3b 未触发同样改写；导入后的 ZNOTES 仍只有原两条 PaintNote。
- 因而可确认：**ZMEDIA_LIST 四个 token 全部可解析、两条 PaintNote 哈希与 ZMEDIA 一致、离线回读全绿，仍不等于 MN 会渲染两张图。** 当前证据只支持“一个数组内的第二条 PaintNote 未显示”；其分组规则尚不能从样本定论。

## 3. 下一步需要的黄金样本

不要继续只调图片尺寸或压缩率。应在 MN UI 中给测试卡正常添加“第二条图片评论”（或分两次逐张添加），抓取应用自己生成的 `mnCommentId` / `mnCommentDisplay` 分组、数组形状及评论计数，再决定正式方案。需同时验证：评论数是否应为 2、是否每条评论各有独立对象/包装、数组元素顺序与父子关系。

## 4. 止损与状态（2026-12-23）

- 按“测试本 UI 不过就不上正式库”的规则已停止。正式 **牙科 80 = 1187 notes、口腔 81 = 2010 notes**，均未改动。
- ZMEDIA 共 65 行，max 328；新增 325–328 均为测试产物。测试 topic 仍为 82–88（含 86 TMP-CUA-测试），尚未清理。
- 导入 v3b 前备份：`/Users/a997/Documents/学习站同步备份/20261223-1806-pre-v3b/`（含 wal/shm）。v3 导入前备份在 `/tmp/scriber_20261223/v3_before_import_*`。
- 工作目录：`/Users/a997/Documents/学习记录/二组/_work/mn_image_v3_20261223/`，含 build 脚本、v3/v3b 快照、离线证据 JSON 和 `product_small_560x420.jpg`。UI 证据截图：`/tmp/scriber_20261223/v3b_zoom2.png`、`v3b_after_import.png`、`v3_zoom1.png`。
- 已把失败写入 `agent/profile-log.md` 并推送：`2c74257` 为记录；`d057389` 清掉同次误提交的 4 个 `.bak` 备份文件，仓库只保留有效记录。

## 5. 可复用判据

1. 私有 SQLite 的离线自洽只是必要证据；最终验收必须看真实 MN 渲染并重启复查。
2. 多张图片评论不能靠复制同一个 PaintNote 字典到数组来推断支持；先取应用原生“第二条评论”的样本再写正式库。
3. 图片是否显示和图片是否内联是两个变量，需用单变量对照：本轮的 v3b 就排除了“仅因大图外置而不显示”。
4. 正式写库前保留默认关闭的媒体开关、备份含 WAL/SHM，并核对正式 topic 的笔记计数。
