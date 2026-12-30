# 本机全量盘点 — 这台 Mac 上有什么、换新 Mac 缺什么（2026-12-23）

> **2026-12-31 补注**：系统 `/Library/LaunchDaemons` 复核为 **6 个**（`com.docker.socket`、`com.infosec.isecspdaemon`、`com.macpaw.CleanMyMac5.Agent`、`com.netease.uuremote.daemon`、`com.tailscale.tailscaled.plist`、`io.macfuse.app.launchservice.daemon`）；`LaunchAgents` 2 个（iSecSP、UURemote），`PrivilegedHelperTools` 3 个（其中 `com.docker.socket` 是 root-only `-rwx--x--x`）。它们连同 `/usr/local`、macFUSE、Extensions、Tailscale 支持目录和 hosts 已纳入 12-31 全量备份 `system/`，由 `install/restore_system.sh --apply`（sudo）恢复；**root-only 的 Tailscale plist 与 `com.docker.socket` 读不到，不在备份里**（Tailscale 由 `tailscaled install-system-daemon` 重建，Docker helper 由 Docker Desktop 首启管理员授权重建）。本页其余数字为 12-23 快照。

> **用途**：换新 Mac 的迁移底稿。先看这份，知道哪些能 clone、哪些必须从 NAS/移动盘带走、哪些只能重新登录/授权。
> **配套**：[machine-snapshot.json](machine-snapshot.json)（全部原始数字）· [DEPLOY_NEW_MACHINE.md](DEPLOY_NEW_MACHINE.md) · [BACKUP.md](BACKUP.md) · [CONFIG_BACKUP.md](CONFIG_BACKUP.md) · [RESTORE_MATRIX.md](RESTORE_MATRIX.md)
> **性质**：只读取证。未改系统设置、未停/改容器、未改其它仓库文件；仅写本文件与 `docs/machine-snapshot.json`。未 commit、未 push。
> **数据来源**：三路独立实测 + 主持汇编。
> - ①–④ Forge（W11，2026-12-23 21:58:17 → 22:10:02 +08:00）→ [forge-evidence.json](/Users/a997/.dsh/bot/workspace/out2/machine-inventory/forge-evidence.json)｜[forge-notes.md](/Users/a997/.dsh/bot/workspace/out2/machine-inventory/forge-notes.md)
> - ⑤–⑧ Sifter（W12，2026-12-23 21:49 → 21:53 +08:00）→ [sifter-evidence.json](/Users/a997/.dsh/bot/workspace/out2/machine-inventory/sifter-evidence.json)｜[sifter-notes.md](/Users/a997/.dsh/bot/workspace/out2/machine-inventory/sifter-notes.md)
> - 独立锚点 Verifier（W14，2026-12-23 21:41:21 → 21:42:55 +08:00）→ [verifier-anchors.json](/Users/a997/.dsh/bot/workspace/out2/machine-inventory/verifier-anchors.json)｜[verifier-checklist.md](/Users/a997/.dsh/bot/workspace/out2/machine-inventory/verifier-checklist.md)
>
> **标记约定**：【实测】= 本次命令输出；【推断】= 由实测/文档推得，未直接验证；【文档】= 仓库文档写明；【未查到】= 本次没有证据。单位：`du` 为 `KiB` 块（1 KiB），`GiB` 为换算值；`df -h` 保留 `Gi/GiB` 原样；Docker 用 `docker system df` 打印的 SI 单位（GB/MB/kB）。时变值（df、docker、git 状态）均带采样时间。

---

## 0. 一分钟速览

| 项目 | 实测值 | 备注 |
|---|---|---|
| 主机 | **Mac mini（Mac14,3）**，Apple M2 8 核（4P+4E），**8 GB** 内存，`arm64` | 序列号/UUID 已按规约不记录 |
| 系统 | macOS **15.8**（build **24H23**），用户 `a997` | `997deMac-mini.local` |
| 系统盘 `/` | 228Gi 总 / **19Gi** 用 / 24Gi 可用 / 45%（21:41） | Data 卷 228Gi / **158Gi** 用 / 88% |
| NAS `/Volumes/NAS` | 已挂载 `disk5s1` APFS，2.7Ti；**used 229→242→246→260Gi**（21:41→22:10） | **brief 的 214G 未复现**；`du` 顶层合计 **239.44 GiB** |
| NAS 顶层 | Backups **27.05 GiB**、Apps **91.46 GiB**、WebDAV **120.92 GiB** | Apps 里 Audiobookshelf **74.95 GiB**、Immich **15.82 GiB** |
| 用户数据 | `~/Documents` **5.00 GiB**（Codex 2.82、学习记录 1.82、学习站同步备份 0.29、文献PDF 0.034）；`~/Zotero` **4.44 GiB**（storage 3,564,280 KiB，3,757 目录）；`~/Downloads` 0.63 GiB；`~/Pictures` 36.7 MiB | `~/Library` 未 du（96 个顶层条目）；`~/.dsh` 被宿主策略拒绝扫描 |
| Docker | **20/20 运行**（7 healthy）；**9 卷 = 6 named + 3 anonymous**；Images 18（15 active，5.828GB）；Volumes 3.33GB；Build Cache 1.297GB | 11 个 compose 项目 + 3 个 pansou 独立容器；**不是 7 个 named** |
| 自动化 | LaunchAgents **严格 `*.plist` 21 个**，另有 `.bak`/`.disabled` 2 个 → **23 条目**；系统 LaunchDaemons 5；**无 crontab** | 关键：dsh-plugin-doctor(300s)、guardian(120s)、mn-sync、study-outline-sync |
| 代码仓库 | maxdepth 5：Documents **7** + Desktop **0**；maxdepth 6：**11** 个（全有 remote，0 未 push，6 个 dirty） | 恰好 depth 4–5 = 2（whisper.cpp、source-project） |
| AI 配置 | DSH desktop `dependencies` **22**（非 26）+ `cordis.patch.yml` 11 条；`~/.codex` 1.0G；`~/.cc-switch` 116M；Claude-3p 293M | ChatGPT.app 1.4G；OpenCode.app 415M |
| 媒体 | Photos Library 37M；115 本地仅 32K 空壳；Immich/ABS 数据全在 NAS；STRM 媒体在 `NAS/WebDAV/media` | Audiobookshelf 配置/元数据在 NAS；115 走 STRM/WebDAV |
| 迁移结论 | **GitHub 一次不能全好**：A 类 6 仓库可 clone；B 类 17 项需脚本；C 类 24 项必须带数据；D 类 9 项只能重新登录/授权 | 本机 C 类可测约 **8.15 GiB**（另有 `~/Library`、`~/.dsh`、293 MiB Claude-3p 未计） |

---

## ① 机器与磁盘

### 1.1 系统与硬件（【实测】，21:41 锚点与 22:03 一致）

