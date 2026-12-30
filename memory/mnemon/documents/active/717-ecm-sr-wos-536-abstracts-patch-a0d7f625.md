---
id: "a0d7f625-a0b2-46a2-b6fe-c4bb5241b824"
title: "717 条无摘要记录的定性与五源回捞（ECM 刚度×衰老 SR：WoS 会议摘要/学位论文无摘要溯源、536 条补回、abstracts_patch）"
description: "筛查池 717 条无摘要记录为何缺摘要的定性（WoS 84 条中 83 条导出 AB 为空但同批其他记录有 AB，类型为会议摘要/学位论文/社论）、五源并发回捞 + 标题兜底的实际产出率（536/717 补回，OpenAlex 382、EPMC 122、S2 13、Crossref 4、PubMed 2、标题匹配 15）、135 确实无摘要 + 46 无 DOI 的拆分、脚本路径陷阱与 API 限速实测、abstracts_patch.json（521 条 DOI→摘要）下游并入方式。"
status: "active"
created_at: "2026-12-09T14:32:19.249Z"
updated_at: "2026-12-09T14:32:19.249Z"
content_hash: "b8ccd931b4ede97f1763dc1af34396635240eb3598efcede94985e1ccdd214f2"
source_paths:
  - "zotero-ecm-senescence/sr-2026-12/out2/摘要回捞结果_20261209.xlsx"
  - "zotero-ecm-senescence/sr-2026-12/out2/摘要回捞说明_20261209.md"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work/Forge/abstract/recover_abstracts.py"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work/Forge/abstract/recover_by_title.py"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work/Forge/abstract/build_xlsx.py"
  - "zotero-ecm-senescence/sr-2026-12/out2/rescreen/无摘要清单.json"
session_ids:
  - "mnemon-review-v1-35991fab-de70-435c-962d-2300710f2c34"
memory_body_ids:
  []
---

# 717 条无摘要记录：定性 + 五源回捞（实测）

对象：ECM 刚度×衰老 系统综述（`sr-2026-12`）二次筛阶段的 `out2/out2/rescreen/无摘要清单.json`（实际路径 `out2/rescreen/无摘要清单.json`），717 条。上游 DOI 错挂问题另见 `db1a2c64`，摘要被截断的下游翻译任务另见 `b56fe879`（那是 90 条待翻译摘要的 1200 字符截断问题，与本篇不是同一件事）。

## 一、结论先行

缺摘要**不是合并阶段丢字段**，而是绝大多数源库本来就没有。判定证据：
- 用 717 条里的 DOI 回查本地 `raw2/`，只有 **1 条**能捞到同名 DOI 且带摘要 → 排除"合并时字段被覆盖"。
- WoS 子集 84 条中 **83 条**在导出文件里 AB 字段为空，而**同一批导出其它记录都带 AB**，且导出对话框显式选了 `Author, Title, Source, Abstract` → 排除"导出没选全字段"。
- 剩下的空摘要与文献类型强相关（见第四节）。

## 二、定量基线（717 条）

- 有 DOI：656 ｜ 无 DOI：61。
- 来源库分布前几位：`crossref` 296、`scopus` 156、`wos` 66（含组合来源时 WoS 相关共 84）、`crossref-taylor&francis` 54、`crossref-springernature` 17、`crossref-acs` 19、`openalex` 14。
- 结论：主战场是 Crossref 系（出版社侧普遍不存摘要）与 Scopus/WoS（会议摘要、学位论文多）。

## 三、方法（可复用顺序）

1. **先本地核**：用 DOI 在 `raw2/` 同 DOI 记录里找带摘要的 → 判定是否合并丢字段（本次仅 1 条）。
2. **五源按 DOI 回捞**，顺序按性价比：OpenAlex 批量（50 条/请求，量大最省时）→ Europe PMC → Crossref → Semantic Scholar → PubMed（esearch + efetch）。任一源命中即写回，记录来源名。
3. **无 DOI 兜底**：对 61 条无 DOI 记录改用**标题精确匹配**（Europe PMC + OpenAlex），只收相似度 **≥ 0.92** 的命中（实测最低命中 0.935）。
4. 摘要一律**原文回填**，只剥 HTML 标签，不做改写/摘要式压缩，并保留来源字段以便审计。

## 四、实际产出（不要拿理论命中率替代这组数字）

按 DOI 回捞（656 条有 DOI）：

