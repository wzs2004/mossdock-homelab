---
id: "6a1d9158-3342-47a6-b298-3779d5c7b1cd"
title: "牙科修复材料学物质卡 83 张：学习站 + MarginNote 子脑图 + Zotero/WebDAV 同步运维手册（2026-12-23）"
description: "牙科材料物质卡 20→83 上线与 MarginNote 子脑图重建、测试本复活根因、SLUG bug、Zotero/WebDAV 同步验收的运维记录"
status: "active"
created_at: "2026-12-23T06:10:05.544Z"
updated_at: "2026-12-23T06:10:05.544Z"
content_hash: "f78037ed5c517f72b53854581d8c0a8dbd676f66c2c0c65d625e1fa3a92b352d"
source_paths:
  - "skills/marginnote-sync/SKILL.md"
  - "agent/profile-log.md"
session_ids:
  - "mnemon-review-v1-726829d1-36c0-41d7-beef-5c6066811943"
memory_body_ids:
  []
---

# 牙科修复材料学物质卡 83 张：学习站上线 + MarginNote 子脑图 + Zotero/WebDAV 同步运维记录

2026-12-23 实测完成。物质内容本身的取证口径见现有文档 `d6033535-340f-4d29-9f1f-37a884844073`（第二批 63 张）与 `478a9c75-f9e6-44aa-bd8b-474c10e8f083`（首批 20 张）；本文只记部署/重建/同步的操作路径与坑。

## 1. 目录与入口

- 线上站点的**唯一权威目录**：`/Volumes/NAS/WebDAV/lr/study/dental-materials/`，线上 `https://play.mossdock.autos/study/dental-materials/#materials`。
- 本地数据目录 `/Users/a997/Documents/学习记录/二组/牙科材料学学习站/`：`materials-cards.json`（83 张）、`materials-candidates.json`、`assets/materials/`（95 个文件）；本地没有网站 `index.html`，改网站只改 NAS 目录。
- MN 相关脚本：`~/Library/Application Support/study-sync/scripts/mn_build.py`（快照构建）与 `mn_sync_watch.py`（DB→JSON→Zotero→WebDAV 回写）。
- 备份目录：`~/Documents/学习站同步备份/<时间>-materials/`；UI 校验截图：`~/Documents/学习记录/二组/_work/mn_ui_verify_20261223/`。
- 已沉淀：homelab 仓库 `skills/marginnote-sync/SKILL.md`、`agent/profile-log.md`（playbook + failure 各一条）、调研报告 §28；commit `c2c368f` 已 push 到 `wzs2004/mossdock-homelab`。

## 2. 上线流程（20→83 这一轮跑通的顺序）

1. 把 `materials-candidates.json` 的 `name_en`/`aliases` 按 id 合入 `materials-cards.json`，再生成/发布 NAS `materials.json`（同步 `card_count`）；把 `assets/materials/` 全量复制到 NAS `assets/materials/`。
2. `index.html` 里引用的图片 URL 加 `?v=` 版本查询串，避免缓存旧图。
3. 退出 MarginNote → 备份本地 MN DB 等文件 → `mn_build.py --slug dental-materials` 重建牙科整本快照（1186 notes）。
4. `open -a "MarginNote 5" <快照>` 导入 → 得新 `Z_PK=78`、`ZTOPICID=80818EE0-CFB5-438E-9437-018358A9858A`，标题「牙科修复材料学（学习站）」；删除旧 topic 76 → 重开校验。
5. 运行 watcher `--once`，再调 `trigger_sync`；核对 JSON、Zotero 附件与 WebDAV `.prop` 三者 hash。

## 3. MarginNote 牙科库结构（重建后验收数）

整个牙科库 1186 notes，三类颜色/样式计数（`ZBOOKNOTE.ZHIGHLIGHT_STYLE`，注意列名有下划线，写 `ZHIGHLIGHTSTYLE` 会报 no such column）：

| 样式 | 组成 | 数量 |
|---|---|---|
| `mbooks-annotation20` | 名词卡 235 + 解释 note 313 | 548 |
| `mbooks-annotation22` | 物质卡 | 83 |
| `mbooks-annotation2f` | 目录节点 474 + 简答 78 + 3 个子脑图根 | 555 |

