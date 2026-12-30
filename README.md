# mossdock-homelab

一套可被 AI 直接接管的自托管环境仓库：**Audiobookshelf + 元数据匹配 + Language Reactor + Immich + DS Bot 手机 relay + 边缘代理/隧道**，
外加配套 Chrome 扩展。

- 换域名：改一处 `site.json`，一条命令重新生成所有配置
- 换电脑：2026-12-24 起支持一条命令自动部署（前提：用户名 `a997`、Apple 芯片、NAS 已挂载）；2026-12-31 起默认恢复整份 `~/Library` 并用 `sudo` 恢复系统级自装件；步骤与边界见 [新 Mac 部署 runbook](docs/DEPLOY_NEW_MACHINE.md)
- 给 AI：先读 [AGENTS.md](AGENTS.md)
- 记忆：Mnemon Runtime/Documents + DS Bot memory 的文本快照在 [memory/](memory/README.md)，新机 `bash install/restore_memory.sh --apply` 可导入；详见 [docs/MEMORY_SYSTEM.md](docs/MEMORY_SYSTEM.md)
- **换新 Mac / 全机交接：先读 [AI_START_HERE.md](AI_START_HERE.md)** —— 一句话交给 AI（2026-12-31 更新：一条命令自动恢复 App/整份 Library/系统级自装件/数据/密钥/卷；Keychain、TCC、部分登录仍手办）：
  「读 ~/mossdock-homelab/AI_START_HERE.md，然后照它部署这台电脑。」

> 2026-12-23 已把旧 Mac 的 AI 聊天史（DSH 493 个会话、Codex 65 个 rollout）挖成总结，
> 本机清单/配置备份/恢复矩阵/工作流目录一并入库：
> [机器盘点](docs/MACHINE_INVENTORY.md) · [恢复矩阵](docs/RESTORE_MATRIX.md) ·
> [AI 历史](docs/AI_HISTORY_DSH.md) · [工作流目录](docs/WORKFLOW_CATALOG.md) · [配置备份](docs/CONFIG_BACKUP.md)。

## 快速开始（现有机器）

```bash
python3 scripts/render.py            # 由 site.json + site.local.json 生成所有配置
bash scripts/healthcheck.sh          # 巡检
bash scripts/deploy.sh               # 拉起/更新全部服务
```

## 新电脑一键准备

**2026-12-24 起：新 Mac 可一条命令自动部署**（用户名 `a997` + Apple 芯片 + NAS 挂到 `/Volumes/NAS` + 约 70–90 GiB 可用空间）。
执行卡、失败重跑与边界见 [AI_START_HERE.md](AI_START_HERE.md)，逐阶段说明与参数见 [docs/DEPLOY_NEW_MACHINE.md](docs/DEPLOY_NEW_MACHINE.md)。

```bash
git clone https://github.com/wzs2004/mossdock-homelab.git ~/mossdock-homelab
cd ~/mossdock-homelab
bash install/deploy_new_mac.sh --dry-run   # 只看计划
bash install/deploy_new_mac.sh --apply     # 安装 App、恢复数据/密钥/Docker 卷并启动巡检
```

若只取仓库里的规则/配置模板，或不使用一键脚本，仍可手动 `bash install/bootstrap.sh`；随后按
[docs/SECRETS.md](docs/SECRETS.md) 填密钥、[docs/BACKUP.md](docs/BACKUP.md) 或
[docs/RESTORE_MATRIX.md](docs/RESTORE_MATRIX.md) 恢复数据，最后 `bash scripts/deploy.sh`。
一键脚本会自动完成这些步骤，并把状态写到 `~/Library/Logs/mossdock-deploy-*.log`。

**全机交接（不只是 homelab 服务）**：上面这条跑完后，读 [AI_START_HERE.md](AI_START_HERE.md)：
按 [docs/CONFIG_BACKUP.md](docs/CONFIG_BACKUP.md) 还原本机 AI 配置，按
[docs/RESTORE_MATRIX.md](docs/RESTORE_MATRIX.md) 判断哪些数据在 NAS 要拷回来、哪些只能手动。

## 换域名

```bash
python3 scripts/change_domain.py example.com
python3 scripts/package_extensions.py
```

DNS、证书、隧道、扩展的后续步骤见 [docs/DOMAIN_CHANGE.md](docs/DOMAIN_CHANGE.md)。

## Chrome 扩展

> **商店上架的是合并版 `extensions/toolkit`（Audiobookshelf 工具箱）**：转写管理 + 书籍匹配 + Language Reactor 桥接
> 三合一，一个图标、一个设置页（三个密钥分开填）。下面三个独立扩展保留在仓库里但不再上架，
> 改动只发生在新代码上时请优先改 `extensions/toolkit/`。


访问 **https://wzs2004.github.io/mossdock-homelab/** 下载安装脚本，或直接看
[extensions/](extensions/) 目录（开发者模式加载已解压的扩展）。

三个扩展各自独立，可同时安装：

| 扩展 | 作用 | 安装包 |
|---|---|---|
| **Audiobookshelf 工具箱** | 四合一：转写管理 + 书籍元数据匹配 + Language Reactor 桥接 + The Economist 音频 | `dist/abs-toolkit-1.1.1.zip` |

已上架商店（审核中）：<https://chromewebstore.google.com/detail/aeghohpnnacbdopgjbjegcdjkminlkdp>。
旧的三个独立扩展（`dist/abs-transcription-manager-*` 等）保留在仓库里但不再分发。

转写管理需要服务端 `stacks/transcription-manager`（对外经 `/__ext/asr`），
密钥用该 stack `.env` 里的 `EXTENSION_TOKEN`。

> Chrome 137 起禁止商店外静默安装，最后需要把文件夹拖进 `chrome://extensions`。

Language Reactor 扩展 1.5.0 起，读取书库和传输音频都有超时与自动重试：隧道卡住时会显示失败原因和「重试」按钮，不会再无限停在“正在读取…”。

## 目录

```
site.json                 唯一事实来源（域名/端口/路径/网络）
stacks/                   每个服务一个 compose
extensions/               Chrome 扩展
scripts/                  render / deploy / backup / healthcheck / package
docs/                     GitHub Pages 安装页 + 运维文档
```

## 文档

- [架构与端口](docs/ARCHITECTURE.md)
- [新电脑部署](docs/DEPLOY_NEW_MACHINE.md)
- [换域名](docs/DOMAIN_CHANGE.md)
- [密钥清单](docs/SECRETS.md)
- [备份与恢复](docs/BACKUP.md)
- [记忆系统](docs/MEMORY_SYSTEM.md)
- [排障](docs/TROUBLESHOOTING.md)

> Language Reactor 桥接现在会**按章节切分整书单文件**（.m4b/.mp3）：ABS 里一本书有 47 章，
> 面板里就是 47 条，每次只把这一章的音频和对应字幕送进 LR，而不是几百 MB 的整书。
> 桥接索引改成后台重建 + 磁盘缓存（首次扫描较慢，之后秒开）。
