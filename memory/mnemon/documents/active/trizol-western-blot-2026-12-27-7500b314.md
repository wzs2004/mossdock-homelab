---
id: "7500b314-3cf3-447c-8b67-de74704eda7c"
title: "TRIzol 收样做 Western blot：官方用量、蛋白回收与安全要点（2026-12-27）"
description: "贴壁细胞加 TRIzol 后 1.5 mL EP 管 -80℃ 保存并用于 WB 的官方用量依据、按面积推算表、蛋白回收流程、RIPA 对比与安全禁忌；配套证据笔记在 trizol_wb_20261227 目录。"
status: "active"
created_at: "2026-12-27T01:53:32.327Z"
updated_at: "2026-12-27T01:53:32.327Z"
content_hash: "b4bc56120e22b8f2c30abc37051bb160db5cd569e6c159944708c2f27f94a5fb"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-457f9cf9-1440-46b8-ac62-d9d2e19007b7"
memory_body_ids:
  []
---

# TRIzol 收样做 Western blot：官方用量、蛋白回收与安全要点（2026-12-27）

## 场景与核心结论
用户场景：老师/师兄要求把皿里养的细胞「跟之前一样加 TRIzol」，装 1.5 mL EP 管后 -80℃ 保存，用于后续 Western blot；用户不清楚加多少、怎么操作。

- **官方用量基准**：Thermo Fisher TRIzol Reagent User Guide（MAN0001271 Rev.D，2025-03-31）写明每 1 mL TRIzol 对应 `1 × 10^5–1 × 10^7 cells grown in monolayer in a 3.5–cm culture dish (10 cm²)`；组织 50–100 mg / 1 mL；悬液细胞每 0.25 mL 样品（5–10×10^6 动物/植物/酵母细胞，或 1×10^7 细菌）加 1 mL，且样品体积 ≤ TRIzol 体积的 25%。
- **TRIzol 能做 WB，但不能直接当 RIPA 上清离心上样**：官方原文 `Isolated protein can be used for Western Blots`；需走酚-乙醇相/异丙醇沉淀回收蛋白后再溶解定量。
- **最可能的原因**：同一批细胞要同时提 RNA 和蛋白（TRIzol 可单次样本同步分离 RNA/DNA/蛋白）；若只做 WB，直接 RIPA 裂解更短、更易溶。
- 动手前须向师兄确认：是否还要提 RNA、皿的规格与细胞数、1.5 mL 管每管实际装多少。

## 按器皿推算的加量（仅 3.5 cm 皿为官方数字，其余为按 1 mL/10 cm² 的推断，非官方）
| 器皿 | 推算 TRIzol 量 | 备注 |
|---|---|---|
| 3.5 cm 皿 / 6 孔板单孔 | 1 mL（3.5 cm 为官方值） | 6 孔板为面积推算 |
| 12 孔板单孔 | 0.4–0.5 mL | 推算 |
| 24 孔板单孔 | 约 0.2 mL | 推算 |
| 6 cm 皿 | 约 2 mL | 必须分装，1.5 mL 管装不下 |
| T25 瓶 | 约 2.5 mL | 推算，需分装 |
| 10 cm 皿 / T75 瓶 | 约 7.5–8 mL | Hummon 2007 对 80% 融合 T75 实际用 8 mL；需分装 |
| 组织 | 50–100 mg / 1 mL | 官方 |
| 悬液细胞 | 每 0.25 mL 样品 / 1 mL | 官方；样品体积 ≤25% TRIzol 体积 |

1.5 mL EP 管注意：即便 3.5 cm 皿的 1 mL 体系，后续每 1 mL 加 0.2 mL 氯仿后总体积约 1.45 mL，接近管口，建议用 2 mL 管。

