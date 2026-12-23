# AI 历史挖掘 · Codex 会话（2026-10-24 ~ 2026-11-13）

> 生成日期：2026-12-23。主数据源：`/Users/a997/.codex` 下 `sessions/` + `archived_sessions/` 共 65 个 rollout（`*.jsonl` / `*.jsonl.zst`），辅以 `thread_history_1.sqlite`、`state_5.sqlite`、`session_index.jsonl`、`codex-chatgpt-web/responses-state.json`、`ai.opencode.desktop/drafts.sqlite`、`Claude-3p` 会话 JSONL。
> 原始人类消息导出（已脱敏，334 行，行号即本文 `[NNN]`）：[codex-user-messages.jsonl](/Users/a997/Documents/Codex/history-export/codex-user-messages.jsonl)；全量消息（含 assistant，1397 行）：[codex-messages.jsonl](/Users/a997/.dsh/bot/workspace/_work/codex-messages.jsonl)；元数据索引：[codex-meta.json](/Users/a997/.dsh/bot/workspace/_work/codex-meta.json)；抽取与清洗脚本：[extract_codex.py](/Users/a997/.dsh/bot/workspace/_work/extract_codex.py)。
> 口径声明：**「查到的」** = 从原始 JSONL / SQLite 解压逐条计数或直接引述的原话；**「推断的」** = 主题归属规则、工作流归纳、偏好与教训提炼。二者在文中分开标注。未标明时区的 UTC 时间按原始记录标注（ISO Z），本地时间按 UTC+08:00 注记。

## 1. 数据源清单与大小（查到的）

| 路径 | 大小 / 规模 | 类型 | 是否含可读聊天正文 |
|---|---|---|---|
| [~/.codex/sessions](/Users/a997/.codex/sessions) | 60 个 rollout（部分 `.zst`）；42423 解压行 | Codex CLI / 桌面 rollout JSONL(+zstd) | **是（主源）** |
| [~/.codex/archived_sessions](/Users/a997/.codex/archived_sessions) | 5 个 rollout | 归档 rollout | **是** |
| [~/.codex/thread_history_1.sqlite](/Users/a997/.codex/thread_history_1.sqlite) | 34.4 MB；`thread_items` 10379 行 | SQLite | **是（补充 118 条）** |
| [~/.codex/state_5.sqlite](/Users/a997/.codex/state_5.sqlite) | 483 KB；`threads` 49 行 | SQLite | 仅元数据（标题/cwd/时间） |
| [~/.codex/session_index.jsonl](/Users/a997/.codex/session_index.jsonl) | 65 行 | JSONL | 仅 thread_name 映射 |
| [~/.codex-chatgpt-web/responses-state.json](/Users/a997/.codex-chatgpt-web/responses-state.json) | 4.9 MB | 响应状态 JSON | 部分：33 个 resp 状态含 215 条 message，清洗去重后仅 1 条新的人类文本（注入指令残片），其余与 rollout 重复 |
| [~/.codex-chatgpt-web/diagnostics/browser-turns](/Users/a997/.codex-chatgpt-web/diagnostics/browser-turns) | 681 个 JSON | UI 诊断快照 | **否**（checkpoint/titleChars 等状态） |
| [~/.codex-chatgpt-web/versions](/Users/a997/.codex-chatgpt-web/versions) | 6.1.17 / 6.1.18 的 node_modules 与 bun | 运行时二进制 | **否**（占该目录 304 MB 绝大部分） |
| [~/Library/Application Support/Claude-3p](/Users/a997/Library/Application%20Support/Claude-3p) | 293 MB（`claude-code/2.1.299` 二进制 247.9 MB；vm_bundles 46 MB `.partial`） | Electron/VM | 仅 1 个会话 JSONL：20 行，2026-10-19，唯一人类消息 `hi`；IndexedDB leveldb 2814 B，无聊天 |
| [~/Library/Application Support/ai.opencode.desktop/drafts.sqlite](/Users/a997/Library/Application%20Support/ai.opencode.desktop/drafts.sqlite) | 28 KB；`document` 13 行 | SQLite | **部分**：`opencode.global.dat:prompt-history` 含 10 条人类 prompt（约 11-13，见 §5/§6），其余为空草稿 |
| [~/.cc-switch/cc-switch.db](/Users/a997/.cc-switch/cc-switch.db) | 13.4 MB；21 张表 | SQLite | **否**（配置/用量/代理日志，116 MB 目录含 providers 13、proxy_request_logs 15606、session_log_sync 641 等） |
| [~/.openviking](/Users/a997/.openviking) | `pending` 10464 个文件 + `state` | 记忆缓冲 | 无可读对话正文 |

