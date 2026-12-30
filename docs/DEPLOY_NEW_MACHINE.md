# 在新 Mac 上部署（2026-12-31 一键 runbook）

> 入口：[AI_START_HERE.md](../AI_START_HERE.md) · 恢复细节：[RESTORE_MATRIX.md](RESTORE_MATRIX.md) ·
> 脱敏配置：[CONFIG_BACKUP.md](CONFIG_BACKUP.md) · 密钥：[SECRETS.md](SECRETS.md)
>
> **默认路径**：`install/deploy_new_mac.sh --apply` 从 GitHub + NAS 备份自动恢复自托管系统。
> 脚本只读备份；写入限于本机 HOME、`/Applications`（或 `~/Applications`）、仓库的密钥文件、Docker 镜像/卷，以及经 `sudo` 恢复的 `/Library`、`/usr/local`、`/opt` 系统级自装件。不在旧机上运行。

## 1. 前置条件（`--apply` 会硬检查）

| 条件 | 要求 / 脚本行为 |
|---|---|
| macOS 用户名 | 必须是 **`a997`**。脚本用 `id -un` 比较；不满足直接中止。**不要用别的用户名硬跑**；`--user` 只改校验期望值，仓库与备份里的绝对路径仍是 `/Users/a997`，先问用户。 |
| 芯片与终端 | Apple 芯片；`uname -m` 必须为 `arm64`。若终端在 Rosetta 下输出 `x86_64`，脚本会拒绝，需改开原生 arm64 终端；非 Apple 芯片不能用。 |
| 命令行工具 | `xcode-select -p` 成功，且 `git`、`python3` 可用；缺少时先在终端跑 `xcode-select --install`，安装完成后重跑。 |
| NAS | 文明备份挂载在 `/Volumes/NAS`（或传 `--backup DIR`）。默认取 `/Volumes/NAS/Backups/civilization-*` 中修改时间最新的目录，要求其中有 `home/` 与 `Library/`；没有 `Applications/` 只警告（但完整迁移会失败）；缺 `docker-volumes/` 或 `system/` 警告（后者令系统级自装件不恢复）。 |
| 磁盘空间 | `$HOME` 可用 ≥ **70 GiB**（脚本默认阈值；备份本体 62 GB、恢复数据约 56 GB，另需 Docker/系统开销，建议 70–90 GiB）。由 `df -Pk "$HOME"` 判断。仅在用户确认空间足够时才考虑 `--skip-free-check`。 |
| App 目标目录 | 默认 `/Applications`（可写时），否则 `~/Applications`；必须可写。环境变量 `APP_DEST` 可覆盖。 |
| 网络 | clone 仓库；`--source auto` 时 5 个线上 App 会下载官方 DMG，失败回退备份。 |

`--dry-run`（不写任何参数时也是 dry-run）**只打印计划就退出 0，不做上述硬检查，也不调用子脚本**；不要把 dry-run 成功当成可以部署。

## 2. 一条命令

```bash
git clone https://github.com/wzs2004/mossdock-homelab.git ~/mossdock-homelab
cd ~/mossdock-homelab

bash install/deploy_new_mac.sh --dry-run   # 先看计划：备份目录、目标 App 目录、各阶段
bash install/deploy_new_mac.sh --apply     # 真正部署
```

脚本默认日志：`~/Library/Logs/mossdock-deploy-YYYYMMDD-HHMMSS.log`（stdout/stderr 同时入日志）；App 子日志 `~/Library/Logs/mossdock-deploy-install-YYYYMMDD-HHMMSS.log`。

## 3. 每个阶段实际做什么

### 0/6 前置检查

校验用户名、arm64、Xcode CLT/git/python3、`$BACKUP/Library`、可用空间、App 目录可写，随后创建日志并进入 1/6。`$BACKUP/Applications` 缺失只警告，但会令后续完整安装无法通过；`system/` 缺失只警告（系统级自装件不会恢复）。

### 1/6 安装 App（`install/install_apps.sh` + `install/apps.tsv`）

