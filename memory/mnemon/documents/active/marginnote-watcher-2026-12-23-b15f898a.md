---
id: "b15f898a-8b87-406b-822a-c567e423f217"
title: "MarginNote 原生目录脑图迁移完成：两本正式书、watcher 判据与移挂修复（2026-12-23）"
description: "两本正式书切到原生目录脑图的完成态、watcher 判据、SQL 移挂修复与验收证据"
status: "active"
created_at: "2026-12-23T07:07:35.070Z"
updated_at: "2026-12-23T07:07:35.070Z"
content_hash: "707ff1045428b33bbe918160f4ce0cbd1da2d5a7a49d73d445272d2181101f6c"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-59690991-03df-4ea2-8845-74df28b708e5"
memory_body_ids:
  []
---

# MarginNote 原生目录脑图切换完成：两本正式本迁移、watcher 判据与移挂修复（2026-12-23）

本文件记录已完成的正式迁移与验收证据。前期只读调研见 `472cc0cf-22f7-4612-81e1-47cc2ef06b98`（当时 `ZTOCENTRY`、`ZZINDEX=20480` 等推断已被实测修正）；此前 83 卡上线与重建背景见 `6a1d9158-3342-47a6-b298-3779d5c7b1cd`。提交：homelab `038ba13`，改动 `scripts/mn_build.py`、`scripts/mn_sync_watch.py`、`skills/marginnote-sync/SKILL.md`、`agent/profile-log.md`。

## 1. 最终状态与验收

| 书 | 新 topic | notes | 原生目录 | 目录 ZZINDEX | 目录根 (ZZTYPE=4096) | 卡片 |
|---|---|---:|---:|---:|---|---|
| 口腔修复学 | 81 / `ADDB5736-B6B5-46E6-AD88-B95025A16B14` | 2010 | 1543 | 20480 | `9D274A77-2ACF-41E1-BE25-9B67B7692963`，16 个一级章 | 186 名词 + 46 简答 + 232 解释 |
| 牙科修复材料学 | 80 / `2FF99F34-ECE5-4337-9B21-3161FFF81B25` | 1187 | 474 | 16384 | `82FCF97C-2BAF-47CB-B77B-1A7F3D62DD26`，21 章 | 235 名词 + 78 简答 + 313 解释 + 83 物质 |

- notes = 原生目录节点 + 组根 + 卡片/解释 note + 1 个新目录根。旧 topic 68/78 已无残留 note（`ZBOOKNOTE` 查旧 UUID 为 0），重开 MN 不复活。
- 与 PDF 书签核对：口腔 1543/1543 标题、层级、页码、DFS 顺序全一致，新补回旧生成器漏掉的附录「中英文专业词汇索引」p486、「彩图」p492。牙科 474/474，473 条精确一致，仅 p177「调配,尸呐;」被 MN 去尾分号存成「调配,尸呐」，不是丢节点。
- 83 张物质卡未受损，仍为 `mbooks-annotation22`；「物质」根下只有 83 张物质卡。名词/简答/解释样式计数不变。退出重开 MN 后目录根、父子树、颜色与 UI 均正确。
- 回写：口腔 JSON md5 `560a19462da2fb01407b52337c07aec2`（4665344 B，1543 节点/232 卡/232 解释），牙科 `8656bd84aed53d53807007c08d0ecfcd`（3940352 B，474/396/313）。NAS JSON、Zotero 附件 `2F2DKQUQ`/`9FXTY7VQ`、WebDAV zip 同 md5，网站 API 读到新树。`build_from_mn` roundtrip 得到同大小快照。
- 证据位置：`~/Documents/学习记录/二组/_work/MarginNote互通调研.md` §29；基线 `toc_native_baseline_20261223.json`；备份 `~/Documents/学习站同步备份/20261223-1435-native-toc`、`-1440-dental-old`、`-1440-oral-old`、`-1454-pre-oral`。

## 2. watcher 与校验脚本判据（必须保留）

- `ZTYPE==6` 一码两用：旧物质卡也可是 6。目录节点必须判 `ZTYPE==6 AND ZSTARTPAGE IS NOT NULL`。
- 别锁 `ZZINDEX`：口腔为 20480，牙科（在「物质」子脑图里转化）为 16384，两者都合法。
- `ZZTYPE=4096` 的目录根不进 nodes；其子节点是顶层，但导出时 parent 得置 `None`（原 parent 指向根 note）。TOC 顺序取父节点 `ZMINDLINKS` 顺序。
- MN 5.0.4 **没有 `ZTOCENTRY` 表**；旧校验脚本查该表且只认 20480 会误报。原生目录就在 `ZBOOKNOTE`，页面字段有效。

## 3. 可复用迁移与修复路径

1. 退出 MN，备份 DB 与同步附件；`mn_build.py --slug <slug> --out ...` 默认 `skip_toc=True`，只生成卡片与分组，不手写目录。
2. 导入新快照，确认旧 topic 已移除且不复活；两本实测最终为口腔 2010、牙科 1187 notes。
3. 打开 PDF →「打开的书」→ 目录 → 底栏 `…` →「转化成脑图」→ 确认。**转化前先把左上「主脑图」切回主脑图**；旧手写目录本没有 `bookGroupNotes`，不要直接点。
4. 若 MN 停在子脑图导致目录挂错根：退出 MN 后备份，新建 `ZZTYPE=4096` 根（`ZZINDEX=4096`），把目录节点移挂并改相应字段，同时更新 `bookGroupNotes.noteid`、`ZTOPIC.ZMINDLINKS`、`Z_PRIMARYKEY.Z_MAX`，重开验证。牙科当时 474 个节点全在物质根下，此修复将其恢复为独立 21 章目录；口腔停在主脑图则自动正确。
5. 验收入口：SQLite 计数、PDF 书签 DFS 对账、MN UI 重开截图、watcher `--once` 后 JSON/Zotero/WebDAV 哈希与网站 API。

## 4. 运维注意

- LaunchAgent `com.mossdock.mn-sync` 在本机因 TCC `PermissionError` 读不了 MarginNote 容器 DB，已 bootout。不要反复 bootstrap；要么给解释器 Full Disk Access 后重装，要么在退出会话的独立进程里运行 `mn_sync_watch.py --watch`。日志 `/tmp/mn_sync_watch.log`。当前 detached watcher 的 pid 是一次性的，不作为持久依据。
- 现有 `marginnote-sync` skill 和调研报告 §29 已同步这套流程；后续若文档冲突，以本页实测数字与上述判据为准。
