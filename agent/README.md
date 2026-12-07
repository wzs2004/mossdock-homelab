# agent/ — 这台机器的 AI 工作配置

这里保存 DSH（DeepSeek Harness）的全局工作配置，换电脑时由 `install/bootstrap.sh` 自动装回：

| 文件 | 安装到 | 作用 |
|---|---|---|
| `AGENTS.md` | `~/.dsh/AGENTS.md` | 全局协议：复杂任务先搜网页/文献/开源项目，学习总结创新后再回答 |
| `skills/pre-answer-research/`（在仓库根 `skills/`） | `~/.agents/skills/pre-answer-research/` | 上述协议的可执行手册（检索引擎、深度分档、总结模板） |
| `skills/user-profile/`（在仓库根 `skills/`） | `~/.agents/skills/user-profile/` | 协作学习循环：日志 → 画像 → 推送 → 记忆 |
| `USER-PROFILE.md` | 只读引用（不安装） | 沉淀后的协作规则：语言、思路、偏好、硬性要求 |
| `profile-log.md` | 只读引用（不安装） | 原始证据日志，一次一条，只追加 |

## 安装

```bash
bash install/bootstrap.sh
```

脚本用**符号链接**安装，改仓库里的文件即生效；不需要重新安装。

## 改配置

直接改本目录下的文件并提交。注意：

- `~/.dsh/AGENTS.md` 在会话第一次请求时加载；改完**新开会话**才生效。
- 技能目录被 DSH 热扫描，改完下一次触发就会用新版本。

## 不放进来的东西

密钥、token、API key、SSH 私钥、DSH 的 `.credentials.yaml`、会话记录。这些按 `docs/SECRETS.md`
在新机器上重新生成或恢复。
