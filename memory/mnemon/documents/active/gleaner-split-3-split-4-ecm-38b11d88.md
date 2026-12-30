---
id: "38b11d88-0b4f-4ee4-b599-709679af4ba2"
title: "Gleaner split_3 / split_4 筛片结果与同篇异判实证（ECM 刚度 × 细胞衰老）"
description: "Gleaner 代理对 split_3（纳入 8/排除 853/需全文 179）与 split_4（纳入 1/排除 820/需全文 219）的摘要级筛选：9 条纳入清单与规则、split_4 的 E1 主导与老年代特征、s4-#192 与 Sifter 阴性结果口径的同篇异判实证，以及交 Chief 裁决的「设了刚度分组但衰老无变化」处置口径。"
status: "active"
created_at: "2026-12-09T10:46:36.166Z"
updated_at: "2026-12-09T10:46:36.166Z"
content_hash: "ab85e1a084636897407f8ea71a70e3752fc79ea7d68defc56162ca7a2332980b"
source_paths:
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/Gleaner_split_3_结果.xlsx"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/Gleaner_split_4_结果.xlsx"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/split_3.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/split_4.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work3/overrides3.py"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work3/overrides4.py"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work3/build3.py"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work3/build_shard.py"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work3/shard_pass1.py"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work3/s4x_pool.txt"
session_ids:
  - "mnemon-review-v1-ddf24739-1e03-42c7-abf5-0d7b520bc6c4"
memory_body_ids:
  []
---

# Gleaner split_3 / split_4 筛片结果与同篇异判实证

项目：`zotero-ecm-senescence/sr-2026-12`，systematic review「基底/基质刚度 → 细胞衰老」。
本篇只记 Gleaner 这一轮的增量，基础规则表见 `2425d2f7-5162-420d-89d0-b5f96cf57b7b`（Winnower batch1：E1–E6 定义），阴性结果与假阳性口径见 `5a4bdc8f-9e6a-452a-870e-f9ce26f20f87`（Sifter 分片 4），跨片合并坑见 `35c13b2f-2c0c-4391-9128-d8714df4d49b`（Culler 分片 2）。

## 分工与重复劳动

- 先做了 `split_3`，完成后发现 **Culler 已抢先产出** `out2/screen/split_3_结果.xlsx`（同一 1040 条），随即改做此前无人负责的 `split_4`；split_3 那份只留作交叉核对。**两边的纳入条目完全一致**（111/230/363/426/472/494/844/909），可作为独立的可复现性证据。
- 至此 split_1/2/3/4 四片都有归属，本片（split_4）是最后补上的空白。

## 产出与统计

| 分片 | 文件 | 总条数 | 纳入 | 排除 | 需全文 | 边界 |
|---|---|---|---|---|---|---|
| split_3 | `out2/screen/Gleaner_split_3_结果.xlsx` | 1040 | 8 | 853 | 179 | 27 |
| split_4 | `out2/screen/Gleaner_split_4_结果.xlsx` | 1040 | 1 | 820 | 219(后 219/220 微调) | 12 |

工作簿 sheet：筛选结果 / 统计 / 边界-待Chief裁决 / 口径说明。

排除分布 split_3：E1 745｜E5 45｜E2 22｜E4 20｜E1b 12｜E2b 6｜E3 2｜E6 1
排除分布 split_4：E1 622｜E4 76｜E5 30｜E1b 53｜E2b 13｜E2 10｜E3 9｜E6 7

## 纳入清单（9 条）

| 序号 | 规则 | 要点 |
|---|---|---|
| s3-111 | I1'+I2+I4 | DDR2 与基底刚度对肿瘤细胞转录组/增殖；摘要含衰老读数（结果称衰老无变化） |
| s3-230 | I1'+I2+I4 | 软水凝胶 vs 硬聚苯乙烯（含取向表面），MSC 衰老下调 |
| s3-363 | I1'+I2+I4 | 软骨细胞随基底刚度递增，衰老诱导增强 |
| s3-426 | I1+I2+I4 | Piezo1：硬 ECM 加重 NP 细胞衰老 |
| s3-472 | I1'+I2+I4 | 3D 软支架 vs 2D，衰老基因表达下降 |
| s3-494 | I1'+I2+I4 | 模拟 IPF 肺组织刚度的基质上调成纤维细胞衰老 |
| s3-844 | I1'+I2+I4 | 电纺支架 vs 超生理硬度 TCP，衰老标志下降 |
| s3-909 | I1'+I2+I4 | ECM 刚度与几何经 YAP/TAZ 调控细胞生长与衰老 |
| s4-192 | I1'+I2+I4 | *Matrix elasticity, replicative senescence and DNA methylation patterns of MSCs*（PDMS 不同弹性 vs 组织培养板，10.1016/j.biomaterials.2014.04.079） |

