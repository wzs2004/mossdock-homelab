#!/bin/bash
# 在新 Mac 上安装交接清单里的 App：官方 DMG 在线下载优先（失败回退文明备份），
# 其余从 NAS 文明备份的 /Applications 直接 ditto 拷贝，装完逐个验签/可执行。
#
# 用法:
#   bash install/install_apps.sh --dry-run                      # 查看会装什么（默认）
#   bash install/install_apps.sh --apply                        # 实际安装
#   bash install/install_apps.sh --apply --backup /Volumes/NAS/Backups/civilization-20261223-214731
#   bash install/install_apps.sh --apply --only "Docker.app,Zotero.app"
#   可选: --force 覆盖重装  --source auto|online|backup  --proxy http://127.0.0.1:7897
#
# 说明:
#   * 默认目标 /Applications；不是管理员用户时可 --dest "$HOME/Applications"（Docker 建议 /Applications）。
#   * 备份里的第三方 App 来自旧机，已原样保存（含签名）；从备份复制的 App
#     放置成功后会执行 xattr -dr com.apple.quarantine，在线下载的 DMG 解出后也会执行同一清理。
#   * 不装 Safari/Utilities（系统自带）。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MANIFEST="$ROOT/install/apps.tsv"
BACKUP=""
APPLY=0
FORCE=0
SOURCE="auto"
ONLY=""
PROXY="${MOSS_DOCK_PROXY:-}"
if [[ -n "${APP_DEST:-}" ]]; then DEST="$APP_DEST"; elif [[ -w /Applications ]]; then DEST="/Applications"; else DEST="$HOME/Applications"; fi

usage() { sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    --backup) [[ $# -ge 2 ]] || { echo "--backup 需要目录" >&2; exit 2; }; BACKUP="$2"; shift 2 ;;
    --backup=*) BACKUP="${1#*=}"; shift ;;
    --dest) [[ $# -ge 2 ]] || { echo "--dest 需要目录" >&2; exit 2; }; DEST="$2"; shift 2 ;;
    --dest=*) DEST="${1#*=}"; shift ;;
    --only) [[ $# -ge 2 ]] || { echo "--only 需要逗号分隔 App 名" >&2; exit 2; }; ONLY="$2"; shift 2 ;;
    --only=*) ONLY="${1#*=}"; shift ;;
    --proxy) [[ $# -ge 2 ]] || { echo "--proxy 需要 URL" >&2; exit 2; }; PROXY="$2"; shift 2 ;;
    --proxy=*) PROXY="${1#*=}"; shift ;;
    --source) [[ $# -ge 2 ]] || { echo "--source 需要模式" >&2; exit 2; }; SOURCE="$2"; shift 2 ;;
    --source=*) SOURCE="${1#*=}"; shift ;;
    --apply) APPLY=1; shift ;;
    --dry-run) APPLY=0; shift ;;
    --force) FORCE=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "install_apps.sh: 未知参数 $1" >&2; usage >&2; exit 2 ;;
  esac
done
case "$SOURCE" in auto|online|backup) ;; *) echo "--source 只能是 auto|online|backup" >&2; exit 2;; esac
[[ -f "$MANIFEST" ]] || { echo "缺少 $MANIFEST" >&2; exit 1; }
if [[ -z "$BACKUP" ]]; then
  BACKUP="$(ls -dt /Volumes/NAS/Backups/civilization-* 2>/dev/null | head -1 || true)"
fi
if [[ "$SOURCE" != "online" && ( -z "$BACKUP" || ! -d "$BACKUP/Applications" ) ]]; then
  echo "找不到文明备份的 Applications（--backup；或 --source online 只在线下载）" >&2
  exit 1
fi
if [[ $APPLY -eq 1 ]]; then
  mkdir -p "$DEST" "$HOME/Library/Logs"
  LOG="$HOME/Library/Logs/mossdock-deploy-install-$(date +%Y%m%d-%H%M%S).log"
  ( umask 077; : >> "$LOG" )
  exec > >(tee -a "$LOG") 2>&1
