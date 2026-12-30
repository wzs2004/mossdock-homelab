# 恢复矩阵 — 换新 Mac 什么能自动、什么不能

> **2026-12-31 更新**：最新全量备份 `/Volumes/NAS/Backups/civilization-20261231-002018`（62G / 68 个顶层路径）新增 `system/` 系统级自装件（本机 `/Library/LaunchDaemons` 6 个，备份到 5 个——缺 root-only 700 的 Tailscale plist；`LaunchAgents` 2 个；本机 `PrivilegedHelperTools` 3 个，备份到 2 个——缺 root-only 的 `com.docker.socket`；`/usr/local`、macFUSE、Extensions、Tailscale 空目录、Google、hosts），2/6 通过 `sudo bash install/restore_system.sh --apply --backup "$B"` 恢复，`--skip-system` 可跳过。`restore_civilization.sh` 现在**默认整份合并 `~/Library`**（仅排除 Keychains、Caches、旧 Docker 容器；`--whitelist-only` 退回 12-27 的白名单），因此 Safari/Messages/Mail/Containers/Group Containers 一并恢复。仍需人工的只剩：Keychain、TCC 授权、OAuth/Apple 账号与部分登录、Docker 首次条款、Tailscale 重新登录与重启加载系统级服务。
>
> **2026-12-30 更新**：新增可读记忆快照 `memory/`（Mnemon runtime 27 条 + documents 104 篇 + DS Bot memory，204 文件，1.8 MB）与 `install/restore_memory.sh`；原始记忆 12-30 副本在 `/Volumes/NAS/Backups/memory-20261230-093144/`（含 `.openviking`/`.hindsight`）。说明见 [MEMORY_SYSTEM.md](MEMORY_SYSTEM.md)。
>
> **2026-12-27 更新（历史）**：最新备份 `/Volumes/NAS/Backups/civilization-20261227-204804`（在 12-26 备份上再次刷新到当前）。`~/.dsh/`（`cordis.patch.yml` 模型/provider 配置、22 个插件包、`sessions`、`bot/{memory,ledger}`、`storages` 等）与 `~/.codex/`（`config.toml`、`auth.json`、`memories_1.sqlite`、`plugins`、`skills`、`sessions`）整个目录都在 `home/` 备份内；`restore_civilization.sh` 的 Library 白名单在 12-27 补全 DSH/Codex/Sky 的 HTTPStorages、Group Containers、Application Scripts 与偏好项，并新增 4/4 步重指向备份里的绝对软链。`~/.codex/config.toml` 等文本里的 `/Users/a997/...` 绝对路径不改写——要 100% 原样，新 Mac 短用户名须为 `a997`。上一份：`/Volumes/NAS/Backups/civilization-20261226-220253`。
>
> **2026-12-26 更新（历史）**：12-26 备份（12-23 备份增量刷新）：Docker 卷 10 个（新增 `mossdock-edge_relay-data`）、镜像 21 个 tag（新增 `node:24-alpine`）、含 relay `node_modules`；`deploy.sh`/`restore_civilization.sh`/`healthcheck.sh` 已覆盖 relay。下文 12-23 的逐项数字未改，仅作细节参考。
>
> **2026-12-24 更新（优先看）**：新 Mac 已支持一键自动部署：先看 [AI_START_HERE.md](../AI_START_HERE.md) 执行卡，再跑
> `bash install/deploy_new_mac.sh --dry-run` 与 `--apply`（前置：macOS 用户名 `a997`、Apple 芯片、NAS 挂到 `/Volumes/NAS`、约 70 GiB 空间；细节与手动回退见 [DEPLOY_NEW_MACHINE.md](DEPLOY_NEW_MACHINE.md)）。
> 脚本自动处理：**App**（21 个可迁项，online 优先、失败回退 `Applications/` 备份）、**数据/配置/密钥**（`home/`、整份 `Library/`（排除 Keychains/Caches/旧 Docker 容器）与 13 个仓库密钥文件）、**系统级自装件**（`sudo install/restore_system.sh`）、**Docker**（镜像 tar 21 个 tag 与 10 个卷）、bootstrap/render、`NO_BUILD=1` 部署与巡检。
> 仍需手动的只有：Keychain（脚本明确不碰）、macOS TCC 权限、部分登录/OAuth/Apple 账号与订阅验证、Tailscale 重新登录，以及 Docker Desktop 首次启动可能的人工条款/登录。
> **本页 12-23 的三层资产表与逐项命令仍是查路径、大小、手动回退的细节参考**；与一键范围不同的“要手动装 App”等旧表述，在已覆盖部分以一键脚本为准。
>
> **备份补充（2026-12-24）**：`Applications/` 与 `docker-images/` 已在 12-24 补入同一备份目录
> `/Volumes/NAS/Backups/civilization-20261223-214731`：`Applications/` 有 25 个目录项（22 个 `.app` + `Utilities` + 2 个隐藏项，用户可见 23 项；`install/apps.tsv` 只迁其中 21 个，不含 Safari/Utilities）；`docker-images/` 有 `mossdock-images.tar`（约 1.3G）与 `IMAGES.txt`（20 个 tag）。12-24 已把这两项的说明追加到该目录的 `README.txt`/`MANIFEST.txt`。

