---
name: dsbot-model-routing
description: 给 DS Bot 团队按「工作内容」分配模型、给新 Bot/新群聊选型、并按模型改写系统提示词的操作手册。当用户要求调整 Bot 模型、新增 Bot/群聊、或抱怨某个 Bot 干活质量/速度不对时使用。覆盖本机 OpenCode Go 套餐里的 deepseek-v4.1-flash、hy4-flash、muse-spark-1.3-contributor 三个模型的真实元数据、实测可用性与提示词差异。
---

# DS Bot 模型路由与提示词适配

## 什么时候用

- 用户要求「按工作内容给 Bot 分配模型」、新建 Bot 或群聊要定模型。
- 某个 Bot 明显变慢/变笨/答非所问，怀疑模型与任务不匹配。
- 需要把团队的模型配置写成可复现文档（换电脑）。

不适用：供应商故障、额度耗尽、纯网络问题。先看 `curl .../go/v1/usage` 的滚动/周/月三个百分比。

## 一、先查真实元数据，别凭记忆

模型能力以**供应商接口返回**为准，一次拿全：

```bash
# key 在 cc-switch 本地库里，不要把它打印出来
cd /tmp && cp ~/.cc-switch/cc-switch.db cc.db
KEY=$(sqlite3 cc.db "select json_extract(settings_config,'$.options.apiKey') from providers where id='cc-switch-open-code-go'")
curl -s -H "Authorization: Bearer $KEY" https://opencode.ai/inference/go/v1/models -o go-models.json
python3 -c "import json;d=json.load(open('/tmp/go-models.json'));[print(m['id'],m.get('limit'),m.get('go')) for m in d['data']]"
```

`go.monthly_usage` 是该模型在套餐里的月度额度（Go / Go Plus / Teams），`go.training` / `go.zdr` /
`go.limited_regions` 是能不能碰私有数据、能不能在境内用的硬判据。

## 二、三个模型的真实定位（2026-12-13 实测）

| | DeepSeek V4.1 Flash | Hy4 flash | Muse Spark 1.3 Contributor |
|---|---|---|---|
| 厂商 | DeepSeek | 腾讯混元 Hy4 低成本档 | Meta |
| 上下文 | 1,000,000 | 1,048,576（输入 983,040） | 1,048,576 |
| 单次输出上限 | **384,000** | **65,536** | 131,072 |
| 读图 | ✅ | ✅ | ✅ 图像/视频/PDF/音频 |
| 工具调用 | ✅ | ✅ | ✅ |
| 推理档位 | low / high / max（默认开） | none / high | minimal…xhigh |
| 价格（每 M） | $0.12 / $0.48（6 折期），缓存读 $0.0024 | 低价档 | 列表 $1.25 / $4.25（贡献者折扣价） |
| 月度额度(Go) | 100 | 100 | 60 |
| ZDR / 训练 | ZDR，不训练 | ZDR，不训练 | **不 ZDR，会拿去训练** |
| 区域 | 全球 | 全球 | **受限区域，本机直连 403** |

实测（`https://opencode.ai/zen/go/v1/chat/completions`，带 `x-opencode-session`）：

- `deepseek-v4.1-flash` → 200，约 4.3s，返回 `reasoning_content`。
- `hy4-flash` → 200，约 4.9s，`reasoning_content` 为中文。
- `muse-spark-1.3-contributor` → **403 `RegionError: This model is not available in your country`**；
  走本地 Clash 代理能过区域，但随后卡在
  `Every provider serving this model trains on request data`（工作区需开「允许训练数据的付费端点」）。

**结论：Muse 默认不给任何常驻 Bot**，只在「内容可公开 + 走代理 + 工作区开了训练开关」时临时用。

## 三、路由规则（一句话：读多写少 → Hy4；判断/交付/动工具链 → DeepSeek）

| 工作类型 | 例子 | 选型 | effort |
|---|---|---|---|
| 主持 / 调度 / 仲裁 | 各组长、Chief | DeepSeek | high |
| 写代码 / 跑命令 / 改配置 | 实现 Bot | DeepSeek | max |
| 核查 / 否决 / 复核 | 核查 Bot | DeepSeek | max |
| 写作 / 报告 / 论文 | 写作 Bot | DeepSeek | high |
| 入库 / 精确链接 / 富文本落库 | 入库 Bot | DeepSeek | high |
| 检索提炼 / 批量筛选 / 全文抽取 / 长文档 | 检索、筛选、抽取 Bot | **Hy4** | high |
| 公开 PDF/视频多模态分析 | 只在可公开时 | Muse | 按需 |

