---
id: "ccc155e4-ba44-4ab2-892c-5cdf6ae00366"
title: "MarginNote 5 物质卡图片内嵌 v5 落地：多图 PaintNote 配方、mn_build 默认启用与牙科快照回写（2026-12-23）"
description: "v5 多图 PaintNote 配方落地：PNG、mnCommentId/mnCommentDisplay、默认带图重建与牙科 Zotero/WebDAV 强制回写验收"
status: "active"
created_at: "2026-12-23T11:22:56.518Z"
updated_at: "2026-12-23T11:22:56.518Z"
content_hash: "f6c57e6680bc7841ed38bdb0fee411fed3188a0dcc9b8259b629034508a9efd3"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-a61aeb9f-edd0-43bf-9f00-9c5ebed79b40"
memory_body_ids:
  []
---

# MarginNote 5 物质卡图片内嵌 v5 落地（2026-12-23）

承接 `3142a2fd-0cb5-4b81-a033-8070e4050369`（v2 失败与止损）、`178c69fb-17e0-4261-b3d0-a3c578b2d1d4`（PaintNote 黄金样本与 v3）和 `a7d918de-b701-4d84-9f69-7ae1a4d2103f`（回写语义）。本文记录最终跑通并进入 `mn_build.py` 与三端同步的 **v5 多图配方**。

## 1. 实测通过的配方

- 每张图写成 `ZNOTES` 的 `PaintNote`，字典至少含 `type:'PaintNote'`、`paint:<ZMEDIA.ZMD5>`、`size:<NSValue>`；另必须有 **大写 UUID 的 `mnCommentId`**，且每条评论唯一，以及 `mnCommentDisplay:{v:1, collapsed:false}`。
- 产品图必须是 **PNG**，不能把原始 JPEG 直接塞入 ZMEDIA。构建时用 PIL 转 PNG，并按原尺寸写 size；本轮产品图为 960×720。结构图在原流程中已正常，仍按 PNG 处理。
- `ZMEDIA_LIST` 只列真实存在的 `<md5>-` token；同一卡结构图在前、产品图在后。重复或占位 token 不能代替真实媒体。
- 单图/双图混用已验证。v3（产品 JPEG、无 mnCommentId）和 v4（只精简 ZMEDIA_LIST）都不够，故不能只按离线字段自洽判定成功。

## 2. 生成器与操作约束

- 统一实现：`/Users/a997/Documents/Codex/mossdock-homelab/scripts/mn_build.py`。`build()` 与 `build_from_mn()` 均默认 `with_media=True`，保留 `--no-media`；口腔无 materials 配置，自动不写媒体。
- 从本地回写 JSON 重建时，`--from-mn` 的 JSON 是整本书数据，必须与 `--slug` 配对；先用对应书的 JSON 写 /tmp 快照并验证，再导入或同步，防止把另一本书的数据写错。
- 改动已 push，commit `34ff145`（`feat(mn_build): v5 图片配方默认带图（build/build_from_mn）+ 牙科快照回写验证与文档`）。权威操作文档是仓库 `skills/marginnote-sync/SKILL.md` 的「v5 配方并入 mn_build.py」；运行副本在 `~/Library/Application Support/study-sync/scripts/`，改仓库后须同步并重启 watcher。

## 3. 正式牙科快照与三端回写

- 从 `dental-materials.json` 重建：**24,776,704 B，md5 `2577a1ace30d30cbb0bfcf6af2f8fbd4`**，1187 notes（474 目录 + 713 卡）；`ZMEDIA=179` 且 `Z_PRIMARYKEY.Media=179`；83 张物质卡中 **70 张带 ZNOTES（36 张双图、34 张单图，共 106 PaintNote/106 个唯一 ID），13 张无图卡保持模板占位**。
- 快照离线审计 `verify_v5_snapshot.py` 为 **ALL_PASS**：检查 NSValue 尺寸与 PNG 尺寸、ZMD5 与内层 PNG 的 md5、PNG 魔数、ZMEDIA_LIST 精确匹配、评论 ID 全库唯一；70 张物质卡与已通过 UI 验收的活库逐条零差异，83 张列表亦零差异。`build()` 路径也单测出 70 卡/106 评论。
- `mn_sync_watch.py --once` 会报 `changed=False`，因为只改图片评论不改同步签名。**JSON 未变时应显式调用 `update_from_snapshot()` 强推**，不能把 changed=False 当作无需同步。
- 已强制回写 Zotero 附件与 WebDAV：主文件及 zip 内文件均 24,776,704 B / 上述 md5；WebDAV 属性 hash 同步，zip 22,584,081 B，写回记录 ok/syncTriggered 均为 true。旧 3,940,352 B 版本在 `_work/mn_image_v5_work/backup_pre_v5_writeback_20261223/`。Watcher 重启后 pid 23773，两本书均 changed=False、错误日志 0 字节。

## 4. 验收边界与复用顺序

1. 先备份旧快照与附件；不要直接改活库作为首步验证。
2. 生成后做字段/字节回读，再与活库已知正常的 70 卡逐条比对；新配方若用于新的书或图像格式，仍须在 MN 界面导入、重开、缩放并复查持久性。
3. 本轮最终快照**没有再开 MN 做一次导入验收**；其结构、媒体与已验证显示的活库卡逐条一致，但这是等价性证据而非新的 UI 证据，应保留这一限制。
4. 验证通过才手动强推，随后核对 Zotero 实际字节、WebDAV zip 内文件与属性 hash，并确认 watcher 正常轮询。

关键证据目录：`/Users/a997/Documents/学习记录/二组/_work/mn_image_v5_work/`（最终快照、`verify_v5_snapshot.py`、回写前备份）；仓库 `/Users/a997/Documents/Codex/mossdock-homelab/scripts/mn_build.py` 与 `skills/marginnote-sync/SKILL.md`。
