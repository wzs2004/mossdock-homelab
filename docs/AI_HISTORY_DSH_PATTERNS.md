# AI 历史挖掘 · DSH 子代理与其他 Workspace 深度补充（#W7）

> 执行者：Winnower｜时间：2026-12-23｜数据范围：[`/Users/a997/.dsh/sessions`](</Users/a997/.dsh/sessions>) 全量 4 个 bucket
> 分工边界：Sifter 负责 bot-workspace 的 owner 会话；本报告只统计 **subagent 会话（213）** 与 **其他 3 个 bucket（31）**，去重后共 **242 个会话**，不重复计入 Sifter 的 owner 统计。全 DSH 的 493 会话总数仅用于分母与工具统计口径说明。
> 证据纪律：所有数字由日志逐行计数得出；结论尽量配日期 + 会话标题 + session id 短码；「查到的」与「推断的」分开标注；不含任何 token/cookie/密钥或明文密码。

---

## 0. 复现抽取的方法记录

**数据源**：[`/Users/a997/.dsh/sessions`](</Users/a997/.dsh/sessions>) 下 `<bucket>/<session-id>/session.v4.jsonl.zstd`，每个会话一个 zstd 压缩 JSONL。

**关键发现（schema，查到的）**：
- `session` 行在文件第 1 行，字段 `createdAt` / `origin` / `parentSession` / `cwd` / `agentPreset`。`origin` 取 `subagent`（213 个）或省略/其他（owner，280 个）；subagent 的父会话由 `parentSession` 给出。
- `user/message` 数量不等于真实任务数：子代理会话的启动 prompt 存为 `user/message` 但 `data.source.kind` 非 `'user'`，真实人类输入才标 `data.source.kind='user'`。按此口径，其他 3 个 bucket 的 29 个 owner 会话共有真实人类消息 **189 条**（default-workspace 129 + im 60；a997 空会话 0）。本报告只把这些真实人类消息当偏好证据，不把子代理启动 prompt 当人类偏好。
- `session/title` 可多次出现（IM 会话随话题更新标题），取首条为初始标题、末条为最新标题。
- `subagent/descriptor` 提供 `label`（任务名）、`agentModel`、`agentProvider`。
- `tool/call` 的 `data.name` 为工具名；`tool/result` 的 `data.message.isError` 标失败，靠 `message.toolCallId` 与调用对齐。
- Code Mode / PTC：`tool/call` 里有 `run_code`，其内部子调用为 `tool/ptc-dispatch-start`（工具名）与 `tool/ptc-dispatch`（`isError`）。两层必须分开计数，否则会把嵌套调用重复算入「工具总调用」。
- `llm/retry` 的 `data.failure.code` 直接给出 `TIMEOUT` / `RATE_LIMIT` / `TRANSPORT` / `SERVER`。
- Mnemon 自动复核子代理的任务结果写在 `tool/call: mnemon_subagent_result` 的 `arguments` JSON 里（`{"requestId","result":{"action","summary"}}`），`action` 取 `created` / `added` / `skipped`。

**复现步骤（playbook 草案，查到的做法）**：
1. 用 Node v24.22.3 的 `node:zlib` `zstdDecompressSync` 解压；系统 `/opt/homebrew/bin/zstd` 不存在，无需安装，Python 3.9 标准库无 zstd。
2. 索引：[`/tmp/win_inventory.js`](/tmp/win_inventory.js) → [`/tmp/win_sessions.json`](/tmp/win_sessions.json)（493 会话索引：bucket、id、date、turns、origin、parentSession、title）。
3. 深度抽取：[`/tmp/win_extract.js`](/tmp/win_extract.js)（41 真实子代理任务完整 prompt/结果）、[`/tmp/win_idle.js`](/tmp/win_idle.js)（172 个 Idle review 的 action 与摘要）、[`/tmp/win_fail.js`](/tmp/win_fail.js)（工具错误与末条 assistant 回执）、[`/tmp/win_scope.js`](/tmp/win_scope.js)（按范围的工具/PTC/retry 聚合）、[`/tmp/win_other_msg.js`](/tmp/win_other_msg.js)（其他 3 bucket 的真实用户消息）。
4. **统计快照**：2026-12-23 21:39 建立索引时全库 493 个有效会话；统计过程中后台 Mnemon 自动复核又新建 4 个会话（`5fb9167e`、`83bf2a68` 两个 owner + `cc3936e0`、`d007ae38` 两个 subagent），未纳入本报告计数以避免口径漂移。收尾对当前 497 个 `.zstd` 文件（179880 行）复核：**0 解压错误、0 JSON 行解析错误**（子代理自身代码里的 JSON 语法错误另计，见 §1.5）。
5. 输出分类清单：[`/tmp/win_sub_tasks.txt`](/tmp/win_sub_tasks.txt)、[`/tmp/win_templates.txt`](/tmp/win_templates.txt)、[`/tmp/win_other_msgs.txt`](/tmp/win_other_msgs.txt)、[`/tmp/win_tasks_detail.json`](/tmp/win_tasks_detail.json)、[`/tmp/win_idle.json`](/tmp/win_idle.json)、[`/tmp/win_scope.json`](/tmp/win_scope.json)。这些临时文件在本机 `/tmp`，重启后可能清理；若需长期复用，应沉淀为 homelab 脚本（见 §3.3）。