- 清单共 **21 个 App**：5 个 `online`（Docker、Google Chrome、MarginNote 5、Zotero、Clash Verge），16 个 `backup`（其余旧机第三方 App；Safari/Utilities 不在清单内）。
- `--source auto`（默认）：`online` 项先下载官方 DMG（`curl` 带重试/超时，可代理），验证为有效 DMG 后用 `hdiutil` 挂载、`ditto` 拷入 staging，检查 `Info.plist` 与 `CFBundleExecutable` 可执行后移到目标；**下载/验证/安装失败则回退 `$BACKUP/Applications`**。`backup` 项只从备份安装。
- `--source backup`：全部只从备份安装，不下载；`--source online`：只在线装 online 项且不回退，不能完成完整迁移。
- 目标已有且结构有效的 App 默认跳过；`--force-apps` 才覆盖重装。副本装好后对目标执行 `xattr -dr com.apple.quarantine`；`codesign` 验签失败只警告不阻断。
- 子脚本任一项失败返回非 0 时，wrapper 记软警告并继续。随后 wrapper **硬检查 6 个核心 App**：Docker、Clash Verge、Zotero、MarginNote 5、Google Chrome、ChatGPT；缺一个即中止并提示可重跑 `--force-apps --source backup`。

### 2/6 恢复文明备份（`install/restore_civilization.sh --apply`）

- 要求备份有 `home/` 与 `Library/`。`home/` 顶层按白名单恢复：
  - `home/` 顶层：`.agents`、`.cc-switch`、`.claude`、`.claude.json`、`.codex`、`.codex-chatgpt-web`、`.config`、`.docker`、`.dsh`、`.grok`、`.hindsight`、`.litreview`、`.local`、`.mnemon`、`.npmrc`、`.openviking`、`.ssh`、`.study_outline_sync.json`、`.win-pilot`、`.zprofile`、`.zsh_history`、`.zshrc`、`.zshenv`、`Applications`、`Desktop`、`Documents`、`Downloads`、`Movies`、`Music`、`Pictures`、`Public`、`Zotero`、`115网盘`、`Audiobookshelf-Import`、`EchoReactorExtension`。`Documents` 排除 `Codex/mossdock-homelab`，旧仓库不覆盖当前 clone。
  - `~/Library/`：**默认整份合并**（`rsync --checksum --no-specials`，仅排除 `Keychains`、`Caches`、`Containers/com.docker.docker` 与 `.DS_Store`），Safari、Messages、Mail、Containers、Group Containers 一并恢复。整份 rsync 遇到少量系统保护文件报错时不中断，警告写入 `$RESCUE/library-warnings.txt`。`--whitelist-only` 可退回显式白名单（`--full-library` 仍接受，已默认开启）。**不碰 `Library/Keychains`**，旧 Docker VM 盘不恢复。
