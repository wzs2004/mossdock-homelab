---
id: "e241d405-999a-4c0a-9313-f0a80bd446a7"
title: "Zotero 链接附件回流内部存储：linkMode 改写、storageHash 补写与 linkMode 同步死锁修复（2026-12-12）"
description: "把 ZotMoov 搬到 115 目录的 linked_file 附件批量搬回 ~/Zotero/storage 并改成内部存储的可重跑流程：attachments: 前缀解析坑、storageModTime/storageHash 必须补写、Cannot change attachment linkMode 的根因与修法、syncQueue 孤儿清理，以及 dav6 只在本机 /etc/hosts + 本地 WebDAV 代理下可用的正确判活方式。"
status: "active"
created_at: "2026-12-12T04:34:27.049Z"
updated_at: "2026-12-12T04:34:27.049Z"
content_hash: "5192098f0cb287439af683c8a2eeb7920b41bf415cd4691cf32666f46cd5202c"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-ed0212a7-f160-45ca-9d31-7f81e735e18d"
memory_body_ids:
  []
---

# Zotero 链接附件回流内部存储（linked_file → imported_file）实操与同步死锁（2026-12-12）

场景：用户要求「被 ZotMoov 移到 115 目录的那批 PDF 搬回 Zotero 自己的 storage」。
结论先行：**搬文件只是第一步，改 `linkMode` 会撞上同步层硬约束 `Cannot change attachment linkMode`；必须同时补 `storageModTime`/`storageHash` 并让这批元数据不再重传，否则「文件名对但打红叉 + 整库同步失败」。**

配套文档（本机既有知识，先读它们再动手，别重扫）：
- 失效成因与 ZotMoov 卸载三步：`7b1903cc-6701-41ac-a90d-21aed05283f7`
- 导出/入库时的正确校验口径、试卷命名约定：`8245105a-1f66-46fb-b274-29fff5eaefbf`
- 条目层 400/409、Cloudflare 413/524/502 分层判据：`2df6db6d-03da-4aee-bcf8-96a9199372a6`

## 一、什么时候看这份文档

- 要把已被 ZotMoov/Attanger 搬出 `storage/` 的附件**反向迁回内部存储**（而不是重下）。
- 改过 `itemAttachments.linkMode` 之后出现同步报错、附件显示断链、整库 `Sync failed`。
- 判断 WebDAV 存储端「到底通没通」，尤其是域名公网解析失败但实际可用的情况。

不适用：文件本机从来没有（那类只能等云端，见 `7b1903cc` 的回流流程）。

## 二、可重跑流程（5 步，每步先备份 DB）

统一先备份：`cp ~/Zotero/zotero.sqlite ~/Zotero/zotero.sqlite.pre-<阶段>-<HHMMSS>`，命名沿用 `pre-moveback-12121208` / `pre-relink-12121214` / `pre-syncfix2-12121225` / `pre-queuefix-12121228` 这套可回退后缀。**Zotero 运行时不要直接写 sqlite**（会 `database is locked`），要么先退出，要么走本地 API（`http://127.0.0.1:23119/api/users/0/...`）。

1. **目录 ↔ 附件记录对账。** 统计「目录里文件数 / 能对上附件记录的 / 对不上的」。本批：92 / 80 / 12（80 条可还原，12 条是孤儿文件，库中 0 匹配）。
2. **解析文件名，务必先剥 `attachments:` 前缀。** linked_file 的 `data.path` 形如 `attachments:<文件名>`。直接 `os.path.basename(path)` 会得到 `attachments:xxx.pdf`，于是 80 条全部「源文件不存在」——本批第一跑的 80/80 失败就是这个 bug，不是文件真的缺。
3. **搬运 + 改写。** 文件复制到 `~/Zotero/storage/<ATTACH_KEY>/<原文件名>`；DB 改 `linkMode=0`、`path='storage:<原文件名>'`，`contentType='application/pdf'` 保持不变。原件**不删**，整体移到备份目录（本批 `/Users/a997/Documents/学习记录/三组/ZotMoov_原始副本`，80 个 / 335 MB）。重名要预先检测（本批 `{}` 无冲突）。
4. **补 Zotero 元数据（关键，最容易漏）。** 只改路径不写 `storageModTime` / `storageHash`，Zotero 认为文件「未登记」，界面红叉，全库搜索不到。按 Zotero 自己的算法写入实际 mtime（毫秒）与 MD5，再 `syncState=2`。
5. **处置同步冲突与孤儿队列。** 见第四节。

## 三、验证口径（只信 Zotero 自己读过文件）

- 强证据：`storage/<KEY>/.zotero-ft-cache` 被生成 / 全文索引建立成功。本批 **80/80 有 ft-cache**，等于 Zotero 确实打开了每个文件。
- 弱证据（不足以判过）：DB 里 `path` 写对了、`linkMode=0`、文件 `ls` 得到。
- 交付前抽查要同时看 `linkMode` 与文件存在，本批抽查 12 条全 `imported_file` + 文件存在。
- 同步后复查：`Done syncing`、`File upload sync finished (0 succeeded, 0 failed)`、`syncQueue` 计数 0。

