---
id: "019037ef-a5a9-4f60-825a-9143496c4c32"
title: "115 网盘 → VidHub 播放链排障与结论书（2026-12-11）：strm + Caddy + playproxy 本地中转、115 CDN 三道门判据、guardian 扩到 16 项自愈"
description: "Mossdock 家庭影音播放链的可复用排障结论与操作规程：从 VidHub→dav6→Caddy→playproxy(11503)→115-Desktop(11500)→115 CDN 的完整拓扑与端口账本；为何 Python 自实现 CONNECT 隧道改走 curl 取流；curl --suppress-connect-headers 等三个隐蔽解析坑；判定「strm + IPv6 不可行」的三道门证据（无 AAAA / 线路 TLS RST / 直链 403 invalid signature）；guardian 从 13 项扩到 16 项（play_115 / strm_secret / play_e2e）；以及「端口被旧进程占住→假成功」这类排障教训与不可自动修的三类边界。"
status: "active"
created_at: "2026-12-11T15:19:24.999Z"
updated_at: "2026-12-11T15:19:24.999Z"
content_hash: "4379702a828a90c52568e21f859a37fe9442f26ca3f3480af34ff117987f8d27"
source_paths:
  - "stacks/edge/ipv6/guardian.py"
  - "stacks/edge/ipv6/GUARDIAN.md"
  - "stacks/edge/Caddyfile"
session_ids:
  - "mnemon-review-v1-57ea1c48-e72b-4605-b8e9-d36e89edbe9e"
memory_body_ids:
  []
---

# 115 → VidHub 播放链：排障结论与操作规程（2026-12-11）

> 关系：本文是同一边缘栈的**播放侧**分支，接在自愈守护之后。
> - `f928bacf-03a1-48fb-9eed-ec072f648497`（guardian.py 13 项检查 + 五段设计）——本文把它扩到 **16 项**，新增 `play_115` / `strm_secret` / `play_e2e`；
> - `9d291024-2e1d-4ddb-8940-2104f8516163`（dav6 的 relay/IPv6 入站排障）——本文的 dav6 入口依赖它，但本文证明**入站健康 ≠ 能播**；
> - `4874d007-0c8b-46b4-80ec-e76149d0d035`（Caddy 单文件 bind 换 inode 掉挂）——本文沿用「改配置先 validate 再 reload + 备份」规矩。

## 场景与目标

现象：VidHub 里能看到片单，点播放拉不出画面。用户诉求升级为两条：**(1) 别让同一个故障反复来找我；(2) 别骗我说「以后不会出问题」**——要的是自愈 + 明确的「需要人工」边界。

结论先行：**服务端没坏。断点在 115 的 CDN 侧**，具体是「无 IPv6 入口 + 按出口 IP 的 TLS 重置 + 直链签名与客户端会话绑定」三道门。`strm + IPv6` 这条路在协议层不成立，不是配置问题。

## 拓扑与端口账本（改动后为准）

```
VidHub → https://dav6.mossdock.autos/movie/...strm（只是指针）
       → Caddy（容器 mossdock-ipv6-https，127.0.0.1:18443）
       → reverse_proxy host.docker.internal:11503  ← playproxy.py（本文新增）
       → 115-Desktop 本地播放服务 127.0.0.1:11500  /play/{pickcode}/{file_name}
       → HTTP 302 → https://cdnfhnfile.115cdn.net/<hash>/<name>.mkv?t=&u=&s=&d=&k=&us=
       → 视频本体（在 115 云端，必须由某一端去取）
```

| 端口 | 占用者 | 备注 |
|---|---|---|
| 443 | `relay.py` | 公网 IPv6 入站 |
| 18443 | Caddy 容器 | 边缘 HTTPS |
| 11500 | 115-Desktop | 自带本地视频代理，OpenAPI **只有 `/play` 一个接口**，无下载接口 |
| 11501 | 115-Desktop 自带 WebDAV | 配置键 `webdavPort=11501`、`webdavEnabled`；**曾被 playproxy 抢占导致 WebDAV 被自动关闭** |
| 11502 | 115-Desktop 另一个服务 | `GET /` 回 `404 Not Found`，用途未明 |
| 11503 | `playproxy.py` | 迁移后的中转端口（`PLAY_LISTEN_PORT` 可覆盖） |

