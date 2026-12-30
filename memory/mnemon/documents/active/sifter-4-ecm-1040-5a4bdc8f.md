---
id: "5a4bdc8f-9e6a-452a-870e-f9ce26f20f87"
title: "Sifter 分片 4 筛片结果与口径增补（ECM 刚度 × 细胞衰老，1040 条）"
description: "Sifter 分片 4（1040 条）摘要级筛选结果、9 条边界、阴性结果与三类假阳性陷阱新口径，及 Sifter_batch1 按 Culler 口径回改后的计数与工作目录约定。"
status: "active"
created_at: "2026-12-09T10:44:04.737Z"
updated_at: "2026-12-09T10:44:04.737Z"
content_hash: "1b364f95439a75f87886f7ee801245bd358814972fa5acae1dc706ad8d8247d6"
source_paths:
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/split_4_结果.xlsx"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/Sifter_batch1_结果.xlsx"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/split_4.json"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work/sifter"
session_ids:
  - "mnemon-review-v1-514d5a9d-8666-411f-8bdb-9f8554ff4ee6"
memory_body_ids:
  []
---

# Sifter 分片 4 筛片结果与口径增补

关联文档：`2425d2f7-5162-420d-89d0-b5f96cf57b7b`（Winnower batch1 口径与 E1–E6 规则定义）。本篇只记分片 4 的增量，不重复基础规则表。

## 产出与数据

- 结果表：`out2/screen/split_4_结果.xlsx`（sheet：筛选结果 1040 行 / 统计 / 边界-待Chief裁决 9 行）
- 数据源：`out2/screen/split_4.json`（1040 条，WoS 记录自带摘要）
- 回改后重出：`out2/screen/Sifter_batch1_结果.xlsx`
- 脚本与中间文件目录：`out2/screen/work/sifter/`

## 分片 4 判定结果（终版）

1040 条 → 纳入 **0** / 排除 **829** / 需全文 **211**

排除分布：E1 633｜E1b 144｜E4 41｜E2b 7｜E3 4（E2、E5、E6 均为 0）

需全文 211 = 204 条摘要缺失 + 7 条「只讲材料制备、未说明测什么」。

## 关键结论：本片正命中为零，且原因可解释

全片唯一直接检验「刚度—衰老」的实验是 *Matrix elasticity, replicative senescence and DNA methylation patterns of MSCs*（PDMS 不同弹性 vs 组织培养板，DOI 10.1016/j.biomaterials.2014.04.079），摘要明写**累积群体倍增数不受基质弹性影响**——是阴性结果，不是正命中。

配合分片年份分布（集中在 2016 年及以前，四片中最老），可支撑一个写综述时有用的判断：**基底刚度与细胞衰老之间的正向实验证据在这段年份区间基本不存在**，早期文献里该轴多以器官/组织层面僵硬（后果）或材料参数形式出现。

## 口径增补（本片确立，建议全员沿用）

1. **阴性结果不作纳入**：设计正确、但结局指标显示「刚度未改变衰老读数」的条目归 E4，并在边界 sheet 单列，供综述作为阴性证据引用。理由：纳入桶应只装支持该轴的正向证据，阴性证据另行成类，否则纳入计数会被方向相反的数据污染。
2. **反向因果归 E2**：衰老细胞对递增基底刚度的响应变差（响应减弱而非刚度致衰老）属 E2，不属 I1′。
3. **三类新增假阳性陷阱**（关键词命中但语义无关，一律 E1）：
   - `morning stiffness` = 强直性脊柱炎「晨僵」临床指标（本片 24 条命中）；
   - `SASP` = 柳氮磺吡啶（salazosulfapyridine）或磺化多糖（sulfated polysaccharide），非衰老相关分泌表型（10 余条）；
   - 人口学/生态学中的 `elasticity`（弹性系数、矩阵弹性分析，如 Leslie/Lefkovitch 模型）与植物学「茎秆刚性 / 细胞壁木质化」。
4. **植物与作物文献**（叶衰老、花冠衰老、抗倒伏 Young's modulus）单独识别：组织衰老 + 组织刚性，非细胞衰老表型，判 E1，避免与哺乳动物细胞衰老混桶。

## 分片 4 的 9 条边界（交 Chief 裁决）

最需要裁决的两条：

1. 上述 PDMS 阴性结果 —— 是否在综述中单列「阴性证据」一类（本片暂按 E4 + 边界单列）。
2. *Delineation of in vitro chondrogenesis of human synovial...*（dECM 与塑料瓶对照，摘要提 low elasticity，但真实变量是基质种类/三维形貌）—— 算 I1′ 还是 E1。此条与 Winnower 文档中「dECM 类约 20 条」的悬置口径同源，两片应一并定，否则跨片会裂。

其余边界为：软水凝胶 + p38 抑制共同干预（刚度非唯一变量）、胶原刚度梯度调控 PAK1 取向但无衰老读数（E4 还是值得全文核实）、MT1-MMP 缺失致衰老且只测「核刚度」（E1b）、小梁网细胞自身刚度随龄升高（E1b）、glucosepane 为衰老 ECM 交联成分（E1b）、衰老加速小鼠舒张性心衰左室腔僵硬（E1）、水凝胶微球交联方式比较（材料参数非组间自变量）。

## Sifter_batch1 的回改（跨片一致性）

按 Culler 的 E2 口径，把首批 #1304（三模型 × 递增基底刚度、读数为核-骨架耦合）由纳入改判为**排除 E2**。首批计数因此变为：

- 纳入 **9**（I1′ 6 / I1 2 / I5 1）、排除 **1432**、需全文 **341**、边界 **23**（该条说明同步改写）。

教训：分片之间的口径（尤其是「反向因果」与「阴性结果」）一旦后置修订，必须回溯已交付批次并重出文件，否则同一综述的四个分片会各自成立而互相矛盾。

## 协作与目录约定

- 脚本、中间 JSON/TXT 一律放自己的子目录（本片为 `work/sifter/`），不写 `work/` 根目录。
- 已发生一次同名覆盖事故：Sifter 的 `build_xlsx.py` 覆盖了 Winnower 的同名脚本。恢复需按 Winnower 现存中间 JSON 反推。
- 分片内先按「摘要是否同时出现衰老词与刚度词」分桶（本片 370/1040），再对子集人工/规则精判，可把逐条阅读量压到三分之一左右；无摘要条目直接进需全文桶，不硬判。
