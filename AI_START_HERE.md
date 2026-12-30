# AI_START_HERE — 新 Mac 交接与一键部署入口

> 生成 2026-12-23；**更新 2026-12-31**（最后一次全量备份 `civilization-20261231-002018` 已含 `system/` 系统级自装件；`~/Library` 改回整份默认恢复（仍排除 Keychains/Caches/旧 Docker 容器），另备 `--whitelist-only`；12-30 的 `memory/` 记忆快照继续有效）。仓库是唯一事实来源。
> **新 Mac 上把这句话交给 AI**：「读 `~/mossdock-homelab/AI_START_HERE.md`，先按执行卡检查前提，再部署这台 Mac。」

## 0. 给 AI 的一页执行卡

> **2026-12-24 起支持一条命令自动部署**：前提是 **macOS 用户名 `a997`、Apple 芯片、NAS 已挂载、约 70–90 GiB 可用空间、有网络**。
> 自动范围：安装 21 个可迁 App、恢复家目录与整份 `~/Library`（排除 Keychains、Caches、旧 Docker 容器；含 DeepSeek Harness 的 `~/.dsh` 与 ChatGPT/Codex 的 `~/.codex` 整软件状态）、补回仓库的本地密钥/配置与 relay 依赖、恢复 Docker 镜像与全部数据卷（当前 10 个）、用 `sudo` 恢复系统级自装件（`/Library/LaunchDaemons`、`LaunchAgents`、`PrivilegedHelperTools`、`/usr/local`、macFUSE、Tailscale、hosts）、部署并巡检。
> **不能自动的只有**：Keychain、macOS TCC 权限、部分登录/OAuth/Apple 账号与订阅验证、Docker 首次启动时可能的人工条款确认/登录，以及系统级自装件恢复后需重启与 Tailscale 重新登录。

### 0.1 先核对（不满足时不要硬跑）

| 前提 | 检查 | 不满足时 |
|---|---|---|
| 用户名是 `a997` | `id -un` | **停下，问用户**。不要用别的用户名硬跑，也不要擅自改用户名；`--user` 只改校验值，不会改仓库/备份里的 `/Users/a997` 绝对路径 |
| Apple 芯片、原生 arm64 终端 | `uname -m` 应为 `arm64` | 若是 `x86_64` 且在 Rosetta 终端里，改用「终端」原生 arm64 窗口；不是 Apple 芯片则**停下问用户** |
| 命令行工具齐全 | `xcode-select -p`、`git --version`、`python3 --version` | 先运行 `xcode-select --install`，等安装完成后重跑 |
| NAS 已挂载 | `ls /Volumes/NAS/Backups/civilization-*` 有备份目录 | 请用户接上并挂载 NAS；不要用空目录硬起服务。备份路径不同可用 `--backup DIR` |
| 备份完整 | 最新备份含 `home/`、`Library/`、`Applications/`、`docker-images/`、`docker-volumes/`、`system/` | 缺 `home/` 或 `Library/` 会中止；缺 `Applications/` 只能在线装 5 个；缺 `system/` 时系统级自装件不会恢复（只警告） |
| 磁盘空间 | `df -h "$HOME"` 可用 ≥ 70 GiB（建议 70–90 GiB；备份本体 62 GB） | 先清理或换机；不要为绕过检查擅自关掉 |
| 仓库位置 | `~/mossdock-homelab` | 先 clone |

### 0.2 执行

```bash
git clone https://github.com/wzs2004/mossdock-homelab.git ~/mossdock-homelab
cd ~/mossdock-homelab

bash install/deploy_new_mac.sh --dry-run   # 只打印计划，不写文件、不调用子脚本
bash install/deploy_new_mac.sh --apply     # 真正部署；会先做 0/6 前置检查
```

