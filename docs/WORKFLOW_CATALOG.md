# 工作流目录（Workflow Catalog）

> 盘点日期：2026-12-23。范围：仓库 [mossdock-homelab](/Users/a997/Documents/Codex/mossdock-homelab) 的 `skills/`、`scripts/`、本机已安装的 skills 与 LaunchAgents。  
> 口径：**“仓内”只认本仓库文件；“已装”指本机 `~/.agents/skills` 下的条目；“文述”指只写在文档、未找到实现。** LaunchAgent 只核对了 plist 文件存在与内容，未验证 launchd 运行状态。

## 0. 一句话结论与找入口

仓库已经有 **15 个工作流 skill、43 个可执行脚本（另有 1 个 JSON 数据文件）、14 个启用的 LaunchAgent**。真正的流程不只在仓库里：团队共享能力（文献筛选、插件兼容修复、负载派工、模型提示词档、verified-work）和部分自动化实现仍在仓库外，这是迁移时最先补的东西。

| 我现在要做什么 | 先读这个 |
|---|---|
| 调研、选型、争议事实、技术方案 | [pre-answer-research](/Users/a997/Documents/Codex/mossdock-homelab/skills/pre-answer-research/SKILL.md) |
| 文献检索、筛选、入库、附件 | [literature-workflow](/Users/a997/Documents/Codex/mossdock-homelab/skills/literature-workflow/SKILL.md) |
| Zotero 分类树 → 文献汇总表 | [zotero-literature-matrix](/Users/a997/Documents/Codex/mossdock-homelab/skills/zotero-literature-matrix/SKILL.md) |
| 把 Zotero 书做成学习网页 | [zotero-book-study](/Users/a997/Documents/Codex/mossdock-homelab/skills/zotero-book-study/SKILL.md) |
| 名词解释、简答题 | [definition-extraction](/Users/a997/Documents/Codex/mossdock-homelab/skills/definition-extraction/SKILL.md)、[short-answer-generation](/Users/a997/Documents/Codex/mossdock-homelab/skills/short-answer-generation/SKILL.md) |
| MarginNote 与学习站同步 | [marginnote-sync](/Users/a997/Documents/Codex/mossdock-homelab/skills/marginnote-sync/SKILL.md) |
| 给老师/用户的文档、表格 | [deliverable-conventions](/Users/a997/Documents/Codex/mossdock-homelab/skills/deliverable-conventions/SKILL.md) |
| 批量下载网页、PDF、杂志 | [web-download](/Users/a997/Documents/Codex/mossdock-homelab/skills/web-download/SKILL.md) |
| homelab、NAS、容器、换机 | [homelab-ops](/Users/a997/Documents/Codex/mossdock-homelab/skills/homelab-ops/SKILL.md) |
| DSH 插件、超时、进程故障 | [dsh-ops](/Users/a997/Documents/Codex/mossdock-homelab/skills/dsh-ops/SKILL.md) |
| 换 Bot 模型、选型、带教 | [dsbot-model-routing](/Users/a997/Documents/Codex/mossdock-homelab/skills/dsbot-model-routing/SKILL.md) |
| 多人派活、群聊里只有主持人在干 | [team-dispatch](/Users/a997/Documents/Codex/mossdock-homelab/skills/team-dispatch/SKILL.md) |
| 收尾沉淀偏好、复盘经验 | [user-profile](/Users/a997/Documents/Codex/mossdock-homelab/skills/user-profile/SKILL.md) |
| 交付前、改完后自检 | [verification-habits](/Users/a997/Documents/Codex/mossdock-homelab/skills/verification-habits/SKILL.md) |
| Hindsight 项目记忆 | [hindsight-coding-agent](/Users/a997/.agents/skills/hindsight-coding-agent/SKILL.md)（未入仓） |

## 1. 盘点口径与总数

| 项目 | 实测数量 | 说明 |
|---|---:|---|
| 仓库内 `skills/*/SKILL.md` | 15 | 每个 skill 一个目录，另有各自 `scripts/` |
| `~/.agents/skills` 软链 | 15 | 指向仓库 15 个 skill |
| 未入仓但已安装的 skill | 1 | `hindsight-coding-agent`，是真实目录，不是到仓库的软链 |
| `scripts/` 文件 | 44 | 37 个 `.py`、6 个 `.sh`、1 个 `cws-items.json`；其中 43 个可执行脚本 |
| 启用的自定义 LaunchAgent | 14 | 还有 1 个 `local.economist.learning.weekly.plist.disabled` 未计入 |
| [DS-BOT-TEAM.md](/Users/a997/Documents/Codex/mossdock-homelab/docs/DS-BOT-TEAM.md) §7 记名的共享 capability/skill | 5 | 另有团内共享能力（见 §6 G1）也不在仓库；本条不是完整计数 |

计数来源（2026-12-23 实测）：`find skills -maxdepth 2 -name SKILL.md | wc -l` = 15；`ls scripts | wc -l` = 44；`find ~/.agents/skills -maxdepth 1 -type l | wc -l` = 15；[LaunchAgents](/Users/a997/Library/LaunchAgents) 下启用的自定义 plist 逐个数为 14。

## 2. 总表一：Skill（15 个仓内 + 1 个仓外）

“入口”均指该 skill 的 `SKILL.md`。命令默认在仓库根执行；**skill 目录内自带的脚本不是仓库根的 `scripts/`**，照抄前先确认路径（见 §6 G3）。

