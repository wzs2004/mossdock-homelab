---
id: "6050c4d2-3ff2-4545-9e51-6b72ac8fac67"
title: "W20（2026-12-24）：mossdock-homelab 新 Mac 部署脚本独立复核（未通过）"
description: "W20 read-only review of new-Mac deployment scripts: H1 Bash empty-array failure, M1 volume rollback, M2 corrupt-app handling, L1–L3, verified evidence and limits."
status: "active"
created_at: "2026-12-24T15:05:07.479Z"
updated_at: "2026-12-24T15:05:07.479Z"
content_hash: "dfcf8678ff8f55fcf1de1231614d596c346ac4f1fa7b679d842202091fe8f3b0"
source_paths:
  - "install/deploy_new_mac.sh"
  - "install/install_apps.sh"
  - "install/restore_docker_volumes.sh"
  - "install/restore_civilization.sh"
  - "scripts/deploy.sh"
  - "docs/DEPLOY_NEW_MACHINE.md"
session_ids:
  - "mnemon-review-v1-fbcefe42-4546-4d8b-ab62-e62a44ee2f39"
memory_body_ids:
  []
---

# W20（2026-12-24）：mossdock-homelab 新 Mac 部署脚本独立复核

仓库：`/Users/a997/Documents/Codex/mossdock-homelab`。本文是 W20 只读复核的快照（未改文件、未 commit/push、未运行真实 `--apply`）；当前是否已修复以仓库为准。

## 结论

复核不通过，退回 Forge 修改后复审：blocker 0、high 1、medium 2、low 3。文档本轮无阻断性错漏，只需补充卷导入失败的回滚风险。

## 高优先级（H1）

**`--no-force-volumes` 在 macOS 自带 Bash 3.2.57 下会直接失败。** `install/deploy_new_mac.sh:215–217` 定义 `VOL_ARGS=()` 后再展开 `"${VOL_ARGS[@]}"`；选择该选项时数组为空，`set -u` 报 `VOL_ARGS[@]: unbound variable`。失败发生在数据与 bootstrap 恢复之后、卷恢复之前，使 `docs/DEPLOY_NEW_MACHINE.md:95` 所述选项不可用。改法：按 `FORCE_VOLUMES` 写成两条显式调用，或用 `"${VOL_ARGS[@]+"${VOL_ARGS[@]}"}"` 保护空数组展开。

## 中优先级

- **M1｜`--force` 导入失败会丢失旧卷且无法回滚。** `install/restore_docker_volumes.sh:381–402` 先删除已有卷，再建新卷并导入；假 Docker 实测导入失败时只清理半成品新卷并以 1 退出，旧卷已不可恢复，且没有 INT/TERM trap。全新建卷失败后的清理逻辑本身正确。建议先导入临时卷，成功后再切换；至少补信号清理 trap，并让 `docs/DEPLOY_NEW_MACHINE.md:66–68` 明写这种失败场景。
- **M2｜目标处有损坏 App 时不会自愈。** `install/install_apps.sh:94–95` 的 `place_app` 对已存在目标未做 `app_ok` 检查，且未带 `--force` 时直接返回成功；调用方在第 185 行附近先记“✓ 安装”，随后 198–208 行的最终校验却失败，本轮也不会改走备份回退。建议目标存在但无效时正常替换（或返回非零），并把成功日志移到最终校验之后。

## 低优先级

- **L1｜`plutil` 错误污染正常输出。** `install_apps.sh:70` 的 `2>/dev/null` 挡不住写到 stdout 的报错；实测 iSecSP 的 `Could not extract…` 混入“已存在，跳过”。应捕获输出并按退出码置空。
- **L2｜代理 URL 可能含认证信息却原样打印。** `install/deploy_new_mac.sh:129`、`install/install_apps.sh:150` 会把代理 URL 写进终端和日志；两脚本的日志由 `tee` 创建（`deploy_new_mac.sh:126–127`、`install_apps.sh:60–61`）且未设 `umask 077`。建议脱敏并限制日志权限。
- **L3｜两个 `--help` 多输出 shell 设置。** `install/restore_civilization.sh:24` 的 `sed` 范围到第 16 行的 `set -euo pipefail`，应缩至 2–15；`scripts/deploy.sh:16` 输出到第 4 行的 `set -euo pipefail`，应缩至 2–3。

## 已验证与边界

- 相关脚本通过 `/bin/bash -n`（Bash 3.2.57）；`deploy_new_mac.sh`、`install_apps.sh` 的 `--dry-run` 返回 0，坏参数返回 2，且不写文件。
- `restore_civilization.sh` 在临时 HOME 的 `--apply` 返回 0：恢复 Application Support/Zotero、LaunchAgents，跳过 Keychains 与仓库；rescue 目录权限 700、secret 文件 600。
- 假 Docker 确认全新建卷导入失败时会删除半成品卷；真实 Docker 的 `--dry-run` 未创建或删除任何卷。
- 备份核对：清单 21 个 App；备份 `Applications` 共 25 项（22 个 `.app` + `Utilities` + 2 个隐藏项）；9 个卷 tar 齐全；`IMAGES.txt` 20 个镜像，运行时镜像名齐全。
- 未实跑新机整机 `--apply`、真实 `docker load`／卷导入及最终 6/6 巡检，因此该复核不对整机成功率背书。

## 关联文档

- `9a4cd965-4cc7-4209-ad88-555feac2a97c`：W17 的 `restore_docker_volumes.sh` 语义、卷名映射和 dry-run/实测证据。
- `a7a2b340-da70-46c8-8685-75b0dae29b7c`：W19 的新 Mac 部署文档改写与当时发现的脚本/文档不一致。