- AI 应亲自运行 `--apply`，不要停在 dry-run 让用户手敲；若中途需要用户接受 Docker 条款/登录，再请用户手动完成。
- `--apply` 在 2/6 会用 `sudo` 请求管理员密码，恢复 `/Library` 与 `/usr/local` 里的系统级自装件；密码只交给系统 `sudo`，不写入日志。不想恢复可加 `--skip-system`（稍后仍可手动补）。
- **`--dry-run` 不做用户名/芯片/空间/备份检查**，所以 dry-run 成功不代表可以部署；硬检查只在 `--apply` 里。
- 失败先看终端与日志，再决定重跑；详见 [docs/DEPLOY_NEW_MACHINE.md](docs/DEPLOY_NEW_MACHINE.md) 的「失败与重跑」。日志：`~/Library/Logs/mossdock-deploy-YYYYMMDD-HHMMSS.log`（App 子日志 `~/Library/Logs/mossdock-deploy-install-*.log`）。
- **用户名不是 `a997` 或不是 Apple 芯片时，明确告诉用户不能硬跑，先问用户怎么处理。**

- **记忆文本快照**：仓库 [memory/](memory/README.md) 有 2026-12-30 导出的 Mnemon Runtime+Documents 与 DS Bot 记忆（204 个文本文件，无密钥、无会话原文）。新机只导入记忆：`bash install/restore_memory.sh --dry-run` → `--apply`（建议 DSH 首次启动前；已有记忆先 rescue）；细节见 [docs/MEMORY_SYSTEM.md](docs/MEMORY_SYSTEM.md)。完整一键部署本来就从 NAS 备份带 `.mnemon` 与 `.dsh`，此快照是更轻的可读版本。

### 0.3 完成标准与日志

```bash
ls -t ~/Library/Logs/mossdock-deploy-*.log | head -1
bash scripts/healthcheck.sh
python3 scripts/render.py --check
```

脚本最后输出「部署完成」并以退出码 0 结束，才表示全部通过（`FAIL=0` 且没有软失败）；退出码非 0 表示有未通过项，先看日志。

## 1. 一条命令实际做了什么

| 阶段 | 动作 | 实际脚本 |
|---|---|---|
| 0/6 | 检查用户名 `a997`、`arm64`、Xcode 命令行工具/git/python3、备份 `Library/`、可用空间 ≥ 70 GiB、App 目标目录可写 | [install/deploy_new_mac.sh](install/deploy_new_mac.sh) |
| 1/6 | 安装 21 个 App：5 个在线优先并在失败时回退备份，16 个从备份拷贝；检查 6 个核心 App（Docker、Clash Verge、Zotero、MarginNote 5、Chrome、ChatGPT） | [install/install_apps.sh](install/install_apps.sh) + [install/apps.tsv](install/apps.tsv) |
| 2/6 | 从 NAS 备份恢复家目录、整份 `~/Library`（排除 Keychains/Caches/旧 Docker 容器）、13 个仓库密钥/配置文件与 relay `node_modules`；再用 `sudo` 恢复 `system/` 系统级自装件；被覆盖的原文件进 rescue 备份 | [install/restore_civilization.sh](install/restore_civilization.sh) + [restore_system.sh](install/restore_system.sh) |
| 3/6 | 生成/渲染配置，安装 `~/.dsh` 全局协议、用户画像与 skills 软链 | [install/bootstrap.sh](install/bootstrap.sh) |
| 4/6 | 启动 Docker，加载备份镜像 tar（当前 21 个 tag）并恢复全部数据卷（当前 10 个） | [install/restore_docker_volumes.sh](install/restore_docker_volumes.sh) |
| 5/6 | `NO_BUILD=1` 启动全部服务；不重新构建本地镜像 | [scripts/deploy.sh](scripts/deploy.sh) |
| 6/6 | 最多 6 次巡检（间隔 5 秒），统计失败项 | [scripts/healthcheck.sh](scripts/healthcheck.sh) |

