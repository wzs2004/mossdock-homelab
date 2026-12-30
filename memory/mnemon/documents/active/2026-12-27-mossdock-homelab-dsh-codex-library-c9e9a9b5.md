---
id: "c9e9a9b5-2e96-4c61-a7bb-17f194522a8f"
title: "2026-12-27 mossdock-homelab：DSH/Codex 整软件状态移机恢复补齐（Library 白名单 + 绝对软链重指向）"
description: "2026-12-27 DSH/Codex 整软件移机恢复补齐：Library 白名单 9 项、绝对软链重指向步骤、16/16 隔离验证、12-27 备份 60G 与 a997 用户名边界。"
status: "active"
created_at: "2026-12-27T13:13:41.158Z"
updated_at: "2026-12-27T13:13:41.158Z"
content_hash: "888860aabdfad57b76cbdd191cc27001db450431a053b6d59df681c59173b8af"
source_paths:
  - "install/restore_civilization.sh"
  - "scripts/backup_civilization.sh"
  - "docs/DEPLOY_NEW_MACHINE.md"
  - "docs/RESTORE_MATRIX.md"
  - "AI_START_HERE.md"
  - "agent/profile-log.md"
session_ids:
  - "mnemon-review-v1-a8c849b7-bf90-40d9-b8fd-4c89d2a3662b"
memory_body_ids:
  []
---

# 2026-12-27 DSH/Codex 整软件状态移机恢复补齐（Library 白名单 + 绝对软链重指向）

仓库：`/Users/a997/Documents/Codex/mossdock-homelab`。背景：用户要求新 Mac 上 DeepSeek Harness（`~/.dsh`）与 ChatGPT/Codex（`~/.codex`）整软件状态完全一致。检查发现两目录已在 `home/` 备份中，但 `restore_civilization.sh` 的 `~/Library` 白名单漏了浏览器存储/偏好等项，且指向旧 HOME 的绝对软链在新用户目录下会断；同时需要把 12-26 的整机备份再刷新到 12-27。前序背景见 `2c7d23e7-0062-4c16-9c20-509879bca045`（12-26 备份刷新）与 `0a5b0798-7b0b-4682-a703-4a7ea445d511`（W18 备份→恢复映射）。

## 最终状态

- 最新全量备份 `/Volumes/NAS/Backups/civilization-20261227-204804`（约 60G，21:06 刷新完），12-26、12-23 两份保留；含 10 个 docker volume tar、21 个 image ref（1.4G）。
- 备份内含 `.dsh` 3.4G（`cordis.patch.yml` 模型/provider 配置、22 个插件包与 `node_modules`、493 个会话、bot 记忆/工作区）与 `.codex` 1.0G（`config.toml`、`auth.json`、`memories_1.sqlite`、sessions、plugins、skills）。
- GitHub 仓库是公开的，只放脚本与文档；登录态/密钥/记忆只留在 NAS，禁止 git add 或上传。

## restore_civilization.sh 改动（commit 819bddc）

- `LIB_ITEMS` 补 9 项：`HTTPStorages/com.deepseek.dsh`、`HTTPStorages/com.openai.codex(.binarycookies)`、`HTTPStorages/com.openai.sky.CUAService(.binarycookies)`、`Preferences/com.deepseek.dsh.plist`、`Preferences/com.openai.sky.CUAService.plist`、`Group Containers/2DC432GLL2.com.openai.sky.CUAService`、`Application Scripts/2DC432GLL2.com.openai.sky.CUAService` 等。
- 新增第 4 步「修正指向旧 HOME 的绝对软链」：扫描 `.dsh .agents .codex .cc-switch .claude .config .grok .local .mnemon .openviking .ssh .win-pilot` 等目录与 `Library/Application Support/{@deepseek-ai,DeepSeek Harness,Codex,Codex Web GPT,OpenAI,com.openai.codex}`，把旧 HOME / 旧仓库前缀的软链改为当前 `$TARGET_HOME` / `$ROOT`；新增 `--old-home`、`--home`、`--repo` 参数。
- 文档同步：`AI_START_HERE.md`、`docs/DEPLOY_NEW_MACHINE.md`、`docs/RESTORE_MATRIX.md`。
- `dbbdcf7` 在 `agent/profile-log.md` 记 playbook；`2cdea5e` 修 `scripts/backup_civilization.sh` 的 README，不再硬编码上次刷新日期与会话数。

## 验证证据

- `bash -n` 通过；隔离恢复测试（`--home <tmp> --repo <tmp> --apply`）16/16 通过：真实 `cordis.patch.yml` 与 `.codex/config.toml` 恢复后 `cmp` 一致，Library 9 项到位，软链重指向、secret 回补、rescue 目录均通过；测试临时目录已清理。
- Codex `goals_1.sqlite` / `memories_1.sqlite` / `thread_history_1.sqlite` 的 `integrity_check` 均 ok。
- 新备份 `--dry-run` rc=0 且自动选中 12-27 目录；`VOLUMES.txt` 10 条与卷 tar 数一致，`IMAGES.txt` 21 条。
- 尚未在另一台真机上真正执行 `--apply`。

## 硬边界（换机须知）

1. 新 Mac 的短用户名必须是 `a997`：`.codex/config.toml` 有 9 处绝对 `/Users/a997` 路径（`.dsh/workspace.json` 等同样），文本内路径不重写；`--user` 只改校验期望值。
2. Keychain / TCC 权限不会随文件迁移，需重新授权/登录；`~/Library` 有少量系统保护文件读不到（见 `WARNINGS.txt`），属正常。
3. 备份含未脱敏登录态与密钥，只能留 NAS；不要提交进公开仓库。

## 可复用检查清单

1. 整份 `~/.dsh` 与 `~/.codex` 备份到 NAS，永不入 git。
2. restore 的 Library 覆盖：`Application Support/@deepseek-ai`、`DeepSeek Harness`、`Codex`、`Codex Web GPT`、`OpenAI`、`com.openai.codex`、`Preferences`、`HTTPStorages`（含 binarycookies）、Sky 的 Group Container 与 Application Scripts。
3. restore 后扫描并重写指向旧 HOME / 旧仓库的绝对软链。
4. 验证：`bash -n`、隔离 `--home/--repo` 测试、主配置 `cmp`、备份 `--dry-run`。
5. 新机流程：clone 仓库 → 挂 NAS → `bash install/deploy_new_mac.sh --apply`（默认取最新备份）。

相关文档：`4d0d4fc2-f650-446c-b4a4-9d05a7bcb0fe`（2026-12-23 全机交接）；`2c7d23e7-0062-4c16-9c20-509879bca045`（2026-12-26 备份刷新与 relay 恢复链）。
