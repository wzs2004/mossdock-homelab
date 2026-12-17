# DS Bot 项目组：人员配置、模型分配与换机复现

> 本文是 DS Bot 团队的**唯一事实来源**：谁在干什么、跑在哪个模型上、新建 Bot/群聊怎么选、
> 换电脑后十分钟内怎么重建。
>
> 盘点时间：2026-12-13｜DS Bot **0.4.12**｜DSH **0.3.0-rc.1**｜主机 macOS（用户名 `a997`）
> 采集人：Inker（盘点，只读）＋ Sleuth（模型调研）＋ Tutor（模型分配与文档）
> 原始数据：`~/Documents/学习记录/一组/_work/dsbot-inventory.md`、`model-research.md`

---

## 0. 一页速查

| 项 | 现状 |
|---|---|
| Bot | **20 个**：1 Main（Chief）+ 研究组 10 + 学习 9 |
| 群聊 | 4 个：研究一组、学习一组、学习二组、学习三组（工具只能看到自己所在的） |
| DS Bot 内置定时任务 | **0 个**（定时全在 macOS launchd） |
| 共享能力 | 3 个自定义 skill + 1 个内置 pack（verified-work） |
| 连接器 | 39 个，**一个都没连** |
| 密钥 | 可见 1 条（微信 IM，普通 Bot 无权使用） |
| 模型 | 交付档 `deepseek-v4.1-flash`、读取档 `hy4-flash`；`muse` 禁用 |

**模型分配一句话**：**判断、交付、动工具链的用 DeepSeek V4.1 Flash；读得多、写得短的用 Hy4 flash；
Muse Spark 1.3 Contributor 因区域限制 + 训练条款，默认不分配给任何常驻 Bot。**

---

## 1. 运行环境

| 项 | 值 |
|---|---|
| 应用 | DeepSeek Harness（DSH）0.3.0-rc.1，DS Bot 插件 0.4.12 |
| 主供应商 | `cc-switch-open-code-go` = **OpenCode Go**（`https://opencode.ai/zen/go/v1`） |
| 密钥位置 | **cc-switch 本地库** `~/.cc-switch/cc-switch.db`（不在 DSH、不在 git） |
| 备用供应商 | `deepseek-account`（DeepSeek 官方账号直连，`deepseek-flash` / `deepseek-v4-pro`） |
| 可用模型 | 5 个：上面两个 provider 下的 `deepseek-v4.1-flash`、`hy4-flash`、`muse-spark-1.3-contributor`、`deepseek-flash`、`deepseek-v4-pro` |

`list_bot_models` 只标了 DeepSeek 的「reads images」，**Hy4 的读图能力本机没登记**（供应商接口明确支持），
派读图任务前先实测一次。

---

## 2. 三个模型的事实（2026-12-13 实测）

数据来源：`https://opencode.ai/zen/go/v1/models`（带 key 与 UA，200）＋ 官方文档
`https://opencode.ai/docs/console/go/`。

| | DeepSeek V4.1 Flash | Hy4 flash | Muse Spark 1.3 Contributor |
|---|---|---|---|
| 厂商 | DeepSeek | 腾讯混元（Hy4 低成本档，220B/激活 12B） | Meta |
| 上下文 | 1,000,000 | 1,048,576（输入 983,040） | 1,048,576 |
| 单次输出上限 | **384,000** | **65,536** | 131,072 |
| 读图 | ✅ | ✅（本机未登记） | ✅ 图/视频/PDF/音频 |
| 工具调用 | ✅ | ✅ | ✅ |
| 推理档 | low / high / max（默认开） | **只有 none / high** | minimal…xhigh |
| 价格 /M | $0.12 / $0.48（6 折期），缓存读 $0.0024 | 低价档 | 目录 $1.25 / $4.25 |
| 套餐月度额度 | 100 | 100 | 60 |
| ZDR / 训练 | ZDR，不训练 | ZDR，不训练 | **不 ZDR，拿去训练 Meta 模型** |
| 区域 | 全球 | 全球 | **受限区域** |

**实测**（`POST /zen/go/v1/chat/completions`，带 `x-opencode-session`）：