| 项目 | 值 |
|---|---|
| OS | macOS 15.8，build 24H23，arm64 |
| 机型 | Mac mini（Mac14,3），型号 MMFJ3CH/A；主机名 `997deMac-mini.local` |
| 芯片/CPU | Apple M2，8 核（4 性能 + 4 能效） |
| 内存 | 8 GB（8,589,934,592 B） |
| 用户 | a997；uptime 36 days 23:30（22:03），load 3.82 / 4.76 / 4.21 |
| 根卷 `/` | 228Gi 总 / 19Gi 用 / 23–24Gi 可用 / 45–46% |
| Data 卷 `/System/Volumes/Data` | 228Gi 总 / 158Gi 用 / 23Gi 可用 / 88%；容器 total 245,107,195,904 B，free 24,380,293,120 B |

命令：`sw_vers`、`system_profiler SPHardwareDataType`、`df -h /`、`df -h /System/Volumes/Data`。

### 1.2 `/Volumes/NAS`

- 【实测】`/dev/disk5s1`，APFS，挂载选项 `local,nodev,nosuid,journaled,noowners`。
- 【实测】`df -h` 四个采样点（同一外置盘，被其它并行任务写入中；请勿用四舍五入值反算 %）：

| 时间（+08:00） | 采集者 | size | used | avail | use% |
|---|---|---:|---:|---:|---:|
| 21:41:21 | Verifier | 2.7Ti | **229Gi** | 2.5Ti | 9% |
| 21:58:17 | Forge | 2.7Ti | **242Gi** | 2.5Ti | 9% |
| 22:03:39 | Forge | 2.7Ti | **246Gi** | 2.5Ti | 9% |
| 22:10:02 | Forge | 2.7Ti | **260Gi** | 2.5Ti | 10% |

- 【未查到】brief 里的 **214G used** 出处；本次没有读到该值。可能为更早读数或另一口径，未证实。

**NAS 顶层 `du -sk`**（22:03:19 → 22:09:53 后台运行约 6 分 34 秒）：

| 顶层 | KiB | ≈GiB |
|---|---:|---:|
| Backups | 28,369,004 | 27.05 |
| Apps | 95,903,592 | 91.46 |
| WebDAV | 126,794,900 | 120.92 |
| **合计** | **251,067,496** | **239.44** |

**`/Volumes/NAS/Apps` 子目录**：

| 子目录 | KiB | ≈GiB |
|---|---:|---:|
| Audiobookshelf | 78,594,160 | 74.95 |
| Immich | 16,584,884 | 15.82 |
| study-progress | 481,944 | 0.46 |
| remux-cache | 234,668 | 0.22 |
| strm-sync | 7,912 | 0.01 |
| WebDAV | 8 | 0.00 |
| whisper-models | 0 | 0.00 |
| **合计** | **95,903,576** | 91.46（父目录 95,903,592，差 16 KiB 为元数据） |

- 【实测】`du` 跨 6 分钟、`df` 是瞬时值，两者不能逐字节对账。
- 【实测】`/Volumes/NAS/Apps/README.md` 写明：Immich 与 Audiobookshelf 全部持久化数据 2026-11-12 起在 NAS，Mac 本地不再保存副本。

---

## ② 用户数据

### 2.1 `~` 顶层与目录大小

【实测】`~` 顶层 33 个目录 / 10 个文件 / 1 个符号链接（33 个目录中含 `Library` 与 `.dsh`，二者未计大小）。可见目录合计 10,979,664 KiB；隐藏目录合计 9,028,444 KiB；**已测合计 20,008,108 KiB ≈ 19.08 GiB**（不含 `~/Library`、`~/.dsh`，不能当全量 home）。

| 可见目录 | KiB | 备注 |
|---|---:|---|
| Documents | 5,242,604 | 5.00 GiB，见 §2.2 |
| Downloads | 663,536 | 0.63 GiB |
| Zotero | 4,656,352 | 4.44 GiB，见 §2.4 |
| Applications | 379,164 | 用户级 Applications |
| Pictures | 37,608 | Photos Library |
| Desktop | 344 | |
| 115网盘 | 32 | 空壳 |
| Audiobookshelf-Import / Movies / Music / Public | 12 / 12 / 0 / 0 | |

| 隐藏目录（≥1 GiB 重点） | KiB | 其余隐藏目录 | KiB |
|---|---:|---|---:|
| .local | 2,524,176 | .cc-switch | 118,788 |
| .Trash | 1,960,020 | .config | 151,968 |
| .cache | 1,817,684 | .openviking | 52,508 |
| .codex | 1,087,676 | .hindsight | 500 |
| .npm | 1,002,176 | .mnemon | 896 |
| `.codex-chatgpt-web` | 310,924 | .docker 1,004；.agents 88；.claude 4；.grok 4；.litreview 4；.ssh 4；.win-pilot 4；.zsh_sessions 16；.swiftpm 0 | |

- 【实测】`~/Library`：`os.listdir` 96 个顶层条目（含隐藏 `.localized`，`ls -1` 为 95 行）；**未做 du**（任务书红线）。
- 【实测】`~/.dsh`：**未扫描、未 du**；批量盘查被宿主拦截：`Error: Bots cannot read or modify DS Bot host state, secret store, credential, or database files.`（exit 1）。
- 【实测】`~/EchoReactorExtension` 是断链符号链接（target 不存在）。

### 2.2 `~/Documents`（5.00 GiB；子目录合计与父目录完全相等）

| 子目录 | KiB | ≈GiB |
|---|---:|---:|
| Codex | 2,957,848 | 2.82 |
| 学习记录 | 1,911,632 | 1.82 |
| 学习站同步备份 | 302,856 | 0.29 |
| 文献PDF | 35,384 | 0.034 |
| Immich | 18,256 | 0.018 |
| deepseek-harness | 15,836 | 0.015 |
| zotero-duxiu-meta | 620 | 0.0006 |
| RDR2-Guide | 92 | |
| 研究记录 / 115-磁力引擎规则 | 40 / 40 | |
| Default Project | 0 | |
| **合计** | **5,242,604** | **5.00** |

**`~/Documents/Codex`（2.82 GiB；27 个一级子目录合计 2,957,836 KiB + 根 `.DS_Store` 10,244 B = 2,957,848，对平）**

| 子目录（前 27 项全列） | KiB |
|---|---:|
| 2026-11-05 | 1,659,548 |
| 2026-11-10 | 471,668 |
| 2026-11-07-115-audiobookshelf-audiobookshelf-audiobookshelf | 449,512 |
| 2026-11-07-tailscale-audiobookshelf-langiage-reactor | 131,260 |
| 2026-11-06-mac-docker-audiobookshelf-tailscale | 78,568 |
| 2026-11-08 | 43,120 |
| 2026-11-09 | 32,164 |
| 2026-10-24 | 22,936 |
| 2026-11-06 | 16,044 |
| 2026-11-11 | 13,368 |
| 2026-11-07-audiobookshelf-docker | 13,156 |
| mossdock-homelab | 11,732 |
| 2026-11-12 | 10,996 |
| .homelab-push-pending | 1,992 |
| audiobookshelf-language-reactor-bridge | 804 |
| history-export | 368 |
| audiobookshelf-plugins | 332 |
| 2026-11-06-https-monkfishare-gitlab-io-econaudio-mp3 | 136 |
| 2026-11-07-mac-tailscale-tailscale | 56 |
| 2026-11-07-audiobookshelf-url | 48 |
| 2026-11-07-90-audiobookshelf-api | 28 |
| 2026-11-07-cloudfare | 0 |
| 2026-11-07-audiobookshelf-api-`<redacted-jwt-like-suffix>`（已截断，0 KiB） | 0 |
| 2026-10-26 / 10-27 / 11-04 / 11-13 | 0 |