> 合规：未读取 `auth.json`、`.env`、`secrets/`、`config.json` 等凭证文件。导出与本文对 `sk-`、JWT（`eyJ...`）、`Bearer`、`/share/<长 token>` 及 `api_key/token/password/cookie/密钥是` 字段值统一替换为 `[REDACTED]`；原始会话中出现过 1 个 JWT 类访问令牌与 1 个 `sk-` 类密钥，均已打码。

## 2. 文件 / 表 schema（查到的）

**Codex rollout JSONL（每行一条记录）**
- 顶层字段：`timestamp`、`type`、`payload`（部分记录为字符串，需容错）；`type` 枚举：`session_meta`、`event_msg`、`response_item`、`reasoning_item`、`turn_context`、`task_complete`、`token_count_event`、`user_message`、`state_update`、`web_search_call` 等。
- `session_meta.payload`：`id`（thread_id）、`timestamp`、`cwd`、`originator`（`codex_cli_rs` / `codex_desktop` 等）、`cli_version`、`source`、`model_provider`、`env_context`、`executable`；**部分旧文件无 `session_meta`，thread_id 需从文件名与 `state_5.threads` 对齐**。
- `event_msg.payload.type`：`item_completed`（含 `item` 对象）、`user_message`、`agent_message`、`task_complete`（`last_agent_message` 可能为 dict，需转文本）、`token_count`、`steering` 等。
  - `event_msg` + `item_completed` → `item.type`：`user_message`、`agent_message`、`agent_reasoning`、`command_execution`、`file_change`、`mcp_tool_call`、`dynamic_tool_call`、`web_search`、`view_image`、`plan_update`、`patch_apply`、`collaboration`、`error_event` 等。
  - 人类消息正文在 `item.content`（list of `{"type":"input_text","text":...}` 或纯字符串）；assistant 正文在 `item.content`（`output_text`）或 `item.text`。
- `response_item.payload.type`：`message`（`role` ∈ `user`/`assistant`/`developer`，`content` list of `input_text`/`output_text`）、`reasoning`、`function_call`、`function_call_output`、`custom_tool_call`、`custom_tool_call_output`、`web_search_call`、`gemini_interaction` 等。

**SQLite**
- `thread_history_1.sqlite`：`thread_items(thread_id TEXT, rollout_path TEXT, item_id TEXT, item_type TEXT, created_at_ms INTEGER, item_json TEXT)`；`item_type` 含 `userMessage`、`agentMessage`、`agentReasoning`、`commandExecution`、`mcpToolCall`、`eventMsg`、`dynamicToolCall`、`webSearch`、`planUpdate` 等；人类正文在 `item_json.content`，assistant 正文在 `item_json.text`。
- `state_5.sqlite`：`threads(id,title,first_user_message,cwd,created_at,updated_at,status,archived,archived_at,source,model_provider,cli_version,parent_thread_id,forked_from_id,...)49 行`；另有 `thread_turns`、`thread_sections`、`projects`、`remote_control_enrollments` 等 20 张表（含 token 用量与缓存统计，未逐行导出）。
- `session_index.jsonl`：`{"id": thread_id, "thread_name": ..., "updated_at": ...}` 65 行，用于补齐无标题线程。
- `ai.opencode.desktop/drafts.sqlite`：`document(key TEXT, value TEXT)` 13 行 + `blob` 0 行；`value` 是 JSON，含 `prompt` 数组与 `{"type":"text","content":...}`。

## 3. 消息 / 会话总量统计（查到的）

