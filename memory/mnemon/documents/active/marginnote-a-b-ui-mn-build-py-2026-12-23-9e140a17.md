---
id: "9e140a17-e654-4ee8-a4ad-dad9efbb741e"
title: "MarginNote 物质卡图片内嵌最小测试快照（A/B 变体）、UI 验收清单与 mn_build.py 改动点（2026-12-23）"
description: "承接 472cc0cf 的 ZMEDIA bplist 调研，产出两套离线全通过的 .marginnotes 测试快照、MN UI 导入验收/回滚清单，以及 mn_build.py 最小补丁点（含 Z_PRIMARYKEY Media Z_MAX 同步关键坑）"
status: "active"
created_at: "2026-12-23T06:53:58.444Z"
updated_at: "2026-12-23T06:53:58.444Z"
content_hash: "59a239257b2a7766e06754ad1a78c0c227a266e1928e5d875e2e9584d8e9325f"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-78a46238-e66f-4618-a6fe-a46125607fb5"
memory_body_ids:
  []
---

# MarginNote 物质卡图片内嵌：最小测试快照与落地交接（2026-12-23）

> 来源性质：一次已完成的研究子进程汇报（bounded checkpoint）。**全程未导入 MN、未点 UI、未改正式库、未改 `mn_build.py`**；离线校验通过，UI 渲染待人工验证。
> 承接文档：`472cc0cf-22f7-4612-81e1-47cc2ef06b98`（ZMEDIA NSKeyedArchiver bplist 格式、占位 token 陷阱、原生目录基线）、`6a1d9158-3342-47a6-b298-3779d5c7b1cd`（83 卡上线与 Zotero/WebDAV 运维，记「图片未嵌入 MN」）。

## 1. 产物与生成方式

生成脚本 `/Users/a997/Documents/学习记录/二组/_work/build_mn_image_test_20261223.py`，复用 `~/Library/Application Support/study-sync/scripts/mn_build.py` 的 `new_topic` / `Builder` / `material_title` / `material_body`；输出目录受控、拒写活库。

目录 `/Users/a997/Documents/学习记录/二组/_work/mn_image_test_20261223/`：

| 文件 | 大小 | 说明 |
|---|---|---|
| `物质卡图片内嵌测试.marginnotes` | 2,506,752 B | A 主快照，`ZDATA` 为 `{'NS.data': raw, '$class': NSMutableData}` 的 NSKeyedArchiver bplist（同活库真实 PNG 行 pk169/181/232/243/251） |
| `物质卡图片内嵌测试_备选rawbytes.marginnotes` | 2,506,752 B | B 备选，`ZDATA` 直接 bytes（同模板 22 个 PNG 行） |
| `offline_readback_evidence_20261223.json` | 6,056 B | 两变体各 8 项检查全通过 |
| `ui_check_and_patch_notes_20261223.md` | — | 完整 UI 清单与改动点（11 条本地链接均已验证不断链） |

## 2. 两变体共同的离线事实

- `integrity_check=ok`、15 表齐全、`Z_METADATA` 原样保留、`journal_mode` 已置 `DELETE` 并清除 `-wal/-shm` 侧车；`ZTOPIC` 标题「物质卡图片内嵌测试」。
- `ZBOOKNOTE` 仅 1 行：Bis-GMA（`双酚A二甲基丙烯酸缩水甘油酯（Bis-GMA）`），`ZTYPE=6`、`ZZINDEX=150000`、`ZSTARTPAGE=111`、`ZHIGHLIGHT_STYLE='mbooks-annotation22'`、`ZBOOKMD5` 非空、正文 893 字，与活库物质卡 pk22182 对齐。
- 新增 `ZMEDIA` 两行（`Z_ENT=9, Z_OPT=1, ZTHUMBNAIL=NULL`）：
  - `pk=97` structure，`md5=f1e0ae29f6216f338ce9b701bc3faa1f`，源文件 `assets/materials/bis-gma.png` 1797 B（A zdata 2055 B / B 1951 B）
  - `pk=98` product，`md5=576a73ecb80314f121ee2f8932e96c6f`，源文件 `assets/materials/product_composite.jpg` 123698 B（A zdata 124006 B / B 123880 B）
  - 内层字节与源文件逐字节一致且 `md5(inner)==ZMD5`。
- `ZBOOKNOTE.ZMEDIA_LIST = 87393bd9853ddd50e98a3475dbf97007-991c0a6269404bfb4530cafea25e9bc1-f1e0ae29f6216f338ce9b701bc3faa1f-576a73ecb80314f121ee2f8932e96c6f-`，4 个 token 全命中 `ZMEDIA`；前两个是 `472cc0cf` 记录的全库通用占位 token（矩形 JSON 与 1×1 PNG），非卡片配图。
- `Z_PRIMARYKEY.Z_MAX`：BookNote=1 / Topic=1 / Media=98；`media_rows=98`。

### 生成中已修的三个坑

1. 物质卡 JSON 读入后是字符串，需 `json.loads` 才能按 `name_zh`/`abbrev` 匹配卡片（否则 `'str' object has no attribute 'get'`）。
2. 初版 `ZTYPE=256` 且 `ZBOOKMD5` 为空导致 `single_note_is_material_card` / `ZBOOKMD5_nonempty` 失败；按活库物质卡改为 `ZTYPE=6` 并补 `ZBOOKMD5` 后全绿。
3. SQLite WAL 模式留下 `-shm/-wal`，需 `PRAGMA journal_mode=DELETE` 后再交付，避免导入时侧车干扰。

## 3. UI 验收清单（待人工执行）

活库路径：`~/Library/Containers/QReader.MarginStudy.easy/Data/Library/Private Documents/MN4NotebookDatabase/0/MarginNotes.sqlite*`（注意不是 `MN4NotebookData`，后者不存在）。

1. 退出 MN，备份上述 `MarginNotes.sqlite*`。
2. 导入 A 主快照；若报错改试 B 备选。
3. 主脑图查看蓝色 Bis-GMA 节点；卡背确认结构图与产品图**内嵌显示而非链接**。
4. 完全退出并重启 MN 后再观察一次。
5. 通过判据：节点 + 两图可见、可放大、重启仍在、893 字正文完整。
6. 失败回滚：备份覆盖活库，并转方案 C 或调整 `ZMEDIA_LIST` token 顺序。

## 4. `mn_build.py` 最小改动点（仅建议，未改文件）

文件：`/Users/a997/Library/Application Support/study-sync/scripts/mn_build.py`

- L356–363 `Builder.__init__`：增 `self.media_ent`、`self.media_pk`（从 `ZMEDIA` 读）。
- L397–415 间新增 `ensure_media(conn, path)`：md5 去重 + 构造 NSMutableData bplist 插入 `ZMEDIA`。
- L368–397 `Builder.add`：增 `media_hashes=()`，在 `STRUCT_KEYS` 继承后追加到 `ZMEDIA_LIST` 末尾。
- L618–627 物质卡循环按 `mc['images']` 解析真实文件并传 `media_hashes`（30 张无图的自然无图）；L734–737 `build_from_mn` 同处理。
- **最关键** L637–639 与 L777–778：补 `Z_PRIMARYKEY` 中 Media 的 `Z_MAX` 同步。当前只同步 BookNote/Topic，导入器会按旧上限 96 截断新增图片行。

## 5. 未证 / 风险

MN UI 是否仅凭 `ZMEDIA_LIST` + `ZMEDIA` 渲染内嵌图、或还需其他字段，官方插件开发指南与源码均未找到证据；这正是 A/B 两变体供 UI 对照的原因。UI 未点验前不要批量重建正式库。