**口径说明（推断）**：本范围 "242" = 213 subagent + 31 other3 − 2（default-workspace 的 2 个 subagent 同时在两类中）。owner 会话的详细分类由 Sifter 交付，本报告只在 §3 从协作机制角度引用全 DSH 模式。

---

## 1. subagent 委托任务、分工、模板与重复浪费

### 1.1 总量与分工（查到的）

213 个 subagent 会话 = **172 个自动记忆复核（Idle review）** + **41 个真实委托任务**。

| 类别 | 数量 | 时间 | 父会话 | 说明 |
|---|---|---|---|---|
| Mnemon Idle review 自动复核 | 172 | 2026-12-09 ~ 12-12、12-23 | 172 个互不相同的 `mnemon-review-owner-v1-*` | 每父会话只复核 1 次，无重复复核同一父会话；建索引时另有 1 个无 `session` 记录的 `mnemon-review-v1-d007ae38`，统计末尾才补齐，未计入 172 |
| ECM 刚度×衰老文献流水线 | 39 | 2026-11-30 ~ 12-04 | 单一 orchestrator `session-8a9ad1c9-9296-4bc9-865d-34cc308d939b` | 8 批筛选、11 批翻译、5 批核心发现、5 批数据提取、重判/校准/复盘 |
| 代码工程 | 2 | 2026-11-14 | 单一 orchestrator `session-dffab98b-fac5-4972-8eaf-12636106d739` | `69c94f83` econaudio 下载栈；`7858bdb7` 三扩展合并 |

模型分布（subagent/descriptor）：`deepseek-v4.1-flash` 181、`cc-switch-open-code-go` 179（其余为 agent preset 未标注/空）。两类分工清晰：**高频低延迟模型做大规模分片，主会话做规则设计、校准与汇总**（推断）。

### 1.2 Idle review 自动复核（查到的）

- 172 个结果：`created` 82、`skipped` 44、`added` 25、无 `mnemon_subagent_result` 回执 21。
- 工具极简：`mnemon_document_search` 179、`mnemon_subagent_result` 152、`mnemon_document_create` 95、`mnemon_runtime_memory` 24；PTC 子调用 0；失败 14（`mnemon_document_create` 12、`mnemon_subagent_result` 2）；retry 全为 `TIMEOUT` 14。
- 典型跳过理由：「已有文档覆盖，跳过」「现有 memory / 文档已包含该信息」等，说明去重路由在起作用，但 82 次 `created` 与 44 次 `skipped` 并存，仍有「先搜后建但判重口径不一」的风险（推断）。

### 1.3 41 个真实委托任务的主题分布（查到的）