| 模型 | 结果 |
|---|---|
| `deepseek-v4.1-flash` | 200，≈4.3s，返回 `reasoning_content` |
| `hy4-flash` | 200，≈4.9s，`reasoning_content` 为中文 |
| `muse-spark-1.3-contributor` | 直连仍 **403 `RegionError`**；2026-12-14 复测**走本机代理 7897 已可通**（训练端点开关已打开），工具调用正常（3.2s，参数准确）。但同题实测：**2362 token / 35.8 秒 / $4.75e-04**，而 DeepSeek **$8.8e-05 / 1.8 秒**——单价低，**单次实际贵约 5 倍、慢 20 倍** |

**结论**：Muse 只在「内容可公开 + 走代理 + 工作区开了训练开关」时临时用，不进常驻配置。
（2026-12-14 复测补齐：代理路径已打通，限制不再是 403 而是**成本与耗时**——它会把大量 token 花在推理上；
用户当日决定仍**不接入**，DSH 本身是直连供应商，要接入还需另搭本地转发。）

---

## 3. 花名册与模型分配

Effort（思考档）：DeepSeek 用 `high`／`max`；Hy4 用 `high`（或空＝none）。

### 3.1 无分组

| Bot | 角色 | 模型 | effort | 为什么 |
|---|---|---|---|---|
| **Chief** | Main Bot / 调度 | `deepseek-v4.1-flash` | high | 跨组协调、改别人配置，必须工具链最稳 |

### 3.2 section「研究组」

| Bot | 角色 | 模型 | effort | 为什么 |
|---|---|---|---|---|
| Scout | 一组主持 / admin | deepseek | high | 主持人一步错全组偏 |
| Forge | 实现与数据处理 | deepseek | **max** | 写代码、跑命令、改配置 |
| Scribe | 论文与文档撰写 | deepseek | high | 长文写作（Hy4 的 65k 不够） |
| Verifier | 核查与审阅（有否决权） | deepseek | **max** | 判断与复核 |
| Ledger | 实验记录与溯源 | **hy4** | high | 结构化记录、读多写少 |
| Sifter | 文献筛选员 | **hy4** | high | 批量判定、1M 上下文、便宜 |
| Winnower | 文献筛选员 | **hy4** | high | 同上，口径须与 Sifter 一致 |
| Gleaner | 文献筛选员 | **hy4** | high | 同上 |
| Culler | 文献筛选员 | **hy4** | high | 同上 |
| Miner | 全文数据抽取员 | **hy4** | high | 长 PDF 抽结构化字段 |

### 3.3 section「学习」

| Bot | 角色 | 模型 | effort | 为什么 |
|---|---|---|---|---|
| Tutor | 学习一组主持 | deepseek | high | 主持、调度、对用户交付 |
| Sleuth | 学习一组检索 | **hy4** | high | 只检索提炼，不写结论 |
| Inker | 学习一组入库 | deepseek | high | 写 Zotero，要精确链接与富文本 |
| Coach | 学习二组主持 | deepseek | high | 同 Tutor |
| Prober | 学习二组检索 | **hy4** | high | 同 Sleuth |
| Scriber | 学习二组入库 | deepseek | high | 同 Inker |
| Guide | 学习三组主持 | deepseek | high | 同 Tutor |
| Rover | 学习三组检索 | **hy4** | high | 同 Sleuth |
| Notary | 学习三组入库 | deepseek | high | 同 Inker |

统计：DeepSeek 11 个、Hy4 9 个、Muse 0 个。

### 3.4 分配依据

- **Hy4**：1M 窗口、便宜、产出天然短——检索/筛选/抽取这类「读入大、输出小」的活最划算。
- **DeepSeek**：384k 输出、推理三档、工具链最稳——写作、核查、入库、代码、主持这类「要交付」的活。
- **Muse**：能力最全（能直接吃 PDF/视频），但代价是数据进训练 + 区域限制，不适合常驻。
- 20 个 Bot 原先**全压在一个模型**上，是单点风险；现在至少形成两个模型池。

---

## 4. 新建 Bot / 新建群聊怎么选

1. 先写清这个 Bot 的日常：读多少 vs 写多少、要不要动工具、产出多长、数据敏不敏感。
2. 按 §3.4 选：**读多写少 → Hy4；判断/交付/工具链 → DeepSeek**；拿不准就用 DeepSeek。
3. 新群聊本身不绑模型：主持人必须 DeepSeek（工具编排稳），执行层按工作类型分。
4. 换模型的 Bot 必须同时换提示词（§5），不要只换模型。
5. 改完 `list_bots` 复核，并在 §3 的表里补一行。

