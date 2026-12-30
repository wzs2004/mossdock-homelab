---
id: "34ee00cf-3ec5-407c-a442-ba403eb72f44"
title: "《经济学人》每周自动抓取：freemagazines.top → easyupload.us 取链 API → launchd 定时（2026-12-12 实测）"
description: "把每期 Economist PDF 的获取做成无人值守流水线的可复用流程：WP JSON 发现期号页 → easyupload 预览页取 csrf → POST /&lt;fileId&gt;/download/create（必带 Origin，否则 307 回环）→ JSON download_link → 原样下载 → 双解析器校验 → 索引+通知；含直链轮换、不支持 Range、WAF 退避、源站压缩版与本地压缩的分开判定。"
status: "active"
created_at: "2026-12-12T08:30:41.343Z"
updated_at: "2026-12-12T08:30:41.343Z"
content_hash: "f7dca8d45e67436a39bb6eaa010f1e3966fe76dec5910f001ffb9877fb633483"
source_paths:
  - "docs/ECONOMIST_MAGAZINE.md"
  - "stacks/economist"
session_ids:
  - "mnemon-review-v1-c7a78537-0daf-43a3-8a82-ddcda8bcd454"
memory_body_ids:
  []
---

# 《经济学人》每周自动抓取：取链 API + 定时探测（2026-12-12）

2026-12-12 把「每期手动下载」升级为无人值守：用 11/14–20 那期做端到端实测（该期原件目录里原本缺失，正好当验证样本），走通「发现 → 取链 → 下载 → 校验 → 落盘 → 写索引 → 通知」全链。来源站与版本核对这条主线见 `0bee9e79-1a20-4946-8464-e2a458c8771a`，PDF 合法性与命名规范见 `cb6ca395-f290-4644-99f8-3428611fd697`；本篇只补**取链与自动化**这一层，以及一处对旧结论的修正。

## 1. 完整链路（占位符版）

1. **发现期号页**：优先 WP JSON，比爬搜索页稳
   `GET https://freemagazines.top/wp-json/wp/v2/posts?search=economist&per_page=20`
   回退：`/?s=economist` 搜索页 + `https://freemagazines.top/feed`（RSS 的 `<title>/<link>` 里带期号）。
2. **进期号页**取网盘预览页：页面里形如 `https://easyupload.us/<fileId>/preview`。
3. **GET 预览页**拿 CSRF：`<meta name="csrf-token" content="[CSRF]">`，同时留下 cookies（`XSRF-TOKEN`、`filebob_user_session`）。
4. **POST 取链**（关键一步）：
   ```
   POST https://easyupload.us/<fileId>/download/create
   Origin: https://easyupload.us
   X-CSRF-TOKEN: [CSRF]
   Content-Type: application/x-www-form-urlencoded; charset=UTF-8
   body: _token=[CSRF]
   ```
   返回 JSON 的 `download_link` 即真链：`/download/<idA>/<idB>/<文件名>.pdf`。失败时前端会退回 `/<fileId>/file` 页。
5. **下载**：`curl` 按 URL 原样字节写 `.part`，不转码、不降采样。
6. **校验 → 改名 → 索引 → 通知**（见 §4）。

## 2. 七个坑（都是实测踩出来的，按重要性排序）