| 主题 | 数量 | 证据（日期 · 标签 · 短码） |
|---|---|---|
| 学术文献英译中（文献批次） | 8 | 11-30 · 翻译文献批次1–8 · `0710d17f`/`643abcda`/`120c4e43`/`52e6ca5e`/`6949464c`/`af268fb5`/`290650d6`/`b2d0866a` |
| 翻译机制库批次 | 3 | 12-02 · 翻译机制库批次1–3 · `1b1ecd5e`/`40da5fcb`/`02bb1c0d` |
| RUBRIC 文献筛选批次1–8 | 8 | 12-04 · 筛选批次1–8 · `c345a06d`/`022d58ed`/`e078c6af`/`939bb947`/`52f25296`/`54a0d404`/`718e48cd`/`67ff1b14` |
| 提取结果数据 | 5 | 12-04 · 提取结果数据1–5 · `48741a96`/`83ce75a1`/`3e526fb8`/`197c07c5`/`2cf47f82` |
| 撰写核心发现 | 5 | 12-02 · 撰写核心发现1–5 · `3fd19d01`/`a3b1023b`/`e0bf7313`/`0b18f894`/`267c814d` |
| 重判（R1 放宽后） | 3 | 12-04 · 重判1–3 · `115172d4`/`cf054527`/`0afed621` |
| 筛选复核/复盘 | 1 | 12-04 · 复核复盘批次 · `7ee51d4e` |
| 筛选校准与后续 | 2 | 12-04 · 校准测试 `20abccb1`、筛选第二批 `80ab8c00` |
| 归纳筛选逻辑 | 2 | 12-04 · 归纳筛选逻辑1/2 · `68df3abb`/`dce98081`（双人独立归纳 6 条规则） |
| RUBRIC 校准复核 | 1 | 12-04 · 校准复核 `7ec2c5d2` |
| 压缩过长核心发现 | 1 | 12-02 · 压缩过长核心发现 `fbb9107c` |
| 代码：econaudio 下载栈 | 1 | 11-14 · `69c94f83` |
| 代码：Chrome 三扩展合并 | 1 | 11-14 · `7858bdb7` |
| Idle review 自动复核 | 172 | 12-09~12-23 · 见 §1.2 |

**共 14 个独立主题，没有第 15 个独立主题**（若按 Idle review 的处理动作拆分为 created/added/skipped/无回执，可细分为 17 行，但那是处理结果而非工作主题）。

### 1.4 分工与任务模板（查到的）

**典型分工链（ECM 流水线，推断自任务时间与 DONE 回执）**：
1. `归纳筛选逻辑1/2` 两人独立从样本归纳 RUBRIC → `校准测试` + `校准复核` 用 12 条标注样本修订 R1/R2 →
2. `筛选批次1–8` 把 587 条（74×7 + 69）分成 8 片并行筛选，每个只回 `DONE <批次> <keep>/<总数>` →
3. R1 放宽后 `重判1–3` 对 368 条（123+123+122）重跑 + `筛选第二批` + `复核复盘批次` →
4. `翻译文献批次1–8`（29/29/29/29/29/29/29/27 篇）与 `翻译机制库批次1–3`（22/22/21 条）→
5. `撰写核心发现1–5`（37×5 篇）→ `提取结果数据1–5`（37×5 篇）→ `压缩过长核心发现`（42 条）。

**统一任务模板（查到的 6 个要素）**：
1. 角色与工作目录：如「你是文献筛选员…工作目录 `/tmp/search3`」。
2. 读输入 JSON（常为 `/tmp/search3/*.json`、`/tmp/sum/*.json`），明确字段含义。
3. 严格输出契约：规定输出 JSON 路径、每个字段名、枚举值、字数上限（如「核心发现每条 40–60 汉字，四段式」「提取定量数据每条 ≤80 字」）、禁止项（「不编造、不确定填 null/需全文」）。
4. 自检：用 `python` 写文件并 `json.load` 校验条数与字段。
5. 极简回执：`DONE <批次> <keep>/<总数>` 或 `DONE <批次> <条数>`，便于主会话汇总而不回灌长文本。
6. 固定尾部声明："Your final answer is delivered automatically if your parent is still online..."（所有 41 个任务 prompt 均带此句）。
    代表原文见 [`/tmp/win_templates.txt`](/tmp/win_templates.txt)：`022d58ed`（筛选）、`0afed621`（重判）、`68df3abb`（归纳筛选逻辑）、`0b18f894`（核心发现）、`197c07c5`（提取数据）、`0710d17f`（英译中）。

### 1.5 重复、返工与失败浪费（查到的）