else
  LOG=""
fi
TMP="$(mktemp -d "${TMPDIR:-/tmp}/mossdock-apps.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

say() { printf '%s\n' "$*"; }
log() { printf '%s %s\n' "$(date +%H:%M:%S)" "$*"; }
redact_url() { printf '%s' "$1" | sed -E 's#(https?://)[^/@]+@#\1***@#'; }
plist_get() {
  local out
  if out="$(plutil -extract "$2" raw -o - "$1/Contents/Info.plist" 2>/dev/null)"; then
    printf '%s' "$out"
  fi
}
app_version() { plist_get "$1" CFBundleShortVersionString; }
app_ok() {
  local app="$1" exe
  [[ -d "$app" && -f "$app/Contents/Info.plist" ]] || return 1
  plutil -lint "$app/Contents/Info.plist" >/dev/null 2>&1 || return 1
  exe="$(plist_get "$app" CFBundleExecutable)"
  [[ -n "$exe" && -x "$app/Contents/MacOS/$exe" ]] || return 1
  return 0
}

# 把 $src 的 .app 安装到 $dest：先复制到同目录隐藏 staging，验证可执行，
# 原目标若存在且 --force 则移到废纸篓；成功后才替换到位。
place_app() {
  local src="$1" app="$2" dest="$3" stage old
  stage="$DEST/.mossdock-stage-$$-$RANDOM-${app}"
  rm -rf "$stage"
  if ! ditto "$src" "$stage"; then
    rm -rf "$stage"; return 1
  fi
  if ! app_ok "$stage"; then
    log "  ! staging 完整性检查失败: $app"
    rm -rf "$stage"; return 1
  fi
  if [[ -e "$dest" ]]; then
    # 已有且结构有效的 App 才跳过；损坏的目标直接替换（不必依赖 --force）。
    if [[ $FORCE -ne 1 ]] && app_ok "$dest"; then rm -rf "$stage"; return 0; fi
    old="$DEST/.mossdock-replaced-$(date +%Y%m%d-%H%M%S)-${app}"
    rm -rf "$old"
    mv "$dest" "$old" || { rm -rf "$stage"; return 1; }
  fi
  if ! mv "$stage" "$dest"; then
    log "  ! mv 到最终位置失败: $app"
    [[ -n "${old:-}" && -e "$old" && ! -e "$dest" ]] && mv "$old" "$dest" || true
    rm -rf "$stage"; return 1
  fi
  xattr -dr com.apple.quarantine "$dest" 2>/dev/null || true
  if [[ -n "${old:-}" && -e "$old" ]]; then
    mkdir -p "$HOME/.Trash" 2>/dev/null || true
    mv "$old" "$HOME/.Trash/$(basename "$old")" 2>/dev/null || rm -rf "$old"
  fi
  return 0
}

# 从 DMG 里找一个 .app 并安装
install_from_dmg() {
  local dmg="$1" app="$2" dest="$3" mnt src rc=1
  mnt="$TMP/mnt-$$-$RANDOM"
  mkdir -p "$mnt"
  if ! hdiutil attach -nobrowse -readonly -noautoopen -mountpoint "$mnt" "$dmg" >/dev/null 2>&1; then
    log "  ! hdiutil attach 失败: $dmg"
    rmdir "$mnt" 2>/dev/null || true; return 1
  fi
  src="$mnt/$app"
  if [[ ! -d "$src" ]]; then
    src="$(find "$mnt" -maxdepth 3 -name "$app" -type d -print 2>/dev/null | head -1 || true)"
  fi
  if [[ -n "$src" && -d "$src" ]]; then
    if place_app "$src" "$app" "$dest"; then rc=0; else rc=1; fi
  else
    log "  ! DMG 中找不到 $app"
    rc=1
  fi
  hdiutil detach "$mnt" >/dev/null 2>&1 || hdiutil detach -force "$mnt" >/dev/null 2>&1 || true
  rmdir "$mnt" 2>/dev/null || true
  return "$rc"
}

