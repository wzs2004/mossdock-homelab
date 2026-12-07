# PanSou 盘搜（本机服务 + 115-Desktop 接入）

## 是什么

PanSou 是网盘资源聚合搜索服务（Go）。并发抓 TG 频道 + 插件站点，结果去重后按网盘类型归类。
本项目里它作为 **115-Desktop 客户端的「盘搜接口」后端** 使用。

| 项 | 值 |
|---|---|
| stack | stacks/pansou/compose.yaml |
| 容器 | pansou（ghcr.io/fish2018/pansou-web） |
| 本机地址 | http://127.0.0.1:13390 |
| 公网地址 | https://pansou-7k3m.mossdock.autos/k7m2x9 |
| 数据 | 命名卷 mossdock-pansou_pansou-data（只有缓存/日志，可丢） |

## 依赖：代理

TG 频道搜索要能访问 t.me，容器通过环境变量走宿主 Clash Verge（mixed-port 7897）：

    PANSOU_HTTPS_PROXY=http://host.docker.internal:7897
    PANSOU_HTTP_PROXY=http://host.docker.internal:7897
    PANSOU_PROXY=socks5://host.docker.internal:7897

Clash Verge 不运行 = TG 频道全空（插件源仍可用）。

## 115-Desktop 接入（关键）

客户端「盘搜」不自己抓站，而是调一个 PanSou 兼容 API：<base>/api/search。

路径：盘搜页 → 齿轮 →「盘搜接口」下拉选「自定义」→ 填地址 → 保存设置。

- 本机：http://127.0.0.1:13390
- 异地（学校/公司）：https://pansou-7k3m.mossdock.autos/k7m2x9
  （客户端会自动补 /api/search，所以填到 k7m2x9 为止）

切换后结果页顶部标签栏的网盘类型与数量会立刻变化，可据此确认生效。

## 公网出口与防护

路径：Cloudflare Tunnel → mossdock-accelerator:8083 → host.docker.internal:13390。

- Caddy 只放行 /k7m2x9/* 前缀（handle_path 剥掉前缀再转发），其他路径返回 404
- 密钥在 site.json 的 pansou.path_secret；改完执行
  python3 scripts/render.py 以及
  docker compose -f stacks/edge/compose.yaml up -d --force-recreate accelerator
- 没有 JWT 认证（客户端不支持自定义请求头），安全边界 = 路径密钥 + 域名不被猜到；
  需要更强隔离就改用 Tailscale

## 常用 API

    curl -X POST <base>/api/search -H 'Content-Type: application/json' \
      -d '{"kw":"庆余年","cloud_types":["115","magnet"],"filter":{"exclude":["预告"]}}'
    curl <base>/api/health
    curl -X POST <base>/api/check/links -d '{"items":[{"disk_type":"quark","url":"..."}]}'

主要参数：kw 关键词、cloud_types 网盘类型、filter.include/exclude、src(tg/plugin/all)、
res(merge/results/all)、refresh 绕缓存。

## 自定义磁力引擎（另一套功能，别混淆）

115-Desktop 还有「自定义磁力搜索引擎」：客户端按 XPath 规则直连抓磁力站。
规则文件在 ~/Documents/115-磁力引擎规则/，含 Nyaa / Sukebei / 动漫花园 / U3C3 / TPB
以及指向本机 PanSou 的一条。先把盘搜接口换成自己的 PanSou 更划算，那 5 条属于锦上添花。