| ID | 流程名 | 何时触发 | 入口 | 主要命令/工具 | 产物或落点 | 备注 |
|---|---|---|---|---|---|---|
| S01 | 前置研究 | 复杂任务、技术选型、有时效/争议问题 | [pre-answer-research](/Users/a997/Documents/Codex/mossdock-homelab/skills/pre-answer-research/SKILL.md) | `multi_search`/`web_search` → `domain_search` → `platform_search` → `research`/`web_fetch` | 回答或方案，附证据；不默认落文件 | 先查本地 playbook 和既有文档 |
| S02 | 文献工作流 | 文献检索、筛选、Zotero 入库、附件 | [literature-workflow](/Users/a997/Documents/Codex/mossdock-homelab/skills/literature-workflow/SKILL.md) | PubMed E-utilities、WoS 导出、Zotero 本地 API / MCP；无统一 CLI | 筛选结果、DOI 清单、Zotero 条目与附件 | 部分步骤引用的脚本/共享 skill 不在仓内 |
| S03 | 名词解释抽取 | 从教材 PDF 抽术语定义 | [definition-extraction](/Users/a997/Documents/Codex/mossdock-homelab/skills/definition-extraction/SKILL.md) | `skills/definition-extraction/scripts/extract_definitions*.py` | `definitions.json`、候选冒号句 JSON | 推荐先跑 v1 看样本，v2/v3 是按需升级 |
| S04 | 简答题生成与复核 | 自动出简答题或复核 LLM 简答题 | [short-answer-generation](/Users/a997/Documents/Codex/mossdock-homelab/skills/short-answer-generation/SKILL.md) | `python3 scripts/gen_shorts.py --slug all --workers 3`；`python3 scripts/build_quiz.py` | `shorts.json`、`quiz.json`、生成报告 | 证据必须逐字落在教材；gold-set 是 AI 抽检 |
| S05 | Zotero 文献汇总表 | 某分类树下文献做一张表 | [zotero-literature-matrix](/Users/a997/Documents/Codex/mossdock-homelab/skills/zotero-literature-matrix/SKILL.md) | `skills/zotero-literature-matrix/scripts/build_matrix_xlsx.py`（参数见脚本） | `.xlsx`：说明 + 汇总，21 列 | 旧样式规则与新版交付约定有冲突 |
| S06 | Zotero 书 → 学习网页 | 把书做成可背诵的网页 | [zotero-book-study](/Users/a997/Documents/Codex/mossdock-homelab/skills/zotero-book-study/SKILL.md) | `skills/zotero-book-study/scripts/build_study_site.py`（参数见脚本） | `lr/study/<slug>/index.html`、`toc.js`、`books.json` | 目录三级级联抽取；需用户确认 OCR 质量 |
| S07 | MarginNote ↔ 学习站 | 导出 MN 脑图、双向同步卡 | [marginnote-sync](/Users/a997/Documents/Codex/mossdock-homelab/skills/marginnote-sync/SKILL.md) | `python3 scripts/mn_build.py --slug <slug> --out <路径.marginnotes>`；watcher 守护 | `.marginnotes`；`mn/<slug>.json` | 站点 → MN 仍需手动导入 |
| S08 | 交付物规范 | 任何给老师/用户的文档、表格 | [deliverable-conventions](/Users/a997/Documents/Codex/mossdock-homelab/skills/deliverable-conventions/SKILL.md) | 无脚本；用 office / office-tools 工具生成与渲染校验 | `.docx`、`.xlsx`、`.pptx` 等成品 | 链接、进度条、Excel 样式、三阶段 |
| S09 | 网站/批量下载 | 批量下 PDF、杂志、SPA 站下载失败 | [web-download](/Users/a997/Documents/Codex/mossdock-homelab/skills/web-download/SKILL.md) | `curl -sS -D - -o out -e '<referer>' '<url>'`；`file`、`head -c 5` | 原文件（不压缩） | 先测裸 curl；出口网络矩阵 |
| S10 | homelab 运维 | 改 homelab、边缘栈、NAS、换机 | [homelab-ops](/Users/a997/Documents/Codex/mossdock-homelab/skills/homelab-ops/SKILL.md) | `python3 scripts/render.py`；`python3 scripts/render.py --check`；`bash scripts/healthcheck.sh`；`bash scripts/deploy.sh` | 渲染后的配置、容器、健康检查结果 | 同时读仓库 [AGENTS.md](/Users/a997/Documents/Codex/mossdock-homelab/AGENTS.md) |
| S11 | DSH 故障诊断与自愈 | 插件不加载、超时、崩溃 | [dsh-ops](/Users/a997/Documents/Codex/mossdock-homelab/skills/dsh-ops/SKILL.md) | 真实插件状态、分层网络请求；`doctor.py --check`（路径见 §5 P01） | 诊断结论；doctor 的结果记录/修复 | 超时 fallback 不是独立 skill，在本 skill 与 doctor 里 |
| S12 | 模型路由 | 给团队/Bot 分配模型、排障质量 | [dsbot-model-routing](/Users/a997/Documents/Codex/mossdock-homelab/skills/dsbot-model-routing/SKILL.md) | `list_bot_models`、`update_bot`（只传 `model`/`effort`）；模型注册见 `cordis.patch.yml` | 路由配置、试跑结论、改写后的提示词约定 | 快照：2026-12-17 的四模型口径 |
| S13 | 团队派活 | 群里只有主持人干活、任务拆不动 | [team-dispatch](/Users/a997/Documents/Codex/mossdock-homelab/skills/team-dispatch/SKILL.md) | `list_bots` → `delegate_work`；按负载四档 | 人员指派、切片、回收结果 | `notice` 不唤醒任何人；当前编制以 `list_bots` 为准 |
| S14 | 用户偏好与经验沉淀 | 每次收尾、被纠正、被表扬 | [user-profile](/Users/a997/Documents/Codex/mossdock-homelab/skills/user-profile/SKILL.md) | `python3 scripts/log_lesson.py --type ... --title ... --what ... --feedback ... --rule ...` | 追加 `agent/profile-log.md`；二次复现再进 `USER-PROFILE.md` | 还要 commit + push + Hindsight 快照 |
| S15 | 验证习惯 | 交付前、检查改动/修复前 | [verification-habits](/Users/a997/Documents/Codex/mossdock-homelab/skills/verification-habits/SKILL.md) | 无脚本；按 skill 的清单取真实版本、自数、跑反例 | 可复核的证据与结论 | 宁可写“未查到”，不补漂亮话 |
| E01 | Hindsight 项目记忆 | 问历史决策、代码约定、记忆坏了 | [hindsight-coding-agent](/Users/a997/.agents/skills/hindsight-coding-agent/SKILL.md) | 自动入库；`hindsight_search_pages`、`hindsight_read_page`、`hindsight_reflect` | 项目记忆 bank 与页面 | 仓外安装，非 `install/bootstrap.sh` 的软链范围 |

## 3. 分类逐项详解

### 3.1 调研、证据与写作

**S01 pre-answer-research**

- 何时用：非平凡功能、架构/技术选型、复杂故障、有时效或争议的事实问题；简单本地查询不触发。
- 做法：先查 [agent/profile-log.md](/Users/a997/Documents/Codex/mossdock-homelab/agent/profile-log.md) 与仓库文档；再做网页 `multi_search`、论文 `domain_search`（s2/openalex/crossref/arxiv/pubmed）、开源 `platform_search(github)`，并对选中的 1–3 个来源用 `research` 或 `web_fetch` 读正文。
- 产出：结论先行，逐处带链接，区分“查到的”与“推断的”，写清假设与风险；中间做学习笔记，不把搜索过程整段贴回复。
- 坑与边界：只看标题不算研究；工具失败或结果为空要写明；本文不替代 skill 原文。