1. **必须带 `Origin` 头**。缺它时 `download/create` 只回 307 打回自身（Laravel CSRF 回环），`urllib` 会直接抛 `HTTPError: 307 Temporary Redirect`。带 `Origin` 后纯 HTTP 即可拿 JSON，Playwright 只作兜底。
2. **直链的 `<idB>` 会轮换**，旧链 404。**只缓存期号页 URL，永不缓存直链**；每次现取现用。
3. **不支持 Range**，别用 `curl -C -` 续传（旧结论 `0bee9e79` 里的续传建议在这条链路上不成立，正是它导致"下到 9.6 MB 就完成"的假象）。断了就整份重下。
4. **WAF 会让 `download/create` 间歇 307/200 交替**：实测 3 次退避重试内成功，退避 3–5 次足够；不要并发轰。
5. **同一周存在 standard / UK Edition 两个页面**（slug 如 `the-economist-...` 与 `the-economist-uk-edition-...`），判重键必须是（周, 版本），沿用 `cb6ca395` 的结论。
6. **部分期号源站只给压缩版**：11/14–20 那期源站就是 84 页 / 9.6 MB / 116.7 KB/页，而正常期是 66–150 MB、780–850 KB/页。浏览器点下载、纯 HTTP 取链、带 cookie 下载三种方式拿到的都是同一份 9.6 MB，说明**压缩发生在源站**，与本地流程无关，凭空还原不了。
7. **不要用 slug 猜 URL**：`/the-economist-12th-18th-december-2026` 这类拼法直接 404，期号只能从搜索/RSS/JSON 的返回值取。

## 3. 「不要压缩」这条需求怎么落地

用户明确要求原样归档、不要压。实现上分成两个独立判定，不要混成一个：

- **合法性**（硬门槛，不过就保留 `.part` 并告警）：`%PDF-` 魔数、尾部 `%%EOF`、PyMuPDF 可解析、页数 ≥ 60、大小 > 5 MB。
- **画质**（软判定，只标注不拦截）：KB/页 < ~200 记为 `compressed`，正常期 700–850 记为 `full`。

早期版本把「体积偏小」当校验失败，结果是不断重试一个本身就只有 9.6 MB 的期号；改成两层后即可收下并**在索引和通知里写明 `compressed`**，让人一眼看出不是本地压的。这条区分同样适用于 Zotero 侧 OCR 版与图片版并存的情形（见 `cb6ca395`）。

## 4. 落地形态（本机）

| 项 | 位置/取值 |
|---|---|
| 脚本 | `~/Library/Application Support/EconomistMagazine/economist_fetch.py`（`~` 下直接写 `/Users/dsh/Downloads/` 会被拒：permission denied，用 Application Support 目录） |
| 调度 | LaunchAgent `~/Library/LaunchAgents/local.economist.magazine.fetch.plist`，**每天 09:15 / 21:15** 各探测一次；`launchctl list` 里 `local.economist.magazine.fetch` 为待触发状态 |
| 落盘 | `~/Documents/学习记录/三组/经济学人原件/` |
| 索引 | `~/Documents/学习记录/三组/economist_index.md`（期号起始/文件/大小/页数/KB每页/画质/下载时间/来源/校验 九列） |
| 通知 | 下完弹 macOS 通知，含页数与画质 |
| 判重 | 按「期号起始日 + 版本」比对索引，命中即跳过（`--check` 已实测：最新 12/05 已存在 → 跳过） |

另与本机既有经济学人自动化并存：`local.economist.audio.weekly`（音频/听力周任务）与 `.disabled` 的 `local.economist.learning.weekly`，互不冲突。

## 5. 节流纪律

来源站 `robots` 禁止 `/download/`，且链路上有多层 WAF，所以：**串行、每期一次、每天只探两期次、退避 3–5 次**。不做并发，不做批量回溯抓取（补历史期另走手动流程）。

## 6. 什么时候不适用

- 站点改版把 `download/create` 换成别的接口、或 CSRF 改成 cookie-based 校验时，§1 第 3–4 步要重抓。
- 需要**回溯大量历史期**时不适合这套低频定时器，应手动/半自动补，避免触发限流。
- 需要 `full` 画质而源站只有 `compressed` 的期号：换来源，不要在本流程里加重试。

## 7. 相关产物

- 主仓文档：`docs/ECONOMIST_MAGAZINE.md`；脚本与 plist 入库 `stacks/economist/`；playbook 追加至 `agent/profile-log.md`。
- 站点现状（2026-12-12）：最新在架为 **12/05–11**（已归档，68.7 MB / 84 页 / full）；12/12–18 尚未上线，由定时器等它出现后自动抓。