- **整软件状态已在范围内**：`~/.dsh/` 整目录（`profiles/desktop` 的 `cordis.patch.yml` 默认模型/provider/模型表、`package.json`+`pnpm-lock.yaml`+`node_modules` 的 22 个插件包、`profiles/web`、`sessions`、`bot/{memory,ledger,chat-index.sqlite,state.json,secrets.json}`、`storages/workspace.json`、`attachments`、`dsh-runtimes` 等）与 `~/.codex/` 整目录（`config.toml`、`auth.json`、`memories_1.sqlite`、`sessions`、`archived_sessions`、`plugins`、`skills`、`state_5.sqlite`、`thread_history_1.sqlite` 等）。`~/Library` 白名单还含 DSH/Codex/Sky 的 `HTTPStorages/*`、`Group Containers/2DC432GLL2.com.openai.sky.CUAService`、`Application Scripts/2DC432GLL2.com.openai.sky.CUAService`、`Preferences/com.openai.sky.CUAService.plist`。**`~/.codex/config.toml` 等文本内的 `/Users/a997/...` 绝对路径不会改写**，所以 100% 原样仍要求新 Mac 短用户名是 `a997`。
- 覆盖前把新机被替换的原文件备份到 `~/Library/Application Support/mossdock-deploy-backups/restore-<YYYYMMDD-HHMMSS>/`（rescue），目录权限 700。
- 从备份里的旧仓库（`$BACKUP/home/Documents/Codex/mossdock-homelab`）补回 **13 个被 gitignore 的密钥/配置文件**到当前仓库：`site.local.json`；`stacks/` 下 audiobookshelf、econaudio、edge、immich、lr-bridge、meta-bridge、pansou、transcription-manager、webdav 的 `.env`；`stacks/lr-bridge/config.json`；`stacks/edge/cloudflared/tunnel-credentials.json`；`stacks/edge/ipv6/dns-auth.json`。备份没有的文件跳过；写回后密钥文件 chmod 600，敏感 home 目录 chmod 700。
- **系统级自装件（需 sudo）**：若备份有 `system/`，2/6 在 `restore_civilization.sh` 后调用 `sudo bash install/restore_system.sh --apply --backup "$BACKUP"`（交互终端外会跳过并 WARN，可稍后手动补）。覆盖 `/Library/LaunchDaemons`、`/Library/LaunchAgents`、`/Library/PrivilegedHelperTools`、`/Library/Application Support/{iSecSP,CodexComputerUseAuthorizationPlugin}`、`/Library/Filesystems/macfuse.fs`、`/Library/Extensions`、`/Library/Tailscale`、`/Library/Google`、`/usr/local`、`/opt`；`/etc/hosts` 只补旧机有、新机没有的行（如 `::1 dav6.mossdock.autos`）。被替换文件存到 `/Library/Application Support/mossdock-deploy-backups/system-restore-<时间>/`。Tailscale LaunchDaemon plist 因 700 权限进不了备份，缺失时由 `tailscaled install-system-daemon` 重建。Docker 的 `com.docker.socket` helper 权限 root-only（`-rwx--x--x`）同样不进备份，Docker Desktop 首次启动若提示 “Docker Desktop requires privileged access…” 输管理员密码会重建。恢复后需重启/重新登录；TCC 授权和 Tailscale 登录仍需人工。
- 默认 dry-run；只有 `--apply` 写入。默认即整份 Library；只想要白名单可加 `--whitelist-only`。
- **绝对软链重指向（4/4 步）**：恢复后扫描 `.dsh`/`.agents`/`.codex` 等目录与 `Application Support/@deepseek-ai`、`Codex`、`Codex Web GPT`、`OpenAI`、`com.openai.codex`，把指向旧 HOME 的绝对软链改到当前 `$HOME`，把旧仓库路径改到当前 `$ROOT`。旧 HOME 默认读 `$BACKUP/README.txt` 的 `源用户:` 行，可用 `--old-home DIR` 覆盖。
- **记忆文本快照（2026-12-30）**：全量 2/6 已恢复 `.mnemon`、`.openviking`、`.hindsight`、`.dsh`（含 `bot/memory`）。若只导入记忆（不碰其他状态），新机可直接 `bash install/restore_memory.sh --dry-run` → `--apply`；详见 [MEMORY_SYSTEM.md](MEMORY_SYSTEM.md)。

### 3/6 `install/bootstrap.sh`

`bootstrap.sh` 检查 python3；若仓库缺少 `site.local.json` 会从示例复制并生成随机 `play.path_secret`（一键路径通常已从备份补回旧值）；运行 `python3 scripts/render.py`；备份已有真实文件后软链 `~/.dsh/AGENTS.md`、`~/.dsh/USER-PROFILE.md`、`~/.dsh/profile-log.md`、`~/.dsh/homelab` 与全部 `skills/*` 到 `~/.agents/skills/`。它还会检查 docker/compose，并打印一段旧的手动「下一步」提示——在一键脚本中请忽略该提示，步骤 4–6 会继续执行。

### 4/6 加载 Docker 镜像、恢复数据卷

1. `docker info` 不可用时尝试 `open -g -a $DOCKER_APP`（或 `Docker`）并最多等待 **90 秒**。首次启动可能需要用户在 Docker Desktop 接受许可/登录；90 秒后仍不可用则退出 1，提示用户手动处理后再重跑。
2. `docker load -i "$BACKUP/docker-images/mossdock-images.tar"`；若 `IMAGES.txt` 存在，逐行 `docker image inspect` 验证每个非空 tag。2026-12-26 备份有 **21 个 tag**，任一缺失即中止。
3. 调用 `install/restore_docker_volumes.sh --force "$BACKUP"` 恢复备份中的全部数据卷（2026-12-26 备份为 10 个，含 `mossdock-edge_relay-data`）。卷 tar 与 `VOLUMES.txt` 交叉核对。恢复前先对所有归档做只读 `tar -tf` 预检，预检失败不创建/删除任何卷；`--force` 下若目标卷被任何容器（含已停止）附着，拒绝删除并整体退出；只有无容器附着的已存在卷才会被删除并用备份 tar 重建。导入失败或按 Ctrl-C 中断时，脚本只清理半成品新卷。

