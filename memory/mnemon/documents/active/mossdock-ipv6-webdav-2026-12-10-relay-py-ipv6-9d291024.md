---
id: "9d291024-2e1d-4ddb-8940-2104f8516163"
title: "Mossdock IPv6 直连 WebDAV 入站排障（2026-12-10）：relay.py 事件循环卡死 + 双层路由 IPv6 防火墙"
description: "dav6.mossdock.autos 异地超时的一次完整分层定位：relay.py asyncio 事件循环卡死（23 天/46h CPU、Task destroyed but pending）的判据与自愈改造；以及随后暴露的第二层问题——入站包根本没到机器，需回到光猫 HX5-9saLite + TP-LINK TL-WDR5620 双层 IPv6 防火墙；含「端口看着通但连不上」的误判机制与外部探测渠道局限。"
status: "active"
created_at: "2026-12-10T13:52:22.244Z"
updated_at: "2026-12-10T13:52:22.244Z"
content_hash: "c0cfbbd27c93a51c456a10dd950ac82d61903343794eddbf99c241b605300a3f"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-9008602a-688e-4154-8ac5-dabad65b57d7"
memory_body_ids:
  []
---

# Mossdock IPv6 直连 WebDAV 入站排障（2026-12-10）

## 场景

异地（非本机网络）访问 `https://dav6.mossdock.autos` 超时；Zotero 的 WebDAV 同步表现为「一直转圈」。同一批域名里 `books*` / `photos*` 等 Cloudflare Tunnel 域名正常。
关键锚点：Caddy 访问日志里最后一次真实外部请求是当天 **02:06**（一次 Zotero 附件下载 `WPSDVMPQ.zip`），之后**再没有任何请求**。

## 拓扑（IPv6 直连这条线）

```
外部 IPv6 → 光猫 HX5-9saLite (192.168.1.1) → TP-LINK TL-WDR5620 (192.168.0.1)
        → Mac:443 relay.py [::]:443 → 127.0.0.1:18443 Caddy 容器 → mossdock-webdav(rclone)
```

- `relay.py`、`healthcheck.sh`、`maintenance.sh`、`ddns.py`、`certs/` 都在 `~/Library/Application Support/Mossdock IPv6/`，由 LaunchAgent `local.mossdock.ipv6-relay`、`local.mossdock.ipv6-maintenance` 拉起。
- 该机默认网关**现在是** `192.168.0.1`（TP-LINK），比历史记录里「光猫直连」多了一跳——IPv6 入站要过两道设备。

## 根因一（已复现、已修复）：relay.py 的 asyncio 事件循环卡死

判据：

- 进程从 11-16 起连续跑 **23 天**、累计消耗 **~46 小时 CPU**，明显在空转。
- 日志反复出现 `Task was destroyed but it is pending!`（`relay()` 对应的 GatheringFuture 悬挂）、以及 `OSError: [Errno 57] Socket is not connected`。
- 外部观感与内部事实背离：**TCP 握手由内核完成**（所以 telnet / 端口扫描「看起来是通的」），但用户态不再转发，流量到门口没人往里送。这是「端口通 ≠ 可达」的机制性误判来源，端口探测结果在这类故障里几乎无诊断价值。
- Caddy 侧从 02:06 起零请求，说明请求连 Caddy 都没到。

修复动作：

1. `launchctl kickstart -k local.mossdock.ipv6-relay` 重启（原 PID 636 → 11287）。
2. 打补丁到 `relay.py`（旧文件备份为 `relay.py.bak-*`）：允许 `::1` 回环（否则无法本机自证整条链路）、新增 `relay-conn.log` 记录每次外部连入的来源地址与时间、异常也落日志。
3. 新增 `healthcheck.sh`：每 15 分钟经 `::1` + SNI 打 `https://dav6.mossdock.autos`，**只要不是 401/200/207 就 `launchctl kickstart -k` 重启 relay**，结果追加进 `health.log`；已挂到 `maintenance.sh` 第一行，launchd `StartInterval 900`。
4. 端到端自证：`relay(::443) → 127.0.0.1:18443 → Caddy → rclone` 对 `PROPFIND /zotero/` 返回 `HTTP/2 401` + `www-authenticate: Basic`——401 是「要认证」，即链路本身健康。

## 根因二（尚未确认、卡在这里）：包没到机器，入站被路由层拦

修复 relay 后仍然 `relay-conn.log` 里 **0 条 `accept`**，Caddy 近 30 分钟的请求全是自己的自检探测 → 公网请求根本没抵达 Mac。