## TRIzol 蛋白回收用于 WB（Thermo 官方「Isolate proteins」流程）
1. 吸净培养基；官方注明**加 TRIzol 前不要洗细胞**（`Do not wash cells before addition of TRIzol Reagent to avoid mRNA degradation`）。
2. 直接加 TRIzol，反复吹打匀浆，室温静置 5 min 使核蛋白复合体完全解离。
3. 每 1 mL TRIzol 加 0.2 mL 氯仿，盖紧充分振荡，室温 2–3 min 后离心分相；保留中间层与有机相（若提 RNA 则留水相）。
4. 移去剩余水相，每 1 mL TRIzol 加 0.3 mL 100% 乙醇，颠倒混匀、静置 2–3 min，2000 × g 4℃ 5 min 沉 DNA，转移酚-乙醇上清至新管。
5. 每 1 mL TRIzol 加 1.5 mL 异丙醇，静置 10 min，12,000 × g 4℃ 10 min 沉蛋白，弃上清。
6. 每 1 mL TRIzol 用 2 mL 0.3 M 盐酸胍/95% 乙醇洗液重悬、20 min、7500 × g 4℃ 5 min，重复 2 次；再用 2 mL 100% 乙醇洗 1 次；空气干燥 5–10 min（**不可用真空离心干燥**）。
7. 用 200 µL 1% SDS 反复吹打溶解（50℃ 水浴/加热块助溶；推荐 1% SDS + 8 M 尿素 1:1），10,000 × g 4℃ 10 min 去不溶物，取上清。
8. Bradford 定量（要求 SDS <0.1%），加 loading buffer 煮沸后跑 WB；或走透析方案（对 3 次 0.1% SDS，4℃）。沉淀可在洗液中 4℃ 存 ≥1 个月、-20℃ 存 ≥1 年。

## 保存、文献实证与风险
- 官方要求采集后立即快冻 -80℃/液氮；裂解液 STOPPING POINT 仅写 4℃ 过夜或 -20℃ 至多一年，**官方未给 -80℃ 裂解液保存期限**。建议尽快分相，保留中间层/有机相或酚-乙醇上清冻存，避免反复冻融；文献实证中间层/有机相 -80℃ 存 2 年、酚-乙醇上清 -20℃ 存 3 年后仍可做 WB。
- -80℃ 下 TRIzol 会冻结，解冻后需混匀。
- 文献证实 -80℃ 存的 TRIzol 样本仍能检出 p-Akt、p-ERK、p-c-Myc 等磷酸化蛋白（Simões 2013 / PMC3620933；Kopec 2017 / PMC5392113；Hummon 2007 / PMC4721573）。
- 与常规 WB（RIPA + 蛋白酶/磷酸酶抑制剂、冰上、BCA、loading buffer 煮沸）相比：TRIzol 沉淀难溶、总蛋白量略低、定量受酚/SDS 干扰，Simões 2013 明确其更适合半定量 WB；体积不足会裂解不充分/黏稠，PBS 或培养基残留会影响提取（样品体积 ≤25% TRIzol 体积）。

## 安全与废液（USC EHS 硫氰酸胍 Fact Sheet，rev. 01/2026）
- TRIzol 含苯酚 + 硫氰酸胍：硫氰酸胍为 GHS 急性毒性 4 类、皮肤轻度腐蚀（1C）、眼部强腐蚀（1）；操作须戴护目镜和一次性手套，在通风柜进行，接触材料须耐苯酚/硫氰酸胍/氯仿。
- **含硫氰酸胍的废液与污染耗材（含 TRIzol/TRI Reagent/QIAzol）绝不可与漂白剂或强酸混合**（可产生氯气、氰化氢），须作为化学危废单独分类、清晰标识收集。

## 参考来源与本地证据文件
- Thermo Fisher TRIzol Reagent User Guide（MAN0001271 Rev.D 2025-03-31）：https://www.thermofisher.com/TFS-Assets/LSG/manuals/trizol_reagent.pdf ；本地提取文本 `/Users/a997/.dsh/bot/workspace/trizol_wb_20261227/trizol_guide.txt`、PDF `/Users/a997/.dsh/bot/workspace/trizol_wb_20261227/trizol_reagent_user_guide.pdf`
- Thermo TRI Reagent 官方 DNA/蛋白分离协议：https://www.thermofisher.cn/cn/zh/home/references/protocols/nucleic-acid-purification-and-analysis/dna-extraction-protocols/tri-reagent-dna-protein-isolation-protocol.html
- Simões 2013（PMC3620933）、Kopec 2017（PMC5392113）、Hummon 2007（PMC4721573）
- USC EHS Guanidinium Thiocyanate Fact Sheet：https://bpb-us-w1.wpmucdn.com/sites.usc.edu/dist/0/713/files/2026/01/guanidinium-thiocyanate-fs-v5.pdf ；本地 `/Users/a997/.dsh/bot/workspace/trizol_wb_20261227/guanidinium_fs.pdf`
- 本轮证据笔记：`/Users/a997/.dsh/bot/workspace/trizol_wb_20261227/source_notes.md`（另有本地旧方案检索笔记 `/Users/a997/.dsh/bot/workspace/trizol_wb_20261227/local_findings.md`，具体内容未在本检查点展示）
