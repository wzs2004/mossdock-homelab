---
id: "35c13b2f-2c0c-4391-9128-d8714df4d49b"
title: "Culler 分片 2 筛片结果与跨片合并三坑（ECM 刚度 × 细胞衰老，1040 条）"
description: "split_2（1040 条）摘要级筛选：纳入 7/排除 791/需全文 242、E 规则分布、5 篇去重纳入与证据，以及合并前必须统一的三个坑（同篇异判、跨文件 DOI 重叠、水凝胶是否算 I1' 的硬线建议）。"
status: "active"
created_at: "2026-12-09T10:45:30.907Z"
updated_at: "2026-12-09T10:45:30.907Z"
content_hash: "988cc3d06e24508b23f0b153625d014de8132ac62265d04e59e037c4ff469a62"
source_paths:
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/Culler_split_2_结果.xlsx"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/Culler_交接与合并注意_20261209.md"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/work/culler_rules.py"
  - "zotero-ecm-senescence/sr-2026-12/out2/screen/split_2.json"
session_ids:
  - "mnemon-review-v1-8773fd66-b6ed-4bfc-bbd9-f060bf857ebc"
memory_body_ids:
  []
---

# Culler 分片 2 筛片结果与跨片合并三坑

主题项目：`zotero-ecm-senescence/sr-2026-12`，systematic review「基质刚度（substrate/matrix stiffness）→ 细胞衰老（cellular senescence）」。
本片由 Culler 处理 `out2/screen/split_2.json` 共 **1040 条**，仅做摘要级筛选；口径沿用 Chief 的 I 规则与统一引擎 `work/culler_rules.py`。

相关既有文档：
- `2425d2f7-5162-420d-89d0-b5f96cf57b7b`（Winnower batch1 口径与 E1–E6 定义）
- `767752fd-5d05-4139-a6dd-02dd3699f056`（Sifter vs Winnower 跨片可比性诊断与 R1–R3 判据）
- `5a4bdc8f-9e6a-452a-870e-f9ce26f20f87`（Sifter 分片 4：阴性结果归 E4、假阳性三陷阱）

## 产出与统计

`out2/screen/Culler_split_2_结果.xlsx`（sheet：筛选结果 1040 行 × 10 列 / 统计 / 边界-待Chief裁决 11 行）
交接说明：`out2/screen/Culler_交接与合并注意_20261209.md`

| 判定 | 条数 |
|---|---|
| 纳入 | 7（含 2 对重复记录，去重后 **5 篇**） |
| 排除 | 791 |
| 需全文 | 242（摘要缺失/过短 225 + `I1'?` 待核方法段 17） |

排除规则分布：E1 679｜E5 46｜E2 19｜E4 16｜E3 12｜E1b 10｜E6 7｜E2b 2。
边界 11 条，均给出倾向处置，未硬判。

## 纳入的 5 篇（7 条）

| 序号 | 规则 | 要点 |
|---|---|---|
| 305 | I1+I2+I4 | 高基质刚度经溶酶体途径降解 lamin A/C 促 AEC II 衰老（10.1186/s12931-025-03201-0） |
| 330 | I1'+I2+I4 | 基底刚度升高破坏衰老细胞核—骨架力学耦合，跨三种衰老模型、刚度作调控变量（10.1016/j.mtbio.2025.102472） |
| 359/360 | I1+I2+I4 | 硅肺中持续高基质刚度经 DRP1 促肌成纤维细胞衰老（**同文重复两条**，摘要前 1360 字符几乎一致） |
| 503 | I1'+I2+I4 | 刚度可调明胶水凝胶系列传代，经氧化还原稳态与骨架张力延迟 MSC 衰老（10.1038/s41598-025-04779-7） |
| 647/648 | I1'+I2+I4 | 软基底 vs 硬 TCP，染色质凝聚延缓 hMSC 复制性衰老（**同文重复两条**） |

另有 6 条在「需全文」堆里读摘要后确认为更确定的纳入候选（EZH2/H3K27me3 力学表观漂移、PVA-GA 抗氧化水凝胶、YAP 逆转 RPE 衰老等），因摘要信息不足以定规则号仍留在需全文。

## 质检

- 1040 条「摘要证据」逐条与该条摘要原文做**子串比对，0 处不符**；证据字段全部为原文片段，无改写。
- 摘要缺失的 270 条一律标「需全文」，未用摘要硬判排除。
- 序号与输入行序一一对应（pos 校验 `[1, 2, 1040]` 通过），判定列与统计页条数一致。

## 合并前必须统一的三个坑

1. **同一篇异判**：DPSC 系统综述一篇，`split_1` 判「边界/E4?」（理由：结局是分化非衰老），Culler 依原文 `Compliant substrates ... delayed senescence` 判 `I1'+I2+I4` 纳入。合并时**同一 DOI 必须一个口径**，否则纳入计数与叙述都裂。
2. **跨文件 DOI 重复**：`Sifter_batch1_结果.xlsx`（1782 行）与 `split_1_结果.xlsx`（1040 行）实测 **300+ 条 DOI 重叠**（抽查 15 条重复 key 判定一致，但不代表全量一致）。四片不能直接相加，合并前须按 DOI 去重并做判定冲突表。
3. **纳入率差两个数量级**：四片纳入率 0.1%–0.8%（Sifter 9 / Winnower 7 / split_1 2 / split_2 7 / split_3 8 / split_4 1），根子在「刚度可调水凝胶/dECM 算不算 I1'」这一条口径没有硬线。
   建议硬线：**摘要里没有 soft/stiff 或 kPa 数值分组字样的，一律「需全文」，不许纳入**；水凝胶类须同时满足「设 2 个以上刚度档」+「有细胞衰老表型读数」。

坑 3 与 Winnower 文档中悬置的「dECM 类约 20 条算不算 I1'」同源，也与 Sifter 分片 4 边界里的 dECM 条目同源——三处应一次定线，交 Chief 裁决。
