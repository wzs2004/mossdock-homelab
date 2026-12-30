---
id: "9a7e6f25-69bf-442b-9b03-da72198e0305"
title: "多 Bot 团队架构与 Zotero 写入路径（研究组 / 学习组 / 生活组）"
description: ""
status: "active"
created_at: "2026-12-09T13:45:16.770Z"
updated_at: "2026-12-09T13:45:16.770Z"
content_hash: "9eb4683f40e3c26187565da4c71b7f37d5778d27cd41d83d471bf2b37b39256b"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-6a226e53-9a2d-4a66-81e4-305a4e4166d5"
memory_body_ids:
  []
---

# 多 Bot 团队架构与 Zotero 写入路径

本机 DSH 上的多 Bot 协作设计，以及「把笔记写进 Zotero」这条链路的实测结论。属架构与操作流程记录，具体项目数据见 ECM 系综述各文档（如 `db1a2c64-84a8-4eb4-a90e-4b847e1e960d`、`1f994989-dfab-4979-a266-3d885b750118`）。

## 一、已落地的「研究组」编制（证据来自 `list_bots` 实测）

- **Chief** — 协调者，Main Bot，负责拆任务、排顺序、汇总结论；不抢成员活。
- **Scout** 调研与文献（网页/官方文档/arxiv·openalex·s2·crossref·pubmed/开源实现；读 PDF 抽方法·参数·结果·结论）
- **Forge** 实现与数据处理（写代码、改配置、跑命令、跑测试、表格、批量转换）
- **Scribe** 论文与文档（先问格式规范或看用户模板，不自创排版；无依据的句子标「待补证据」）
- **Verifier** 核查（数据/引用/逻辑；**有否决权，只能打回、不能自己改**）
- **Ledger** 实验记录与溯源（实验条件参数、产出登记、结论反查、维护索引）
- **Sifter / Winnower / Gleaner / Culler** 平行文献筛选员（分片作业，判定口径必须完全一致）
- **Miner** 全文数据抽取（PDF 正文 → 结构化字段）

组的 notice 已写明四类任务：做实验、文献整理、写文献、写软件。

并行分片的副产品：同一批条目切四片后天然形成双人对照，可直接算筛选者间一致率（该 SR 项目实测 94.7%–98.5%），这是方法学可靠性证据，不是额外成本。

## 二、关键约束：一个 Bot = 一条会话

同一 Bot 同一时刻只跑一个回合。因此**一个 Bot 不能同时当两个组的 admin**——两个组派来的任务会排队，正是想避免的冲突。

**设计决定**：每组配自己的主持人（该组 admin）负责日常接活与汇总；Main Bot 退到后台，只做建组/建 Bot/改配置/跨组看状态/善后。这样多条线才真并行。

配套硬规则（写进每组 notice 与员工指令）：
1. 成员不跨组，一个 Bot 只服务一个组，不共享。
2. 工作目录分开：学习组 `~/Documents/学习记录/`、生活组 `~/Documents/生活记录/`；研究项目在 `zotero-ecm-senescence/`、`lit/`、`牙周临床四题-2026-12/` 等既有目录，互不混写。
3. 学习记录固定格式：每天一条 `YYYY-MM-DD-主题.md`，含「今天学了什么 / 资料来源（带链接）/ 待复习点 / 已进库条目」。
4. 入库标准：标题、作者、年份、DOI 或 URL、3–5 句总结、标签；缺 DOI 显式标注，不编。
5. 交付纪律：只给结论和链接，不整段粘贴检索结果；查不到直说，不拿记忆凑。
6. 审核按成本配：研究组走 Verifier（可否决）；学习组组内互查；生活组不设专职核查，避免为审而审。
7. 员工汇报统一带进度条 + 剩余时间。

**待用户拍板（当时未决，勿当既成事实）**：生活组具体管哪几项（日程/健康/购物/影音/记账）；编制是 8 人还是学习 4 + 生活 3；「左菜肉」是否确指 Zotero。

## 三、Zotero 写入路径实测（本机）

环境事实：
- Zotero **10.0.10**，库在 `~/Zotero`（`zotero.sqlite` 25 MB，`fulltext.sqlite` 149 MB，`storage/` 2553 项），用户库 **12827726 / azadmg**，应用运行中。
- 本地 API 已开：`extensions.zotero.httpServer.localAPI.enabled = true`；`http://localhost:23119/api/...` **读取正常**（能列条目与 collection）。
- **写入被拦**：`POST items` → **428 `Zotero-Server-ID not provided`**；从 `prefs.js` 读不到 serverID（`sid_len=0`），带猜测头重试同样 428。
- 直连 `zotero.sqlite` 在应用运行时 **`database is locked`**（`-shm`/`-wal` 存在），不能靠 sqlite 直写绕。
- 未装 `pyzotero`；写入类插件只有 **better-bibtex**（`~/Zotero/better-bibtex/`）。

结论：往 Zotero 落笔记只有两条路。
- **A. Zotero Web API**：需要用户给一次 API key，之后条目/笔记/分类可全自动写入。代价是需要用户发 key。
- **B. 只出 Markdown**：生成标准笔记（标题/作者/年份/DOI/3–5 句总结）交给用户手工导入或拖入。代价是多一步人工。

未选前不要假设能自动写库；本地 API 的 428 是 Zotero 侧 CSRF/ServerID 校验，不是权限或网络问题，别去反复重试同一请求。
