---
name: pre-answer-research
description: 复杂任务前置研究流程——先搜网页、搜论文/文献、搜开源项目，阅读后做学习总结与创新，再回答或动代码。Use before any complex task (feature work, architecture choice, debugging hard bugs, factual/technical questions) when the user wants answers grounded in current web sources, papers, and existing open-source implementations. 触发词：研究一下、查资料、调研、选型、方案对比、文献、论文、开源实现、先搜索再回答。
---

# 复杂任务前置研究（pre-answer-research）

目标：复杂任务先用「网页 + 文献 + 开源实现」三类证据打底，再做学习总结与创新，最后才回答/改代码。
本 skill 与全局 `~/.dsh/AGENTS.md` 的协议配套使用。

## 1. 判定与预算

| 任务类型 | 是否触发 | 深度 |
|---|---|---|
| 新功能、架构/技术选型、复杂故障排查 | 是 | 深：三类来源各 3–5 条，读 3–5 篇全文 |
| 有时效/有争议的事实问题、升级迁移方案 | 是 | 中：网页 5 条 + 文献或开源至少 2 条 |
| 单文件小改、格式化、纯本地查询、闲聊 | 否 | 直接做 |

先声明任务属于哪一档（一句话即可），避免小任务过度研究。

## 2. 检索（尽量并行）

1. **网页/现状**：`multi_search`（跨引擎，带 seenIn 交叉验证）优先；需要时间过滤用 `advanced_search`
   的 `timeRange`；中文生态问题可加 `zhihu_* / baidu` 引擎。
2. **文献**：`domain_search` 按问题选引擎——
   - 通用/方法：`s2`（Semantic Scholar）、`openalex`、`crossref`
   - 预印本/ML：`arxiv`
   - 生物医学：`pubmed`、`europepmc`
   查询用英文关键词；拿不到全文时读摘要 + 结论，并标注「仅摘要」。
3. **开源实现**：`platform_search(platform=github)` 查仓库/issue/讨论；`domain_search` 的
   `pypi` / `npm` / `crates` / `github_releases` / `registries` 查包与版本；
   需要精确查代码/PR 时用 GitHub MCP 工具。
4. **复用缓存**：重复主题先 `cache_search`，命中就不用重新抓取。

## 3. 阅读（不能只看 snippet）

- 多源综合用 `research`（depth 2–4）拿带日期的证据包；
- 单篇用 `web_fetch`；官方文档优先于博客，一手来源优先于二手转述；
- 对每个关键结论记下来源 URL 与发布日期；过期（>2 年且领域快速变化）要标注。

## 4. 学习总结模板（内部笔记，回答里只保留结论）

```
现状：主流做法 A / B / C（各一句话 + 链接）
证据：论文/基准给出的结论与前提（什么条件下成立）
开源：最接近的实现、它的取舍、已知 issue 与许可证
缺口：没被解决的问题、被证明失败的路径、我的场景差异
方案：我选什么、为什么、与已有实现差在哪（创新点）
风险：假设、边界、验证方式
```

## 5. 创新要求

创新必须可执行：新的组合、约束下的取舍、针对本场景的改进、可验证的假设。
禁止把「综合了 N 个来源」当创新；也禁止在证据不足时硬造方案——承认「现有资料不足，需要实测」。

## 6. 输出纪律

- 关键论断就地附 [来源名](URL)；同一来源只链接一次，不重复贴结果块。
- 明确区分「来源说的」与「我推断的」；冲突证据要并列呈现并说明为何采信其一。
- 回答末尾按需给 1–3 条「可继续深挖的方向」，不要堆参考文献清单充数。
- 研究失败（工具全挂/无结果）要直说，并给出降级方案（用本地知识 + 标注不确定性）。
