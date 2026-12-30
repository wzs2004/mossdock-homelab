---
id: "3142a2fd-0cb5-4b81-a033-8070e4050369"
title: "MarginNote 5 原生目录重建验收与物质卡图片内嵌 v2 实测：ZNOTES PaintNote 根因、70/83 带图与 with_media 关闭（2026-12-23）"
description: "原生目录重建（口腔 1543 / 牙科 474，独立验收 PASS）与物质卡内嵌图 v2 实测：离线 29/29、UI 不显示，根因指向 MN5 的 ZNOTES PaintNote，ZMEDIA_LIST 只是派生缓存；70/83 卡带图、with_media 暂关，等待黄金样本"
status: "active"
created_at: "2026-12-23T09:14:56.684Z"
updated_at: "2026-12-23T09:14:56.684Z"
content_hash: "2c20621cca9aaf120252651787f657fcd2e2292b859dadca1f06fa31ef8c88ad"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-b8509d0e-774e-483e-9b74-fc27ce95c960"
memory_body_ids:
  []
---

# MarginNote 5 原生目录重建验收与物质卡图片内嵌 v2 实测（2026-12-23）

承接 `472cc0cf-22f7-4612-81e1-47cc2ef06b98`（原生目录基线与 ZMEDIA bplist 调研）、`9e140a17-e654-4ee8-a4ad-dad9efbb741e`（A/B 测试快照）与 `47015658-faf3-465a-bfda-4bfbc7fee1e8`（A/B 导入实测）。本文补记本轮新结果：**原生目录重建完成且独立验收 PASS；卡背图片在 v2 实测中仍不显示，根因判断改为 MN 5 的图片在评论 `ZNOTES`（PaintNote），`ZMEDIA_LIST` 只是派生缓存。**

## 1. 原生目录重建：已完成，独立验收 PASS

- 做法：备份后移除手写目录节点，在 MN 中用原生「转化成脑图」重建；期间暂停 watcher，完成后恢复（pid 3033）。卡片、解释、物质卡数量与颜色未动。
- **口腔 `oral-prosthodontics`：1543/1543 精确一致**，含旧版漏掉的 2 条 appendix：`中英文专业词汇索引` p486、`彩图` p492（旧 `mn_build.py:561` 只遍历 `chapters`）。新 topic 81 共 2010 notes：1543 目录 + 186 名词 + 46 简答 + 232 解释 + 2 组根 + 1 目录根。
- **牙科 `dental-materials`：474/474**；473 条精确一致，唯一差异是 MN 去掉书签末尾分号（`调配,尸呐;` → `调配,尸呐`，p177），不是缺条。新 topic 80 共 1187 notes：474 目录 + 235 名词 + 78 简答 + 313 解释 + 83 物质 + 3 组根 + 1 目录根。
- 层级、页码、DFS 顺序均核对一致。**牙科首次转化的坑**：MN 停在「物质」子脑图，21 章被挂到物质根下；后用新建的 4096 根移挂回来并重开验证，物质根下只剩 83 张物质卡。
- 同步：NAS JSON、Zotero 附件、WebDAV 同 md5（口腔 `560a…`，牙科 `8656…`）；网站 API 计数 1543/232 与 474/396；commit `038ba13` 已推送。
- 验收报告：`/Users/a997/Documents/学习记录/二组/_work/toc_native_verify_oral_20261223.json`、`toc_native_verify_dental_20261223.json`。校验工具：`verify_toc_native_20261223.py` + `toc_native_baseline_20261223.json`（四层：ZTOCENTRY / MN 原生目录 note / NAS JSON / 站点 HTML）。
- **watcher 判定陷阱**：牙科 83 张物质卡同样 `ZTYPE=6`，不能只凭 `ZTYPE=6` 判目录；建议 `ZTYPE=6 AND ZZINDEX=20480 AND ZSTARTPAGE IS NOT NULL`，并保持 `group_of → material` 的卡片判定。

## 2. 物质卡图片内嵌 v2：离线全过，UI 仍不显示

- `mn_build.py` 已加入物质卡图片内嵌（commit `fe3fdd5`）。按本轮实测口径：**83 张卡中 70 张带图、13 张无图；106 处引用、83 个唯一图片**（36 张两图、34 张单图）。此前文档的「53 张卡各带 2 图」为旧统计，以此轮为准。
- Prober 独立审计 PASS：106 处引用、83 唯一图、70 带图、13 无图，源文件逐字节一致；牙科带图快照离线 29/29 通过，watcher 已换新脚本。
- v2 测试本按 Builder 正常路径补齐 **ZBOOK + ZBOOKCONFIG + 真实文档绑定**（v1 漏 `attach_pdf`，ZBOOK 绑定为空；v1 因此不出现在学习集列表、打开空白）；离线 16/16 通过，MN 能列出并有完整 893 字正文。
- **但卡背仍看不到图**。结论：`ZMEDIA_LIST` 只是评论媒体的派生缓存；MN 5 的图片实际在卡片「评论」的 `ZNOTES`（`PaintNote`）里，手工拼的 `ZMEDIA`/`ZMEDIA_LIST` 格式不被识别渲染。早期文档中「ZMEDIA 写入格式被接受」只说明 DB 自洽，不等于 UI 可显示。
- 报告：`/Users/a997/Documents/学习记录/二组/_work/mn_image_v2_ui_验证报告_20261223.md`。
- **止损动作**：Scriber 先把 `mn_build.py` 的 `with_media` 默认关掉，避免 watcher 把「有图但不显示」的快照同步进 Zotero。下一步是在 MN 用照片库真插一张图取黄金样本（查看 `ZNOTES`/PaintNote 实际结构），Prober 并行查资料；再重做 v3 测试本，验证通过后才给牙科 70 张卡上内嵌。测试本 topic 82–86 暂留。

## 3. 状态边界

- 目录部分：已上线、独立验收 PASS。
- 图片内嵌：**未上线**；`ZMEDIA` 手拼方案已被 UI 实测否决，等待 MN 原生插入的黄金样本。切勿据此文档直接在正式库批量写图，也不要把「离线通过」当成「MN 显示通过」。