> 生成 2026-12-23。配套：[AI_START_HERE.md](../AI_START_HERE.md) ·
> [MACHINE_INVENTORY.md](MACHINE_INVENTORY.md) · [CONFIG_BACKUP.md](CONFIG_BACKUP.md) ·
> [BACKUP.md](BACKUP.md)。
> 一句话：**GitHub 带「大脑」、NAS 带「身体」、手带「钥匙」。**

## 三层资产

| 层 | 在哪 | 新机怎么恢复 | 自动化 |
|---|---|---|---|
| 规则/技能/脚本/配置模板/全部总结 | GitHub `wzs2004/mossdock-homelab` | `git clone` + `bash install/bootstrap.sh` | ✅ 全自动 |
| 记忆文本快照（Mnemon runtime+documents、DS Bot memory） | 仓库 `memory/`（2026-12-30） | `bash install/restore_memory.sh --apply` | ✅ 文本记忆（完整状态仍靠 NAS） |
| 旧机的脱敏配置结构（DSH/Codex/CC Switch/shell/LaunchAgents） | 仓库 `machine/` + `docs/CONFIG_BACKUP.md` | `bash install/restore_machine_config.sh --apply` | ✅ 大部分，密钥手填 |
| AI 原文、个人资料、浏览器、配置副本 | `/Volumes/NAS/Backups/civilization-20261223-214731/` | `rsync` 拷回 + 改权限 | ⚠️ 命令可跑，需挂盘 |
| 媒体库/服务数据库 | `/Volumes/NAS/Apps/...`、`/Volumes/NAS/WebDAV/zotero` | 挂回同一路径 → `bash scripts/deploy.sh` | ⚠️ 需先挂盘 |
| 密钥值、OAuth、登录态、macOS 权限、App 安装 | 不在仓库；部分登录态在 NAS 备份 | 人手动 | ❌ 必做 |

## 1. GitHub 里有什么（能直接 clone 的）

```
memory/            记忆文本快照（2026-12-30：Mnemon runtime+documents + DS Bot memory）
agent/             AGENTS.md、USER-PROFILE.md、profile-log.md、skills（15 个）
docs/              部署/恢复/机器盘点/配置备份/AI 聊天史总结/工作流目录
machine/           本机配置的脱敏 YAML/plist/env（见 docs/CONFIG_BACKUP.md）
scripts/           render、healthcheck、deploy、backup、backup_civilization 等
stacks/            docker compose（abs / immich / audiobookshelf …）
install/           bootstrap.sh、restore_machine_config.sh
extensions/        Chrome 扩展
site.json          域名、服务端口、域名唯一事实来源
```

新机：

```bash
git clone https://github.com/wzs2004/mossdock-homelab.git ~/mossdock-homelab
cd ~/mossdock-homelab && bash install/bootstrap.sh
python3 scripts/render.py --check
```

