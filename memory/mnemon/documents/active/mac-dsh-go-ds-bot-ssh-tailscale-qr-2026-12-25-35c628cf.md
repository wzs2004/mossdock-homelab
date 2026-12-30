---
id: "35c628cf-4032-4b2c-8b6e-810175560aa8"
title: "无头 Mac 手机接入 DSH Go 与 DS Bot 落地调研（SSH/Tailscale/QR 配对源码核实，2026-12-25）"
description: "997 Mac mini 无头环境下安卓侧 APK 版本、Tailscale macOS 安装与登录、Remote Login 启用与加固、DS Bot 配对 QR 无 headless 出口的源码证据，以及用户须本人操作的步骤清单。"
status: "active"
created_at: "2026-12-25T04:32:44.170Z"
updated_at: "2026-12-25T04:32:44.170Z"
content_hash: "ba6670a11fbd3f6bbfc4b5e95ba0eaaf2cb6dcb1de748bd319bcbebb75dbac5a"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-f55e3846-cf46-4c79-94f0-982563a65769"
memory_body_ids:
  []
---

# 无头 Mac 手机接入 DSH Go 与 DS Bot 落地调研（2026-12-25 只读检索与源码核实）

前置盘点与方案对比见文档 `a755bb24-d7d1-43b9-9569-8e78cbbd38a3`（本机端口/网络现状、四条路径）与 `514e3e05-ff5e-40a2-bccd-a67a682b6107`（知乎 OAuth 定性、两套中继协议不兼容、自有域名出口）。本文补全可执行的安装/登录/配对细节与源码边界；本轮未改文件、未配置服务、未操作界面、未打印任何令牌或二维码。

## 一、安卓侧完整链路