| 指标 | 数值 | 说明 |
|---|---|---|
| rollout 文件 | 65 | `sessions` 60 + `archived_sessions` 5 |
| 解压总行数 | 42423 | 0 文件解析失败（修复 `task_complete.last_agent_message` 为 dict 的类型容错后） |
| 去重后消息总数 | 1397 | 按 `(thread_id, role, sha1(text))` 去重 |
| 人类消息 | 334 | 57860 字符；含 3 条 `<send_user_message_question_reply>` 选择题卡片答复 |
| assistant 消息 | 1063 | 259612 字符；含 `task_complete.last_agent_message` |
| 线程数 | 65 | 时间跨度 2026-10-24T06:51:54.639Z ~ 2026-11-13T14:42:24Z（约 20 天） |
| 来源分布 | rollout:event_msg 983 / rollout:response_item 296 / sqlite:thread_items 118 | 后两者主要补旧格式与若干 11-12/11-13 记录 |
| 消息长度 | 短确认（"继续"/"好了"/"你直接弄"）约 40%，>200 字任务书约 8% | 与后续 DSH 会话（382 条/31 实质会话）相比，本段更偏"连续调试 + 短指令" |
| 无 assistant 回复的线程 | 2 | `01a1d559`/`01a1d55b`（11-13 小说音频导入，会话未完成即中断） |

清洗口径（**查到的规则，推断的归类**）：去掉 Codex 桌面拼接的 `# Files mentioned by the user:` 前缀、注入的 `# AGENTS.md instructions` / `<INSTRUCTIONS>` / `<environment_context>` / `<app-context>`、UI 标签 `<external_codex_apps_open_page>`；`<image ...>` 记为 `[图片]`。

**主题聚类（推断；互斥主主题，分母 = 334 条人类消息，按关键词优先级归类）**

| 主主题 | 条数 | 占比 | 典型线索 |
|---|---:|---:|---|
| 其他 / 短回复与追加指令 | 136 | 40.7% | "继续""怎么还不行""给我个代码让我从终端下载吧"——绝大多数是上一主题的上下文延续 |
| 有声书 / Audiobookshelf / 字幕 / 转写 | 50 | 15.0% | `[113]`「在我的mac上的docker上部署audiobookshelf然后能不能不通过tailscale让我在别的地方也能访问」；`[140]`「现在spoken page打开音频和字幕特别卡，想办法优化优化」 |
| Codex / DSH / API / 模型 / 桥接 | 48 | 14.4% | 云端 Codex、webcodex 桥接、DeepSeek 免费 API、七牛 API 接入 DSH |
| 115 / 网盘 / WebDAV / NAS / 存储 | 37 | 11.1% | 115desktop WebDAV、3T 机械硬盘坏道、NAS 小说音频去重导入 |
| 网络 / Cloudflare / IPv6 / 域名 / 远程 | 28 | 8.4% | `[154]`「这个方法安全性够吗。以及你检查一下我的网络的ipv4和ipv6能不能用」；`[307]`「那你确认拿没拿到 ipv6…内网穿透或者 ddns」 |
| Docker / 部署 / GitHub / 运维 | 12 | 3.6% | mossdock-deploy、Immich 模型、容器迁移与备份 |
| 文献 / Zotero / 综述 / 论文 | 8 | 2.4% | `[102]`「根据下面这些参考文献，写一篇材料基质刚度对细胞衰老的影响的综述文章…约 4000 字」 |
| HypnosisWeb / 网页开发 | 6 | 1.8% | 催眠网页固定端口修复、上传 filebin.zip |
| 学习站 / 经济学人 / 单词 / 英语 / MN | 5 | 1.5% | 经济学人音频监测、每日词测、Spoken Page 改版 |
| 牙科 / 医学课件 / 病历 | 4 | 1.2% | 牙周小讲课、急性牙痛 PPT 与演讲稿、病历作业 |

> 多标签命中（同一条可涉及多个主题）为：Codex/DSH/API 73、有声书 50、115/NAS 47、网络 39、Docker/GitHub 36、网页 28、学习站 26、文献 16、牙科 7。

## 4. 反复出现的项目与工作流（推断，基于 assistant 结论与用户持续指令）