> ⚠️ `--force` 不安全回滚：旧卷在导入开始前就被删除，**若随后导入失败或被中断，旧卷数据已经不在，无法恢复**（只能保留备份 tar）。要求严格保留旧卷时不要用 `--force`，先对要替换的卷做一次备份。

> ⚠️ wrapper 默认带 `--force`。**首次恢复后不要再随手整跑 `--apply`**：已存在且未被容器占用的卷会被删除并从备份重建，恢复后新增的数据会丢；若卷正被容器使用，则 4/6 会直接拒绝。只想重启服务用 `bash scripts/deploy.sh`。

### 5/6 启动服务

`NO_BUILD=1 bash scripts/deploy.sh`。实际行为：[scripts/deploy.sh](../scripts/deploy.sh) 预检 docker、docker compose 与 `site.json` 的 `site.nas_root` 目录；运行 `render.py`；创建网络和 `mossdock-edge`；缺少的 `stacks/*/.env` 从 `.env.example` 复制占位（不会生成真密钥）；逐个 `docker compose up -d`（`NO_BUILD=1` 时把 `--build` 改成 `--no-build`），重载 caddy，最后内部巡检一次。此步失败只记软警告并继续到 6/6。

> **relay 依赖**：`deploy.sh` 启动 edge 前检查 `stacks/dsbot-relay/app/node_modules`，缺失时用 `node:24-alpine` 容器跑 `npm ci --omit=dev`（需联网）。用 2026-12-26 备份恢复时 `restore_civilization.sh` 会离线补回该目录；旧备份或手工 clone 要有网络才能起 relay。`healthcheck.sh` 会在 `mossdock-relay` 容器内探 `/healthz`，结果计入 OK/FAIL。

### 6/6 巡检

最多 6 次运行 `scripts/healthcheck.sh`，间隔 5 秒；统计输出中以 `FAIL` 开头的行。打印 `docker ps` 与日志路径。**仅当 `FAIL=0` 且没有软失败（`SOFT_WARN=0`）时退出 0 并打印「部署完成」**；否则退出 1。1/6 中非核心 App 安装失败、5/6 `deploy.sh` 非零都会令最终退出码为 1，即使服务巡检已通过，所以仍须看日志确认软失败项。

## 4. 参数参考（实际脚本）

### `install/deploy_new_mac.sh`

| 参数 | 行为 |
|---|---|
| `--dry-run` / `--apply` | 默认 dry-run；`--apply` 才检查并写文件 |
| `--backup DIR` | 指定备份根目录；默认选 `/Volumes/NAS/Backups/civilization-*` 中修改时间最新项 |
| `--source auto\|online\|backup` | 传给 `install_apps.sh`；默认 `auto`（online 优先失败回退备份）。完整迁移用 `auto` 或 `backup` |
| `--proxy URL` | 下载 App 的代理（也读环境变量 `MOSS_DOCK_PROXY`） |
| `--user NAME` | 改变期望的 macOS 用户名（默认 `a997`，env `MOSS_DOCK_USER`）。**仅改校验；不迁移 `/Users/a997` 路径，非 a997 时先问用户** |
| `--min-free-gb N` | 可用空间阈值 GiB，默认 70（env `MOSS_DOCK_MIN_FREE_GB`），须整数 |
| `--force-apps` | 已存在有效 App 也覆盖重装（对应子脚本 `--force`） |
| `--skip-apps` | 跳过 1/6（不装 App，也不做核心 App 检查） |
| `--skip-data` | 跳过 2/6（含系统级恢复） |
| `--skip-system` | 跳过 `restore_system.sh`（系统级自装件需稍后 `sudo` 手动补） |
| `--skip-docker` | 跳过 4/6（不加载镜像、不恢复卷） |
| `--skip-start` | 跳过 5/6，但仍会运行 6/6 巡检 |
| `--no-force-volumes` | 不向卷恢复脚本传 `--force`；任何已有目标卷都按冲突拒绝 |
| `--skip-free-check` | 跳过 70 GiB 检查；仅在已确认空间足够时使用 |
| `-h`, `--help` | 输出脚本顶部说明 |