**S08 deliverable-conventions**（写作交付的总约束）

- 何时用：任何给用户/老师看的文档、表格、演示成品。
- 做法：先定格式规范或样例；结构走三阶段“骨架 → 补内容 → 统一文风”；文内所有文件/文献引用给可点击绝对链接（Zotero 用 `zotero://select` 或 `zotero://open-pdf/...`）；每次任务/阶段给进度条和 ETA。
- 产出：成品 `.docx`/`.xlsx`/`.pptx` 等，自己打开检查过版式再交付，不只贴文本。Excel 按最新约定：分类整格填色、①②③ 分点、只加粗主体概括/结论句、数字不标红、提纲式目录与冻结表头。
- 坑与边界：旧 [AI-WORKFLOW.md](/Users/a997/Documents/Codex/mossdock-homelab/docs/AI-WORKFLOW.md) 仍写“关键数字标红加粗”，与新版约定冲突；先确认并按最新版本，不套旧模板。数字须能追到数据或证据。

### 3.2 文献、知识与 Zotero

**S02 literature-workflow**

- 何时用：PubMed/WoS 检索与导出、题录筛选、DOI 清单入库 Zotero、附件与去重。
- 做法：PubMed 走 E-utilities（`esearch` → `esummary`），WoS 用导出文件（筛选题录必须有 AB）；筛选按共享 rubric 分片、按 DOI 去重不重叠，主持人汇总边界；Zotero 只导入清单内的 DOI，并回读 DOI/题名/分类；附件异常走 Zotero 本地 API（`linkMode` 修、`If-Unmodified-Since-Version` 并发控制）。
- 产出：筛选决定、DOI 清单、Zotero 条目和附件；缺附件按“补下载→校验→入库”闭环。
- 坑与边界：不编文献、不凭标题判定；年份以 PubMed 官方口径为准；脚本 `wos_ingest.py`、`~/.dsh/bot/workspace/tools/zotero_import.py` 与共享 skill `literature-screening-splits` 不在本仓库（见 §6 G1/G3）。

**S03 definition-extraction**

- 何时用：从教材/书 PDF 里抽“名词解释”，做带出处的术语卡。
- 做法：v1 纯正则 + 置信度（不调 LLM）；v2 以高/中置信索引做候选，再用 LLM 做 span 判官；v3 按块让 LLM 在原文片段里定位定义，校验 evidence 必须是原文逐字子串。
- 产出：`definitions.json`、`definitions-colon-candidates.json`；高/中置信分层供后续生成。
- 坑与边界：冒号句误报约七成，不能直接全收；随机抽 30 条回原文页核验；无文本层的页先 OCR；不要和 LLM 简答题的口径混用。

**S04 short-answer-generation**

- 何时用：从教材分节正文批量生成简答题，或复核已有 LLM 题。
- 做法：输入 `sections/<slug>.json` 与 `llm.json`（输不出长文时 `max_tokens` 至少 4000、建议 6000）；生成后用“答案 substring 落原文 + bigram 支持度 + 四维 rubric ≥ 2”硬过滤，再按 gold-set 抽检。
- 产出：`shorts.json`、`quiz.json` 与报告；每本书上限 84 题。
- 坑与边界：gold-set 30 条由 AI 抽检、非人工金标准（2026-12-17 记录：口腔 26/30、牙科 27/30）；题面/答案过短、重复、rubric 不达标都拒；脚本在仓库根 `scripts/`，调用前核对路径。

**S05 zotero-literature-matrix**

- 何时用：把 Zotero 某一个分类树下的文献做成可交给老师的结构化汇总表。
- 做法：本地 Zotero API 盘库去重（预印本与正式版、最新版本）→ 列表计数让用户确认 → 全文抽取（MinerU 缓存优先，证据回到 Zotero 附件）→ 材料/制备/方法/结果/结论等字段多轮修订 → 生成 xlsx。
- 产出：Excel 两个工作表（说明、汇总），21 列（编号、分类、年份、材料、制备、刚度、方法、结果、局限等），冻结窗格。
- 坑与边界：该 skill 的脚本只存在于 `skills/zotero-literature-matrix/scripts/`（根 `scripts/` 没有）；旧版的“关键数值红色加粗”与最新交付规则冲突；缺共享筛选 skill 与 WoS 入库脚本，需按上条补齐或注明来源缺口。

**S06 zotero-book-study**

- 何时用：把 Zotero 里的一本书做成带目录、思维导图、卡片、跨设备进度的学习网页。
- 做法：本地 API 找书及附件 → 目录三级级联（PDF 书签 → 文字层 → OCR）并保留真实编号层级 → 生成静态页与卡片 → 部署到 NAS 静态目录 → 两个域名各验 HTTP 200。
- 产出：`/Volumes/NAS/WebDAV/lr/study/<slug>/index.html`、`toc.js`、`books.json`；跨设备进度由 `study-api` 承载。
- 坑与边界：OCR 质量需用户看页确认，不出凭空页码；静态站更新要处理 CF 缓存（改版本参数）；进度 namespace 必须按 `slug` 隔离；生成脚本在 skill 目录，不在根 `scripts/`。

### 3.3 MarginNote 同步

**S07 marginnote-sync**

- 何时用：MarginNote 5 与学习站互导目录/卡片，或回写 Zotero/MN 快照。
- 做法：MN5 的 SQLite 只读复制后解析；`python3 scripts/mn_build.py --slug <slug> --out <output.marginnotes>` 生成库，站点 → MN 仍用 `open -a` 手动导入并回读校验；常驻 [mn_sync_watch.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/mn_sync_watch.py) 每 60 秒从 MN 写 `mn/<slug>.json`，另有维护任务定时清快照。
- 产出：`.marginnotes`（v5 默认带图片/材料卡，可 `--no-media`）、站内 `mn/<slug>.json`；相关脚本 `mn_sync_watch.py`、`mn_build.py`、`mn_duplicate_cleanup.py`、`mn_version_cleanup.py`、`zotero_mn_writeback.py`。
- 坑与边界：只在 macOS MarginNote 5.0.4 验证；只读复制库，禁止直接写主库；空 ZBOOKMD5 / 偏移量是已知坑；文档里若写 `scripts/mn_proto.py`，实际在 `skills/marginnote-sync/scripts/`。

### 3.4 下载、记忆与自检

**S09 web-download**

