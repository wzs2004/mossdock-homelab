# 密钥清单

仓库里**不包含**任何密钥。下面这些需要在新机器上重新填/重新生成：

| 变量 | 位置 | 获取方式 |
|---|---|---|
| `ABS_API_TOKEN` | `stacks/meta-bridge/.env`、`stacks/lr-bridge/.env` | Audiobookshelf → 设置 → 用户 → API Token |
| `META_TOKEN` | `stacks/meta-bridge/.env` | 自己生成：`openssl rand -hex 32`，同时填到匹配扩展选项 |
| `LR_BRIDGE_KEY` | `stacks/lr-bridge/.env` | `openssl rand -hex 24`，同时填到 LR 扩展选项 |
| `DB_PASSWORD` | `stacks/immich/.env` | `openssl rand -hex 16`（恢复旧库时必须与备份一致） |
| Cloudflare tunnel 凭证 | `stacks/edge/cloudflared/tunnel-credentials.json` | Cloudflare Zero Trust → Tunnels → 下载 JSON |
| Cloudflare DNS token | `stacks/edge/ipv6/dns-auth.json` | Cloudflare API Token（Zone.DNS Edit） |
| TLS 证书 | `site.json.certificate.dir` | acme.sh / 证书服务商 |
| WebDAV htpasswd | `stacks/webdav/.env` 的 `WEBDAV_HTPASSWD` | `rclone` 文档 / `htpasswd` |
| `play.path_secret` | `site.local.json` | `openssl rand -hex 8`；115 播放/学习库/秒转路由的路径密钥 |

## 本机配置覆盖：`site.local.json`

`site.json` 只放可公开的配置；密钥写进 **`site.local.json`**（已在 `.gitignore`，示例见
`site.local.example.json`）。`scripts/render.py` 会把两者深合并后再生成配置。
新机器上先复制示例并填值：`cp site.local.example.json site.local.json`。

> 生成的 `stacks/edge/Caddyfile` 与 `stacks/edge/ipv6/Caddyfile` 会把 `play_secret` 写进路由，
> 所以它们不再纳入版本管理；部署前务必跑一次 `python3 scripts/render.py`。

## 泄漏处理

一旦发现 `.env` 或 token 进了 git：

1. 立刻轮换（ABS token、META_TOKEN、LR key、DB 密码）
2. 从 git 历史清除：`git filter-repo --path stacks/... --invert-paths`
3. 重新生成 tunnel 凭证

## The Economist 下载服务（stacks/econaudio）

| 变量 | 位置 | 说明 |
|---|---|---|
| `ECON_TOKEN` | `stacks/econaudio/.env` | 扩展调用下载服务的密钥（`X-Econ-Token`）。生成：`openssl rand -hex 24`，同一个值填进扩展选项「下载服务密钥」 |
| `ABS_API_TOKEN` | `stacks/econaudio/.env` | 下载完成后触发 Audiobookshelf 扫描用；render 会从 `stacks/lr-bridge/.env` 复制 |