- **49 次 LLM retry 集中在 15/41 个任务**，其中筛选 8 批合计 34 次（5+5+4+4+3+4+5+4），撰写核心发现 5 批各 1 次，压缩核心发现 1 次；12/41 个任务出现工具错误。
- **同一解析错误重复 5 次**：`SyntaxError: Unterminated string in JSON at position 2034 (line 1 column 2035)` 出现在筛选批次4/5/6/7/8（`939bb947`/`52f25296`/`54a0d404`/`718e48cd`/`67ff1b14`），说明上游生成的输入文件存在同一处坏 JSON，未在分发前统一校验，导致每个分片各自撞墙（推断：应由主会话在分片前做一次全量 JSON 校验）。
- **参数契约错误重复**：`Error: invalid arguments: missing required property "description"` 出现在 `02bb1c0d`、`3fd19d01`、`40da5fcb`；`Error: code run failed (exception): Expected ',', got 'ident' File sandbox: danger-full-access.` 出现在 `02bb1c0d`、`0710d17f`；`Unterminated regexp literal` 出现在 `af268fb5`；`SyntaxError: Unexpected token '.'` 出现在 `e0bf7313`。均指向 `run_code` 内的 JS/JSON 构造失误（推断）。
- **规则变更引发全量重跑**：首批 8 批筛选 keep 仅 10 条（5/0/1/0/0/2/1/1，共 587 条），`筛选第二批` 0/27，`校准测试` 4/12；R1 放宽后 `重判1–3` 又对 368 条重判，仅增 5 条（0/3/2）。这是「先大规模并行、后改纳入标准、再重判」造成的典型返工（查到的；**具体重叠条数无法核实**——`/tmp/search3`、`/tmp/sum`、`/tmp/sum2`、`/tmp/tr` 已不存在，从会话日志不能证明重判集合与首批集合的重叠比例）。
- **校准/归纳阶段确实并行了两人独立判断**（`归纳筛选逻辑1/2`），这部分不是浪费而是交叉验证（推断）。

---

## 2. 其他 3 个 bucket 的会话内容、主题与偏好

### 2.1 im（3 个会话，均为 `cwd=/Users/a997/.dsh/im`；2 个 `team/mode enabled`）

| 会话 | 日期 | 标题 | turns / 真实用户消息 | 内容与主题 |
|---|---|---|---|---|
| `session-19d41b0e` | 11-20 | iMessage · Hello | 2 / 2 | 连通性测试（"Hello""现在呢"） |
| `session-2b8ca166` | 11-20 | 微信 · 测试 → 微信 · 优化思考速度与插件配置 | 17 / 22 | ① 插件选择以解决"过度思考/回复慢"；② 问 iOS 版 DSH remote 与更新规划；③ 微信接入 bot/IM 插件、同时用经典 agent 与 bot 模式、新增机器人；④ 从微信操作其他工作区任务 |
| `session-6bbd97f3` | 11-21 | 微信 · 把这个 dsbot 这个插件给删了吧也不太好用 | 39 / 36 | ① 删除 dsbot 插件；② 经济学人/国家地理/大西洋月刊等完整有声版音频抓取与章节对齐；③ Zotero「独秀元数据」插件的 AI 批量匹配、OCR 去除、WebDAV 下载与同步报错排查；④ 荒野大镖客2 故事模式攻略网站；⑤ 向 homelab 仓库提交 |

（查到的；含密码占位符与明文密码的消息内容已脱敏，不在本报告摘录。）

### 2.2 default-workspace（27 个会话：owner 25 + subagent 2，11-12 ~ 11-21）

按主主题互斥归类（查到的，合计 27）：

| 主主题 | 数量 | 会话短码（日期） |
|---|---|---|
| A. Audiobookshelf / 有声书 / 转写 / Chrome 扩展 / econaudio | 13 | `5af06b8c`(11-12)、`5cd5c23a`(11-12)、`8b60afd1`(11-13)、`69c94f83`(11-14)、`7858bdb7`(11-14)、`18331ff5`(11-14)、`71fc78ec`(11-14)、`d88ea44f`(11-14)、`dffab98b`(11-14)、`e4002d6e`(11-14)、`c93e992f`(11-15)、`5e1adc56`(11-16)、`840f34ac`(11-15) |
| B. IPv6 / 域名 / WebDAV / 网络排障 / iPhone 远程控制 | 6 | `47f5fdbc`(11-12)、`5cb66b33`(11-14)、`7674e659`(11-13)、`046e0f4f`(11-14)、`f3bb9a5c`(11-15)、`3c4e3196`(11-21) |
| C. 模型 / API / 成本 / 插件市场 / 工具链 | 6 | `cd2f82dd`(11-12)、`63acf377`(11-14)、`2be339cb`(11-20)、`64e4482f`(11-21)、`53f5e7e8`(11-21)、`913c3a97`(11-21) |
| D. 文献综述 | 1 | `3a3e9b17`(11-15)：按 Zotero「材料基质刚度对细胞衰老的影响」写 5000 字综述，语言尽量简单，带尾注与参考文献 |
| E. 空会话（无用户消息） | 1 | `9e478c2f`(11-21) |

