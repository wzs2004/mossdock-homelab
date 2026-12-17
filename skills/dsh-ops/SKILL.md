---
name: dsh-ops
description: DeepSeek Harness(DSH) 插件/网络/进程类故障的诊断与自愈手册。当 DSH 升级后插件加载失败、侧边栏或插件市场异常、Bot 报模型供应商连接超时/网络错误、DSH 崩溃或需要部署/校验自动修复机制时使用。覆盖四层诊断、插件版本修复、配置热生效、自愈器 doctor.py 的全部故障类型与安全约束。
---

# DSH 运维与自愈

## 什么时候用

- DSH 升级后插件静默失效、侧边栏/插件市场不见了。
- Bot 报 `Code: TIMEOUT` / `Connect Timeout Error (opencode.ai:443, timeout: 10000ms)`。
- 要部署/扩展 `~/.dsh/bot/workspace/tools/dsh-plugin-doctor/doctor.py` 自愈。
- DSH 启动崩溃、配置段丢失、残留 `package.json.lock`。

## 铁律

- **先读真实“当前值”**：宿主版本 `/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' '/Applications/DeepSeek Harness.app/Contents/Info.plist'`；不要信记忆或文档里的旧版本。
- 改任何 profile 文件（`cordis.patch.yml` / `package.json`）前先 `cp` 备份；解析/写回用 yaml 库，写完再 parse 校验。
- **重启前先告诉用户**（重启会话会被打断）；绝不用 `launchctl submit`（会循环拉起应用）——用 LaunchAgent plist + `launchctl bootstrap gui/$UID <plist>`，或应用内 quit + `open -a`。
- 改配置后先用工具复核是否热生效（如 `list_bot_models`）；不生效再安排重启。
- `pgrep -f` 在 macOS 对长路径不可靠，判进程用 `ps -Axo pid=,command=`；`pgrep -f` 短串才可靠。

## 1. 插件不兼容（DSH 升级后）

1. 读宿主版本。
2. `plugin_manager list_bundles` → 找 `error.code == "incompatible-version"` 的 bundle（被自动停用，`enabled=false`）。
3. `plugin_manager list_plugins` → 找 `enabled: true` 但 `fiberPhase: null`（静默加载失败；**enabled 不是运行态，fiberPhase=active 才是**）。
4. 对该行 `set_plugin enabled:false → true`，返回的 `diagnostic` 给真实 import 错误（如 `Package subpath './surface' is not defined`）。
5. `npm view <pkg>@latest engines --json` 判断有无兼容版本（DSH 用纯语义比较：`<0.3.0-0` 不含 0.3.0-rc.1，`<0.3.0` 含）。
6. 有兼容版：`remove_bundle` 再 `install_bundle <pkg>@<ver>`（**install_bundle 不能原地换版**，会报 already-installed）。没有：从 `dsh.profile.bundles` 摘除（先保住整体界面），记为需人工升级。
7. 验证：install 返回 `application: "applied"`。`list_plugins` 再复核 `fiberPhase: active`。

历史案例：`dsh-better-sidebar` 0.33.0 在宿主 0.2.2-rc.3→0.3.0-rc.1 后失效 → 升 0.34.0-alpha.4 解决；`@deepseek-ai/dsh-experimental-plugin-market-bundle` 三件套统一到宿主同版本（0.3.0-rc.1）；`dsh-open-market` 0.5.0 兼容上限 `<0.3.0` 直接停用。

## 2. 插件“装了没用”的四层诊断

判“能不能用”不看 enabled 标志，逐层实测：
1. 配置层：`cordis.patch.yml` 的行 config 是否指向真实存在的 provider；
2. 二进制层：插件依赖的 CLI 是否在 PATH（bsk/mo/ov 曾全缺）；
3. 凭据层：token 文件是否存在（`~/.hindsight/coding-agent.json`、`~/.openviking/ovcli.conf`）；
4. 网络层：curl 出口矩阵（见下）。
另外：两个插件抢同一 patch 行（`overrides:[web]`）会导致 `provider not registered`——
`grep -n -B2 -A4 overrides node_modules/*/cordis.patch.yml`；override 会替换整行 config，覆写要重述全部字段。

## 3. 模型供应商超时 / 网络

1. 测直连与代理：`curl -s -o /dev/null -w "%{http_code} %{time_total}" --max-time 12 https://opencode.ai/zen/go/v1/models`，再加 `-x http://127.0.0.1:7897`。
2. 看进程环境：`ps eww -p <pid> | tr ' ' '\n' | grep -i proxy`；`launchctl getenv HTTPS_PROXY`。
3. DSH `llm-pi-ai` 默认 `retryPolicy` 已重试 TIMEOUT/TRANSPORT 5 次；偶发抖动重试耗尽才会冒出来。
4. 兜底：直连 TCP 443 不通而 Clash `127.0.0.1:7897` 可用 → 用 `open -a "DeepSeek Harness" --env NODE_USE_ENV_PROXY=1 --env HTTPS_PROXY=http://127.0.0.1:7897 --env NO_PROXY=localhost,127.0.0.1,::1` 重启（Electron 44=Node 24.22 支持；只给 DSH 传 env，不动全局 `launchctl setenv`）；直连恢复后切回直连。
5. GitHub 不稳时：`git -c http.proxy=http://127.0.0.1:7897 push`（直连会 `HTTP2 framing layer` / `Empty reply from server`）。

## 4. 自愈器 doctor.py

位置 `~/.dsh/bot/workspace/tools/dsh-plugin-doctor/doctor.py`，LaunchAgent `com.chief.dsh-plugin-doctor`（`~/Library/LaunchAgents/`），`StartInterval=300`，日志 `~/Library/Logs/dsh-plugin-doctor/`。

| 故障类型 | 自动动作 |
|---|---|
| 插件与宿主不兼容 | 有兼容新版 `pnpm add <pkg>@latest`；无则从 bundles 摘除并通知 |
| 供应商直连超时 | TCP 探测 baseURL 主机；直连不通且 Clash 可用 → 代理模式重启；直连恢复切回 |
| 应用崩溃/被关 | 进程不在且 20 分钟内有崩溃日志 → `open -a` 拉起 |
| `package.json.lock` 残留 | 超过 2 分钟 → 删除 |
| `cordis.patch.yml` 配置段丢失 | 从 `golden/` 快照补回缺失 id（只增不改） |

设计要点：flock 单实例、重启冷却 25 分钟、文件改动前备份、修复后通知（osascript display notification）、
`--check` 只读模式、`--report` 看历史、状态存 `state.json`。
设计自愈的通用原则：探测（黑盒）→ 归因（依赖失败不误伤下游）→ 修复（白名单+冷却+预算）→ 复检 → 升级人工；
绝不用「进程在跑」当健康，绝不无冷却重启。

## 5. 配置热生效 vs 重启

- `list_bot_models` 这类读配置的接口：改完 `cordis.patch.yml` 立刻能反映（2026-12-17 实测改了 models 数组秒生效）。
- 已加载模块类改动（插件换版/配置段增删）需要重启。
- 崩溃日志目录 `~/Library/Logs/DeepSeek Harness/crash-*.log`（里面有 `journal` JSON 转储，别整份 grep）。
- 配置结构：`cordis.patch.yml` 是 `[{id,name,config}]` 列表；provider 模型在 `id: llm-pi-ai` 的
  `config.providers.<id>.models` 数组里（id/name/contextWindow/maxTokens/input/reasoningEfforts）。
