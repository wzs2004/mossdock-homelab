---
id: "31c6f9e5-ea18-4c0f-b153-b8c1d23fb720"
title: "MarginNote 5 PaintNote 字段结构调研与 v3 构造方案（2026-12-23）"
description: "从 MN5 自带 JS 反混淆、OhMyMN 类型源码与官方示例库/活库双证挖出 PaintNote{paint,size} 与 NSValue bplist 写法，给出 ZNOTES 追加 PaintNote + ZMEDIA 内联 PNG 的 v3 方案及未决风险"
status: "active"
created_at: "2026-12-23T09:24:26.804Z"
updated_at: "2026-12-23T09:24:26.804Z"
content_hash: "26f5f354ceae4ec7748ca31c2905c99812e10a9444744b77270eef9872089679"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-cbda43da-e772-43c0-9b77-0e164d850121"
memory_body_ids:
  []
---

# MarginNote 5 PaintNote 字段结构调研与 v3 构造方案（2026-12-23）

> 性质：只读调研子进程汇报（bounded checkpoint），未改正式库、未点 UI。承接 `3142a2fd-0cb5-4b81-a033-8070e4050369`（v2 UI 不显示、根因指向 `ZNOTES` PaintNote、等待黄金样本），并复用 `472cc0cf-22f7-4612-81e1-47cc2ef06b98`（ZMEDIA bplist 格式）与 `9e140a17-e654-4ee8-a4ad-dad9efbb741e` / `47015658-faf3-465a-bfda-4bfbc7fee1e8`（测试快照与导入实测）。
> 完整报告：`/Users/a997/Documents/学习记录/二组/_work/mn_znotes_paintnote_调研_20261223.md`

## 1. 结论（查到的，非推断）

PaintNote 的字段结构已从 MN5 自带 JS 与 OhMyMN 双向确认：`type:"PaintNote"`、`paint`（图像 hash，排除空 md5 `d41d8cd98f00b204e9800998ecf8427e`）、`size`（`Bo()` 读 width/height）、可选 `drawing`。反混淆后的键名集合为 `paint` / `size` / `drawing` / `paint_`；常量表 `Xo` 定义 `PaintNote:"图片"`。

- 本地 JS：`/Applications/MarginNote 5.app/Contents/Resources/WebViewerKernel/assets/main-DCP4P5Wy.js` 的 `case "PaintNote"` 与另一处渲染逻辑。其 `H(o,t)` 为自定义 base64 + RC4 字符串解密，字符串表 `We()` 457 项、可提取 204 个 salts；按调用点 salt 还原出上述键名（如 325 `SeCp`→`FGeMt`、626 `vE6b`→`paint`、507 `Rbwh`→空 md5 `d41d8cd98f00b204e9800998ecf8427e`、221 `ce)a`→`size`、470 `NhWp`→`drawing`、609 `Wnxo`→`paint_`）。注意自定义 base64 表实测长度 65（含 `[secret]` 占位字符），不能按标准 64 字符表解。
- OhMyMN [类型文档](https://ohmymn.marginnote.cn/en/api/marginnote/mbbooknote.html)与[源码 MbBookNote.ts](https://github.com/ourongxing/ohmymn/blob/main/packages/api/src/low-level/MarginNote/MbBookNote.ts)一致：`PaintComment extends MNPic { type:"PaintNote" }`，`MNPic { paint:string; size:NSValue }`，由 `Database.getMediaByHash(paint)` 取图。
- [MN 中文社区 topic/17233](https://bbs.marginnote.com.cn/t/topic/17233)：手工添加 PNG 走 `comments` 里的 `PaintNote`。
- [MN4 手册 3.2 节](https://manual.marginnote.com.cn/mn4/en/creating-text-boxes-images-photos/)：脑图里拍的照片「每张照片成为一条评论」，图片评论是卡片插图的正统通路。
- [Bridge 添加批注 API](https://dev.marginnote.com.cn/api-reference/卡片与摘录/添加批注.md)仅支持 text/markdown/html/rich，无图片上传接口；[批量获取卡片](https://dev.marginnote.com.cn/api-reference/卡片与摘录/批量获取卡片.md)可作只读核验。

## 2. NSValue CGSize 与 ZNOTES 实物形态（双证）

从 MN5 官方示例库 `/Applications/MarginNote 5.app/Contents/Resources/MN4GuideNew/引导：你的第一个实验(2026-03-10-21-38-26).marginnotes` 与活库 `/Users/a997/Library/Containers/QReader.MarginStudy.easy/Data/Library/Private Documents/MN4NotebookDatabase/0/MarginNotes.sqlite` 双证：
- CGSize bplist 写法为 `{"NS.sizeval":"{W, H}", "$class":NSValue, "NS.special":2}`；CGRect 为 `NS.rectval` + `NS.special:3`。
- 活库 43 条 `ZNOTES` 全为 `NSKeyedArchiver` bplist、顶层 `NSMutableArray[NSMutableDictionary]`；实际类型为 SketchNote 10 / LinkNote 2 / DummyNote 2 / TextNote 1，**无 PaintNote 实物**。
- `ZMEDIA` 实测 63 条（v2 测试本 3 条带 `ZDATA`，活库末尾 3 条 `ZDATA=None`；活库 39 条内联 `ZDATA` 全是 OCR bplist，图片二进制在外部目录）。抽样 `ZMD5` 与 `md5(ZDATA)` 不一致（如 pk169 `03527cf6…` vs `af32af7e…`），说明 `ZMD5` 不是所存 blob 的简单 md5。`ZMEDIA_LIST` 为 `md5-` 串联（如 `03527c…-79546c…-`），与卡片 `ZTYPE=7` / `ZTYPE=256` 行共用。

## 3. v3 构造方案（推断，待黄金样本 1:1 校准）

在 256 根 + TextNote 正文的测试本卡片 `ZNOTES` 数组末尾追加：

`{"type":"PaintNote","paint":"<ZMEDIA.ZMD5>","size":NSValue CGSize{W,H}}`

`ZMEDIA` 保持 v2 的 `ZMD5` + PNG 原字节 `ZDATA`，`ZMEDIA_LIST` 保持 `md5-` 串联。导入后核查：UI 是否显示图片、app 是否重建 `ZMEDIA_LIST`。

## 4. 未决与风险

- 未找到公开网页逐字节描述 PaintNote bplist；结论基于 MN5 自带 JS + 官方示例库 NSValue + OhMyMN 接口，仍需 Scriber 的 MN 原生插画黄金样本做 1:1 校准。
- 未核实内联 PNG 是否足以供 `getMediaByHash` 反查（活库内联 `ZDATA` 全是 OCR bplist，图片在外部目录）；未核实 PaintNote 与 TextNote 共存顺序及 `ZMEDIA_LIST` 由谁重建。
- 截至 2026-12-23 17:23，`_work/` 与 `/tmp/scriber_20261223/v2verify/` 未见黄金样本落盘；UI 通过前不得据此在正式库批量写图。
