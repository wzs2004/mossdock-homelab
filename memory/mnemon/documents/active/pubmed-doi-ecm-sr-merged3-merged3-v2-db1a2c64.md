---
id: "db1a2c64-84a8-4eb4-a90e-4b847e1e960d"
title: "PubMed DOI 错挂的定量取证与非破坏性修复（ECM 刚度×衰老 SR，merged3 → merged3_v2）"
description: "PubMed 抓取脚本 `.//ArticleIdList` 扫进参考文献导致 4757/15156 条 DOI 错挂的定量影响、修复实现（限定 PubmedData 路径 + raw2_fixed + merge_v2_doifix）、修复前后验证数字（3327→11 冲突、179→180 保留），以及期刊字段被排除为问题源的 200 条抽查拆解与 API 限流/耗时实测。"
status: "active"
created_at: "2026-12-09T11:38:08.603Z"
updated_at: "2026-12-09T11:38:08.603Z"
content_hash: "830d65f021b55593ff7c77296b46349783994354fc1c6173b510d175a05441cd"
source_paths:
  - "zotero-ecm-senescence/sr-2026-12/out2/元数据错配核查_20261209.md"
  - "zotero-ecm-senescence/sr-2026-12/out2/merged3_v2.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/prisma_flow_v2.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work/Forge/pm_authoritative.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work/Forge/pm_doi_fix_list.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work/Forge/harvest2.py"
session_ids:
  - "mnemon-review-v1-ae5f9f3e-2bf0-4c15-a4ad-4c94863c9d2d"
memory_body_ids:
  []
---

# PubMed DOI 错挂：定量取证、修复与验证

半成品前情（根因初判与 13477 重取计划）见文档 `5dc8c2e7-c26c-453c-abf2-cc1932f89689`；本篇只记**根因坐实后的量化、修复实现与验证结果**，不重复前情。

## 一、根因（已坐实并定量）

`harvest2.py` 用 `art.findall(".//ArticleIdList/ArticleId")` 取 DOI。PubMed XML 里 `PubmedData/ArticleIdList` 与 `ReferenceList/Reference/ArticleIdList` 同结构，后代查询一路扫进参考文献，循环中每次遇到 `IdType="doi"` 就覆盖变量，最终留下**本文最后一条参考文献的 DOI**。

- 机制吻合度：错挂样本中「旧写法取到的恰好就是该值」= 4760/4761。
- 只有带 ReferenceList（即 PMC 有全文）的条目才会错，所以表现为零星错配、易被误判为合并逻辑问题。
- 单例：PMID 42004533 有 125 个参考文献 DOI，正确值 `10.1016/j.bbrep.2026.102561` 在 `PubmedData`，旧代码取到 `10.1016/j.bioactmat.2025.10.027`。

**规模（重取全部 13,457 个权威 DOI 记录的核对，非抽样）**

| 项 | 数量 |
|---|---:|
| PubMed 原始条目 | 15,156 |
| DOI 错挂 | 4,757（**31.4%**） |
| DOI 一致 | 9,623 |
| PubMed 本身无 DOI | 750 + 4 |
| 无权威记录 | 22 |
| 错挂且该文参考文献 ≥1 条 | 4,757/4,757（100%） |
| 全部 PMID 中无参考文献 DOI 者 | 9,400 |

**对 merged3 的破坏**：DOI 与自身 PMID 权威值冲突 3,321 条；其中 **117 条为异文粘连/chimera**（标题与期刊分属两篇不同论文）；3,204 条仅 DOI 指向别篇、标题仍正确；**350 篇论文被假去重彻底吃掉**。

## 二、期刊字段被排除（问题不在 journal，在 DOI）

200 条抽查（`audit_journal_sample.py` + OpenAlex 批量，50 条/请求）：一致 168、不一致 26、DOI 未收录 6。
26 条拆解：**11 条为译名/全称缩写/重音差异**（如 `Sichuan da xue xue bao` vs `四川大学学报：医学版`、`Annales de Chirurgie Plastique Esthétique`），不是错；**15 条由 DOI 错挂引起**，其 journal 与自身 PMID 完全一致。→ **期刊字段错配率约等于 0**；26 条里 15 条"标题也不同"即 chimera 证据。

## 三、修复（全部非破坏性，原产物零覆盖）

