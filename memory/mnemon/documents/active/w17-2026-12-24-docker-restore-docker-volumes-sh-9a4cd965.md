---
id: "9a4cd965-4cc7-4209-ad88-555feac2a97c"
title: "W17（2026-12-24）：Docker 卷备份恢复脚本 restore_docker_volumes.sh 语义、卷名映射与新机构建阻塞"
description: "W17 Docker 卷恢复脚本 install/restore_docker_volumes.sh 的语义、6 命名卷+3 匿名卷映射、构建阻塞与实测证据。"
status: "active"
created_at: "2026-12-24T14:49:38.696Z"
updated_at: "2026-12-24T14:49:38.696Z"
content_hash: "6a2e75e54adb490b4c910d95a6b9fd9ea605b37d141dcb2f77994c472f2c55db"
source_paths:
  - "install/restore_docker_volumes.sh"
session_ids:
  - "mnemon-review-v1-afe6a84b-ef85-4dcd-a1e5-c0379da85591"
memory_body_ids:
  []
---

# W17（2026-12-24）：Docker 卷恢复脚本、卷名映射与构建阻塞

仓库：`/Users/a997/Documents/Codex/mossdock-homelab`（未 commit/push）。

## 产出脚本

- `install/restore_docker_volumes.sh`：409 行、0755、sha256 `afc3f5b891cf749f3d97a1490241b633657b3b2d97c67fe85ad16a77bede31d0`。
- 默认 dry-run；`--apply` 才落盘。支持 `--dry-run`、`--force`、`--prefix`（测试隔离卷名，如 `w17test-abs-config`）、`--only`（可重复，类别或 snapshot/path）、`--helper-image`（默认 alpine:3.20，已预拉取）。
- 自动识别唯一的 `/Volumes/NAS/Backups/*/docker-volumes`；显式传备份根目录也会解析到其 `docker-volumes` 子目录。
- 预检语义：
  - `VOLUMES.txt` 与 `*.tar` 双向核对；缺失时回退用 tar basename 并 WARN。
  - 所有选中 tar 先经 `tar -tf` 校验（损坏 tar 在任何卷创建前失败，exit 1）。
  - 目标卷已存在默认拒绝（COLLISION，exit 1）；`--force` 仅重建未被任何容器（含已停止容器）挂载的卷；移除前再次核对占用（IN USE，exit 1）。
  - 改卷前先比对容器占用；dry-run 不产生任何卷。
- 移植提示：脚本在 macOS bash 3.2 + Docker Desktop 下通过 `bash -n` 与 `/bin/bash -n`；shellcheck 未安装未跑。

## 卷名映射（9 个 tar ↔ 9 个卷）

- 6 个命名卷须按完整名字恢复：`abs-config`、`abs-metadata`、`immich_model-cache`、`immich_pgdata`、`mossdock-pansou_pansou-data`（compose 项目名 `mossdock-pansou` 前缀卷）、`transcription-data`（后 5 个多为 compose 显式 `name:`）。
- 另 3 个匿名哈希卷对应 standalone 的 `pansou-t-a`、`pansou-t-b`、`pansou-test` 的 `/app/data`，不是 compose 命名卷。
- `--prefix` 生成的临时卷不能直接给 compose 使用。

## Compose / 构建现状

- 11 个 `stacks/*/compose.yaml` 全部通过 `docker compose -f ... config -q`。
- 需 build 的 5 个：`econaudio`、`immich`（仅 `immich-gate`）、`lr-bridge`、`meta-bridge`、`transcription-manager`；其余用远程镜像。
- 新 Docker 无镜像时的构建阻塞：`meta-bridge` Dockerfile `FROM 2026-11-07-tailscale-audiobookshelf-langiage-reactor-abs-lr-bridge:latest`、`transcription-manager` `FROM local/audiobookshelf-base:1` 依赖本地旧镜像；`Dockerfile.base` 注释称当前网络无法访问 GitHub。纯联网新机无法直接完成全部构建，需预载基础镜像或改 Dockerfile/构建顺序；`deploy.sh` 先构建 `meta-bridge` 再构建 `lr-bridge`。

## 实测证据（2026-12-24）

- `--dry-run --only abs-config`：预检通过，未创建卷。
- `--prefix w17test- --only abs-config`：1.787s 创建并导入；`diff -r` 回读一致，17 文件 / 3 目录，树哈希 `8a4b6fb9dc6946cd1a4771e1f15908e3583f834c3c7751a6af4446646030d14b`。
- 不带 `--force` 重跑：exit 1，目标卷 `CreatedAt=2026-12-24T14:46:09Z` 未变。
- `--dry-run --force`：仅打印计划；`--force` 重建后 `CreatedAt=2026-12-24T14:46:46Z`，回读哈希仍一致。
- 给临时卷挂停止状态测试容器后 `--force`：exit 1 `IN USE`，卷与容器未变（测试容器已删除）。
- 损坏 tar：预检 exit 1，未创建目标卷。
- 多 `--only` dry-run（`mossdock-pansou_pansou-data`、`transcription-data`）：通过，未创建卷。
- 收尾不变量：卷列表与原始 9 卷 `CreatedAt` 未变，20 个容器 ID 未变（20 running，7 healthy），所有 `w17test-*` 临时卷已删除。

## 备注

- 期间出现并发改动：`M scripts/deploy.sh` 及未跟踪的 `install/apps.tsv`、`install/install_apps.sh`、`install/restore_civilization.sh` 等，非本任务所为；本任务只新增 `install/restore_docker_volumes.sh`。

## 相关文档

- `4d0d4fc2-f650-446c-b4a4-9d05a7bcb0fe`：全机文明交接与 NAS 备份内容（约 48G，`/Volumes/NAS/Backups/civilization-20261223-214731/`）。
- `0a5b0798-7b0b-4682-a703-4a7ea445d511`：W18 备份可恢复性逐项核对（备份→软件→新机恢复路径）。
- `15cac8a1-7543-44c4-880f-08f238bd8de8`：换新 Mac 迁移盘点与缺口审查。
