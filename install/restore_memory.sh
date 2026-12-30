#!/usr/bin/env bash
# 把仓库 memory/ 里的记忆文本快照导入新机的 Mnemon 与 DS Bot 记忆目录。
# 默认 dry-run；--apply 才写入；目标已有记忆先搬进 rescue 目录，不丢原件。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SNAPSHOT="${MEMORY_SNAPSHOT:-$ROOT/memory}"
TARGET_HOME="$HOME"
APPLY=0

usage() {
  cat <<'EOF'
用法: bash install/restore_memory.sh [--dry-run] [--apply] [--home DIR] [--snapshot DIR]

把 homelab/memory 的记忆快照导入新机：
  --dry-run       只显示要写哪些文件（默认）
  --apply         写入（目标已有文件先存到 rescue 目录）
  --home DIR      目标 HOME（默认 $HOME；测试用临时目录）
  --snapshot DIR  快照目录（默认 <repo>/memory）
  --help          显示本帮助

写入 3 个位置：
  ~/.mnemon/runtime + ~/.mnemon/documents   Mnemon 文本记忆（当前 27 条 runtime，104 篇 documents）
  ~/.dsh/bot/memory                          DS Bot 记忆（个人/群/团队）

不导入：~/.dsh/secrets.json、会话记录、OpenViking 遗留队列、Hindsight 日志。
完整运行 deploy_new_mac.sh 的新机已有 NAS 全量备份中的记忆；本脚本用于单独从 repo 快照补齐/更新。
建议新机在 DSH 首次启动前运行；若 DSH 在运行，请先在界面退出，导入后再打开。
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) APPLY=1 ;;
    --dry-run) APPLY=0 ;;
    --home) TARGET_HOME="${2:?--home 需要目录}"; shift ;;
    --home=*) TARGET_HOME="${1#--home=}" ;;
    --snapshot) SNAPSHOT="${2:?--snapshot 需要目录}"; shift ;;
    --snapshot=*) SNAPSHOT="${1#--snapshot=}" ;;
    -h|--help) usage; exit 0 ;;
    *) echo "未知参数：$1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

case "$TARGET_HOME" in /*) ;; *) echo "--home 必须是绝对路径：$TARGET_HOME" >&2; exit 2 ;; esac
if [[ ! -f "$SNAPSHOT/manifest.json" || ! -d "$SNAPSHOT/mnemon/runtime" || ! -d "$SNAPSHOT/mnemon/documents" || ! -d "$SNAPSHOT/dsbot" ]]; then
  echo "不是完整的记忆快照目录：$SNAPSHOT（缺 manifest.json / mnemon / dsbot）" >&2
  exit 1
fi

STAMP="$(date +%Y%m%d-%H%M%S)"
RESCUE="$TARGET_HOME/Library/Application Support/mossdock-deploy-backups/memory-restore-$STAMP"
echo "记忆快照：$SNAPSHOT"
echo "目标 HOME：$TARGET_HOME"
echo "模式：$([[ "$APPLY" == 1 ]] && echo apply || echo dry-run)"
echo "manifest createdAt：$(sed -n 's/.*"createdAt": *"\([^"]*\)".*/\1/p' "$SNAPSHOT/manifest.json" | head -1)"

restore_dir() {
  local src="$1" dst="$2" label="$3" n
  n="$(find "$src" -type f | wc -l | tr -d ' ')"
  if [[ "$APPLY" == "1" ]]; then
    mkdir -p "$dst"
    if [[ -n "$(ls -A "$dst" 2>/dev/null || true)" ]]; then
      mkdir -p "$RESCUE/$label"
      rsync -a --no-specials "$dst/" "$RESCUE/$label/"
      echo "已备份原记忆 → $RESCUE/$label"
    fi
    rsync -a --no-specials "$src/" "$dst/"
    chmod -R go-rwx "$dst" || true
    local got
    got="$(find "$dst" -type f | wc -l | tr -d ' ')"
    echo "已写入 $label：$got 文件 → $dst"
  else
    echo "[dry-run] 将写入 $label：$n 文件  $src/ → $dst/"
  fi
}

restore_dir "$SNAPSHOT/mnemon/runtime" "$TARGET_HOME/.mnemon/runtime" "mnemon-runtime"
restore_dir "$SNAPSHOT/mnemon/documents" "$TARGET_HOME/.mnemon/documents" "mnemon-documents"
restore_dir "$SNAPSHOT/dsbot" "$TARGET_HOME/.dsh/bot/memory" "dsbot-memory"

if [[ "$APPLY" == "1" ]]; then
  echo "完成。重启 DSH 后生效；需要回退时从 $RESCUE 取回原件。"
else
  echo "这是 dry-run，没有写入。确认后加 --apply。"
fi
