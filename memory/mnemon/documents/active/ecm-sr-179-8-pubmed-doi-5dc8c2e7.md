---
id: "5dc8c2e7-c26c-453c-abf2-cc1932f89689"
title: "ECM 刚度×衰老 SR：179→8 篇摘要严筛漏斗、核心候选清单与 PubMed DOI 取错根因"
description: "179 篇经摘要级严规则二次筛收紧到 13→8 篇核心候选的原因分布、核心清单、与全文验证集零重叠的结构发现，以及 PubMed XML `.//ArticleIdList` 取到参考文献 DOI 的系统性根因与 13477 PMID 重取处置。"
status: "active"
created_at: "2026-12-09T11:23:46.712Z"
updated_at: "2026-12-09T11:23:46.712Z"
content_hash: "2dc87504821a785a27419fb5d5e4da8f10311d2f70702050b6132bf162f95c8a"
source_paths:
  - "zotero-ecm-senescence/sr-2026-12/out2/待全文验证_严格筛选后.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/核心候选13篇_明细.md"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/口径裁决_20261209.md"
  - "zotero-ecm-senescence/sr-2026-12/out2/PRISMA与方法学_20261209修订.md"
  - "zotero-ecm-senescence/sr-2026-12/out2/全文抽取_第一批_带判定.xlsx"
session_ids:
  - "mnemon-review-v1-aed19ae8-3b71-4c80-afb2-29cb83699847"
memory_body_ids:
  []
---

# 179→8 摘要严筛漏斗 + 核心候选 + DOI 取错根因

项目：`zotero-ecm-senescence/sr-2026-12`（systematic review「基质/基底刚度 → 细胞衰老」）。
本篇记录**全文验证之后**的两条新进展：① 放弃「179 篇全抓全文」，改走摘要级严规则二次筛，把工作量压到个位数核心篇；② 元数据错配的系统性根因（PubMed 抓取阶段 DOI 取错）。
前置文档：`1f994989-dfab-4979-a266-3d885b750118`（第一批 20 篇全文判定、衰老读数三级判据、「摘要与正文冲突以正文为准」裁决原则、PRISMA 口径）；筛选分片定义见 `35c13b2f-2c0c-4391-9128-d8714df4d49b`、`767752fd-5d05-4139-a6dd-02dd3699f056`。

## 一、策略转向的动因

第一批 20 篇全文验证结果：符合 1 / 不符合 18 / 未证实 1，符合率 5%。但 Miner 给出的不符合原因（无刚度变量 9、材料治疗学 4、刚度非自变量 3、外加载荷 1、α-SMA 当衰老读数 1）**在摘要层面即可识别**——是当初 I1′ 规则太宽放进来的，不必逐篇抓全文。
因此改为：用严规则重筛已纳入 179 篇的摘要，只对真正可能需要的少数篇取全文。用户明确否决了「硬啃 179 篇全文」的路线。

## 二、漏斗（三级收紧，数字为实测）

| 阶段 | 口径 | 结果 |
|---|---|---|
| 规则初筛纳入 | 旧 I 规则 | 179 |
| 严规则重筛摘要 | 刚度分组 + 强衰老读数 | 强通过 31 / 待定 22 / 直接排除 126 |
| 加排除规则 | 增 E5 材料治疗学与「僵硬度当后果」两条 | 保留待验证 **13** / 排除 166 |
| 去噪 | 人工剔除明显噪声 | **8 篇核心候选** |

一阶段排除原因（126）：无刚度分组 59｜材料治疗学 30｜两者皆无 23｜外加载荷 14。
二阶段排除原因（166）：E5 材料治疗学/药物 56｜无刚度分组 36｜无强衰老读数 36｜两者皆无 19｜E3 外加载荷 13｜E2b 动脉僵硬度 4｜E2b 僵硬度当后果 2。

13 篇中剔掉的 5 篇噪声：TMJ/膝关节软骨生物力学比较、会议摘要 Abstract 1812、Fisetin+微骨折软骨修复（药物干预）、面部皮肤黏弹性测量（prosthetic elastomer）、丝聚蛋白/角质层表面纹理（与命题无关）。

## 三、8 篇核心候选（主证据骨架）

1. Stiffness-dependent alveolar type II cell senescence in idiopathic pulmonary fibrosis（2026）
2. Tissue-specific regulation of cellular senescence on elastic hydrogels via integrin α1（2026）
3. Compliant substrates mitigate the senescence associated phenotype of stress-induced MSC（2024）
4. Substrate stiffness modulates the emergence and magnitude of senescence phenotypes（2024）
5. Substrate Stiffness Dictates Unique Doxorubicin-induced SASP（2024）
6. Nucleus pulposus cell senescence is regulated by substrate stiffness（2022）
7. Matrix mechanics controls FHL2 movement to the nucleus → p21（2016）
8. Mechanoregulation of adipogenesis and replicative senescence in orbital fibroblasts（2020）

加上已全文验证达标的 `Matrix Stiffness Induces Endothelial Network Senescence`（判定标杆），主证据约 9 篇；再叠加待复核堆里尚未抽的少数篇，上限约 10–12 篇。**结论：核心机制文献十几篇对一篇综述是合理量级，其余靠背景引用与阴性结果单列支撑。**

## 四、关键结构发现：两条路径互不重叠

13 篇候选与 Miner 已全文验证的 20 篇（按年份倒序取纳入口最前 40 篇中的一部分）**重叠 0 篇**。
含义：全文验证集与严筛集是**独立互补**的两批，可叠加而非互相覆盖；这也解释了为什么「已验 20 篇只 1 篇达标」不能直接外推严筛结果——两批的纳入来源不同。

## 五、元数据错配的根因（系统性问题，非合并逻辑）

- 现象：序号 8 的 DOI `10.1016/j.bioactmat.2025.10.027` 属 *Bioactive Materials*，merged3 记成 *Biochemistry and biophysics reports*。抽查 11 篇有全文 XML 的条目仅错 1 条，但根因指向抓取阶段。
- 根因：**PubMed 抓取阶段取错 DOI**。PMID 42004533 有 125 条参考文献，旧代码用 `.//ArticleIdList` 会一路扫进参考文献节点，取到最后一个，于是把**参考文献的 DOI 当成本文 DOI**。权威值在 `PubmedData/ArticleIdList`，应用限定路径而非 `//`。
- 处置：重取全部 **13477 个 PMID** 的权威 DOI，并对照检查期刊名字段；若确认系统性影响，需重跑合并而非手改行。
- 教训：XML 抓取里 `//` 递归查询在 PubMed 这类「主记录 + 参考文献列表同结构」的文档上必然误配，所有取 ArticleId 的位置都要绑定 `PubmedData` 前缀。

## 六、仍未决的用户决策

- Q6 检索式是否收紧；Q1 是否取消；WoS 706 条标题缺失是否重导。
- 纳入宽严尺度：严口径（须强证据）约 10 篇；放宽到「强证据或弱证据任一」约 30–45 篇。此尺度由用户定，写在方法学里说明用的哪一档即可。

## 七、产物路径

- `out2/待全文验证_严格筛选后.json`（13 篇候选）
- `out2/核心候选13篇_明细.md`（逐篇明细）
- `out2/screen/口径裁决_20261209.md`
- `out2/PRISMA与方法学_20261209修订.md`（第七、八节：全文优先原则、衰老读数分级）
- `out2/全文抽取_第一批_带判定.xlsx`（sheet：全文抽取表／判定汇总／缺全文清单／说明）