- 【实测】`.homelab-push-pending` 是隐藏目录（`ls -1` 不含）；它**本身是一个完整 git 仓库**，1.9 MiB，remote 与 `mossdock-homelab` 同，HEAD `b5dbf28` clean、0 未 push；【推断】为旧检出/待推送副本，可清理但本次未动。
- 【实测】一个目录名后缀疑似 JWT，已截断不落盘（0 KiB，仍计入 27 个与合计）。

### 2.3 其他点名位置

| 路径 | KiB | 说明 |
|---|---:|---|
| `~/Documents/学习记录` | 1,911,632 | 1.82 GiB |
| `~/Documents/学习站同步备份` | 302,856 | 0.29 GiB |
| `~/Documents/文献PDF` | 35,384 | 34.6 MiB |
| `~/Documents/zotero-duxiu-meta` | 620 | 本地 git 仓库（dirty 10） |
| `~/Downloads` | 663,536 | 0.63 GiB |
| `~/Pictures` | 37,608 | Photos Library |

### 2.4 Zotero

【实测】`~/Zotero` 共 **4,656,352 KiB ≈ 4.44 GiB**：`storage/` **3,564,280 KiB**，顶层 **3,757 个目录**；`zotero.sqlite` ≈ **30 MiB**；其余为配套文件。未逐目录清点；未见本机备份证据（见分类表 C1）。

---

## ③ 应用与工具链

### 3.1 应用清单

**`/Applications` 23 项**（22 个 app + Utilities，【实测】）：

`115-Desktop.app`、`115生活.app`、`CC Switch.app`、`ChatGPT.app`、`Clash Verge.app`、`CleanMyMac_5.app`、`CloudDrive.app`、`Codex Web GPT.app`、`DeepSeek Harness.app`、`Docker.app`、`Google Chrome.app`、`MarginNote 5.app`、`MediaCenter.app`、`OpenCode.app`、`Safari.app`、`SecureBrowser.app`、`Steam++.app`、`UURemote.app`、`Utilities`、`WebCodex Desktop.app`、`Zotero.app`、`iSecSP.app`、`自由猫.app`。

**`~/Applications` 5 项**：【实测】`Chrome Apps.localized`、`Google Chrome for Testing.app`、`abs-lr-cft-download`、`打开 Audiobookshelf-Language Reactor.command`、`清理 Tailscale 残留.command`。

### 3.2 工具版本与包管理

| 工具 | 实测 |
|---|---|
| node | `/Users/a997/.local/bin/node`，**v24.22.3** |
| npm | **11.19.1** |
| python3 | `/usr/bin/python3`，**3.9.6** |
| git | `/usr/bin/git`，**2.39.5**（Apple Git-154） |
| **Homebrew** | **未安装**：`command -v brew` exit 1；`/opt/homebrew`、`/usr/local/Homebrew` 不存在 → leaves/casks 不可用 |
| npm -g | **2 个**：`@deepseek-ai/dsh@0.2.2-rc.5`、`@openai/codex@0.171.0` |
| pip | **33 个包**（`pip list --format=freeze` 35 行 = 2 行 warning + 33 包） |
| pip 主要包 | PyMuPDF 1.26.5、python-docx 1.2.0、python-pptx 1.0.2、openpyxl 3.1.5、XlsxWriter 3.3.0、genanki 0.13.1、requests 2.32.5、PyYAML 6.0.3、lxml 6.1.3、pillow 11.3.0、pypdf 6.21.4、cmake 4.4.4 |

---

## ④ Docker

【实测】docker binary `/Users/a997/.docker/bin/docker`，server **29.9.2**。`docker ps -aq | wc -l` = **20**，全部 Up，无 Exited/Created；healthy **7**：immich_machine_learning、immich_postgres、immich_server、pansou、pansou-t-a、pansou-t-b、pansou-test。**未停/改任何容器。**

### 4.1 容器 20 个（22:03 左右）

| 容器 | 镜像 | 状态 | 端口 |
|---|---|---|---|
| abs-lr-bridge | local/abs-lr-bridge:1 | Up 5 weeks | 127.0.0.1:13381→13381 |
| audiobookshelf | ghcr.io/advplyr/audiobookshelf:latest | Up 5 weeks | 127.0.0.1:13378→80 |
| econaudio | local/econaudio:1 | Up 5 weeks | 127.0.0.1:13387→13387 |
| immich_gate | local/immich-gate:1 | Up 5 weeks | 0.0.0.0:2283→2283, [::]:2283 |
| immich_machine_learning | ghcr.io/immich-app/immich-machine-learning:v3.3.5 | Up 5w (healthy) | — |
| immich_postgres | ghcr.io/immich-app/postgres:14-vectorchord0.4.3-pgvectors0.2.0 | Up 5w (healthy) | 5432/tcp |
| immich_redis | valkey/valkey:9 | Up 5 weeks | 6379/tcp |
| immich_server | ghcr.io/immich-app/immich-server:v3.3.5 | Up 5w (healthy) | 127.0.0.1:12283→2283 |
| meta-bridge | local/abs-meta-bridge:1 | Up 5 weeks | 127.0.0.1:13382→13382 |
| mossdock-accelerator | caddy:2-alpine | Up 5 days | 80/tcp, 443/tcp, 2019/tcp, 443/udp |
| mossdock-ipv6-https | caddy:2-alpine | Up 12 days | 127.0.0.1:18443→443 |
| mossdock-remux | local/abs-lr-bridge:1 | Up 2 weeks | — |
| mossdock-study-api | python:3.12-alpine | Up 5 days | — |
| mossdock-tunnel | cloudflare/cloudflared:latest | Up 13 days | — |
| mossdock-webdav | rclone/rclone:latest | Up 12 days | — |
| pansou | ghcr.io/fish2018/pansou-web:latest | Up 3w (healthy) | 127.0.0.1:13390→80 |
| pansou-t-a | ghcr.io/fish2018/pansou-web:latest | Up 2w (healthy) | 127.0.0.1:13392→80 |
| pansou-t-b | ghcr.io/fish2018/pansou-web:latest | Up 2w (healthy) | 127.0.0.1:13393→80 |
| pansou-test | ghcr.io/fish2018/pansou-web:latest | Up 2w (healthy) | 127.0.0.1:13391→80 |
| transcription-manager | local/audiobookshelf-transcription-manager:1 | Up 5 weeks | 127.0.0.1:13384→13384 |

### 4.2 Compose 项目与卷