日志固定写 `~/Library/Logs/mossdock-deploy-<时间>.log`；App 目标目录可用环境变量 `APP_DEST` 覆盖。

### 下层脚本（排障时）

- `install/install_apps.sh`：`--apply`（默认 dry-run，不传 `--apply` 不写）、`--backup DIR`、`--source auto|online|backup`、`--only "Docker.app,Zotero.app"`、`--force`、`--proxy URL`、`--dest DIR`。已有有效 App 未加 `--force` 时跳过，因此可用于只补装缺失项。
- `install/restore_civilization.sh`：默认 dry-run；`--apply`、`--backup DIR`、`--whitelist-only`（退回显式白名单）、`--full-library`（整份 Library，默认已开启）、`--home DIR`、`--repo DIR`、`--old-home DIR`。默认整份 Library 仅排除 Keychains/Caches/旧 Docker 容器；覆盖前自动 rescue。
- `install/restore_system.sh`：默认 dry-run；`--apply`（真实系统需 `sudo`）、`--backup DIR`、`--root DIR`（隔离测试，不碰真实 `/Library`）。只写列出的系统级路径，`/etc/hosts` 只补缺失行，被替换文件 rescue；不恢复 Keychain、TCC 或登录态。
- `install/restore_docker_volumes.sh`：`--dry-run`（只读校验与计划，不改卷；不拉 helper 镜像）、`--force`（允许替换已存在卷，但被容器附着的卷绝不删除）、`--only NAME`（可重复）、`--prefix PREFIX`（隔离测试）、`--helper-image IMAGE`（默认 `alpine:3.20`；非 dry-run 缺失时拉取）。位置参数为备份根目录或 `docker-volumes/`；省略时要求 `/Volumes/NAS/Backups/*/docker-volumes` 恰好一个。
- `scripts/deploy.sh`：`--no-build`（等价环境变量 `NO_BUILD=1`）、`--only TARGET`（代码实际支持 `abs`、`meta`、`transcription`、`lr`、`econ`、`immich`、`remux`、`edge`、`webdav`、`pansou`、`study-api`；不带为全部）。`--build` 仅被接受但不强制构建。

## 5. 失败与重跑

先看终端输出与 `~/Library/Logs/mossdock-deploy-*.log`，确认失败在哪个编号阶段，再按下表处理。**不要因为只是重启就重跑整个 `--apply`**（见 4/6 的 `--force` 警告）。

| 现象 / 失败阶段 | 处理 |
|---|---|
| 0/6 用户名或芯片不符 | 停下并问用户。不要用 `--user` 或 Rosetta 终端硬绕；不是 Apple 芯片无法一键。 |
| 0/6 提示缺 Xcode CLT/git/python3 | `xcode-select --install`，等安装完成后重跑 `--apply`。 |
| 找不到备份 / NAS 未挂载 | 接上并挂载 NAS 到 `/Volumes/NAS`，确认备份目录存在后重跑；路径不同传 `--backup DIR`。 |
| 0/6 空间不足 | 清理出 60–75 GiB 或换盘；`--skip-free-check` 只在用户确认空间足够时用。 |
| 2/6 系统级恢复被取消或 sudo 失败 | 已恢复的数据不受影响。手动补：`sudo bash install/restore_system.sh --apply --backup "$B"`；成功后再继续 3–6/6。 |
| 1/6 网络下载失败 / 核心 App 缺失 | 修复网络后重跑 `--apply`；有备份时可 `--apply --source backup` 全从 NAS 装；需要重装已有项加 `--force-apps`。有效 App 默认跳过。 |
| 4/6 Docker daemon 未就绪 | 用户手动打开 Docker.app，接受条款/登录，等鲸鱼图标稳定；若日志显示前两步已完成，可重跑 `--apply --skip-apps --skip-data`（仍会做 0/6 检查并执行 3–6/6），或直接重跑 `--apply`（若卷尚未恢复）。 |
| 4/6 镜像 tag 缺失或卷预检失败 | 查 `$BACKUP/docker-images/mossdock-images.tar`、`IMAGES.txt`、`docker-volumes/` 是否完整；确认 Docker 数据卷未被已有容器占用。先只读验证：`bash install/restore_docker_volumes.sh --dry-run "$BACKUP"`。修复后重跑；若前三步已完成，用 `--apply --skip-apps --skip-data`。 |
| 日志显示 4/6 已完成，5/6 或 6/6 失败 | 不要整跑（会触发卷重建/拒绝）。用 `bash install/deploy_new_mac.sh --apply --skip-apps --skip-data --skip-docker` 只补 bootstrap + 部署 + 巡检，或直接 `NO_BUILD=1 bash scripts/deploy.sh`、`bash scripts/healthcheck.sh`。 |
| 仅某个服务不健康 | 看 healthcheck 输出与容器日志；修复后用 `NO_BUILD=1 bash scripts/deploy.sh --only <TARGET>` 重起单个目标，再巡检。 |
| 最终 `FAIL=0` 但退出码 1 | 是 `SOFT_WARN=1`：日志里找 `WARN`、`✗` 或 `App 安装步骤`/`deploy.sh 退出码`。修复软失败后重跑相应阶段；若服务和数据均已正常，可跳过已完成步骤补跑巡检，但需记录未解决的软失败。 |
| 成功后想重启服务 | 直接 `bash scripts/deploy.sh` 或 `NO_BUILD=1 bash scripts/deploy.sh`；不要重跑 `deploy_new_mac.sh`。 |

