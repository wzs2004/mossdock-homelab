# 架构与端口

```
公网
 ├─ IPv6 直连 ──► 宿主 relay.py :443 ──► 127.0.0.1:18443 (mossdock-ipv6-https, Caddy)
 │                                        ├─ books6.*   → accelerator:8081
 │                                        ├─ photos6.*  → accelerator:8082
 │                                        └─ dav6.*     → webdav:8080
 └─ Cloudflare Tunnel ──► mossdock-accelerator:8081/8082 / webdav:8080
                            ├─ /                → audiobookshelf:80
                            ├─ /__ext/meta/*    → meta-bridge:13382
                            └─ /__ext/lr/*      → abs-lr-bridge:13381
```

| 组件 | 容器名 | 宿主端口 | 内部端口 | 网络 |
|---|---|---|---|---|
| Audiobookshelf | audiobookshelf | 127.0.0.1:13378 | 80 | mossdock-abs |
| 元数据匹配 | meta-bridge | 127.0.0.1:13382 | 13382 | mossdock-abs |
| LR 桥接 | abs-lr-bridge | 127.0.0.1:13381 | 13381 | abs + lr |
| 经济学人下载 | `econaudio` | 经 Caddy `/__ext/econ` | 只写书库目录（无独立数据） |
| Immich server | immich_server | 127.0.0.1:12283 | 2283 | mossdock-immich |
| Immich 网关 | immich_gate | 0.0.0.0:2283 | 2283 | immich |
| Immich ML / Redis / PG | immich_* | — | — | immich |
| 边缘 Caddy | mossdock-accelerator | — | 8081/8082 | edge + abs + lr + immich |
| Cloudflare Tunnel | mossdock-tunnel | — | — | edge + abs + lr + immich |
| IPv6 Caddy | mossdock-ipv6-https | 127.0.0.1:18443 | 443 | edge + abs + lr |
| WebDAV | mossdock-webdav | — | 8080 | edge |
| 网盘搜索 PanSou | pansou | 127.0.0.1:13390 | 80（nginx）+ 127.0.0.1:8888（后端） | 默认 bridge |
| PanSou 公网入口 | mossdock-accelerator:8083 | 经 Tunnel：pansou-7k3m.mossdock.autos/k7m2x9 | 8083 | edge |
| DS Bot 手机 relay | mossdock-relay | 经 Tunnel：`relay.mossdock.autos/v1/link` | 8787 | abs |

> DS Bot 手机 relay（12-25 上线）：`stacks/dsbot-relay`，数据卷 `mossdock-edge_relay-data`，`site.json` 的 `domains.relay_tunnel` 指向 `relay.mossdock.autos`。操作见 [stacks/dsbot-relay/README.md](../stacks/dsbot-relay/README.md)。

## 数据位置（NAS）

```
/Volumes/NAS/Apps/Audiobookshelf/
  config/        absdatabase.sqlite
  metadata/      封面、items/<id>/metadata.json
  audiobooks/    第一个书库
  audiobooks115/ 第二个书库
  meta-backups/                  匹配前元数据备份
/Volumes/NAS/Apps/Immich/       Immich 上传目录
/Volumes/NAS/WebDAV/            WebDAV 根
/Volumes/NAS/Apps/whisper-models/  whisper ggml 模型
```

## 域名

| site.json 键 | 用途 |
|---|---|
| `books` / `photos` / `dav` | IPv6 直连（带自签/ACME 证书） |
| `books_tunnel` / `photos_tunnel` / `dav_tunnel` | Cloudflare Tunnel 入口 |
| `files_tunnel` | 预留（Copyparty，当前未部署） |

## 资源预算（8GB Mac mini 上的取舍）

- **Immich 网关**：默认 `IMMICH_IDLE_SECONDS=0`，容器常驻、不休眠，相册随点随开；
  想省内存再设 >0（如 1800），代价是下次访问要等 4–26 秒唤醒。
- **转写容器**：`cpus: 1.0`（`TRANSCRIPTION_CPUS`）+ `WHISPER_THREADS=2`，
  后台转写最多吃 1 核，不跟相册/书架的 Web 请求抢 CPU。
- **宿主 Metal 引擎**（`local.audiobookshelf.native-asr`）：`NATIVE_ASR_THREADS=2`、
  `os.nice(10)`，转写再慢也不影响前台响应。