1. `harvest2.py` 改为 `./PubmedData/ArticleIdList/ArticleId` 且只取第一条 doi；原文件备份 `harvest2.py.bak_20261209`。
2. 用重取的权威 DOI 生成派生目录 `raw2_fixed/`（82 个文件）：改对 4,757 条、清空错挂 4 条、补空 0 条、原样 10,373 条；被替换值保留在 `doi_old_wrong` 字段可追溯；`raw2/` 一字未动。
3. 新建 `merge_v2_doifix.py`（= merge_v2.py，输入 `raw2_fixed/`，输出改名），产出 `merged3_v2.json / merged3_v2.csv / prisma_flow_v2.json`。`merged3.json` 未被覆盖；输出命名规则明确写入脚本头注释。

**教训（可复用）**：XML 抓取里 `//` 递归查询在「主记录 + 参考文献列表同结构」的文档上必然误配，所有取 ArticleId 的位置必须绑定 `PubmedData` 前缀。

## 四、修复前后验证

| 项 | merged3 | merged3_v2 |
|---|---:|---:|
| 记录数 | 35,142 | 35,374 |
| PRISMA 去重后 | — | 37,243（过滤非研究 972 → 进筛 36,271） |
| 保留 / 待复核 / 排除 | 179 / 4,155 / 31,047 | 180 / 4,147 / 31,047 |
| DOI 与 PMID 权威值冲突 | 3,327 | **11** |
| 权威 DOI 缺失的 PMID | 3,529 | **217** |
| A/A2/B/C | — | 768 / 11,236 / 14,872 / 8,498 |

决策变化 19 条（排除→待复核 9、待复核→排除 10）。目标记录现在四者一致：`doi=10.1016/j.bbrep.2026.102561`、标题 `Exercise rejuvenates bone marrow mesenchymal stem cells…`、`journal=Biochemistry and biophysics reports`、`pmid=42004533`。

**保留清单 179 → 180（净 +1）逐条对账**：10 条原地修正 DOI（标题与判定不变，如 `PLL-g-HPA Hydrogel Microneedles…` 由 `10.1016/s0169-409x(01)00240-x` 改回 `10.1002/adhm.71700`）；2 条标题被纠回本文（`10.1161/01.res.0000258492.96097.47`、`10.1016/j.dental.2020.11.003`，旧标题是别人的）；1 篇因 DOI 修好被召回 `10.1152/ajpheart.00483.2023`。→ **没有任何论文因修复丢失**。

**残存 11 条不是同一问题**：全部为 WoS 侧 DOI 写法差异（如 `mcb.14.11.7182` vs `mcb.14.11.7182-7194.1994`）与 4 条 WoS 无 DOI 而 PubMed 有，属 DOI 归一化，量级 11 条，可单独处理。

## 五、口径提醒（易错）

- 交付给用户的 **189 条**是人工复核口径（含待复核升级项），与 `merged3`/`merged3_v2` 里 `decision=="保留"` 的 179/180 **不是同一口径**，对账时必须区分；189 未重算。
- Miner 后续取全文必须按 `merged3_v2` 的 DOI 走，否则 3,204 条会取错文章。

## 六、抓取与核查的实测耗时/限流（工具怪癖）

- Europe PMC：5.7 s/请求，200 条需 19 分钟，不适合批量。
- Crossref：约 1.7 s/条；**8 线程必被 429 限流**，改串行 0.9 s/条 + polite pool 标识，200 条约 4 分钟。
- OpenAlex 批量查询（50 条/请求）用于期刊反查最省时。
- 本机 macOS 无 `timeout` 命令；长任务用后台 job + 日志（首轮 60 s 即转后台）。

## 七、产物路径（`sr-2026-12/` 下）

- `out2/元数据错配核查_20261209.md` — 核查报告（已 patch 更新 179→180）
- `out2/merged3_v2.json`、`out2/merged3_v2.csv`、`out2/prisma_flow_v2.json`
- `out2/screen/work/Forge/harvest2.py`（已修）、`harvest2.py.bak_20261209`、`merge_v2_doifix.py`
- `out2/screen/work/Forge/pm_authoritative.json`（13,457 条权威 DOI）、`pm_doi_fix_list.json`（4,761 条错挂清单，可交 Ledger 登记）、`pm_doi_fix_list.json` 同目录 `doi_impact.json`、`journal_sample_200.json`
- 派生数据目录 `raw2_fixed/`（原 `raw2/` 保持原样）
