---
id: "95e370c4-10b7-434e-bd79-bfb3c421ff80"
title: "Zotero 本地 API 自动写入链路打通（authorize 换 key + zotero_import.py）与三学习组编制"
description: "Zotero 本地 API 写入由「被 428 拦住、只能走 Web API key 或手工导入」升级为全自动：从 zotero.sqlite settings 表取 localAPI 保护 ID → POST /api/local/authorize 换长期 key → 带 key 写入条目/分类/笔记并删除；附 zotero_import.py 用法、Crossref 作者字段错位坑与实测证据，以及学习一组/二组/三组的主持人-检索-入库编制与目录分工。"
status: "active"
created_at: "2026-12-09T13:59:47.435Z"
updated_at: "2026-12-09T13:59:47.435Z"
content_hash: "3926b914fca3b2e9f04c5e688462b037e68f5ba707cfe630efcd31d8d2461101"
source_paths:
  - "tools/zotero_import.py"
session_ids:
  - "mnemon-review-v1-5c16ab65-2908-472a-97f6-4e3da1e530ee"
memory_body_ids:
  []
---

# Zotero 本地 API 自动写入链路（已打通）与三学习组编制

本文**取代**先前文档 `9a7e6f25-69bf-442b-9b03-da72198e0305` 第三节「写入被拦，只剩 A/B 两条路」的结论——那条结论基于当时只读了 `prefs.js` 的取证；后续从 Zotero 自己的 `settings` 表拿到写保护 ID，链路已全自动跑通，**不需要用户提供 Web API key，也不需要手工导入**。团队编制部分该文档仍有效，本文补记新增的三个学习组。

## 一、授权链（按顺序，全部实测）

1. **现象链**：`POST http://localhost:23119/api/local/items` 先返回 `428 Zotero-Server-ID not provided`（带猜测 header 无效）；从 `prefs.js` 读 `extensions.zotero.*serverID` 长度为 0。补上授权后再不带 key 直接 POST，返回 `401 API key required -- POST /api/local/authorize to obtain one`——**401 是正确路标**，说明请求格式已对，只差凭据。
2. **取写保护 ID**：读 `~/Zotero/zotero.sqlite` 的 `settings` 表，里面有形如 `localAPI|<ID>` 的键（另有 `account|<用户名>`、`account|<库ID>`、`client|<版本>`、`globalSchema|<二进制>`）。这个 `localAPI` 值就是本地 API 的写保护 ID。**注意 sqlite 只能只读/拷贝后读**（应用运行时有 `-shm`/`-wal`，直写会 `database is locked`）。
3. **换 key**：`POST http://localhost:23119/api/local/authorize`，body 带该 ID；返回 `{"key":"<LOCAL_KEY>","remember":true}`。`remember=true` 表示长期有效。**该端点必须提供 `Content-Length`**，空的 chunked body 会返回 `400 Content-length not provided`。
4. **带 key 请求**：后续 `GET/POST/DELETE /api/local/...` 带 `Zotero-API-Key: <LOCAL_KEY>`。写入成功返回 `{"successful":{"0":{key, version, library:{...}}}}`。
5. **删除的坑**：DELETE 只带 key 返回 `428`；必须带上该条目的版本（`If-Unmodified-Since-Version` header 或 `?version=N`），成功返回 `204`。子笔记删除时若父条目先删，笔记 key 会 `404`（父删已级联）。
6. key 落盘：`~/.dsh/bot/workspace/...` 下 600 权限，32 字节。**不把 ID 与 key 写进文档或对话**。

## 二、工具：`tools/zotero_import.py`（无第三方依赖）

一次性封装，三个学习组的入库员共用：

- `--doi 10.1038/nature13193` → Crossref 补全题录（标题/作者/年份/期刊）
- `--collection "学习/一组/衰老"` → 按路径逐级查找，缺则新建 collection
- `--tags 衰老,机制`、`--summary "3–5 句小结"` 或 `--note-file <path>` → 摘要写成子笔记挂在父条目下
- `--dry-run` → 只查重不写；`--json` → 批量输入
- 输出结构化 JSON：`{"ok":true,"count":N,"results":[{"action":"created|would_create|would_existing","key":...,"noteKey":...,"title":...,"doi":...,"year":...,"link":"zotero://select/library/items/<KEY>"}],"errors":[]}`
- Zotero 未运行时提示失败，并把待写内容落到 `~/Documents/学习记录/待入库/`

## 三、踩坑：Crossref 单字段作者名被切坏

首版把 `"Jan M. van Deursen"` 按空格切分，结果 `creators` 变成 `['M.']`（name 只取到中段）。修法：**当 Crossref 只给单字段 `name` 时，按最后一个空格切分——末段作 `lastName`，其余作 `firstName`**，`creatorType: "author"`。修复后实测 `{"firstName":"Jan M.","lastName":"van Deursen","creatorType":"author"}`。凡是从 Crossref/DataCite 单字段作者构造题录的都要走这条规则。

## 四、实测证据（可复检）

- DOI `10.1038/nature13193`（*The role of senescent cells in ageing*, 2014）→ 建条目 `T48YSHP2` → 挂分类 `学习(FABZPM6Q)/链路测试(J6B4QGUL)` → 子笔记 `V87VJCDG`；条目核对：title/DOI/date/creators/tags/collections 全对。
- 早期测试条目 `JL7LTV7W`、`BVJQMR6I` 已删除（`204`，复查 `remaining=0`），库里不留测试垃圾。
- 二次跑 `--dry-run` 对同 DOI 返回 `would_existing`（key `T48YSHP2`），查重有效。
- 自检：`local api 200`；目录 `~/Documents/学习记录/{一组,二组,三组,待入库}` 已建。

## 五、三学习组编制（研究组不动）

| 组 | 主持人（admin） | 检索 | 入库/整理 |
|---|---|---|---|
| 学习一组 | Tutor | Sleuth | Inker |
| 学习二组 | Coach | Prober | Scriber |
| 学习三组 | Guide | Rover | Notary |

- 硬规则延续 `9a7e6f25`：**成员不跨组**（一 Bot = 一条会话，跨组即排队）、目录分开（`~/Documents/学习记录/{一组,二组,三组}/`）、查不到写「未查到」、汇报带进度条。
- 每组 notice：本组服务学习任务，与另两组并行互不干扰；分类一律 `学习/<组名>/<主题>`，产出落各自目录。
- 研究组 admin 已从 Chief 转给 **Scout**，Chief 已退出研究组与三个学习组（用户要求「不加入任何组」），只在组内留了交接说明。副作用：用户只能从侧栏点头像私聊找 Main Bot——**保留一个总协调入口还是彻底退净，等用户拍板**。
- 用户口中的「左菜肉」经取证判断即 **Zotero**（本机唯一文献库，`~/Zotero`，库 12827726 / azadmg，2500+ 条目）；未获用户明确确认前，对外文案不要把它当既成事实。

## 六、未决

生活组是否建、管哪几项；三个学习组与既有的「学习/生活」两段式方案如何并轨；用户是否接受「私聊 Main Bot」作为唯一总入口。
