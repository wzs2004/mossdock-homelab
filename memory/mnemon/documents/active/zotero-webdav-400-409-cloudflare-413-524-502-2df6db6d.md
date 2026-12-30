---
id: "2df6db6d-03da-4aee-bcf8-96a9199372a6"
title: "Zotero WebDAV 同步排查手册：条目写入 400/409、Cloudflare 413/524/502 分层判据与域名持久化"
description: "Zotero WebDAV 同步两层的可复用排查知识：条目层两个数据格式 bug（accessDate 多 Z、blogPost creator 只能是 author）的报错签名与修法；附件层 413/524/502/status 0 的分层判据与实测体积阈值；prefs.js 被回写覆盖改由 user.js 固定域名；大 PDF 取图重排瘦身与质量抽样确认；用户「保原体积质量优先」的取舍口径。"
status: "active"
created_at: "2026-12-10T13:39:22.867Z"
updated_at: "2026-12-10T13:39:22.867Z"
content_hash: "c7dab4d4aa20998a60e6af82cbbe91c708a99c3703a3302c3bbaaffb49bbe375"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-587addaf-7b7d-446e-b405-3a9421f4066b"
memory_body_ids:
  []
---

# Zotero WebDAV 同步排查手册

场景：本机 Zotero（macOS，文库「我的文库」）走自建 WebDAV（下文 `WEBDAV_HOST`）同步条目与附件。
一次补期入库后同步全红，最终定位为**条目层 2 个数据格式 bug + 附件层 Cloudflare 体积/时长限制**两层问题，必须分开处理，否则修好一层仍会失败。

直接相关的上游流程见文档 `0bee9e79-1a20-4946-8464-e2a458c8771a`（The Economist 美国版按周补期：取源站 → 判版本 → 直连 sqlite 入库），本手册只补充**入库之后同步链路的排查与修复**。

## 一、条目层：两个数据格式 bug

写入条目（`POST/PUT api.zotero.org/users/<UID>/items`）报 400 时，先看服务器返回的 `message` 字段，实体校验是逐字严格匹配的：

| 症状 | 根因 | 修法 |
| --- | --- | --- |
| 条目 400，且其子附件连带 409 | `accessDate` 写成 `2026-12-10T12:15:51ZZ`，多了一个 `Z` | Zotero 此字段要求 `YYYY-MM-DD hh:mm:ss`（无 `T`、无时区后缀），改为 `2026-12-10 12:15:51` |
| 条目 400 `'artist' is not a valid creator type` | `blogPost` 条目的创建者类型写成 `artist`（creatorTypeID 1） | blogPost 只接受 `author`（creatorTypeID 10），改回 `author` |

要点与理由：
- 400 与 409 会**成对出现**：父条目校验失败则子附件挂不上；看到 409 不要先查附件，先查父条目。
- creator type 是**按 itemType 白名单校验**的，不是全局自由取值；直连 sqlite 入库时若手动填 creator 类型名称，容易沿用别的 itemType 的合法值（如 `artist`）而踩坑。
- 这两处修完后条目、笔记、全文同步即通（服务器端每个条目拿到 version 号），**与附件层无关**——不要因为附件仍失败就认为条目还没修好。

## 二、附件层：PUT 失败的分层判据

附件是 Zotero 自己打的 zip（`<ITEM_KEY>.zip`），PUT 到 `https://<user>:<pass>@WEBDAV_HOST/zotero/`。同一个「上传失败」有多种成因，按 HTTP 码分流：

| 观测 | 含义 | 处置 |
| --- | --- | --- |
| `status code 413` | Cloudflare 单请求体上限（约 100 MB 级） | 必须降体积，重试无用 |
| `status code 524`（Cloudflare 超时页） | 源站处理 PUT 太慢，CF 等到超时 | 降体积到 30 MB 附近，重试无用 |
| `status code 502` | CF 到源站失联/源站挂 | 先确认源站存活再考虑体积 |
| `status code 0`，**0.1–1 s 内瞬间失败** | 连接/鉴权层或被限流，**不是体积问题** | 先用 PROPFIND/OPTIONS 探活，别急着压缩 |
| `PROPFIND` 返回 207 | 域名 + 鉴权 OK | 上传链路本身可用 |

