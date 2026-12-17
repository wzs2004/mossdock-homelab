---
name: short-answer-generation
description: 从教材分节正文用 LLM 生成「简答题」并做证据硬校验、四维 rubric 复核、gold-set 抽检，产出 quiz.json 的 short 条目。当用户要自动生成简答题/问答题/自测题，或要复核/重做已有 LLM 简答题时使用。
---

# 简答题自动生成（LLM + 证据校验）

## 何时用

- 已有 `sections/<slug>.json`（按目录节点的正文块）的教材，要生成简答题自测题。
- 旧简答题是 LLM 直生、无出处，需要重做。
- 不适用：需要选择题/计算题（流程不同）；没有原文证据的纯知识点问答（本流程强制 evidence 原文子串）。

## 依据（为什么这么做）

见 `~/Documents/学习记录/二组/_work/简答题生成调研.md`：
- QGEval（arXiv:2406.05707）：7 维人工评估，answerability / answer consistency 是 QG 最弱项；BLEU/ROUGE 与人工相关性低，不能当验收。
- SagE-QG（ACL 2026 findings）：问题-证据对齐是教育 QG 方向。
- 教材 QG pipeline（CEUR Vol-4231）：概念→目标→问题的提示链。
→ 本流程 = 强制 evidence 原文句 + 程序校验子串 + 二维 rubric + gold-set 抽检。

## 输入

- `/Volumes/NAS/Apps/study-progress/sections/<slug>.json`（key=节点 id，value `{title,page,text}`）
- `/Volumes/NAS/Apps/study-progress/llm.json`（base_url/api_key/headers/model；**max_tokens 至少 4000，推荐 6000**，否则 reasoning 把输出吃光导致 content 空）

## 步骤（可直接跑）

```bash
# 生成（每章取最长 2 个正文块 × 3 题；含硬校验、去重、四维 rubric）
python3 scripts/gen_shorts.py --slug all --workers 3
# 合并 definitions + shorts → quiz.json（term 轻度过滤见脚本注释）
python3 scripts/build_quiz.py
```

产物：
- `<site>/<slug>/shorts.json`（{type,q,a,chapter,nodeId,page,source,evidence,support,rubric,verified}）
- `~/Documents/学习记录/二组/_work/shorts-report-<slug>.json`（原始、拒绝原因、最终）
- `~/Documents/学习记录/二组/_work/quiz-build-report-<slug>.json`
- 缓存 `/tmp/gen_shorts_cache/*.json`（可删）

## 校验规则（gen_shorts.py 内）

1. evidence 去空白必须是该 chunk 原文子串（失败即丢）；q≥6 字、a≥4 字；
2. 答案字符 bigram 对 evidence 的支撑度 <0.1 且答案不是 evidence 子串 → 丢；
3. 问题归一化去重；
4. LLM rubric 四维 1–3 分（clarity/consistency/answerability/answer_consistency），四项 ≥2 才保留；
5. 每本最多 84 条，按 rubric 总分+support 截断。

## 验收（gold set）

随机抽 30 条/书（seed 42），人工或 AI 助理逐条判「可用/flag」，写 `_work/gold-set-shorts-<slug>.json`。2026-12-17 结果：口腔 26/30（86.7%，4 条 flag 为 OCR/措辞）、牙科 27/30（90.0%，3 条 flag 为 OCR）。**无人类专家复核前只应表述为「AI 助理抽检」。**

## 坑

- OCR 错字（如 拾垫=𬌗垫、硅烧=硅烷、聚隧=聚硫）会同时出现在 evidence 与答案；本流程不做全局 OCR 纠正，只在报告中标注。要清洗需另建纠正表。
- 生成 + rubric 两次调用，每书约 28–42 块 × 2 次；3 并发约 10 分钟。
- 每章只取最长 2 块，题目偏向大块内容；要均匀覆盖可改 `chapter_chunks(top=N)` 或按目录节点细分。
- 前端「名词 / 简答」tab 已支持 short 类型；改 quiz.json 不需要重启 study-api（静态文件）。