### 4.1 有声书 / Audiobookshelf / 字幕转写 / 学习插件（50 条，贯穿 11-05 ~ 11-13）
- **主线**：Mac Docker 部署 audiobookshelf → 免 Tailscale 外网访问 → 115 小说音频去重导入（26 本、约 100 GiB）→ 自动分章（定时全库扫描改为"新书静止 5 分钟"事件触发）→ Whisper/ML 转写生成 SRT + 整本文稿 TXT → 浏览器插件（Echo Reactor / 字幕管理器 v1.4.4 / LR 桥接 v1.2.3）做双语字幕、查词、遮挡、逐句循环与 Anki `.apkg` 导出。
- **关键实现与判据**：Spoken Page 13379 基于原版 13378 改；用 ARM64 原生镜像避免 x86 模拟；预加载 + 二分查找 SRT，本机 50 ms / Tailscale 38 ms（71 项测试通过）；词级时间戳替代句级，避免 `Chapter Two` / `Nineteen-thirty-two` 合并导致章时间偏早，规范为 `Chapter 2` / `1932`；新增 SRT 不自动刷新 ABS 索引，需显式触发；M2 Metal 加速替代慢速 CPU；关闭"自动匹配/自动分章"改手动。
- **公开与私有产物**：`https://github.com/wzs2004/audiobookshelf-transcription-manager`（公开，密钥未提交）、私有 `audiobookshelf-private-kit` v1.2.3、统一访问入口 `https://books.mossdock.autos/`；Chrome 商店上架未完成。`mossdock-deploy` 提交 `033830e`。
- **11-13 中断任务**：NAS 小说音频去重补齐导入 ABS（按书与音轨数量双重比对，补缺不重复），`01a1d559`/`01a1d55b` 只有人类需求、无 assistant 回复。OpenCode 草稿 prompt-history 中也有同题迭代（"不要重复导入""看它底下音频数量一不一样""在 115 客户端页面下载没有的书"）。