产物：`~/Library/Application Support/Mossdock IPv6/playproxy.py`（+ 同名 launchd plist，KeepAlive）；Caddy 侧见 `stacks/edge/Caddyfile`（容器内 `/etc/caddy/Caddyfile`）；guardian 见 `stacks/edge/ipv6/{guardian.py,GUARDIAN.md,local.mossdock.guardian.plist}`。

## 关键设计决定：不要自己写 CONNECT 隧道

Python 自实现的 HTTP CONNECT 隧道打同一个代理被拒（`SSLEOFError`），而 `curl` 走同一代理通。**判据：同一目标下「自实现失败 / curl 成功」时不要调试自实现，直接改成 shell 调 curl 取流**，把代理、Range、重定向、TLS 全部外包给 curl，中转只做转发。省掉的是 TLS 指纹、CONNECT 头、代理认证这一整类不可控细节。

### 三个隐蔽的解析坑（都会伪装成「CDN 坏了」）

1. **`curl -D -` 经代理会把 `HTTP/1.1 200 Connection established` 也写进响应头**，解析器把 CONNECT 的 200 当成最终响应 → 表现为「200，0 字节」。必须加 **`--suppress-connect-headers`**。
2. **`-L` + cookie jar 跟随 302 时，`--suppress-connect-headers` 与 `-D` 组合容易把中间响应混进最终头**——测试取流要区分「打印头」和「取字节」两种调用，别在一条命令里同时做。
3. **`--path-as-is` 不是签名问题的解**：试过之后直接 `000`（什么也没拿到）。「curl 归一化了百分号编码导致签名不符」这个假设**未被证据支持**，别再往这个方向花时间。

## 判定：115 CDN 的三道门（`strm + IPv6` 不可行的证据）

| # | 门 | 实测证据 | 与 IPv6 的关系 |
|---|---|---|---|
| ① | 目的地无 IPv6 | `dig AAAA cdnfhnfile.115cdn.net` 在 `@223.5.5.5` / `@119.29.29.29` / `@8.8.8.8` 全部只回 CNAME 链（`fhnfile.oss-enet.aliyuncs.com.` → `...gds.alibabadns.com.`）**无 AAAA**；A 记录 `39.156.231.9` / `39.173.161.18` / `106.8.129.98`；`curl -6` 实际落到 `::ffff:39.156.231.9`（IPv4-mapped，等于在走 IPv4） | **纯 IPv6 到不了目的地**，这一道就断了 |
| ② | 线路 TLS 重置 | 同时段 `TCP 80: OK`、`TCP 443: OK`，但 Client Hello 后 `SSL_ERROR_SYSCALL` / connection reset，`rc=35`；矩阵测试「直连 v4 / 直连 v6 / 经 Clash 7897 / 经 7890」× 「TLS1.2 / HTTP1.1 / 浏览器 UA / 带 Referer / 强制 IPv4」**全部 000 rc=35**；而当天中午 12:35 同一域名能拉到 1 MB（206，~1.4 MB/s） | 换 IPv6 躲不过（它没有 IPv6 入口）；**间歇性/风控型**，不是稳定封锁 |
| ③ | 直链签名 | TLS 恢复后返回 `403 {"message":"invalid signature","request_id":"..."}`（85 字节）；带 115 UA / Referer / cookie 均 403；抽 3 个不同 `.strm` 全部同现象 | 签名由 115 客户端按会话/出口 IP 生成，第三方拿不到 |

**旁证（防止把结论归错因）**：同一时刻 `115.com` → 200、`webapi.115.com` → 200（`proapi.115.com` → 404），**只有 CDN 域名被重置**。所以不是本机网络整体故障，也不是 dav6 / .strm / WebDAV 的问题。

**排队顺序上的教训**：先把「我们这侧」证到 `strm` 实打返回 **302、0.39–0.8 s**，再去证「对面」——否则会在自己身上白改。

## playproxy 的运行策略（「绝不把本来能播的弄坏」）

- **CDN 预检**：能拉到 → 流式转发给播放器（实测 **206 / 1 MB / 支持 Range**）；拉不到 → **回 302**，把直链交给播放器自己的网络去拉。中转失败不会反过来破坏可播状态。
- **10 分钟负缓存**：一旦判定拉不动，立即回 302（实测 0.03–0.39 s），避免每轮探测都去撞 115 风控（**高频探测本身很可能加重了限流**）。
- 恢复后自动切回「Mac 中转取流」，无需人工。

## guardian：13 → 16 项

新增三项（与 `f928bacf-…` 的五段设计、白名单/冷却/预算/I 小时 6 次上限完全一致）：

