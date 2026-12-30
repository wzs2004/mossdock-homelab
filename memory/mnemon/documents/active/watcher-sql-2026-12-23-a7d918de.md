---
id: "a7d918de-b701-4d84-9f69-7ae1a4d2103f"
title: "牙科物质卡图片内嵌：全本快照审计、watcher 回写语义与活库 SQL 上线方案（2026-12-23）"
description: "承接 9e140a17/472cc0cf：mn_build.py fe3fdd5 全本 712 note 快照离线 PASS 审计、watcher changed=False 语义、3 项边缘风险与推荐活库 SQL 路线及验收清单"
status: "active"
created_at: "2026-12-23T08:03:07.807Z"
updated_at: "2026-12-23T08:03:07.807Z"
content_hash: "7e6fe03233244d44ee2008d5e7b1d6278c6995662510e20d97a56532b583c17b"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-448ed41d-e92f-49c4-9c0b-6cc3ff204970"
memory_body_ids:
  []
---

# 牙科物质卡图片内嵌：全本快照审计、watcher 回写语义与活库 SQL 上线方案（2026-12-23）

承接 `9e140a17-e654-4ee8-a4ad-dad9efbb741e`（A/B 最小快照与 mn_build.py 补丁点）、`472cc0cf-22f7-4612-81e1-47cc2ef06b98`（ZMEDIA bplist 格式与占位 token 陷阱）、`6a1d9158-3342-47a6-b298-3779d5c7b1cd`（83 物质卡上线与同步运维）。本文只记这轮全本离线审计的结论、代码语义、风险与正式上线路线；UI 渲染仍未点验。

## 1. 结论

离线审计 **PASS**，但存在 3 项非阻断边缘风险；正式上牙科**推荐活库 SQL 路线（不重导快照）**。本轮仅只读审计 + `/tmp` 临时构建，未改活库、正式两本、watcher 或运行目录。

## 2. 全本快照审计证据

- 带图快照 `/Users/a997/Documents/学习记录/二组/_work/mn_image_test_20261223/牙科带图快照.marginnotes`：`integrity=ok`，712 notes（83 物质卡 + 629 非目标 note）；106 个新增 token 全命中 `ZMEDIA`，106/106 `md5(plist 内层字节) == ZMD5`；83/83 唯一图片与 `/Users/a997/Documents/学习记录/二组/牙科材料学学习站/materials-cards.json` 源图逐字节相等；token 分布 4/3/2 = 36/34/13（70 张带图、13 张无图）；`ZMEDIA=179`、`Z_PRIMARYKEY.Media.Z_MAX=179`。
- 629 条非目标 note 的 `ZMEDIA_LIST` 与无图基线完全一致；与 `/tmp/prober_audit_dental_nomedia.marginnotes`（`--no-media`）逐字段对比，除媒体列与随机 UUID 外 **0 diff**。无图基线 `media_zmax=96`、`token_counts={2:83}`。
- 格式同构：Bis-GMA 的两张图在 Scriber 快照与 v2 主快照 `/Users/a997/Documents/学习记录/二组/_work/mn_image_test_20261223_v2/物质卡图片内嵌测试_v2_samplebook.marginnotes` 的 `ZDATA` 逐字节相同（2055 B / 124006 B，均 NSMutableData bplist）；`Z_ENT=9/Z_OPT=1` 与活库 61 行 ZMEDIA 一致。
- 审计脚本：`/Users/a997/Documents/学习记录/二组/_work/mn_image_test_20261223_v2/audit_scriber_media_20261223.py`。

## 3. 代码改动审计

