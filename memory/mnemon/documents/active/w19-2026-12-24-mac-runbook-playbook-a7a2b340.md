---
id: "a7a2b340-da70-46c8-8685-75b0dae29b7c"
title: "W19（2026-12-24）：新 Mac 部署文档改写（执行卡/runbook/playbook）与未修的脚本-文档不一致"
description: "W19 new-Mac deploy documentation pass: edited docs, link-check evidence, and six unresolved script/doc inconsistencies including wrapper --force rerun risk."
status: "active"
created_at: "2026-12-24T15:00:00.173Z"
updated_at: "2026-12-24T15:00:00.173Z"
content_hash: "c61d97db0d7cd7d3df488cc2feab93913616a2c4d7b19bc3c9462194503299fe"
source_paths:
  - "install/deploy_new_mac.sh"
  - "install/install_apps.sh"
  - "install/bootstrap.sh"
  - "scripts/deploy.sh"
session_ids:
  - "mnemon-review-v1-3437cf87-5584-43db-9b4e-672eb90b2743"
memory_body_ids:
  []
---

# W19（2026-12-24）：新 Mac 部署文档改写与脚本/文档不一致清单

仓库：`/Users/a997/Documents/Codex/mossdock-homelab`（截至交回未 commit/push）。本轮只改文档 5 个文件，未改脚本，未运行 `--apply`。

## 改动的文档（均已落盘）

- `AI_START_HERE.md`：更新开头结论；新增「给 AI 的一页执行卡」（前置校验、dry-run/apply 命令、日志位置、失败重跑、仍需手动的边界；非 `a997` 或非 Apple 芯片不要硬跑）；保留旧手动步骤与索引。
- `docs/DEPLOY_NEW_MACHINE.md`：完整 runbook——6 个实际阶段、参数、失败重跑组合、验证命令、手动边界、12-24 补入的备份内容、手动回退 9.1–9.8。
- `README.md`：新 Mac 入口改为 `deploy_new_mac.sh --dry-run/--apply` 并链接执行卡与 runbook；保留 `bootstrap.sh` 路径。
- `docs/RESTORE_MATRIX.md`：开头加 2026-12-24 更新块（一键范围、仍须手办事项、旧矩阵定位）；补充 `Applications/` 与 `docker-images/` 备份现状，正文未大改。
- `docs/WORKFLOW_CATALOG.md`：末尾新增 §9「换机部署 playbook」（触发条件、入口、自动范围、步骤、成功判定、失败重跑、边界）；不改动原有 15 skills / 44 scripts / 14 LaunchAgents 快照数字。

## 校验证据

- 5 个文档共 196 个 Markdown 链接，缺失 0。
- `git diff --check` 通过。
- 行数：AI_START_HERE 150、README 102、DEPLOY_NEW_MACHINE 254、RESTORE_MATRIX 159、WORKFLOW_CATALOG 328。

## 发现但未修的不一致与风险（交 Chief/Forge 定夺）

1. `install/deploy_new_mac.sh` 顶部与帮助仍写「做四件事」、dry-run「只检查」，实际为 6 个阶段；dry-run 在用户名/芯片/磁盘检查之前即退出 0。顶部前置仍保留已由 `install_apps.sh` 与 `restore_docker_volumes.sh` 接管的 `ditto ~/Applications`、卷 rsync 描述。
2. `install/install_apps.sh` 头部注释称「不去 quarantine」，但第 105 行实际执行 `xattr -dr com.apple.quarantine`，注释与实现相反。
3. `install/bootstrap.sh` 结尾仍打印旧 NEXT（填密钥、恢复数据、deploy）；经 wrapper 运行时后续阶段已自动继续，输出会误导重复执行。
4. `scripts/deploy.sh` 顶部 usage 的 `--only` 枚举不全，代码另支持 `transcription`、`remux`、`pansou`、`study-api`。
5. 备份目录 `README.txt`/`MANIFEST.txt` 仍是 12-23 版本，未回写 12-24 补入的 `Applications/`、`docker-images/`。
6. **重跑安全风险**：wrapper 默认带 `--force` 调卷恢复，会重建未被容器占用的已有目标卷，可能覆盖恢复后新增的数据；仅卷被占用时拒绝。「反复执行安全」易误解；runbook 与 playbook 已醒目标注重跑前查日志、跳过已完成阶段，建议脚本侧收紧或明确提示。

## 相关现有文档

- `0a5b0798-7b0b-4682-a703-4a7ea445d511`：W18 备份可恢复性逐项核对（civilization 备份→新机映射）。
- `9a4cd965-4cc7-4209-ad88-555feac2a97c`：W17 `restore_docker_volumes.sh` 语义、卷映射与实测（`--force` 仅重建未被容器挂载的卷）。
