---
id: "64a46d0d-5a17-45ed-86b4-81f58c9fd786"
title: "dav6 WebDAV「本机访问自己公网 IPv6 超时」定案：Clash Verge TUN 抢走 IPv6 默认路由，/etc/hosts 指向 ::1 修复"
description: "Zotero↔rclone WebDAV（dav6.mossdock.autos，纯 IPv6 直连）排障的最终定案：推翻「入站被路由层拦」的判断，用 relay-conn.log 的外网 accept + 本机自访问超时/回环 401 的对照表，把根因锁定为 Clash Verge TUN(utun1) 劫走 IPv6 默认路由吞掉发往自身 GUA 的包；修复为 /etc/hosts 写入 ::1 覆盖，配合 relay 回环放行；含可复用的「本机自访问 vs 外网入站」二分判据、验收命令、WebDAV 用户名为 root 的确认，以及手机同 Wi-Fi 无法访问（无 IPv6 hairpin）等遗留项。"
status: "active"
created_at: "2026-12-10T23:48:28.426Z"
updated_at: "2026-12-10T23:48:28.426Z"
content_hash: "c74de989003b2f9a87ff7df5fa34d3f1997f2ac442aa237355f0aae555fcdfbe"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-60d6b4f2-2acc-4a71-908d-26e50a578880"
memory_body_ids:
  []
---

# dav6 WebDAV 入站排障的最终定案（2026-12-11）

> 关系：本文**推翻** `9d291024-2e1d-4ddb-8940-2104f8516163`（Mossdock IPv6 直连 WebDAV 入站排障）、`82c59e75-845c-4b39-80ab-8b72857c40ca`（HX5-9saLite / TL-WDR5620 双层 IPv6 入站复核）里「入站包在到达 Mac 之前就被路由层丢弃」这条结论；`aeb939c0-8adb-4c79-a536-a15693f3b164`（TL-WDR5620 V8 后台实测无 IPv6 防火墙开关）作为设备能力清点**仍然成立**，但它不是本次故障的原因。这是典型的「上游文档结论被新证据推翻，但手法与设备清点继续复用」的情形。

## 场景

Zotero 的 WebDAV 同步长期「无法连接」。链路是老链路：纯 IPv6 直连，`ddns.py` 每 15 分钟把 `dav6.mossdock.autos` 的 AAAA 更新为本机当前 GUA（`2409:8a04:a023:6b24::/64` 段内）。前几轮已修掉 `relay.py` asyncio 事件循环卡死、并复核过光猫两个 IPv6 开关本来就是关的，仍然表现为「零入站」。

## 关键转折：外网其实是通的

`relay-conn.log` 里翻出一条真实外网入站（脚本改造后新增的落盘日志派上了用场）：

```
[2026-12-11 00:53:47] accept local=2409:8a04:a023:6b24:c08:4a9d:9738:a118 peer=2001:4860:4801:b2::27
```

`peer` 是 Google 的地址段 → 公网到本机 443 的路径**一直是通的**，TP-LINK 与光猫都没拦。于是「包没到机器」这个假设作废，矛头转向客户端一侧。

## 二分判据（最可复用的一条）

**必须把「本机访问自己的公网地址」和「外部访问本机」当成两个独立命题分别取证**。前几轮一直只看后者（且用本机去模拟前者），于是把「自己访问自己失败」误读成「外面进不来」。

| 探测方式 | 修复前 | 修复后 | 判读 |
|---|---|---|---|
| `curl https://dav6.mossdock.autos`（域名解析到公网 IPv6，Zotero 走的就是这条路） | `000`，耗时 **7.87 s**（超时） | `401`，耗时 **0.147 s**，连接目标 `::1` | 本机自访问链路 |
| 走 `::1` / `[::1]:443` | `401` | `401` | relay→Caddy→rclone 段健康 |
| 直连 `127.0.0.1:443` | `000` | —— | relay 只监听 `::`/`::1`，IPv4 不参与，属正常 |
| 外网真实入站（`relay-conn.log` 的 `accept`） | 有，且 Caddy 侧无对应请求记录（被 TUN 吞掉前的时点差异） | 有 | 服务端与网络入口健康 |
| `PROPFIND /zotero/`（无凭据） | 无响应 | `HTTP/2 401` + `www-authenticate: Basic realm=""` | 正常「要认证」 |
| Clash 进程 | 在跑（`ps` 命中 1 条），`utun1` 抢走 IPv6 默认路由 | 同上（未动 Clash） | 根因所在 |

