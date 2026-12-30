---
id: "a3f18eb9-49b5-44db-8100-dd65726912c7"
title: "DS Bot 手机自建 Relay 部署与验证（relay.mossdock.autos，2026-12-25）"
description: "DS Bot 手机自建 relay 在 mossdock homelab 的最终架构、部署验证、cloudflared DNS/launchd 隐私/空 devices.json 坑与用户后续步骤。"
status: "active"
created_at: "2026-12-25T04:34:07.461Z"
updated_at: "2026-12-25T04:34:07.461Z"
content_hash: "048fb2b91953128071ce77d05e7b871da84eeab73abf34652dd19366eead2c8d"
source_paths:
  []
session_ids:
  - "mnemon-review-v1-a87f1709-ba2c-48f6-9536-af2c732b35ab"
memory_body_ids:
  []
---

# DS Bot 手机自建 Relay 部署（relay.mossdock.autos）

2026-12-25 完成并验证，homelab 提交 `3f3c681`。这是实际部署记录；部署前的只读盘点和方案论证分别见文档 `a755bb24-d7d1-43b9-9569-8e78cbbd38a3` 与 `514e3e05-ff5e-40a2-bccd-a67a682b6107`，其中“尚未部署”的旧状态已被本次结果取代。

## 已落地架构

- 源码：从 `Fei-Craft/DS-Bot` 的 `link/` vendor 到 `/Users/a997/Documents/Codex/mossdock-homelab/stacks/dsbot-relay/app`，容器运行 `node server/main.ts`（`node:24-alpine`）。
- 容器：`stacks/edge/compose.yaml` 新增 `mossdock-relay`；不发布宿主端口，只加入现有 `mossdock-abs` 网络；数据卷 `relay-data` 挂到 `/data`。服务本地监听 `127.0.0.1:8787`（容器内为 `0.0.0.0:8787`），公网入口只经 Cloudflare Tunnel。
- 路由：`stacks/edge/templates/cloudflared.yml.tmpl` 增加 `relay_tunnel → http://mossdock-relay:8787`，`site.json` 增加 `relay_tunnel` 与 `ports.relay`；Cloudflare DNS 新建 proxied CNAME `relay.mossdock.autos → <tunnel-id>.cfargotunnel.com`。渲染后重启/强制重建 `mossdock-tunnel`。
- 入口：`wss://relay.mossdock.autos/v1/link`；健康检查 `https://relay.mossdock.autos/healthz`。

## 验证判据（已通过）

- `/healthz` → HTTP 200 `ok`；`/v1/auth-info` → `{"authMode":"off"}`。
- 从公网用 WebSocket 客户端连接 `wss://relay.mossdock.autos/v1/link`，握手 OPEN。
- `render.py --check` 全 OK；`healthcheck.sh` 退出码 0；现有 `play`、`books` 仍 200，`dav` 仍 401。

## 鉴权边界

默认自建 link relay 没有 `RELAY_TOKEN` 字段；`authMode=off` 指匿名 WebSocket 连接可进入，不代表内容可互读。官方机制依赖 Noise IK 端到端加密与一次性配对码，relay 只转发密文。账号级 JWT 属 DS Bot 云端场景，本方案不适用；不要把 `authMode=off` 误写成“完全开放的数据中转”。

## 关键踩坑

1. **cloudflared 的 `dns:` 覆盖 Docker DNS**：把 origin 写成 `http://host.docker.internal:8787` 会解析失败并返回 502。relay 必须与 tunnel 位于同一 Docker 网络，origin 用容器服务名 `http://mossdock-relay:8787`。
2. **launchd + `~/Documents` 的隐私保护卡死**：直接由 launchd 运行 Node、源码位于 `~/Documents` 时，进程显示 running，但可能停在首次 `open()`，不监听端口且日志为空。优先用容器；若用 launchd，需换成不受该保护阻断的位置。
3. **`devices.json` 不能是空文件**：0 字节文件触发 `JSON.parse` SyntaxError；合法空状态应为 `{}`，并保证目录可写。
4. **render 前先处理漂移**：本次发现 IPv6 模板 play 端口（11503）与 `dav4` CNAME 有未同步手改；先对齐 `site.json`/模板，再渲染，避免被覆盖。渲染前跑 `render.py --check`。

## 仍需用户完成的部分

管理员权限和账号安全操作不属于自动部署：Remote Login 与 Tailscale 安装需用户授权；DS Bot 的 Phone 页面需用户自行开启 phone access、选 `custom-relay`、填上述 WSS 地址并点击 Show QR code，再由手机扫码。CLI 只负责 relay 服务，不读取或修改 `phone.json`。

## 参考文件

- `/Users/a997/Documents/Codex/mossdock-homelab/stacks/dsbot-relay/README.md`（操作步骤与隐藏配置）
- `/Users/a997/Documents/Codex/mossdock-homelab/site.json`
- `/Users/a997/Documents/Codex/mossdock-homelab/stacks/edge/compose.yaml`
- `/Users/a997/Documents/Codex/mossdock-homelab/stacks/edge/templates/cloudflared.yml.tmpl`
- `/Users/a997/Documents/Codex/mossdock-homelab/scripts/render.py`
