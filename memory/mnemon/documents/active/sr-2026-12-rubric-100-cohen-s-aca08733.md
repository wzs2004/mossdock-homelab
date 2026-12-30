---
id: "aca08733-5c95-41da-afe2-5f8ae056ae18"
title: "sr-2026-12 纳排判据 rubric 与四人交叉验证底座（100 条固定样本 / Cohen's κ / 重复题一致性）"
description: "ECM 刚度×细胞衰老系统综述第二轮：D/I/E 规则 rubric、强制归类优先级、缩写误命中表、固定 100 条交叉验证样本的取法与不变量、Gleaner 判定分布、κ 比对脚本用法、N1/N2 重复题校验坑与三条待对齐口径。"
status: "active"
created_at: "2026-12-12T05:57:49.604Z"
updated_at: "2026-12-12T05:57:49.604Z"
content_hash: "811f3aaa07d0178ad992ee596e5007bc4010038ba1d914693b453e0694376e4a"
source_paths:
  - "zotero-ecm-senescence/sr-2026-12/out2/纳排判据_rubric_20261212.md"
  - "zotero-ecm-senescence/sr-2026-12/out2/crossval/SAMPLE_100_20261212.csv"
  - "zotero-ecm-senescence/sr-2026-12/out2/crossval/Gleaner_判定_100.csv"
  - "zotero-ecm-senescence/sr-2026-12/out2/crossval/compare.py"
  - "zotero-ecm-senescence/sr-2026-12/out2/crossval/README_交叉验证怎么做.md"
  - "zotero-ecm-senescence/sr-2026-12/out2/crossval/sample100.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/research3/raw/N1_epmc.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/research3/raw/N1_pubmed.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/research3/raw/N2_epmc.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/research3/raw/N2_pubmed.json"
session_ids:
  - "mnemon-review-v1-3c922ad7-0dd3-452e-943d-4876150ffcfa"
memory_body_ids:
  []
---

# 纳排判据 rubric 与四人交叉验证底座（`zotero-ecm-senescence/sr-2026-12`）

项目：systematic review「基底/基质刚度（substrate/matrix stiffness）→ 细胞衰老（cellular senescence）」。

本篇记 **Gleaner 这一片在重筛之后交付的第二件事**：把判定口径写成可复现的 rubric，并建一份固定的 100 条共享交叉验证样本，让 Sifter / Winnower / Culler / Gleaner 四人用同一把尺子判同一批题，用 Cohen's κ 量化一致率。**不是新数据、不是新分片**——是判据与一致性基础设施。

相关文档（勿混为同一批）：
- `51d1b93b-80ec-4174-bb63-7a0f1d49edcc` — Gleaner 自己那 486 条 E4 候选重筛（纳入 0/排除 486，299 条全文摘要兜底证据链）。
- `94f09a84-db7a-4cc8-a36a-d1ad7558c456` — Sifter 486 条带数值重筛（纳入 1/排除 485）。
- `d14f0b74-2678-4049-a793-f8704d8bf64f` — 四片 1944 条重筛合计、因果方向分类、三分类交付表。
- `2425d2f7-5162-420d-89d0-b5f96cf57b7b` — 基础规则 E1–E6 定义（本 rubric 在此之上扩展）。

## 交付物与路径

| 产物 | 路径 | 作用 |
|---|---|---|
| 判据 rubric | `out2/纳排判据_rubric_20261212.md` | 规则全集 + 优先级 + 误命中表 + 边界情形 + 每人必备字段 |
| 固定 100 条样本 | `out2/crossval/SAMPLE_100_20261212.csv` | 四人共判，**固定不许改** |
| 样本原始记录 | `out2/crossval/sample100.json` | 含摘要等字段 |
| Gleaner 判定表 | `out2/crossval/Gleaner_判定_100.csv` | 100 条完整判定 |
| 一致率脚本 | `out2/crossval/compare.py` | 判定一致率 / 规则一致率 / Cohen's κ（四分类） |
| 使用说明 | `out2/crossval/README_交叉验证怎么做.md` | 三人放表 + 一条命令出报告 |
| 报告 | `out2/crossval/一致率报告_20261212.md` | 每轮自动生成 |

## rubric 结构

- **方向优先**：先判因果方向 D1/D2/D3（刚度→衰老 / 衰老→刚度 / 待定），再判纳排。方向错了规则编号再对也是错的——这条来自上一轮「按标题措辞判方向」被推翻的教训（见 `d14f0b74…`）。
- **纳入侧**：`I1`（可调刚度基底 + 衰老读数）、`I1w`（弱化版）、`I5`（综述/机制类，是否算作背景证据）。
- **排除侧**：`E1`–`E6` + `X1`。
- **强制归类优先级（写死在 rubric 里）**：`X1 > E5 > E3 > E2b > E2 > E1b > E4 > E6 > E1`。
  - `E1` 是最后的筐：判 E1 必须在理由列写清**缺哪一种词**，否则视为未完成判定。
