#!/bin/bash
# 在新机器（或本机迁移）拉起全部服务。
# 用法: bash scripts/deploy.sh [--no-build] [--only abs|meta|lr|econ|immich|edge|webdav|transcription|remux|pansou|study-api]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

NO_BUILD=${NO_BUILD:-0}
ONLY=all
while [[ $# -gt 0 ]]; do
  case "$1" in
    --build) shift ;;
    --no-build) NO_BUILD=1; shift ;;
    --only) [[ $# -ge 2 ]] || { echo "--only 需要目标"; exit 2; }; ONLY="$2"; shift 2 ;;
    --only=*) ONLY="${1#*=}"; shift ;;
    -h|--help) sed -n '2,3p' "$0"; exit 0 ;;
    *) echo "未知参数: $1（用法: deploy.sh [--no-build] [--only TARGET]）"; exit 2 ;;
  esac
done

echo "==> 预检"
command -v docker >/dev/null || { echo "缺少 docker"; exit 1; }
docker compose version >/dev/null || { echo "缺少 docker compose"; exit 1; }
NAS_ROOT=$(python3 -c "import json;print(json.load(open('site.json'))['site']['nas_root'])")
[ -d "$NAS_ROOT" ] || { echo "NAS 未挂载: $NAS_ROOT（先挂载再部署）"; exit 1; }

echo "==> 渲染配置"
python3 scripts/render.py

echo "==> 创建网络"
for net in $(python3 -c "import json;n=json.load(open('site.json'))['networks'];print(' '.join(n.values()))"); do
  docker network inspect "$net" >/dev/null 2>&1 || docker network create "$net" >/dev/null
  echo "   $net"
done
docker network inspect mossdock-edge >/dev/null 2>&1 || docker network create mossdock-edge >/dev/null

ensure_env() { [ -f "$1/.env" ] || { cp "$1/.env.example" "$1/.env"; echo "   已生成 $1/.env（请填入密钥）"; }; }
for d in audiobookshelf meta-bridge transcription-manager lr-bridge econaudio immich edge webdav pansou; do ensure_env "stacks/$d"; done

reload_caddy() {
  # 配置文件是挂载进去的，容器不会自动重读；每次部署后显式重载
  for c in mossdock-ipv6-https mossdock-accelerator; do
    docker exec "$c" caddy reload --config /etc/caddy/Caddyfile 2>/dev/null       && echo "   $c 已重载" || echo "   $c 重载跳过"
  done
}

start() {
  local name=$1 extra=${2:-}
  if [[ "$NO_BUILD" == "1" && "$extra" == "--build" ]]; then extra="--no-build"; fi
  echo "==> 启动 $name"
  # shellcheck disable=SC2086
  docker compose -f "stacks/$name/compose.yaml" up -d $extra
}

ensure_relay_deps() {
  # relay 的 node_modules 被 .gitignore；新机恢复时 restore_civilization.sh 会从备份补回，
  # 手工 clone 则在这里首次联网安装（node:24-alpine 已在镜像备份里）。
  local app="$ROOT/stacks/dsbot-relay/app"
  [ -f "$app/package.json" ] || return 0
  [ -d "$app/node_modules" ] && return 0
  echo "==> 安装 relay 依赖（node_modules 缺失，需要网络）"
  docker run --rm -v "$app:/app" -w /app \
    "${DSBOT_RELAY_NODE_IMAGE:-docker.m.daocloud.io/library/node:24-alpine}" \
    npm ci --omit=dev
}

case "${ONLY}" in
  abs) start audiobookshelf ;;
  meta) start meta-bridge "--build" ;;
  transcription) start transcription-manager "--build" ;;
  lr) start lr-bridge "--build" ;;
  econ) start econaudio "--build" ;;
  immich) start immich "--build" ;;
  remux) start remux ;;
  edge) ensure_relay_deps; start edge; reload_caddy ;;
  webdav) start webdav ;;
  pansou) start pansou ;;
  study-api) start study-api ;;
  all)
    start audiobookshelf
    start meta-bridge "--build"
    start transcription-manager "--build"
    start lr-bridge "--build"
    start econaudio "--build"
    start immich "--build"
    start webdav
    start pansou
    start remux
    start study-api
    ensure_relay_deps
    start edge
    reload_caddy
    ;;
  *) echo "未知目标 $ONLY"; exit 1 ;;
esac

echo "==> 巡检"
bash scripts/healthcheck.sh || true