`--skip-apps`/`--skip-data`/`--skip-system`/`--skip-docker` 仅是恢复步骤开关，不代表系统已完整；跳过项仍缺失时应先补齐。没有任何一键参数能自动处理 Keychain、TCC 或第三方账号登录。

## 6. 验证

一键脚本内部已运行第 6/6 巡检；结束后再人工核：

```bash
cd ~/mossdock-homelab
LOG="$(ls -t ~/Library/Logs/mossdock-deploy-*.log | head -1)"
echo "$LOG"
tail -n 80 "$LOG"

bash scripts/healthcheck.sh
python3 scripts/render.py --check
docker ps --format 'table {{.Names}}\t{{.Status}}'
```

成功标准：wrapper 退出码 0 且最后有「部署完成」；`healthcheck.sh` 无 `FAIL`；`render.py --check` 无漂移；核心 6 个 App 存在；需要用户交互的日志/权限按第 7 节处理。数据和服务的实际可访问性仍以 healthcheck 与页面/接口为准。

## 7. 仍必须人工的部分

- **Keychain**：脚本不恢复 `~/Library/Keychains`；依赖旧钥匙串的浏览器 cookie/密码可能失效，需要重新登录。
- **macOS TCC 权限**：辅助功能、屏幕录制、全盘访问、UU 远控「允许被协助」等只能本机弹窗授权。
- **账号与登录**：Apple 账号、App Store 购买/订阅、OAuth、2FA、部分第三方 App 首次登录；若浏览器/App 状态恢复后仍要求登录，按正常人工登录处理。
- **Docker Desktop**：首次启动如需接受条款/登录，只能用户完成；之后重跑。
- **旧 `Docker.raw`**：不迁移，Docker VM 由新机重建，数据靠镜像 tar + 10 卷恢复。
- **系统级 daemon / helper / 驱动**：从 2026-12-31 起纳入 `system/` 备份，经 `sudo bash install/restore_system.sh --apply` 恢复（本机 `/Library/LaunchDaemons` 6 项：Docker socket、iSecSP、CleanMyMac、UURemote、Tailscale、macFUSE，**备份到 5 项**——缺 700 权限的 Tailscale plist；`/Library/LaunchAgents` 2 项；本机 `/Library/PrivilegedHelperTools` 3 项，**备份到 2 项**——缺 root-only 的 `com.docker.socket`；以及 `/usr/local`、`/Library/Filesystems/macfuse.fs`、`/Library/Extensions`、`/Library/Tailscale`（空目录）、`/Library/Google`、`/opt`、`hosts`）。Tailscale 的 LaunchDaemon 缺失时用 `tailscaled install-system-daemon` 重建；Docker helper 缺失时 Docker Desktop 首次启动会以管理员授权重建（“Docker Desktop requires privileged access…”）。仍需人工：重启/重新登录加载 launchd、TCC 授权、Tailscale 登录；不再需要手动装 iSecSP pkg。
- 系统自带 Safari 与 Utilities 不在 `apps.tsv`，无需也不能从备份清单安装。