实测可接受区间（同一台服务器、同一时段）：**36 MB 成功、39 MB 失败、30 MB 成功**；即有效阈值在 **35–40 MB** 之间，受 CF 与源站响应时长共同决定，不是纯体积阈值。结论：想稳，压到 30 MB 以内。

排错顺序（省时间）：
1. `PROPFIND` / `OPTIONS` 探活 → 401/207 说明域名和凭据没问题。
2. 抓 Zotero 的 WebDAV 调试日志，`grep 'HTTP PUT'` 看**每一条**的最终状态码，而不是只看最后一条。
3. 用 curl 直连同 URL 带 body 发 PUT，区分「Zotero 的问题」与「链路的问题」。
4. 只有确认 413/524 才动体积。

## 三、域名与 `prefs.js` 回写陷阱

- 迁移域名（`dav6` → `dav`）后改了 `prefs.js`，但 **Zotero 运行中会把 `prefs.js` 回写覆盖**，改动当场失效——日志里会看到旧域名 `dav6` 仍在被访问（如 `OPTIONS https://<user>:<pass>@dav6...` 401）。
- 正确做法：在 profile 目录写 `user.js` 固定 `user_pref("extensions.zotero.sync.storage.url", "...")`；`user.js` 优先级高于 `prefs.js` 的持久值。顺序：退出 Zotero → 写 `user.js` → 同步改 `prefs.js` → 重启验证。
- 回退时**必须删掉 `user.js` 并同步改回 `prefs.js`**，否则它会一直盖住用户之后的手动设置。
- 相关 pref 只有三项：`sync.storage.protocol=webdav`、`sync.storage.url`、`sync.storage.username`。
- 判断真实生效值：`grep 'sync.storage.url'` 读 profile 的 `prefs.js`，并确认 Zotero 进程数（运行中读到的是内存值，未必等于磁盘值）。
- 机器上同时有 `prefs.js.bak-<时间戳>` 与一个更早的 `prefs.js.bak-dsh`，回退前先看清哪份是本次改动前的。

## 四、大 PDF 瘦身方案（可复用）

场景：单期约 150 MB 的图片型 PDF，需要压到 30–40 MB 才能过 CF。

方法：逐页取图 → 重采样 → 重排为 PDF（Pillow）。
- 196 页、157 MB → 中等档 **83 MB**；再降两档 → **53 MB**、**39 MB**；高压缩到 **30 MB**。
- 80/84 页、约 69 MB → **37 MB / 38 MB**。
- 关键校验：压缩后**必须导出抽样页目视确认文字清晰可读**（本次抽样页 1500×2002 JPEG 约 320 KB，正文清晰），否则等于用不可读性换体积。
- 原件要**先另存备份目录**再替换 storage 里的文件；压缩版只放 `/tmp`，不要进库。

## 五、最终决策与取舍（用户口径）

- 用户的取舍是**保住原体积高质量文件**，宁可让附件排队等 WebDAV 恢复，也不接受为同步而入库压缩版。因此按此口径回退：域名与设置还原、三份 PDF 恢复原始体积、压缩版不落库。
- 「同步未完成」在这条口径下是**可接受状态**，不必反复尝试绕过 CF 限制；只有用户改口径时才做瘦身。
- 两个条目层格式 bug 的修复**保留**——否则 WebDAV 恢复后上传条目仍会 400。

## 六、状态判读要点

- 队列里会**同时混入当次新增与历史积压**附件，只看「待上传数量」无法判断本次是否成功；应按 itemKey 逐个看 `syncState`（0 待上传 / 2 已同步）与服务器 version 号。
- 附件 `syncState` 置 0 只是重置待上传标记，不代表文件已在服务器。
- 日志里 `LLM-for-Zotero-MinerU-cache-*.zip` 的 `Attachment file ... not found` 属插件缺缓存的既有噪声，与同步故障无关，不要误判为根因。
- 插件对 `pro.muisedestiny.xyz` / `*.workers.dev` / 某内网 IP 的 `purchase-settings` 请求失败也是既有噪声。
- 处理记录追加到当日学习记录 md（含备份文件名）便于回退；本次记录：`~/Documents/学习记录/三组/2026-12-10-经济学人美国版补期.md`，原件备份 `~/Documents/学习记录/三组/经济学人原件/`。
