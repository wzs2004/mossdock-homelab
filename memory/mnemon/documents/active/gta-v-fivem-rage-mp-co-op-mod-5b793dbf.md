---
id: "5b793dbf-b46f-4255-b111-f140e97bbce6"
title: "GTA V 异地/局域网联机方案调研：FiveM 自建服口径、RAGE:MP 关停、co-op mod 与跨网做法"
description: "GTA V 多人联机的可复用调研结论：FiveM 自建服硬性要求与 sv_lan 语义（30120/29200 端口、license key、mDNS、F8 connect）、Legacy 与 Enhanced 双轨现状、RAGE:MP 被 Take-Two 要求 2026-08-31 停服、ScriptHook 时代 co-op mod 与其维护分支、ZeroTier 等虚拟局域网的实测案例与三条固定坑；含明确的「未确认」清单与取证方法（官方文档优先 + 论坛 Discourse JSON），不依赖 web_search 原生后端。"
status: "active"
created_at: "2026-12-12T02:16:32.127Z"
updated_at: "2026-12-12T02:16:32.127Z"
content_hash: "51446e2cd0aaf90f0a64f20826ebf21628edf0e795fddf9d49e3a688b1f0e673"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-9b0b1182-ad31-4e60-a12a-84c47fffcc6b"
memory_body_ids:
  []
---

# GTA V 异地/局域网联机方案调研（结论性摘要）

场景：两人在不同住处想一起玩 GTA V，需要判断「官方是否有 LAN / 离线多人」「自建服要什么条件」「哪些老方案已经死了」。结论按可信度分层，取证日期 2026-12-12。

## 一、官方口径

- Rockstar **从未提供 LAN 或离线多人模式**。GTA V 只有「单机故事」与「GTA Online 线上战局」，后者必须联网并绑定 Rockstar Games 账号。
- 「私密 / 邀请战局（Invite Only）」是非公开的**线上战局**，仍然跑在 Rockstar 服务器上，不是本地房间——不能当 LAN 方案用。
- 注意措辞边界：这是「官方支持库里不存在 LAN/离线多人条目」得出的结论，**没有**找到一条明确否定 LAN 的原文条款。

## 二、FiveM 自建服（当前唯一有官方授权背书的多人 mod 平台）

硬性要求与关键参数：

- `sv_licenseKey` **必填**，缺失直接报 `no license key was specified`；key 在 portal.cfx.re 免费领。
- 默认端口 **30120 TCP + UDP**（`endpoint_add_tcp/udp "0.0.0.0:30120"`、`netPort 30120`）；远程控制台走 **29200**。
- Enhanced 版**只允许单个 endpoint**。
- 客户端直连：F8 控制台 `connect IP:30120`（本机 `connect 127.0.0.1:30120`）。

**`sv_lan true` 的真实语义**（关键，容易误解）：它是**纯局域网模式**，效果是「不进公共服务器列表 + 跳过 license key 校验」，同时默认 `sv_registerMulticastDns true` 提供 mDNS 局域网发现。Cfx 开发者 nta 的原话是：`sv_lan` 是个**误称**，实际作用是「禁用 ticket 检查」，代价是玩家侧 `Aside from not being authenticated`——服务端只拿得到 IP 作为身份。做私服认证相关判断时不要把 `sv_lan` 当成「只监听内网」。

已知坑：同机 host+client 用 F8 连本地服，2026-10 有 `json.exception.type_error.305` 报错记录。

## 三、Legacy 与 Enhanced 双轨

两套并行维护，**Enhanced 是独立客户端 + 独立服务端二进制**（服务端文件名 `cfx-server.exe`），必须同时装 Rockstar Launcher 与 GTAV Enhanced。

Enhanced 的硬变化：
- **P2P 同步被移除，改纯 client-server**。
- **pure mode 强制开启**（`sv_pureLevel` 不可关）；early access 期间图形 mod 不可用。
- 只支持最新 gamebuild。
- 服务端 artifact 只支持「推荐版 + 最新版」，超 3 个月的旧 artifact 无法从服务器浏览器加入（EOS/EOL 红警）。

推论（对本场景重要）：Enhanced 没有 ScriptHook、强制纯模式 ⇒ 任何依赖 ScriptHookV / SHVDN 的老 mod 在 Enhanced 上不可用。

## 四、RAGE Multiplayer（RAGE:MP）——已死，不要选

官方公告 2026-05-25：因 Rockstar/Take-Two 明确 **FiveM 是 GTAV 多人 mod 的唯一授权平台**（Platform License Agreement），RAGE:MP 启动结构化关停：

- 立即停止接纳新社区服，公共 toolkit 下架。
- **2026-06-01** 公共服务器列表关闭。
- **2026-08-31** 平台终止支持，客户端与服务端工具不再提供，后端永久关停。

