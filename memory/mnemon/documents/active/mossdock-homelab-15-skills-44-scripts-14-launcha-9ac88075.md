---
id: "9ac88075-a087-46a5-9fb0-4182bc92ef49"
title: "mossdock-homelab 工作流目录盘点：15 skills、44 scripts、14 LaunchAgents 与可迁移性缺口（2026-12-23）"
description: "2026-12-23 homelab 仓库 skills/scripts/LaunchAgents 盘点、迁移缺口与维护口径；完整目录见 docs/WORKFLOW_CATALOG.md。"
status: "active"
created_at: "2026-12-23T13:58:48.546Z"
updated_at: "2026-12-23T13:58:48.546Z"
content_hash: "770a4fc459a8a5247106f5cd1627d440a16238a228141e41cb534058aea74ff9"
source_paths:
  - "docs/WORKFLOW_CATALOG.md"
  - "scripts"
  - "skills"
  - "install/bootstrap.sh"
  - "docs/DS-BOT-TEAM.md"
  - "docs/AI-WORKFLOW.md"
session_ids:
  - "mnemon-review-v1-a165ddd6-5451-4cf7-b446-40a917c7f45f"
memory_body_ids:
  []
---

# mossdock-homelab 工作流目录盘点（2026-12-23）

完整交付件：`/Users/a997/Documents/Codex/mossdock-homelab/docs/WORKFLOW_CATALOG.md`（310 行，本次仅新增该文件，未 commit、未改其他仓库文件）。本文是可复用结论，不复制全部逐项表。

## 口径与清单

- 仓库：`/Users/a997/Documents/Codex/mossdock-homelab`。覆盖仓内 skill 15 个、仓外 skill `hindsight-coding-agent` 1 个；每个都有触发条件、做法、命令、产物与边界。
- `scripts/` 共 44 个文件：43 个脚本 + 数据文件 `cws-items.json`。
- 本机 LaunchAgents：14 个启用（P01–P14）及 1 个 `local.economist.learning.weekly.plist.disabled`。
- 重要口径：只凭 plist 安装文件不能推断在跑；需用 `launchctl print gui/$(id -u)/<label>` 或日志验证运行状态。
- 文档结构：总表、分类详解、6 条工作流组合、scripts 索引、自动流水线、三大缺口、已知不一致、维护规则。

## 三个优先缺口

### G1：共享 skill 只在能力包，不在仓库

`docs/DS-BOT-TEAM.md` §7 列出的 `literature-screening-splits`、`dsh-plugin-compat-repair`、`load-adaptive-staffing`、`model-prompt-profiles`、`verified-work` 等不在 `skills/`；团内共享能力也散在仓外。换机时 `install/bootstrap.sh` 只会软链仓内 15 个 skill，导致经验与团队工作流不可恢复。建议将共享 skill 源文件迁入仓库并写明触发、命令、产物与回滚；分清 `model-prompt-profiles`、`dsbot-model-routing`、`dsh-provider-timeout-fallback` 的边界。

### G2：自动化“运行面”在仓库外，换机不可一键复原

14 个启用 plist 中只有 P01/P04/P07 的程序直接来自仓库或 workspace；其余实现多在 `~/Library/Application Support/...`，启动指令写死 `/Users/a997` 与 `python3`。`install/bootstrap.sh`、`deploy.sh`、`backup.sh` 也不覆盖全部 LaunchAgents、脚本、TCC 权限与登录态。建议把 plist 模板化（`$HOME` 等占位符），将脚本迁入仓库或 `extensions/`，并输出每个自动化的安装态、运行态、最后退出码。

### G3：路径漂移与历史脚本脏资产

- skill 文档写成根 `scripts/...`，但部分生成脚本实际只在 `skills/*/scripts/`（如 `build_study_site.py`、`mn_proto.py`）。
- `literature-workflow` 引用的 `scripts/wos_ingest.py` 与 `~/.dsh/bot/workspace/tools/zotero_import.py` 不在仓库。
- 部分旧 `_naruto_*.py` 含硬编码 TMDB 凭据，旧媒体脚本也有本机绝对路径。不要在文档或记忆中复制凭据值；应移出/归档、轮换并改为环境变量或 secret 引用。

## 已确认的文档/实现不一致

- 旧 `AI-WORKFLOW.md` 仍写关键数字标红加粗、只列 4 个老 skill；新 skill `deliverable-conventions` 要求数字不标红、分类整格填色等，技能清单以实测 15 个为准。
- `DS-BOT-TEAM.md` 前文仍写 20 Bot / 4 群 / 3 模型；当前编制与模型以 `list_bots`、`list_bot_models` 实测为准。
- Economist 文档写日志 `fetch.log`，运行 plist 写 `launchd.out.log`，故障排查两处都看。
- 文档所称 skill 脚本位置与仓内实际位置可能不同，先定位真实文件。

## 维护与验证

- 新 skill：`skills/<name>/SKILL.md`（必要时带 `scripts/`）→ `bash install/bootstrap.sh` 软链 → 更新工作流总表与分类。
- 新脚本：通用放根 `scripts/`，专用放 skill 内；索引增行；plist 触发则加模板与 `$HOME` 占位。
- 新自动化：plist 先 `plutil -lint`；日志放 `~/Library/Logs/...`；用 `launchctl print` 检查运行态并登记。
- 文档验收：链接存在性检查（本次 114 链接、0 断链）、表格列数一致、计数 15/44/14 一致；配置改动跑 render/健康检查。本目录是 2026-12-23 快照，变更后重盘再改。
