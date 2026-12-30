---
id: "4d0d4fc2-f650-446c-b4a4-9d05a7bcb0fe"
title: "全机文明交接（2026-12-23 完成）：GitHub 大脑 + NAS 身体 —— 交接入口、验证结果、备份方法、Docker.raw/Unix socket 坑与待确认项"
description: "mossdock-homelab「全机交接包」最终状态：AI_START_HERE 入口、bootstrap/restore 验证结果、48G NAS 备份组成、Docker 卷 tar 导出与 openrsync 坑；用户质疑 NAS 全量备份，删除待确认（截至 23:13）。"
status: "active"
created_at: "2026-12-23T15:14:25.499Z"
updated_at: "2026-12-23T15:14:25.499Z"
content_hash: "5f0b49a802d9b2ff24cdbbf84940bb3d9daa9ddce2851e2cbcada002dc57a658"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-1e5111b9-e918-415e-8857-f84163307493"
memory_body_ids:
  []
---

# 全机文明交接（2026-12-23 完成）—— GitHub 大脑 + NAS 身体

## 目标与最终状态

- 用户目标：整台 Mac 的 AI 聊天史、工作流、配置整理成可交接资产；换新 Mac 时对 AI 说「读 AI_START_HERE.md 然后照它部署这台电脑」。
- 2026-12-23 23:13：GitHub 已推送，仓库 https://github.com/wzs2004/mossdock-homelab ，main=0ca73c8。提交 6e67921（全机交接包）→ 8325e3c（修正备份口径，删去一处明文密码）→ 0ca73c8（profile-log playbook）。
- **待确认**：用户随后说「不需要 nas 全量备份……没整理好或者别的理由的话告诉我为什么」。助手说明它只是保险、不是整理成果，并提议删除 `/Volumes/NAS/Backups/civilization-20261223-214731/` 且改掉文档里的全量备份引用。**用户尚未确认，备份尚未删除。** 下次动之前先问。

## 交接入口与产物（repo 根 `/Users/a997/Documents/Codex/mossdock-homelab`）

- 入口：`AI_START_HERE.md`
- 文档：`docs/AI_HISTORY_DSH.md`、`AI_HISTORY_DSH_PATTERNS.md`、`AI_HISTORY_CODEX.md`、`WORKFLOW_CATALOG.md`、`USER_THINKING.md`、`MACHINE_INVENTORY.md`、`RESTORE_MATRIX.md`、`CONFIG_BACKUP.md`、`docs/machine-snapshot.json`、`machine/config-backup/manifest.json`
- 脚本：`install/bootstrap.sh`（依赖检查 → site.local.json → render → 安装 DSH 配置软链；**不处理密钥与 NAS 数据**）、`install/restore_machine_config.sh`、`scripts/backup_machine_config.sh`、`scripts/backup_civilization.sh`
- 抽取规模：DSH 493 个会话、Codex 65 个 rollout。
- 换机顺序：clone → 读 AI_START_HERE.md → `bash install/bootstrap.sh` → `python3 scripts/render.py --check` → `bash install/restore_machine_config.sh --dry-run` / `--apply` → 挂 NAS 到 `/Volumes/NAS` → 按 `docs/RESTORE_MATRIX.md` 恢复 home / Library / docker-volumes。

## 验证结果（2026-12-23）

- 干净 clone（临时目录 + 临时 HOME）跑 bootstrap 成功；`render.py --check` 全 OK。
- `restore_machine_config.sh --dry-run`：37 new / 0 overwrite / 0 unchanged / 0 refused；仍有 7 个命名占位符 + 3 处通用 `<REDACTED>` 需手填（名单见 CONFIG_BACKUP.md）。
- NAS 备份：MANIFEST 50/50 在位（os.path.lexists 核对）、9/9 Docker 卷 tar `tar -tf` 可读；总计约 48G（home 23G + Library 22G + docker-volumes 3.3G）。
- 8325e3c 已从文档删去一处明文密码。

## NAS 全量备份的定位与内容（若保留）

- 路径：`/Volumes/NAS/Backups/civilization-20261223-214731/`；文件：`home/`、`Library/`、`docker-volumes/`（9 卷 tar + `VOLUMES.txt`）、`MANIFEST.txt`、`WARNINGS.txt`。
- 定位：**只是保险**。没整理成「离开原件也能看」的是：原始聊天记录、Zotero 4.4G 附件、Documents 5G、照片、Docker 卷数据库（Immich/ABS 等）、Chrome/App 登录态、Keychain。GitHub 只有文档、脚本和脱敏模板。
- 不进去的：`Docker.raw`（228G 逻辑 / 12G 实占）、34 个 unix socket、密钥。

## 可复用做法与坑

- macOS 的 openrsync 不认 `--sparse`；遇到 unix socket 报 mkstempsock → 加 `--no-specials`。
- `Docker.raw` 不要 rsync/cp：会按 228G 逻辑写爆，跨卷 cp 仅 0.4MB/s → 整份排除 Docker Desktop VM 盘，改按卷导出。
- 卷导出：`docker volume ls -q` 后对每个卷 `docker run --rm -v "$vol:/v:ro" alpine:3.20 tar cf - -C /v . > "$DEST/docker-volumes/$vol.tar"`；再 `tar -tf` 逐卷验证。
- 验证习惯：MANIFEST 逐条存在性检查、干净 clone + 临时 HOME bootstrap、render --check、restore --dry-run。
- 不入 Git：原文/Tracker、密钥、Docker.raw。
- `~/Library` 备份时实测 22G（早期写的 34G 已在 8325e3c 更正）。

## 相关文档

- 前置机器盘点与缺口审查：`15cac8a1-7543-44c4-880f-08f238bd8de8`
- 仓库内 playbook：`agent/profile-log.md`（0ca73c8）
