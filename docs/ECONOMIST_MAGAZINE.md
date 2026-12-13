# 经济学人（The Economist）每周自动下载

> 脚本：`~/Library/Application Support/EconomistMagazine/economist_fetch.py`
> 调度：LaunchAgent `local.economist.magazine.fetch`，每天 **09:15 / 21:15** 各探测一次
> 落盘：`~/Documents/学习记录/三组/经济学人原件/`｜索引：`~/Documents/学习记录/三组/economist_index.md`
> 日志：`~/Library/Application Support/EconomistMagazine/fetch.log`

## 用户要求

- 每周自动拿到**最新一期**；
- **不要压缩文件大小**：原样下载，不转码、不降采样、不改字节；只做完整性校验。

## 完整链路（2026-12-12 实测）

```
freemagazines.top/?s=economist  或  /feed
        │  找到本期期号页（排除 uk-edition，取标准版）
        ▼
https://freemagazines.top/the-economist-<slug>
        │  页面内唯一入口
        ▼
https://easyupload.us/<fileId>/preview
        │  ① GET 预览页，取 <meta name="csrf-token">
        │  ② POST https://easyupload.us/<fileId>/download/create
        │     必带：X-CSRF-TOKEN + Origin: https://easyupload.us + 会话 cookie
        ▼  返回 JSON {"download_link": "https://easyupload.us/download/<idA>/<idB>/<文件名>.pdf"}
curl -L（原样字节，不压缩）
        ▼
PDF → 校验 → 落盘 → 追加索引 → macOS 通知
```

## 实测踩到的 6 个坑

| 坑 | 现象 | 处理 |
|---|---|---|
| 缺 `Origin` 头 | POST 只回 **307 回环**，拿不到 JSON | 必须带 `Origin: https://easyupload.us`；另加 `X-Requested-With` |
| WAF 挑战 | 首次 POST 常 307/200 交替 | 重试 3–5 次、每次退避 3 秒（脚本已内置） |
| `idB` 会轮换 | 旧直链 404 | **不要缓存直链**，每次从期号页重新取；只缓存期号页 URL |
| 不支持 Range | `-r` 无效，`curl -C -` 会拿到残包 | 不用断点续传；中断整包重下 |
| 同日两版 | `the-economist-…` 与 `the-economist-uk-edition-…` | 明确取标准版（排除 `uk-edition`） |
| **源站压缩版** | 个别期只有 ~116 KB/页（如 11/14-20 为 9.6 MB，正常期 700–850 KB/页） | 脚本不压缩任何东西；按 KB/页判定画质，在索引与通知里标 `compressed`，避免误以为是我们压的 |

## 校验标准（`verify_pdf`）

- 头部 `%PDF-`；尾部含 `%%EOF`；
- PyMuPDF 可解析，页数 ≥ 60；
- 大小 > 5 MB；
- 记录 `KB/页`：≥300 KB 记 `full`，否则 `compressed`（源站画质，非本地压缩）。

命名沿用现有风格：`The Economist - 14th-20th November, 2026.pdf`（起始日在前，跨月写两端月份）。

## 用法

```bash
cd ~/"Library/Application Support/EconomistMagazine"
python3 economist_fetch.py --check          # 只探测有没有新期
python3 economist_fetch.py                  # 正常跑（launchd 用这个）
python3 economist_fetch.py --url <期号页>    # 补某一期
tail -f fetch.log
```

## 已知边界

- 站点只保留有限期数，太旧的期号页可能已删；`robots.txt` 禁止 `/download/`，所以脚本**串行、每期一次**，不并发；
- 若源站某期只提供压缩版，脚本无法凭空生成原画质——会在索引里标 `compressed`，需要原画质只能另找来源；
- 图片版 PDF 无文字层（现有三期均如此），Zotero 全文检索会 0 命中，只能按页跳转；需要检索得另做 OCR（产物不得覆盖原件）。