【实测】`docker compose ls -a` **11 个运行项目**：abs(1)、abs-econ(1)、abs-lr(1)、abs-meta(1)、abs-transcription(1)、immich(5)、mossdock-edge(3)、mossdock-pansou(1)、mossdock-remux(1)、mossdock-study-api(1)、mossdock-webdav(1)。路径相对 `~/Documents/Codex/mossdock-homelab/`。
【实测】`stacks/` **12 个目录、11 个 compose.yaml**（`economist` 无 compose 文件）；compose 管理 **17** 个容器 + 3 个独立容器 `pansou-t-a`、`pansou-t-b`、`pansou-test` = 20。

**卷 9 个 = 6 named + 3 anonymous**（`docker volume ls -q` = 9）：

| 卷 | 大小 | 归属 |
|---|---:|---|
| abs-config | 21.7 MB | 无 label；audiobookshelf |
| abs-metadata | 52.09 MB | 无 label；audiobookshelf |
| immich_model-cache | 2.197 GB | project=immich, volume=model-cache |
| immich_pgdata | 330.9 MB | 无 label；immich |
| mossdock-pansou_pansou-data | 38.99 MB | project=mossdock-pansou, volume=pansou-data |
| transcription-data | 619.7 MB | 无 label；transcription-manager |
| 18b076…38d1f9（匿名） | 23.17 MB | pansou-t-b 使用 |
| 906bce…28521f（匿名） | 23.19 MB | pansou-t-a 使用 |
| 5d1a0e…289c85（匿名） | 22.99 MB | pansou-test 使用 |

- **【未查到】brief 所说的第 7 个 named volume**：实际是 6 named + 3 hash 匿名卷；不能把 9 总数当 7 named。
- 【实测】`docker system df`：Images 18 total / 15 active / **5.828GB**（reclaimable 106.9kB 0%）；Containers 20/20 / **76.38MB**；Local Volumes 9/9 / **3.33GB**；Build Cache 77 / 0 active / **1.297GB**（reclaimable 3.492MB）。

**NAS bind mounts**：【实测】`docker inspect` 共 14 条，去重后 8 个 NAS 源：`.../Audiobookshelf/audiobooks`、`.../Audiobookshelf/audiobooks115`、`.../Audiobookshelf/meta-backups`、`.../Immich/data`、`.../remux-cache`、`.../study-progress`、`/Volumes/NAS/WebDAV`、`/Volumes/NAS/WebDAV/lr`。完整 14 条映射见 [forge-notes.md](/Users/a997/.dsh/bot/workspace/out2/machine-inventory/forge-notes.md) §7.3 与 `machine-snapshot.json`。

- 【实测】compose 默认 `MODEL_DIR=/Volumes/NAS/Apps/whisper-models`（du=0），但 `transcription-manager` 实际 `/models` 绑定 **`~/Library/Application Support/mossdock/models`**；【推断】compose 默认被覆盖/启动时另行挂载，原因未实查。

---

## ⑤ 自动化

- 【实测】`~/Library/LaunchAgents`：**严格 `*.plist` = 21 个**；另有 2 个非 plist 条目 `com.shimily.115-desktop.plist.bak-122825`、`local.economist.learning.weekly.plist.disabled` → **目录条目共 23**。用户 brief 的「23 个 plist」应读作 23 条目。
- 【实测】`~/Library/LaunchDaemons`（用户级）0 个；系统 `/Library/LaunchDaemons` 5 个：`com.docker.socket`、`com.infosec.isecspdaemon`、`com.macpaw.CleanMyMac5.Agent`、`com.netease.uuremote.daemon`、`io.macfuse.app.launchservice.daemon`。
- 【实测】`crontab -l` → `crontab: no crontab for a997`（无 cron）。

**21 个 plist 明细**（每项前半 Label/ProgramArguments 为【实测】，用途为【推断】，除 doc 说明）：

| # | Label / 文件 | ProgramArguments（节选） | 调度 | 用途【推断】 |
|---|---|---|---|---|
| 1 | com.chief.dsh-plugin-doctor | python3 doctor.py | 每 300 s | DSH 插件自检/自愈 |
| 2 | com.google.GoogleUpdater.wake | GoogleUpdater --wake-all … | 每 3600 s | Google 更新唤醒 |
| 3 | com.google.keystone.agent | 空 plist `<dict/>` | — | Keystone 残留空壳 |
| 4 | com.google.keystone.xpcservice | 空 plist `<dict/>` | — | Keystone 残留空壳 |
| 5 | com.mossdock.mn-sync | Python mn_sync_watch.py --watch | WatchPaths | MarginNote 同步监听 |
| 6 | com.mossdock.strmsync | docker run … python strm_sync.py | 每日 04:17、16:17 | 115 STRM 同步/改名 |
| 7 | com.mossdock.study-outline-sync | Python study_outline_sync.py --watch | WatchPaths | 学习目录/脑图同步 |
| 8 | com.shimily.115-desktop | 115-Desktop | 登录自启 | 115 桌面端（CloudDrive） |
| 9 | io.github.clash-verge-rev.clash-verge-rev | clash-verge | 登录自启 | 代理客户端 |
| 10 | local.audiobookshelf.auto-import | python3 abs_import.py | 每 300 s | ABS 收件箱自动导入 |
| 11 | local.audiobookshelf.native-asr | python3 -u native_asr.py | 常驻/监听 | 本地语音转写 |
| 12 | local.audiobookshelf.nightly-batch | python3 nightly-batch.py | 每日 03:30 | 有声书批量转写/元数据 |
| 13 | local.economist.audio.weekly | python3 weekly_sync.py --docker | 每周六 09:30 | 经济学人每周音频同步 |
| 14 | local.economist.magazine.fetch | python3 economist_fetch.py | 每日 09:15、21:15 | 经济学人杂志抓取 |
| 15 | local.mossdock.guardian | python3 guardian.py run | 每 120 s | homelab 自愈巡检 |
| 16 | local.mossdock.ipv6-maintenance | zsh maintenance.sh | 每 900 s | IPv6 链路维护 |
| 17 | local.mossdock.ipv6-relay | python3 relay.py | 常驻 | IPv6 中继 |
| 18 | local.mossdock.playproxy | python3 playproxy.py | 常驻 | 播放代理 |
| 19 | local.natgeo.audio.weekly | python3 -u natgeo_weekly.py | 每周三 07:30 | 国家地理音频同步 |
| 20 | org.webcodex.webcodex-runner-501 | webcodex-runner --config runner.toml | 常驻/队列 | WebCodex 任务执行器 |
| 21 | org.webcodex.webcodex | webcodex server run --env-file webcodex.env | 常驻 | WebCodex 服务 |

- 【实测】`local.mossdock.guardian` 与 `com.chief.dsh-plugin-doctor`、`com.mossdock.mn-sync`、`com.mossdock.study-outline-sync` 均存在；`local.economist.learning.weekly.plist.disabled` 已停用。
- 【实测】这些 plist 中路径写死 `/Users/a997`；换机不能直接 `launchctl load`，需按新路径重建（见 [CONFIG_BACKUP.md](/Users/a997/Documents/Codex/mossdock-homelab/docs/CONFIG_BACKUP.md)）。

---

## ⑥ 代码仓库

