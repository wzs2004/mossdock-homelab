---
id: "09e11f90-73db-4709-af2a-3342b2aa264e"
title: "W20 复核修复与复验（2026-12-24）：mossdock-homelab 新 Mac 部署"
description: "W20 新 Mac 部署复核的修复记录：H1/M1/M2/L2、验证边界、提交与残留不可回滚风险。"
status: "active"
created_at: "2026-12-24T15:25:55.054Z"
updated_at: "2026-12-24T15:25:55.054Z"
content_hash: "d8d40f56ca6aaad6e7474312946d7186636a553c4825c1ed4ce4f732c6a2186b"
source_paths:
  - "install/deploy_new_mac.sh"
  - "install/install_apps.sh"
  - "install/restore_docker_volumes.sh"
  - "install/restore_civilization.sh"
  - "scripts/deploy.sh"
  - "docs/DEPLOY_NEW_MACHINE.md"
session_ids:
  - "mnemon-review-v1-9f8f42aa-5a4f-4183-a131-4fb453d4de02"
memory_body_ids:
  []
---

# W20 复核问题的修复与复验（2026-12-24）

本文记录 W20 只读复核之后的代码修复、验证证据和残留风险；W20 原文 `6050c4d2-3ff2-4545-9e51-6b72ac8fac67` 是修复前快照，不是当前状态。

仓库：`/Users/a997/Documents/Codex/mossdock-homelab`。修复提交 `e74f70d`，随后 `ff5b797` 记录了 Bash 3.2 空数组与卷恢复不可回滚教训；两者已推送到 `main`。

## 已处理

- **H1，`--no-force-volumes` 崩溃**：`install/deploy_new_mac.sh` 不再依赖 Bash 3.2（3.2.57）`set -u` 下必然报 unbound variable 的空数组展开，改为显式调用路径；该选项在验证中可用。
- **M2，损坏 App 不自愈**：`install/install_apps.sh` 先验证目标 App；目标存在但无效时即使没有 `--force` 也会替换，不再把失败留到最后校验。临时目标目录的备份回退安装测试成功。
- **M1，卷导入中断留下半成品**：`install/restore_docker_volumes.sh` 增加中断清理，假 Docker 的 SIGTERM 测试观察到对新建目标卷执行删除。`docs/DEPLOY_NEW_MACHINE.md` 同时明确：`--force` 重建会先移除旧卷，导入失败后旧卷不可回滚。**这不是原子切换，也没有恢复旧卷的能力。**
- **L2，日志泄露面**：部署/安装日志权限改为 600，代理 URL 中的认证信息已脱敏。

## 验证范围与限制

- 已做 Bash 3.2 语法检查、dry-run、损坏 App 替换测试、假 Docker 导入失败测试和 SIGTERM 清理测试。假 Docker 导入失败时返回 1，并尝试删除部分创建的新卷。
- 未在新 Mac 上执行真实 `--apply`、真实 Docker 卷导入或完整 App 安装，因此这些检查只证明上述分支行为，不背书整机部署成功率。`--force` 的破坏性窗口仍需按部署文档谨慎处理。

相关源码：`install/deploy_new_mac.sh`、`install/install_apps.sh`、`install/restore_docker_volumes.sh`、`install/restore_civilization.sh`、`scripts/deploy.sh`、`docs/DEPLOY_NEW_MACHINE.md`。