## 根因

**Clash Verge 的 TUN（`utun1`）接管了 macOS 的 IPv6 默认路由**。凡是发往本机自身 GUA（`2409:8a04:a023:6b24:c08:4a9d:9738:a118`）的包都进隧道然后消失，因此：

- 这台 Mac 自己解析 `dav6.mossdock.autos` → 公网 IPv6 → 被 TUN 吞 → Zotero 同步「无法连接」；
- 而外部设备（Google 抓取、异地网络）根本不经过这台 Mac 的路由表，一直是好的 —— 所以用户「之前都是好的」的记忆是对的；
- 前几轮所有「本机探测零入站」的实验都被同一个 TUN 污染，导致反复误判到路由器/光猫。

这也提供了一个可复用的误判模式：**在本机上做入站验证时，如果本机跑着 TUN 类代理（Clash/Surge/Tailscale exit node），任何「访问自己公网地址」的测试都不可信**，必须用外部视角（`relay-conn.log`、Caddy access log、第三方拨测）作为唯一硬证据。

## 修复（只动一处，副作用限定在本机）

```bash
# 需要管理员授权框（macOS 会弹一次，密码不经脚本）
sudo sh -c 'printf "::1 dav6.mossdock.autos\n" >> /etc/hosts'
```

- 配合前几轮已给 `relay.py` 加的回环放行（旧版本只接受外网地址，`::1` 会被拒）才成立：`/etc/hosts` 把域名在本机指向 `::1`，流量走 `::1:443 → relay → 127.0.0.1:18443 Caddy → rclone`，全程不进 Clash。
- `hosts` 只对本机生效，**其他任何设备从公网访问的行为不变**，DDNS 也不用改。
- 该域名在 hosts 里是精确匹配整行覆盖，不涉及通配，回滚就是删掉这一行。
- 备用做法（未采用）：Clash 里给该域名加直连/绕过规则，或关 TUN —— 影响面比 hosts 大，且会随配置同步丢失。

## 验收

```bash
curl -sS -o /dev/null -w '%{http_code} %{time_total}s %{remote_ip}\n' https://dav6.mossdock.autos
# 期望 401 0.1xs ::1
curl -sS -o /dev/null -w '%{http_code}\n' -X PROPFIND https://dav6.mossdock.autos/zotero/
# 期望 401（带 WWW-Authenticate）
```

补充事实：`ping6 dav6.mossdock.autos` 报 `nodename nor servname provided` 属噪声（`ping6` 对 hosts 里 IPv6 别名的解析行为与 `curl` 不同），不要据此判失败；以 `curl` 的 `remote_ip` 与状态码为准。

## 附带确认与遗留项

- **WebDAV 用户名是 `root`**（从 WebDAV 的 htpasswd 读到用户名；口令是哈希，不落档、不需要）。Zotero 里若用户名不是 `root` 会是第二个坑。
- Zotero 端「验证服务器 / 同步」的最终结果需用户点一次确认，未在本轮内闭环。
- **手机在同一 Wi-Fi 下打不开 `dav6`**：TP-LINK 这版固件没有 IPv6 hairpin/NAT-loopback，属独立问题；用蜂窝网络正常。要在家内网也连通，得给手机单独指向内网地址（另一条待办）。
- 这版 TP-LINK（TL-WDR5620 V8 / 3.0.2 Build 220512）确实没有 IPv6 防火墙与 IPv6 端口映射 —— 详见 `aeb939c0-8adb-4c79-a536-a15693f3b164`，但本次故障与它无关。
- 外部检索记录：英文报错关键词、中文「验证服务器失败」、rclone+Zotero 兼容性三轮 web 搜索**全部只返回泛化教程**，`Zotero ↔ rclone WebDAV ↔ 纯 IPv6 ↔ Clash TUN` 这种组合没有现成答案，结论只能靠本机实测得出。

## 现场文件

- `/etc/hosts`（新增一行，唯一改动）
- `~/Library/Application Support/Mossdock IPv6/`：`relay.py`（含回环放行与 `relay-conn.log` 落盘）、`relay-conn.log`、`health.log`、`ddns.py`、`certs/`
- 路由器探测脚本 `/private/tmp/ontui/tp{6..11}.js`（临时文件，已删口令、不含凭据）
- 上一轮留下的进度锚点：登录 `http://192.168.0.1/` 用的是第四个口令；前三次「密码错误」是**值错**而非冷却（全程无锁定提示）。