【实测】`find ~/Documents ~/Desktop ~/workspace -maxdepth 6 -type d -name .git` → **11 个**（`~/workspace` 不存在/无 `.git`）；**全部有 remote，0 个「只在本地」，0 个未 push 提交，6 个 dirty**。
【实测·口径】Verifier 的 `-maxdepth 5` 口径：Documents **7** + Desktop **0** = **7**；恰好 depth 4–5 为 **2** 个（whisper.cpp、source-project）；累计 depth 1/2/3/4/5 = 0/1/5/6/7。11 个是 maxdepth 6 的结果。

| 仓库路径（`~` 省略为相对） | remote | 分支 / HEAD | dirty 数 | 未 push | 备注 |
|---|---|---|---:|---|---|
| `Documents/Codex/mossdock-homelab` | wzs2004/mossdock-homelab | main `34ff145` | **4**（21:41 锚点，全 `??`） | 0 | 基线见 §6.1 |
| `Documents/Codex/.homelab-push-pending` | 同上 | main `b5dbf28` | 0 | 0 | 旧检出，1.9 MiB，可弃 |
| `Documents/zotero-duxiu-meta` | wzs2004/zotero-duxiu-meta（经 gh-proxy） | main `8de7871` | 10 | 0 | |
| `Documents/Codex/2026-11-06-mac-docker-audiobookshelf-tailscale/whisper.cpp` | ggml-org/whisper.cpp | detached `2eeeba5` | 28 | no-upstream | maxdepth 4 |
| `Documents/Codex/2026-11-06/https-jingking-github-io-the-economist/source-project` | jingking/The-Economist-Audio-List | feature/public-magazine-readings `15dddc5` | 2 | no-upstream | maxdepth 5 |
| `.../the-economist/tools/bypass-paywalls-chrome-clean` | gitflic.ru magnolia1234/bypass-paywalls-chrome-clean | master `45b9820` | 0 | 0 | |
| `Documents/Codex/2026-11-07-audiobookshelf-docker` | wzs2004/audiobookshelf-transcription-manager | main `e09de67` | 3 | 0 | |
| `Documents/Codex/2026-11-08/.../work/audiobookshelf-private-kit` | wzs2004/audiobookshelf-private-kit | main `df7e0fe` | 0 | 0 | 干净副本 |
| `Documents/Codex/2026-11-10/new-chat/work/audiobookshelf-private-kit` | wzs2004/audiobookshelf-private-kit | main `df7e0fe` | 6 | 0 | 第二副本 dirty |
| `Documents/Codex/2026-11-09/learn-github-codex/outputs/mossdock-deploy` | wzs2004/mossdock-deploy | main `033830e` | 0 | 0 | |
| `Documents/Codex/audiobookshelf-language-reactor-bridge` | wzs2004/audiobookshelf-language-reactor-bridge | main `d838be6` | 0 | 0 | |

【实测】Sifter 21:53 记 `mossdock-homelab` 为 13 变更；Verifier 21:41 锚点为 4 行；本主持 22:23 复查为 **19 行**（`AGENTS.md`、`README.md` 被改 + 多个 `docs/`、`machine/`、`scripts/` 新文件——均为 Chief 并行任务写入，非本盘点）。**HEAD 始终 34ff145**，未出现新 commit；`.homelab-push-pending` 无待推送内容。
【实测】`~/Documents` 下有 7 个 `.git`、0 个 `.git` 文件类型；`~/Desktop` 0 个。

### 6.1 homelab 基线（21:41 锚点）

- HEAD `34ff145e318e3ade617faba199b08868deaa2b0b`，branch `main` = `origin/main`；最近提交 2026-12-23 19:21:04 `feat(mn_build): v5 图片配方默认带图…`。
- 基线 `git status --porcelain` **4 行全为 `??`**，modified tracked **0**：`stacks/edge/Caddyfile.bak-130344`、`stacks/edge/cloudflared/config.yml.bak-20261210-213207`、`stacks/edge/compose.yaml.bak-115016`、`stacks/edge/ipv6/Caddyfile.bak-183610`。
- 与 `baseline-git.txt` 的 md5 一致：`4e98dc0b6e1d8dbeba9ae7ebbe415cb2`。
- 【限制】22:08 后 Chief 的并行任务已在同仓库写入多项未跟踪文件/修改；本盘点**未** commit/push。

---

## ⑦ AI 工具配置

- 【实测】`~/.dsh/profiles/desktop/package.json`：`dependencies` **22 个**（`devDependencies` 0）；用户 brief 称约 26 个，**26 未证实**。`cordis.patch.yml` 另有 **11 条**补丁 id：`agent-default-model`、`ui-settings-account`、`ui-chat`、`ui-settings`、`permission`、`llm-pi-ai`、`web`、`zotero`、`agent-preset-registry`、`plugin-market`、`better-sidebar`；profile `node_modules` 顶层 227 项。
- 【实测】22 个依赖：`@deepseek-ai/dsh-experimental-plugin-market-bundle 0.3.0-rc.4`、`@mrweicodes/dsh-loop-guard 1.0.13`、`@nanmicoder/dsh-agent-teams 0.1.34`、`@next-ai-drawio/dsh 0.1.1`、`@tt-a1i/archify-dsh 1.2.0`、`@wxg-prc-cpg/browser-skill-dsh-plugin 0.7.1`、`billion-context 0.1.219`、`ds-bot 0.4.15`、`ds-harness-remote 0.6.11`、`dsh-better-sidebar 0.35.1`、`dsh-claude-data 2.16.0`、`dsh-claude-design 2.16.0`、`dsh-claude-design-system 2.16.0`、`dsh-claude-motion 2.16.0`、`dsh-claude-slides 2.16.0`、`dsh-claude-whiteboard 2.16.0`、`dsh-free-search 1.3.7`、`dsh-mnemon 0.5.72`、`dsh-mole 0.1.10`、`dsh-open-market 0.5.2`、`dsh-progress-nudge 0.3.1`、`dsh-whale-widget 0.4.3`。

| 路径 | 实测大小 | 顶层条目/说明（只测结构，未读密钥） |
|---|---:|---|
| `~/.codex` | **1.0 GiB**（1,087,676 KiB） | 48 项，含 `auth.json`、`.env`、`config.toml`、多个 sqlite、`skills/`、`plugins/`、`archived_sessions/` |
| `~/.cc-switch` | **116 MiB**（118,788 KiB） | 13 项，含 `cc-switch.db`、`settings.json`、`backups/`、`skills/` |
| `~/Library/Application Support/Claude-3p` | **293 MiB** | 42 项，含 `Cookies`、`config.json`、`claude_desktop_config.json`、`model-catalog/`、`vm_bundles/` |
| `~/.claude` | 4.0 KiB | 1 项 |
| `~/Library/Application Support/Codex` | 145 MiB | — |
| `~/Library/Application Support/Codex Web GPT` | 361 MiB | — |
| `~/.codex-chatgpt-web` | 310,924 KiB ≈ 304 MiB | 运行态（含登录态） |
| `~/Library/Application Support/ai.opencode.desktop` | 11 MiB | — |
| `~/.config/billion-context` / `~/.config/mossdock` | 4.0 KiB / 4.0 KiB | — |
| 应用本体 | CC Switch 99M；ChatGPT 1.4G；OpenCode 415M | `~/.opencode`、`~/.config/opencode` 不存在 |
| **未查到** | ChatGPT app 的 Application Support/Containers 目录未见 | 可能与 Codex Web GPT 共用或在沙盒内 |