## 8. 备份目录与 2026-12-24 补充

最新备份（2026-12-31 刷新）：`/Volumes/NAS/Backups/civilization-20261231-002018`；上一份（12-27，保留）：`/Volumes/NAS/Backups/civilization-20261227-204804`；更早的 12-26、12-23 备份保留。

- **2026-12-31 刷新（62G / MANIFEST 68 项：home 24G、Library 23G、Applications 10G、docker-volumes 3.1G、docker-images 1.4G、system 268M）**：在 12-27 基础上新增 `system/`（`/Library/LaunchDaemons`、`LaunchAgents`、`PrivilegedHelperTools`、`/usr/local`、macFUSE、Extensions、Tailscale 支持目录、Google、hosts 等，**备份到 5 Daemons/2 Agents/2 helpers**；root-only 的 Tailscale plist 与 `com.docker.socket` 不进备份），并再次同步最新 `.dsh`/`.codex`/`.mnemon`/Library；`restore_system.sh` 接管需 `sudo` 的系统级恢复。
- **2026-12-27 刷新（历史）**：再次全量同步到当前（`.dsh` 模型/provider/插件/记忆、`.codex` 配置/记忆/插件、整份 home + Library）。`deploy_new_mac.sh` 不带 `--backup` 时默认取最新目录。
- **2026-12-26 刷新（历史）**：在 12-23 备份的 APFS 克隆上增量同步到当时状态；`docker-volumes/` 为 10 个 tar（新增 `mossdock-edge_relay-data`），`docker-images/` 为 21 个 tag（新增 `node:24-alpine`），并含 relay 的 `node_modules`。

- 12-23 原有：`home/`、`Library/`、`docker-volumes/`（9 个卷 tar + `VOLUMES.txt`）、`MANIFEST.txt`、`README.txt`、`WARNINGS.txt`。
- **12-24 补入**：`Applications/`（25 个目录项：22 个 `.app`、`Utilities`、2 个隐藏项；用户可见 23 项）与 `docker-images/`（`mossdock-images.tar` 约 1.3G + `IMAGES.txt` 20 个 tag）。这两项的说明已在 12-24 追加到 `README.txt`/`MANIFEST.txt`，以目录实况与脚本为准。
- `Applications/` 是整份旧机 App 备份，但 `install/apps.tsv` 只覆盖其中 21 个可迁项，不含 Safari 与 Utilities。
- 备份含未脱敏登录态/密钥：只留 NAS，不能进 Git；rescue 目录同理留在本机并收紧权限。

## 9. 手动回退（逐项恢复，不用 `deploy_new_mac.sh`）

一键脚本不可用或只恢复了部分时，可按下面流程逐段执行。更细的数据路径、大小与手工 `rsync` 命令保留在 [RESTORE_MATRIX.md](RESTORE_MATRIX.md) 与 [BACKUP.md](BACKUP.md)。

### 9.1 取仓库与安装规则

```bash
git clone https://github.com/wzs2004/mossdock-homelab.git ~/mossdock-homelab
cd ~/mossdock-homelab
bash install/bootstrap.sh
python3 scripts/render.py --check
```

`bootstrap.sh` 负责依赖检查、缺少 `site.local.json` 时生成本机占位/随机 play secret、渲染、安装 `~/.dsh` 全局协议/画像与 skills 软链。它不恢复数据，也不填业务密钥；其末尾 NEXT 提示是旧手动流程。

### 9.2 还原本机配置模板（可选）

[docs/CONFIG_BACKUP.md](CONFIG_BACKUP.md) + `machine/` 是脱敏的 DSH/Codex/CC Switch/Claude/shell/LaunchAgents 结构，不含密钥：

```bash
bash install/restore_machine_config.sh --dry-run
bash install/restore_machine_config.sh --apply
```

### 9.3 手动装 App

有备份时可直接调用底层安装器（默认 dry-run，需 `--apply`）：