**最新全量备份（2026-12-31 刷新，62G / MANIFEST 68 项：home 24G、Library 23G、Applications 10G、docker-volumes 3.1G、docker-images 1.4G、system 268M）**：`/Volumes/NAS/Backups/civilization-20261231-002018`，含 `home/`（`.dsh` 模型/供应商/插件/会话、`.codex`、`.mnemon`、`.openviking`、`.hindsight`、`go/` 等）、整份 `Library/`（不拷 `Docker.raw`）、`Applications/`、`docker-images/`（21 个 tag）、`docker-volumes/`（10 个 tar，含 relay 的 `mossdock-edge_relay-data`）、`system/`（LaunchDaemons/LaunchAgents/PrivilegedHelperTools/`/usr/local`/macFUSE/Tailscale 支持目录/hosts）。旧备份 `/Volumes/NAS/Backups/civilization-20261227-204804`、`20261226-220253`、`20261223-214731` 保留。备份不进 Git，里面有明文登录态和密钥。

**记忆快照（2026-12-30 09:30 导出）**：仓库 [memory/](memory/README.md) 有 Mnemon Runtime+Documents 与 DS Bot 记忆共 204 个文本文件（约 1.8 MB、无密钥无会话原文）；NAS 另存原始副本 `/Volumes/NAS/Backups/memory-20261230-093144/`（`mnemon/`、`dsbot-memory/`、`openviking/`、`hindsight/`，未脱敏）。

完整参数、逐步行为、失败重跑与手动回退见 [docs/DEPLOY_NEW_MACHINE.md](docs/DEPLOY_NEW_MACHINE.md)。

## 2. 仍然需要人工的边界

- **Keychain**：不自动覆盖。备份含登录钥匙串，但恢复脚本明确跳过 `~/Library/Keychains`（覆盖可能与系统登录密钥锁死）；依赖旧钥匙串的浏览器 cookie/密码可能需重新登录。
- **macOS 授权（TCC）**：辅助功能、屏幕录制、全盘访问、UU 的「允许被协助」等必须在本机弹窗点。
- **账号与登录**：Apple 账号 / App Store 购买与订阅、OAuth、双重验证、部分第三方 App 的首次登录；Docker Desktop 首次启动可能要求接受条款/登录，脚本会等待 90 秒后停下，处理完再重跑即可。
- **系统级自装件（需管理员密码）**：2/6 用 `sudo bash install/restore_system.sh --apply --backup "$B"` 从 `$B/system/` 恢复 `/Library/LaunchDaemons`（备份到 5 项）、`/Library/LaunchAgents`（2 项）、`/Library/PrivilegedHelperTools`（备份到 2 项）、`/Library/Application Support/{iSecSP,CodexComputerUseAuthorizationPlugin}`、`/Library/Filesystems/macfuse.fs`、`/Library/Extensions`、`/Library/Tailscale`、`/Library/Google`、`/usr/local`、`/opt`，并只补 `/etc/hosts` 缺失行。Tailscale 的 LaunchDaemon plist 权限 700 不进备份，如缺失会由同一版本 `tailscaled install-system-daemon` 重建。Docker 的 `com.docker.socket` helper 权限 `-rwx--x--x` root-only 也没进备份，Docker Desktop 首次启动会以管理员授权重建 helper（日志文案 “Docker Desktop requires privileged access to apply configuration”）。恢复后需重启/重新登录让 launchd 加载；UURemote/CleanMyMac/macFUSE/iSecSP 的 TCC 授权仍要在新机点允许，Tailscale 需重新登录。
- 系统自带的 Safari/Utilities 不在 `apps.tsv`（无需安装，也不在 21 个可迁 App 内）。
- Docker 的旧 VM 磁盘 `Docker.raw` 不迁移；数据由镜像 tar + 数据卷备份恢复（以备份实际卷数为准）。

## 3. 手动回退（一键不可用或需要逐项恢复时）

以下旧的手动路径仍可用；细节、路径与大小以 [docs/RESTORE_MATRIX.md](docs/RESTORE_MATRIX.md) 为准。

