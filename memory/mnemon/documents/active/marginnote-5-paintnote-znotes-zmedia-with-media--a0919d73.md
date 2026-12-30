---
id: "a0919d73-1109-4b03-bd1b-1c3b5dd801de"
title: "MarginNote 5 PaintNote 黄金样本实测：ZNOTES/ZMEDIA 结构与 with_media 安全边界（2026-12-23）"
description: "MN5 原生成功路径取得 PaintNote 黄金样本：验证 ZNOTES/ZMEDIA 字段与哈希关系、失败路径，以及 with_media 默认关闭的待验边界"
status: "active"
created_at: "2026-12-23T09:36:02.341Z"
updated_at: "2026-12-23T09:36:02.341Z"
content_hash: "2ad0919e870b4c505c0eff49b491a32bd2de6b33c21e8f05284940dab3b760e1"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-fceb6c1a-20f8-416e-a771-ad497755d46a"
memory_body_ids:
  []
---

# MarginNote 5 图片评论 PaintNote 黄金样本实测（2026-12-23）

本文记录 MN 原生成功路径得到的黄金样本，为 `31c6f9e5-ea18-4c0f-b153-b8c1d23fb720`（PaintNote 字段调研与 v3 方案）和 `3142a2fd-0cb5-4b81-a033-8070e4050369`（v2 卡背仍无图）补上实测证据。**样本来自测试本 83，未动正式本 80/81；自动写入方案仍待 v3 测试本验证，不能视为已上线。**

## 1. 成功路径与失败路径

- 成功：在 Preview 打开图片并 ⌘C，回到 MN 卡片编辑器，点「…」菜单里的「粘贴」。
- 失败（不要再用）：评论输入框直接 ⌘V；Finder 拖图片文件进编辑器；macOS 照片库选择（TCC 拒绝，toast 报照片添加已取消或失败）。
- 证据目录：`/Users/a997/Documents/学习记录/二组/_work/mn_golden_paintnote_20261223/`。关键文件包括 `golden_ZNOTES_25908.plist`、`golden_ZNOTES_25908_structure.json`、`golden_ZMEDIA_320_ZDATA.plist`、`golden_paint_image_300x300.png`、`golden_meta.json`、`golden_readback.sqlite`；截图 `01_editor_comment_with_image.png`（编辑器见结构图）和 `02_card_back_with_image.png`（卡背见图）。

## 2. ZNOTES 的实际结构

目标卡片 `booknote.Z_PK=25908`，其 `ZNOTES` 从 414 B 变为 632 B，是 NSKeyedArchiver bplist；`$objects[1]` 为 NSMutableArray，`NS.objects` 指向两个 NSMutableDictionary：

1. `{type: 'TextNote', text: '测试评论abc'}`
2. `{type: 'PaintNote', paint: '5cd556e0cbe2cb991d3dc1b34b071a1e', size: NSValue}`，其中 NSValue 为 `{NS.sizeval: '{300, 300}', NS.special: 2, $class: NSValue}`。

所需类为 NSMutableArray/NSArray/NSObject、NSMutableDictionary/NSDictionary/NSObject、NSValue/NSObject。`ZNOTES_TEXT` 仍是「测试评论abc」，正文摘录 `ZHIGHLIGHT_TEXT` 893 字不变；`ZNOTE_DATE` 更新，`Z_OPT` 5→6。

## 3. ZMEDIA 与图片哈希的关系

- 新增 `ZMEDIA.Z_PK=320`，`Z_ENT=9`，`Z_OPT=1`，`ZMD5=5cd556e0cbe2cb991d3dc1b34b071a1e`；`Media` 的 `Z_PRIMARYKEY.Z_MAX` 319→320。
- `ZDATA` 6131 B，是 NSKeyedArchiver 包着 NSMutableData 的 bplist（同现有 `make_media_zdata` 形态）；解出 `NS.data` 5873 B，PNG 魔数正确，300×300 RGBA。
- **`paint` == `ZMEDIA.ZMD5` == md5(ZDATA 内层 `NS.data`)**。注意不是源文件 MD5：原 300×300 P 源 PNG 1797 B，md5 `f1e0ae29f6216f338ce9b701bc3faa1f`；MN 粘贴时重编码成上述 RGBA 5873 B，哈希才变为 `5cd556e0…`。
- `ZMEDIA_LIST` 由空串变为 `5cd556e0cbe2cb991d3dc1b34b071a1e-`；`booknote.Z_OPT` 5→6。其余同步的行计数未变（booknote 25912、media 64、topic 15、book 9）。

## 4. 自动构造的待验边界与止血

- 待验方案见 `31c6f9e5-ea18-4c0f-b153-b8c1d23fb720`：每个图片评论向 ZNOTES 的 NSMutableArray 追加 `{type:'PaintNote', paint:<md5(原始图片字节)>, size:NSValue{'{w, h}', special:2}}`，并写匹配的 ZMEDIA。样本证明现有 MN 写入后的形态；**MN 是否接受直接使用我们自己的原 PNG 字节、不重编码，仍需 v3 测试本回读+UI 验证**。
- 在 v3 通过前，`mn_build.py` 的 `with_media` 默认关：`build()` / `build_from_mn()` 的 `with_media` 默认 False（None 也按 False），CLI 只有显式 `--with-media` 才开，`--no-media` 保留兼容。默认 from-mn 为 1187 notes、ZMEDIA 96、3,940,352 B；显式开图则 ZMEDIA 179、83 行、70 卡带图，离线自洽不等于 UI 可显示。
- 运行副本已同步并重启 watcher（pid 13813），多轮 `changed=False`、err 空；改动提交并推送 `95d107d`，同步更新 `skills/marginnote-sync/SKILL.md` 与 `agent/profile-log.md`。正式 70 张卡尚未写入图片。