→ 规则、技能、脚本、脱敏配置、工作流目录就位（**不含**数据和密钥）。
> 2026-12-30 起 `memory/` 提供可读文本记忆快照，新机可 `bash install/restore_memory.sh --apply` 导入；见 [MEMORY_SYSTEM.md](MEMORY_SYSTEM.md)。

## 2. NAS 上的「文明备份」2026-12-23

外置盘「NAS」2.7T（APFS，`/dev/disk5s1`，UUID `7408E893-4C95-4CC4-854F-7ABCC6CDA238`），
挂载点必须叫 **`/Volumes/NAS`**。插上后在 Finder/磁盘工具确认已挂载。
2026-12-23 新增：

```
/Volumes/NAS/Backups/civilization-20261223-214731/
  README.txt  MANIFEST.txt
  home/      ~/ 除 Library 外的整份原样副本：所有点开头目录也在内
             （.dsh 全部：sessions 493 会话原文 + bot/workspace + 配置；.codex、.cc-switch、
             .config、.local、.npm、.ssh、.claude、.agents、.openviking、.mnemon、.hindsight …）
             Zotero（4.4G）、Documents（5.0G）、Pictures、Desktop、Downloads、.zsh*、
             Applications（370M）、.Trash、.cache 等
  Library/   整份 ~/Library（Keychains、Messages、Safari、Containers、Caches、
             Application Support/Google/Chrome（1.6G）、Codex、Claude-3p …）
             唯一除外：Containers/com.docker.docker/.../Docker.raw（228G 逻辑稀疏盘，见下）
  docker-volumes/  9 个 Docker 卷的 tar（3.3G；VOLUMES.txt + <卷名>.tar）
```

> 这份备份**含未脱敏的登录态/密钥**：只能留在 NAS。**绝对不要** `git add` 它。
> 脚本：`scripts/backup_civilization.sh`（可重跑；`--dry-run` 先看）。
> 整份 `~/Library` 用 `rsync --no-specials`：34 个 unix socket 不能复制；少数系统保护
> 文件若 `Permission denied` 会记到 `WARNINGS.txt`，不影响换机恢复。
> Docker 的 228G 稀疏盘 `Docker.raw` 没直接拷（openrsync 会按 228G 写爆；跨卷 cp 只有约
> 0.4MB/s）。它上面的 9 个 Docker 卷已导出到 `docker-volumes/`。

### 恢复（示意，先确认新机没有同名数据要保留）

```bash
D=/Volumes/NAS/Backups/civilization-20261223-214731
# 先看（不要直接 -a --delete 覆盖新机的）
rsync -an $D/home/.dsh/sessions ~/.dsh/
rsync -an $D/home/.codex ~/
# 确认后逐项：
rsync -a $D/home/.dsh/sessions ~/.dsh/
rsync -a $D/home/.dsh/bot/workspace ~/.dsh/bot/
rsync -a $D/home/.codex ~/
rsync -a $D/home/.cc-switch ~/
rsync -a $D/home/.codex-chatgpt-web ~/
rsync -a $D/home/.openviking ~/ ; rsync -a $D/home/.mnemon ~/ ; rsync -a $D/home/.hindsight ~/
rsync -a $D/home/Zotero ~/              # 4.4G，先退 Zotero
rsync -a $D/home/Documents ~/           # 5.0G
rsync -a $D/home/Pictures ~/
rsync -a $D/home/.dsh ~/                 # 或先只恢复 sessions；这一步会带 DSH 的本地状态
rsync -an $D/Library/ ~/Library/          # 先 dry-run 看；整份 Library 会覆盖新机同名文件
rsync -a $D/Library/ ~/Library/

# Docker 卷（可选，3.3G；先建卷再解 tar；卷名见 VOLUMES.txt）
for f in "$D"/docker-volumes/*.tar; do
  v=$(basename "$f" .tar); docker volume create "$v" >/dev/null
  docker run --rm -v "$v:/v" -v "$D/docker-volumes:/b:ro" alpine:3.20 \
    tar xf "/b/$(basename "$f")" -C /v
done
```

**别忘先退出相关 App**（Zotero/Codex/Chrome/DSH），恢复后重开；启动 DSH 前确认会话目录权限。
`chmod -R go-rwx` 保护带密钥的文件。

