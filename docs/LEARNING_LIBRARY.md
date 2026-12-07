# 学习库（asbplayer + Anki 生词本）

把 115 网盘里的影片变成「点开就能查词、挖句、导出 Anki」的语言学习材料。

## 组成

| 部件 | 位置 | 作用 |
|---|---|---|
| 学习库页面 | `<NAS>/WebDAV/lr/index.html`（由 edge 以 `/srv/lr` 挂载并静态发布） | 搜索、分类、一键送 asbplayer、下载 Anki 牌组 |
| 页面生成器 | `scripts/lr_index.py` | 每次 strm 同步后自动重建 |
| 秒转服务 | `stacks/remux/` | MKV → 浏览器可播的 fMP4，并搬运内嵌文本字幕 |
| 牌组模板 | `scripts/make_anki_deck.py` → `lr/asbplayer.apkg` | asbplayer 字段一一对应的 Anki 笔记类型 |

## 地址

```
学习库   https://<play.public_host>/<play_secret>/lr/index.html   （与播放链接同一把 secret，无需登录）

页面是「分类 → 作品 → 季 → 集」的文件夹式浏览，也支持 URL 锚点直达，例如：

```
#cat=电视剧
#cat=电视剧&work=俗女养成记 (2019)&season=2
#q=破产姐妹          （搜索模式）
```

（中文参数会自动百分号编码，直接复制地址栏即可分享/收藏。）
秒转准备 https://<play.public_host>/<play_secret>/remux/open?u=<播放地址>    （转封装页，完成后自动进 asbplayer）
秒转文件 https://<play.public_host>/<play_secret>/remux/file?u=<播放地址>    （缓存好的 MP4，支持 Range）
秒转预览 https://<play.public_host>/<play_secret>/remux/stream?u=<播放地址>  （边转边播，时长未知，仅供预览）
字幕     https://<play.public_host>/<play_secret>/remux/subs?u=<播放地址>&i=<序号>
流信息   https://<play.public_host>/<play_secret>/remux/info?u=<播放地址>
asbplayer https://app.asbplayer.dev/?video=<视频地址>
```

其中 `播放地址` 就是 strm 文件里那一行（`https://<host>/<secret>/d/<pickcode>/<name>`）。

## 部署

```bash
# 1) 起秒转服务（复用 local/abs-lr-bridge:1，自带 ffmpeg/ffprobe/python3）
docker compose -f stacks/remux/compose.yaml up -d

# 2) 边缘网关加路由（模板里已含，渲染后重载即可）
python3 scripts/render.py
docker exec mossdock-ipv6-https caddy reload --config /etc/caddy/Caddyfile
docker exec mossdock-accelerator  caddy reload --config /etc/caddy/Caddyfile

# 3) 生成页面与牌组
python3 scripts/lr_index.py
python3 scripts/make_anki_deck.py   # 需要 pip3 install genanki
```

`bash scripts/deploy.sh` 或 `deploy.sh --only remux` 也会带上这个服务。

## 秒转是怎么工作的

1. `ffprobe` 读流信息；
2. 视频直拷；音轨默认带 2 条（英语优先、其次国语），一律转 AAC 160k 立体声（TrueHD/DTS/AC3 在 fMP4 里都不可靠）；
3. 内嵌**文本**字幕（srt/ass/ssa/mov_text/webvtt）按**绝对流号**映射后转成 `mov_text` 一起封装，asbplayer 能自动识别（PGS 等图形字幕会被跳过）；
4. **一次性转封装成完整 MP4**（`+faststart`，moov 在前）写到 `/Volumes/NAS/Apps/remux-cache`，之后按 HTTP Range 提供；
   之所以不边转边播：asbplayer 要等 `canplaythrough`，无长度/时长的流会一直卡在 "still loading"。
   缓存默认上限 80GB（`CACHE_MAX_GB`），超出按最久未用淘汰。

限制：
- PGS（蓝光图形字幕）无法装进 MP4，也不会被搬运；需要时用 `/subs` 接口导出（仅文本轨）。
- HEVC(H.265) 影片在部分 Windows 浏览器没有解码器，会黑屏/报错；macOS、iOS、Android 一般正常。
- 单条流不支持任意位置拖动后瞬时跳转，远距离拖动会重新起流。

## Anki 侧配置（每台电脑一次）

1. 打开学习库页面 → 下载 `asbplayer.apkg` → Anki「文件 → 导入」；
2. Anki「工具 → 插件 → 获取插件」，代码 `2055492159`（AnkiConnect），重启 Anki；
3. asbplayer → 设置 → Anki：
   - AnkiConnect URL `http://127.0.0.1:8765`
   - Deck `asbplayer 生词本`，Note type `asbplayer`
   - 字段映射：`Word / Sentence / Sentence Audio / Sentence Image / Definition / Source / Url / Track`
4. 挖词快捷键默认 `Ctrl+Shift+A`（mac 为 `Cmd+Shift+A`）。

asbplayer 支持「设置 → 导出设置 / 导入设置」，配好一台后导出 JSON，另一台直接导入即可。

## 在新电脑上复现

```bash
git clone <repo> && cd mossdock-homelab
bash scripts/deploy.sh --only remux
python3 scripts/render.py && bash scripts/deploy.sh --only edge   # 重渲染并重启边缘网关
python3 scripts/lr_index.py && python3 scripts/make_anki_deck.py
```

然后在那台电脑上按上一节的 Anki 三步配置即可（Anki 与 AnkiConnect 必须装在使用浏览器的那台机器上，
因为 asbplayer 是通过 `127.0.0.1:8765` 直接和本机 Anki 通信的）。

## 排错

| 现象 | 原因 | 处理 |
|---|---|---|
| 秒转 500 | 容器访问不了公网域名 | 服务内部会把 dav/play 域名改写为 `mossdock-accelerator:8084`，确认该容器与 remux 同在 `mossdock-edge` 网络 |
| 秒转 0 字节 / Cannot write moov atom | 音轨编码 fMP4 不收（AC3/TrueHD/DTS） | 现已统一转 AAC；出现新编码就补进 `app.py` |
| 画面黑屏有声 | HEVC 浏览器不支持 | 换 macOS/移动端，或后续加转码服务 |
| 字幕没出现 | 该片只有 PGS 图形字幕 | 用 `/subs` 不行，需 OCR（未实现） |
| Anki 不响应 | Anki 没开 / 插件没装 | 保持 Anki 运行，`curl -s localhost:8765 -d '{"action":"version","version":6}'` 验证 |