- 何时用：批量下 PDF、试卷、杂志，或遇到下载链接失败、403、假 PDF。
- 做法：先裸 `curl` 加 Referer 试；SPA 先抓 HTML 查看数据接口，再走 CDN/API；文件名做 URL 编码；下完检查响应、`%PDF` 魔数、页数/大小，必要时跑完整性检查。
- 产出：下载的原始文件（不压缩、不随手改）；必要时附带清单/校验结果。
- 坑与边界：出口网络矩阵先测（直连/代理）；Economist 抓取实现不在本仓库而 [Application Support/EconomistMagazine](/Users/a997/Library/Application%20Support/EconomistMagazine)；TCC 权限和变动直链是已知失败点；不要把会过期的直链当作可缓存地址。

**S14 user-profile**

- 何时用：每次任务收尾、收到纠正或明确表扬。
- 做法：先用 [log_lesson.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/log_lesson.py) 往 [agent/profile-log.md](/Users/a997/Documents/Codex/mossdock-homelab/agent/profile-log.md) 记一条（含场景、做法、反馈、以后规则）；同类规律第 2 次出现才提炼进 [agent/USER-PROFILE.md](/Users/a997/Documents/Codex/mossdock-homelab/agent/USER-PROFILE.md)，冲突时新规则覆盖旧规则并注日期；改动 commit + push，并生成 Hindsight 快照。
- 产出：profile-log 的一条记录（playbook 要可直接执行）；稳定规律进入用户画像。
- 坑与边界：不记密钥、隐私、一次性细节；本次只允许写本文件、不 commit，不要顺手执行沉淀推送。

**S15 verification-habits**

- 何时用：交付、改配置、排查故障、报告“已经好了”之前。
- 做法：读真实版本/当前状态 → 自己数数 → 看全范围两端（最早/最晚、有/无）→ 先在本地用最小直接命令复验 → 干净环境（clone + 临时 HOME）验证引导 → 用黑盒证据说话；声明状态不等于运行状态。
- 产出：可复现的命令、输出或可核对文件，而不只是口头保证。
- 坑与边界：非零退出码不等于失败、零退出也不等于生效；拿不到就报“未核实”；每次新坑回写 skill 或 profile-log。

**S16 memory-snapshot**

- 何时用：要备份/迁移 Mnemon 与 DS Bot 记忆，或在新电脑导入记忆快照。
- 做法：`bash scripts/export_memory_snapshot.sh` 导出到仓库 `memory/`（runtime+documents+dsbot，带 manifest）；新机 `bash install/restore_memory.sh --dry-run` → `--apply`，覆盖前 rescue 到 `~/Library/Application Support/mossdock-deploy-backups/memory-restore-*`。原始文件另有 NAS `memory-YYYYMMDD-HHMMSS/`。
- 产出：`memory/manifest.json` + 204 个文本文件；临时 HOME 实测三组件 `diff -rq` 全等。
- 坑与边界：OpenViking/Hindsight/会话原文不进公开库；仓库是公开的，只放已扫描无密钥的工作记忆文本；DSH 正在运行时先退出再导入；`a997` 用户名等整软件边界见 [MEMORY_SYSTEM.md](MEMORY_SYSTEM.md)。

**E01 hindsight-coding-agent（仓外 skill）**

- 何时用：需要查项目历史决策、代码约定，或用户说“记到 Hindsight”、记忆缺失/坏了。
- 做法：每个仓库自动解析到 `coding-agent::<repo>` 记忆 bank；会话开始自动补新 commit、新对话与 5 个当前页面，会话结束自动回写。主动查用 `hindsight_search_pages` → `hindsight_read_page`；为什么/确切值用 `hindsight_reflect`；外部文档用 `hindsight_ingest_document`。
- 产出：Hindsight 页面与记忆；[user-profile](/Users/a997/Documents/Codex/mossdock-homelab/skills/user-profile/SKILL.md) 也把快照写入 Hindsight。
- 坑与边界：不把 Hindsight 当唯一真相；它说旧了就用代码/文档复核并修记忆；该 skill 不在仓库内，换机要单独装；很多历史细节来自它，回答时按它的要求显式署名。

### 3.5 运维、模型与团队

**S10 homelab-ops**

- 何时用：任何触及 homelab 仓库、边缘栈、NAS 数据、Caddy、容器或换机的任务。
- 做法：先读仓库 [AGENTS.md](/Users/a997/Documents/Codex/mossdock-homelab/AGENTS.md) 与本 skill；配置修改流程为改 [site.json](/Users/a997/Documents/Codex/mossdock-homelab/site.json) → `python3 scripts/render.py` → 备份 → 部署 → `healthcheck.sh`；新机器用 `install/bootstrap.sh` 和 `deploy.sh`，容器加 Caddy 路由有四步法。
- 产出：渲染后的 compose/Caddy/服务配置、健康检查结果；数据变更前有备份。
- 坑与边界：不提交 `site.local.json`/`.env`/密钥；render 漂移与单文件 bind 挂载的 inode 坑；没有 NAS 不拉起依赖 NAS 的 stacks；改前先看实际版本与运行状态。

**S11 dsh-ops**

- 何时用：DSH 插件加载失败、供应商超时/网络错误、进程崩溃或需要看自动修复机制。
- 做法：四层诊断（配置/二进制/凭证/网络）；插件看真实状态（`incompatible-version` 时启用但 `fiberPhase=null`，日志加载失败；兼容版本应 `fiberPhase=active` 且工具可 invoke）；超时用直连与代理 curl 对比；`doctor.py` 五类故障（插件不兼容、超时、崩溃、锁超过 2 分钟、golden 补丁）处理。
- 产出：诊断结论、修复后的插件状态或配置；doctor 每 300 秒跑一次，程序在 [doctor.py](/Users/a997/.dsh/bot/workspace/tools/dsh-plugin-doctor/doctor.py)（仓外）。
- 坑与边界：不要擅自重启 DSH；`dsh-provider-timeout-fallback` 没有独立 skill，内容在 dsh-ops 与 doctor；故障自动修复属于 Chief 的常驻任务，其他 Bot 不乱动配置；`model-prompt-profiles` 等共享提示词档不在仓内（见 §6 G1）。

**S12 dsbot-model-routing**