| 检查 | 判据 | 修复 |
|---|---|---|
| `play_115` | `11500`（115-Desktop）+ `11503`（playproxy）双端口均在听 | 缺哪个拉哪个（`open -a` 115-Desktop 最多等 40 s / launchd 拉起中转） |
| `strm_secret` | strm 里的路径密钥与 Caddy 配置一致 | 不一致自动跑 `strm_relink.py` 批量重写（**6556 个 .strm 文件**） |
| `play_e2e` | 端到端断言：走中转还是回退 302；限频 10 分钟 | 先拉起 115+中转再复测；CDN 拉不动则标成外部降级 |

**故障注入实证**：杀掉中转 → `11501/11503` 计数归零 → guardian 当轮 `OK play_115`，约 **3 秒**内恢复监听。文档已同步为 16 项。

## 不可自动修的三类（这是权限/协议边界，不是能力不足）

1. **115 账号掉登录 / 会员到期**——程序拿不到账号口令；115-Desktop 的 `config.json` 只有 `webdav*` 账号字段，**没有 cookie/token 明文**，DB 里也搜不到 cookie 字段。
2. **115 CDN 对线路/出口 IP 的重置**——已做到「拉不到就回 302」，但**如果播放器所在网络同样被挡，任何服务端手段都无效**。
3. **运营商/路由器层入站封禁**（IPv6 前缀变化、光猫被恢复出厂）——ddns 能更新 AAAA，但改光猫要口令。

处理方式：guardian 持续失败只在**连续 3 次**后弹一次通知，明确报「需要人工」，不静默失败、也不每 2 分钟烦人。

## 排障教训（本次最贵的一条）

**端口被旧进程占住 → 新代码根本没生效 → 旧的偶然成功被当成「修好了」。** 日志里 `OSError: [Errno 48] Address already in use`，测试却出现过一次 206，实际是旧实例在应答。规程：

1. 任何「改了没效果」先 `lsof -i :PORT` 列占用者，确认**只剩 launchd 一个实例**（本次残留 1 个手工进程）；
2. 清干净后再测，用**连续 3 次**同一结果代替单次偶然成功；
3. 常驻服务统一走 launchd KeepAlive + 单实例锁，别手工 `python … &` 叠加。

其他复用判据：

- **Caddy 改配置：先 `caddy validate` 再 `caddy reload`，改前备份**（沿用既有规矩）。
- Clash Verge 有 unix-socket 控制接口（`verge-mihomo.sock`，`v1.19.32`，11 个代理组），能查/切节点，但**切 GLOBAL 会动到全部流量，风险大于收益**——只在按域名归组时用；当前 `DomainSuffix cn → DIRECT`、`GeoIP cn → DIRECT`、`Match → 🚀节点选择`，而 `GLOBAL`/`🚀节点选择` 都在**美国**节点上（大陆 CDN 走海外出口大概率被拒，这是「经代理也失败」的解释之一）。
- 115-Desktop 自带 WebDAV（11501）**不是标准 WebDAV 服务端**：`PROPFIND` 回 `501 Unsupported method`，不能当取流源。
- 115-Desktop 本地 OpenAPI 只暴露 `/play/{pickcode}/{file_name}`，**没有下载接口** → 无法脚本化「云端 → NAS」批量落地。

## 可选的下一步（均未执行，需用户点头）

1. **让 115-Desktop 重启以启用自带 WebDAV**（11501 已让出）→ 若它内部取数不走被重置的域名，中转可改从它取流，形成「不碰 CDN」的第三条路；
2. **重启光猫换 IPv6/出口 IP**（断网约 2 分钟，ddns 自动更新）——若封锁按出口 IP，这是最可能立刻解封的；
3. **落到 NAS**：下载一次后 VidHub 播本地文件，永久不碰 CDN（**用户明确拒绝过，不再主动推**）；
4. **用 115 官方客户端播**（自带会话与签名，最稳）。

## 相关文件

- `~/Library/Application Support/Mossdock IPv6/playproxy.py`、`guardian.py`、`guardian.log`、`guardian_events.jsonl`（+ 同目录 launchd plist）
- `stacks/edge/Caddyfile`（`reverse_proxy host.docker.internal:11503`）、`stacks/edge/ipv6/GUARDIAN.md`
- `~/Library/Application Support/115-Desktop/config.json`（含 `webdavUsername` / `webdavPassword`，**勿复制到任何文档或仓库**）