技术上它本来支持私服：`conf.json` 里 `bind` 默认 127.0.0.1、`announce: false` 不广播、端口 **22005（+22006 HTTP）**，`rage://v/connect?ip=IP:PORT` 可直连——但生态已终止，不作为方案。与 FiveM 的结构差异：RAGE:MP 无 license key 机制、自带加密。

## 五、单机剧情 co-op 类 mod

- 主力：Guadmaz 的 **Multiplayer Co-op 0.9**（2015-11-28 上传，**最后更新 2016-01-07**，版主 2018-04-29 置顶标 "outdated and no longer maintained"）。可自建 `GTAServer.exe`，可在 `Settings.xml` 关掉向 master server 广播，需 **UDP 端口转发**；作者自述同步 "not perfect"。
- 仍在维护的分支：**GTACoop**（gtacoop.com / GitHub `oldnapalm/GTACoop`），最新 **v0.9.4.7，2024-05-17**。
- 共同限制：依赖 ScriptHookV + ScriptHookVDotNet v2.4 ⇒ **Enhanced 不适用**。2025-02-16 有用户报 `Wrong application identifier`；2025-03-29 有人问 Enhanced 能否用，无人回答 → **未确认**。

## 六、跨网（不同住处）的通行做法

社区在用「虚拟局域网 + FiveM 自建服」，**没有官方教程**，成功率取决于 NAT。forum.cfx.re 实测记录：

- 2020-05-27：4G 热点下用 ZeroTier 组局域网，实测 ping 85–110。
- 2018-07-04：**路由器没有端口转发**的情况下靠 ZeroTier One 连通。
- 2019-12-29：反例 —— Hamachi 失败、换 ZeroTier 也失败、路由器无端口转发。

三条固定坑：NAT/无端口转发、`sv_lan` 与 ticket 认证的取舍、跨网后延迟。
Tailscale：forum.cfx.re 全站搜 "tailscale" **0 条结果**（Discourse 搜索接口实测），没有现成教程。

## 七、Steam 远程同乐（Remote Play Together）

**未确认**。`store.steampowered.com` / `api.steampowered.com` 在本机多次 30s 超时，始终没读到 RPT 支持列表。仅有推断（非查证）：RPT 的设计前提是本地同屏/分屏游戏，而 GTA V 没有本地合作模式，故不具备使用基础——这是推断，不作为事实。

## 八、待核实清单（明确留白）

- Rockstar 官方「明确否定 LAN」的原文条款：没有，只能确认支持库里无该条目。
- GTA Online 主机端订阅要求（PS Plus / Game Pass Core）：官方页面正文未取到。
- Steam RPT 对 GTA V 的官方结论：Steam 域名不可达。
- Tailscale + FiveM 教程：不存在/搜不到。
- co-op mod 在 GTA V Enhanced 上的可用性：社区提问无回答。

## 九、方法论备注（可复用）

- 本次 `web_search` 原生后端**全程超时**，降级到 keyless Bing 相关度极低；有效结论主要靠**直接抓官方文档页 + Discourse 论坛 JSON 接口**（`forum.cfx.re/search.json?q=...`）。
- 站点级坑：`pcgamingwiki.com` 直接 Cloudflare 403；`support.cfx.re` 文章页 403（Just a moment 人机校验）；`forum.rage.mp` 域名 ENOTFOUND，改用 `rage.mp/forums/...` 可 200。
- 因此结论口径：官方文档 > 官方公告 > 论坛实测记录 > 推断；抓不到就标「未确认」，不用漂亮话补。

## 主要来源

- FiveM：[Server Commands](https://docs.fivem.net/docs/server-manual/server-commands/)、[Setting Up a Server](https://docs.fivem.net/docs/server-manual/setting-up-a-server/)、[Vanilla FXServer](https://docs.fivem.net/docs/server-manual/setting-up-a-server-vanilla/)、[客户端 F8 connect](https://docs.fivem.net/docs/client-manual/console-commands/)、[Prerequisites](https://docs.fivem.net/docs/getting-started/prerequisites/)、[Legacy vs Enhanced](https://docs.fivem.net/docs/developers/legacy-vs-enhanced/)、[EOS/EOL](https://docs.fivem.net/docs/server-manual/end-of-support-end-of-life/)
- RAGE:MP：[C&D 公告 2026-05-25](https://rage.mp/forums/topic/26561-long-term-eco-system-integration-pt-ii-final-outreach-cd/)、[Server settings](https://wiki.rage.mp/wiki/Server_settings)
- mod：[Multiplayer Co-op 0.9](https://www.gta5-mods.com/scripts/multiplayer-co-op)、[GTACoop v0.9.4.7](https://github.com/oldnapalm/GTACoop/releases/tag/v0.9.4.7)
- 论坛：[ZeroTier 成功 2020](https://forum.cfx.re/t/1294936)、[无端口转发 2018](https://forum.cfx.re/t/126571)、[均失败 2019](https://forum.cfx.re/t/942174)、[本地 F8 报错 2026-10](https://forum.cfx.re/t/5432132)
