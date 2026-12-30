---
id: "f928bacf-03a1-48fb-9eed-ec072f648497"
title: "guardian.py：Mac+Docker 边缘栈（relay→Caddy→rclone）单机自愈系统 —— 探测/归因/修复/复检/升级五段设计、13 项检查与 6 次故障注入实证（2026-12-11）"
description: "Mossdock IPv6 边缘栈自愈守护进程的可复用设计与操作规程：13 项检查清单（含经 relay 带 SNI 的真请求、容器内 Caddyfile 存在性、DNS 漂移、证书天数、反向心跳）、修复动作白名单 + flock/冷却/小时预算/连续失败升级 + 依赖归因 + 就绪等待 + 全局复检 + JSONL 事件流；6 次故障注入的实际结果与暴露出的三类设计缺陷；launchd 上下文与终端权限差异（EPERM/TCC 网络卷）；以及 watchtower 归档、docker restart 不重启 unhealthy、autoheal 无冷却、gatus failure-threshold、goss 漂移断言的开源调研结论。"
status: "active"
created_at: "2026-12-11T04:19:18.906Z"
updated_at: "2026-12-11T04:19:18.906Z"
content_hash: "93db5504b56a0a02e8ee8a2e90cda9db913203a99e11686d1e51d0acad970f04"
source_paths:
  - "stacks/edge/ipv6/guardian.py"
  - "stacks/edge/ipv6/GUARDIAN.md"
  - "stacks/edge/ipv6/local.mossdock.guardian.plist"
  - "_work/selfheal-research.md"
session_ids:
  - "mnemon-review-v1-e9c1df50-1b19-43d7-9d48-e9db487129cd"
memory_body_ids:
  []
---

# guardian.py：Mossdock IPv6 边缘栈的单机自愈守护（2026-12-11）

> 关系：本文是同一栈的**第五层**成果，把前三份排障文档的判据固化成自动化。
> - `4874d007-0c8b-46b4-80ec-e76149d0d035`（Caddy 单文件 bind 换 inode 静默掉挂 + healthcheck.sh 三层自检）——`healthcheck.sh` 是 guardian 的前身；
> - `9d291024-2e1d-4ddb-8940-2104f8516163`（relay.py asyncio 事件循环卡死 23 天）；
> - `64a46d0d-5a17-45ed-86b4-81f58c9fd786`（Clash Verge TUN 抢 IPv6 默认路由 → `/etc/hosts` 指 `::1`）。
>
> 那三份解决「单点为什么坏」；本文解决「坏了能不能自己好，且不把自己搞挂」。`healthcheck.sh` 已被 guardian 取代，`maintenance.sh` 里的旧自检调用已移除。

## 场景与动机

边缘栈在两周内出现两类**静默故障**：relay 进程活着但事件循环卡死（TCP 握手照旧完成，用户态不转发）、Caddy 容器 `Up` 但配置挂载已掉（靠内存旧配置继续服务）。两者共同点：**`docker ps` / 端口探测 / 域名有响应 全都看着正常**。用户明确要求「发现问题自动修复 + 防御」，并要求参考开源实践后再动手。

## 拓扑与产物位置

```
外部 IPv6 → 光猫 → 路由 → Mac:443 relay.py
        → 127.0.0.1:18443 mossdock-ipv6-https (caddy:2-alpine)
        → mossdock-webdav (rclone, /data = /Volumes/NAS/WebDAV)
```

| 产物 | 路径 |
|---|---|
| 守护进程 | `~/Library/Application Support/Mossdock IPv6/guardian.py` |
| 调度 | `~/Library/LaunchAgents/local.mossdock.guardian.plist`，`StartInterval` 120 秒 |
| 人读日志 | 同目录 `guardian.log`（+ `guardian.out.log`） |
| 机器事件流 | 同目录 `guardian_events.jsonl`（`kind: fail/action` + `ts/check/ok/detail/action`） |
| 状态文件 | 同目录，记录每项 `连续失败=N` 与最近周期 |
| 文档 | `mossdock-homelab/stacks/edge/ipv6/GUARDIAN.md` |
| 仓库镜像 | `mossdock-homelab/stacks/edge/ipv6/`（`guardian.py`、`GUARDIAN.md`、`local.mossdock.guardian.plist`） |
| 调研报告 | `_work/selfheal-research.md` |

## 分层设计（核心结论，比功能清单重要）

**探测（黑盒端到端断言）→ 归因（依赖失败不误伤下游）→ 修复（白名单 + 冷却 + 预算）→ 复检（以修复后结果为准）→ 升级（连续失败停止重试并通知）**

四条硬规则：

1. **绝不用「容器 running」当健康。** 端到端必须带 SNI 经 relay 打真 HTTPS 请求，判 `401/200/207` 为链路健康（401 = 要认证 = 通）。
2. **修复前先归因。** 上游坏了，下游的 FAIL 是症状不是病因；只修最上游那一项。
3. **任何修复动作必须有界。** 每次动作都有冷却与小时预算，否则抖动会被放大成重启风暴。
4. **报告以复检为准。** 一轮动作全部做完再整体复检一次，否则会把「已恢复」误报成「未解决」。

## 13 项检查