- 何时用：按工作内容分配模型、给新 Bot/群选型，或抱怨某 Bot 质量/速度不对。
- 做法：先查真实模型元数据（临时副本读 cc-switch DB API，不乱读原库），按 skill 的 2026-12-17 口径选型：关键/写代码/核查用 DeepSeek V4.1 Flash + `max`，写作/入库用 `high`，检索/筛选/抽取用 Hy4 Flash + `high`，MiMo V2.6 Flash 也已登记；新增模型写入 `cordis.patch.yml` 后用 `list_bot_models` 确认；先在一个低风险 Bot 试跑真实任务，再批量。
- 产出：模型/effort 配置、试跑证据、对应模型的提示词约定；不为一次故障就换模型。
- 坑与边界：**改 Bot 只传 `model`/`effort`，绝不传 `instructions`**（会整段覆盖）；`muse` 已下线不能选；网络/供应商故障归 dsh-ops；`model-prompt-profiles` 是仓外共享能力（见 §6 G1），本目录不复制其规则。

**S13 team-dispatch**

- 何时用：群里只有主持人一个人干活、任务需要并行切片、或要复核团队分工是否生效。
- 做法：主持人第一件事 `list_bots` 数真实 N（不是凭记忆）；按负载四档：N≤4 全员上、5–9 上 2、10–14 上 1、≥15 最小必要；在一条消息里 `delegate_work` 点名派齐，切片不重叠；主持人只拆分/仲裁/汇总，不再抢干成员任务；首个回复先报负载档；10–15 分钟复查一次而非常驻轮询。
- 产出：明确的工单、归属和成员回报；群公告只留一行且用 `notice` 不会唤醒人。
- 坑与边界：`admin` 模式下普通用户消息只唤醒主持人；主持人在 `mode=everyone` 才会让全员自动轮流；当前研究组 5 人（Scout/Forge/Scribe/Verifier/Sifter），旧 [DS-BOT-TEAM.md](/Users/a997/Documents/Codex/mossdock-homelab/docs/DS-BOT-TEAM.md) 仍写 20 个 Bot/4 群，以 `list_bots` 实测为准。

### 3.6 工作流组合（不是自动串联）

| 组合 | 顺序 | 衔接点 |
|---|---|---|
| 调研 → 交付 | S01 → S08 → S15 | 证据包/结论交给写作；交付前自检格式与链接 |
| 文献 → 知识资产 | S02 → S05 → S04/S03 → S06 | 筛选入库 Zotero；再抽表/出题/建学习站 |
| 书 → 学习站 → MN | S06 → S03 → S04 → S07 | 目录、定义、简答题都按 `slug` 落到学习站；MN 双向同步 |
| 运维/故障 | S10/S11 → S15 | 改前备份，改后健康检查与黑盒复验；故障经验回写 skill |
| 团队任务 | S13 → 成员各自 S01–S12 → S15 | 主持人分片，不重复干活；结果回传后统一收口 |
| 经验沉淀 | 任意任务 → S14 → E01 | 先 log_lesson，二次复现才进 USER-PROFILE，再推 GitHub 与 Hindsight |

## 4. `scripts/` 全部现存脚本索引

> 43 个可执行脚本 + 1 个数据文件，均列出。默认从仓库根运行；`_naruto_*.py` / `_t1.py` 是历史一次性脚本，无 docstring，仅有调用痕迹，见备注。链接均指向真实文件。

| 分组 | 脚本 | 作用 |
|---|---|---|
| 运维与部署 | [render.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/render.py) | 由 [site.json](/Users/a997/Documents/Codex/mossdock-homelab/site.json) 渲染 compose/Caddy/配置/扩展 |
| 运维与部署 | [deploy.sh](/Users/a997/Documents/Codex/mossdock-homelab/scripts/deploy.sh) | 预检 Docker/NAS → render → 准备网络 → 起栈 → 健康检查 |
| 运维与部署 | [healthcheck.sh](/Users/a997/Documents/Codex/mossdock-homelab/scripts/healthcheck.sh) | 服务端点健康检查 |
| 运维与部署 | [backup.sh](/Users/a997/Documents/Codex/mossdock-homelab/scripts/backup.sh) | 配置与数据备份到 NAS；支持 `--full` 与 `--out` |
| 运维与部署 | [backup_machine_config.sh](/Users/a997/Documents/Codex/mossdock-homelab/scripts/backup_machine_config.sh) | 新增：脱敏的机器配置备份，默认写 `machine/config-backup`；支持 `--scan-only`/`--out` |
| 运维与部署 | [backup_civilization.sh](/Users/a997/Documents/Codex/mossdock-homelab/scripts/backup_civilization.sh) | 新增：整机“文明备份”到 NAS，可能含敏感目录，不提交 |
| 运维与部署 | [install-strm-sync.sh](/Users/a997/Documents/Codex/mossdock-homelab/scripts/install-strm-sync.sh) | 安装/卸载 `u730` 的 strm 同步 LaunchAgent |
| 运维与部署 | [change_domain.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/change_domain.py) | 更新域名：改 site.json 并重渲染配置/扩展 |
| 运维与部署 | [package_extensions.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/package_extensions.py) | 打包 `extensions/` 到 `dist/`，排除本地密钥 |
| 115 媒体整理 | [115_clean_ads.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/115_clean_ads.py) | 找出 115 里的广告/引流视频，进回收站（可恢复） |
| 115 媒体整理 | [115_inventory.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/115_inventory.py) | 抓 115 影视目录整棵树为离线 JSON 快照 |
| 115 媒体整理 | [115_normalize_names.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/115_normalize_names.py) | 旧式 `《》`/`{tmdbid}` 文件名改回用户模板 |
| 115 媒体整理 | [115_standardize.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/115_standardize.py) | 全树标准化：目录和文件统一命名 |
| 115 媒体整理 | [115_standardize_files.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/115_standardize_files.py) | 仅统一视频文件命名（按所属剧集/电影目录推导标题与年份） |
| 115 媒体整理 | [_naruto_audit.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/_naruto_audit.py) | 一次性：火影目录审计（无 docstring，调用 115 MCP） |
| 115 媒体整理 | [_naruto_clean.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/_naruto_clean.py) | 一次性：火影清理（无 docstring） |
| 115 媒体整理 | [_naruto_dirs.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/_naruto_dirs.py) | 一次性：火影目录处理（无 docstring） |
| 115 媒体整理 | [_naruto_fix.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/_naruto_fix.py) | 一次性：火影命名修复（无 docstring，含硬编码 TMDB 凭据，见 §7） |
| 115 媒体整理 | [_naruto_tmdb.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/_naruto_tmdb.py) | 一次性：火影 TMDB 查询（无 docstring，含硬编码 TMDB 凭据） |
| 115 媒体整理 | [_naruto_tree.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/_naruto_tree.py) | 一次性：火影目录树（无 docstring） |
| 115 媒体整理 | [_t1.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/_t1.py) | 无 docstring 的临时脚本，未确认用途 |
| 媒体处理 | [fix_folder_names.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/fix_folder_names.py) | 按 TMDB 修正发布组命名的文件夹 |
| 媒体处理 | [media_organize.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/media_organize.py) | TMDB 刮削并改名/归档媒体 |
| 媒体处理 | [media_probe.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/media_probe.py) | 115 媒体元数据探测 |
| 媒体处理 | [make_anki_deck.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/make_anki_deck.py) | 生成 `asbplayer.apkg`（需要 genanki、AnkiConnect） |
| STRM | [strm_sync.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/strm_sync.py) | 115 → strm 同步（NAS 容器内运行） |
| STRM | [strm_relink.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/strm_relink.py) | 把 115-Desktop 生成的本地 strm 地址改写为公网 302 解析地址 |
| 学习站与题库 | [lr_index.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/lr_index.py) | 生成学习站导航 `lr/index.html` |
| 学习站与题库 | [study_sections.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/study_sections.py) | 从 PDF 生成各目录节点的正文文本（给 AI 出题做上下文） |
| 学习站与题库 | [study_outline_sync.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/study_outline_sync.py) | Zotero/本地 PDF 书签 ↔ 学习站 `toc.json`/`toc.js` 双向同步 |
| 学习站与题库 | [mn_sync_watch.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/mn_sync_watch.py) | MN5 本地库 → 学习站同步 JSON（只读 MN 库） |
| 学习站与题库 | [mn_build.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/mn_build.py) | 生成 MN5 `.marginnotes` 整体库（v5 默认带图） |
| 学习站与题库 | [mn_duplicate_cleanup.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/mn_duplicate_cleanup.py) | 去重 MN 卡片/快照 |
| 学习站与题库 | [mn_version_cleanup.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/mn_version_cleanup.py) | 清理 MN 旧版本快照 |
| 学习站与题库 | [gen_shorts.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/gen_shorts.py) | LLM 生成简答题 + 证据/评分过滤 |
| 学习站与题库 | [build_quiz.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/build_quiz.py) | 合并定义与 shorts，生成 `quiz.json` |
| Zotero 桥接 | [zotero_local_api.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/zotero_local_api.py) | 可移植的 Zotero 7 本地 API 辅助（macOS/Win/Linux） |
| Zotero 桥接 | [zotero_mn_writeback.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/zotero_mn_writeback.py) | 把 MN 快照回写 Zotero 同一附件 key |
| Zotero 桥接 | [zotero_webdav_push.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/zotero_webdav_push.py) | 把 Zotero 附件最新本地文件推到 WebDAV 的 `zotero/` |
| Zotero 桥接 | [zotero_webdav_stdlib.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/zotero_webdav_stdlib.py) | 仅用标准库的 WebDAV 辅助 |
| 自动化与记忆 | [nightly-batch.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/nightly-batch.py) | 夜间批处理：转写与 Immich 导入攒批清一轮 |
| 自动化与记忆 | [log_lesson.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/log_lesson.py) | 追加经验到 `agent/profile-log.md` |
| 发布 | [cws.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/cws.py) | Chrome Web Store OAuth 上传/审核状态 |
| 数据 | [cws-items.json](/Users/a997/Documents/Codex/mossdock-homelab/scripts/cws-items.json) | CWS 扩展条目配置（非脚本） |