## 本轮最重要的发现：同一篇被两个代理判成对立口径

`s4-192` 就是 Sifter 分片 4 里唯一直接检验「刚度—衰老」的实验，Sifter 依摘要「累积群体倍增数不受基质弹性影响」判 **阴性结果 → E4 + 边界单列**（见 `5a4bdc8f`），Gleaner 这一轮按「刚度分组 + 衰老读数 + 结局方向」判 **纳入 I1'+I2+I4**。

这不是笔误，而是两条规则正面撞车：

- Sifter 口径：纳入桶只装**支持该轴的正向证据**，阴性证据另立一类，避免纳入计数被方向相反的数据污染；
- Gleaner 口径：证据规则（I1'/I2/I4）只问**设计是否成立**（刚度为组间变量、衰老为结局、有读数），不问方向；方向由后续证据评级处理。

同一 DOI 出现对立判定，合并时会直接裂开纳入计数与叙述，因此这是 Culler 文档「坑 1：同一篇异判」的**第二个实例**，而且比第一个（split_1 的 DPSC 综述）更硬：这里两方都读到了原文摘要，分歧纯粹在口径。

## 交 Chief 裁决（跨三片必须一次定线）

1. **「明确设了刚度分组、也测了衰老，但结果显示无变化」→ 纳入 / 需全文 / 阴性桶？** 本片牵扯 s3-111、s4-192；Sifter 分片 4 的 9 条边界里挂着同一条。建议：单列「阴性证据」类，既不进纳入也不进排除，综述中作为反例引用；若坚持二分，则统一进「需全文」由全文抽取阶段定。
2. 与既有悬置项同源、应一并对齐的：**水凝胶/dECM 算不算 I1'**（Culler 建议的硬线：摘要无 soft/stiff 或 kPa 数值分组字样的一律「需全文」；水凝胶须同时满足 ≥2 个刚度档 + 衰老表型读数）。

## split_4 的语料特征（写综述时有用）

- 年份集中在 1980s–2014，四片中最老；纳入率极低（1/1040）不是筛得松，而是这一段年份里「基底刚度作自变量、细胞衰老作结局」的正向实验基本不存在。
- 大量条目是 WoS 专利、植物学/农学与风湿病文献：`SASP` 常指柳氮磺吡啶（salazosulfapyridine），`morning stiffness` 是强直性脊柱炎晨僵，植物「茎秆刚性/叶衰老」是组织衰老 —— 与 Sifter 记录的三类假阳性陷阱完全对应，本轮同样一律 E1。
- 复核池（同时含刚度词与衰老词）split_3 389 条、split_4 460 条，逐条读摘要人工判读；显式改判写入 `work3/overrides3.py`、`work3/overrides4.py`。split_3 的 E4 组里有一条 durotaxis 论文把「SA」误读为 senescent（实为 strongly adherent），已修正。

## 复现路径与踩坑

- 管线：`work3/shard_pass1.py`（初判 → 复核池 `work3/s4x_pool.txt`）→ `work3/overrides3.py` / `overrides4.py`（人工改判层）→ `work3/build3.py` / `work3/build_shard.py`（出四个 sheet 的 xlsx）。
- 复用团队统一正则时踩坑：`import rules` 报 `ModuleNotFoundError`，原因是模块不在 `sys.path`——实际引擎在 `out2/screen/work_culler/rules2.py`，需显式加路径导入，不要指望 `work/rules.py` 存在。
- 初判脚本首版在 `judge()` 里引用未定义的 `ev()`（写代码时把正则变量名和函数名混了），改为直接使用 `NUM`/`AGE` 编译对象后通过。
- 交付前统一复核：统计页与结果页条数一致、序号与输入行序一一对应、摘要证据必须是原文片段（子串比对，不改写）。
