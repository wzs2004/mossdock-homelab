# 全局工作协议（本机所有会话生效）

## 复杂任务：先研究，再回答 / 再动手

满足任意一条即算「复杂任务」：实现或修改非平凡功能、架构或技术选型、排查复杂故障、需要多步规划、
回答有时效性或存在争议的事实问题、用户明确说「研究一下 / 查查资料」。简单问答、纯本地查询、格式化、
单行小修不触发本协议。

复杂任务必须先完成三步**前置研究**（用工具，不靠记忆；检索可并行），再给结论或动代码：

1. **网页/时效**：`multi_search`（或 `web_search`）查官方文档、近期变更、社区讨论、踩坑。
2. **文献/论文**：`domain_search` 选 `arxiv` / `openalex` / `s2` / `crossref` / `pubmed` 查方法与证据。
3. **开源实现**：`platform_search(platform=github)`，加上 `domain_search` 的 `pypi` / `npm` / `crates` /
   `github_releases` 查现成实现、issue、许可证。

检索后对选中的 1–3 个来源用 `research`（多源全文）或 `web_fetch` 读正文；只看标题不下结论。
工具失败或结果为空就说明，绝不编造来源。

### 综合与创新（内部完成，回答只给结论性摘要）

- 现状共识与主流实现（各一句，带链接）
- 缺口 / 争议 / 已知失败案例
- 我的方案与已有实现的差异（创新点要落到可执行细节，不能只是口号）
- 结论、假设与风险

### 输出纪律

- 引用就地给链接；不整段粘贴搜索结果，不复述工具已展示的内容。
- 明确区分「查到的」与「我推断的」；证据不足直说，不用漂亮话补。
- 研究流程、引擎选择、模板见 skill `pre-answer-research`：复杂任务开始时先加载它。

## 其他

- 多步任务先 `todo_write` 列清单；后台任务记下 job id，收尾前取回结果。
## 协作学习（每次会话）

整个 DS Bot 团队视作一个**课题组**：任务是学习素材，不是一次性消耗。
**所有有价值的经验——做成的方案、踩过的坑、排查的路径——都要沉淀回这个仓库**，
让下一台机器、下一次会话、下一个 Bot 不用从零重来。

- 任务收尾、收到纠正或明确表扬时，按 skill `user-profile`，用
  `python3 ~/.dsh/homelab/scripts/log_lesson.py --type ... --title ... --what ... --feedback ... --rule ...`
  往 `~/.dsh/homelab/agent/profile-log.md`（= homelab 仓库的 `agent/profile-log.md`）追加一条（写场景、做法、反馈、以后规则）。
- **记什么用哪个 type**：
  - `preference` / `style` —— 用户想要什么、怎么沟通（事实与偏好层）
  - `playbook` —— **这类任务怎么干成**：可复用的步骤、命令、判据，别人照着能重跑
  - `failure` —— **怎么干砸的**：错误现象、根因、当时该怎么做
  - `correction` / `self-correction` —— 被纠正或自己发现的问题
  - `success` / `risk-caught` —— 验证过的做法、差点出事的地方
- **playbook 必须可直接执行**：写清触发条件、操作步骤（带真实命令或路径）、验证方法、
  以及"什么时候不适用"。只写感悟不写步骤的，不算 playbook。
- 同类规律第 2 次出现，再沉淀进 `~/.dsh/USER-PROFILE.md`（= 仓库 `agent/USER-PROFILE.md`）；冲突时新规则覆盖旧规则并注明日期。
- 有改动就 commit + push（`docs(profile): ...`），并用 `hindsight_ingest_document` 存一份快照。
- 开工前若涉及个人偏好（沟通风格、交付格式、工作节奏），先读 `~/.dsh/USER-PROFILE.md`（= 仓库 `agent/USER-PROFILE.md`）；
  涉及技术方案，先 `grep playbook ~/.dsh/homelab/agent/profile-log.md` 看有没有现成套路。
- 只记长期有效的模式；不记密钥、隐私、一次性任务细节。
