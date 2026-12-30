# 记忆系统 — 有哪些、在哪、怎么带到新电脑

> 更新 2026-12-30。当前机：Mnemon 0.5.72（DSH 插件 `dsh-mnemon`）+ DS Bot 记忆。  
> 一句话：**原始文件在 NAS 和 `~/.dsh`，可读文本快照在仓库 `memory/`；新机跑 `install/restore_memory.sh` 就能导入快照，完整全量部署本来也会带记忆。**

## 1. 四类存放点（2026-12-30 实际）

| 组件 | 本机路径 | 本机实况 | 是否入 Git |
|---|---|---|---:|
| **Mnemon Runtime** | `~/.mnemon/runtime/` | `MEMORY.md`、`USER.md`、`memories.json`（27 条）；3 文件 12,741 B | ✅ `memory/mnemon/runtime/` |
| **Mnemon Documents** | `~/.mnemon/documents/` | `index.json` + `active/` 104 篇 `.md`（archived 空）；105 文件 825,918 B | ✅ `memory/mnemon/documents/` |
| **DS Bot 记忆** | `~/.dsh/bot/memory/` | `team/`、`bots/`、`groups/`、`snapshots/`、`summaries/`、`journal.jsonl`、`reviewed.json` 等；96 文件 423,975 B | ✅ `memory/dsbot/` |
| **Mnemon Native memory spaces** | `~/.mnemon/data/`、`~/.mnemon/state/` | **本机目前没有**（`mnemon_memory_bodies` 0 个 space，provider=mnemon-native） | ✅ 有的话随 runtime+documents 一起导 |
| **OpenViking（遗留）** | `~/.openviking/` | 旧 provider 的 `pending/` 10,462 个 JSON（22 MB；du 51 M）+ `hook-state/`；最后改 12-22，当前未启用 | ❌ 只进 NAS |
| **Hindsight（历史）** | `~/.hindsight/` | 只有 `coding-agents-logs/` 3 个日志（0.5 MB，最后 12-12）；**无本地页面库、无配置**；云端服务不可作为本地导入源 | ❌ 只进 NAS |

另有（不属于记忆内容，但一直在全量备份里）：`~/.dsh/bot/secrets.json`、`ledger/`、`chat-index.sqlite`、`sessions/`、`~/.dsh/profiles/desktop/`（模型/profile/插件配置）与 `~/.codex` 的配置/会话。它们是 **DSH / ChatGPT 整软件状态**的一部分，随 `civilization-*` 全量备份与 `install/restore_civilization.sh` 恢复；**不进公开的 `memory/` 快照**。见 [RESTORE_MATRIX.md](RESTORE_MATRIX.md) 与 [DEPLOY_NEW_MACHINE.md](DEPLOY_NEW_MACHINE.md)。

## 2. 仓库里的可读快照 `memory/`

2026-12-30 09:30:14 导出（206 个文件约 1.8 MB，其中 204 个记忆文件 + manifest + README；纯文本、无密钥、无聊天记录）：

```
memory/
  README.md
  manifest.json          # 导出时间、文件数、字节数、每个组件的 treeSha256
  mnemon/runtime/        # MEMORY.md / USER.md / memories.json（27 条）
  mnemon/documents/      # index.json + active/*.md（104 篇）
  dsbot/                 # DS Bot 记忆（team・bots・groups・snapshots…）
```

- 快照是**普通文本**，可用 `grep`、直接读；这是让 AI 在新电脑"记得"的最小集。
- 快照不含：会话原文、`secrets.json`、OpenViking 的 10,462 条 pending、Hindsight 日志。这些仍完整保留在 NAS：最新全量备份 `/Volumes/NAS/Backups/civilization-20261227-204804/home/.dsh`、`.../home/.openviking`、`.../home/.mnemon`、`.../home/.hindsight`；以及 12-30 的原始记忆副本 `/Volumes/NAS/Backups/memory-20261230-093144/`（`mnemon/`、`dsbot-memory/`、`openviking/`、`hindsight/`，未脱敏，勿入 Git）。
- 仓库是 **公开**的：`memory/` 里是工作偏好/团队规则文本，已扫描无密钥（仅有一个 Zotero 扩展 ID 的 benign email）。若不想让这些文本公开，可把仓库改私有或只留 NAS。