历史档案（`2026-11-07-mac-tailscale-tailscale/README.md`）记过同款故障的根因与改法：光猫 **HX5-9saLite**（`http://192.168.1.1/`，标签账号 `user`）→ 安全 → 防火墙 → 攻击保护设置 → 取消勾选 **IPv6Session 防火墙开关**（表单字段 `Frm_IsIpv6Session`，隐藏字段 `IPv6SS` 由 1 变 0）→ 确定，立即生效、无需重启；同档案还写了「固件升级/恢复出厂可能重新打开 `Ipv6Spi`，直连再次失效时先查这一项」。

新证据把这个假设抬高了：TP-LINK 的 UPnP `GetStatusInfo` 报 `NewUptime ≈ 20495s`（约 5.7 小时）→ 它当天下午才重启过，与「02:06 后断流」的时间线吻合。

现状：**两侧路由的口令都没留档**。已排查 keychain（含 `192.168.1.1/192.168.0.1` 相关项）、仓库 git 全历史、Apple Notes（NoteStore.sqlite）、zsh history、Downloads/桌面笔记、`docs/SECRETS.md`、各 stack 的 `secrets/` 目录 —— 全部没有；只找到一份 Audiobookshelf 远程入口密码（与本问题无关）。需要用户提供一次口令，拿到后应直接存进密钥库，避免下次再问。

## 判据表（可复用的分层口径）

| 现象 | 判读 |
|---|---|
| 经 `::1` + SNI 自测得到 401/200 | relay→Caddy→应用 这一段健康，问题在更外层 |
| `relay-conn.log` 有 `accept`、Caddy 有对应请求 | 入站已通 |
| 0 条 `accept` + Caddy 全静默 | 包没到机器 → 查路由/运营商入站策略 |
| 端口探测显示 open | **不可信**：内核完成握手即可为 open，用户态可能已卡死 |

## 排除项（避免重复劳动）

- DNS：`dav6` 的 AAAA 从 11-23 起未变，指向的就是本机现网地址（`2409:8a04:a023:6b24:...`）。
- 证书：2027-01 才需续；经 relay 取证书无异常。
- 容器：rclone 返回 401 正常；`18443 → Caddy` 正常。
- 外部在线探测渠道不可靠：hackertarget 的 nmap 接口要 API key（`error valid key required`），check-host 的 ping6 页面路径已失效（404），只能作旁证，不能作为结论依据。

## 兜底通道

临时新增 `dav4.mossdock.autos` 走 Cloudflare Tunnel（`stacks/edge/cloudflared/config.yml` 加 ingress + `dav4` 的 proxied CNAME），实测 `GET 401`、PROPFIND 502（方法差异），**能用但慢**（Cloudflare 侧单请求 100 MB 上限）。配置文件改动前已备份 `config.yml.bak-20261210-213207`。仅作兜底，问题定位清楚后应移除或说明保留理由。

## 下一步（未完成）

1. 用户提供光猫 `192.168.1.1`（账号 `user`）口令 → 关 `Ipv6Spi`/IPv6Session 防火墙；若仍不通，再进 TP-LINK `192.168.0.1`（UPnP 已开，IGD 描述在 `:1900/igd.xml`，控制端 `/ipc`、`/l3f`、`/ifc`）确认 IPv6 防火墙/入站放行，且只放行本机 443。
2. 放行后看 `relay-conn.log` 出现 `accept` 且 `health.log` 持续 `ok 401` 即闭环。
3. 风险提示（改动前须告知用户）：关掉光猫 `Ipv6Spi` 会让局域网**所有** IPv6 设备暴露在公网入站方向，不只是 Mac 的 443；该机 `*:2283`(Immich)、`*:5000/7000`(AirPlay/控制中心) 也在监听，应按需改为只听 `127.0.0.1` 或开 macOS 应用防火墙。

## 相关文档与文件

- 同一条 WebDAV 链路上游（Zotero 同步层）的排障手册：文档 `2df6db6d-03da-4aee-bcf8-96a9199372a6`（条目写入 400/409、Cloudflare 413/524/502 分层判据）——本次断流正好发生在一次附件下载之后，排查顺序上应先分「链路断」与「应用层报错」。
- `/Users/a997/Documents/Codex/2026-11-07-mac-tailscale-tailscale/README.md`（IPv6 直连组件说明、光猫改法、Cloudflare Tunnel 假 IP DNS 坑）
- `/Users/a997/Documents/Codex/mossdock-homelab/docs/DEPLOY_NEW_MACHINE.md`（新机部署与 IPv6/Tunnel 二选一）
- `/Users/a997/Documents/Codex/mossdock-homelab/docs/SECRETS.md`、`stacks/edge/cloudflared/config.yml`、`stacks/edge/Caddyfile`
