# DS Bot 自建手机 relay（relay.mossdock.autos）

DS Bot 手机端 `custom-relay` 模式的零知识中继：只转发端到端加密帧，看不到配对码与内容。
源码来自 [Fei-Craft/DS-Bot `link/`](https://github.com/Fei-Craft/DS-Bot/tree/main/link)（Apache-2.0），
`app/` 内为 `link/README.md`、`package*.json`、`tsconfig.json`、`server/`、`src/`，未改代码。

## 架构

```
安卓 DS Bot App ──wss://relay.mossdock.autos/v1/link──> Cloudflare（TLS）
   └─> mossdock-tunnel (cloudflared, mossdock-abs 网络)
        └─> mossdock-relay 容器（node:24-alpine，node server/main.ts，内部 8787）
```

- 入口域名与端口：`site.json` 的 `domains.relay_tunnel`、`ports.relay`；模板见
  `stacks/edge/templates/cloudflared.yml.tmpl`，由 `scripts/render.py` 生成（不手改生成物）。
- relay 不发布端口，只在容器网络 `mossdock-abs` 内可达；`/v1/link` 走 Noise IK 端到端加密。
- 自建模式默认 `DSBOT_LINK_AUTH_MODE=off`，没有额外的 relay token 字段；身份凭据是电脑与
  手机各自的 X25519 identity key + 一次性配对码。`/v1/auth-info` 返回 `{"authMode":"off"}`。
  需要账号鉴权时可设 `required` 并接 DS Bot 云端 JWT（issuer/JWKS），自建场景不适用。
- 设备表持久化在 Docker 卷 `relay-data` 的 `/data/devices.json`。

## 首次安装 / 换机

```bash
bash install/bootstrap.sh                # 装 Node 24 / Docker 等基础依赖
npm ci --prefix stacks/dsbot-relay/app --omit=dev   # 容器只读挂载 app/，依赖需在宿主机装好
python3 scripts/render.py                # 确保 cloudflared 含 relay 入口
docker compose -f stacks/edge/compose.yaml up -d relay
docker compose -f stacks/edge/compose.yaml up -d --force-recreate tunnel
```

## 校验

```bash
curl -sS https://relay.mossdock.autos/healthz        # ok
curl -sS https://relay.mossdock.autos/v1/auth-info   # {"authMode":"off"}
docker logs --tail 5 mossdock-relay                  # DS Bot link Server: ws://0.0.0.0:8787/v1/link
docker ps --filter name=mossdock-relay --format '{{.Names}} {{.Status}}'
```

（`/v1/link` 只接受 WebSocket Upgrade；普通 curl 会得到 404 属正常。）

## 在 DS Bot 里启用（必须由用户在 DS Bot 界面操作）

DS Bot → Settings → Connect → Phone → 连接方式选 `custom-relay` → 服务器地址填
`wss://relay.mossdock.autos/v1/link` → 点 **Show QR code**，安卓 DS Bot App 扫码完成配对。
配对二维码/配对码属于用户安全操作，Bot 不代点、不保存、不写入聊天或日志。

## 踩坑记录

- cloudflared 容器的 compose `dns: [223.5.5.5, 119.29.29.29]` 覆盖了 Docker 内建 DNS，
  `host.docker.internal` 解析失败（502 / lookup no such host）；因此 relay 必须作为同网络容器
  （`mossdock-relay`）而不是宿主机 launchd 服务。
- 曾用 launchd 在 `~/Documents/.../stacks/dsbot-relay/app` 直接跑 node：后台进程读 `~/Documents`
  会被 macOS 隐私保护卡在 `open()`，表现为进程 running 但不监听。容器方案不受此影响。
- `DSBOT_LINK_DATA` 指向的文件必须不存在或为合法 JSON 对象；空文件会让 server 启动即抛
  `SyntaxError: Unexpected end of JSON input`（容器用全新卷自然不存在该文件）。

## 何时不适用

- 需要自定义登录账号体系时：当前仅匿名+端到端加密，若要求账号鉴权需另行接 Auth 服务。
- 未走 TLS 反代直接暴露 `ws://` 时：手机端应始终填 `wss://`。
- 浏览器远程 `/web/` 未启用（未提供 `DSBOT_LINK_WEB_DIR`），只用手机 App。