## 3. NAS 上的数据（不是拷，是挂回后直接用）

| 路径 | 大小 | 说明 |
|---|---:|---|
| `/Volumes/NAS/Apps/Audiobookshelf` | 75G | 有声书库 + ABS 数据库（先用 [BACKUP.md](BACKUP.md) 里的方法恢复 absdatabase.sqlite） |
| `/Volumes/NAS/Apps/Immich` | 16G | Immich 照片（另 `Documents/Immich` 18M 是上传目录或备份） |
| `/Volumes/NAS/WebDAV/zotero` | 121G | Zotero WebDAV 全量附件（比本机 Zotero 4.4G 大 —— 以 NAS 为准） |
| `/Volumes/NAS/Apps/study-progress` | 471M | 学习站进度数据库 |
| `/Volumes/NAS/Apps/remux-cache` | 229M | 转码缓存，可不要 |
| `/Volumes/NAS/Apps/strm-sync` | 7.7M | strm 同步 |
| `/Volumes/NAS/Apps/whisper-models` | 0B | 空目录 |
| `~/Library/Containers/com.docker.docker` | 12G（逻辑 228G） | Docker Desktop 的 VM 盘；**Docker.raw 不进备份**。**9 个卷**另在 `docker-volumes/`（3.3G），镜像用 compose rebuild |

外置盘没挂回 `/Volumes/NAS` 之前，**不要** `deploy.sh`：compose 里 `create_host_path: false`
会拒绝把本地空目录当 NAS。

## 4. 必须手动的（机器不能替你）

1. **密钥**（[SECRETS.md](SECRETS.md)）：先跑 `bootstrap.sh` 生成 `site.local.json` 的占位 → 把旧值填回。
   旧值来源：旧机 `.env`、Keychain、各平台后台（不要从聊天记录里找）。
2. **AI 登录**：DSH/DeepSeek API Key、Codex ChatGPT 登录（OAuth）、CC Switch 的供应商配置。
   若从 NAS 恢复了 `.codex`、`.cc-switch`、`Codex*`、`Chrome`，登录态可能还在；不行再登录。
3. **App 安装**：旧机无 Homebrew（见 MACHINE_INVENTORY.md）。Docker Desktop、DSH、ChatGPT、
   Zotero、MarginNote 5、Chrome、115、UU 远控、CC Switch 等按清单手动装。
4. **macOS 权限**：辅助功能、屏幕录制、全盘访问、UU「允许被协助」——只能本机弹窗点。
5. **Zotero 同步**：`Zotero → 设置 → 同步 → 文件同步 → WebDAV`，URL 等见 `docs/SECRETS.md`（或旧配置）。
6. **NAS/挂载**：插盘确认 `/Volumes/NAS`；如路径变了，改 `site.local.json` 或挂载点。
7. **域名/证书**：`site.json` 在仓库里；证书/密钥不在，`deploy.sh` 会缺 → 看 [SECRETS.md](SECRETS.md)。

## 5. 不能全自动的边界（直说）

| 想全自动 | 结果 |
|---|---|
| 一条命令装完所有 GUI App | 做不到：App Store/订阅/许可/登录 |
| 一条命令连 NAS 搬完 200G | 做不到：先要有人插盘/挂载 |
| 一条命令填完密钥 | 做不到：不想把真密钥写进公开 GitHub |
| 一条命令让 macOS 授权 | 做不到：TCC 只认本机弹窗 |
| 其余配置/规则/脚本 | 已能：`bootstrap.sh` + `restore_machine_config.sh` |

## 6. 验证恢复是否成功

```bash
cd ~/mossdock-homelab
bash scripts/healthcheck.sh            # 服务层
python3 scripts/render.py --check      # 配置漂移
ls ~/.dsh/sessions | wc -l             # 期望 493 个会话目录（或 jsonl.zstd 文件数）
ls ~/.codex/sessions | wc -l           # 月目录
docker ps --format '{{.Names}}' | wc -l
```

数据类可 `diff -qr` 抽查小文件（如 `~/.dsh/AGENTS.md`），大目录看 `du -sh` 源/目标一致。