## 5. 自动流水线（管路与触发）

触发时间来自本机 [LaunchAgents](/Users/a997/Library/LaunchAgents) 的 plist，脚本路径来自 plist 的 `ProgramArguments` 或程序目录。**这里只证明“已安装”；是否在跑，用 `launchctl print gui/$(id -u)/<label>` 或日志单独核。**

| ID | 流程 | 触发 | plist 标签 | 实际程序 | 用途 |
|---|---|---|---|---|---|
| P01 | DSH 插件自愈 | 每 300 秒 | `com.chief.dsh-plugin-doctor` | [doctor.py](/Users/a997/.dsh/bot/workspace/tools/dsh-plugin-doctor/doctor.py) | 五类故障巡检、冷却、自愈与报告；日志在 `~/Library/Logs/dsh-plugin-doctor/` |
| P02 | MarginNote → 学习站 | KeepAlive | `com.mossdock.mn-sync` | [mn_sync_watch.py](/Users/a997/Library/Application%20Support/study-sync/scripts/mn_sync_watch.py) | 只读 MN5 库，把卡片同步成站内 JSON |
| P03 | 目录大纲双向同步 | KeepAlive | `com.mossdock.study-outline-sync` | [study_outline_sync.py](/Users/a997/Library/Application%20Support/study-sync/scripts/study_outline_sync.py) | PDF 书签 ↔ 学习站 `toc.json`/`toc.js` |
| P04 | STRM 同步 | 每天 04:17、16:17 | `com.mossdock.strmsync` | [strm_sync.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/strm_sync.py) | 在 NAS 的 `python:3.12-alpine` 容器内同步 115 → strm |
| P05 | ABS 自动导入 | 每 300 秒 | `local.audiobookshelf.auto-import` | [abs_import.py](</Users/a997/Library/Application Support/AudiobookshelfImport/abs_import.py>) | 下载完成的有声书导入 Audiobookshelf 的 NAS 库 |
| P06 | 本机 ASR 队列 | KeepAlive | `local.audiobookshelf.native-asr` | [native_asr.py](</Users/a997/Library/Application Support/audiobookshelf-native-asr/native_asr.py>) | 常驻 whisper.cpp Metal 模型，消费本地 WAV 队列 |
| P07 | 夜间批处理 | 每天 03:30 | `local.audiobookshelf.nightly-batch` | [nightly-batch.py](/Users/a997/Documents/Codex/mossdock-homelab/scripts/nightly-batch.py) | 转写与 Immich 导入攒批清一轮 |
| P08 | Economist 音频周更 | 每周六 09:30 | `local.economist.audio.weekly` | [weekly_sync.py](</Users/a997/Library/Application Support/EconomistWeeklyAudio/weekly_sync.py>) | 拉最新 Economist 音频期，导入私有 Audiobookshelf 库 |
| P09 | Economist 杂志抓取 | 每天 09:15、21:15 | `local.economist.magazine.fetch` | [economist_fetch.py](</Users/a997/Library/Application Support/EconomistMagazine/economist_fetch.py>) | 从 freemagazines 到 easyupload 抓当期 PDF，写索引 |
| P10 | Mossdock Guardian | 每 120 秒 | `local.mossdock.guardian` | [guardian.py](</Users/a997/Library/Application Support/Mossdock IPv6/guardian.py>) | 单机 homelab 巡检、归因、白名单内的自愈与升级 |
| P11 | IPv6 维护 | 每 900 秒 | `local.mossdock.ipv6-maintenance` | [maintenance.sh](</Users/a997/Library/Application Support/Mossdock IPv6/maintenance.sh>) | 宿主 IPv6 地址/轮换维护，含 `umask 077` |
| P12 | IPv6 relay | KeepAlive | `local.mossdock.ipv6-relay` | [relay.py](</Users/a997/Library/Application Support/Mossdock IPv6/relay.py>) | IPv6 中转守护 |
| P13 | 115 播放中转 | KeepAlive | `local.mossdock.playproxy` | [playproxy.py](</Users/a997/Library/Application Support/Mossdock IPv6/playproxy.py>) | 115 播放代理 |
| P14 | NatGeo 音频 | 每周三 07:30 | `local.natgeo.audio.weekly` | [natgeo_weekly.py](</Users/a997/Library/Application Support/NatGeoWeeklyAudio/natgeo_weekly.py>) | NFRRS 拉取 → 转录 → 切章 → 入 Audiobookshelf |

