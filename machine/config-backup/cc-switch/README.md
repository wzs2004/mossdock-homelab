# CC Switch 供应商结构摘要

本目录的 `providers.json` 是从 `~/.cc-switch/cc-switch.db` 的 `providers` 表导出的**脱敏骨架**，
`schema.sql` 是同一数据库的结构摘要（不含任何行）。**数据库文件本身没有复制**，
因为它包含完整请求日志与明文凭据。重装后请在 CC Switch 界面里逐个供应商重建。

## 供应商（13 条）

| App | 供应商 | 当前 | base URL | 模型 | 含密钥占位符 |
|---|---|---|---|---|---|
| claude | My Claude | 是 | https://api.sbbbbbbbbb.xyz | claude-haiku-4-5-20251001, claude-opus-4-8, claude-sonnet-5-5 | `CC_SWITCH_MYCLAUDE_1792590084378_ANTHROPIC_AUTH_TOKEN`, `CC_SWITCH_MYCLAUDE_1792590084378_AUTHORIZATION` |
| claude | Claude Official | 否 | — | — | — |
| claude-desktop | Claude Desktop Official | 是 | — | — | — |
| codex | OpenCode Go | 否 | https://opencode.ai/zen/go/v1 | deepseek-v4.1-flash | `CC_SWITCH_628_DE5_C7_EA43_4831_8_BC4_063_AF0701_CC1_OPENAI_API_KEY` |
| codex | gpt-6.1-sol | 否 | https://api.sbbbbbbbbb.xyz/v1 | gpt-6.1-sol | `CC_SWITCH_GPT_61_SOL_1792410853708_AUTHORIZATION`, `CC_SWITCH_GPT_61_SOL_1792410853708_OPENAI_API_KEY` |
| codex | OpenAI Official | 是 | — | — | — |
| dsh | OpenCode Go | 否 | https://opencode.ai/zen/go/v1 | beam-free, deepseek-v4.1-flash, iceman-contributor-free, longcat-2.5-free | `CC_SWITCH_OPEN_CODE_GO_API_KEY`, `CC_SWITCH_OPEN_CODE_GO_X_OPENCODE_SESSION` |
| gemini | Google Official | 否 | — | — | — |
| grokbuild | grok4.6 | 是 | https://api.sbbbbbbbbb.xyz/v1 | grok-4.6 | `CC_SWITCH_GROK46_1790314969588_API_KEY`, `CC_SWITCH_GROK46_1790314969588_AUTHORIZATION` |
| grokbuild | Grok Official | 否 | — | — | — |
| opencode | grok-4.7 | 否 | https://api.sbbbbbbbbb.xyz | grok-4.7 | `CC_SWITCH_GROK_API_KEY` |
| opencode | grok-imagine-image-2.0 | 否 | https://api.sbbbbbbbbb.xyz | grok-imagine-image-2.0 | `CC_SWITCH_GROKIMAGE_API_KEY` |
| opencode | OpenCode | 否 | https://opencode.ai/inference/openai/v1 | deepseek-v4.1-flash-free | — |

## 恢复提示

1. 在 CC Switch 中新建同名供应商（app_type 与 id 见 `providers.json`）。
2. 把 `settings_config` 里的 `<REDACTED:...>` 用真实密钥替换；密钥从原机 / 密码管理器获取，不要写进本仓库。
3. `dsh` 供应商对应 DSH 的 `cordis.patch.yml`；`codex` / `claude` / `grokbuild` / `opencode` / `gemini` 对应各 CLI 的配置。
4. `meta` 里的 `usage_script` 也保留为脱敏骨架（若有占位符同样需要填）。
