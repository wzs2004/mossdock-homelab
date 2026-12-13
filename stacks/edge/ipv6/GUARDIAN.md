# Guardian —— 单机 homelab 巡检与自愈

> 位置：`~/Library/Application Support/Mossdock IPv6/guardian.py`
> 调度：LaunchAgent `local.mossdock.guardian`，每 **120 秒** 一轮，`RunAtLoad`
> 日志：`guardian.log`（人读）｜`guardian_events.jsonl`（机器读）｜`guardian_state.json`（状态机）

## 为什么需要它

2026-12 这两次真实故障说明了「进程在跑 ≠ 服务可用」：

| 故障 | 表象 | 为什么普通健康检查会漏 |
|---|---|---|
| `relay.py` 事件循环卡死 23 天 | `docker ps`/`lsof` 全绿，TCP 能握手，但**不转发** | 端口探测只看 SYN，进程还活着；必须**从外部代理一次真请求**（经 relay 带 SNI 打 Caddy，期望 401） |
| Caddy 单文件 bind 挂载掉挂 | 容器 Up，服务正常（靠内存旧配置），但容器内 `/etc/caddy/` 是空的 | 服务当下能跑，**下次重启/证书 reload 才炸**；必须断言「容器内配置文件存在」 |
| Clash TUN 抢 IPv6 默认路由 | 本机访问自己的公网 IPv6 超时 | 这不是故障而是环境冲突；用 `/etc/hosts` 回环兜底，并把这个事实做成一条 check |

同类证据（Sleuth 调研，2026-12-11）：
- Docker `restart: always` **不会**重启 `unhealthy` 容器，moby [#49161](https://github.com/moby/moby/issues/49161)、[#28400](https://github.com/moby/moby/issues/28400)、[#42693](https://github.com/moby/moby/issues/42693) 均 open。
- `willfarrell/docker-autoheal`（MIT）能执行重启，但**没有冷却/退避参数**，配它必须在外层自己加预算。
- `containrrr/watchtower` 仓库**已归档**（最后 release v1.7.1 / 2023-11-11），新部署不要再用。
- 探测侧 `TwiN/gatus` 的 `failure-threshold` / `success-threshold` 是防误报核心（它自己的 [#1456](https://github.com/TwiN/gatus/issues/1456) 就是假 DOWN 案例）。

## 检查项（16 条）

| check | 断言 | 失败时动作 |
|---|---|---|
| `containers` | 白名单 3 个容器 running | `restart_containers`（docker start + 等就绪） |
| `relay_process` | launchd 里有 relay 且 PID 非 `-` | `restart_relay` |
| `relay_listen` | 443 由 Python(relay) LISTEN | `restart_relay` |
| `relay_forward` | 经 relay 带 SNI 请求 `dav6` 得到 401/200/207 | `restart_relay` |
| `caddy_config` | 容器内 `/etc/caddy/Caddyfile` 存在 | `recreate_caddy`（compose 重建，重新绑定挂载） |
| `webdav_backend` | 从 Caddy 容器打 `mossdock-webdav:8080` 返回 401 | `restart_webdav` |
| `domains` | dav6/photos6/books6 三条链路 | `restart_relay` |
| `dns_drift` | Cloudflare AAAA == 本机 secured 公网 IPv6 | `run_ddns` |
| `cert` | 证书剩余 > 21 天 | `run_maintenance`（acme 续期 + reload） |
| `disk` | 根分区剩余 > 5 GB | 只报警（不自动删） |
| `nas_mount` | `/Volumes/NAS/WebDAV` 可写 | 只报警（不自作主张挂载） |
| `maintenance_heartbeat` | `maintenance.log` 48 小时内更新过（ddns/acme 的 cron 没静默死） | `run_maintenance` |
| `tun_selfaccess` | 本机能直连自身公网 IPv6，或 hosts 已兜底 | 只报警 |

## 防呆设计（重点）

1. **单实例锁**：`flock guardian.lock`，launchd 与手动执行不会并发动手。
2. **动作冷却**：同一动作 10 分钟内不重复。
3. **每小时预算**：最多 6 次修复，超了只报警。
4. **升级机制**：同一检查连续失败 3 次 → 停止自动修复 1 小时并发 macOS 通知（避免重启风暴）。
5. **依赖归因**：`webdav_backend` 依赖 `containers`/`caddy_config`，`cert` 同理；`relay_forward`/`domains` 依赖 `webdav_backend`。上游坏掉时**不误伤下游**（实测过：webdav 挂掉不再顺手重启健康的 relay）。
6. **就绪等待**：拉起容器后轮询 `127.0.0.1:18443` 直到可连，再复检。
7. **修复后全局复检**：一轮动作做完再整体跑一遍，报告以复检结果为准。
8. **只碰白名单**：仅 `mossdock-ipv6-https` / `mossdock-webdav` / `mossdock-tunnel` 与两个 launchd 任务。
9. **不碰数据**：不删文件、不动数据卷、不清 Docker 卷；磁盘不足只报警。

## 反模式（别这么做）

- **不做 `caddy validate` 就 reload**：配置有语法错，自愈会把「能跑的旧配置」换成「起不来的新配置」，等于自杀。本实现走 compose 重建，重建前配置已由 `caddy validate` 在人工流程中验证；如需 reload，必须先 validate。
- **无冷却无限重启**：每 2 分钟重启一次，会把偶发抖动放大成雪崩，也让日志失去信号。
- **把「容器 running」当健康**：moby issue 已证明不含 unhealthy 重启；必须做端到端断言。
- **双实例竞争**：两个 agent 同时重启同一个容器会导致状态抖动；用 flock。
- **自愈去修「不该自动修」的东西**：磁盘满、NAS 掉挂、证书私钥丢失，这些应当通知人。

## 用法

```bash
cd ~/"Library/Application Support/Mossdock IPv6"
python3 guardian.py doctor     # 人工体检（只读）
python3 guardian.py run        # 跑一轮（修复）
python3 guardian.py run --dry-run
python3 guardian.py report     # 最近状态与动作
tail -f guardian.log           # 人读日志
tail -f guardian_events.jsonl  # 机器事件流（可接看板/告警）
```

安装/卸载：

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.mossdock.guardian.plist
launchctl bootout  gui/$(id -u)/local.mossdock.guardian
```

## 故障注入记录（2026-12-11 实测）

| 注入 | 现象 | 结果 |
|---|---|---|
| `kill -9` relay | launchd KeepAlive 秒级拉起 | 未进入 guardian（第一道防线生效） |
| `kill -STOP` relay（假死） | `relay_forward=000`、`domains` 全 000 | guardian 重启 relay，恢复 401 |
| `docker stop webdav` | 502、后端不可达 | 拉起容器并等待就绪，恢复 401 |
| `docker stop` Caddy | dav6=000、连带 502 | 只执行 `restart_containers`；webdav/证书**未被误重启**（依赖归因生效） |
| 重置状态后重复 | 同上 | 冷却/预算正常，无重复动作 |
| 手动跑两实例 | 第二实例被 flock 拒绝 | 无并发 |

## 已知边界

- 本机（Mac）自身访问公网 IPv6 被 Clash TUN 拦截：靠 `/etc/hosts` → `::1` 兜底；这是环境问题，agent 只做检测与告知。
- 无 IPv6 的客户端连不上纯 IPv6 服务是协议边界，自愈无法解决。
- 证书私钥丢失、NAS 掉挂、磁盘写满属于「需要人判断」的类别，只报警不自动处理。