未启用的另有 `local.economist.learning.weekly.plist.disabled`。P02–P14 不来自仓库脚本，很多不属于 `deploy.sh`、也不受 `backup.sh` 保护；详见 §6 G2。

## 6. 三个最该补的缺口

### G1（最高优先）团队共享 skill 与部分变体只在“能力包”，不在仓库

- 证据：[DS-BOT-TEAM.md](/Users/a997/Documents/Codex/mossdock-homelab/docs/DS-BOT-TEAM.md) §7 列了 `literature-screening-splits`、`dsh-plugin-compat-repair`、`load-adaptive-staffing`、`model-prompt-profiles`、`verified-work` 等共享能力；[skills/](/Users/a997/Documents/Codex/mossdock-homelab/skills) 只有 15 个目录，里面没有这些。团内另有 `mass-rename-115`、`karpathy-llm-wiki`、`light-swap`、`gpt-image2-poster` 等共享能力，同样不在本仓库。
- 风险：换机跑 `install/bootstrap.sh` 只软链 15 个仓内 skill；文献筛选分片、模型提示词档、插件兼容修复会“经验丢了但人还记得”，或新 Bot 根本读不到。
- 建议：把共享 skill 的源文件收进 `skills/`（或建 `skills-shared/` 并写进安装脚本），每个都给触发条件、命令、产物、回滚；`model-prompt-profiles` 与 `dsbot-model-routing`、`dsh-provider-timeout-fallback` 与 `dsh-ops` 的边界写正确。

### G2 自动化的“运行面”在仓库外，换机/复原不可一键

- 证据：14 个启用 plist 中，只有 P01/P04/P07 的程序或脚本直接来自仓库/workspace；P02/P03、P05/P06、P08/P09/P10–P14 的实现都在 `~/Library/Application Support/...` 或本机工具目录，且 plist 里写死 `/Users/a997`、`python3`。`install/bootstrap.sh` 在文档里只做 skills 软链，`deploy.sh` 只起容器，`backup.sh` 只覆盖部分配置/数据；未覆盖全部 LaunchAgent、Application Support 脚本、TCC 权限与登录态。
- 风险：只拿 GitHub 仓库加 `bootstrap.sh` 不能把上述自动化跑起来；新机器路径一改就失败；部分脚本/备份可能把本机密钥带上云或目录（`backup_civilization.sh` 明确可能含敏感目录，只应落 NAS）。
- 建议：把这 14 个 plist 模板化（用 `$HOME`/占位符），脚本移进仓库或 `extensions/`，用安装脚本 plist + `launchctl bootstrap`；在 `machine/` 输出每个自动化“已安装 / 已运行 / 最后退出码”的快照。G2 与 W9 盘点互补，先做清单后逐个迁。

### G3 文档路径漂移与少量历史脚本是“脏资产”

- 证据：① `definition-extraction`、`zotero-book-study`、`zotero-literature-matrix` 的生成脚本只在各自 `skills/*/scripts/`，而 skill 文中写成根 `scripts/...`；`marginnote-sync` 的 `mn_proto.py` 也在 skill 目录。② `literature-workflow` 引用的 `scripts/wos_ingest.py` 与 `~/.dsh/bot/workspace/tools/zotero_import.py` 不在仓库；`scripts/` 没有 WoS/PubMed 入库脚本。③ 两个一次性 `_naruto_*.py` 硬编码 TMDB 凭据；`build_quiz.py`、`study_outline_sync.py`、`study_sections.py` 等脚本含 `/Users/a997` 默认路径。
- 风险：照文档复制命令报“找不到文件”；共享文献流程换机就断；硬编码密钥在库中泄漏、本机路径在别处无效。
- 建议：要么把脚本搬根并补 wrapper，要么改文档路径与调用方式；WoS 入库脚本补进仓库或删除过时命令；一次性 `_naruto_*` 移出/归档并清理硬编码私钥，改成环境变量或 secret ref。

## 7. 已知不一致清单（使用前先避坑）

| 位置 | 冲突内容 | 本文件采用/建议 |
|---|---|---|
| [AI-WORKFLOW.md](/Users/a997/Documents/Codex/mossdock-homelab/docs/AI-WORKFLOW.md) §2 vs [deliverable-conventions](/Users/a997/Documents/Codex/mossdock-homelab/skills/deliverable-conventions/SKILL.md) | 旧文写关键数字标红加粗、部分表要行边框；新版用户约定写“数字不标红”、按分类整格填色、只加粗主体/结论 | 以 2026-12-17 后的新约定和当前用户画像为准；遇到用户另给模板时先问，不自创 |
| [AI-WORKFLOW.md](/Users/a997/Documents/Codex/mossdock-homelab/docs/AI-WORKFLOW.md) 技能清单 | 只列 4 个老 skill（homelab-ops / dsh-ops / team-dispatch / dsbot-model-routing） | 以本目录 15 个实测为准；该文应重写或加指向 |
| [DS-BOT-TEAM.md](/Users/a997/Documents/Codex/mossdock-homelab/docs/DS-BOT-TEAM.md) §1 vs 2026-12-17 更新 | 前文仍写 20 Bot / 4 群 / 3 模型；更新写 4 个可用模型、研究组缩到 5 人、15 个 skill 全部软链 | 模型与编制以最新日期和 `list_bots`/`list_bot_models` 实测为准，不把 20 当当前值 |
| skill 与根 `scripts/` | 文档把 skill 内脚本写成根 `scripts/...`，实际缺失（见 G3） | 先 `find skills -name build_study_site.py` 定位；或按 G3 补 wrapper/改文档 |
| Economist 文档 vs plist | 文档说日志 `fetch.log`，plist 的 StandardOutPath 是 `launchd.out.log` | 两处都看；迁移时统一日志路径并在文档标注 |
| `_naruto_*` 与旧媒体脚本 | 历史一次性脚本无 docstring、含硬编码 TMDB 凭据/本机绝对路径 | 不直接复制、不提交密钥；用新脚本或 secret 注入重写 |