### 4.2 115 网盘 / WebDAV / NAS 存储 / Immich（37 条，10-24 ~ 11-12）
- **10-24**：APFS 容器 disk3 删除分区并扩展 disk4（禁止抹 Macintosh HD）；115-desktop WebDAV `11501` 端口 + Tailscale `100.93.232.29`；B站 [BV1zC9AYUE3Y](https://www.bilibili.com/video/BV1zC9AYUE3Y/) 讲解的 115 STRM 复现。
- **10-26/27**：Zotero 附件走 115 WebDAV（只同步附件不同步数据库）；Immich `UPLOAD_LOCATION` 指向外置盘；Immich 3.3.5（M2/8GB CPU 模式）模型 `buffalo_l`、`ViT-B-32__openai` 从 hf-mirror 手工下载替换 ONNX 后 healthy。
- **11-12**：3 TB USB 机械硬盘（"nas"盘）坏道检查，macOS SMART 报 `Not Supported` / `Operation not supported by device`，全盘扫 3 TB 而非已用 586 MB，`Verified` 不等于无坏道；Caddy + 家庭公网 IPv6 直连 `dav6` 绕过 Cloudflare 100 MB 上传上限，`dav.mossdock.autos/zotero/` 实测 CRUD 成功。

### 4.3 网络 / Cloudflare / IPv6 / 域名（28 条，11-07 ~ 11-12）
- 对比 Tailscale、ngrok、Cloudflare Tunnel、公网 IPv6、DDNS；结论 Cloudflare Tunnel 相对安全但免费/Pro 单次 HTTP 上传上限 100 MB，ngrok 免费 1 GB 流量不适合听书；`mossdock.autos` 注册成功但长期 `clientHold/serverHold`；家网 TP-Link 与光猫链路导致公网 IPv4/IPv6 入站不稳定，校园网/热点均超时，尚不能定位具体设备。
- 最终路径：Caddy + `dav6` IPv6 直连绕过 Cloudflare 传输限制；`books6` IPv6 地址在 11-13 OpenCode 会话中仍报访问不了。

### 4.4 Codex / DSH / API / 模型与桥接（48 条，11-04 ~ 11-12）
- 11-04/05 反复尝试启用远程控制与云端 Codex、部署 `webcodex` + `codex-chatgpt-web` 桥接、建立私有 `wzs2004/codex-workspace` 仓库；桥接缺 `cwd` 导致 `stream disconnected before completion: ChatGPT web turn is missing cwd in trusted Codex environment context`，类比项目 `chatgpt-web-provider`、`browser-llm-bridge`；用户被要求 ⌘Q 重启 Codex（电脑控制规则禁止代操作 Codex 与代填认证密钥）。
- 11-10/11 申请 DeepSeek 免费 API、尝试腾讯云（2026-10-01 停发机器翻译新免费包）、Azure Translator（学生订阅 0 个订阅），最终成功创建带用量限制的 `deepseek-trial` API Key；11-13 OpenCode 草稿中出现"把 OpenCode Go / 七牛 API 接入 DeepSeek Harness"。
- 11-12 ChatGPT Web GPT 接入与 `WEB_GPT_OK` 测试；额度与区域价格讨论（土耳其 Plus ₺499.99 → ₺999.99）。

### 4.5 文献综述 / 学习材料 / 课件（17 条，10-24 ~ 11-11）
- `[102]` 材料基质刚度对细胞衰老影响综述（约 4000 字，48 篇文献）；`[227]` 拒绝照搬《Cell–extracellular matrix mechanotransduction in 3D》框架，重写约 3956 汉字 + 36 篇文献，不沿用其行文；明确"未取得原书正文、未核实页码，不编造页码"。
- 牙周小讲课 Word 仿去年格式精简版（`outputs/2026牙周小讲课记录_仿去年格式精简版.docx`）；急性牙痛 10 分钟 PPT（13 页 → 17 页、14 张配图、GB/T 7714—2025、删除全部备注、每页正文单文本框）；口腔充填/根管病历作业；经济学人音频每 3 天监测 + 每日 5 词测验 + Mac 通知。
- HypnosisWeb 催眠网页：修复"端口随机导致数据丢失"→固定端口，上传 `filebin.zip`（37 MB 包内源码仅 0.28 MB）。

## 5. 用户偏好与采纳 / 纠正习惯（推断，附原话证据）

| 偏好 / 习惯 | 证据（导出行号 + 日期） | 具体表现 |
|---|---|---|
| **格式必须先仿既有模板，再精简内容** | `[25]` `[34]` `[35]` 2026-10-24（`01a16d5d`） | "不是，排版要和去年那个 word 格式啥的一样""然后正文内容太多了帮我缩减"；`[227]` 综述亦反对照搬指定文献框架 |
| **不接受凭空补全，宁可说查不到** | `[233]` 2026-11-10、11-11 `01a1ca7c` | assistant 明确承认未取得 4 部教材完整正文、未核实页码，拒绝编造 |
| **安全边界优先，密钥不进聊天** | `[118] 2026-11-06`（"看一下我本地 audiobookshelf 密码是啥"）、10-24 转写任务 | assistant 明确"密钥别发聊天里"；多次自动安全检查拦截读密码、自动登录、改密、删除订阅与旧仓库，均不绕过并告知用户手动操作 |
| **反复迭代、短指令高频反馈** | 40.7% 为短确认/追加指令 | "继续啊""怎么还不行""你直接弄吧"；11-11 后采取"短步骤、及时反馈"减少连接超时 |
| **要可复现的自动化，而非手工一次性** | 11-06/07 分章与转写、11-08 删除 learning 网站并自动化部署、11-12 备份 | 要求 Docker + macOS 监听服务、事件触发、定时监测、写进 `mossdock-deploy` |
| **自托管优先、规避订阅/云厂商限制** | `[113]`、`[154]`、`[307]` | 免 Tailscale、绕 Cloudflare 100 MB、绕 Google Workspace 土耳其区涨价；"所有有价值经验都传回 homelab"在后续 DSH 会话强化 |
| **对"声称完成"较敏感，要求真实运行状态** | 11-08 `01a1bb6b`、11-12 `01a1ce8e` | 要求区分"代码已发布"与"线上已更新"，确认 IPv6 是否真正拿到 |

> OpenCode prompt-history 10 条（约 11-13，[drafts.sqlite](/Users/a997/Library/Application%20Support/ai.opencode.desktop/drafts.sqlite)）印证同类偏好：要求"重复不要重复导入""书底下音频数量一不一样要补齐""操控 115 客户端页面下载"——**操作粒度要求到具体 UI 与数量校验，不满足于模糊完成**。

## 6. 失败与教训清单（查到的，按日期）

| 日期 | 主题 | 失败现象 / 原始错误 | 根因与处置（assistant 结论） |
|---|---|---|---|
| 10-24 | APFS 分区 | 恢复失败 `OSStatus 22` | 需逐卷确认，勿抹 Macintosh HD |
| 10-24 | 115 API | `770004，已达到当前访问上限，请稍后再试` | 目录查询限流；转 WebDAV/延迟重试 |
| 10-24 | 语音转写 | macOS 原生语音识别被隐私权限终止；whisper.cpp 下载超时 | 改离线方案但因无 `OPENAI_API_KEY` 停止；明确密钥不发聊天 |
| 10-26/27 | Zotero / 115 WebDAV | Zotero 只同步附件不同步数据库；115-desktop WebDAV 根目录实为 `~/Downloads` | 端口 11501 与 Zotero 分开，路径需核对实际挂载 |
| 10-27 | Immich 模型 | Docker Hub Valkey 拉取超时；hf-mirror 重定向 `cas-bridge.xethub.hf.co` 卡住，留下 0 字节 `.incomplete` | 手工下载 ONNX 替换；模型按需触发下载，容器 `healthy` ≠ 模型可用；勿清 `/cache` |
| 11-04/05 | 远程控制 / 云端 Codex | Chrome 控制连续超时，配置反复卡住 | assistant 道歉"此前让你反复重试，却没明确说明这个限制"；电脑操作规则禁止代填认证密钥与重启 Codex；云环境 CLI 无创建/重置接口 |
| 11-05/06 | 经济学人音频 | `HEAD 200 / GET 401`；Bypass Paywalls Clean v4.4.8.5 无法下载 | 付费内容需授权，改官方免费播客；朗读服务限无障碍人群，不得批量搬运 |
| 11-05/06 | Spoken Page | 401："HTTP 下 Cookie 仅 HTTPS" | 改 HTTPS 并修正字幕触发 ABS 索引更新；ARM64 原生构建避免 x86 模拟 |
| 11-07 | 115 大 M4B | 签名失效 HTTP 403 | 记录失败项，不塞占位文件；本机空间 100 GiB vs 余量 36 GiB 不足 |
| 11-07 | 域名 | `mossdock.autos` `clientHold/serverHold` | 需实名/邮箱验证；Cloudflare Free/Pro 单次 HTTP 上传 100 MB 上限 |
| 11-07 | 自动分章 | 全库定时扫描慢且反复 | 改"新书静止 5 分钟"事件触发，14 项测试通过；缺 `ABS_API_TOKEN` |
| 11-08 | 字幕漏判 | 旧"整期字幕"与插件"单篇音轨字幕"命名不一致 | 统一命名；CPU 转写慢改 M2 Metal；关闭自动匹配/分章 |
| 11-08 | 线上更新 | 服务器更新被安全检查拦截 | 明确不能把"代码已发布"误报成"线上已更新"；插件改依赖 `https://books.mossdock.autos/` |
| 11-09/10 | 翻译 API | 腾讯云 2026-10-01 停发机器翻译新免费包；Azure 学生订阅 0 个订阅 | 需邮箱验证/改供应商 |
| 11-10 | Docker 卸载 | 多按一次删除快捷键误触 UU 远程提示 | 系统拦截，未删；确认键位再操作 |
| 11-10 | 字幕章节时间 | 上句结尾 + `Chapter Two` + 下句合并，章时间偏早 | 改词级时间戳并规范 `Chapter 2` / `1932`；只生成 SRT 不生成 TXT；71 项测试通过 |
| 11-11 | PPT 页码 | 无原书正文与页码 | 拒绝编造；"短步骤、及时反馈"缓解连接超时 |
| 11-11 | 备份 / 删旧仓库 | 旧仓库删除被安全检查拦截，17 项测试 16 通过 1 跳过 | 保留旧仓库，要求用户手动到 GitHub Danger Zone |
| 11-12 | IPv6 / 网络 | 校园网与热点均超时，不能确定是光猫还是 TP-Link 拦 IPv6 入站 | 给 Caddy + IPv6 直连方案，明确未定位到设备 |
| 11-12 | Codex Web GPT | `stream disconnected before completion: ChatGPT web turn is missing cwd in trusted Codex environment context` | 桥接需传 `cwd`；参考 `chatgpt-web-provider`、`browser-llm-bridge` |
| 11-12 | 硬盘 SMART | `Not Supported` / `Operation not supported by device` | macOS USB 桥不支持 SMART；全盘 3 TB 扫描耗时预估，Verified ≠ 无坏道 |
| 11-13 | 小说音频导入 | 会话 `01a1d559`/`01a1d55b` 无 assistant 回复即中断 | 任务未完成；OpenCode 草稿显示用户继续在另一客户端迭代 |

## 7. 架构决策（查到的，推断的取舍理由）

| 日期 | 决策 | 放弃的方案 | 理由 / 约束 |
|---|---|---|---|
| 10-24 | APFS 容器内删 disk3 分区扩展 disk4；115-desktop WebDAV `11501` + Tailscale | 抹盘重装 | 保留 Macintosh HD 数据；需手机上传与 Immich 外置盘 |
| 10-27 | Immich 模型改 hf-mirror 手工下载 ONNX 替换 | 自动拉取 | hf-mirror 重定向到不可达 CDN，0 字节残留 |
| 11-05 | Spoken Page 13379 独立分支 + ARM64 原生镜像 | 原版 13378 + x86 模拟 | 需改版功能与性能，M2 上模拟开销大 |
| 11-06 | 自动分章改事件触发（静止 5 分钟） | 每 90 秒分段 / 全库定时扫描 | 冗余请求与漏判；用户明确要求去分段 |
| 11-07 | Cloudflare Tunnel 作外网入口 + `mossdock.autos` | 暴露公网端口（无保护） | 相对安全；但受 100 MB 单次上传限制 |
| 11-07 | 公开 `audiobookshelf-transcription-manager`，私有 `audiobookshelf-private-kit` | 全部私有或全部公开 | 通用工具可共享，个人配置/凭据必须隔离；密钥未提交 |
| 11-08 | 统一 `https://books.mossdock.autos/` 作为插件依赖域名 | 本机/局域网域名 | 跨设备可用性 |
| 11-08 | "一本书一任务一份整本文稿 TXT" + 词级时间戳 | 整期字幕 / 句级时间戳 | 命名一致性与章节时间准确 |
| 11-09 | 综述重写，不沿用指定综述框架 | 仿《Cell–extracellular matrix mechanotransduction in 3D》 | 用户否定其思路与行文方式 |
| 11-11 | 未核实页码时拒答 | 据记忆编造页码 | 证据不足直说 |
| 11-12 | Caddy + 家庭公网 IPv6 直连 `dav6` | 继续走 Cloudflare 传大文件 | 绕开 100 MB 限制，`dav.mossdock.autos/zotero/` CRUD 实测通过 |
| 11-12 | 备份加密 20 个凭据文件、3 个旧仓库归档保留 | 删除旧仓库 | 安全检查拦截破坏性操作，改为用户手动 |

## 8. 明确不可读 / 未找到的部分（查到的）

1. `~/.codex-chatgpt-web/diagnostics/browser-turns/` 681 个 JSON：仅 UI 状态快照，**无对话正文**。
2. `~/.codex-chatgpt-web/versions/`：仅运行时依赖与二进制，**无对话正文**；`responses-state.json` 33 个 resp 状态中 215 条 message 经清洗去重后仅 1 条新文本（注入指令残片），无实质新对话。
3. `~/Library/Application Support/Claude-3p/`：293 MB 几乎全为 `claude-code` 二进制与 `.partial` 包；唯一会话 JSONL 只有 1 条人类消息 `hi`（2026-10-19），IndexedDB 2814 B **无聊天正文**。
4. `~/Library/Application Support/ai.opencode.desktop/`：无会话正文库；只有 `drafts.sqlite` 的 10 条 prompt-history（已纳入 §5/§6），其余为空草稿与 Chromium 缓存。
5. `~/.cc-switch/`：13.4 MB 数据库为 provider、模型定价、用量与代理日志，**无用户对话正文**；未读取其中可能含凭据的字段。
6. `~/.openviking/`：`pending` 10464 个文件与 `state` 目录，未找到可读对话。
7. Codex 旧 rollout 中 16 个线程仅存在于 `thread_history_1.sqlite`（部分 `cwd` 为空，已从 `state_5.threads` 补齐）；其中 2 个 11-13 线程无 assistant 回复，内容不可追溯至结论。
8. 图片内容（截图 `[图片]`）与 115/NAS 大音频文件未打开，因此"按图判断"的细节仅采用 assistant 当时的文字结论，未独立复核图像；11-12 网络未定位到具体设备（光猫 vs TP-Link），11-10 教材页码未核实。

## 9. 抽样回查（查到的，3 条）

| # | 导出行 / 日期 | 引文节选 | 原始文件与校验 |
|---|---|---|---|
| 1 | `[113]` 2026-11-05 | 「在我的mac上的docker上部署audiobookshelf然后能不能不通过tailscale让我在别的地方也能访问」 | [rollout-2026-11-06T00-00-21-01a1ac70-9472-7813-9b1e-874d92e5cae3.jsonl](/Users/a997/.codex/archived_sessions/rollout-2026-11-06T00-00-21-01a1ac70-9472-7813-9b1e-874d92e5cae3.jsonl) 逐字命中 |
| 2 | `[154]` 2026-11-07 | 「这个方法安全性够吗。以及你检查一下我的网络的ipv4和ipv6能不能用。第三就是我看google workplace上用土耳其区买一个域名…」 | [rollout-2026-11-07T23-13-29-01a1b585-206a-7f22-8802-7e524dfd1d11_01a1b692-64aa-7cc2-a9f1-c6ba5fab56df.jsonl](/Users/a997/.codex/archived_sessions/rollout-2026-11-07T23-13-29-01a1b585-206a-7f22-8802-7e524dfd1d11_01a1b692-64aa-7cc2-a9f1-c6ba5fab56df.jsonl) 逐字命中 |
| 3 | `[307]` 2026-11-12 | 「那你确认拿没拿到 ipv6.以及我看内网穿透或者什么的 ddns 这些是什么，能不能用」 | [rollout-2026-11-12T14-59-52-01a1ce8e-416f-73d1-9728-bf12b39fd4a1.jsonl](/Users/a997/.codex/archived_sessions/rollout-2026-11-12T14-59-52-01a1ce8e-416f-73d1-9728-bf12b39fd4a1.jsonl) 逐字命中 |

> 表中链接为 `codex-meta.json` 记录的 rollout 绝对路径（3 条均位于 [~/.codex/archived_sessions](/Users/a997/.codex/archived_sessions)），已对解压后的原始字节逐字核对 `OK`。

## 10. 与后续 DSH 历史的时间衔接（推断）

本段覆盖 2026-10-24 ~ 11-13 的 Codex 会话，主题重心是 **Audiobookshelf / 115 WebDAV / IPv6 直连 / 字幕转写插件 / Codex 云端桥接**；[AI_HISTORY_DSH.md](/Users/a997/Documents/Codex/mossdock-homelab/docs/AI_HISTORY_DSH.md) 覆盖 2026-11-21 ~ 12-23，重心转为 **DS Bot 团队、文献检索与 Zotero、MarginNote 学习集、Excel 汇总表**。两者之间的 11-14 ~ 11-20 无本地 Codex rollout；11-13 OpenCode 草稿的「OpenCode Go / 七牛 API 接入 DeepSeek Harness」「books6 IPv6 访问不了」正好构成两段之间的过渡线索。