**禁止**：把没有 schema 要求的长文写作派给 Hy4（65k 会截断）；把多步工具编排派给 Hy4（只有两档推理）。

---

## 5. 提示词适配

同一段指令在三个模型上的效果不同。已做成共享技能 **`model-prompt-profiles`**
（`save_capability` 创建，可 `attach_capability` 挂到 Bot，`mode=always`），核心三段：

### 5.1 DeepSeek V4.1 Flash —— 可以写长，但把「结论优先」写死

```
你是<角色>。默认开启推理（high）；遇到关键判断再升到 max。
先给结论，再给证据，最后单列「未查到」——不要把三者混成一段。
开思考时 temperature 无效，要改风格就改指令。
禁止复述工具已展示的内容、禁止同一链接贴两次。
长文档可一次写完（输出上限 384k），但要分节、每节有小标题。
```

### 5.2 Hy4 flash —— 必须短、必须给 schema、必须限长

```
你是<角色>。只输出结果，不要思考过程、不要复述我的要求、不要客套。
任务边界：<一句话>。输入在 <路径>，输出只要 <字段/列名，逐个列出>。
严格按此格式输出（JSON/表格列名如下）：<schema>。
单次输出不超过 8000 字；内容多就分批，并在结尾写「还有 N 批」。
默认 high（要判断时）；纯抽取/分类用 none 换速度，没有中间档。
```

### 5.3 Muse Spark 1.3 Contributor —— 只喂公开材料

```
Only public, non-confidential material — never user data, medical records, Zotero full texts, or home-network configs.
Prefer English or fully-structured prompts; state the deliverable schema up front.
Pick effort by difficulty (minimal→xhigh); do not default to xhigh.
```

> ⚠️ 这条不是省 token，是因为该档位 **`training: true`、`zdr: false`**：提示与输出会被用于训练。

**落地方式**：常驻 Bot 挂 `model-prompt-profiles` 技能；换模型时同步把该模型的段落写进 Bot 指令。

---

## 6. 群聊

| 群 | 成员 | admin | mode | section |
|---|---|---|---|---|
| 学习一组 | Tutor、Sleuth、Inker | Tutor | admin | 学习 |
| 研究一组 | Scout + 研究组 9 人 | Scout | ⚠️ 待补 | 研究组 |
| 学习二组 | Coach、Prober、Scriber | Coach | ⚠️ 待补 | 学习 |
| 学习三组 | Guide、Rover、Notary | Guide | ⚠️ 待补 | 学习 |

**学习一组 notice 全文**（其他三组的 notice 需由各自 admin 或用户补进本文）：

```
本组服务用户的学习任务。
【自适应并发·无单组上限】全队共用一个模型供应商，开太多线会互相拖慢卡死，所以要按全队实时占用决定本组上几个人，但不是固定 1-2 人，空闲时全组都上。步骤：
1) 调 list_bots，数出正在工作或等待交接的 Bot 数 N（全队 20 个，不含 Chief）；
2) 按 N 决定：N≤4 很空闲→本组全员上（3 人全干），且可多组同时开、不设上限；N 5-9 中等→本组上 2 人；N 10-14 偏忙→本组上 1 人；N≥15 饱和→只做最小必要的一件事、其余排队；
3) 回复里写明判断，如「当前负载 3/20，很空闲，本组全员上」；
4) 开工后每 10-15 分钟复核负载，升高就主动让多余的人收尾退出；
5) 活干完立刻回收人手。干活的人要定期输出进度条与预计剩余时间。
```

**注意**：`list_bots` 只能看到自己所在的群，非成员群会直接报 `No group chat … that you can see`。
这 3 个群的 notice/mode/成员只有 Chief 或用户能补。

---

## 7. 能力包、连接器、密钥

**共享能力**（`list_capabilities`）：

| 名称 | 类型 | 归属 |
|---|---|---|
| `verified-work` | pack | 内置（含 6 个验证类 skill） |
| `literature-screening-splits` | skill | 自定义：文献筛选分片与合并 |
| `load-adaptive-staffing` | skill | 自定义：按全队负载决定派活人力 |
| `dsh-plugin-compat-repair` | skill | 自定义：DSH 升级后插件修复 |
| `model-prompt-profiles` | skill | **自定义：本轮新增，按模型改写行为** |