1. **取仓库与规则**（约 5 分钟）

   ```bash
   git clone https://github.com/wzs2004/mossdock-homelab.git ~/mossdock-homelab
   cd ~/mossdock-homelab
   bash install/bootstrap.sh           # 缺 site.local.json 会生成随机占位并渲染
   python3 scripts/render.py --check
   ```

   `bootstrap.sh` 把 `agent/AGENTS.md` → `~/.dsh/AGENTS.md`、`agent/USER-PROFILE.md` → `~/.dsh/USER-PROFILE.md`，并把 15 个 skills 软链到 `~/.agents/skills/`。手动模式下它末尾打印的「下一步」仍有效：还需自己填密钥与恢复数据；一键脚本里这些由 2/6、4/6、5/6 继续完成。

2. **可选：还原本机配置模板**（脱敏，不含密钥）

   [docs/CONFIG_BACKUP.md](docs/CONFIG_BACKUP.md) + `machine/` 目录保存了 DSH、CC Switch、Codex、Claude、shell、LaunchAgents、软件清单的结构：

   ```bash
   bash install/restore_machine_config.sh --dry-run
   bash install/restore_machine_config.sh --apply
   ```

3. **恢复数据（要 NAS，挂载路径 `/Volumes/NAS`）**

   数据不在 GitHub。最新全量备份在 `/Volumes/NAS/Backups/civilization-20261231-002018`：`home/`（含 `.dsh`、`.codex`、`.cc-switch`、Zotero 4.4G、Documents 5G 等点开头目录）、`Library/`（整份 `~/Library`，但未拷 `Docker.raw`；Keychains 在备份里但不自动覆盖）、`Applications/`、`docker-images/`、`docker-volumes/`（10 个卷 tar，含 `relay-data`）与 `system/`（系统级自装件）；旧备份 `20261227-204804`、`20261226-220253`、`20261223-214731` 仍保留。NAS 上另有 Audiobookshelf（75G）、Immich（16G）与 `/Volumes/NAS/WebDAV/zotero`（121G）。

   ```bash
   B=/Volumes/NAS/Backups/civilization-20261231-002018
   bash install/restore_civilization.sh --backup "$B"           # 默认 dry-run
   bash install/restore_civilization.sh --backup "$B" --apply
   sudo bash install/restore_system.sh --apply --backup "$B"   # 系统级自装件（需管理员密码）
   bash install/restore_docker_volumes.sh --dry-run "$B"        # 校验 tar 与卷冲突
   bash install/restore_docker_volumes.sh --force "$B"          # 目标卷被容器占用会拒绝
   ```

   也可以按 [docs/RESTORE_MATRIX.md](docs/RESTORE_MATRIX.md) 里的逐项 `rsync` 手工恢复；先退出 Zotero/Codex/Chrome/DSH，确认新机同名数据已备份，勿直接 `--delete`。恢复后收紧密钥文件权限。

   - 只导入记忆文本快照（Mnemon + DS Bot）：`bash install/restore_memory.sh --dry-run` → `--apply`，详见 [docs/MEMORY_SYSTEM.md](docs/MEMORY_SYSTEM.md)。

4. **手动装 App 与起服务**

   ```bash
   bash install/install_apps.sh --apply --backup "$B"   # 21 个可迁 App；已有有效 App 默认跳过
   NO_BUILD=1 bash scripts/deploy.sh
   bash scripts/healthcheck.sh
   ```

   没有 NAS 时不能完成完整交接；`install_apps.sh --source online` 只能在线安装 5 个 online 项，不能替代备份。NAS 未挂回 `/Volumes/NAS` 前不要运行 `deploy.sh`（compose 故意 `create_host_path: false`）。

5. **配置与密钥**：一键路径由 `restore_civilization.sh` 从备份补回 13 个已知密钥/配置文件；手动路径可先填 `stacks/*/.env`，清单见 [docs/SECRETS.md](docs/SECRETS.md)，隧道凭证与 IPv6 配置见 [docs/BACKUP.md](docs/BACKUP.md) 与 [docs/DEPLOY_NEW_MACHINE.md](docs/DEPLOY_NEW_MACHINE.md)。

