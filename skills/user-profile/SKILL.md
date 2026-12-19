---
name: user-profile
description: 每次任务收尾或收到纠正/表扬后，把用户的语言、思路、偏好与经验沉淀进 homelab 仓库的 agent/USER-PROFILE.md 与 agent/profile-log.md，并推送、ingest 到 Hindsight。Use when the user says 记住/以后都这样/你错了/这次做得好，after delivering a nontrivial task, or before starting work that depends on personal preferences (沟通风格、交付格式、工作节奏). 触发词：记住、写进记忆、以后都、你错了、做得好、复盘、总结经验。
---

# 用户画像：持续学习循环

目标：让每一次协作都变成下一次的默认值。两层文件，一个循环。

## 何时触发

- 每次任务收尾（哪怕没被纠正）。
- 用户纠正你、或明确表扬。
- 用户说「记住」「以后都这样」「写进记忆」。
- 开工前需要个人偏好时：先读 `~/.dsh/USER-PROFILE.md`（= 仓库 `agent/USER-PROFILE.md`），再动手。

## 两层结构（别混）

| 文件 | 作用 | 写法 |
|---|---|---|
| `~/.dsh/homelab/agent/profile-log.md` | 原始证据，一次一条 | 只追加，不改写 |
| `~/.dsh/USER-PROFILE.md`（= 仓库 `agent/USER-PROFILE.md`） | 沉淀规则 | 证据 ≥2 次才升级；冲突注明覆盖 |

## 循环步骤

1. 定位仓库：`~/.dsh/homelab`（bootstrap 装的软链；等价于 clone 位置，通常是 `~/Documents/Codex/mossdock-homelab`）。找不到就写 `~/.dsh/profile-log.md` 并提醒同步。
2. 判定事件类型：correction / self-correction / risk-caught / success / preference / style。
3. 追加原始日志：

       python3 ~/.dsh/homelab/scripts/log_lesson.py --type correction --title '标题' \
           --what '我做了什么' --feedback '用户反馈/结果' --rule '以后怎么做'

4. 沉淀：同类规律第 2 次出现，改 USER-PROFILE.md 对应小节，并在变更记录里写日期与来源。
5. 推送：

       git add agent/ scripts/log_lesson.py
       git commit -m 'docs(profile): <这次沉淀了什么>'
       git push

6. 记忆：用 hindsight_ingest_document 存一份快照，标题带版本号，正文只放新增/变更的规则。

## 写法要求

- 规则必须可执行：写「下次遇到 X 先做 Y」，不写「用户喜欢清晰」。
- 不迎合：一次表扬不等于成功证据；也不要为显得在学而编经验。
- 每次最多 3 条，宁缺毋滥。
- 不记录：密钥、隐私、一次性任务细节。

## 反模式

- 把「用户没反对」当认可。
- 只写日志、从不改画像（日志会变成垃圾桶）。
- 改了不推送、不同步，下一次仍在旧规则上犯错。
- 用一次事件改写长期规则。
