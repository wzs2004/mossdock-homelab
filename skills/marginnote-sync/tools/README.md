# 学习站手动同步（另一台 Mac 也能用）

在另一台 Mac 上，从 Zotero 打开学习集 `.marginnotes` → 在 MarginNote 5 里编辑 → 关闭 MarginNote 和 Zotero → 双击本目录的 `学习站手动同步.command`，在网页里选刚编辑的那本 → 一键把最新内容同步回 **Zotero 同一学习集附件**，并清掉 MN 旧本/版本库。

- 单文件 `manual_sync.py`，**只用 Python3 标准库**；不依赖 DSH 私有目录、homelab 仓库、固定用户名或 NAS。
- 不修改/不重建 Zotero 条目，只覆盖原附件的文件（先备份）；保留 MN 的「黄色名词解释卡 + 名词解释/简答题子脑图 + 卡片归属」。

## 另一台电脑的准备

1. 整个 `tools/` 目录拷到那台 Mac（或 `git clone` 本仓库后进入 `skills/marginnote-sync/tools/`）。
2. 那台 Mac 需要：Zotero 7、MarginNote 5、已用 Zotero 同步过这本学习集（`~/Zotero/storage/<附件key>/<标题>.marginnotes` 存在）。
3. Zotero 打开一次，确认本机 API 可用：Zotero 7 → 设置 → 高级 → 允许本机其他应用程序与 Zotero 通信（本机 API）开启，并生成/查看一个 API key。工具会自动读 Zotero profile 下的 `localAPIKeys.json`，以及 `~/Zotero/zotero.sqlite` 的 `settings (setting='localAPI', key='serverID')` 作为写操作必需的 `Zotero-Server-ID`。读不到 key 时可把 key 粘贴到网页底部保存；读不到 Server-ID 时可用环境变量 `ZOTERO_SERVER_ID` 提供。

## 操作步骤

1. 在 Zotero 双击学习集的 `.marginnotes` 打开（MN 会新建同名本；若已有同名旧本可先不管），在 MarginNote 5 里编辑，保存后**退出 MarginNote 5**（同步完的清理需要它已退出）。
2. 双击 `学习站手动同步.command`（首次被 Gatekeeper 拦：右键 → 打开；或终端 `python3 manual_sync.py`）。浏览器自动打开 `http://127.0.0.1:8765/`。
3. 在列表里选**刚才编辑的那本**（标「最近修改」），点「同步这个」并确认。
4. 工具依次：
   - 把本机 MN 库（复制 + wal/shm 只读解析）中该学习集解析成 nodes/cards，用 `.marginnotes` 模板重建快照（临时目录，结束即删）；
   - 在 `~/Zotero/storage` 按标题找同名附件；把旧附件和 MN 主库备份到 `~/Documents/学习站同步备份/<时间>/`；
   - 调 Zotero 本地 API 覆盖同一附件（authorize → upload → register；Zotero 未启动时会先 `open -a Zotero`）；
   - 直接推 WebDAV 云端：`/Volumes/NAS/WebDAV/zotero/<key>.zip` + `<key>.prop`（若目录可访问；可用环境变量 `ZOTERO_WEBDAV_DIR` 改路径）；
   - AppleScript 点 Zotero 工具栏「与 zotero.org 同步」；
   - 若 MarginNote 已退出：同名旧本只保留选中的那本、其余删除；清 `BackupSnapshots_v4.sqlite*` 与 `BackupStorage/`（MN 会自动重建空版本库）。MN 运行中会跳过清理并提示。
5. 页面「结果」区显示 JSON：`old_md5/new_md5`、`attachment`、`syncTriggered`、`webdav`、`cleaned`。把 `attachment` 与 `new_md5` 报给 Coach 即可。

命令行无浏览器运行：`python3 manual_sync.py --port 8765 --no-browser`。

## 备份与回滚

- 每次同步前：`~/Documents/学习站同步备份/<YYYYMMDD-HHMMSS>/<附件key>/<文件名>.marginnotes` 与 `.../MarginNotes-backup/MarginNotes.sqlite{,-wal,-shm}`；只保留最近 10 次。
- 回滚附件：退出 Zotero，把旧 `.marginnotes` 拷回 `~/Zotero/storage/<key>/`。
- 回滚 MN 主库：退出 MarginNote，把 `MarginNotes-backup/` 下三个文件拷回 `~/Library/Containers/QReader.MarginStudy.easy/Data/Library/Private Documents/MN4NotebookDatabase/0/`。
- 清理范围：只清与所选学习集标题同名（去空白/标点后相同）的其他本；示例本、`BOOKMARKS`、其他书、非同名测试本都不会动。

## 已实测与限制（2026-12-19，本机 09:38–09:41）

- 对「牙科修复材料学（学习站）」连续同步两次成功：附件 `9FXTY7VQ` 的 md5 从 `65bc…` → `94c3…` → `cf44…`；`register` 后本地附件与 WebDAV 云端 zip/prop md5 一致；Zotero 同步按钮触发成功；新快照 789 notes、235 张 `mbooks-annotation20` 黄卡、`名词解释`/`简答题` 两个子脑图根（ZZINDEX 带 0x08000000）下分别挂 235/78 张卡。
- 清理函数在临时库副本上单测：同名重复本连同笔记删除、选中本 789 notes 保留、版本库删除、主库备份保留。
- **实测 Zotero 的「与 zotero.org 同步」不会把本地 API 覆盖后的附件重新上传到 WebDAV**（云端 `.prop` 仍为旧 md5）；所以工具在能访问云端目录时直写 `zip+prop`。如果另一台电脑没挂载 NAS 的 `/Volumes/NAS/WebDAV/zotero`，且没设 `ZOTERO_WEBDAV_DIR`，结果里 `webdav.pushed=false`，云端仍是旧版——需要挂载同一 WebDAV 或让服务器侧 watcher/直推更新。
- 每次同步都会重新生成带新 UUID 的快照（内容相同 md5 也不同），所以重复点「同步这个」也会再上传一次（旧附件已备份）；内容相同不会触发任何 MN 库改动。
- MN 运行中不会清理旧本/版本库（sqlite 热删不安全）；请退出 MN 后重试。工具不会关闭你正在用的 Zotero。
- 写操作只带 `Zotero-API-Key` 会返回 `428 Zotero-Server-ID not provided`；必须同时带 `Zotero-Server-ID`（本机从 Zotero 数据库 `settings.localAPI.serverID` 读）。只带任意 dummy Server-ID 会返回 `412 Zotero-Server-ID does not match this server`。

## 文件

- `manual_sync.py`：服务端 + 页面 + 解析/构建/Zotero API/WebDAV/清理（单文件）。
- `学习站手动同步.command`：双击入口。
- `README.md`：本说明。