```bash
B=/Volumes/NAS/Backups/civilization-20261231-002018
bash install/install_apps.sh --dry-run --backup "$B" --source backup
bash install/install_apps.sh --apply   --backup "$B" --source backup
```

也可按 [MACHINE_INVENTORY.md](MACHINE_INVENTORY.md) 的 App 清单手工安装。Safari/Utilities 是系统自带，不需安装；`--source online` 只处理 5 个 online 项，不能替代备份。

### 9.4 恢复数据与 Docker 卷

```bash
B=/Volumes/NAS/Backups/civilization-20261231-002018

bash install/restore_civilization.sh --backup "$B"          # 默认 dry-run
bash install/restore_civilization.sh --backup "$B" --apply # 写入，先自动备份被覆盖文件
sudo bash install/restore_system.sh --apply --backup "$B"   # 系统级自装件（需要管理员密码）

# Docker Desktop 已启动且本地还没有同名目标卷时：
bash install/restore_docker_volumes.sh --dry-run "$B"       # 校验 tar / 卷冲突
bash install/restore_docker_volumes.sh --force "$B"         # 被容器附着的卷会拒绝
```

镜像 tar 用 `docker load -i "$B/docker-images/mossdock-images.tar"` 加载；`IMAGES.txt` 可逐行 `docker image inspect` 核对。更传统的手工 `rsync` 数据恢复见 RESTORE_MATRIX，注意不要直接 `--delete` 覆盖新机，且先退出 Zotero/Codex/Chrome/DSH。Docker 镜像/卷也可由无备份时自行构建镜像（去掉 `NO_BUILD=1`），但命名卷数据仍需备份。

### 9.5 密钥与配置

- 使用备份时，`restore_civilization.sh --apply` 自动补回 13 个已知仓库密钥/配置文件（见 2/6）；若备份缺文件则跳过，需按 [SECRETS.md](SECRETS.md) 手填。
- 不恢复备份时，至少复制各 `stacks/*/.env.example` 为 `.env` 并填 `ABS_API_TOKEN`、`META_TOKEN`、`LR_BRIDGE_KEY`、`DB_PASSWORD`、Cloudflare tunnel 凭证等（完整清单见 SECRETS）。不把真实密钥提交 Git。

### 9.6 渲染 + 启动

```bash
python3 scripts/render.py
bash scripts/deploy.sh            # 没加载备份镜像时会构建本地镜像，首次需几分钟
# 已加载备份镜像时： NO_BUILD=1 bash scripts/deploy.sh
bash scripts/healthcheck.sh
```

`deploy.sh` 要求 NAS 已挂到 `site.json` 的 `nas_root`；compose 的 `create_host_path: false` 会拒绝空挂载目录。

### 9.7 对外访问

- **有公网 IPv6**：把 `books6/photos6/dav6` 的 AAAA 指到本机，运行 `stacks/edge/ipv6/install-edge-agents.sh` 安装 DDNS / 证书 / relay（旧机已有对应 LaunchAgent）。
- **没有 IPv6**：只用 Cloudflare Tunnel；填（或恢复）`stacks/edge/cloudflared/tunnel-credentials.json` 后启动 tunnel：

```bash
docker compose -f stacks/edge/compose.yaml up -d tunnel
```

### 9.8 Chrome 扩展

```bash
python3 scripts/package_extensions.py
```

在 `chrome://extensions` 开发者模式加载 `extensions/*`，或运行旧的 `install/install-macos.command`；商店审核/加载限制见 README。

## 10. 已知脚本注释/帮助的剩余注意点（写文档时以代码为准）

- `deploy_new_mac.sh --help` 已改为说明 6 个阶段，并写明 dry-run 只打印计划、硬检查只在 `--apply`；`install_apps.sh` 的 quarantine 说明也已与实现一致。
- `bootstrap.sh` 尾部仍打印手动 NEXT 三步；在一键脚本内这三步已由后续阶段接续，手动模式才需要照做。
- `scripts/deploy.sh` 头部的 usage 只列了部分 `--only` 目标；代码实际还接受 `transcription`、`remux`、`pansou`、`study-api`（见第 4 节）。
- 备份的 `README.txt` 原为 12-23 版本，12-24 已追加说明补入的 `Applications/` 与 `docker-images/`；旧 README 的恢复说明不能代表当前一键流程。
