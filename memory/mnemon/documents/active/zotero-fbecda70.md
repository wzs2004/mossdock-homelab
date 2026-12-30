---
id: "fbecda70-cf79-4cc9-9a14-ecdfaeb6cb6b"
title: "口腔金属嵌体教学素材取证：Zotero 全文缓存抽取路径、教材原文数据与可用外网通道"
description: "学习一组「金属嵌体」备课素材的取证结论：PDF 失效时用 .zotero-ft-cache 逐字抽章节的可复用方法、fulltext.sqlite FTS5 的可用与不可用查询、教材硬数字清单与 OCR 风险、二类洞证据缺口、本机可用/不可用的检索通道、Zotero itemKey 与 zotero:// 链接格式、交付文件位置。"
status: "active"
created_at: "2026-12-09T14:24:11.432Z"
updated_at: "2026-12-09T14:24:11.432Z"
content_hash: "4530f4174a1c95f55255d481b2a51c3978a313c0fe0c140fd82a5beb0502c3a4"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-a5ef7ae1-8c98-44af-a9cf-ccfd2748caa7"
memory_body_ids:
  []
---

# 口腔金属嵌体教学素材取证（学习一组 / 2026-12）

为「金属嵌体（邻𬌗嵌体牙体预备）」备课取证：从本机 Zotero 取教材原文 + 拼 B 站视频清单 + 学术文献。目标是可复核的原文与可点开的链接，不接受记忆转述与编造链接。

## 1. 可复用方法：PDF 本体失效时，从 `.zotero-ft-cache` 抽整章节

本机 Zotero 里多本教材的 PDF 本体已不可用（115 网盘目录为空），但**每个附件旁都有 `.zotero-ft-cache` 纯文本全文索引，可直接切字符区间取原文，无版面但可逐字引用**。

- 定位：`/Users/a997/Zotero/storage/<ATTACHMENT_KEY>/.zotero-ft-cache`
- 例：《口腔修复学》第 3 版 → item `7W6Z929J`，attachment `C86ILUFX`；缓存 292,364 字节级体量，搜「嵌体」命中 165 处。
- 做法：先按关键词取命中偏移 → 用标题（如「（五）合金嵌体的牙体预备」）在偏移区间内定位小节边界 → 按 `start/end` 原样切出，不改一字。
- 本次成果：字符区间 **92405–99832**，7,427 字，即「第三章 牙体缺损的修复 → 第三节 牙体缺损修复各论 → 一、嵌体」整节（署名 谭建国、刘玉华、陈立）。
- 小节偏移量（相对该节起点）：类型 274 / 优缺点 1046 / 适应证 1512 / 修复设计 2002 / 合金嵌体牙体预备 2584 / 高嵌体 3658 / 试戴与粘接 4565。这套「标题+偏移」定位法比整篇 grep 可靠，可直接复用。

### `fulltext.sqlite` 的 FTS5 边界
- `fulltextContentCJK` 为 `fts5(text, tokenize='ascii', content='', contentless_delete=1)`——**contentless**：`SELECT ... WHERE content LIKE` / `SUM(LENGTH(content))` / 取 `itemID` 全部报 `no such column`。只能做 MATCH 命中计数，取不到正文与条目映射。
- 可用查询：命中数（嵌体 3、窝洞 5 条 itemID）；不可用：按内容取正文、按 item 关联。结论：**要正文必须回到 `.zotero-ft-cache` 文件，别在 FTS 里找字符**。

## 2. 教材硬数字（已逐字核对，明天最可能被问）

洞深 ≥2mm；金属嵌体洞缘斜面 45°（瓷/树脂嵌体**不能**做洞缘斜面，需足够厚度）；邻面龈阶（龈壁）宽 1.0–1.5mm、龈壁洞斜面 45°~60°；鸠尾峡 = 颊舌尖宽度的 1/4~1/3，位于两相对牙尖三角嵴之间；与邻牙留 0.6mm 间隙；洞缘离开咬合接触点 1mm；非金属嵌体轴壁外展 12°~15°；高嵌体：功能尖磨 1.5mm / 非功能尖 1.0mm / 肩台 1mm / 反斜台 0.5mm。

**OCR 风险（务必标红，对纸质书核）**：原文出现「轴壁外展 60」「两颊舌轴壁可外展 60」，应为 6°，扫描件把 ° 识成 0。处理纪律：**不在原文里改字**，只加 `⟪OCR⟫` 标记并说明推断。

## 3. 二类洞证据缺口（负结论，别包装成原文）

