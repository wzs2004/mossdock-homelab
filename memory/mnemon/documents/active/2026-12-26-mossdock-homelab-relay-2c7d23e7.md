---
id: "2c7d23e7-0062-4c16-9c20-509879bca045"
title: "2026-12-26 mossdock-homelab 迁移前备份刷新与 relay 恢复链补齐"
description: "2026-12-26 civilization 备份刷新到 10 卷/21 镜像，relay 接入 deploy/restore/healthcheck 的改动、验证证据与迁移前检查清单。"
status: "active"
created_at: "2026-12-26T15:11:46.277Z"
updated_at: "2026-12-26T15:11:46.277Z"
content_hash: "6b168f97f0c539236065882859630400624eaca37895955a57897082297b02ad"
source_paths:
  - "install/restore_civilization.sh"
  - "scripts/deploy.sh"
  - "scripts/healthcheck.sh"
  - "docs/DEPLOY_NEW_MACHINE.md"
  - "agent/profile-log.md"
session_ids:
  - "mnemon-review-v1-5ed06e0a-7867-4bfd-babe-04a982a32222"
memory_body_ids:
  []
---

# 2026-12-26 迁移前备份刷新与 relay 恢复链补齐

仓库：`/Users/a997/Documents/Codex/mossdock-homelab`。背景：新 Mac 迁移前，把停留在 12-23 的「全机文明备份」刷新，并让前一晚新上的 `stacks/dsbot-relay` 进入 `deploy` / `restore` / `healthcheck` 的覆盖范围。相关前序复核见 W20 文档 `09e11f90-73db-4709-af2a-3342b2aa264e`（修复版）与 W18 备份映射 `0a5b0798-7b0b-4682-a703-4a7ea445d511`。

## 结果

- 新备份：`/Volumes/NAS/Backups/civilization-20261226-220253`（克隆旧备份约 17 分钟，旧备份 `civilization-20261223-214731` 保留）。`deploy_new_mac.sh --dry-run` 已自动选中新备份，`backup` 行指向 12-26。
- 计数：`docker-volumes/VOLUMES.txt` 10 个卷（新增 relay 卷）、`docker-images/IMAGES.txt` 21 个镜像 ref（含 `node:24-alpine`，共 1.4G）、备份根目录含 `Applications`（system `/Applications`，约 11G）、`home`、`Library`。
- 校验：10 个卷 tar 逐个 `tar -tf` 通过（`tar-scan-done bad=0`）；image tar 可读（`image-tar-ok`）；备份含 `stacks/dsbot-relay/app/node_modules`。`WARNINGS.txt` 仍有少量 macOS 系统保护文件读不到，与往常一致。
- `restore_civilization.sh` 隔离测试（`--home <tmp> --repo <tmp> --backup <fake> --apply`）通过：`NODE_MODULES_RESTORE_TEST_OK`、`REPO_NOT_OVERWRITTEN_OK`。新 Mac 上真正的 `--apply` 尚未执行。

## 改动与提交

- `7278051` fix(deploy): relay 依赖接入新机恢复 + 12-26 全量备份文档
- `2bf711c` feat(healthcheck): relay 容器内 `/healthz` 纳入巡检
- `f71d6d9` docs: 恢复矩阵标明 12-26 新备份与 relay 覆盖
- `d94f8e3` fix(restore): rsync 目录尾斜杠，避免 node_modules 嵌套
- `fa30505` docs(profile): 迁移前刷新备份与 relay 部署链补齐 playbook

要点：

- `scripts/deploy.sh`：新机缺少 `node_modules` 时，用 `node:24-alpine` 执行 `npm ci --omit=dev` 补齐 relay 依赖。
- `install/restore_civilization.sh`：把 relay 的 `node_modules` 加入从备份补回的项目。修复了目录恢复的 rsync 源路径缺尾斜杠 bug —— 会把 `.../node_modules` 恢复成 `node_modules/node_modules/ws/...`；补 `/` 后路径正确。
- `scripts/healthcheck.sh`：新增 relay 容器内 `/healthz` 巡检。
- 相关文档与 `agent/profile-log.md` 同步更新；`docs/DEPLOY_NEW_MACHINE.md` 仍是新机操作入口（clone → dry-run → apply），relay 数据卷初始为空，部署后用手机扫码配对。

## 可复用检查清单（迁移前刷新备份）

1. `git log --since=<上次交接>` 找新上的 stack。
2. grep `deploy/restore/backup` 脚本，确认覆盖了新 stack 的依赖：node_modules、数据卷、镜像。
3. 给新服务补 healthcheck。
4. `cp -cR` 旧备份到新目录，再 `bash scripts/backup_civilization.sh <新目录>`；不删旧备份。注意克隆目录会保留源里已删除的旧文件。
5. 核验：VOLUMES.txt 与卷 tar 数一致、逐个 `tar -tf`、IMAGES.txt、node_modules、`deploy_new_mac.sh --dry-run` 的 backup 行。
6. 用 `restore_civilization.sh --home <tmp> --repo <tmp> --backup <fake> --apply` 做隔离恢复测试。

边界：备份含未脱敏登录态/密钥，只留 NAS，禁止 git add 或上传；恢复脚本不覆盖仓库本身，只补回 gitignore 的密钥文件；`--force` 卷重建仍会先删旧卷，不可回滚。
