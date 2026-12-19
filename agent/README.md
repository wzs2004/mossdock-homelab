# agent/ — 这台机器的 AI 工作配置

这里保存 DSH（DeepSeek Harness）的全局工作配置，换电脑时由 `install/bootstrap.sh` 自动装回：

| 文件 | 安装到 | 作用 |
|---|---|---|
| `AGENTS.md` | `~/.dsh/AGENTS.md` | 全局协议：复杂任务先搜网页/文献/开源项目，学习总结创新后再回答 |
| `skills/*/`（在仓库根 `skills/`） | `~/.agents/skills/<name>/` | 全部技能（pre-answer-research、user-profile、deliverable-conventions、team-dispatch 等） |
| `USER-PROFILE.md` | `~/.dsh/USER-PROFILE.md` | 沉淀后的协作规则：语言、思路、偏好、硬性要求（v2 2026-12-19，52 条规则） |
| `profile-log.md` | `~/.dsh/profile-log.md` | 原始证据日志，一次一条，只追加 |
| （仓库根） | `~/.dsh/homelab` | 仓库软链，AGENTS.md / skills 用 `~/.dsh/homelab/...` 定位，clone 到哪都能用 |

`AGENTS.md`、skills、`USER-PROFILE.md`、`profile-log.md` 全部是**符号链接**；改仓库里的文件即生效。

## 安装

```bash
bash install/bootstrap.sh
```

脚本用**符号链接**安装，改仓库里的文件即生效；不需要重新安装。

## 新电脑怎么一模一样

1. 把仓库 clone 到任意目录（推荐 `~/Documents/Codex/mossdock-homelab`）：`git clone https://github.com/wzs2004/mossdock-homelab.git`
2. `bash install/bootstrap.sh` —— 装好 `~/.dsh/AGENTS.md`、`~/.dsh/USER-PROFILE.md`、`~/.dsh/profile-log.md`、`~/.dsh/homelab` 与全部 15+ 个 skill 软链（另会生成 `site.local.json`、渲染配置、检查 Docker）。
3. 需要人工补的（不在仓库）：按 `docs/SECRETS.md` 填各栈 `.env`、按 `docs/BACKUP.md` 挂 NAS 恢复数据、DS Bot 名册与群按 `docs/DS-BOT-TEAM.md` 建。装完运行 `bash scripts/deploy.sh`。
4. 验收：`ls -l ~/.dsh/` 有 4 个链接；`ls ~/.agents/skills/ | wc -l` 与 `skills/` 目录数一致。

## 改配置

直接改本目录下的文件并提交。注意：

- `~/.dsh/AGENTS.md` 在会话第一次请求时加载；改完**新开会话**才生效。
- 技能目录被 DSH 热扫描，改完下一次触发就会用新版本。

## 不放进来的东西

密钥、token、API key、SSH 私钥、DSH 的 `.credentials.yaml`、会话记录。这些按 `docs/SECRETS.md`
在新机器上重新生成或恢复。