| # | 检查 | 判据 / 抓什么 |
|---|---|---|
| 1 | `containers` | 3 个 `mossdock-*` 容器均 running |
| 2 | `relay_process` | relay 进程存在（PID 记录进 state） |
| 3 | `relay_listen` | `*:443` 的监听者确实是 relay（不是别的进程抢端口） |
| 4 | `relay_forward` | **经 relay 带 SNI** 请求 → 期望 401/200/207（专抓假死） |
| 5 | `caddy_config` | 容器内 `/etc/caddy/Caddyfile` 存在（专抓单文件 bind 换 inode 掉挂） |
| 6 | `webdav_backend` | rclone 后端返回 401（待认证 = 存活） |
| 7 | `domains` | `dav6` / `photos6` / `books6` 三域名各自期望码 |
| 8 | `dns_drift` | 三域名 AAAA 与本机当前 GUA 是否一致 |
| 9 | `cert` | 证书剩余天数（用 `openssl x509 -checkend`/`notAfter` 解析；初版「格式未解析」是解析 bug，已改为输出「N 天后到期」） |
| 10 | `disk` | 根分区剩余空间 |
| 11 | `nas_mount` | NAS 挂载存在；**launchd 上下文只判可读**，写测仅在交互模式做 |
| 12 | `maintenance_heartbeat` | **反向心跳**：`maintenance.log` 是否 48 小时内有更新 —— 抓「该发生的事没发生」的静默故障（`ddns.py`/`acme.sh` 悄悄死掉） |
| 13 | `tun_selfaccess` | 自连被 Clash Verge TUN 拦截时，确认 hosts `::1` 兜底仍在 |

## 修复动作白名单与安全阀

- 动作：`restart_containers`、`restart_relay`、`recreate_caddy`（compose 重建以重新绑定挂载）、`restart_webdav`、`run_ddns`、`run_maintenance`。
- `flock` 单实例：launchd 与手跑不并发（实测第二个实例被拒）。
- 同动作 **10 分钟冷却**；**每小时最多 6 次**。
- 同一检查**连续失败 3 次 → 停自动修复 1 小时 + 弹通知**（对应 gatus 的 `failure-threshold`）。
- 拉起容器后**等就绪**再复检。
- 一轮动作做完**全局复检**，报告以复检为准。
- 只碰 3 个 `mossdock-*` 容器，**不删数据、不动卷**；磁盘满 / NAS 掉挂 / 证书私钥异常只报警。
- 退出码语义：launchd 恒 0（避免被当成失败反复拉起），CLI 可加 `--strict` 取真实退出码。

## 故障注入实证（6 次，全部通过）

| 注入 | 观察 | 结论 |
|---|---|---|
| `kill -9` relay | launchd KeepAlive 秒级拉起（新 PID 81831） | launchd 是第一道防线，非 guardian |
| `kill -STOP` relay（假死） | `relay_forward=000` → `restart_relay` → 恢复 401 | **抓假死必须靠端到端转发测试** |
| `docker stop webdav` | 检测到 `exited` → 拉起 → `dav6 401` | 容器检查需带自动拉起 |
| `docker stop` Caddy | 只执行 1 次正确修复；webdav 与证书未被误重启 | 依赖归因 + 就绪等待生效 |
| 并发两实例 | 第二个被 flock 拒绝 | 单实例锁有效 |
| launchd 上下文跑一轮 | 12/12（后 13/13）全绿 | 见下节权限差异 |

注入过程中暴露并修掉的三类自身缺陷（这是最值得复用的部分）：

1. **同轮冷却导致漏检**：注入①里 `domains` 因冷却未复检 → 加「修复后复检」。
2. **归因错误导致误伤**：注入③中 webdav 挂掉使 `relay_forward` 报 502，guardian 顺手重启了**本来健康**的 relay → 加依赖归因（`SKIP restart_relay: 上游 webdav_backend 异常`）。
3. **判定时机过早**：注入②里已恢复的项被标「未解决」→ 改为全部动作后统一复检，并清理未解决列表。

## launchd 上下文 ≠ 终端上下文（易踩）

- 同一脚本在终端手跑通过、在 launchd 里 `FAIL nas_mount: [Errno 1] Operation not permitted`：macOS 隐私保护（TCC）未授权该 LaunchAgent 访问网络卷，连 `os.listdir('/Volumes/NAS/WebDAV')` 都被拒。
- 这不是 NAS 故障。处理：把 `EPERM` 归为「权限上下文、非故障」，写测只在交互模式执行，读测失败也降级为提示。
- 通用规则：**检查项的判据要按执行上下文设计**，否则每天误报几十次，人就会开始忽略告警。

## 开源调研结论（可核）

| 发现 | 对我们的意义 |
|---|---|
| `containrrr/watchtower` 仓库已归档（最后 release v1.7.1 / 2023-11-11） | 不再用于更新 |
| Docker `restart: always` **不会**重启 `unhealthy` 容器（moby #49161、#28400 仍 open） | 「容器 running」不能当健康 |
| `willfarrell/docker-autoheal` 无冷却/退避参数 | 直接用会把抖动放大成重启风暴 |
| `TwiN/gatus` 的 `failure-threshold` | 对应「连续 N 次失败才动作/升级」 |
| `goss` 做配置漂移断言 | 对应 `caddy_config` 的最小实现 |

## 运维命令

```bash
cd ~/"Library/Application Support/Mossdock IPv6"
python3 guardian.py doctor          # 体检（只读）
python3 guardian.py report          # 最近状态与动作
tail -f guardian.log                # 人读
tail -f guardian_events.jsonl       # 机器事件流（后续可接看板）
launchctl print gui/$UID/local.mossdock.guardian   # 调度状态（最近退出码应为 0）
```

## 不适用 / 边界

- **磁盘满、NAS 掉挂、证书私钥丢失**需要人判断 → 只报警不自动修。
- **无 IPv6 的客户端**连纯 IPv6 服务是协议边界，自愈无法解决；那种场景只能加中继（VPS/Tailscale）。
- 自愈系统的最大风险不是「修不动」，而是「修错对象」与「无限重试」；任何新增检查项都必须同时给出归因关系与动作上界，否则不要上线。
