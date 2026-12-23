# AI_START_HERE — 换新 Mac 的第一份交接书

> 生成：2026-12-23。旧机：用户 a997 的 Mac（本仓库 = 唯一事实来源）。
> **新 Mac 上把这句话给 AI：**

```
git clone https://github.com/wzs2004/mossdock-homelab.git ~/mossdock-homelab
```

> 「读 ~/mossdock-homelab/AI_START_HERE.md，然后照它部署这台电脑。」

---

## 一句话结论

**GitHub 能带走的：大脑** —— 脚本、配置模板、规则、技能、AI 聊天史总结、工作流目录。
**GitHub 带不走的：身体** —— 照片/书/视频/Zotero/聊天原文（几百 GB）、密钥、登录态、macOS 授权。
后两者怎么迁，看 [docs/RESTORE_MATRIX.md](docs/RESTORE_MATRIX.md)。**不可能一键全好，但 80% 的配置工作可以。**

## 0. 先做这三步

1. `git clone https://github.com/wzs2004/mossdock-homelab.git ~/mossdock-homelab`
2. 读本文件 → [docs/MACHINE_INVENTORY.md](docs/MACHINE_INVENTORY.md)（旧机有什么）
3. 读 [docs/RESTORE_MATRIX.md](docs/RESTORE_MATRIX.md)（哪些在仓库、哪些在 NAS、哪些只能手填）

## 1. 自动恢复「文本与规则」（约 5 分钟）

```bash
cd ~/mossdock-homelab
bash install/bootstrap.sh           # 依赖检查 + 本机密钥占位 + 渲染 + 安装 AI 全局协议/技能
python3 scripts/render.py --check
```

`bootstrap.sh` 会把 `agent/AGENTS.md` → `~/.dsh/AGENTS.md`，`agent/USER-PROFILE.md` →
`~/.dsh/USER-PROFILE.md`，并把全部 skills 软链到 `~/.agents/skills/`。
AI 每次开工读 `~/.dsh/AGENTS.md` + `~/.dsh/USER-PROFILE.md`，再按
[docs/WORKFLOW_CATALOG.md](docs/WORKFLOW_CATALOG.md) 找对应 skill。

## 2. 还原本机配置（来自旧机）

[docs/CONFIG_BACKUP.md](docs/CONFIG_BACKUP.md) + `machine/` 目录：
DSH 配置、CC Switch、Codex、Claude、shell、LaunchAgents、软件清单……
所有**密钥已打码**，只有结构；恢复前先 `--dry-run`。

```bash
bash install/restore_machine_config.sh --dry-run   # 先看会改什么
bash install/restore_machine_config.sh --apply     # 确认后执行
```

## 3. 恢复数据（要 NAS）

数据不在 GitHub，在 **`/Volumes/NAS`**（旧机外置盘，2.7T，已用 230G）与
`/Volumes/NAS/Backups/civilization-20261223-214731`（2026-12-23 全量备份）。
逐项路径、大小、恢复命令见 [docs/RESTORE_MATRIX.md](docs/RESTORE_MATRIX.md)。
原样保留：`~` 除 Library 外的整份家目录（含 `.dsh`、`.codex`、`.cc-switch`、`Zotero` 4.4G、
`Documents` 5G、所有点开头目录）+ 整份 `~/Library`（Chrome/Codex 登录态、Keychains 等）+
9 个 Docker 卷 tar，在备份的 `home/`、`Library/`、`docker-volumes/` 下（**`Docker.raw` 未拷**）。
NAS 上另有 Audiobookshelf（75G）/ Immich（16G）。

## 4. 必须手动的（AI 办不了 / 别让它办）

- **密钥和登录**：填 `.env`（[docs/SECRETS.md](docs/SECRETS.md)）、OAuth、ChatGPT/DeepSeek/CC Switch 账号、
  Zotero 同步、Chrome 账号、iCloud、115、UU 远控验证码。
- **macOS 授权**：辅助功能、屏幕录制、全盘访问、UU 的「允许被协助」。
- **软件**：Docker Desktop、DSH、ChatGPT、Zotero、MarginNote 5 等按
  [docs/MACHINE_INVENTORY.md](docs/MACHINE_INVENTORY.md) 的清单装（旧机没装 Homebrew）。
- **NAS**：先挂到相同路径 `/Volumes/NAS`，否则任何 stack 都不要启动（compose 故意 `create_host_path: false`）。

## 5. 换新 Mac 后先读什么

| 你要干嘛 | 读这个 |
|---|---|
| 旧机到底装了什么、东西在哪 | [docs/MACHINE_INVENTORY.md](docs/MACHINE_INVENTORY.md) |
| 哪些东西能迁、怎么迁 | [docs/RESTORE_MATRIX.md](docs/RESTORE_MATRIX.md) |
| 用户的工作方式、偏好、雷区 | [agent/USER-PROFILE.md](agent/USER-PROFILE.md) |
| 常见任务怎么做（skill / 流水线 / 脚本） | [docs/WORKFLOW_CATALOG.md](docs/WORKFLOW_CATALOG.md) |
| 旧机的配置怎么恢复 | [docs/CONFIG_BACKUP.md](docs/CONFIG_BACKUP.md) |
| AI 聊天史里挖出来的经验 | [docs/AI_HISTORY_DSH.md](docs/AI_HISTORY_DSH.md)、[docs/AI_HISTORY_DSH_PATTERNS.md](docs/AI_HISTORY_DSH_PATTERNS.md)、[docs/AI_HISTORY_CODEX.md](docs/AI_HISTORY_CODEX.md) |
| 服务怎么起 / 怎么换域名 / 密钥清单 | [docs/DEPLOY_NEW_MACHINE.md](docs/DEPLOY_NEW_MACHINE.md)、[docs/SECRETS.md](docs/SECRETS.md) |

## 6. 现实检查：GitHub 一次能不能全弄好？

**不能全部，能到「换个硬盘就能活」的程度。**

| 能 | 不能 |
|---|---|
| 自托管代码 + 渲染配置 + 安装脚本 | 媒体与数据库（NAS 约 96G，另 214G NAS 挂载）**不能** |
| DSH/Codex/CC Switch 等配置的结构模板 | `.env` 真密钥、OAuth、登录态、Keychain 密码 |
| 偏好、规则、15 个 skill、工作流目录 | 对话原文（只有总结进仓库；原文在 NAS 备份） |
| 机器盘点、恢复步骤、AI 历史总结 | macOS 权限、App Store 购买/订阅、Apple 账号 |
| `bootstrap.sh` 全自动 | Docker Desktop、Zotero、DSH 等 GUI 软件要手动装/登录 |

> GitHub 官方限额：单文件 100 MiB，仓库强烈建议 ≤5 GB，Release 单附件 <2 GiB
> （[large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)、
> [releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)）。
> 本机数据总量远超此限，因此「数据」走 NAS/外置盘，「配置与知识」走 GitHub。