- 子脑图根：`名词解释`、`简答题`、`物质`，`ZZINDEX = 0x08000000 | 序号`（1/2/3）；`ZMINDLINKS` 指向子节点 UUID。
- 口腔本（`74151778f940…`）2007 notes / 2007 条目录 `2f` 等保持不动，重建牙科时不得波及。
- 新增物质卡后用 `mn_build.py` 加 `物质` 根（annotation22），不建解释 note。
- **重存后字段漂移**：全新导入的蓝色物质卡重开 MN 后 `ZTYPE` 由 256→5，正文从 `ZNOTES_TEXT` 漂到 `ZHIGHLIGHT_TEXT`（`ZNOTES_TEXT` 空）。`mn_sync_watch.py` 必须保留 `if not content …` 的兜底读取，否则会把 20+ 张物质卡正文同步成空。这条在 12-23 13:xx 的 20 卡版本已发现并修好。
- 图片未嵌入 MN（`ZMEDIA` 61 条里 38 条是 NSKeyedArchiver bplist，不是图片文件，未找到公开快照格式），卡背写网站 URL 指图。MN 内卡背 Markdown 链接点击**未点验**。
- 两本正式书的目录节点是 `mn_build` 的 `ZTYPE=256`，**不要对正式书点「目录→转化成脑图」**（推断会生成第二套重复目录树，未实测；该功能只在 `toc-test` 6 页测试本上验证过）。

## 4. 坑：删了 DB 仍复活的测试本 `toc-test`

现象：只删 `ZTOPIC/ZBOOKNOTE/ZBOOK/ZBOOKCONFIG` 行后，MN 重启反复生成 `toc-test`（出现过 Z_PK 77、79，0 notes）。根因：`mindbooks_uistatus.mdb`（plist）里还有引用，且 Documents 里 PDF 还在。

清理必须四件套，顺序：备份 → 先退出 MN：
1. DB 四张表：`ZTOPIC`（如 Z_PK 76/79 的 8E17DCAF… / 2CB326EA… 记录）、`ZBOOKNOTE`、`ZBOOK`、`ZBOOKCONFIG`。注意列名：`ZTOPIC.ZLOCALBOOKMD5`、`ZBOOK.ZMD5/ZMD5LONG`，并没有 `ZBOOKMD5` 列。
2. `mindbooks_uistatus.mdb` 所有引用该 topic UUID 与 PDF md5 的键值对，用 `plistlib.UID` 解引用 `NS.keys`/`NS.objects` **成对删**（本轮删 7 对）。命中的键名包括 `TopicStatusMap`、`BookViewStatus`、`MindMapScrollPosEx` 等。
3. 容器 Documents 里 `toc-test.pdf` 与旁边 `.toc-test.pdf.md5` 侧车一起删。
4. 重开 MN **两次**确认只剩「口腔/牙科/引导」三本，才算清干净。若只做第 1 步，重开后会复活。

## 5. 坑：`index.html` 的 `SLUG` 取错位

口腔、牙科两页的 SLUG 赋值取错位置；在 `/study/<slug>/` 路径下页面会去请求 `/api/mn/study` 并 404。12-23 顺手修了两页；改动前 `index.html` 备份在 `/tmp/scriber_20261223/` 附近，具体补丁以线上文件为准。

## 6. 同步验收口径（三个 hash 一致、83 URL 200）

- JSON：`/Volumes/NAS/Apps/study-progress/mn/dental-materials.json`，`stats = {notes:474, cards:396, explains:313, materials:83}`；cards 组成 `term 235 / short 78 / material 83`。
- Zotero 附件 `9FXTY7VQ`（`~/Zotero/storage/9FXTY7VQ/牙科修复材料学（学习站）.marginnotes`，3,932,160 B）md5 `f51fbfadc8eee02ad2a1dae1375b157d`。
- WebDAV `/Volumes/NAS/WebDAV/zotero/9FXTY7VQ.prop` 的 `<hash>` 同上；注意 `.zip` 的**文件 md5 是 70b7d7…，并不等于 prop hash**（zip 包了一层，不能拿 zip md5 直接比）。`trigger_sync` 后 `.prop` 的 mtime/hash 应更新。
- 站点：线上显示 83 张卡、13 个分类 chip；搜索、分类筛选、详情弹窗正常；83 个被引用图片 URL 全部 HTTP 200。

## 7. watcher 常驻的 TCC 坑

`~/Library/LaunchAgents` 的 `com.mossdock.mn-sync` 在 launchd 里读容器 DB 报 `PermissionError: Operation not permitted`（TCC）。不要反复重试：`launchctl bootout gui/$(id -u)/com.mossdock.mn-sync` 后，在当前会话用
`nohup python3 "$HOME/Library/Application Support/study-sync/scripts/mn_sync_watch.py" --watch >> /tmp/mn_sync_watch.log 2>> /tmp/mn_sync_watch.err &`
拉起；`pgrep -fl mn_sync_watch` 验证存活。写 DB（重建/删本）前必须退 MN、备份；watcher 运行中改库注意竞态。
