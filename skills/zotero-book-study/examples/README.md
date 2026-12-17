# 样例目录

本目录放「一次真实交付的快照」，用来对齐字段和语体（照 `zotero-literature-matrix/examples/` 的惯例）。

## 当前状态

《口腔修复学 第3版》的真实 `toc.json` 由 Scriber 从 OCR 后的 PDF 目录页提取，落地后会补进本目录。本 skill 编写时该提取仍在进行中，**此处没有真实快照，不要用想象的数据占位**。

## 最小合法结构（仅示意，非真实数据）

```json
{
  "book": "示例书名",
  "edition": "版本 · 主编 · 出版社 年份",
  "stats": {"nodes": 0, "max_depth": 0},
  "chapters": [],
  "notes": ""
}
```

真实交付时保留：`stats.per_level`、每节点的 `level` / `page` / `children`，以及 `notes` 里列出的 OCR 存疑项。