- **缩写/同形误命中表**：`SASP`=柳氮磺吡啶等药名、`P21`=晶体学空间群、`stiffness index`=跟骨超声指数、`rigidity`=肌强直/肌张力。
- **每人必备 8 个字段**：判定、规则编号、方向、刚度类型与数值（原文摘录）、衰老读数、依据、原排除规则、备注。
- **9 条边界情形**已列在 rubric 内，供四人统一处理，不得各自自由裁量。

## 固定样本的取法（不变量）

`SAMPLE_100_20261212.csv` = **N1 前 50 条 + N2 前 50 条**，按 DOI 排序去重后固定取；100/100 均有摘要。**样本一经定死不许改**——否则跨人 κ 不可比，也无法跨轮复算。

数据源规模（Forge 落盘，`out2/research3/raw/N{1..7}_{epmc,pubmed}.json`，单库文件结构 `{qid, source, total_hits, fetched, records}`）：

| 查询 | 去重后 | 分库 hits / fetched |
|---|---:|---|
| N1 | 778 | epmc 122091/300、pubmed 9808/500 |
| N2 | 890 | epmc 24208/500、pubmed 439/439 |
| N5 | 0 | 空结果（epmc 文件仅 80 字节） |

原始记录字段：`标题 / 英文摘要 / DOI / PMID / 年份 / 期刊 / 来源库 / 检索式ID / 是否预印本 / 是否会议或学位 / 抓取时间`。

## Gleaner 的 100 条判定分布

`Counter({'排除': 87, '纳入': 10, '边界': 3})`；规则分布 `E1 38、E5 15、E1b 9、E4 9、E6 9、I1w 6、I1 4、E3 4、E2b 3、I5? 1、I1? 1、E1b? 1`。

- **纳入 10 条去重后只有 6 篇** —— 同一篇文献在 N1/N2 两个检索式下重复命中，计入纳排必须按篇去重，不能按条计数。
- 带 `?` 的规则（`I5?`、`I1?`、`E1b?`）是待裁项，比对时先单独列出，不计入 κ 主表。

## κ 比对脚本用法

三人（Sifter / Winnower / Culler）把各自判定表放进同一目录后跑 `compare.py`，一次输出：判定一致率（判定列完全相同）、规则一致率（规则编号完全相同）、Cohen's κ（四分类）。**至少 2 份表**才能两两比对；只有 1 份时脚本会报告「当前只读到 1 份判定表」，这是设计行为，不是失败。

## 踩过的坑：重复题是最灵敏的一致性探针

N1 与 N2 之间有 **4 组重复题**：`N1-05=N2-61`、`N1-07=N2-62`、`N1-14=N2-75`、`N1-31=N2-100`。

**判重复项必须判成同一结果。** 一旦同一篇文献在自己手里被判成两个不同结论，问题出在判定者自身的前后一致性，而不是判据歧义——这比任何 κ 值都更早暴露问题。散片前先自检这 4 组。

## 三条待对齐口径（散片前必须定线）

1. **`aging` 只算背景语，不算衰老结局。** 必须有 senescence / SASP / p16 / p21 / SA-β-gal / 增殖停滞这类读数，否则「老年 ECM 变硬 + 干细胞功能下降」会整批涌进纳入。
2. **反向因果一律 `E2`**，包括「衰老细胞使基质变软/变硬」「复制性衰老 MSC 对刚度响应变差」，以及脑 MRE 随龄下降这类 `E1b/E2b`。
3. **3 条边界交 Scout 裁**：`N1-36`（SERPINE1 机械转导—衰老综述，够不够 `I5`）、`N2-53`（3D 球体刚度经 p21 调控生长，p21 能否单作衰老读数）、`N2-67`（progerin 核皱褶随基底刚度变化，早衰表型算不算衰老读数）。

这三条与 `51d1b93b…` 里那 7 条「有 kPa 数值、挂在 aging 语境、但结局只有增殖/分化/凋亡」的边界是**同一个口径问题**，必须一次定线，否则跨片纳入计数会打架。

## 协作节奏（本轮实测）

负载判据：全队 20 个 Bot 中 5 个在忙（Scout/Forge/Scribe/Ledger/Miner）→ N=5/20 中等 → 本组上 4 人。四人各判 100 条约 15–20 分钟，跑比对 + 对齐不一致约 10 分钟，半小时后可开分片。分片按 Forge 落盘的各库实取量、按 DOI 去重切四份。
