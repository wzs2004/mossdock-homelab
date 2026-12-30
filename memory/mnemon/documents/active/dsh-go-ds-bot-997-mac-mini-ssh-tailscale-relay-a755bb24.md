---
id: "a755bb24-d7d1-43b9-9569-8e78cbbd38a3"
title: "DSH Go 与 DS Bot 手机远程连接盘点（997 Mac mini：SSH、Tailscale、Relay、域名约束）"
description: "997 Mac mini 上手机接入 DSH Go 与 DS Bot 的只读盘点：本机端口/网络现状、SSH 主机、远程插件、域名中继四条路径的结论、源码与文档依据、待用户确认项及未验证风险。"
status: "active"
created_at: "2026-12-24T14:53:04.226Z"
updated_at: "2026-12-24T14:53:04.226Z"
content_hash: "d6b9e3742d89184ff990f9bbcaef38acc22b13ecee28bd5df2b6adf48d03e8e5"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-968d14ef-45c4-405c-994a-1252a37b17f7"
memory_body_ids:
  []
---

# DSH Go 与 DS Bot 手机远程连接盘点（997 Mac mini）

- 时间：2026-12-24（证据快照；端口、安装状态与插件版本会变）
- 性质：只读诊断与选型，**未修改任何文件或服务，未读取 `phone.json` 等主机状态或密钥**。
- 用途：后续处理「手机连上这台 Mac mini 上的 DSH / DS Bot」时直接复用，避免重复盘点。

## 结论

- **DSH Go 与 DS Bot App 是两套不同的配对链路，不能共用一个二维码。**
- DS Bot 最省事：**官方 relay（默认 `relay.dsbot.app`）+ 用户在设置里手动显示二维码**；硬盘端只需出站，无需开放端口。
- 在家最稳可走 **DSH Go → SSH 主机（局域网直连）**，但必须先由用户打开 macOS「远程登录」，且 DSH Go 的「托管 DSH」是否与现有桌面实例争用同一 profile 尚未验证。
- 想用「咱们的域名」当前都不成立：DSH Go 没有直接填域名的选项；DS Bot 的 `custom-relay` 需要先部署 link relay 并用现有 Caddy 提供 WSS；DHS Remote 自建服务端也需额外部署和可信配置。

## 一、本机现状（2026-12-24 实测）

| 项目 | 结果 |
| --- | --- |
| DSH / DS Bot | DSH 0.2.2-rc.5；DS Bot 0.4.15（desktop profile 的 `node_modules/ds-bot`，插件形态，无独立 DS Bot.app）；`dsh` 位于 `~/.local/bin/dsh` |
| 远程插件 | `ds-harness-remote 0.6.11` 已安装在 desktop profile |
| 正在监听 | `127.0.0.1:59056`（DSH Web）、`127.0.0.1:18787`（billion-context）；**无 22 端口**，`com.openssh.sshd` 不存在 → Remote Login 未开启 |
| 局域网 IPv4 | `192.168.0.112`（来自监听地址与远程控制进程绑定） |
| 域名解析 | `play.mossdock.autos`、`books.mossdock.autos` → Cloudflare 代理 IP `104.21.49.214` / `172.67.193.144`；`https://play.mossdock.autos` 返回 200，约 2.2 s |
| Tailscale | 未安装（找不到 CLI 或 App） |
| `relay.dsbot.app` | 可达（根路径 404，约 0.94 s） |

要点：**Cloudflare 不转发 22 端口**，所以「用咱们的域名走 SSH」现在走不通；DSH Go 也没有 cloudflared 代理选项。全局 IPv6 存在，但手机同局域网直连是否稳定尚未实测。路由器端口转发未确认。

## 二、DSH Go 的三条路径

### 1. SSH 主机（在家推荐）

- 前置：用户本人在 **系统设置 → 通用 → 共享 → 远程登录** 打开（需管理员授权，助手无法代做）。
- DSH Go：**设置 → 远程主机 → 添加 SSH 主机**，主机 `192.168.0.112`（手机与电脑同一 Wi-Fi）、用户名 `a997`、端口 `22`、密码或导入私钥（只存手机上）。
- 实例管理：
  - 「托管 DSH」会执行 `dsh web` 启动实例；**是否与当前桌面已运行的 DSH 争用同一 profile 尚未验证，因此未操作**。
  - 「已有 DSH」需填现有 DSH 的端口和启动链接里的登录令牌。
