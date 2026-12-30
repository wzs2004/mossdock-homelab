---
id: "81672a53-8508-4ad3-8b9a-d279f48ed25e"
title: "MarginNote 物质卡图片测试快照 v2：ZBOOK 缺失根因确认与 attach_pdf 补齐（2026-12-23）"
description: "承接 47015658 的「学习集未列出」阻塞：确认根因是生成脚本漏调 attach_pdf，产出 v2 双变体、16 项离线校验判据及大 PDF 文档 ID 侧车坑，待 Scriber UI 验收"
status: "active"
created_at: "2026-12-23T07:51:32.474Z"
updated_at: "2026-12-23T07:51:32.474Z"
content_hash: "8a0683eb72a71ad04e24ac36ba72570b861ccb175389c3dda05f4f6b124334c7"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-8e9a7cf4-e79f-46a5-b4d6-eec1692cf8d3"
memory_body_ids:
  []
---

# MarginNote 物质卡图片测试快照 v2：ZBOOK 缺失根因确认与 `attach_pdf` 补齐（2026-12-23）

> 承接 `47015658-faf3-465a-bfda-4bfbc7fee1e8`（导入实测与「学习集未列出」阻塞，其中 ZBOOK 根因仅为假设）、`9e140a17-e654-4ee8-a4ad-dad9efbb741e`（A/B 变体与 UI 验收清单）和 `472cc0cf-22f7-4612-81e1-47cc2ef06b98`（ZMEDIA bplist 格式）。本轮只做受控副本生成与离线回读，**未改活库、未改正式两本、未改 `mn_build.py` / watcher，UI 验收仍待 Scriber 执行**。

## 1. 根因确认（假设 → 实证）

A/B 生成脚本 `/Users/a997/Documents/学习记录/二组/_work/build_mn_image_test_20261223.py` 只调用了 `new_topic` + `Builder`，**漏调 `attach_pdf`**：结果 `ZBOOK=0`、`ZBOOKCONFIG=0`，`ZTOPIC.ZLOCALBOOKMD5` 仍是模板 row1 的 `ab467f14fcf880c03d7c300fced28050c3940fc0a27b0495b0736b6f9cf85979`。对照能在 MN 正常列出的 `/Users/a997/Documents/学习站同步备份/20261223-1435-native-toc/oral-2F2DKQUQ.marginnotes`，恰有 `ZBOOK` 1 行 + `ZBOOKCONFIG` 1 行，且 `ZLOCALBOOKMD5 = ZBOOK.ZMD5LONG`；口腔活库 `ZBOOK` 有 2 行、`ZBOOKCONFIG` 4 行。

## 2. v2 补齐做法与双变体

按 Builder 正常路径，复制当前 `mn_build.py` 到 `/Users/a997/Documents/学习记录/二组/_work/mn_image_test_20261223_v2/mn_build_copy_20261223.py`（避免与 Scriber 修改冲突），生成脚本为同目录 `build_mn_image_test_v2_20261223.py`，在 `new_topic` + `Builder` 之后补调用 `mod.attach_pdf(conn, tid, pdf_info, None)`。

`attach_pdf`（副本第 309–323 行）先清空 `ZBOOK` / `ZBOOKCONFIG`，写入各 1 行（含 `ZCURRENTTOPICID`、`ZFILE`、`ZMD5`、`ZMD5LONG`、`ZPATH`、`ZTITLE`），并 `update ZTOPIC set ZLOCALBOOKMD5=?, ZTOPICFLAGS=0, ZSYNCMODE=0 where ZTOPICID=?`。