## 8. 维护与验证

- **新 skill**：建 `skills/<name>/SKILL.md` + 必要时 `scripts/`；运行 `bash install/bootstrap.sh` 让 `~/.agents/skills/<name>` 软链到位，并把新能力加入本文件 §2 总表与 §3 分类。若属团队共享能力，先落源文件再谈“可迁移”。
- **新脚本**：放仓库根 `scripts/`（通用）或 `skills/<name>/scripts/`（该 skill 专用），先写 docstring/触发条件再写实现；在本文件 §4 加一行；若由 plist 触发，补 plist 模板和 `$HOME` 占位，不要写死本机用户。
- **新自动化**：plist 先 `plutil -lint`；日志放 `~/Library/Logs/...` 并设标准输出/错误；用 `launchctl print gui/$(id -u)/<label>` 核运行态；在 §5 登记触发、程序、产物。
- **改动验收**：`python3 scripts/render.py --check`（触及配置时）；`bash scripts/healthcheck.sh`（服务改动后）；没有 NAS 时不拉起依赖 NAS 的栈。文档改动至少跑链接存在性检查并核 15/43/14 三个数字与上表一致。
- **盘点时点**：本文件的数字是 2026-12-23 快照；skills/scripts 增删、模型清单或 LaunchAgents 变化后更新本文件并重跑计数。只读盘点不自作主张 commit/push；需要提交时按仓库约定 `docs(catalog): ...`。

## 9. 换机部署 playbook（2026-12-24 新增）

> 这一节是 2026-12-24 新增的一键换机流程，不改变前面 §1–§8 在 12-23 盘点的 15 个 skill、`scripts/` 44 个文件与 14 个启用 LaunchAgent 等快照数字。新增脚本在 `install/`，不在 `scripts/` 盘点表内。

| 项 | 内容 |
|---|---|
| 触发 | 新 Mac 交接；macOS 用户名 `a997`、Apple 芯片、NAS 已挂载 `/Volumes/NAS`、约 70–90 GiB 可用空间、有网络与 Xcode 命令行工具 |
| 入口 | [install/deploy_new_mac.sh](../install/deploy_new_mac.sh)（默认 dry-run；`--apply` 才执行） |
| 前置检查 | 不是 `a997`、不是 Apple 芯片或终端在 Rosetta → **不要硬跑，先问用户**；`--user` 只改校验，不改 `/Users/a997` 绝对路径 |
| 操作步骤 | ① `git clone https://github.com/wzs2004/mossdock-homelab.git ~/mossdock-homelab`；② `cd ~/mossdock-homelab && bash install/deploy_new_mac.sh --dry-run` 看计划（不做硬检查）；③ `bash install/deploy_new_mac.sh --apply` |
| 自动范围 | [install/install_apps.sh](../install/install_apps.sh) 按 `install/apps.tsv` 装 21 个 App（5 个 online 优先、失败回退备份；16 个从备份）；[install/restore_civilization.sh](../install/restore_civilization.sh) 恢复 `home/`、整份 `Library/`（排除 Keychains/Caches/旧 Docker 容器）与 13 个仓库密钥文件（`--whitelist-only` 可退回白名单）；[install/restore_system.sh](../install/restore_system.sh) 经 `sudo` 从 `system/` 恢复 LaunchDaemons/LaunchAgents/helper/`/usr/local`/macFUSE/Tailscale 支持目录/hosts；[install/bootstrap.sh](../install/bootstrap.sh) 渲染并安装规则/技能；[install/restore_docker_volumes.sh](../install/restore_docker_volumes.sh) 恢复 10 个卷，同时加载 21 个镜像 tag；`NO_BUILD=1` 跑 [scripts/deploy.sh](../scripts/deploy.sh)，最后 [scripts/healthcheck.sh](../scripts/healthcheck.sh) |
| 成功判定 | 脚本退出码 0 且输出「部署完成」（`FAIL=0` 且无软失败）；再跑 `bash scripts/healthcheck.sh` 与 `python3 scripts/render.py --check`。日志：`~/Library/Logs/mossdock-deploy-*.log` |
| 失败重跑 | 先查日志确认失败的编号阶段。0/6 前置失败先修前提，1/6 网络/App 失败可 `--apply --source backup` 并在需要时加 `--force-apps`；前两步已完成且卡 Docker 可加 `--skip-apps --skip-data`；日志确认 4/6 已完成而 5/6 失败时用 `--skip-apps --skip-data --skip-docker` 或直接续跑 deploy+healthcheck，**不要整跑**（wrapper 默认 `--force` 会重建未被容器占用的已有卷、丢弃恢复后新增数据；卷被占用则 4/6 拒绝） |
| 自动边界 | 必须人工：Keychain、TCC 权限、Apple 账号/订阅/OAuth/2FA/部分 App 登录、系统级自装件恢复后的重启、Tailscale 登录；Docker Desktop 首次条款/登录若弹出需用户处理。Safari/Utilities 不在 `apps.tsv`；系统级恢复需用户输入管理员密码（`sudo`） |
| 细节/回退 | [docs/DEPLOY_NEW_MACHINE.md](DEPLOY_NEW_MACHINE.md) 的六阶段、全部参数、失败表、手动回退；[AI_START_HERE.md](../AI_START_HERE.md) 一页执行卡；[docs/RESTORE_MATRIX.md](RESTORE_MATRIX.md) 数据/手动矩阵 |

不要在新机以外（尤其旧机或日常机）试跑 `--apply`；不要运行 `--apply` 后不检查退出码就把「已启动」当「已恢复」。备份 `README.txt`/`MANIFEST.txt` 原为 12-23 版本，12-24 已追加更新段列明补入的 `Applications/` 与 `docker-images/`；以备份目录实况、[docs/DEPLOY_NEW_MACHINE.md](DEPLOY_NEW_MACHINE.md) §8 为准。