### 2.3 a997（1 个会话）

`session-88b6c0df-b9c`(11-21)：0 turns、0 用户消息、仅 5 行初始化记录，无内容可提炼（查到的）。

### 2.4 可提炼的新偏好 / 与已有不同的偏好（查到的；对照 [`/Users/a997/.dsh/USER-PROFILE.md`](/Users/a997/.dsh/USER-PROFILE.md) v2）

USER-PROFILE v2 已覆盖：短句高信息密度、进度条+ETA、可点击链接、Excel 模板、主检 PubMed+WoS、经验沉淀 homelab 等。**以下是本范围新出现或口径更细的**：

1. **明确反对「过度思考」与长时间静默，要求快而准、不降智商**：「不要过度思考，直接解决问题」(11-15 `c93e992f`)、「不要过度思考，快一点解决」(11-16 `5e1adc56`)、「不要回复那么慢以及思考那么多没关系的问题」「卸了，你觉得哪个好就用哪个，但是不要降低智商，我只是有思考的少一点快一点」「不用 low 了就保持默认的就行了」(11-20 `2b8ca166`)、「别磨磨唧唧的直接解决问题」(11-14 `dffab98b`)、「思考很多很多然后操作很多步骤之后也不回个消息报告一下」(11-21 `64e4482f`)。**与已有条款的差异**：已有"进度条+ETA"是交付格式，这里是**对思考量与中间静默的明确禁令，并明确拒绝降到 low 档**（查到的）。
2. **硬盘健康优先于内存占用与访问速度**（11-14 `71fc78ec`）：「我其实不关心内存到底占用多少…主要关心的是硬盘的健康状态…至于访问速度，我其实没有那么在意，只要差不多就行」；据此选择机械硬盘休眠与保留策略（查到的）。
3. **UI/面板要极简，但必须显示任务进度与报错**（11-14 `71fc78ec`「面板别弄得太复杂，简单清晰明了一点…显示进度条和报错」；11-13 `8b60afd1`「最好能给我一个进度条和结果显示，如果有报错的话也显示一下」）——与"进度条"习惯同源，但延伸到**自建插件/面板的验收标准**（查到的）。
4. **拒绝方案列表中的次优项，先穷举全网/GitHub 资源**（11-21 `6bbd97f3`「不要 2，你找找全网以及 github 或者什么任何网站上有没有可用的资源」；同会话「找找别的」「不要 2」反复出现）——比"先研究再回答"更具体：**不要把预设选项当作穷举替代**（查到的）。
5. **明确排除特定远程/协作路线**：「Tailscale 已经删了，之后我也不希望使用它」(11-12 `5cd5c23a`)、「我不想用 im 集成」「就用 web 这个方案吧，帮我弄好然后告诉我现在我手机怎么连」「我不用控制 codex 了，就控制 deepseek harness 就行」(11-21 `53f5e7e8`)；但 11-20 `2b8ca166` 又要求配置微信 IM 接入 bot。**冲突/分层（推断）**：不是一概拒绝 IM，而是拒绝"IM 作为远程控制主通道"，更偏好 iPhone Web 端控制 DSH。
6. **转写文本的具体排版口径**（11-14 `71fc78ec`）：「一句整体的话断，话说完了、说到句号了再断，说到逗号尽量不要断」「数字都用阿拉伯数字，大小写保持统一」（查到的，特定工作流偏好）。

---

## 3. 全 DSH 工作流程模式与 skill/自动化建议

> 说明：按分工，owner 会话的逐条统计由 Sifter 交付；以下是从**我实际读到的 242 个会话 + 493 会话工具元数据**归纳出的协作模式，「建议」部分标注为推断。

### 3.1 已稳定运行的工作流（查到的）

