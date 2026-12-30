# memory/ — 记忆文本快照

这是给新电脑/新 AI 会话直接读的**记忆快照**（2026-12-30 09:30:14 导出），不是完整聊天记录，也不含密钥。

| 目录 | 内容 | 文件 |
|---|---|---:|
| `mnemon/runtime/` | `MEMORY.md`、`USER.md`、`memories.json`（27 条 Mnemon runtime） | 3 |
| `mnemon/documents/` | `index.json` + `active/` 104 篇 `.md`（Mnemon Documents） | 105 |
| `dsbot/` | `~/.dsh/bot/memory`：team、bots、groups、snapshots、summaries、journal、reviewed | 96 |
| `manifest.json` | 导出时间、来源、每个组件的 files / bytes / treeSha256 | 1 |

完整说明（有哪些记忆系统、存放在哪、新机怎么导入、以后怎么刷新）：[docs/MEMORY_SYSTEM.md](../docs/MEMORY_SYSTEM.md)。

## 新电脑导入

```bash
cd ~/mossdock-homelab
bash install/restore_memory.sh --dry-run
bash install/restore_memory.sh --apply
```

默认写入 `~/.mnemon/runtime`、`~/.mnemon/documents`、`~/.dsh/bot/memory`；目标已有记忆先搬进 rescue 目录。建议 DSH 首次启动前运行（运行中先退出 DSH）。完整一键部署 `install/deploy_new_mac.sh --apply` 已会从 NAS 全量备份恢复记忆；本快照用于只 clone 仓库或要更新到 12-30 版文本。

## 刷新

```bash
bash scripts/export_memory_snapshot.sh
```

## 什么不在 Git 里

- OpenViking 遗留队列（`~/.openviking`，10,462 条 pending，含隐私，当前未启用）
- Hindsight 日志（`~/.hindsight`，无页面库）
- `.dsh/sessions`、会话/聊天原文、`.dsh/bot/secrets.json`、ledger/chat-index 等非纯文本记忆
- 这些原始内容都在 NAS 全量备份 `/Volumes/NAS/Backups/civilization-20261227-204804/home/` 与 12-30 专用的 `/Volumes/NAS/Backups/memory-20261230-093144/`（未脱敏，勿提交）。

> 本仓库是公开的；`memory/` 只有已扫描无密钥的工作偏好与团队记忆文本。如不想公开这些文本，可把仓库设私有或仅保留 NAS 副本。
