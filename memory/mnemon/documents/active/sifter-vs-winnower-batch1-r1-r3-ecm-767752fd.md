---
id: "767752fd-5d05-4139-a6dd-02dd3699f056"
title: "跨片筛选口径审查：Sifter vs Winnower batch1 可比性诊断与 R1–R3 判据（ECM 刚度 × 细胞衰老）"
description: "Sifter 与 Winnower batch1 筛片的跨片口径审查：可比性诊断（DOI 交集 0、摘要覆盖率假门槛、E6 分桶漂移）、纳入硬伤清单、两处真分歧、R1–R3 可执行判据、修正后合并基线 13 篇与方法论复用要点。"
status: "active"
created_at: "2026-12-09T10:43:57.943Z"
updated_at: "2026-12-09T10:43:57.943Z"
content_hash: "ed95827ddb352e9af72a270109ca68f881073d227a42e4997ef3c7622ba8ab99"
source_paths:
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/口径审查报告.md"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/Sifter_batch1_结果.xlsx"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/Winnower_batch1_结果.xlsx"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/Sifter_batch1.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/Winnower_batch1.json"
session_ids:
  - "mnemon-review-v1-973dbea1-960d-478a-be99-f4ce9e6d7e50"
memory_body_ids:
  []
---

# 跨片筛选口径审查：Sifter vs Winnower batch1

主题项目：`zotero-ecm-senescence/sr-2026-12`，systematic review「基质刚度（substrate/matrix stiffness）→ 细胞衰老（cellular senescence）」。
本篇记录**两片筛选结果的跨片可比性审查**（谁对谁错、能不能合并），单片定义见既有文档 `2425d2f7-5162-420d-89d0-b5f96cf57b7b`（Winnower batch1 筛片结果与筛选口径）。

产出报告：`zotero-ecm-senescence/sr-2026-12/out2/screen/口径审查报告.md`（166 行）
审查对象（按 sha256 锁版本）：

| 文件 | sha256 | mtime / size |
|---|---|---|
| `out2/screen/Sifter_batch1_结果.xlsx` | `bb12a0cf3ef94e745576e7a8291d291a318f41546195ba0d371379e906b74038` | 18:31:30 / 216531 |
| `out2/screen/Winnower_batch1_结果.xlsx` | `9514b533b0ad36fcca5291bd3c7a0004a8c60ab31a0d03e33c182559b9bb87b4` | 18:35:10 / 249166 |

## 审查结论：否决直接合并

两片各自内部自洽，但**不可按「同一套 E1–E6」直接拼合**。严格来说两片比的不是同一批文献，只能比规则。

## 三个被纠正的初始假设（都是陷阱）

1. **「需全文 341 vs 478 是门槛差异」为假。**
   两边在「无摘要 → 需全文」上都是**零例外**（Sifter 无摘要判排除 0 条，Winnower 同样 0 条）。
   差异 100% 由分片摘要覆盖率决定：Sifter 81.0%（1444/1782）vs Winnower 73.4%（1309/1783）。
   根因是来源构成：Sifter 片含 164 条 `scopus`（摘要率 0%），Winnower 片含 137 条 `wos`（12%）、51 条 `crossref-taylor&francis`（6%）。
   → 这条不需要统一。
2. **「同一篇两边判得不一样」不存在。**
   两片 **DOI 交集 0 条**，题名归一化交集仅 1 条（`cellularrejuvenationprotectsneuronsfrominflammationmediatedcelldeath`）。
   时段也不重叠：Sifter 片 2024–2027 年占 100%（2026 年 1077 条），Winnower 片集中 2014–2023。
   → 只能比规则，不能比条目。
3. **「E6 差 193 条」在审查期间消失。**
   Winnower 片 E6 曾为 193、E1 曾为 770，审查中发现被改成 E6=7、E1=956（186 条迁回 E1）。
   → 结论锁定在 `9514b533…` 版本，之后任何改动必须重核。

## 纳入集合的硬伤（各打回一条）

- **Sifter `#1304`**《Increased substrate stiffness disrupts nuclear-cytoskeletal mechanical coupling in senescent cells》：
  摘要语义是「衰老细胞的刚度响应受限」，衰老是**前提**不是结局 → 应判 **E2**（反向因果），不该纳入。
- **Winnower `#228`**《The roles of DDR2 and substrate stiffness…》：
  摘要原话 "increasing substrate stiffness … **but does not change senescence or transcriptome**" → 阴性结果，应判 **E4** 并单列，不该纳入。