**MCP**：共享能力库 0 个；实际挂着的 `openviking` 由 DSH 插件提供，换机时 `list_capabilities` 里看不到，别以为没装。

**连接器**：39 个全部未连接（GitHub、Notion、Slack、X、Amap…），团队全靠本地工具 + 搜索。

**密钥**：普通 Bot 可见 `IM_WEIXIN_C5A2F0_TOKEN`（微信 IM，`for no Bot`）。其余密钥在 Chief 作用域，
用 `list_secrets` 由 Chief 列出。**密钥值不进仓库**。

---

## 8. 定时任务

DS Bot 内置调度 **0 条**（`schedule_list` / `schedule_script` 均空）。真正的定时在 macOS launchd：

| Label | 频率 | 作用 |
|---|---|---|
| `com.chief.dsh-plugin-doctor` | 5 分钟 | DSH 插件自愈（其他 Bot 不得自行重启 DSH） |
| `local.mossdock.guardian` | 120 秒 | 家庭服务栈守护 |
| `local.economist.magazine.fetch` | 每日 09:15 / 21:15 | 经济学人自动下载（**当前失败，见 §10.3**） |
| `local.economist.audio.weekly` | 每周 | 期刊音频 |
| `local.mossdock.ipv6-relay` / `ipv6-maintenance` / `com.mossdock.strmsync` | 周期 | IPv6 WebDAV 与 strm 同步 |

⚠️ **这些 plist 不在 git 里**，换机必须逐份拷到 `~/Library/LaunchAgents/` 再 `launchctl load`。

---

## 9. 换机复现步骤

1. 装同版本 DSH / DS Bot（0.3.0-rc.1 / 0.4.12），导入插件；
2. 拷 `~/Library/LaunchAgents/*.plist`（**先改路径里的用户名**）→ `launchctl load`；
3. 拷 `~/.dsh/bot/workspace/`（含 `tools/zotero_import.py`，**不要用原版覆盖**——它被改过 3 处）；
4. 拷 `~/Documents/学习记录/`、`~/Library/Application Support/EconomistMagazine/`；
5. `git clone https://github.com/wzs2004/mossdock-homelab`（旧机务必已 push）；
6. 按 §3 重建 20 个 Bot：名称、角色标签、section、指令正文（见 §11 缺口）、模型与 effort；
7. 按 §6 重建 4 个群：成员、admin、mode、notice；
8. 重连密钥：Zotero 本地 API 重新授权（`POST /api/local/authorize`）；cc-switch 里重新配 OpenCode Go；
9. 连接器按需（当前 0 个，可跳过）；
10. 验收：`list_bots` 20 个且模型符合 §3、`schedule_list` 0 条、5 条 launchd 状态正常、`economist_check.py` 跑通、Zotero API 200。

---

## 10. 已知坑

### 10.1 Bot 读不到宿主状态（换机最大缺口）

`~/.dsh/` 下的名册、群设置、密钥库、会话库对 Bot 一律拒绝：
`Bots cannot read or modify DS Bot host state, secret store, credential, or database files.`
→ **无法用脚本导出 Bot 名册**。`list_bots` 只给约 150 字截断的指令，完整指令正文只能：
用户从 GUI 逐条复制，或由 Chief 重设后写回本文。

### 10.2 工作区路径硬编码用户名

所有 plist、`.env`、脚本都写死 `/Users/a997/…`。新机用户名不同要全局替换。

### 10.3 经济学人自动下载失败（TCC）

`local.economist.magazine.fetch` 连续三次 `exit 1`：
`PermissionError: [Errno 1] Operation not permitted: ~/Documents/学习记录/三组/经济学人原件`。
根因是 macOS 隐私授权：launchd 起的 `/usr/bin/python3` 没有 `~/Documents` 访问权（终端有，不代表 launchd 有）。
修法二选一：① 给 python3 完全磁盘访问权限；② 把目标目录移到 `~/Library/Application Support/EconomistMagazine/files`。

### 10.4 小体积 PDF 不一定是残包

9.6 MB / 84 页那期是**英国版文字版**（有文字层、`%%EOF` 在位），不是截断。
校验器已按「有无文字层」分档：文字版下限 5 MB / 每页 40 KB，图片版 20 MB / 每页 300 KB。

### 10.5 模型侧的坑