- 《牙体牙髓病学》第 3 版（item `JNL3XGKL`，attachment `JZVDKYSG`）缓存只截到第四章（末页表 4-2 龋危险性评估），**窝洞预备章节不在缓存里**。
- 全库 FTS 搜「二类洞 / Ⅱ类」0 命中；`endo Ⅱ类` 0、`endo 窝洞` 13、`endo GVBlack` 1。
- 因此对比表中二类洞的洞深、龈壁宽、树脂斜面、鸠尾峡 4 处标 `通用·待核`，不作原文引用。可直接引用的只有 T1 明写「与充填体窝洞要求相同」的四条：预防性扩展、底平、壁直、点线角清楚。
- 待补路径：等 PDF 本体恢复；已定位替代条目（如 秦满《儿童口腔科临床操作教程》item `9BQSFB93` / attachment `5ZVV3486`，但属乳牙口径，未采用）。

## 4. 本机检索通道实测（能力事实，影响交付口径）

- **不可用**：`web_search` → `configured web provider "ddg" is not registered`；`web_fetch` → `"fs-quality-fetch" is not registered`；YouTube 直连 http=000；DuckDuckGo HTML http=000；Bing 302 无结果。
- **可用**：B 站搜索 API（code=0，`num=1000`；查询串**不能带引号**，引号会返回 HTML 致 parse fail）、B 站视频页 curl 200（本次 5/5 页 200，字节数 46k–55k）、PubMed、Crossref（DOI 查询 200，doi.org 302）、doi.org 解析。
- 结论口径：YouTube / 小红书 / 抖音 / 知网 / 院校教程一律写「未抓到可验证链接」，只给 B 站站内搜索入口，不编链接。
- 视频纪律：10 条 BV 号全部 curl 实测 200，标题/UP/时长/播放数取自 API；**未看片 ⇒ 不写分钟:秒时间点、不写「这段讲了什么」**。

## 5. Zotero itemKey / 链接格式（给入库环节）

| 条目 | itemKey | attachmentKey | 状态 |
|---|---|---|---|
| 口腔修复学 第3版 | 7W6Z929J | C86ILUFX | ✅ 原文已抽 |
| 固定义齿修复学精要 | C23QK77P | WRZIE4Y8 | ⚠️ 26 处命中未逐条抽 |
| 牙体牙髓病学 第3版 | JNL3XGKL | JZVDKYSG | ❌ 缓存缺窝洞章节 |
| 口腔修复工艺图谱 | 9ZZBILJE | BG6C6BP9 | ❌ 无缓存 |
| 儿童口腔科临床操作教程 | 9BQSFB93 | 5ZVV3486 | ❌ 乳牙口径未用 |
| 牙科修复材料学 | 3F6K9D6V | WPSDVMPQ | ❌ 缓存近空 |
| 口腔疾病诊疗指南 第3版 | Q59Y62F2 | 9RXVSJWV | ❌ 无缓存 |
| 口腔美学修复临床实战 | JF2LYQSA | ZKBI6ZLA | ❌ 无缓存 |
| 口腔材料学 第3版 | Y5BJ92IS | — | ❌ 无附件 |

可点击跳转格式：`zotero://select/library/items/<itemKey>`、`zotero://open-pdf/library/items/<attachmentKey>`；**不要用 collection 链接**。

## 6. 交付物与代表文献

- `/Users/a997/Documents/学习记录/一组/_work/metal-inlay-sources.md`（主报告：B 段原文、C 段资源表、D 段对比表、E 段「10 个数」速记）
- `.../metal-inlay-sources.json`（9 条目 / 10 视频 / 7 文献 / 13 对比行）
- `.../metal-inlay-textbook-excerpt.txt`（7,427 字逐字原文，字符区间 92405–99832）
- `.../raw-修复学-嵌体章.txt`（更早的粗切版本）
- 高价值文献：10.1007/s00784-024-05682-7（瓷 inlay/onlay vs 铸金部分冠长期回顾）、10.7759/cureus.44711（Class II 嵌体洞形断裂抗力）、10.3390/polym15163413（Class II MOD 直接/间接修复）、10.1016/b978-0-323-47833-5.00018-6（Sturdevant 第 19 章 Class II 铸金修复）。
- B 站代表视频：BV1zNsheMEMT（第二站 磨牙邻面嵌体牙体预备）、BV1Ji421m7dh（二类洞制备）、BV1N1421t7qN（后牙嵌体预备设计理论）、BV18Z421W7BM（二类洞细节得分）。

## 7. 下一步（未做）

1. 把《固定义齿修复学精要》26 处嵌体命中逐条抽出来，补英文教材口径。
2. 二类洞原文等 PDF 本体恢复后补（先解决 115 网盘文件缺失）。
3. 视频时间点需真正看片后再补。