- **Sifter `#1333` / `#1334`** 同文重复两条都进了纳入，10 条实为 9 篇。
- 另有多条纳入条目在写作时必须带标注：`#898`（硬基质**逆转**衰老，方向与主流相反）、`#1016`（senescence-stiffening loop 双向，勿表述为「上游」）、`#1589`、`#702`（会议摘要，证据等级）。

## 两片过关项（不必再查）

- **假阴性 0 条**：71 条排除抽样无一条该捞回。
- **「需全文」未被当挡箭牌**：无摘要一律进需全文，没有靠摘要硬排除。

## 真分歧只有两处（必须先统一）

### 1. 边界记账不一致
- Sifter：23 条边界**同时已在主表判死**（重复计数风险）；纳入 10 条里 6 条同时写在边界 sheet 上，纳入集合太脆。
  重复序号：`60 341 396 502 539 591 812 856 898 918 1016 1099 1121 1196 1201 1262 1304 1333 1345 1471 1589 1596 1757`。
- Winnower：29 条在主表「判定」列直接写 `边界`，标签形如 `E1b? E2? E4? I5? I1'? 混合`。

### 2. E5 / E3 / E6 被当兜底桶（共 8 条标签误用）
- Sifter：`#1072 #1006 #1727`
- Winnower：`#500 #614 #1044 #1280 #781`
- 典型样例：quercetin 药物处理被判「外加载荷（E3）」；胎儿胸腺移植被判「材料治疗学（E5）」。
- 后果：排除理由分布不可比 → **合并统计只能认四值**「纳入 / 排除 / 需全文 / 边界」，不能按 E1–E6 分桶相加。

### 附带数据诊断（支撑上述判断）
- Sifter E1 有摘要 1295 条：含材料词 192、含载荷词 66、皆无 1037 → 可迁 E5 ≈192、可迁 E3 ≈66。
- Winnower E1 有摘要 952 条：含材料词 31、含载荷词 92、皆无 829 → 可迁 E5 ≈31、可迁 E3 ≈92。
- 两片 E1/E5/E3 的构成方向相反，进一步说明分桶分布不可横比。

## 三条可执行判据（报告第 4 节完整版）

- **R2 纳入判据**：摘要里「刚度变、衰老读数跟着变」才纳入；
  **衰老在前、刚度在后 → E2**；**刚度变了但衰老不变 → E4 阴性单列**；**刚度只是培养皿/背景 → E1**。
- **R1 记账**：边界条目不得同时出现在纳入/排除/需全文计数里（一个条目只占一个桶）。
- **R3 标签**：E1 是「没有刚度变量」的唯一桶；E5 只能是材料作为治疗手段；E3 只能是外加载荷；三者不准兜底。

## 修正后的合并基线

按 R1–R3 修正后：**纳入 13 篇**（Sifter 8 + Winnower 5），其中 `#898 #1016 #1589 #702` 必须带单列/类型标注。
排他（排除）与需全文共 **819 条可直接相加**。

## 可复用方法论（下次审查照做）

1. **先锁版本再审查**：审查对象在审查过程中会被当事人继续修改（本例 E6 193→7）。开工即取 sha256 + mtime，报告里写明锁定哈希，改动即重核。
2. **切差分片先做同质性检验**：DOI 交集、题名归一化交集、年份分布、来源构成、摘要覆盖率，五项跑完再谈「规则差异」。摘要覆盖率差异会伪装成门槛差异。
3. **交叉表要用行号对齐，不要用 DOI/key 对齐**：空 DOI 会把统计打歪（本例 157 条无 DOI 导致首张「判定 × 摘要」交叉表失效）。
4. **xlsx 与 json 双向校验**：行数、DOI 多重集一致性、同序性；同序不匹配行数（Sifter 19 / Winnower 14）比「未匹配 0」更早暴露错挂。
5. **抽样要分层**：按判定分层（纳入全查、排除抽 71 条、边界全查），只查排除桶会漏掉纳入侧的硬伤。
6. **判据必须写成可执行句**（R1/R2/R3 那种「X 则 Y」），否则下一批仍会各自解释。
7. 证据字段统一 ≤30 字原文截取，保证理由可回溯；判不了就进需全文，不猜、不补数值。

## 未做

未读全文、未抽数值（全文六段抽取属 Miner 阶段）；未改动两片原始 xlsx 与 json。
