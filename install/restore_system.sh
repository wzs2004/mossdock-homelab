#!/bin/bash
# 从文明备份 system/ 恢复「不在 HOME 也不在 /Applications」的系统级自装件：
# LaunchDaemons / LaunchAgents / PrivilegedHelperTools / /usr/local / macFUSE / Tailscale / hosts。
# 默认只做 dry-run；--apply 需要管理员权限（sudo）。
#
# 用法:
#   bash install/restore_system.sh                       # dry-run，取最新完整备份
#   sudo bash install/restore_system.sh --apply          # 实际恢复
#   sudo bash install/restore_system.sh --apply --backup /Volumes/NAS/Backups/civilization-YYYYMMDD-HHMMSS
#   bash install/restore_system.sh --apply --root /tmp/fake-root   # 隔离测试用（不碰真实 /Library）
#
# 不恢复：~/Library/Keychains（钥匙串在备份里，但不自动覆盖，见 docs/DEPLOY_NEW_MACHINE.md）、
#        系统 TCC 授权（无法脚本恢复，需要在新机重新授权）。
set -euo pipefail

APPLY=0
BACKUP=""
TARGET_ROOT=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --apply) APPLY=1; shift ;;
    --dry-run) APPLY=0; shift ;;
    --backup) [[ $# -ge 2 ]] || { echo "--backup 需要目录" >&2; exit 2; }; BACKUP="$2"; shift 2 ;;
    --backup=*) BACKUP="${1#*=}"; shift ;;
    --root) [[ $# -ge 2 ]] || { echo "--root 需要目录" >&2; exit 2; }; TARGET_ROOT="$2"; shift 2 ;;
    --root=*) TARGET_ROOT="${1#*=}"; shift ;;
    -h|--help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "restore_system.sh: 未知参数 $1" >&2; exit 2 ;;
  esac
done

if [[ -n "$TARGET_ROOT" ]]; then
  [[ "$TARGET_ROOT" == /* && -d "$TARGET_ROOT" ]] || { echo "--root 必须是已存在的绝对目录" >&2; exit 2; }
fi
if [[ -z "$BACKUP" ]]; then
  BACKUP="$(ls -dt /Volumes/NAS/Backups/civilization-* 2>/dev/null | head -1 || true)"
fi
[[ -n "$BACKUP" && -d "$BACKUP/system" ]] || {
  echo "找不到带 system/ 的文明备份：$BACKUP" >&2
  echo "请确认 NAS 已挂到 /Volumes/NAS，或用 --backup 指定 2026-12-31 之后的完整备份。" >&2
  exit 1
}
if [[ $APPLY -eq 1 && -z "$TARGET_ROOT" && $EUID -ne 0 ]]; then
  echo "恢复系统级组件需要管理员权限：sudo bash install/restore_system.sh --apply --backup \"$BACKUP\"" >&2
  exit 2
fi

# 只恢复由旧机安装/应用写入的路径，不覆盖 macOS 自带文件。
SYS_PATHS=(
  "Library/LaunchDaemons"
  "Library/LaunchAgents"
  "Library/PrivilegedHelperTools"
  "Library/Application Support/iSecSP"
  "Library/Application Support/CodexComputerUseAuthorizationPlugin"
  "Library/Filesystems/macfuse.fs"
  "Library/Extensions"
  "Library/Tailscale"
  "Library/Google"
  "usr/local"
  "opt"
  "Users/Shared"
)

STAMP="$(date +%Y%m%d-%H%M%S)"
if [[ -n "$TARGET_ROOT" ]]; then
  RESCUE="$TARGET_ROOT/Library/Application Support/mossdock-deploy-backups/system-restore-$STAMP"
else
  RESCUE="/Library/Application Support/mossdock-deploy-backups/system-restore-$STAMP"
fi

echo "== 系统级恢复（$([[ $APPLY -eq 1 ]] && echo APPLY || echo DRY-RUN)）"
echo "backup : $BACKUP"
echo "root   : ${TARGET_ROOT:-/}"
echo "rescue : $RESCUE"
if [[ $APPLY -eq 1 ]]; then
  mkdir -p "$RESCUE"
  chmod 700 "$RESCUE"
fi

for rel in "${SYS_PATHS[@]}"; do
  src="$BACKUP/system/$rel"
  dst="${TARGET_ROOT}/${rel}"
  if [[ ! -d "$src" ]]; then
    continue
  fi
  echo "  + /$rel"
  if [[ $APPLY -eq 1 ]]; then
    mkdir -p "$dst" "$RESCUE/$(dirname "$rel")"
    rsync -a --checksum --no-specials --exclude '.DS_Store' --backup \
      --backup-dir="$RESCUE/$(dirname "$rel")" "$src/" "$dst/"
  fi
done

# /etc/hosts 是有意做的改动（例如 dav6.mossdock.autos -> ::1）。
# 不整份覆盖新机文件：只追加旧机 hosts 里新机没有的内容行。
HOSTS_SRC="$BACKUP/system/etc/hosts"
if [[ -f "$HOSTS_SRC" ]]; then
  HOSTS_DST="${TARGET_ROOT}/etc/hosts"
  echo "  + /etc/hosts（只补缺失行）"
  if [[ $APPLY -eq 1 ]]; then
    mkdir -p "$(dirname "$HOSTS_DST")" "$RESCUE/etc"
    [[ -f "$HOSTS_DST" ]] && cp -p "$HOSTS_DST" "$RESCUE/etc/hosts"
    touch "$HOSTS_DST"
    while IFS= read -r line || [[ -n "$line" ]]; do
      [[ -z "${line//[[:space:]]/}" || "$line" == \#* ]] && continue
      if ! grep -Fxq -- "$line" "$HOSTS_DST"; then
        printf '%s\n' "$line" >> "$HOSTS_DST"
      fi
    done < "$HOSTS_SRC"
  fi
fi

if [[ $APPLY -eq 1 && -z "$TARGET_ROOT" ]]; then
  # 旧机的 Tailscale LaunchDaemon plist 是 root-only 700，普通权限备份读不到。
  # 备份里若没有它，就由同一版本二进制在本机重新安装标准 LaunchDaemon（仅写标准 plist）。
  if [[ -x /usr/local/bin/tailscaled && ! -e /Library/LaunchDaemons/com.tailscale.tailscaled.plist ]]; then
    echo "  + Tailscale LaunchDaemon（由 tailscaled install-system-daemon 重建）"
    /usr/local/bin/tailscaled install-system-daemon || echo "WARN: tailscaled install-system-daemon 失败；需手动安装 Tailscale" >&2
  fi
  echo
  echo "系统级文件已恢复；重启（或重新登录）后 launchd 才会加载这些 LaunchDaemons/LaunchAgents。"
  echo "Tailscale 恢复的是未登录状态，重登用: /usr/local/bin/tailscale up"
  echo "被替换的新机原文件: $RESCUE"
else
  echo
  echo "(dry-run / 隔离测试：未改动真实系统；真实恢复请用 sudo --apply)"
fi
