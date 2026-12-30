#!/bin/bash
# deploy_new_mac.sh — 新 Mac「拿到电脑 → clone 仓库 → 运行本脚本」一步恢复自托管系统。
#
# 六个阶段（全部从 GitHub + NAS 文明备份，不需要旧机在线）：
#   0. 检查用户名/架构/命令行工具/备份/磁盘空间
#   1. 安装 App（官方直链优先，失败用备份里的 App）
#   2. 恢复文明备份里的数据 / 配置 / AI 历史 / 密钥到 HOME 与仓库，并（sudo）恢复系统级自装件
#   3. 运行 bootstrap.sh 安装规则、画像、skills 软链并渲染配置
#   4. 启动 Docker，加载备份镜像并恢复备份中的全部数据卷
#   5. 运行 deploy.sh（NO_BUILD=1），再巡检全部服务
#
# 用法:
#   bash install/deploy_new_mac.sh --dry-run        # 默认；只打印计划后退出，不写文件
#   bash install/deploy_new_mac.sh --apply          # 真正部署（硬前置检查在这一步执行）
#   bash install/deploy_new_mac.sh --apply --backup /Volumes/NAS/Backups/civilization-YYYYMMDD-HHMMSS
#   可选: --source auto|online|backup  --proxy http://127.0.0.1:7897
#         --skip-apps --skip-data --skip-system --skip-docker --skip-start
#         --no-force-volumes  --force-apps  --min-free-gb N  --skip-free-check  --user a997
#
# 前置（见 AI_START_HERE.md）：macOS 用户名必须仍是 a997；Apple 芯片；
#   Xcode 命令行工具（xcode-select -p）；NAS 已挂载在 /Volumes/NAS 且文明备份其中有
#   home/、Library/、Applications/、docker-images/、docker-volumes/、system/。
# 重复执行：已安装的 App 不重装；数据只覆盖备份里有的；Docker 卷若已存在且挂着容器会拒绝删除
#   （成功恢复过卷后再次整跑会停在 4/6；用 --skip-apps --skip-data --skip-docker 只重做后续步骤）。
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

APPLY=0
BACKUP=""
SOURCE="auto"
PROXY="${MOSS_DOCK_PROXY:-}"
EXPECTED_USER="${MOSS_DOCK_USER:-a997}"
MIN_FREE_GB="${MOSS_DOCK_MIN_FREE_GB:-70}"
SKIP_APPS=0 SKIP_DATA=0 SKIP_DOCKER=0 SKIP_START=0
SKIP_SYSTEM=0
FORCE_APPS=0 FORCE_VOLUMES=1 SKIP_FREE_CHECK=0

usage() { sed -n '2,23p' "$0" | sed 's/^# \{0,1\}//'; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) APPLY=1; shift ;;
    --dry-run) APPLY=0; shift ;;
    --backup) [[ $# -ge 2 ]] || { echo "--backup 需要目录" >&2; exit 2; }; BACKUP="$2"; shift 2 ;;
    --backup=*) BACKUP="${1#*=}"; shift ;;
    --source) [[ $# -ge 2 ]] || { echo "--source 需要 auto|online|backup" >&2; exit 2; }; SOURCE="$2"; shift 2 ;;
    --source=*) SOURCE="${1#*=}"; shift ;;
    --proxy) [[ $# -ge 2 ]] || { echo "--proxy 需要 URL" >&2; exit 2; }; PROXY="$2"; shift 2 ;;
    --proxy=*) PROXY="${1#*=}"; shift ;;
    --user) [[ $# -ge 2 ]] || { echo "--user 需要 macOS 用户名" >&2; exit 2; }; EXPECTED_USER="$2"; shift 2 ;;
    --user=*) EXPECTED_USER="${1#*=}"; shift ;;
    --min-free-gb) [[ $# -ge 2 ]] || { echo "--min-free-gb 需要数字" >&2; exit 2; }; MIN_FREE_GB="$2"; shift 2 ;;
    --min-free-gb=*) MIN_FREE_GB="${1#*=}"; shift ;;
    --skip-apps) SKIP_APPS=1; shift ;;
    --skip-data) SKIP_DATA=1; shift ;;
    --skip-system) SKIP_SYSTEM=1; shift ;;
    --skip-docker) SKIP_DOCKER=1; shift ;;
    --skip-start) SKIP_START=1; shift ;;
    --force-apps) FORCE_APPS=1; shift ;;
    --no-force-volumes) FORCE_VOLUMES=0; shift ;;
    --skip-free-check) SKIP_FREE_CHECK=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "deploy_new_mac.sh: 未知参数 $1" >&2; usage >&2; exit 2 ;;
  esac