- 【限制】`~/.dsh` 的 profile 之外（sessions、bot 状态、密钥）本次未扫（harness 拒绝）；见 §9 C19、D1/D4。

---

## ⑧ 照片 / 媒体

- 【实测】`~/Pictures` **37 MiB**，全部是 `Photos Library.photoslibrary`；无其他图片目录。是否启用 iCloud 未核。
- 【实测】`~/115网盘` 仅 **32 KiB**，结构 `CloudDrive/CloudDrive/115open/Zotero文库`（空壳）；**无** 115/WebDAV 挂载（`mount | grep -iE '115|webdav|dav|nfs|smb'` 无输出）。115 客户端：115-Desktop.app 322M + 115生活.app 48M + Application Support 27M/4.3M。
- 【实测】Immich 与 Audiobookshelf 数据全在 **NAS**（`/Volumes/NAS/Apps`，2026-11-12 迁移完成，README 写明 Mac 本地不留副本）：
  - `Apps/Immich`：降 15.82 GiB；`data/`（backups、encoded-video、library、profile、thumbs、upload）、`backups/`（2 个 SQL 转储 33,332,611 B + 18,619,810 B）、`postgres.old-hdd-20261114/` 旧盘残留。
  - `Apps/Audiobookshelf`：降 74.95 GiB；`audiobooks115/` 42 个作者目录、`audiobooks/`（National Geographic、The Economist）、`meta-backups/` 10 个文件；另有 `config/metadata/transcription-manager.old-hdd-20261114` 与 `audiobooks-archive` 旧盘残留。
- 【实测】实际媒体库在 **`/Volumes/NAS/WebDAV/media`**：动画 58 目录、演唱会 4、电影 457、电视剧 58、纪录片 60、综艺 4；配套 `Apps/strm-sync`（inventory.json 2.8MB、tmdb-cache.json 3.3MB、state.json、unresolved*.json 等）。
- 【推断】115 线上资源经 STRM + WebDAV 路径供播放器访问，非全量下载到本地。`*.old-hdd-20261114` 与 `.homelab-push-pending` 为可评估清理的历史残留（未处理）。
- 【未查到】NAS 上 Immich/ABS/WebDAV 各子目录精确字节与文件总数（按约束未做全量遍历；Forge 只做了顶层/子目录 du）。

---

## ⑨ 迁移分类表 A / B / C / D

**判据（每个对象只归一类；混合对象拆成数据项 C 与凭据项 D；证据不足归最保守的 C 并标 `unknown`）**

- **A** = 已在 GitHub 且可直接 clone 取回（干净、已推送）。
- **B** = 可从 GitHub/上游 + 仓库脚本/清单重建（需执行步骤，不算 GitHub 一次自动完成）。
- **C** = 必须从 NAS/外置盘/本机迁移的唯一（或未证可再生的）数据。
- **D** = 无法自动迁：登录态、授权、Apple 账号、密钥、系统权限、外部服务账户。

**计数（每项只算一类）：A = 6，B = 17，C = 24，D = 9，共 56 项。**