## 四、四个真实坑（按报错签名认）

### 1. `80/80 失败` + 样本文件名带 `attachments:` 前缀
`data.path` 前缀未剥离。修掉解析即 80/80 成功、0 失败。**先看失败样本的字符串形态，再怀疑文件缺失。**

### 2. 附件「文件在、路径对」但显示未链接
`storageModTime` / `storageHash` 为空。正常附件（如 `C86ILUFX`）有 `syncState=2` + `storageModTime=1796826172299` + 32 位 hash；改完的 80 条这几列为空 → Zotero 判「未登记」。补写后 `syncState=2`，避免被当成新文件重复往 WebDAV 传。

### 3. `ZoteroObjectUploadError: Cannot change attachment linkMode`（`Error 400`，本批命中 `SERKYS2B`）
根因**不是网络**：本地把 `linkMode` 从 linked_file(2) 改成 imported_file(0)，但服务器端该附件仍记着「链接」，Zotero 规则禁止通过同步修改 linkMode，于是这一条 400，接着 `Made no progress during upload -- stopping`，`Sync failed for library 1`。
修法：把改过的这批统一标记为已同步（`synced=1` / `syncState=2`），不再上传它们的元数据 → linkMode 冲突消失。验证：`仍有 synced=0 的附件: 0`，随后 `Done syncing`。
附带教训：`Cannot change attachment linkMode` 出现在日志 ≠ 网络/WebDAV 问题，先查这条 key 是否在「被改过 linkMode 的集合」里。

### 4. `syncQueue` 孤儿拖住整库同步
`Parent of item 1/C5RR3GEV not found -- skipping`、`Queueing 2 failed items for later`、重试 33 次；全库孤儿附件 0，但队列里仍有 `C5RR3GEV`、`JBHFCVWF`（`syncObjectTypeID=3`）。**不能连库删**：这批清理脚本单次运行超 60 s 被转后台（`bash-75f045fa181a4b44`），要等它完成再看结果。清完 `syncQueue` = 0，同步才全绿。

## 五、dav6 / WebDAV 环境事实（本批的自我更正，重要）

- 实际存储端 `extensions.zotero.sync.storage.url = dav6.mossdock.autos`（user `root`，密码不记录），落盘 `/Volumes/NAS/WebDAV/zotero`。
- **`dav6.mossdock.autos` 公网 DNS 解析失败 ≠ 服务不可用**：`/etc/hosts` 里有 `::1 dav6.mossdock.autos`，本机一个 Python 进程 `*:443 LISTEN`（PID 82161）做 WebDAV 代理在服务它。判活用 `curl` 打 `::1:443` 的 `PROPFIND`，返回 **401（要认证）= 活着**。
- 所以「查公网 DNS 查不到就判定同步端死了」是错的判据（本批先误判、后更正）。正确顺序：`/etc/hosts` → 谁在听 443 → 直接 `PROPFIND`。
- 服务器侧落盘形态：每个附件是 `<ATTACH_KEY>.zip` + `<ATTACH_KEY>.prop` 两个文件。本批 12 条新卷在 12:20–12:24 内确实新增 12 个 zip。

## 六、本批结果与遗留

- 80 个 PDF 已搬到 `~/Zotero/storage/<KEY>/`，DB `linkMode=0` + `path=storage:<名>`，ft-cache 80/80，服务器冲突已修，同步全绿。
- 12 个「（第二套）」孤儿卷已建成 `document` 条目入 `231 北京初三期末试卷` 根分类 `S2FAP74E`（东城那份同时进 `TYEH9Z4P`），附件均为内部存储且已上传（`synced=1`）。分类约定见 `8245105a`。
- **遗留 1**：这 80 个文件只在本地可打开，**服务器上仍没有它们的文件**，其他设备看不到。要真正跨设备可用，需重建成新的存储附件再上传（约 335 MB）——成本明确，需用户点头。
- **遗留 2**：`3765` 个附件仍是断链（文件本机从未有过，`storage` 只剩 `.zotero-ft-cache` 空壳）。缺失清单 `/Users/a997/Documents/学习记录/三组/ZotMoov_缺失附件清单.csv`，回流脚本 `/Users/a997/Documents/学习记录/三组/工具/restore_zotmoov.py`。

## 七、口径提醒

- 「本机能打开」与「已同步到服务器」是两件事，交付时必须分开陈述，别混成一句「已修好」。
- 全盘分布参考（本批）：`linkMode` 计数 `{2:3765, 1:275, 0:2299, 3:83, 4:2}`，`storage` 体积 2.73 GB；链接附件 3765 个中文件存在 0。
- 日志里 `'41' is not a valid field for type 'preprint'`、better-bibtex `texstudio not found`、`Missing chrome or resource URL ... loading.svg`、`Parent of item ... not found`（已清孤儿之外的历史噪声）都是既有噪声，不是根因。