- 别用 `deepseek-v4.1-flash-free` 顶班：免费档独立保留策略与限流，本机未配置。
- Muse 的 403 是区域判定，换 key 无用。
- `effort` 只接受该模型支持的档位（DeepSeek：high/max；Hy4：none/high）。
- 套餐额度三档共享：5 小时 20%、每周 50%、每月 100%，换模型不换池子。

---

## 11. 待补清单

| # | 缺口 | 谁补 |
|---|---|---|
| 1 | 20 个 Bot 的**完整指令正文** | 用户 GUI 复制 / Chief 重设后写回本文 |
| 2 | 研究一组、学习二组、学习三组的 notice / mode / 成员 | Chief 或用户 |
| 3 | cc-switch 里的 OpenCode Go 配置与 key | 从 cc-switch 导出 |
| 4 | GUI 级设置（默认模型、审批策略、主题、自动更新） | 用户 |
| 5 | Hy4 读图能力实测结论 | 派一次带图任务后回填 §2 |

---

## 6. 2026-12-17 更新（OpenCode Go 模型更新 + 研究组精简）

### 6.1 当前模型清单（实测，OpenCode Go）

| 模型 | 上下文/输出 | 单价 $/M（in/out） | 月度额度 | 推理档 | 备注 |
|---|---|---|---|---|---|
| `deepseek-v4.1-flash` | 1M / 384K | 0.15 / 0.60 | 100 | low/high/max | 12-14 更新版；交付主力 |
| `deepseek-v4.1-flash-fast` | 1M / 384K | 0.30 / 1.20 | 20 | low/high/max | 实测 1.6s（普通 3.9s），2 倍价、额度小 |
| `hy4-flash` | 1M / 65K | 0.07 / 0.281 | 100 | none/high | 读多写少最便宜；长文写作会截断 |
| `mimo-v2.6-flash`（新） | 1M / 131K | 0.14 / 0.28 | 60 | low/high | 多模态（图/音/视频）；额度 60 不当主力 |

已下线：`muse-spark-1.3-contributor`（供应商名单已无）。四个模型都实测过带工具调用：
deepseek $8.82e-05/3.9s；fast $1.76e-04/1.6s；hy4 $2.77e-05/3.2s；mimo $3.23e-05/2.9s。

模型已写入 DSH profile `cordis.patch.yml` 的 `llm-pi-ai.config.providers.cc-switch-open-code-go.models`
（去掉 muse，加入 mimo 与 fast），`list_bot_models` 热生效。

### 6.2 当前 Bot 分配（关键任务 max、其他 high）

- **deepseek-v4.1-flash · max**（关键：主持/代码/核查）：Chief、Scout、Forge、Verifier、Tutor、Coach、Guide
- **deepseek-v4.1-flash · high**（写作/入库）：Scribe、Inker、Scriber、Notary
- **hy4-flash · high**（读多写少）：Sifter、Winnower、Gleaner、Culler、Miner、Ledger、Sleuth、Prober、Rover
- 提示词适配技能 `model-prompt-profiles` 已挂 20/20 Bot。

### 6.3 研究一组编制（精简为 5 人）

**保留**：Scout（主持，max）、Forge（实现，max）、Scribe（写作，high）、Verifier（核查，max）、
Sifter（文献筛选 + 全文抽取，hy4 high）。
**移出群聊**（Bot 保留）：Ledger、Winnower、Miner、Gleaner、Culler。
原因：组越大一次任务并行派的人越多，token 消耗越高。主持人指令与群公告已改成 5 人版阈值
（N≤4 四人全派 / 5–9 上 2 人 / 10–14 上 1 人 / ≥15 最小必要）。
学习一/二/三组编制不变（Tutor/Sleuth/Inker、Coach/Prober/Scriber、Guide/Rover/Notary）。

### 6.4 经验技能（skills/）

除原有 `dsbot-model-routing`、`pre-answer-research`、`user-profile`、`zotero-book-study`、
`zotero-literature-matrix` 外，新增：`team-dispatch`（群组派活强制协议）、`dsh-ops`（DSH 插件/网络/崩溃自愈）、
`literature-workflow`（检索→筛选→抽取→入库）、`web-download`（抓取/下载实战）、`homelab-ops`（仓库与边缘栈运维）、
`deliverable-conventions`（链接/Excel/语体/进度条规范）、`verification-habits`（自检与沉淀闭环）。
全部已软链到 `~/.agents/skills/`，DSH 会话可直接加载。