| 源 | 查询量 | 补回 |
|---|---:|---:|
| OpenAlex | 656 | **382**（58%） |
| Europe PMC | 276 | 122 |
| Semantic Scholar | 150 | 13 |
| Crossref | 154 | 4（出版社多数不存摘要） |
| PubMed（efetch） | 49 | 2 |

标题兜底（61 条无 DOI）：Europe PMC 7 + OpenAlex 8 = **15**。

最终口径：**已补回 536 / 717（74.8%）｜确实无摘要 135｜无 DOI 无法回捞 46**。（批次过程中出现过 521/523/538 等中间数，均为阶段快照，交付数以 536 为准。）

WoS 子集 84 条的最终拆分：已补回 23 ｜ 确实无摘要 15 ｜ 无 DOI 46。

## 五、确实无摘要的那批是什么（用于向用户解释，不是我们漏抓）

WoS 84 条中 83 条的文献类型分布：Meeting Abstract 32、Dissertation/Thesis 17、Journal Article 6、Article 9、Editorial Material 5、Letter 4、Awarded Grant 3、Congress; Overall 2、Correction 1、Note 1、Article; Proceedings Paper 1、Journal Article; Review 1。→ 会议摘要、学位论文、社论/通讯/更正/基金在 WoS 本身就不收录摘要；真正 `Article` 类仅约 16 条，才是值得走五源回捞的。

PubMed 11 条中 8 条无摘要：社论、读者来信、更正通知（如 `Genome-wide CRISPR activation screening in senescent cells…` 实为 Cell Stem Cell 原文的 Correction）、以及 1950–60 年代旧文（`Rorschach rigidity and sensory decrement in a senescent population`、Public Health Reports 的 `Nutrition, senescence, and rejuvenescence.`）。其中 Rorschach 属心理测量学的 "rigidity"，与材料刚度无关，**即便补到摘要也不应纳入**。

## 六、脚本与环境的坑（下次直接避开）

- `BASE` 用六层 `os.path.dirname` 拼出来 → 实际拼成 `out2/out2/rescreen/...`，首跑 `FileNotFoundError`。多层相对目录不要数 dirname，改为从仓库根显式拼接或 `pathlib` 逐级断言。
- 长任务首轮 60 s 自动转后台 job，随后 `tail out2/screen/work/Forge/abstract/recover.log` 因工作目录差异报 "No such file or directory"；日志路径一律写**绝对路径**，进度同时落 `progress.json` 便于无日志轮询。
- S2 无 key：单请求 2–13 s，慢但未封（HTTP 200 可验证），产出率极低（150 查仅 13 中），放在链条末端。
- Europe PMC 约 16 条/分钟（服务端限速），276 条约 17 分钟；批量回捞别指望它。
- 本机 macOS 无 `timeout`，靠后台 job + 轮询文件。
- 收尾统计要按"去重前/去重后"两种口径各出一次（本次来源库合计 808 vs 记录数 717），否则行数对不上。

## 七、产物

- `out2/摘要回捞结果_20261209.xlsx` — 5 页：①已补回 536（含摘要原文与来源）②确实无摘要 135（附已查源）③无 DOI 无法回捞 46 ④**重点人工看 61**（PubMed/WoS 无摘要但标题沾边，按相关度排序）⑤统计。
- `out2/摘要回捞说明_20261209.md` — 方法与口径说明。
- `out2/screen/work/Forge/abstract/recover_abstracts.py`（五源按 DOI）、`recover_by_title.py`（无 DOI 标题兜底）、`build_xlsx.py`（出表，含"重点人工看"页）、`recovered.json`（523）、`recovered_bytitle.json`（15）。
- `abstracts_patch.json` — **521 条 DOI→摘要原文**，可直接并入 `merged3_v2` 的 `abstract` 字段。

## 八、下游用法与待决

- 并入 `abstracts_patch.json` 后，这 521 条可从"无摘要→排除"变为"可判"，会动到 PRISMA 的排除计数；是否并入由用户决定，未擅自覆盖 `merged3_v2`。
- Miner 取全文仍须按 `merged3_v2` 的 DOI（见 `db1a2c64`），摘要来源用本轮回捞结果，不要再用被截断的 1200 字符版（见 `b56fe879`）。
- 46 条无 DOI 的学位论文/壁报除 ProQuest 外无替代路径；135 条确实无摘要的应记为"源库无此字段"，不要计入"数据缺失"。