| 变体 | 文件（同目录） | 绑定 PDF | 适用与前提 |
|---|---|---|---|
| 主推（零额外步骤） | `物质卡图片内嵌测试_v2_samplebook.marginnotes` | MN 自带且已在文档库的 `MN4Sample/01_样本文档_为什么看懂了不等于学会.pdf`，`ZMD5LONG=ab467f14…`，`ZPATH=MN4Sample` | 与活库 `ZBOOK Z_PK=17` 行一致；若仍不列出，疑因同 MD5 与模板「引导」及样本文档 topic 20/25 并存被去重 |
| 备选（MD5 唯一） | `物质卡图片内嵌测试_v2_newpdf.marginnotes` + `Bis-GMA-image-embed-test.pdf`（603 B 单页） | `ZMD5LONG=6def7273ae9556b3aba421bdf9f39f0b6def7273ae9556b3aba421bdf9f39f0b` | 不碰任何正式本；**导入前需先在 MN 打开/导入该小 PDF**，否则可能因找不到本地书而不列出 |

## 3. 离线校验判据（16/16 PASS）

证据文件：`/Users/a997/Documents/学习记录/二组/_work/mn_image_test_20261223_v2/offline_readback_v2_evidence_20261223.json`。两变体均通过：

- 结构：`single_topic_correct_title`、`single_note_is_material_card`、`topic_mindlinks_has_note`、`single_ZBOOK_row`、`single_ZBOOKCONFIG_row`、`ZBOOK_ZCURRENTTOPICID_eq_topic`、`ZBOOK_ZMD5LONG_eq_ZLOCALBOOKMD5`、`ZBOOKCONFIG_ZMD5LONG_eq_ZLOCALBOOKMD5`、`ZBOOK_ZMD5_eq_config_ZMD5`、`ZBOOK_ZFILE_exists`、`ZTOPICFLAGS_ZSYNCMODE_zero`、`ZBOOKMD5_nonempty`、`primarykey_Z_MAX_consistent`。
- 媒体：`all_media_tokens_resolve`、`media_list_4_tokens`、`both_images_bytes_verified`；`pragma integrity_check=ok`。
- 卡片内容：1 张 Bis-GMA 卡（893 字、`annotation22`、`ZTYPE=6`、`ZZINDEX=150000`）；`ZMEDIA` 新增结构图 `f1e0ae29f6216f338ce9b701bc3faa1f`（1797 B → bplist 2055 B）与产品图 `576a73ecb80314f121ee2f8932e96c6f`（123698 B → bplist 124006 B），内层字节与源文件及 `ZMD5` 一致。
- 与 A 差异：仅多 `attach_pdf` 带来的 `ZBOOK` / `ZBOOKCONFIG` / `ZLOCALBOOKMD5` / flags 修正（及 samplebook 的 `ZPATH`）；`ZMEDIA_LIST` 与 A 逐字符相同 `87393bd9853ddd50e98a3475dbf97007-991c0a6269404bfb4530cafea25e9bc1-f1e0ae29f6216f338ce9b701bc3faa1f-576a73ecb80314f121ee2f8932e96c6f-`，正文 893 字相同，`ZFORUMOWNER` 同模板继承（与可正常列出的 oral/dental 快照一致）。

## 4. 顺带确认的坑：大 PDF 的 MN 文档 ID

`mn_build_copy_20261223.py` 中 `pdf_meta` 说明：对 >100 MB 的 PDF，MN 生成的 64 位 `ZMD5LONG` **不等于标准文件 MD5×2**（小文件才相等）。`mn_md5long()` 优先读 PDF 同目录侧车 `.<文件名>.md5`（64 位十六进制），缺失时用实测对照表 `_MN_MD5LONG_BY_STD` 按标准 MD5 兜底。两本大 PDF 的实测映射已写在该脚本中。

## 5. 未验证与边界

- 离线 16/16 只证明结构合规，**不能证明 MN UI 会列出并渲染内嵌图**；需 Scriber 导入后观察学习集列表、蓝色 Bis-GMA 节点、卡背两图与放大，并注意 `47015658…` 记录的产品图可能被转存至 `MarginNotes.sqlite.files/<md5>` 的外置现象。
- 若 `v2_samplebook` 仍不列出，直接试 `v2_newpdf`（先导入小 PDF）。
- 测试本清理仍等 Coach 通知；生成中遇到的 `reportlab` 缺失、`Path / str` 类型错误等仅属本轮脚本调试，无长期价值。