## 3. 在新电脑导入

```bash
git clone https://github.com/wzs2004/mossdock-homelab.git ~/mossdock-homelab
cd ~/mossdock-homelab
bash install/restore_memory.sh --dry-run     # 只显示将写哪些文件
bash install/restore_memory.sh --apply       # 写入；已存在的记忆先存 rescue
```

写入目标（默认 `$HOME`）：

| 快照 | 新机目标 | 数量 |
|---|---|---:|
| `memory/mnemon/runtime` | `~/.mnemon/runtime/` | 3 文件 |
| `memory/mnemon/documents` | `~/.mnemon/documents/` | 105 文件 |
| `memory/dsbot` | `~/.dsh/bot/memory/` | 96 文件 |

- **建议在 DSH 首次启动前导入**；如果 DSH 正在运行，先退出 DSH 再 `--apply`，重开生效。
- `--apply` 会把目标里已有的同名记忆文件先搬到 `~/Library/Application Support/mossdock-deploy-backups/memory-restore-<时间>/`，再覆盖（rescue，不丢原件）。脚本把目标目录权限收成 `700` 子目录 / `600` 文件。
- 可加 `--home DIR` / `--snapshot DIR`（隔离测试用）；默认只允许绝对路径的 home。
- 这个脚本只负责**记忆**。完整的「一条命令新 Mac」是 `bash install/deploy_new_mac.sh --apply`：它恢复 NAS 全量备份，已含 `.mnemon`、`.openviking`、`.hindsight`、`.dsh/bot/memory`；全量恢复完若还想把仓库里 12-30 版的文本记忆更新上去，再跑一次 `restore_memory.sh --apply`。
- **边界**：Keychain、TCC、OAuth 登录仍手办（见 [AI_START_HERE.md](../AI_START_HERE.md)）；要 `~/.dsh`/`~/.codex` 配置文本里 `/Users/a997` 路径 100% 原样，新机用户名也得是 `a997`。这是整软件状态，不是记忆脚本能改变的。
- 未启用 Mnemon 官方 Git 同步（本机没有 `~/.mnemon/state/`、`~/.mnemon/data/`；插件自带 `存储 → Git 同步` 需另开）。`memory/` 是独立静态快照，不依赖插件端点。

## 4. 以后刷新快照

```bash
cd ~/mossdock-homelab
bash scripts/export_memory_snapshot.sh          # 读 ~/.mnemon/{runtime,documents} + ~/.dsh/bot/memory，重写 memory/
git status --short memory/ && git diff --stat -- memory/
```

- 导出脚本支持 `MNEMON_HOME`、`DSH_BOT_MEMORY` 环境变量和第一个参数 `DEST`（默认 `memory/`）。
- 它用 `rsync -a --delete` 更新 `memory/{mnemon,dsbot}`、重写 `manifest.json`。看到大量文件改删先确认这是本机真实变更再提交。
- 校验：`manifest.json` 给每个组件 `files` / `bytes` / `treeSha256`（按相对路径+文件 sha256 排序计算的树哈希）。`restore_memory.sh` 默认只做数量判断；要逐字节核对用 `diff -rq memory/mnemon/runtime ~/.mnemon/runtime` 等。

## 5. 已验证（2026-12-30）

- 导出后 `memory/`：206 文件 1.8 MB（204 个记忆文件 + manifest + README）；manifest 记录三组件 3 + 105 + 96 文件。
- 隔离临时 HOME 实测：`--dry-run` 不写任何文件；`--apply` 后 `diff -rq` 三组件全等（`RUNTIME_MATCH` / `DOCUMENTS_MATCH` / `DSBOT_MATCH`），权限 600/700；再次 `--apply` 改动过目标文件时会先写 204 文件到 rescue 再恢复为快照内容。
- NAS `memory-20261230-093144/` 原始副本另含 `.openviking` 与 `.hindsight`；正在复制/校验中（完成后本文以目录实况为准）。