- 文档：<https://github.com/ccch1mneyyy/dsh-Go/blob/main/docs/guide/zh/03-engine-hosts.md>、<https://go.chimneys.ai/>。
- 打开远程登录后的下一步：让用户发 DSH Go「测试连接」的报错或截图，再判断是否选「托管 DSH」。

### 2. DSH Remote（`ds-harness-remote`）

- 用法：主机端在 DSH 里登录远程插件，DSH Go 用同一账号登录后选主机。
- 机制（README）：优先 Direct P2P；失败回落 TURN 或 Relay；全程端到端加密，中继不能解密内容；无需公网 IP 或入站端口。
- 限制：一次只能连一台；不能使用 DS Bot；不支持导出日志。自建中继/服务端需要额外部署，并把可信配置预先写入 App。
- 仓库：<https://github.com/liguobao/ds-harness-remote>。
- 更早的插件审计（2026-12-09）记录该插件当时 `serverUrl` 已配但 0 个 host，见文档 `bf045f22-562c-4797-a227-1512661038bf`（旧快照，仅作背景）。

### 3. 通过咱们的域名直接连

- **目前不成立**：需在域名下部署 DSH Remote 自建服务端，再经 Caddy HTTPS 路由；不是填一个域名就行。
- 若要把 SSH 绑到域名上，需要公网入口或 Cloudflare Tunnel / Tailscale 一类通道；本机均无，路由器端口转发未确认。

## 三、DS Bot 手机 App 配对

- 操作：DS Bot **设置 → Connect → Phone** → 启用手机访问 → 选连接方式 → **显示二维码** → DS Bot 手机 App 扫码。文档：<https://github.com/Fei-Craft/DS-Bot/blob/main/mobile/README.md>。
- 源码确认（`phone.js` / `phone-transports.js`）四种模式：`official`、`custom-relay`、`tailscale`、`ssh`。
  - `official`：默认 `DEFAULT_SERVER = wss://relay.dsbot.app${LINK_PATH}`（`LINK_PATH` 来自 `link.js`）。
  - 端口常量：`DEFAULT_DIRECT_PORT = 8789`、`DEFAULT_TAILSCALE_SERVE_PORT = 8443`、`DEFAULT_SSH_REMOTE_PORT = 8787`、`DEFAULT_SSH_PORT = 22`。
- 推荐先走 **official relay**：可达、只需出站、端到端加密。
- 自建域名加速：未来可在如 `relay.mossdock.autos` 部署 DS Bot 的 **link relay**，由现有 Caddy 提供 WSS，再在 Phone 里选 `custom-relay` 填 `wss://...`。**目前未部署**；会涉及 Caddy 与 `site.json` 改动，需用户确认后再做。
- `tailscale` 模式需先安装 Tailscale（当前无）；`ssh` 模式需 SSH 可用（当前未开远程登录）。
- 源码路径（升级后行号会变）：`/Users/a997/.dsh/profiles/desktop/node_modules/ds-bot/src/host/phone.js`、`.../src/host/phone-transports.js`、`.../src/host/remote.js`、`.../src/host/constants.js`。另有独立插件 `ds-harness-remote`，属 P2P 远程访问，不是 DS Bot 的 phone relay。

## 四、待用户本人完成 / 待确认

用户手动操作（助手没有对应配置工具，也不能代点界面）：

1. 在系统设置打开「远程登录」（SSH 路径前置）。
2. 在 DS Bot Settings → Connect → Phone 生成配对二维码。

待确认问题：

- 「知乎的连接方式」是否为语音识别把「直连」听错？之前用的地址、端口是多少？
- 手机是 iOS 还是 Android（DSH Go 与 DS Bot 两端能力略有不同）？
- 只在家用（可走 SSH 局域网）还是出门也要用（需 DSH Remote、Tailscale，或自建域名中继）？
- 是否先走「官方 relay + 手动显示二维码」这条最简路径？
- 是否要自建域名中继（涉及部署，以及 Caddy / `site.json` 改动）？

## 五、未验证与风险

- DSH Go「托管 DSH」是否与桌面现有 DSH 实例争用同一 profile：未验证，未尝试。
- 手机与主机同局域网时的 IPv6 直连稳定性：未实测。
- 路由器端口转发：未确认。
- 本次盘点未做任何改动，无备份或回滚项。

## 相关文档

- `bf045f22-562c-4797-a227-1512661038bf`：DSH 插件全量审计与 web provider 根因（含 2026-12-09 的 `ds-harness-remote` 状态快照）。