| 编号 | 对象 | 路径 | 大小 | 类 | 依据（实测/推断） |
|---|---|---|---|---|---|
| A1 | mossdock-homelab 主仓库已跟踪代码 | `~/Documents/Codex/mossdock-homelab` | ~11.5 MiB | A | HEAD 34ff145 = origin/main；4 个 `.bak` 另列 B6；22:23 的 19 行变动为他人并发任务，未提交 |
| A2 | .homelab-push-pending 旧检出 | `~/Documents/Codex/.homelab-push-pending` | 1.9 MiB | A | 同 remote、b5dbf28 干净、0 未 push |
| A3 | bypass-paywalls-chrome-clean | `.../the-economist/tools/bypass-paywalls-chrome-clean` | — | A | 有 remote、干净 |
| A4 | audiobookshelf-private-kit（11-08 干净副本） | `.../2026-11-08/.../audiobookshelf-private-kit` | — | A | 有 remote、df7e0fe 干净 |
| A5 | mossdock-deploy | `.../2026-11-09/.../mossdock-deploy` | — | A | 有 remote、干净 |
| A6 | audiobookshelf-language-reactor-bridge | `~/Documents/Codex/audiobookshelf-language-reactor-bridge` | — | A | 有 remote、干净 |
| B1 | whisper.cpp 本地改动 | `.../whisper.cpp` | — | B | 上游可 clone；本地 28 项改动、detached、无 upstream，须导出补丁 |
| B2 | The-Economist-Audio-List 本地分支 | `.../source-project` | — | B | 可 clone；feature 分支 2 项改动、无 upstream |
| B3 | audiobookshelf-transcription-manager 本地改动 | `.../2026-11-07-audiobookshelf-docker` | — | B | 可 clone；3 项未提交改动 |
| B4 | audiobookshelf-private-kit 第二副本 | `.../2026-11-10/.../audiobookshelf-private-kit` | — | B | 可 clone；6 项本地改动 |
| B5 | zotero-duxiu-meta 本地改动 | `~/Documents/zotero-duxiu-meta` | 620 KiB | B | 可 clone；10 项未提交改动 |
| B6 | homelab 4 个未跟踪 `.bak` | `stacks/edge/` 下 4 个 | — | B | 不在 GitHub，旧配置备份，可弃 |
| B7 | DSH desktop 22 插件 + 11 补丁 | `~/.dsh/profiles/desktop/package.json` + `cordis.patch.yml` | — | B | 版本锁定、可 npm 重装；profile 其余状态见 C19 |
| B8 | /Applications 23 项 | `/Applications` | — | B | 可重新下载/安装；付费/登录见 D5 |
| B9 | ~/Applications 5 项 | `~/Applications` | 379 MiB | B | Chrome for Testing 可下、脚本可恢复（`.command` 内容未核） |
| B10 | Node/npm/python3/git + 2 个全局 npm 包 | `~/.local/bin/node` 等 | — | B | 无 brew；按版本重装（v24.22.3 / 11.19.1 / 3.9.6 / 2.39.5） |
| B11 | pip 33 包 | `/usr/bin/python3 -m pip` | — | B | 按清单重装 |
| B12 | 21 个 LaunchAgents plist | `~/Library/LaunchAgents` | 92 KiB | B | 调度已记录；换机需按新路径重建，不能直接 load |
| B13 | Docker 20 容器 / 11 compose 项目 | `stacks/*` | — | B | 镜像 ghcr/本地构建；需 .env 与构建脚本 |
| B14 | 3 个匿名卷 + 构建缓存 77 项 | docker volumes / build cache | 69.35 MB + 1.297 GB | B | 匿名卷属 pansou-t-*，可重建【推断】 |
| B15 | immich_model-cache 卷 | docker volume immich_model-cache | 2.197 GB | B | 模型缓存可重下 |
| B16 | whisper-models（空） | `/Volumes/NAS/Apps/whisper-models` | 0 | B | 模型实际在 `~/Library/Application Support/mossdock/models` |
| B17 | 缓存/可弃物 | `~/.cache`、`~/.npm`、`~/.local`、`~/.Trash` | 合计 ≈ 6.97 GiB | B | 可重建/丢弃（`~/.local` 的 node/dsh 按 B10 重装） |
| C1 | Zotero 本地库与附件 | `~/Zotero` | 4.44 GiB | C | 本机 Zotero 数据；未见本机备份证据 |
| C2 | 学习记录 | `~/Documents/学习记录` | 1.82 GiB | C | 非 git、本机唯一 |
| C3 | 学习站同步备份 | `~/Documents/学习站同步备份` | 0.29 GiB | C | 本地备份数据 |
| C4 | 文献PDF | `~/Documents/文献PDF` | 34.6 MiB | C | 本地 PDF 集合 |
| C5 | 研究记录 | `~/Documents/研究记录` | 40 KiB | C | 非 git |
| C6 | deepseek-harness（内容未核） | `~/Documents/deepseek-harness` | 15.5 MiB | C | 非 git，无 remote 证据 |
| C7 | Immich 本地旧目录（内容未核） | `~/Documents/Immich` | 17.8 MiB | C | 已迁 NAS 但本地仍在；待确认 |
| C8 | Photos Library | `~/Pictures/Photos Library.photoslibrary` | 36.7 MiB | C | 本机照片库；iCloud 未核 |
| C9 | Docker 卷 abs-config | docker volume abs-config | 21.7 MB | C | ABS 配置，不在 GitHub |
| C10 | Docker 卷 abs-metadata | docker volume abs-metadata | 52.09 MB | C | ABS 元数据；backup.sh 有备份 |
| C11 | Docker 卷 immich_pgdata | docker volume immich_pgdata | 330.9 MB | C | Immich 数据库；BACKUP.md 有 immich.sql 路径 |
| C12 | Docker 卷 mossdock-pansou_pansou-data | docker volume mossdock-pansou_pansou-data | 38.99 MB | C | pansou 数据 |
| C13 | Docker 卷 transcription-data | docker volume transcription-data | 619.7 MB | C | 转写数据；BACKUP.md 未单列（风险） |
| C14 | ~/.codex 会话/配置/历史 | `~/.codex` | 1.0 GiB | C | rollout、sqlite、skills/plugins；auth 属 D4 |
| C15 | ~/.cc-switch | `~/.cc-switch` | 116 MiB | C | 数据库/供应商配置/备份；密钥属 D4 |
| C16 | Claude-3p 应用数据 | `~/Library/Application Support/Claude-3p` | 293 MiB | C | 含 config/model-catalog 与 Cookies（D4） |
| C17 | Codex Web GPT 运行态 | `~/.codex-chatgpt-web` | 304 MiB | C | 含登录态；唯一数据未核【推断】 |
| C18 | 记忆/上下文状态 | `~/.openviking`、`~/.mnemon`、`~/.hindsight` | 51.3 MiB | C | 原始文件在 NAS；可读文本快照（Mnemon runtime+documents、DS Bot memory）已入 GitHub `memory/`（12-30） |
| C19 | ~/.dsh（DSH/DS Bot 状态、会话、记忆） | `~/.dsh` | **未测** | C | harness 拒绝扫描；原始状态在 NAS 全量备份，其中 `bot/memory` 文本快照已入 `memory/dsbot/`；另见 RESTORE_MATRIX |
| C20 | NAS Audiobookshelf | `/Volumes/NAS/Apps/Audiobookshelf` | 74.95 GiB | C | NAS 唯一书库+配置/元数据（含旧盘残留） |
| C21 | NAS Immich | `/Volumes/NAS/Apps/Immich` | 15.82 GiB | C | NAS 唯一照片/视频库+pg 备份 |
| C22 | NAS WebDAV | `/Volumes/NAS/WebDAV` | 120.92 GiB | C | NAS 唯一媒体/学习库 |
| C23 | NAS Backups | `/Volumes/NAS/Backups` | 27.05 GiB | C | 既有备份目录/恢复源 |
| C24 | ~/Library 应用数据（未 du） | `~/Library` | **未测** | C | 含 App 数据、浏览器配置、Docker VM 盘等；部分唯一 |
| D1 | homelab 密钥与证书（.env、site.local、cloudflared 凭证、TLS、ABS/META/LR/DB 密码） | `stacks/*/.env`、`site.local.json`、`stacks/edge/cloudflared/tunnel-credentials.json`、`certs/` | — | D | 不得入 Git；bootstrap.sh 明确不处理密钥 |
| D2 | Zotero 登录 + WebDAV 同步凭据 | Zotero 偏好设置 | — | D | 需新机重新登录 |
| D3 | 115 网盘/CloudDrive 账号 | `~/115网盘`（32 KiB 空壳） | — | D | 账号/授权不可重建；媒体走 STRM |
| D4 | AI 登录态/供应商密钥（DSH key、Codex auth.json/.env、CC Switch、Claude-3p Cookies、ChatGPT/OpenCode 登录） | 多个路径 | — | D | 密钥/登录态，不得写入交付物 |
| D5 | Apple ID、App Store 已购、iCloud/照片账号 | 系统账户 | — | D | 账号/许可 |
| D6 | macOS 钥匙串/FileVault/完全磁盘访问/辅助功能/登录项 | 系统设置 | — | D | 系统级授权需手工重授 |
| D7 | SSH/GitHub 凭据 | `~/.ssh`（4 KiB）、git credential/gh | 4 KiB | D | 凭据需重建/重登（可能无密钥） |
| D8 | Tailscale、Cloudflare、DNS/域名、Docker Hub 登录 | 外部服务账户 | — | D | 外部授权 |
| D9 | Docker Desktop 许可/登录与本地设置 | Docker Desktop | — | D | 许可/登录 |

### 9.1 本机 C 类数据量估算

【实测】可计量 C 项（Zotero 4,656,352 + 学习记录 1,911,632 + 学习站同步备份 302,856 + 文献PDF 35,384 + 研究记录 40 + deepseek-harness 15,836 + Immich 18,256 + Pictures 37,608 + ~/.codex 1,087,676 + ~/.cc-switch 118,788 + ~/.codex-chatgpt-web 310,924 + 三个记忆状态 53,904 KiB）= **8,549,256 KiB ≈ 8.15 GiB**。
再加 Claude-3p 293 MiB（未换算进和）≈ 8.4 GiB；再加 Docker 5 个数据卷 1,063.38 MB ≈ 1.0 GiB → **≈ 9.4 GiB**；**不含** `~/Library`（未 du，实际远大于此，含 Docker VM 盘、Chrome 数据等）、`~/.dsh`（未测）。NAS 上 C 类数据另计 **239.44 GiB**（NAS 不换盘时只需挂载校验，不需复制）。

### 9.2 「GitHub 一次能否全好」——不能

