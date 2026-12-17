---
name: dsbot-model-routing
description: 给 DS Bot 团队按「工作内容」分配模型、给新 Bot/新群聊选型、并按模型改写系统提示词的操作手册。当用户要求调整 Bot 模型、新增 Bot/群聊、或抱怨某个 Bot 干活质量/速度不对时使用。覆盖本机 OpenCode Go 套餐的真实模型元数据、实测可用性、成本、额度与提示词差异，以及如何把新模型登记进 DSH。
---

# DS Bot 模型路由与提示词适配

## 什么时候用

- 用户要求「按工作内容给 Bot 分配模型」、新建 Bot 或群聊要定模型。
- 某个 Bot 明显变慢/变笨/答非所问，怀疑模型与任务不匹配。
- 供应商更新了模型清单，需要重新选型。

不适用：供应商故障、额度耗尽、纯网络问题。先看 `curl .../go/v1/usage` 的滚动/周/月三个百分比。

## 一、先查真实元数据，别凭记忆

```bash
# key 在 cc-switch 本地库里，不要把它打印出来
cd /tmp && cp ~/.cc-switch/cc-switch.db cc.db
KEY=$(sqlite3 cc.db "select json_extract(settings_config,'\$.options.apiKey') from providers where id='cc-switch-open-code-go'")
curl -s -H "Authorization: Bearer $KEY" https://opencode.ai/zen/go/v1/models -o go-models.json
python3 - <<'EOF'
import json
for m in json.load(open('/tmp/go-models.json'))['data']:
    print(m.get('id'), m.get('limit'), m.get('go'))
EOF
```

关键字段：`go.monthly_usage`（套餐月度额度）、`go.training` / `go.zdr`（能不能碰私有数据）、
`go.limited_regions`（境内可用性）、`limit`（上下文/输出上限）、`capabilities.reasoning.effort`（可用推理档）、`cost`（单价）。

## 二、当前模型清单（2026-12-17 实测，OpenCode Go）

| 模型 | 上下文/输出 | 单价 $/M (in/out) | 月度额度 | 推理档 | 读图 | 备注 |
|---|---|---|---|---|---|---|
| `deepseek-v4.1-flash` | 1M / 384K | 0.15 / 0.60 | 100 | low/high/max | ✅ | 12-14 更新版；交付/判断主力 |
| `deepseek-v4.1-flash-fast` | 1M / 384K | 0.30 / 1.20 | 20 | low/high/max | ✅ | 2 倍价、1.6s（实测比普通快 2.4 倍），额度小，只用于低延迟场景 |
| `hy4-flash` | 1M（入 983K）/ 65K | 0.07 / 0.281 | 100 | none/high | ✅ | 读多写少最便宜；长文写作会被 65K 截断 |
| `mimo-v2.6-flash` | 1M / 131K | 0.14 / 0.28 | 60 | low/high（实测 high/none/low 可用，max 空） | ✅ 图/音频/视频 | 新，可多模态；额度 60 不适宜当主力 |

已下线：`muse-spark-1.3-contributor`（此前实测 403 区域限制 + 训练条款 + 单次成本高；名单里已无）。

**单次成本实测（同一带工具请求）**：
deepseek-v4.1-flash 328/65 tok → $8.82e-05；fast 328/65 → $1.76e-04；
hy4 223/43 → $2.77e-05；mimo 125/53 → $3.23e-05。
判据用**单次任务成本 + 耗时**，不是每 M token 单价；reasoning 型模型要给它足够的 `max_tokens`
（800 会被推理吃光、正文为空、`finish_reason=length` 是假失败）。

## 三、路由规则（读多写少 → Hy4；判断/交付/动工具链 → DeepSeek）

| 工作类型 | 例子 | 选型 | effort |
|---|---|---|---|
| 主持 / 调度 / 仲裁（关键） | 各组长、Chief | DeepSeek | **max** |
| 写代码 / 跑命令 / 改配置（关键） | 实现 Bot | DeepSeek | **max** |
| 核查 / 否决 / 复核（关键） | 核查 Bot | DeepSeek | **max** |
| 写作 / 报告 / 论文 | 写作 Bot | DeepSeek | high |
| 入库 / 精确链接 / 富文本落库 | 入库 Bot | DeepSeek | high |
| 检索提炼 / 批量筛选 / 全文抽取 / 长文档 | 检索、筛选、抽取 Bot | **Hy4** | high（它最高档） |
| 多模态、低延迟补充 | 图/音频/视频 | mimo-v2.6-flash；需要快用 fast | 按需 |