6. **对外访问与扩展**：有公网 IPv6 时按旧流程安装 IPv6 边缘代理；没有 IPv6 时只用 Cloudflare Tunnel；Chrome 扩展在 `chrome://extensions` 开发者模式加载或运行安装脚本。完整命令见 [docs/DEPLOY_NEW_MACHINE.md](docs/DEPLOY_NEW_MACHINE.md) 的「手动回退」。

## 4. 先读什么

| 需求 | 文档 |
|---|---|
| 一键部署前提、步骤、失败重跑、验证 | [docs/DEPLOY_NEW_MACHINE.md](docs/DEPLOY_NEW_MACHINE.md) |
| 旧机装了什么、东西在哪 | [docs/MACHINE_INVENTORY.md](docs/MACHINE_INVENTORY.md) |
| 哪些能迁、备份目录与手动矩阵 | [docs/RESTORE_MATRIX.md](docs/RESTORE_MATRIX.md) |
| 用户工作方式、偏好与雷区 | [agent/USER-PROFILE.md](agent/USER-PROFILE.md) |
| 记忆系统、文本快照与新机导入 | [docs/MEMORY_SYSTEM.md](docs/MEMORY_SYSTEM.md)、[memory/README.md](memory/README.md) |
| 常见任务怎么做（skill / 自动化 / 脚本） | [docs/WORKFLOW_CATALOG.md](docs/WORKFLOW_CATALOG.md) |
| 脱敏的本机配置模板 | [docs/CONFIG_BACKUP.md](docs/CONFIG_BACKUP.md) |
| AI 聊天史里挖出的经验 | [docs/AI_HISTORY_DSH.md](docs/AI_HISTORY_DSH.md)、[docs/AI_HISTORY_DSH_PATTERNS.md](docs/AI_HISTORY_DSH_PATTERNS.md)、[docs/AI_HISTORY_CODEX.md](docs/AI_HISTORY_CODEX.md) |
| 密钥清单与备份原理 | [docs/SECRETS.md](docs/SECRETS.md)、[docs/BACKUP.md](docs/BACKUP.md) |

## 5. GitHub 一次能不能全好？

**2026-12-24 起：新 Mac 上一条 `--apply` 命令能完成自动迁移的大部分；2026-12-31 已补齐整份 Library 与系统级自装件，剩余边界明确且有限。**

| GitHub + 一键脚本能自动完成 | 不能自动、必须人工 |
|---|---|
| clone 代码、规则、skills、配置模板与工作流目录 | Keychain（脚本明确不覆盖） |
| 21 个可迁 App 的安装（需要 NAS 备份或对应在线源） | macOS TCC 权限（辅助功能/屏幕录制/全盘访问/UU 等） |
| `home/`、整份 `Library/`（排除 Keychain/Caches/旧 Docker 容器）与 13 个仓库密钥文件 | Apple 账号、App Store 购买/订阅、OAuth/2FA 与部分 App 首次登录 |
| Docker 镜像 tar（21 个 tag）与全部数据卷（10 个） | 首次启动 Docker Desktop 的条款确认/登录（若弹出） |
| bootstrap/render、`NO_BUILD=1` 部署与 healthcheck | 系统级自装件已通过 `sudo` 自动恢复（LaunchDaemons/Agents/helper/usr/local/macFUSE/Tailscale）；仍需重启、TCC 授权与 Tailscale 登录 |
| 记忆文本快照（Mnemon + DS Bot，`memory/`，可单独导入） | 完整聊天原文、OpenViking 遗留队列、Hindsight 云端页面（在 NAS；不进 Git） |
| 旧 `Docker.raw` 不迁移，改由镜像+卷恢复 | — |

> GitHub 官方限额：单文件 100 MiB、仓库强烈建议 ≤5 GB、Release 单附件 <2 GiB（[large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)、[releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)）。大数据、原始聊天记录与登录态不进 GitHub，放在 NAS/外置盘备份；12-24 补入的 `Applications/`、`docker-images/` 已回写备份的 `README.txt`/`MANIFEST.txt`（旧正文保留并追加更新段），以目录实况与本文为准。