为什么：Hy4 是「大窗口、便宜、出文本短」的读活档（1M 上下文但只出 65k）；DeepSeek 是
「便宜、能出 384k、推理强、工具链稳」的交付档。把 20 个 Bot 全压在 DeepSeek 上浪费额度，
把交付类 Bot 换到 Hy4 会因 65k 输出上限和只有两档推理而掉质量。

## 四、怎么应用（非 Main Bot 不能改别人）

```text
# 自己
update_bot(model="cc-switch-open-code-go/hy4-flash", effort="high")
# 别人：只能托 Main Bot
delegate_work(to="Chief", goal="对 Ledger 调 update_bot(model=..., effort=...)，只改模型与推理档，不要动 instructions")
```

**先试点再批量**：把 1 个低风险 Bot（如 Ledger）切到 Hy4，让它做一次带工具的小任务（读文件 +
写一行结论），确认工具调用与中文输出正常，再批量切。失败就回退 DeepSeek。

改完必须 `list_bots` 复核模型字段真的变了；`update_bot` 省略的参数不会被清空，但
**instructions 是整段替换**——拿不到现有全文时绝不传 instructions。

## 五、提示词适配（同一个 Bot 换模型要跟着改）

### DeepSeek V4.1 Flash
- 指令可以长、可以分层：角色 → 硬规则 → 交付格式 → 判据；它对长系统提示耐受度高。
- 默认就在推理，但「要不要给结论」必须写死：先结论、再证据、再未查到。
- 明确禁用重复：不要复述工具已展示的内容，不要把链接贴两遍。
- 输出上限 384k：长文档可以一次写完，但仍要求分节。

### Hy4 flash
- 指令要短、要结构化：一段角色 + 3–6 条硬规则 + 一个输出 schema，别写长篇散文式要求。
- **必须给输出格式**（JSON 字段 / 表格列名 / 「只输出 X」），否则容易自由发挥、把筛选写成读后感。
- **单次输出控制在 8k 字以内**，长文分块；它的硬上限只有 65k，且中文推理会占额度。
- 明确写「不要输出思考过程/客套话，只要结果」，它会倾向先复述用户诉求。
- 推理只有 none/high 两档：要快就 none，要判断就 high，没有中间档。

### Muse Spark 1.3 Contributor（仅公开材料）
- 英文/结构化提示更稳；可直接喂 PDF/视频（这是它相对另两个的独有能力）。
- 五档 effort（minimal/low/medium/high/xhigh），按任务难度选，别一律 xhigh。
- **数据会被用于训练**：永远不放用户私有资料、病历、Zotero 原文、家庭网络配置。

## 六、新建 Bot / 新建群聊的选型流程

1. 先写清这个 Bot 每天干什么：读的量 vs 写的量、要不要动工具、产出有多长、数据敏不敏感。
2. 按第三节的表选模型；拿不准就用 DeepSeek（默认最稳）。
3. 新群聊本身不绑模型：按「谁主持、谁执行」分配——主持人必须 DeepSeek（工具编排稳），
   执行层按工作类型分。
4. 提示词按第五节对应模板写；换模型时同步换提示词，不要只换模型。
5. 改完 `list_bots` 复核，并在 homelab `docs/DS-BOT-TEAM.md` 的花名册里更新一行。

## 七、坑

- **别用 `deepseek-v4.1-flash-free` 顶班**：免费档有独立保留策略与限流，本机配置里没有它。
- **Muse 的 403 是区域判定，不是 key 问题**；换 key 无用。
- **`effort` 只接受该模型支持的档位**：DeepSeek 是 high/max（低档也不要用），Hy4 是 none/high。
  设错会报错或静默回落。
- **额度是三档共享的**：5 小时 20%、每周 50%、每月 100%，换模型不换池子；批量任务前先看 usage。
- **不要把模型名当版本号**：`deepseek-v4-flash`（10 月已弃用）≠ `deepseek-v4.1-flash`。