用户口径（2026-12-17）：**关键任务的思考强度设为最高（max），其他任务设为次高（high）**。
Hy4 只有 `none/high` 两档，high 就是它的最高档；别给长文写作（65k 截断）。

## 四、把新模型登记进 DSH（profile 配置）

`list_bot_models` 只显示 DSH 配置里登记过的模型。新模型要加进 profile 的 `cordis.patch.yml`：

```yaml
# id: llm-pi-ai → config.providers.cc-switch-open-code-go.models 数组里追加：
- id: mimo-v2.6-flash
  name: MiMo V2.6 Flash
  contextWindow: 1048576
  maxTokens: 131072
  input: [text, image]
  reasoningEfforts: { low: low, high: high }
```

- 先备份 `cordis.patch.yml`；改完 `python3 -c "import yaml;yaml.safe_load(open(...))"` 校验。
- 改完立刻用 `list_bot_models` 复核——**本机实测热生效**（不用重启）。
- 旧的已下线模型（muse）要从这个 models 数组里删掉。
- 供应商新推荐的 base URL 是 `https://opencode.ai/inference/go/openai/v1`；当前配置的
  `https://opencode.ai/zen/go/v1` 仍可用（两个都实测 200），改 baseURL 是可选操作。

## 五、怎么应用（非 Main Bot 不能改别人）

- 自己：`update_bot(model="...", effort="...")`。别人：`update_bot(bot="名字", model=..., effort=...)`（仅 Main Bot）。
- **只传 model 与 effort，绝不传 instructions**——它是整段替换，拿不到旧全文时会被清空。
- 先试点再批量：先切 1 个低风险 Bot 做一次带工具的真实任务（读文件 + 一行中文结论），
  工具调用/中文输出正常再批量；失败立刻回退并停。
- 每改一个立刻 `list_bots` 复核 model 字段确实变了；effort 不在 list_bots 里显示，以 update_bot 返回为准。
- 换模型的 Bot 要挂 `model-prompt-profiles` 技能（`attach_capability(name="model-prompt-profiles", bot=..., mode="always")`）。
- effort 不支持时改传 effort="" 再试；批量改完写团队记忆/文档并同步更新本 skill 的清单。
- 不动定时任务、群公告、密钥；改调度者自己的模型需用户明确同意（2026-12-17 用户同意 Chief=max）。

## 六、提示词适配（同一段指令在三家模型上效果不同）

- **DeepSeek V4.1 Flash**：可写长、分层（角色→硬规则→格式→判据）；默认开推理，
  「结论优先、证据随后、未查到单列」写死；禁止复述工具已展示内容与重复链接；长文档可一次写完（384K）。
- **Hy4 flash**：指令短、结构化：角色 + 3–6 条硬规则 + 输出 schema；必须给输出格式否则自由发挥；
  单次输出 ≤8k 字，长文分块；明写「不要输出思考过程/客套话，只要结果」；只有 none/high 两档。
- **MiMo V2.6 Flash**：OpenAI 兼容，支持 tools 与图/音/视频；给 schema；额度 60 慎用。
- **Never use `deepseek-v4.1-flash-free`**（独立保留策略与限流，本机未配置）；Muse 不要接回常驻。

## 七、坑

- 2026-12-13 的旧结论「Muse 单价便宜可多用」被实测推翻：它烧 2362 token/35.8s/$4.75e-04，
  比 DeepSeek 单次贵约 5 倍；选型看单次账单。Muse 已从供应商名单下线。
- 额度是套餐池共享的（5 小时 20% / 每周 50% / 每月 100%），换模型不换池。
- `deepseek-v4-flash`（10 月弃用）≠ `deepseek-v4.1-flash`。
- 价格字段接口有波动：以实测 `usage.opencode.list_cost` 为准。