done
case "$SOURCE" in auto|online|backup) ;; *) echo "--source 只能是 auto|online|backup" >&2; exit 2;; esac
[[ "$MIN_FREE_GB" =~ ^[0-9]+$ ]] || { echo "--min-free-gb 必须是整数" >&2; exit 2; }

say() { printf '\n===== %s =====\n' "$*"; }
warn() { printf 'WARN: %s\n' "$*" >&2; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
redact_url() { printf '%s' "$1" | sed -E 's#(https?://)[^/@]+@#\1***@#'; }

# ---------- 定位备份与目标 App 目录 ----------
if [[ -z "$BACKUP" ]]; then
  BACKUP="$(ls -dt /Volumes/NAS/Backups/civilization-* 2>/dev/null | head -1 || true)"
fi
[[ -n "$BACKUP" && -d "$BACKUP/home" ]] || die "找不到文明备份：请把 NAS 挂到 /Volumes/NAS 或用 --backup 指定（例：/Volumes/NAS/Backups/civilization-20261223-214731）"
[[ -d "$BACKUP/docker-volumes" ]] || warn "备份里没有 docker-volumes/：Docker 卷恢复会失败"
if [[ -n "${APP_DEST:-}" ]]; then APP_DIR="$APP_DEST"; elif [[ -w /Applications ]]; then APP_DIR="/Applications"; else APP_DIR="$HOME/Applications"; fi
CURRENT_USER="$(id -un)"
DOCKER_APP="$APP_DIR/Docker.app"

# ---------- 计划（dry-run 与 apply 都先打印） ----------
echo "== 新 Mac 部署计划 =="
echo "repo   : $ROOT"
echo "backup : $BACKUP"
echo "user   : $CURRENT_USER (期望 $EXPECTED_USER)    arch: $(uname -m)    apps -> $APP_DIR"
echo "source : $SOURCE    Docker 卷 force=$FORCE_VOLUMES"
echo "step 1 : 安装 App（skip=$SKIP_APPS）"
echo "step 2 : 恢复文明备份数据、配置、密钥 + 系统级自装件（sudo，skip=$SKIP_SYSTEM）"
echo "step 3 : bootstrap.sh（render / agent 配置 / skills 软链）"
echo "step 4 : 启动 Docker，加载镜像并恢复备份中的全部数据卷（skip=$SKIP_DOCKER, force=$FORCE_VOLUMES）"
echo "step 5 : 启动服务 NO_BUILD=1 deploy.sh（skip=$SKIP_START）"
echo "step 6 : 巡检 healthcheck.sh"

if [[ $APPLY -eq 0 ]]; then
  echo
  echo "dry-run：没有改动任何文件。检查通过后在实际的新 Mac 上运行："
  echo "  bash install/deploy_new_mac.sh --apply"
  echo "提示：真正写入前还会校验用户名/芯片/剩余空间；下载安装 App 与恢复 30+ GB 数据需要 15–40 分钟。"
  exit 0
fi

# ---------- 前置检查（只在 --apply 时硬性拦截） ----------
say "0/6 前置检查"
[[ "$CURRENT_USER" == "$EXPECTED_USER" ]] || die "当前 macOS 用户是 $CURRENT_USER，但备份与仓库的绝对路径都是 /Users/$EXPECTED_USER。请新建名为 $EXPECTED_USER 的账户后重跑（不要用别的用户名硬跑）。"
if [[ "$(uname -m)" != "arm64" ]]; then
  if [[ "$(uname -m)" == "x86_64" && "$(sysctl -in sysctl.proc_translated 2>/dev/null || true)" == "1" ]]; then
    die "当前终端在 Rosetta (x86_64) 下运行；请改用「终端」原生 arm64 窗口重跑。"
  fi
  die "备份的 App 与镜像为 Apple 芯片 (arm64)，本机是 $(uname -m)。请用 Apple 芯片 Mac。"
fi
if ! xcode-select -p >/dev/null 2>&1; then
  die "缺少 Apple 命令行工具（git / python3）。请先在终端运行 xcode-select --install，等它装完再重跑本脚本。"
fi
command -v git >/dev/null && command -v python3 >/dev/null || die "缺少 git 或 python3；请运行 xcode-select --install 后重试。"
[[ -d "$BACKUP/Library" ]] || die "备份不完整：缺少 $BACKUP/Library"
[[ -d "$BACKUP/Applications" ]] || warn "备份里没有 Applications/：仅能在线安装 apps.tsv 中 online 的 App"
[[ -d "$BACKUP/system" ]] || warn "备份里没有 system/：LaunchDaemons（Docker 除外）/自装 CLI 无法自动恢复；请用较新的完整备份"

if [[ $SKIP_FREE_CHECK -eq 0 ]]; then
  FREE_KB="$(df -Pk "$HOME" | awk 'NR==2 {print $4}')"
  FREE_GB=$(( FREE_KB / 1024 / 1024 ))
  echo "磁盘可用约 ${FREE_GB} GiB（要求 ≥ ${MIN_FREE_GB} GiB；恢复数据约 60–75 GB，建议 70–90 GiB）"
  [[ "$FREE_GB" -ge "$MIN_FREE_GB" ]] || die "可用空间 ${FREE_GB} GiB < ${MIN_FREE_GB} GiB。先清理，或确认新盘够大后重跑；不建议强行跳过。"
fi
if [[ ! -w "$APP_DIR" ]]; then
  die "App 目录 $APP_DIR 不可写；请用管理员账户或先创建 $HOME/Applications。"
fi
mkdir -p "$HOME/Library/Logs"
LOG="$HOME/Library/Logs/mossdock-deploy-$(date +%Y%m%d-%H%M%S).log"
( umask 077; : >> "$LOG" )
exec > >(tee -a "$LOG") 2>&1
trap 'rc=$?; [[ $rc -ne 0 ]] && echo "ERROR: 部署中止（exit $rc），日志: $LOG"; exit $rc' ERR
[[ -n "$PROXY" ]] && echo "使用代理: $(redact_url "$PROXY")"

FAILED=0
SOFT_WARN=0
export APP_DEST="$APP_DIR"
export PATH="$HOME/.local/bin:$HOME/.docker/bin:$DOCKER_APP/Contents/Resources/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"

# ---------- 1. 安装 App ----------
say "1/6 安装 App"
if [[ $SKIP_APPS -eq 1 ]]; then
  echo "跳过（--skip-apps）"
else
  APP_ARGS=(--apply --backup "$BACKUP" --source "$SOURCE" --dest "$APP_DIR")
  [[ $FORCE_APPS -eq 1 ]] && APP_ARGS+=(--force)
  [[ -n "$PROXY" ]] && APP_ARGS+=(--proxy "$PROXY")
  if bash install/install_apps.sh "${APP_ARGS[@]}"; then
    echo "App 安装步骤完成"
  else
    rc=$?
    echo "WARN: install_apps.sh 退出码 $rc（部分 App 可能没装上；继续判断核心软件）"
    SOFT_WARN=1
  fi
  CORE_MISSING=()
  for app in "Docker.app" "Clash Verge.app" "Zotero.app" "MarginNote 5.app" "Google Chrome.app" "ChatGPT.app"; do
    if [[ ! -d "$APP_DIR/$app" ]]; then CORE_MISSING+=("$app"); fi
  done
  if [[ ${#CORE_MISSING[@]} -gt 0 ]]; then
    printf '核心 App 缺失: %s\n' "${CORE_MISSING[*]}"
    echo "可重跑（或 --force-apps --source backup 用 NAS 备份重装）。核心软件不齐，中止。"
    exit 1
  fi
fi

# ---------- 2. 恢复数据/配置/密钥 ----------
say "2/6 恢复文明备份数据（HOME + Library 白名单 + 仓库密钥）"
if [[ $SKIP_DATA -eq 1 ]]; then
  echo "跳过（--skip-data）"
else
  bash install/restore_civilization.sh --apply --backup "$BACKUP"
  if [[ -d "$BACKUP/system" ]]; then
    if [[ $SKIP_SYSTEM -eq 1 ]]; then
      echo "跳过系统级恢复（--skip-system）"
    elif [[ -t 0 ]]; then
      echo "恢复系统级自装件（LaunchDaemons / LaunchAgents / PrivilegedHelperTools / usr/local / macFUSE / Tailscale）需要管理员密码："
      if ! sudo bash install/restore_system.sh --apply --backup "$BACKUP"; then
        echo "WARN: 系统级恢复未完成；稍后可运行 sudo bash install/restore_system.sh --apply --backup \"$BACKUP\""
        SOFT_WARN=1
      fi
    else
      echo "WARN: 非交互环境无法请求管理员密码，跳过系统级恢复。请手动运行：sudo bash install/restore_system.sh --apply --backup \"$BACKUP\""
      SOFT_WARN=1
    fi
  fi
fi

# ---------- 3. bootstrap（密钥到位后 render + 安装 agent 配置） ----------
say "3/6 bootstrap.sh（site.local.json / render / agent 配置）"
bash install/bootstrap.sh

# ---------- 4. Docker 镜像 + 卷 ----------
say "4/6 启动 Docker，加载镜像与备份中的全部数据卷"
if [[ $SKIP_DOCKER -eq 1 ]]; then
  echo "跳过（--skip-docker）"
else
  if ! command -v docker >/dev/null 2>&1; then
    die "找不到 docker 命令：确认 $DOCKER_APP 已安装，或手动打开一次 Docker.app。"
  fi
  if ! docker info >/dev/null 2>&1; then
    echo "启动 Docker Desktop（首次启动/建 VM 可能要 1–3 分钟）..."
    open -g -a "$DOCKER_APP" || open -g -a Docker || true
    for i in $(seq 1 90); do
      if docker info >/dev/null 2>&1; then break; fi
      [[ $((i % 6)) -eq 0 ]] && echo "  等待 Docker daemon... ${i}s"
      sleep 1
    done
  fi
  if ! docker info >/dev/null 2>&1; then
    echo "Docker daemon 尚未就绪。请手动打开 Docker.app（首次可能弹出服务条款/许可，点接受并登录/继续），等鲸鱼图标稳定后重跑本脚本（已完成的前几步可安全重跑：已装的 App 会跳过）。"
    exit 1
  fi
  echo "Docker 已就绪: $(docker version --format '{{.Server.Version}}' 2>/dev/null || echo unknown)"

  IMG_TAR="$BACKUP/docker-images/mossdock-images.tar"
  IMG_LIST="$BACKUP/docker-images/IMAGES.txt"
  if [[ -f "$IMG_TAR" ]]; then
    echo "docker load -i $IMG_TAR"
    docker load -i "$IMG_TAR"
    if [[ -f "$IMG_LIST" ]]; then
      MISSING_IMG=0
      while IFS= read -r tag; do
        [[ -z "$tag" ]] && continue
        if ! docker image inspect "$tag" >/dev/null 2>&1; then echo "  缺镜像: $tag"; MISSING_IMG=$((MISSING_IMG+1)); fi
      done < "$IMG_LIST"
      [[ $MISSING_IMG -eq 0 ]] || { echo "有 $MISSING_IMG 个镜像未加载成功，中止。"; exit 1; }
      echo "已确认 $(grep -cve '^[[:space:]]*$' "$IMG_LIST") 个镜像全部在本地"
    fi
  else
    warn "没有找到 $IMG_TAR：若本地镜像也不在，后续 deploy 会缺镜像。请先导出 docker-images 备份。"
  fi

  # Bash 3.2 下空数组在 set -u 时展开会报 unbound variable，这里显式分支。
  if [[ $FORCE_VOLUMES -eq 1 ]]; then
    bash install/restore_docker_volumes.sh --force "$BACKUP"
  else
    bash install/restore_docker_volumes.sh "$BACKUP"
  fi
fi

# ---------- 5. 启动全部服务 ----------
say "5/6 启动服务（NO_BUILD=1 deploy.sh）"
if [[ $SKIP_START -eq 1 ]]; then
  echo "跳过（--skip-start）"
else
  if NO_BUILD=1 bash scripts/deploy.sh; then
    echo "deploy.sh 完成"
  else
    rc=$?
    echo "deploy.sh 退出码 $rc；继续做一次巡检以显示状态"
    SOFT_WARN=1
  fi
fi

# ---------- 6. 巡检等待 ----------
say "6/6 巡检（重试最多 60s）"
FAILS=99
for i in $(seq 1 6); do
  OUT="$(bash scripts/healthcheck.sh 2>&1 || true)"
  echo "$OUT"
  FAILS="$(printf '%s\n' "$OUT" | grep -c '^FAIL' || true)"
  if [[ "$FAILS" == "0" ]]; then break; fi
  [[ $i -lt 6 ]] && { echo "还有 $FAILS 项未就绪，5 秒后再查..."; sleep 5; }
done
echo
echo "Docker 容器（运行中 $(docker ps -q 2>/dev/null | wc -l | tr -d ' ') 个）:"
docker ps --format '  {{.Names}}\t{{.Status}}' 2>/dev/null || true
echo "服务日志: $LOG"

if [[ "$FAILS" == "0" && $SOFT_WARN -eq 0 ]]; then
  cat <<EOF

==================== 部署完成 ====================
本机网站  : http://127.0.0.1:$(python3 -c "import json;print(json.load(open('site.json'))['ports']['abs'])" 2>/dev/null || echo 13378)
公网      : https://$(python3 -c "import json;print(json.load(open('site.json'))['domains']['base'])" 2>/dev/null || echo mossdock.autos)
家庭数据  : $([[ $SKIP_DATA -eq 0 ]] && echo "已从 NAS 备份恢复 Zotero / 图片库 / 学习站 / 音频库；Docker 卷见 docker volume ls" || echo "跳过（--skip-data）")
App 状态  : $([[ $SKIP_APPS -eq 0 ]] && echo "已按 install/apps.tsv 处理（在线优先，失败回退 NAS 备份）" || echo "跳过（--skip-apps）")
Docker    : $([[ $SKIP_DOCKER -eq 0 ]] && echo "已加载备份镜像并恢复数据卷" || echo "跳过（--skip-docker）")
AI 状态   : $([[ $SKIP_DATA -eq 0 ]] && echo "DSH / Codex / ChatGPT / Claude 等会话与配置已恢复到 HOME，agent 技能已链接" || echo "未恢复（--skip-data）")
注意      : 系统级 LaunchDaemons/LaunchAgents/PrivilegedHelperTools 已从备份恢复；登录钥匙串不自动覆盖、TCC 权限需在新机确认；部分 App 首次打开可能要重新登录。
日志      : $LOG
下一步    : 见 AI_START_HERE.md「部署后自查」；旧机已不再需要。
EOF
  exit 0
else
  echo
  echo "部署仍有未通过项：FAIL=$FAILS，SOFT_WARN=$SOFT_WARN。先看上面的 FAIL 与 $LOG，按 docs/DEPLOY_NEW_MACHINE.md「失败与重跑」选择 --skip-* 重跑；卷已恢复并挂上容器后不要重跑 4/6。"
  exit 1
fi
