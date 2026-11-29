# Jellyfin（115 strm 媒体库）

把 115 网盘的 strm 库接入 Jellyfin：扫描识别、TMDB 刮削、直接播放。

## 访问

- 公网 IPv6（学校/外网，推荐）：<https://jellyfin6.mossdock.autos>
- 公网 Cloudflare（无 IPv6 时兜底）：<https://jellyfin.mossdock.autos>
- 本机 / 局域网：<http://192.168.0.106:8096>
- 容器内端口：8096
- 管理账号：`a997`（密码见交付说明，登录后请自行修改）

公网入口走现有 Cloudflare Tunnel：`jellyfin.mossdock.autos` → `jellyfin:8096`，
DNS 为 CNAME 到 tunnel，不需要在路由器上开端口。VidHub / Kodi / Jellyfin 客户端
服务器地址填 `https://jellyfin.mossdock.autos` 即可。

## 远程观看（学校 / 外网）

2026-11-29 实测：

| 链路 | 速度 | 适用 |
|---|---|---|
| Cloudflare：`https://jellyfin.mossdock.autos` | 0.36–0.49 MB/s（约 3–4 Mbps） | 无 IPv6 时兜底，低码率播放 |
| IPv6 直连 Jellyfin：`https://jellyfin6.mossdock.autos` | 3.4 MB/s（约 27 Mbps） | 学校有 IPv6，想用 Jellyfin App / 元数据 |
| IPv6 直连 WebDAV：`https://dav6.mossdock.autos` | 5.3 MB/s（约 42 Mbps） | 学校有 IPv6 时最快，播放器直连 115 CDN |
| 局域网：`http://192.168.0.106:8096` | 7.9 MB/s | 家里 |

Cloudflare Tunnel 的连接落在 LAX，单流被 RTT 限制，所以慢；不是家里上传不够
（本机上传 58 Mbps）。**学校网络有 IPv6 时，VidHub / Kodi 直接用 WebDAV 读
`dav6.mossdock.autos` 的 `/media`，播放走 115 CDN 直连，最快。** 没有 IPv6 才走
Jellyfin 隧道，建议在客户端里限制码率（720p / 3 Mbps 左右）。

## 关键设计

播放链路：

```
Jellyfin ──► http://mossdock-accelerator:8084/<path_secret>/d/<pickcode>/... （容器内网 HTTP）
              └─► 115-Desktop :11500 ──302──► 115 CDN（视频本体直连，不经过本机中转）
```

为什么不用公网 strm：

- Jellyfin（.NET）在容器里访问 Cloudflare 的 `https://play.mossdock.autos` 时 TLS 握手会异常
  （`unexpected EOF`），访问内网 HTTP 则完全正常。
- Jellyfin 播放 strm 是**服务端代理**（`GetStaticRemoteStreamResult`），客户端不会直接读 strm
  里的地址，所以 Jellyfin 库用内网地址即可。

因此维护两份 strm：

| 目录 | 地址 | 用途 |
|---|---|---|
| `/Volumes/NAS/WebDAV/media` | `https://dav6.mossdock.autos/...` | VidHub / Infuse 等客户端 |
| `/Volumes/NAS/Apps/Jellyfin/media` | `http://mossdock-accelerator:8084/...` | Jellyfin 专用镜像 |

镜像由 `scripts/strm_jellyfin_mirror.py` 生成，已串进每日 strm 同步任务
（`com.mossdock.strmsync`，每天 04:17 / 16:17，先 `strm_sync.py` 再镜像）。

## 目录

```
/Volumes/NAS/Apps/Jellyfin/
  config/        Jellyfin 配置与数据库
  cache/         元数据/图片缓存
  transcodes/    转码临时目录
  media/         strm 镜像库（只读挂载进容器 → /media）
```

## 常用命令

```bash
cd stacks/jellyfin
docker compose up -d          # 启动
docker compose logs -f        # 日志
docker compose down           # 停止

# 重新生成镜像库（新增/删除影片后）
python3 ../../scripts/strm_jellyfin_mirror.py
```

## 已知限制

- 首次全量扫描 + TMDB 刮削 6596 个条目需要较长时间，扫描期间可以正常播放已入库的条目。
- 本机没有硬件转码；4K HEVC 在 Web 端播放可能触发 CPU 转码。局域网用 Infuse / VidHub /
  Jellyfin 客户端直连可走 DirectPlay。
- TMDB 出站走宿主 Clash（`host.docker.internal:7897`），Clash 关闭后新条目刮削会失败，
  已有元数据不受影响。
- 目前只监听局域网 8096；公网入口需要额外加 Cloudflare Tunnel 的 hostname 和 DNS 记录。