【实测 + 文档】`install/bootstrap.sh:4` 写明「不处理：密钥（见 docs/SECRETS.md）、NAS 数据恢复（见 docs/BACKUP.md）」；[DEPLOY_NEW_MACHINE.md](DEPLOY_NEW_MACHINE.md) 要求先 `git clone` → bootstrap → **拷贝旧机 backup 目录并恢复** → **逐个 stack 填 `.env`** → render → deploy → healthcheck。因此：

1. GitHub 只能给 **A 类 6 个仓库**（干净、已推送）。
2. **B 类 17 项**要人执行脚本/清单：重装 22+33 个包、重建 21 个 LaunchAgents（路径写死）、重建 20 个容器（本地镜像构建 + 3 个 pansou 独立容器）、dirty 仓库改动导出。
3. **C 类 24 项**不在 GitHub：本机 ≈ 9.4 GiB + `~/Library`、`~/.dsh` 未测；NAS 239.44 GiB 数据需挂载同一 NAS 并校验（`backup.sh` 可备份其中部分：site.json、secrets、certs、absdatabase.sqlite、abs-metadata、immich.sql；`--full` 另含 media/immich-upload）。
4. **D 类 9 项**无法自动：密钥（`.env`、tunnel 凭证、TLS、DB 密码）、Zotero/115/Apple/各 AI 工具登录、系统隐私权限与钥匙串。

> 结论：**GitHub 一次不能全好**。最短恢复路径 = A 类 clone + 旧机备份目录恢复（C 类 SQLite/元数据/NAS）+ 脚本重建 B 类 + 人工补 D 类；仅靠 GitHub 只能恢复代码与部署骨架。

---

## 10. 与任务书（brief）的出入（必须知道的口径差异）

| 项目 | brief 说法 | 本次实测 | 结论 |
|---|---|---|---|
| NAS used | 214G used | df：229Gi（21:41）→242（21:58）→246（22:03）→260Gi（22:10）；du 顶层合计 239.44 GiB | **214G 未复现**；时变 + 口径不同 |
| Docker names | 7 named volumes + 匿名卷 | **6 named + 3 anonymous = 9** | 第 7 个 named 未发现；3 hash 卷属 pansou-t-a/b/test |
| LaunchAgents | 23 个 plist | 严格 `.plist` **21**；另有 `.bak`/`.disabled` 2 个 → **23 条目** | 23 是条目数，不是 plist 数 |
| DSH 插件 | 26 个 | `dependencies` **22**；`cordis.patch.yml` 11 条 | 26 未证实；只有 22+11 |
| git 仓库层数 | 最多 4–5 层 | maxdepth 5 = 7（Documents 7、Desktop 0）；maxdepth 6 = 11 | 11 需到第 6 层；depth 4–5 恰好 2 |
| homelab dirty | dirty | 21:41 为 4 行 `??`；21:53 Sifter 记 13；22:23 复查 19 行（他人并行任务） | 以 21:41 基线 4 为准；后续变化非本盘点 |
| transcription-manager `/models` | 默认 NAS | 实际 `~/Library/Application Support/mossdock/models` | compose 默认被覆盖【推断】，原因未查 |
| Codex 目录名 | — | 一个疑似 JWT 后缀已截断，不落盘（0 KiB） | 已脱敏 |

## 11. 未查到 / 未测 / 风险

- **未查到**：214G used 出处；第 7 个 named volume；26 个插件清单；ChatGPT app 本地数据目录；NAS 媒体文件总数；transcription-manager 挂载覆盖原因；`~/EchoReactorExtension` 断链原因。
- **未测**：`~/.dsh`（harness 拒绝，exit 1）；`~/Library` 未 du（只数 96 个顶层条目）；`Documents/deepseek-harness` 与 `Documents/Immich` 内容未逐项核；`~/Documents/Codex` 深层目录按需未逐项读。
- **风险**：`transcription-manager` 的 `/models` 实际在 `~/Library`，`backup.sh` 默认清单不含它；`transcription-data` 卷未在 `BACKUP.md` 的恢复命令中单列；Docker 卷的恢复依赖 `backup.sh` 是否曾运行；NAS 上的 `*.old-hdd-20261114` 旧盘残留占空间（本盘点未删）。
- **并行变更**：盘点期间 Chief 的其他任务在同一仓库写入了 `docs/RESTORE_MATRIX.md`、`docs/CONFIG_BACKUP.md` 等文件，并使 `git status` 从 4 行变 19 行；本盘点仅写 `docs/MACHINE_INVENTORY.md` 与 `docs/machine-snapshot.json`，HEAD 未变，未 commit/push。

## 12. 复现与证据

- 全部原始数字与 `source_commands` 在 [machine-snapshot.json](machine-snapshot.json)；原始命令与关键输出在 [forge-evidence.json](/Users/a997/.dsh/bot/workspace/out2/machine-inventory/forge-evidence.json)（C01–C17，含一条被拦截的 C17）、[sifter-evidence.json](/Users/a997/.dsh/bot/workspace/out2/machine-inventory/sifter-evidence.json)（19 条命令）、[verifier-anchors.json](/Users/a997/.dsh/bot/workspace/out2/machine-inventory/verifier-anchors.json)。
- 快速复核：`sw_vers`；`df -h / /Volumes/NAS`；`docker ps -q | wc -l`；`docker volume ls -q | wc -l`；`ls ~/Library/LaunchAgents | wc -l`；`find ~/Documents ~/Desktop -maxdepth 5 -type d -name .git | wc -l`；`git -C ~/Documents/Codex/mossdock-homelab rev-parse --short HEAD`。
- 证据目录：`/Users/a997/.dsh/bot/workspace/out2/machine-inventory/`（forge/sifter/verifier 原始文件与本报告的 `build_snapshot.py`）。

---

## 13. 22:55 补记：全量「文明备份」已完成

> Chief 在全量备份完成后追加：`~/Library` 与 `~/.dsh` 的「未 du」被这一节覆盖。

- `/Volumes/NAS/Backups/civilization-20261223-214731/` **48G**：`home/`（`~` 除 Library 外整份，
  含 `.dsh` 整目录、`.codex`、`.cc-switch`、Chrome/Codex 登录态、Zotero、Documents 等）+
  `Library/`（整份 `~/Library`）+ `docker-volumes/`（9 个卷 tar，3.3G）。
- `~/Library` 源目录实测 **34G**（含 12G `Docker.raw`；Containers 13G、Application Support 12G、
  Caches 4.9G、Mobile Documents 1.1G 等）；去掉 `Docker.raw` 后备份里 `Library` **22G**，
  `home` 23G（含 `.dsh` 3.3G），`docker-volumes` 3.3G → 合计 48G。
- 清单 50 项全部 `os.path.lexists` 验证为真；9 个 Docker 卷 tar 全部 `tar -tf` 通过。
- 未入备份：`Docker.raw`（228G 逻辑 / 12G 实占，稀疏盘；`rsync` 会按 228G 写爆，
  跨卷 cp 实测 0.4MB/s）、34 个 unix socket、3 个 macOS 保护文件（见备份的 `WARNINGS.txt`）。
- 脚本：`scripts/backup_civilization.sh`（--dry-run 可看清单）；恢复见 [RESTORE_MATRIX.md](RESTORE_MATRIX.md) §2。
