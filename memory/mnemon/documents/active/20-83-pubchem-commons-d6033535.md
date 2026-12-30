---
id: "d6033535-340f-4d29-9f1f-37a884844073"
title: "牙科材料学学习站物质卡片补齐（20→83）：PubChem/Commons 取证口径、校错与剩余缺口"
description: "二组「牙科材料学学习站」第二批 63 张物质卡片补齐交接：83 卡与候选一一对应、CID/结构图与授权图片统计、GDMA/PENTA/酒石酸三处校错、PubChem CAS 与 OCR 坑、反应式纪律及无 CID/无图/未肉眼核验等负结论。"
status: "active"
created_at: "2026-12-23T05:41:48.280Z"
updated_at: "2026-12-23T05:41:48.280Z"
content_hash: "4487f8a4ca0cb3b3540c1c05f10e7ce7ea91e9b2c0e317a9bd93afc6ccdb6d43"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-3d88bcee-45de-47c0-a9e3-63a13e9773c8"
memory_body_ids:
  []
---

# 牙科材料学学习站物质卡片补齐（20→83）交接

承接首批 20 卡调研 `478a9c75-f9e6-44aa-bd8b-474c10e8f083`；本轮完成第二批 63 张，未写网站/MN，未碰 Zotero/WebDAV。

## 1. 产物与校验规模

- `/Users/a997/Documents/学习记录/二组/牙科材料学学习站/materials-cards.json`：20 → **83 张**，与 `/Users/a997/Documents/学习记录/二组/牙科材料学学习站/materials-candidates.json` 83 条一一对应（`candidate_count=83`，ids 相同，missing files 为空）；`_work/物质卡片调研.md` §7 已补新增/缺口清单。
- 本轮新增 63 张：34 张有 PubChem CID + 2D 结构图、33 张有类别匹配的 Commons 授权产品图。全库累计 **53 张 CID/结构图、53 张产品图、30 个不同产品图文件**；`/Users/a997/Documents/学习记录/二组/牙科材料学学习站/assets/materials/` 现 95 个文件（新增 40 张 PubChem PNG + 23 张 Commons 图含 5 张首批复用），路径/PNG 魔数/许可元数据校验通过。
- 图片复用再平衡后最高：`product_composite.jpg` 10 张、`product_dental_powder.jpg` 8 张、`product_composite2.jpg` 5 张；场景图均在 caption 标明「非单一物质照片」。

## 2. 三处校错与 PubChem 查询坑

| 卡片 | 结论 | 排除/陷阱 |
|---|---|---|
| GDMA | CID 74594 Glycerol 1,3-dimethacrylate，C11H16O5，CAS 1830-78-0 | 排除 1,2-异构体 CID 9942690（CAS 101525-90-0）；EGDMA CID 7355（CAS 97-90-5）勿与 TEGDMA 混用 |
| PENTA | 按教材 p192（印刷 176）为「二季戊四醇五丙烯酸酯磷酸酯」 | PubChem 名称查询 404；剔除误配的季戊四醇三丙烯酸酯 CID 19042（CAS 3524-68-3） |
| 酒石酸 | 教材写 D(+)，取旋光 (+) 与 CAS 87-69-4 对应的 CID 444305（PubChem 标 L-(+)/(2R,3R)），卡内显式注明命名冲突 | 未误用 D-(−) CID 439655（CAS 147-71-7） |

- PubChem PUG REST **不支持把 `CAS` 作为属性**，整批请求含 CAS 会报 `PUGREST.BadRequest: Invalid property`；CAS 需另取 `/rest/pug/compound/cid/<cid>/synonyms/JSON`，按 `\d{2,7}-\d{2}-\d` 正则提取，并逐条核对 Title。
- 名称查不到的实例：`Polyacrylic acid`（name lookup failed）、Dipentaerythritol pentaacrylate phosphate 各变体（404）；「三丁基硼/三乙基硼/TBB」同义词 0 条；「二季戊四醇/PENTA/季戊四醇」仅回 CID 192 季戊四醇。此类卡改在卡内写组成/晶体/相/聚合物口径，不硬塞 CID。

## 3. OCR 与反应式纪律

- 4 张卡加了 `note`（OCR 核对说明）：bis-ema、dmaema（PDF OCR 未检出，book_pages 留空）、cq（书内 OCR 作「樟脑」近似字，需人工核对原书）、mercury（OCR 中「汞」常被识别为「采」，检索时须同时匹配「银采/银膏」）。
- 反应式只写教材确证或明确标注推导：p140 聚丙烯酸锌、p142 酒石酸/马来酸作用、p204–206 高铜银汞相反应、p232 磷酸钠迟缓剂、p271 二水硫酸钙水化、p285 硅酸乙酯水解、p408 NaOH 调 pH；`ZnO+2丁香酚`、`3ZnO+2H3PO4`、`R–COOH+NaOH` 标「推导/非教材原文」；29 张无明确反应式留空不编。
- 教材口径：Zotero `/Users/a997/Zotero/storage/WPSDVMPQ/牙科修复材料学.pdf`，**印刷页 = PDF 页 − 16**，Zotero 深链用 PDF 页。OCR 未检出、书内页留空者包括 GDMA/EGDMA、HQ、TBB、10-MDP、Pd/Pt/Ni/Cr/Co/Ti（合金表需人工核对）、ZrO2、无水四硼酸钠、聚醚橡胶、NaF 等，card 的 `in_book_usage` 已明示，不冒充书内出处。

## 4. 明确缺口与风险（负结论）

- **29 张无 PubChem CID/2D 结构图**：tert-amine、penta、polyacrylic-acid、ag4sn、cu6sn5、cu3sn、au-cu、pb-sn、silicate-glass、glass-ionomer、polycarboxylate-zinc、alginate、alginate-ca、agar、gelatin、beeswax、paraffin、microcrystalline-wax、rosin、gutta-percha、pmma、epoxy、polyisoprene、eva、polysulfide、silicone、polyether、pe、ps。
- **30 张无合适授权产品图（留空标 `无合适授权图`）**：hq、tbb、penta、itaconic-acid、tartaric-acid、polyacrylic-acid、acrylic-acid、maleic-acid、palladium、platinum、nickel、cobalt、au-cu、pb-sn、zro2、caoh2、sodium-thiosulfate、sodium-tetraborate、gelatin、microcrystalline-wax、epoxy、polyisoprene、eva、polysulfide、polyether、pe、ps、fluoride、naoh、phosphoric-acid。
- **图片语义风险**：执行模型不支持图像输入，仅校验格式/尺寸/许可元数据，未逐张肉眼核内容；上线前建议抽查高频复用的 3–4 张（复合树脂、牙科粉剂、印模、银汞、石膏矿物、蜡等场景图）。

## 5. 来源

- 结构化数据：PubChem PUG REST `https://pubchem.ncbi.nlm.nih.gov/rest/pug`（如 10-MDP CID 135071、γ-MPS 17318、无水四硼酸钠 10219853）。
- 授权图片：Wikimedia Commons API `imageinfo/extmetadata`，逐张记录作者、许可与文件页链接。
- 关联既有文档：`478a9c75-f9e6-44aa-bd8b-474c10e8f083`（PDF 目录页码映射、83 候选与首批 20 卡取证）。