- **DSH Go**：第三方开源客户端（AGPL-3.0，非 DeepSeek 官方），Android 8.0+ arm64。官网 <https://www.dshgo.cc/>；最新 [v2.3.3（2026-12-23）](https://github.com/ccch1mneyyy/dsh-Go/releases/tag/v2.3.3) 提供 `dsh-go-2.3.3-arm64.apk`（约 293 MB）与 `SHA256SUMS`；`update.json`、*.dshdelta 供自动更新，GitHub 自动生成的 Source code 不是安装包。可本机跑 Linux+DSH，或选「Remote host」直连电脑跳过本机环境初始化。
- **SSH 主机模式**（[DSH Go 03-engine-hosts.md](https://github.com/ccch1mneyyy/dsh-Go/blob/main/docs/guide/en/03-engine-hosts.md)）：前提 Mac 开 SSH、装 DSH（`npm i -g @deepseek-ai/dsh`）。App 内「Settings → Remote host → Add SSH host」填 Host（Tailscale `100.x`）、Username `a997`、Port `22`，密码或导入私钥（仅存手机）；首次「Trust this host?」核对指纹。实例管理默认 **Managed DSH**，启动命令默认 `dsh web`（nvm 安装需填全路径）；选 **Existing DSH** 则填「Remote DSH port」+「DSH launch token（启动 URL 中的令牌）」，只建到远端 `127.0.0.1` 的 SSH 隧道，不自动发现/启停 DSH，工作目录须绝对路径。SSH 压缩默认开。坑：managed 模式拒绝替换启动命令不同或缺启动日志的活实例；被拒 token/端口冲突不会授权重启；Existing DSH 须自己先启动并保持运行。未验证风险：Managed DSH 的 `dsh web` 是否与桌面已运行的 DSH 争用同一 profile。
- **DSH Remote 模式**：主机 DSH 装远程插件并登录同一账号，手机选同 provider 登录、核对身份指纹；连接自动试 LAN/P2P → TURN → Relay。限制：一次只连一台、不能用 DS Bot、不支持导出日志；Web 模式经服务端隧道解密后转发，非端到端加密（同上文档）。
- **DS Bot 安卓与扫码**：[v0.4.15（2026-12-20）](https://github.com/Fei-Craft/DS-Bot/releases/tag/v0.4.15) 提供 `DS-Bot-0.4.15-android.apk`（60 MB）与 `SHA256SUMS.txt`；[mobile/README.md](https://github.com/Fei-Craft/DS-Bot/blob/main/mobile/README.md) 说明「Settings → Connect → Phone」扫码配对，默认 `wss://`；Android 上 `ws://` 仅限私有/链路本地/回环且不跟随重定向，HTTP fetch/图片仍限 HTTPS；配对链路端到端加密。

## 二、无头 Mac 安装并登录 Tailscale

本机迹象（来自 Notary 同轮盘点，非本轮亲自执行）：macOS 15.8（24H23），无 `brew`、无 `tailscale`、无 `/Applications/Tailscale.app`，`sudo -n true` 返回需要密码 → **无免密 sudo**。

[Three ways to run Tailscale on macOS](https://tailscale.com/docs/concepts/macos-variants)（均需 Ventura 13.0+）：

| 变体 | 关键差别 |
|---|---|
| Standalone `.pkg`（推荐） | 不需 Apple ID，System Extension，自动更新，**Run before login=no**，不能作 Tailscale SSH server |
| App Store 版 | 需 Apple ID，沙盒 Network Extension，Run before login=no、不能作 Tailscale SSH server |
| 开源 CLI-only `tailscaled` | 无 GUI，内核 `utun`，官方仅推荐给有经验的 macOS 管理员做无人值守安装；**Run before login=yes**、可作 Tailscale SSH server、支持 Funnel，无自动更新/MDM |

App Store 与 Standalone 不可同时安装，切换需删 Tailscale.app、清废纸篓并重启。文档对比表标明 CLI-only 用 `utun` 而非 System/Network Extension，但未逐条声明「绝对免系统扩展或图形登录授权」。

**安装机制**（[install_darwin.go](https://github.com/tailscale/tailscale/blob/main/cmd/tailscaled/install_darwin.go)、[tailscaled.go:157-158](https://github.com/tailscale/tailscale/blob/main/cmd/tailscaled/tailscaled.go)）：`sudo tailscaled install-system-daemon` 写 `/Library/LaunchDaemons/com.tailscale.tailscaled.plist`（Label `com.tailscale.tailscaled`，Program `/usr/local/bin/tailscaled`，`RunAtLoad=true`）并 `launchctl load` / `launchctl start`；卸载 `tailscaled uninstall-system-daemon`。需 root/sudo；若 `/usr/local/bin/tailscaled` 是 Homebrew 符号链接则不覆盖。

**纯 CLI 无头登录**（[tailscale up](https://tailscale.com/docs/reference/tailscale-cli/up)）：无参数即连接并给出认证 URL/二维码；`--qr`、`--qr-format=[auto|ascii|large|small]`；`--auth-key=<key>` 或 `file:<path>` 可无交互认证；`--ssh`、`--hostname`、`--timeout` 不跨运行持久化。可把认证 URL 交用户手机浏览器批准。`tailscale ip -4` 取 `100.x`，`tailscale status` 看状态，`tailscale debug daemon-logs` 看日志，`tailscale down` 令守护进程空闲（[tailscaled daemon](https://tailscale.com/docs/reference/tailscaled)、[CLI](https://tailscale.com/docs/reference/tailscale-cli)）。

**失败回退**：[run-unattended](https://tailscale.com/docs/how-to/run-unattended) 明确 Unattended mode 仅 Windows，macOS 靠登录前系统 daemon；节点密钥默认 180 天过期，可在 admin console 的 Machines 禁用 key expiry。ACL 默认 allow-all + `ssh` check（[示例](https://tailscale.com/docs/reference/examples/acls)），加固建议改写为 `grants`。无免密 sudo 时安装只能由用户输入管理员密码执行。

## 三、启用 macOS Remote Login（SSH）

- **GUI**：苹果菜单 → 系统设置 → 通用 → 共享 → 远程登录；可设允许访问范围与完全磁盘访问，开启后显示 `ssh username@hostname`，官方明确提示「允许远程登录 Mac 会使其安全性降低」（[Apple mchlp1066](https://support.apple.com/zh-cn/guide/mac-help/mchlp1066/mac)）。
- **CLI**：`sudo systemsetup -setremotelogin on`（必须 sudo）；官方文档未写明需要重启（[Apple apd95406b8d](https://support.apple.com/zh-cn/guide/remote-desktop/apd95406b8d/mac)）。
- **仅监听 Tailscale / 限制来源的加固（第三方博客，非官方）**：[Hardening an Always-On Mac](https://www.bigiron.cc/guides/hardening-an-always-on-mac-pf-and-remote-access)（2026-07-10）指出 System Settings 的 Application Firewall 只按二进制开关、无 IP/CIDR 粒度，真正包过滤用 `pf`：`/etc/pf.conf` 加 `anchor "homelab"` 指向 `/etc/pf.anchors/homelab`，由 `/Library/LaunchDaemons/com.homelab.pfload.plist` 开机加载，`set skip on { lo0, utun* }` 把 Tailscale 流量交给 tailnet ACL，仅允许 LAN CIDR 的 22/5900/445；SSH 侧建专用非管理员用户，`/etc/ssh/sshd_config.d/00-remoteops.conf` 设 `AllowUsers`、`PasswordAuthentication no`、`KbdInteractiveAuthentication no`，并用 `tailscale up --ssh=false` 避免两套 SSH 路径重叠；`pmset -a sleep 0 disksleep 0` 防睡。校验：`sudo sshd -T | grep -iE 'allowusers|passwordauthentication|permitrootlogin'`、`sudo pfctl -s Anchors`、`sudo pfctl -s info`、`tailscale ip -4`。风险：大版本升级可能重置 `/etc/pf.conf` 导致 anchor 丢失；Application Firewall 与 pf 叠加易误判；是否采用须由用户决定。
- **不装 Tailscale 时跨网 SSH**：**未找到** Apple/Tailscale 官方「必须 Tailscale」的绝对表述。依据 Notary 实测（无 22 监听、相关域名解析到 Cloudflare 代理 IP 不转发 22、未见路由器端口转发或公网 IPv6 直连）推断当前无跨网入口；除非另配端口转发/公网 IPv6 直连或 Tailscale 类 overlay。

## 四、无头 Mac 如何把 DS Bot 配对二维码给安卓扫

**源码穷尽核实**（本机 `/Users/a997/.dsh/profiles/desktop/node_modules/ds-bot`，v0.4.15）：

- QR 只在 React UI 渲染：`client.js:96639` 的 `QrCode2({ text: phone.pairing.uri })`；按钮在 `client.js:96674`（online「Show QR code」／离线「Turn on & pair」）；`client.js:96165-96182` `startPair` → `actions.phonePair()` → `client.js:40933` `call2("phone-pair")`。
- 宿主端 `src/host/phone.js:1369-1392` `case 'phone-pair'`：必须 `link !== null && combinedStatus() === 'online'`，取 `serverUrl()`，由 `registry.openPairing()` 生成一次性 `{code, browserCode, expiresAt}`；offer 含 `{server, hostDeviceId, hostKey, name: hostname()}`；`uri` 由 `pairingUri()`（`link.js:11498,11528-11538`）生成 `dsbot://pair?v=1&server=...&host=...&key=...&code=...&name=...`（`browserUri` 仅 official/custom-relay 生成）。UI 显示「The code works once」与剩余分钟。
- `src/host/phone.js:668-696` `serverUrl()`：custom-relay 直接返回 `data.server`。
- **结论**：源码无 headless 生成/导出 QR 的 CLI 或 HTTP 端点；配对材料只在宿主内存由 UI 动作触发后渲成 QR。[remote-access.md](https://github.com/Fei-Craft/DS-Bot/blob/main/src/host/skills/ds-bot-manual/references/remote-access.md) 明确边界：「Pairing is a user security action. There is no Bot configuration tool for enabling phone access or silently pairing a device. Do not copy pairing material into public chats.」

**custom-relay 准确字段**：UI「Settings → Connect → Phone」→ 选 **Custom relay** → Server（placeholder `wss://relay.example.com/v1/link`）→ Test / Save；`client.js:96117` `actions.phoneSet({ mode: "custom-relay", server: server.trim() })`，official 常量 `wss://relay.dsbot.app/v1/link`（`client.js:95902`）。按此填 `wss://relay.mossdock.autos/v1/link`（路径以实际部署为准）。浏览器远程还需 Relay Server 提供导出的 mobile web build（remote-access.md、mobile/README.md）。

**无头 Mac 上仅列为事实的替代途径**：DSH Web 已在 `127.0.0.1:59056` 运行，可从同网另一设备浏览器打开该 Web UI 点「Show QR code」（所需令牌与跨设备可达性未核实）；UI 另有「Open in a browser / Copy browser link」（`client.js:96646-96652`，仅 official/custom-relay）；最保守是给 Mac 接显示器或用屏幕共享本地点击。安全边界：QR 一次性且过期、配对材料不得进聊天或公共渠道、丢失设备在 Phones 里 Remove。

## 五、用户须本人操作的清单

已存在/已配置（据 Notary 盘点与本轮核实）：DSH Web `127.0.0.1:59056`、`ds-harness-remote 0.6.11`、`relay.dsbot.app` 可达、`relay.mossdock.autos` 由 Notary 部署中；SSH 未开、Tailscale 未装、无任何手机配对。

1. 安卓安装 DSH Go APK 与 DS Bot APK（校验 SHA256）。
2. Mac「系统设置 → 通用 → 共享 → 远程登录」输管理员密码开启，或授权 `sudo systemsetup -setremotelogin on`。
3. 若走 Tailscale：授权 `sudo tailscaled install-system-daemon`，`tailscale up` 并用手机浏览器批准登录 URL，核对 `tailscale ip -4`。
4. DSH Go 添加 SSH 主机（`100.x` / `a997` / `22` / 密码或私钥，核对指纹），按需选 Managed DSH `dsh web` 或 Existing DSH 填端口+启动令牌。
5. DS Bot「Settings → Connect → Phone」选 Custom relay，填 `wss://relay.mossdock.autos/v1/link` → Test/Save → 点「Show QR code」，用 DS Bot 安卓 App 扫码并核对设备指纹。
6. 丢失设备时在 Phones 里 Remove。

## 六、不确定与未核实

- 未找到 DS Bot headless 生成/导出配对 QR 的 CLI / HTTP 端点。
- 未核实 `127.0.0.1:59056` 的登录令牌与跨设备访问方式，以及 Existing DSH 所需具体端口与启动令牌值（未读取任何凭据）。
- 未核实开源 `tailscaled` 在本机是否绝对免系统扩展或图形登录授权。
- 未找到「不装 Tailscale 跨网 SSH 必然不可用」的官方绝对说法；路由器端口转发/公网 IPv6 状态未知。
- 未核实 Managed DSH 的 `dsh web` 是否与桌面已运行 DSH 争用同一 profile。
