---
name: web-download
description: 从网站批量下载/抓取文件与数据的实战手册：先测裸 curl 再上登录手段、SPA 站找 CDN 直链、文件名与 %PDF 魔数、URL 编码、经济学人自动下载链路、出口网络矩阵、全站扫描完整性。当需要爬站、批量下载 PDF/试卷/杂志、或下载失败排查时使用。
---

# 网页抓取与批量下载

## 第一步永远是：裸 curl 试一次

- 用户说“要登录才能下载”时，先用裸 curl（带 Referer）打目标文件 URL。能 200 就**不要**解 Cookie、不要起 headless 浏览器
  （2026-12-12 先解 Chrome Cookies + CDP 花 15 分钟，最后发现 PDF 是公开 CDN 直链）。
- 登录态只在确认资源真的鉴权后再上。

## SPA 站批量取文件

顺序：**curl 页面 HTML 找 CDN 直链 → API → 最后才考虑浏览器**。

- 列表数据在 SSR 渲染的 `<table>` 里（`referer`/站点 cookie 通常够）；`/api/` 全 401 不代表没路。
- PDF 可能在 CDN：`cdn.zgkao.com/zixunzhan/*.pdf`，带 Referer 即 200。
- 有些文件 URL **没有 `.pdf` 后缀**：先抓 `zixunzhan/` 全路径，再按 `%PDF` 魔数判断。
- 中文文件名：`urllib` 必须 `quote(safe=":/?&=#%")`，否则 `UnicodeEncodeError`。
- 抓表格用 HTML 正则比跑 JS 快；遇到 WAF 403 换真实浏览器也可能被拦，先检查直链。

## 经济学人自动下载链路（freemagazines.top → easyupload）

1. 站内搜索/RSS 找期号页 → 页面取 easyupload 预览；
2. GET 取 csrf-token → `POST /<fileId>/download/create`（**必带 `Origin: https://easyupload.us`**，否则 307 回环）→ JSON 得 `/download/<idA>/<idB>/<name>.pdf`；
3. curl 原样下载；**不缓存直链**（idB 会轮换，旧链 404），只缓存页面 URL；
4. 校验：`%PDF-`、`%%EOF`、PyMuPDF 页数、KB/页（文字版 5MB/40KB·页，图片版 20MB/300KB·页）；
5. 不支持 Range，别用 `curl -C -`；同日多版本按 slug 区分；**串行低频**，别并发轰；
6. 源站压缩与本机压缩分开记录（`compressed` 标记）；
7. launchd 每天 09:15/21:15 探测。脚本：`~/.dsh/bot/workspace/...` 相关经济人栈在 homelab `stacks/economist/`；
   注意 launchd 起的 `/usr/bin/python3` 读 `~/Documents` 会被 TCC 拒（EPERM），需要给“完全磁盘访问”或把目标移出 `~/Documents`。

## 网络与出口

- 搜不到/抓不到先跑 curl 矩阵：`curl -s -o /dev/null -w %{http_code} --max-time 7 <url>`。
  000=连不上，200=通，302=跳转正常；本机曾出现 bing/ddg/exa/google 全 000、baidu/sogou/so.com/npm 全 200
  → 是出口问题不是配置问题，改配置无用。
- 需要代理时本机 Clash HTTP 代理 `http://127.0.0.1:7897`。`git push` 不稳时加 `-c http.proxy=http://127.0.0.1:7897`。
- 模型接口 `opencode.ai` 直连偶发 10s connect timeout，走 7897 可用。

## 全站抓取核查

见 `literature-workflow` 的「全站抓取完整性」：两端都要扫、按年份分布判断完整性。

## 坑

- 别把“我的扫描段内命中率高”当完整；用户按年份条目数一眼看穿（2026 才 10 条 = 没抓全）。
- 别省略压缩包校验；下载后先验 `%PDF` 魔数与页数再算完成。
- 直链过期是常态，缓存页面 URL，下载时现取直链。