# 从备份 Applications 安装
install_from_backup() {
  local app="$1" dest="$2" src
  [[ -n "$BACKUP" && -d "$BACKUP/Applications/$app" ]] || return 1
  src="$BACKUP/Applications/$app"
  place_app "$src" "$app" "$dest"
}

# 下载到 $TMP，返回文件路径
download() {
  local url="$1" out="$2" err
  local -a args=( -fL --retry 3 --retry-delay 2 --connect-timeout 20 --max-time 2400 -o "$out" )
  [[ -n "$PROXY" ]] && args+=( --proxy "$PROXY" )
  log "  curl $url${PROXY:+ (proxy $(redact_url "$PROXY"))}"
  if curl "${args[@]}" "$url"; then return 0; fi
  return 1
}

say "Mossdock 新机 App 安装  source=$SOURCE  apply=$APPLY  dest=$DEST"
say "备份: ${BACKUP:-（无）}"
say ""
total=0 ok=0 skip=0 fail=0
idx=0
while IFS=$'\t' read -r app mode url desc; do
  [[ -z "${app:-}" || "$app" == \#* ]] && continue
  if [[ -n "$ONLY" && ",$ONLY," != *",$app,"* ]]; then continue; fi
  idx=$((idx+1)); total=$((total+1))
  dest="$DEST/$app"
  if [[ $FORCE -ne 1 && -d "$dest" ]] && app_ok "$dest"; then
    say "[$idx] 已存在，跳过: $app $(app_version "$dest")"
    skip=$((skip+1)); continue
  fi
  if [[ $APPLY -eq 0 ]]; then
    if [[ "$mode" == "online" && "$SOURCE" != "backup" ]]; then
      say "[$idx] 计划在线安装: $app <- $url  （失败回退备份）"
    else
      if [[ -n "$BACKUP" && -d "$BACKUP/Applications/$app" ]]; then say "[$idx] 计划从备份安装: $app $(app_version "$BACKUP/Applications/$app")";
      elif [[ "$mode" == "online" || "$SOURCE" == "online" ]]; then say "[$idx] 计划在线安装（无备份回退）: $app <- $url";
      else say "[$idx] ! 备份里没有: $app"; fail=$((fail+1)); fi
    fi
    continue
  fi
  say "[$idx] $app"
  installed=0
  if [[ "$SOURCE" != "backup" && "$mode" == "online" && -n "$url" ]]; then
    dmg="$TMP/dl-$idx.dmg"; rm -f "$dmg"
    if download "$url" "$dmg"; then
      if hdiutil imageinfo "$dmg" >/dev/null 2>&1; then
        if install_from_dmg "$dmg" "$app" "$dest"; then installed=1; fi
      else
        log "  ! 下载的不是有效 DMG（可能被门户/错误页替换）"
      fi
    else
      log "  ! 在线下载失败"
    fi
  fi
  if [[ $installed -eq 0 && "$SOURCE" != "online" ]]; then
    if [[ -d "$BACKUP/Applications/$app" ]]; then
      if install_from_backup "$app" "$dest"; then installed=1; fi
    fi
  fi
  if [[ $installed -eq 1 ]] && app_ok "$dest"; then
    log "  ✓ 安装 $app $(app_version "$dest")"
    if codesign --verify --deep --strict "$dest" >/dev/null 2>&1; then
      log "  ✓ 签名/可执行校验通过: $app"
    else
      log "  … 可执行但 codesign 未通过（可能本地签名/未签名 App，不阻断）"
    fi
    ok=$((ok+1))
  else
    log "  ✗ 安装失败: $app"
    fail=$((fail+1))
  fi
done < "$MANIFEST"

say ""
say "App 安装汇总: total=$total installed_or_skipped=$((ok+skip)) failed=$fail"
[[ $APPLY -eq 1 && -n "$LOG" ]] && say "日志: $LOG"
[[ $APPLY -eq 1 && $fail -gt 0 ]] && exit 1
exit 0