| 模式 | 证据 | 现状 |
|---|---|---|
| **单 orchestrator + 无状态并行分片** | `session-8a9ad1c9` 一个父会话派生 39 个子代理，按批次并行，文件放 `/tmp/search3`、`/tmp/sum`、`/tmp/sum2`、`/tmp/tr`，统一 `DONE` 回执 | 规模最大、最可复用；但输入未做统一校验前就分片（见 §1.5） |
| **双人独立归纳 + 校准复核** | `归纳筛选逻辑1/2`、`校准测试`、`校准复核`（12-04） | 规则类任务先交叉验证再铺开，值得推广 |
| **自动记忆复核（Idle review）** | 172 个 `mnemon-review-owner-v1-*` 父会话各派生 1 个，工具固定 4 个、无 PTC；`created` 82 / `skipped` 44 / `added` 25 | 已是常态化后台自动化，但 `TIMEOUT` 14、创建 12 次 `mnemon_document_create` 报错 |
| **homelab / Docker / 边缘栈运维** | default-workspace 11-12~11-15 的 A/B 类共 19 个会话；IPv6、WebDAV、Caddy、NAS 硬盘寿命、Immich/Audiobookshelf | 已有 `homelab-ops`、`dsh-ops` skill 覆盖，但用户偏好（硬盘健康优先、极简面板）需补进文档 |
| **文献检索—筛选—翻译—提取—综述** | `session-3a3e9b17` + 39 个文献子代理 | 已有 `literature-workflow`、`zotero-literature-matrix`；RUBRIC 迭代与 8 批分片的具体命令值得沉淀 |
| **IM 远程控制与 Bot 模式** | im 3 会话，2 个 `team/mode enabled`；微信/iMessage 发起、操作其他工作区 | 尚未见专门 playbook |

### 3.2 工具层的两个事实（查到的）

- `run_code` 是核心包装器：全 DSH 4720 次 `tool/call: run_code`，其下 7490 次 `tool/ptc-dispatch`；在子代理中 `run_code` 649 次、PTC 839 次（bash 483、write 243、read 100）。
- **错误最集中的也是这一层**：`run_code` 152 次 `isError` + `bash` 173 次（138 外层 + 35 PTC）+ `web_fetch` 88 次（53 + 35）。`llm/retry` 共 345 次：`TIMEOUT` 230、`RATE_LIMIT` 64、`TRANSPORT` 50、`SERVER` 1。大量 retry 属于供应商超时/限流，而非逻辑错误（推断）。

### 3.3 建议沉淀的 skill / 自动化（推断，按优先级）

1. **`batch-parallel-pipeline`（新 skill，高优先）**：把「主会话先合并输入并做全量 JSON 校验 → 按固定条数切分 → 统一六要素 prompt 模板 → 子代理只回 `DONE <批次> <计数>` → 主会话聚合校验条数」写成可执行 playbook；明确"规则未冻结前不得铺开 8 批"，避免 §1.5 的 49 次 retry 与 R1 重判。可挂到现有 `team-dispatch` 或独立成 skill。
2. **扩展 `literature-workflow`（中优先）**：补入本范围实测的 RUBRIC 6 条规则、校准 12 条样本、`校准测试→校准复核→8 批筛选→放宽重判` 的顺序，以及「摘要缺失标需全文」「皮肤弹性/脉搏波速度/水凝胶递药」等已确认误判来源。
3. **扩展 `homelab-ops`（中优先）**：补入用户已表态的运维约束——机械硬盘健康优先于内存与速度、Tailscale 不复用、极简面板 + 进度条与报错、转写整句断句与阿拉伯数字口径。
4. **`im-remote-ops`（新 playbook，低优先）**：记录微信/iMessage 接入 bot、team/mode 开启、从手机操作其他工作区、iPhone Web 控制方案（偏好 Web 而非 IM 主通道）。
5. **Idle review 去重强化（自动化改进，低优先）**：`skipped` 44 与 `created` 82 并存且 12 次创建报错，建议在复核子代理模板中加「先列已有文档标题并逐条比对再决定 create/update」的硬步骤。
6. **经验沉淀本身**：按 `user-profile` skill 把 §2.4 的新偏好写入 [`/Users/a997/.dsh/homelab/agent/profile-log.md`](/Users/a997/.dsh/homelab/agent/profile-log.md) 并在第 2 次出现时并入 [`/Users/a997/.dsh/USER-PROFILE.md`](/Users/a997/.dsh/USER-PROFILE.md)（本任务未改动这些文件，留给 Chief 决策）。

---

## 4. 新发现的、与已有记录不同的用户偏好

汇总见 §2.4 的 6 条；**最值得写进 USER-PROFILE 的是第 1 条**（明确禁止过度思考与静默、不降智商且拒绝 low 档，已在 11-14 / 11-15 / 11-16 / 11-20 / 11-21 至少 5 个会话重复出现，跨 default-workspace 与 im 两个 bucket）。第 2、5 条属于特定硬件与通道的 durable 决策，第 3、4、6 条属于交付/流程口径。

