---
name: homelab-ops
description: mossdock-homelab 仓库与自托管服务的运维手册：改动前后校验、site.json/render 规则、渲染漂移与单文件 bind 挂载 inode 坑、加容器+Caddy 路由四步、密钥扫描、干净环境验证、guardian 自愈设计、GitHub 推送与 skill 安装。触及 homelab 仓库或边缘栈时先读。
---

# homelab 运维

## 仓库定位（先确认再动手）

- 本地：`~/Documents/Codex/mossdock-homelab`；远端：`github.com/wzs2004/mossdock-homelab`；
  用途是**换电脑一键复现整套环境**。用户说“放到 homelab”= 同时改本地仓库并推到 GitHub。
- 结构约定：根级 `skills/<name>/SKILL.md`、`docs/`、`scripts/`、`stacks/`、`agent/`。
  新增目录前先看 AGENTS.md 与现有结构，不另起一套。

## 铁律

- **绝不提交密钥**：`stacks/*/.env`、`stacks/lr-bridge/config.json`、`stacks/edge/cloudflared/tunnel-credentials.json`、证书、`.env` 里的 token 都在 `.gitignore`。
  push 公开仓库前扫工作区+历史里的密钥（`site.local.json` 被 gitignore，生成物不入库）。
- **改配置先改 `site.json`，再跑 `python3 scripts/render.py`**；不手改生成物（Caddyfile、cloudflared config.yml、extensions/*/config.js）。
- 动数据前先备份（`bash scripts/backup.sh`）。
- NAS 未挂载不要启动任何 stack（`create_host_path: false` 是故意的）。
- 改动后必须跑：`python3 scripts/render.py --check`、`bash scripts/healthcheck.sh`。

## 陷阱（2026-12-17 亲历）

- **render 漂移**：跑 `render.py` 会覆盖手改过的生成物（ipv6 Caddyfile 的 play 端口 11503→11500、cloudflared 的 dav4 域名消失、手改文件被冲掉）。
  改生成物前先备份、跑 `--check` / diff；发现手工漂移就恢复原状，不要硬覆盖。
- **单文件 bind mount 换 inode**：用 Python `write_text` 改 `stacks/edge/Caddyfile` 会换 inode，容器里 `/etc/caddy/Caddyfile` 变 "no such file"。
  要么原地改写保持 inode，要么改完 `docker restart` 容器；挂目录的 ipv6 不受影响。
- 如果 `render.py` 会冲掉手改，先看它是否支持保留/改模板（accelerator + ipv6 两份模板都要改）。

## 加一个新容器 + Caddy 路由（四步，不改 site.json 的做法）

1. 建 `stacks/study-api/`（compose + 代码），`docker compose up -d`（先确认 image 在本地）。
2. 在两份 Caddy 模板（accelerator 与 ipv6）里 `/lr/*` **之前**插入
   `handle_path /{{play_secret}}/lr/study/api/* { reverse_proxy study-api:8000 }`。
3. 已渲染文件同样插入真实 secret 的块；或跑 render 但对照备份确认没有冲掉其它手改。
4. 重启容器让配置生效。**API 块必须在 static 块之前**。
5. 验证：注册/登录/PUT 进度/GET 回读/未登录 401，播放与 dav6 两个域名都 200。

## 自愈系统（guardian.py）

- 场景：Mac + Docker 边缘栈（relay→Caddy→rclone）反复“进程在跑但服务不可用”（relay 事件循环卡死 23 天、Caddy 单文件 bind 挂载掉挂）。
- 12 项检查（含经 relay 带 SNI 的真请求、容器内配置存在性、DNS 漂移、证书天数）、白名单修复动作、flock 单实例、10 分钟冷却、每小时 6 次预算、连续 3 次失败升级人工、依赖归因、就绪等待、修复后全局复检、JSONL 事件流；launchd 每 120 秒。
- 原则：**探测（黑盒端到端断言）→ 归因（依赖失败不误伤下游）→ 修复（白名单+冷却+预算）→ 复检（以修复后结果为准）→ 升级（连续失败停止重试并通知）**。
- 绝不用「容器 running」当健康，绝不无冷却重启（Docker restart 不处理 unhealthy；autoheal 无冷却；watchtower 已归档）。
- launchd 上下文权限与终端不同（网络卷写测会被 EPERM 拒），检查项要按上下文设计。

## 验证与推送

- 对外宣称“一键可用”前，必须在**干净环境**实际跑通（全新 clone + 临时 HOME 跑 bootstrap.sh），不能只在已配置好的本机看。
- GitHub 直连不稳（`HTTP2 framing layer` / `Empty reply`）时：`git -c http.proxy=http://127.0.0.1:7897 push`。
- skills 安装：`install/bootstrap.sh` 会把 `skills/*` 软链到 `~/.agents/skills/<name>`；本机新增后手动
  `ln -s ~/Documents/Codex/mossdock-homelab/skills/<name> ~/.agents/skills/<name>` 即可被 DSH 发现。
- 学习网页等站点的目录数据与部署见 `zotero-book-study`；文献表见 `zotero-literature-matrix`。
