---
id: "4874d007-0c8b-46b4-80ec-e76149d0d035"
title: "Caddy 单文件 bind 挂载换 inode 静默掉挂 + edge 全栈自检升级（mossdock IPv6 栈，2026-12-11）"
description: "dav6 Zotero 同步排障的第三层故障：Caddy 容器内 /etc/caddy 变空目录（宿主 Caddyfile 被编辑器改写换了 inode，单文件 bind 仍绑已删除的旧 inode，进程靠内存旧配置运行）的判据、目录挂载修复与验收；以及 healthcheck.sh 从「只盯 relay」升级为 Caddyfile 可见性→relay→Caddy→rclone 三层自检，含自检自身 grep -c 重复计数与 docker 路径写错的误报修正。"
status: "active"
created_at: "2026-12-11T03:54:28.980Z"
updated_at: "2026-12-11T03:54:28.980Z"
content_hash: "993b149a4cb4a53c41368b76f7e267ab10d9b0faad3d5c07b10b15ef0ba7f4ac"
source_paths:
  - "stacks/edge/compose.yaml"
  - "stacks/edge/ipv6/Caddyfile"
  - "stacks/edge/ipv6/relay.py"
  - "stacks/edge/ipv6/healthcheck.sh"
  - "stacks/edge/ipv6/maintenance.sh"
session_ids:
  - "mnemon-review-v1-07e07ab7-ee3f-48e4-9811-c28216c3dfb0"
memory_body_ids:
  []
---

# Caddy 单文件 bind 挂载静默掉挂 + edge 全栈自检升级（2026-12-11）

> 关系：接续 `9d291024-2e1d-4ddb-8940-2104f8516163`（relay.py asyncio 事件循环卡死）与
> `64a46d0d-5a17-45ed-86b4-81f58c9fd786`（Clash Verge TUN 抢 IPv6 默认路由 → /etc/hosts 指 `::1`）。
> 那两份解决的是「relay 假死」和「本机自访问不通」；本文是同一场排障里被它们遮盖的**第三层硬故障**：
> 反代容器根本没读到配置文件。三者叠加才是「Zotero 同步一直转圈」的完整成因。

## 拓扑（未变）

```
外部 IPv6 → 光猫 HX5-9saLite (192.168.1.1) → TP-LINK TL-WDR5620 (192.168.0.1)
        → Mac:443 relay.py (Python, *:443 LISTEN, LaunchAgent local.mossdock.ipv6-relay)
        → 127.0.0.1:18443 容器 mossdock-ipv6-https (caddy:2-alpine)
        → mossdock-webdav (rclone, [::]:8080, /data = /Volumes/NAS/WebDAV)
```

- 域名：`dav6` / `photos6` / `books6` 均为 **仅 AAAA**，由 `ddns.py`（launchd 每 15 分钟）指向本机 GUA。
- 组件持久化位置：`~/Library/Application Support/Mossdock IPv6/`（`relay.py`、`ddns.py`、
  `healthcheck.sh`、`maintenance.sh`、`certs/fullchain.cer` + `dav6.mossdock.autos.key`、`launchd/`）。
- 仓库镜像：`/Users/a997/Documents/Codex/mossdock-homelab/stacks/edge/`，其中 `compose.yaml` 定义
  `ipv6-https` 服务，`stacks/edge/ipv6/` 放 `Caddyfile`、`relay.py`、`healthcheck.sh`、`maintenance.sh`、`ddns.py`。

## 症状与判据（关键：服务「看着全程正常」）

| 观测 | 值 | 说明 |
|---|---|---|
| 容器状态 | `mossdock-ipv6-https Up 8 days` | 一直在跑，无重启、无 CrashLoop |
| 容器内 `ls /etc/caddy` | **total 0（空目录）** | `Caddyfile` 完全不在 |
| 容器内 `caddy validate --config /etc/caddy/Caddyfile` | `open /etc/caddy/Caddyfile: no such file or directory` | 配置文件读不到 |
| 宿主 `stacks/edge/ipv6/Caddyfile` | 存在，1217 字节，mtime **12-07 19:24** | 宿主一切正常 |
| 容器内 `/certs`、`/srv/lr` | 正常可见 | 只有「单文件」那一条挂载坏了 |
| 容器进程 | `1 root caddy run --config /etc/caddy/Caddyfile` | 靠**内存中已加载的旧配置**继续服务 |
| 三域名实测 | dav6 401 / photos6 200 / books6 200 | 外观完全正常，掩盖故障 |

结论：**「容器 Up + 域名有响应」不能证明配置挂载健康**。这类故障在下一次 `docker restart`、
compose 重建、或证书轮换触发 reload 的瞬间才会集体爆发成 502。

## 根因：Docker 单文件 bind mount 绑的是 inode，不是路径

- `compose.yaml` 原文：`- ./ipv6/Caddyfile:/etc/caddy/Caddyfile:ro` —— 单文件 bind。
- 12-07 19:24 该文件被「编辑器式保存」（写临时文件 + rename 覆盖），**inode 换了**；容器 8 天前启动，
  挂载点仍指向**已被删除的旧 inode**。
- 于是容器内该挂载点退化成空目录（`/etc/caddy` 里什么也没有），而进程启动时已把配置读进内存，
  照旧对外提供 vhost 与证书，形成「静默降级」。