---

## 5. 工具使用频次与失败工具 Top 10

口径：`tool/call` 为外层工具调用，`tool/ptc-dispatch` 为 `run_code` 内的 Code Mode 子调用；「合并」为两者相加（同一物理调用的嵌套展示，故只用于排失败热点，不与外层总数混算）。全 DSH 493 会话。

### 5.1 工具调用 Top 10

| 排名 | 外层 `tool/call`（共 21947） | 次数 | PTC 子调用（共 7490） | 次数 |
|---|---|---|---|---|
| 1 | bash | 12376 | bash | 3594 |
| 2 | run_code | 4720 | write | 1328 |
| 3 | group_relay | 569 | job_output | 757 |
| 4 | read_image | 506 | edit | 585 |
| 5 | read | 366 | cua | 370 |
| 6 | job_output | 331 | read | 261 |
| 7 | write | 326 | web_fetch | 151 |
| 8 | delegate_work | 288 | advanced_search | 95 |
| 9 | web_fetch | 270 | read_image | 60 |
| 10 | edit | 214 | web_search | 48 |

### 5.2 失败工具 Top 10（查到的）

| 排名 | 工具 | 外层 isError | PTC isError | 合并失败 |
|---|---|---|---|---|
| 1 | bash | 138 | 35 | **173** |
| 2 | run_code | 152 | 0 | **152** |
| 3 | web_fetch | 53 | 35 | **88** |
| 4 | cua | 0 | 28 | **28** |
| 5 | delegate_work | 21 | 0 | **21** |
| 6 | web_search | 17 | 0 | **17** |
| 7 | multi_search | 11 | 2 | **13** |
| 8 | mnemon_document_create | 12 | 0 | **12** |
| 9 | apply_patch | 12 | 0 | **12** |
| 10 | edit | 4 | 8 | **12** |

- 全 DSH 失败合计 625（外层 492 + PTC 133）；`llm/retry` 345：`TIMEOUT` 230 / `RATE_LIMIT` 64 / `TRANSPORT` 50 / `SERVER` 1。
- 我的范围 242 会话：外层 6044、PTC 1718、合并失败 111、retry 91（RATE_LIMIT 34、TIMEOUT 33、TRANSPORT 24）。其中 subagent 213 会话：失败 27（`run_code` 13、`mnemon_document_create` 12、`mnemon_subagent_result` 2），retry 63（RATE_LIMIT 34、TIMEOUT 20、TRANSPORT 9）。
- 读数提醒（推断）：`bash` 失败多来自命令退出码与环境/网络问题，`web_fetch` 是外部站点不可达，`run_code` 多为本地 JS/JSON 语法与参数契约错误——三者改进方式不同，不应合并优化。

---

## 6. 局限与缺口（查不到的，明确说明）

1. **重判与首批筛选的分片重叠无法核实**：`/tmp/search3`、`/tmp/sum`、`/tmp/sum2`、`/tmp/tr` 已被清理，会话日志只保留每批的 keep 计数与 prompt，不含输入记录 ID 列表，故「R1 放宽带来的实际重复处理条数」只能给出上界（587 + 368 + 27 + 12 ≈ 994 次判断），不能给出精确重叠率。
2. **owner 侧会话未逐条分析**：按 Chief 分工由 Sifter 承担；§3 的全 DSH 模式仅基于可验证的子代理侧证据与 493 会话工具元数据，不宣称覆盖 owner 的逐会话主题。
3. **Mnemon Idle review 的 21 个无回执会话**：有 `mnemon_document_search` 与 `mnemon_runtime_memory` 调用，但未出现 `mnemon_subagent_result`，无法从日志判定是复核后无需记录还是子代理中断（14 次 TIMEOUT retry 提示后者可能占一部分，属推断）。
4. **临时脚本与清单位于 `/tmp`**（`/tmp/win_*.js`、`/tmp/win_*.json`、`/tmp/win_*.txt`），非持久化资产；若团队要复用抽取流程，应把 [`/tmp/win_inventory.js`](/tmp/win_inventory.js)、[`/tmp/win_scope.js`](/tmp/win_scope.js) 整理进 homelab 脚本目录（本任务按要求未新增其他文件）。
