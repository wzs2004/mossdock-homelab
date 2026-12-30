---
id: "bf045f22-562c-4797-a227-1512661038bf"
title: "DSH 插件全量审计与 web 搜索/抓取 provider 失效根因（cordis.patch.yml overrides 覆盖链）"
description: "本机 22 个 DSH 插件审计结论；web 行 searchProvider/fetchProvider 报 \"provider 未注册\" 的真根因是 ds-bot 的 web-search-auto 用 overrides 接管 web 配置行；配套修复片段、验证判据、引擎可达性实测、win-pilot 与内置 CUA 抢 provider 的关停理由。"
status: "active"
created_at: "2026-12-10T10:18:32.019Z"
updated_at: "2026-12-10T10:18:32.019Z"
content_hash: "cc61c710bd79859a9b1256d3ca232fa7c8a110c69edbed03393e7fcbcf9d3a99"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-351adf29-c949-42f8-8400-140a36a99ffd"
memory_body_ids:
  []
---

2026-12-09 对本机 DSH 全部插件（22 个）做的逐项实测审计。结论供后续「搜索/抓取又坏了」「插件该关哪个」类问题复用；插件名单本身有时效性，判别方法才是长期有效的部分。

## 一、核心根因：`cordis.patch.yml` 的 `web` 行被 ds-bot 接管

现象：web 搜索/抓取全线报 `configured web provider "ddg" is not registered`，而配置里写的就是 `dsh-free-search` 源码中注册的 provider 名（`provider.id = "ddg"`），写法本身没错。

真因是配置**叠加顺序**：

- `ds-bot` 的 `web-search-auto` 插件声明了 `overrides: [web]`，把 `web` 这一配置行整体接管；
- 该 override 只认它自己的 `auto`，因此用户手写的 `ddg` / `fs-quality-fetch` 在最终解析时永远解析不到；
- 表现为「provider 配置不存在」，而不是「provider 调不通」——这是区分覆盖链问题与网络问题的关键信号。

修复（改 `cordis.patch.yml` 的 web 行）：

```yaml
- id: web
  config:
    searchProvider: auto      # 原 ddg
    fetchProvider: auto       # 原 fs-quality-fetch
```

判据：改完报错应从「配置不存在」变成「网络失败」。**报错形态变了就说明配置链通了**，剩下的是网络层问题，不必再折腾 provider 名字。

改动前备份同目录：`cordis.patch.yml.bak-coach-20261209_222249`（沿用 `.<角色>-<时间戳>` 命名）。`web` 行属于宿主端插件，配置改动需**重启 DeepSeek Harness** 才彻底生效。

## 二、网络层实测（2026-12-09，Clash 7897 无进程）

- `www.bing.com` → 000 超时，`www.sogou.com` → 200：故 free-search 默认引擎由 `bing` 改为 `sogou`。
- 墙外引擎（exa / tavily / google / DDG）全部 000，属网络不可达，不是配置能救的范围；要么开代理，要么走国内引擎。
- 学术通道可达性（同类文献任务直接按此选路，别浪费轮次）：`crossref-api` 200、`pubmed` 200、`pmc` 200、`arxiv-api` 301（跟随跳转可用）、`europepmc-api` 000。
- 副作用教训：搜索引擎走的是**页面抓取**，中文查询会返回大量无关噪音；要可核验 DOI 直接打 PubMed/Crossref API，比抓搜索结果页省好几轮。

## 三、win-pilot 必须关

`fiberPhase: failed`，诊断原文 `computer use provider "dsh-cua" is already registered`——与系统自带 CUA 抢 provider，且仅支持 Windows。本机 macOS 场景下留它就是每轮启动噪声。

## 四、插件分级快照（2026-12-09）

- **开箱即用 14**：mnemon、better-sidebar、drawio、purge、free-search、archify、claude-slides / design / design-system / motion、loop-guard、progress-nudge、dsh-im、ds-bot。
- **缺件 4**：browser-skill（缺 `bsk`）、mole（缺 `mo`）、whale-widget（缺 key/登录）、hindsight（缺 token，每轮 401 重试）。
- **真坏 3**：win-pilot（已关）、openviking（无 server，`pending/` 积压 3113 条 / 17 MB 空转）、ds-harness-remote（配了 serverUrl 但 0 个 host）。

复核方法：插件列表看 `fiberPhase` 与注册冲突报错；「装了但缺件」看依赖 CLI 是否在 PATH、鉴权是否 401；「在跑但没用」看是否有 pending 队列积压。

待办（未完成）：purge 面板仍是 `0/0 applied`，等于一条提示词补丁未打；记忆后端三选一——mnemon 已正常，hindsight（401）与 openviking（积压）当前是负资产，配好一个就关掉其余。

## 五、能力边界（供后续选型）

四个 `claude-*` 插件（slides / design / design-system / motion）装好但历史产出里从未使用；用户实际工作量分布为「抓取与分析 > 核查复核 > 文档写作 > 出图 / 幻灯片」，因此补齐 `browser-skill` 的优先级高于折腾这四个。

## 相关

- 插件市场 404 与索引源写入问题的独立排查：见文档 `0f974aaf-04c3-4c1c-b1eb-9e5692d68870`（`cordis.patch.yml` 的 `plugin-market.config.indexes` 写法与该文档一致，可对照读）。
- 本次审计产出的用户侧文件：`/Users/a997/Documents/学习记录/二组/2026-12-09-DSH插件配置与用法.md`、`/Users/a997/Documents/学习记录/二组/_work/workspace-inventory.md`。