- 同 compose 里的 `/certs`、`/srv/lr` 是**目录**挂载，目录条目每次解析，不受 inode 替换影响 —— 所以只有
  Caddyfile 这一条坏了，这本身就是最快的定位线索（「同容器里别的挂载还好，只有单文件那条空」）。

## 修复（两步，均已在现场验证）

```bash
# 1) compose.yaml：单文件 bind → 目录 bind
#    改前备份 compose.yaml.bak-*
#    - ./ipv6/Caddyfile:/etc/caddy/Caddyfile:ro
#    + ./ipv6:/etc/caddy:ro          # 挂目录：宿主文件被重写换 inode 也不会掉挂载
# 2) 重建容器（先 validate 再 up，避免带坏配置上线）
docker exec mossdock-ipv6-https caddy validate --config /etc/caddy/Caddyfile   # -> Valid configuration
docker compose -f stacks/edge/compose.yaml up -d ipv6-https
```

验收（缺一不可）：

```bash
docker exec mossdock-ipv6-https ls -l /etc/caddy/Caddyfile     # 应回到 1217 字节
docker exec mossdock-ipv6-https ls -l /certs/fullchain.cer      # 证书仍可见
# 经 relay 回环逐个域名验证，避免被 Clash TUN 污染
curl -sk -o /dev/null -w 'dav6 %{http_code}\n'    https://dav6.mossdock.autos
curl -sk -o /dev/null -w 'photos6 %{http_code}\n' https://photos6.mossdock.autos
curl -sk -o /dev/null -w 'books6 %{http_code}\n'  https://books6.mossdock.autos
# 期望 401 / 200 / 200（dav6 需认证属正常），容器日志出现 serving initial configuration
```

注意 `up -d` 时可能出现 `a network with name mossdock-edge exists but was not created by compose` 的警告 ——
是网络已存在、非本次问题的噪音，不影响结果。

## 自检升级：从「只盯 relay」到三层全栈

原 `healthcheck.sh` 只检查经 `::1` 打 dav6 是否 401，这恰好**抓不到**本次故障（内存旧配置照样返回 401）。
升级后的三层检查顺序（任一失败就修复 + 落 `health.log`）：

1. **配置可见性**：`docker exec mossdock-ipv6-https test -f /etc/caddy/Caddyfile` —— 掉了说明 bind 又坏了，重建容器。
2. **relay → Caddy**：`curl --resolve dav6.mossdock.autos:443:127.0.0.1`，非 401/200/207 则 `launchctl kickstart -k local.mossdock.ipv6-relay`。
3. **rclone 后端**：从 Caddy 容器内探 `mossdock-webdav:8080`，异常则 `docker restart mossdock-webdav`。

调度：`launchd` `StartInterval 900`，且写在 `maintenance.sh` 第一行（维护脚本被手动跑时也覆盖自检）。

### 自检脚本自己的两个 bug（容易误报，已修）

- `grep -c '401'` 对 wget 输出计数得 **2**（wget 把状态行与错误行各打一遍），导致「后端不可达」误判 →
  改为不按行数计数，改判 `HTTP/1.1 401`/`200` 是否出现一次。
- docker 二进制写死 `/usr/local/bin/docker`，该路径在 macOS + Docker Desktop 下不存在 → 全部检查假失败 →
  改为 `command -v docker` 解析。

修完实跑：`2026-12-11 11:52:11 ok relay=401 stack=up`。

## 可复用口径（本次最值钱的部分）

1. **单文件 bind mount 是易碎品**：任何可能被编辑器/部署脚本重写的文件（配置文件、证书、`.env`），
   挂**目录**而不是挂文件。判断技巧：同容器里其他挂载正常、只有单文件那条挂载点空 → 几乎必然是换 inode。
2. **对照组实验法定位**：`/certs`、`/srv/lr` 正常而 `/etc/caddy` 空，直接把「整个 volume 系统坏了」排除到「单文件挂载」。
3. **静默降级的识别**：进程用内存态运行 + 配置文件读取失败，是一类不会报警的故障；
   验证口径必须是「容器内能读到配置」，不是「域名能访问」。
4. **自检脚本先证明自己**：新增的检查第一次运行就报故障时，先怀疑脚本（grep 计数、工具路径），
   再怀疑被测对象 —— 本次脚本误报差点被当成真实的 rclone 故障。
5. **纯 IPv6 的协议边界**：`dav6`/`photos6`/`books6` 只有 AAAA，IPv4-only 网络（部分酒店、办公室、
   Wi-Fi 无 IPv6）在协议层无法连接；顺带的两个已知限制：手机同 Wi-Fi 打不开是**路由器无 IPv6 hairpin**（蜂窝正常），
   Cloudflare 隧道域名 `dav.mossdock.autos` 有 **100 MB 单请求上限**，大 PDF 上传会失败，只能当应急。

## 运维落点

- 修复已回写仓库 `stacks/edge/ipv6/`：`relay.py`（回环放行 + `relay-conn.log`）、`healthcheck.sh`（三层版）、
  `maintenance.sh`（含自检调用）；`compose.yaml` 改动前留 `compose.yaml.bak-*`。
- 判读入口：`~/Library/Application Support/Mossdock IPv6/health.log`（每 15 分钟一行）、
  `relay-conn.log`（唯一可信的「外网真的进来了」证据）。
- 证书：`certs/fullchain.cer` 有效期至 **2027-02-11**；挂载修好后 reload/轮换路径才真正可用。