- `/Users/a997/Library/Application Support/study-sync/scripts/mn_build.py`（源 `/Users/a997/Documents/Codex/mossdock-homelab/scripts/mn_build.py`，commit `fe3fdd5`，运行副本 md5 `ebedbd386190dea773b895128c94800b`）：改动集中在媒体。`Builder.add` 新增 `media_hashes=None` 不影响旧调用；`build` 与 `build_from_mn` 均同步 `Media Z_MAX`；CLI `--no-media` 传显式 bool 可靠。物质卡分支（约 L853–859）按 `_resolve_material` + `b.add_material_media` 内嵌图，直接挂在「物质」根下、无解释 note、`style=STYLE_MATERIAL`。
- 独立复现 `build_from_mn` 自动路径：1187 notes / `ZMEDIA=179` / 70 张带图；`--no-media`：1187 notes / `ZMEDIA=96` / 3,940,352 B（与现 Zotero 附件大小相同，仅随机 UUID 致 md5 不同）。
- watcher 语义（`/Users/a997/Library/Application Support/study-sync/scripts/mn_sync_watch.py:387`）：调用 `build_from_mn(slug, json, tmp)` 走 3 参数 → `with_media=None` → 牙科 auto True、口腔 False；但只有 `write_sync` 返回 `changed=True` 才回写，而 `changed` 签名只看 nodes/cards/explains/`mnUpdatedAt`(=MAX ZNOTE_DATE)。**纯 SQL 插 ZMEDIA/ZMEDIA_LIST 不改这些字段 → `changed=False`，不会触发回写覆盖**。新 watcher 进程自 15:55 起多轮 `changed=False`，`/tmp/mn_sync_watch.err` 为空。
- 回写程序 `/Users/a997/Library/Application Support/study-sync/scripts/zotero_mn_writeback.py`（L91–156）：先算 md5、相同则跳过；用 `If-Match` + 授权/上传/注册三步写 Zotero，再 `zotero_webdav_push.push` 推云端，最后记 `/Volumes/NAS/Apps/study-progress/mn/zotero-writeback.json`，可选 AppleScript 触发同步。

## 4. 三项非阻断风险

1. `Builder.ensure_media` 遇图片缺失/空文件静默返回 `None`。未来若 `changed=True` 且图片目录缺失，watcher 会用少图快照覆盖 Zotero 附件；建议断言新增行数或缺失即告警。
2. `write_sync` 先替换 NAS JSON 再 build/回写，中途失败会 NAS 新、Zotero 旧（`fe3fdd5` 前已存在）。Zotero 本地用 `If-Match` + 先上传后替换较安全，但 WebDAV push 失败仅记日志；另 `mn_sync_watch.py:386` `tmp = str(snap)+'.tmp'` 覆盖了临时目录变量，`finally: shutil.rmtree(tmp)` 不再清理临时 DB 副本目录（旧 bug，每次回写泄漏一份）。
3. 15:5x 日志有一次瞬时 `PermissionError` 读活库 SQLite，随后自行恢复。

## 5. 正式上牙科路线（推荐活库 SQL，不重导）

重导快照会重分配 UUID、新建 topic 并需删旧本，易触发目录对账与 watcher 全量回写回归。活库 SQL 路线保留 1187 note UUID、原生 474 目录树、`ZFORUM` 的 `bookGroupNotes`/`tocEntrySources`、3 组根与样式位置：

1. 前置条件：v2 UI 必须确认 Bis-GMA 两图可见/可放大；离线 PASS 不能替代卡背渲染证明。
2. 退出 MN，整目录备份（含 `-wal`/`-shm`/`MarginNotes.sqlite.files/`）。
3. 插 83 行 `ZMEDIA`（按 `ZMD5` 去重避开现存 61 行）、给 70 张物质卡追加 token、同步 `Media Z_MAX`。
4. 验收：notes/目录/样式/根指向不变；70/13 带图计数；`ZDATA` 或 `.files/<md5>` 双路径 md5 回读；`Z_MAX`；watcher `changed=False`；NAS/Zotero/WebDAV/网站 API 无回归。

大图写入活库后 MN 何时把 `ZDATA` 外置到 `MarginNotes.sqlite.files/<md5>` 由 MN 自身决定，**不能拿 ZDATA 空判图片丢失**，必须双路径回读。

## 6. 未证事项

UI 渲染未验证（等 Scriber 导入 v2 结果）；活库 SQL 落地后的外置时机与 UI 表现待实测。
