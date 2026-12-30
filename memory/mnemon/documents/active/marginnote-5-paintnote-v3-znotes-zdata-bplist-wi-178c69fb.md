---
id: "178c69fb-17e0-4261-b3d0-a3c578b2d1d4"
title: "MarginNote 5 图片评论 PaintNote 黄金样本与 v3 测试本：ZNOTES 结构、ZDATA bplist 校正与 with_media 关闭（2026-12-23）"
description: "MN5 图片评论黄金样本：ZNOTES PaintNote 结构、v3 测试本离线证据、ZDATA bplist 校正与 with_media 止血状态"
status: "active"
created_at: "2026-12-23T09:44:18.807Z"
updated_at: "2026-12-23T09:44:18.807Z"
content_hash: "54d55c5be22893b458a511d019ded63494eb2adbb2e9da90e3515fcd33585b2e"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-8a2ad33c-3949-4da3-82ce-96d9dc0c8e2e"
memory_body_ids:
  []
---

# MarginNote 5 图片评论 PaintNote 黄金样本与 v3 测试本（2026-12-23）

承接 `3142a2fd-0cb5-4b81-a033-8070e4050369`（原生目录重建 + v2 实测，停在“等黄金样本”）、`472cc0cf-22f7-4612-81e1-47cc2ef06b98`（ZTOCENTRY 基线与 ZMEDIA bplist 调研）与 `9e140a17-e654-4ee8-a4ad-dad9efbb741e`（A/B 测试快照）。本文只补后续一轮：**拿到 MN 原生插图的黄金样本、定位真正承载图片的 ZNOTES PaintNote 结构、生成 v3 测试本；v3 的 MN UI 导入尚待实测。**

## 1. 黄金样本：图片在评论 ZNOTES 的 PaintNote 里

- 样本目录：`/Users/a997/Documents/学习记录/二组/_work/mn_golden_paintnote_20261223/README.md`；并行调研 `mn_znotes_paintnote_调研_20261223.md`。
- 真实字段：`ZNOTES` = `NSMutableArray` → TextNote + **PaintNote**，其中 `PaintNote = {paint: md5, size: NSValue "{300, 300}", NS.special: 2}`；`paint == ZMEDIA.ZMD5 == md5(ZDATA 内层字节)`。
- 可用的人工插入路径：在 MN 里从 Preview 用 ⌘C 复制图 → 编辑器「…」→「粘贴」。直接 ⌘V、Finder 拖拽、照片库都不行（照片库被 TCC 拒绝）。
- 结论：`ZMEDIA_LIST` 只是评论媒体的派生缓存；只拼 `ZMEDIA`/`ZMEDIA_LIST` 离线自洽但 UI 不显示。判断是否可显示必须看 `ZNOTES.PaintNote` 并做 MN UI 实测。

## 2. v3 测试本（离线通过，UI 未验）

- 目录：`/Users/a997/Documents/学习记录/二组/_work/mn_image_v3_20261223/`
  - `build_mn_image_test_v3_20261223.py`、`物质卡图片内嵌测试_v3.marginnotes`（2,506,752 B，md5 `f25da25b2de617c88ad8d498a139cb0c`）
  - `offline_readback_v3_evidence_20261223.json`：`all_pass: true`
  - 字段对照：`/Users/a997/Documents/学习记录/二组/_work/mn_image_v3_field_check_20261223.md`
- 快照含 2 条 PaintNote 评论（ZNOTES 文本为空，highlight 893 字）：结构图 `f1e0ae29f6216f338ce9b701bc3faa1f` 300×300；产品图 `576a73ecb80314f121ee2f8932e96c6f` 960×720；两者 `size.NS.special=2`。
- `topic_minlinks` 指向新建 256 根（root UUID `FD7E1E48-DA27-42EC-8016-F95B0A7C8586`）；`ZMEDIA_LIST` 4 token 均能解析；两条 ZMEDIA 的 `MD5(inner)==ZMD5` 且字节相等；`Z_PRIMARYKEY` 为 booknote 指向 1 条卡。
- **尚待**：Scriber 把 v3 导入 MN，确认学习集列出、卡背两图真显示、重启仍在。通过后才给牙科 70 张带图卡（106 处引用、83 张唯一图）写内嵌图。测试本 topic 82–86 暂留。

## 3. 一处证据校正：v2 的 ZDATA 同样是 bplist

- Prober 曾说“v2 是裸 PNG”，**不成立**。复算 `mn_image_test_20261223_v2` 与 `mn_image_v3_20261223` 两个目录：
  - `576a73ec…`：ZDATA 124006 B，`bplist00`，内层 123698 B，`md5(inner)==ZMD5` 为 True；
  - `f1e0ae29…`：ZDATA 2055 B，`bplist00`，内层 1797 B，`md5(inner)==ZMD5` 为 True。
- 即 v2 与 v3 的 ZDATA 包装一致；差别应在 ZNOTES/PaintNote 评论结构，不应再用“v2 裸 PNG”解释 v2 UI 不显示。

## 4. 止损与当前状态

- `mn_build.py` 的 `with_media` 已默认改回关闭（commit `95d107d`），仅 `--with-media` 才带图；watcher（pid 13813）多轮 `changed=False`，正式 topic 80（牙科）/81（口腔）未动。
- 目录部分：口腔 1543/1543、牙科 474/474，独立验收 PASS，已同步上线。
- 图片内嵌：**未上线**，`mn_build.py` 默认不带图；不要据本文直接批量写正式库。剩余收尾：v3 UI 验证 → 正式 70 卡 → 恢复默认带图 → 清理测试本 82–86、收尾 commit/profile-log、最终交付。

## 5. 可复用判据

1. 离线 SQLite 回读全绿 ≠ MN UI 显示；必须以 MN 真实渲染（并重启）验收。
2. MN5 评论媒体以 `ZNOTES` 的 `PaintNote{paint, size}` 为准，`paint` 必须等于 `ZMEDIA.ZMD5` 与内层图片 md5。
3. 用 MN 原生操作取“黄金样本”再 1:1 对照字段，是解决私有 SQLite 格式的最快路径；原生路径不可用（TCC）时改试应用内 Preview 复制 → 编辑器粘贴。
4. 任何正式写库前先把工作流开关默认关掉并暂停/确认 watcher，避免把未显示通过的快照同步出去。
