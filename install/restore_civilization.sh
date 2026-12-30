#!/bin/bash
# 把 NAS 上「文明备份」里的旧机状态恢复到当前 Mac 的 HOME。
# 默认只做 dry-run；加 --apply 才写入。覆盖前自动把新机原文件备份到
# ~/Library/Application Support/mossdock-deploy-backups/restore-<时间>/。
#
# 用法:
#   bash install/restore_civilization.sh                 # dry-run，默认取最新备份
#   bash install/restore_civilization.sh --apply         # 实际恢复（由 deploy_new_mac.sh 调用）
#   bash install/restore_civilization.sh --backup DIR --apply
#   bash install/restore_civilization.sh --old-home /Users/a997 --apply
#   bash install/restore_civilization.sh --whitelist-only --apply   # 只恢复白名单，不合并整份 Library
#
# 说明:
#   * 默认把整份 ~/Library 合并回来（仅排除 Keychains、Caches、旧 Docker 容器）：
#     Safari/Messages/Mail/Photos/全部 App Containers 与 Group Containers 都靠它恢复。
#   * 只恢复「数据/配置」；不碰 ~/Library/Keychains（新机钥匙串口令不一定相同，
#     覆盖会锁死；浏览器 cookie 若依赖旧钥匙串会失效，需要重新登录）。
#   * 不恢复 ~/Library/Containers/com.docker.docker（旧 VM 盘），Docker 数据用卷备份恢复。
#   * 仓库本身不覆盖（避免用旧源码盖掉新 clone）；只从备份补回被 gitignore 的密钥文件。
#   * 备份里的绝对软链（AGENTS.md、.agents/skills、.codex/skills 等）会从旧 HOME 改指到
#     本机 $HOME / 当前仓库，避免新机用户名不同导致断链。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET_HOME="${HOME:-}"
BACKUP=""
APPLY=0
FULL_LIBRARY=1
OLD_HOME=""

usage() { sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    --backup) [[ $# -ge 2 ]] || { echo "--backup 需要目录" >&2; exit 2; }; BACKUP="$2"; shift 2 ;;
    --backup=*) BACKUP="${1#*=}"; shift ;;
    --home) [[ $# -ge 2 ]] || { echo "--home 需要目录" >&2; exit 2; }; TARGET_HOME="$2"; shift 2 ;;
    --home=*) TARGET_HOME="${1#*=}"; shift ;;
    --repo) [[ $# -ge 2 ]] || { echo "--repo 需要目录" >&2; exit 2; }; ROOT="$2"; shift 2 ;;
    --repo=*) ROOT="${1#*=}"; shift ;;
    --apply) APPLY=1; shift ;;
    --dry-run) APPLY=0; shift ;;
    --full-library) FULL_LIBRARY=1; shift ;;
    --whitelist-only) FULL_LIBRARY=0; shift ;;
    --old-home) [[ $# -ge 2 ]] || { echo "--old-home 需要目录" >&2; exit 2; }; OLD_HOME="$2"; shift 2 ;;
    --old-home=*) OLD_HOME="${1#*=}"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "restore_civilization.sh: 未知参数 $1" >&2; usage >&2; exit 2 ;;
  esac
done

[[ -n "$TARGET_HOME" && -d "$TARGET_HOME" ]] || { echo "目标 HOME 不存在: $TARGET_HOME" >&2; exit 2; }
if [[ -z "$BACKUP" ]]; then
  BACKUP="$(ls -dt /Volumes/NAS/Backups/civilization-* 2>/dev/null | head -1 || true)"
fi
[[ -n "$BACKUP" && -d "$BACKUP/home" && -d "$BACKUP/Library" ]] || {
  echo "找不到完整文明备份（需要 <备份>/home 与 Library；NAS 是否已挂到 /Volumes/NAS？）" >&2
  echo "可显式指定: --backup /Volumes/NAS/Backups/civilization-YYYYMMDD-HHMMSS" >&2
  exit 1
}
if [[ -z "$OLD_HOME" && -f "$BACKUP/README.txt" ]]; then
  OLD_HOME="$(sed -n 's/^源用户: *//p' "$BACKUP/README.txt" | head -1)"
fi
OLD_HOME="${OLD_HOME:-/Users/a997}"

STAMP="$(date +%Y%m%d-%H%M%S)"
RESCUE="$TARGET_HOME/Library/Application Support/mossdock-deploy-backups/restore-$STAMP"
say() { printf '\n==> %s\n' "$*"; }

# 家目录里需要恢复的顶层项目（按文明备份设计：只跳过缓存/废纸篓）。
HOME_ITEMS=(
  .agents .cc-switch .claude .claude.json .codex .codex-chatgpt-web .config .docker .dsh
  .grok .hindsight .litreview .local .mnemon .npmrc .openviking .ssh
  .CFUserTextEncoding .cache .npm .swiftpm .zcompdump .zsh_sessions go
  .study_outline_sync.json .win-pilot .zprofile .zsh_history .zshrc .zshenv
  Applications Desktop Documents Downloads Movies Music Pictures Public Zotero
  "115网盘" Audiobookshelf-Import EchoReactorExtension
)

# ~/Library 里按需恢复（不整份覆盖系统用 Library）。
LIB_ITEMS=(
  "Application Support/115-Desktop"
  "Application Support/ABS-LR-Extension"
  "Application Support/AddressBook"
  "Application Support/AudiobookshelfImport"
  "Application Support/BraveSoftware"
  "Application Support/Chromium"
  "Application Support/Claude-3p"
  "Application Support/CleanMyMac_5"
  "Application Support/CloudDrive2"
  "Application Support/Codex"
  "Application Support/Codex Web GPT"
  "Application Support/DeepSeek Harness"
  "Application Support/Docker Desktop"
  "Application Support/EconomistMagazine"
  "Application Support/EconomistWeeklyAudio"
  "Application Support/Google"
  "Application Support/Life115"
  "Application Support/MediaClient"
  "Application Support/Microsoft"
  "Application Support/Microsoft Edge"
  "Application Support/Mossdock IPv6"
  "Application Support/Mossdock WebDAV"
  "Application Support/Mozilla"
  "Application Support/NatGeoWeeklyAudio"
  "Application Support/OpenAI"
  "Application Support/S8EX82NJP6.com.macpaw.CleanMyMac5"
  "Application Support/UURemote"
  "Application Support/Vivaldi"
  "Application Support/WeType"
  "Application Support/Zotero"
  "Application Support/@deepseek-ai"
  "Application Support/ai.opencode.desktop"
  "Application Support/asr-bench"
  "Application Support/audiobookshelf-native-asr"
  "Application Support/com.ccswitch.desktop"
  "Application Support/com.docker.install"
  "Application Support/com.netease.uuremote"
  "Application Support/com.netease.uuremote.server"
  "Application Support/com.netease.uuremote.updater"
  "Application Support/com.openai.codex"
  "Application Support/com.openai.codex.installer"
  "Application Support/com.operasoftware.Opera"
  "Application Support/com.ziyoumao"
  "Application Support/dev.webcodex.desktop"
  "Application Support/docker-secrets-engine"
  "Application Support/iSecSP"
  "Application Support/io.github.clash-verge-rev.clash-verge-rev"
  "Application Support/mossdock"
  "Application Support/mossdock-nightly"
  "Application Support/mossdock-strm"
  "Application Support/study-sync"
  "Application Support/tunnel-client"
  "Preferences/ai.opencode.desktop.plist"
  "Preferences/com.115.115_Desktop_By_Shimily.plist"
  "Preferences/com.115.life.mac.plist"
  "Preferences/com.ccswitch.desktop.plist"
  "Preferences/com.deepseek.dsh.plist"
  "Preferences/com.electron.dockerdesktop.plist"
  "Preferences/com.google.Chrome.plist"
  "Preferences/com.netease.uuremote.plist"
  "Preferences/com.netease.uuremote.server.plist"
  "Preferences/com.openai.codex.installer.plist"
  "Preferences/com.openai.codex.plist"
  "Preferences/com.shimily.115-desktop.plist"
  "Preferences/dev.codexwebgpt.launcher.plist"
  "Preferences/io.github.clash-verge-rev.clash-verge-rev.plist"
  "Preferences/org.zotero.zotero.plist"
  "Group Containers/group.com.docker"
  "Group Containers/io.github.clash-verge-rev.clash-verge-rev"
  "Group Containers/2DC432GLL2.com.openai.sky.CUAService"
  "Application Scripts/2DC432GLL2.com.openai.sky.CUAService"
  "HTTPStorages/com.deepseek.dsh"
  "HTTPStorages/com.deepseek.dsh.binarycookies"
  "HTTPStorages/com.openai.codex"
  "HTTPStorages/com.openai.codex.binarycookies"
  "HTTPStorages/com.openai.sky.CUAService"
  "HTTPStorages/com.openai.sky.CUAService.binarycookies"
  "Preferences/com.openai.sky.CUAService.plist"
  "LaunchAgents"
)

# 仅从备份仓库补回被 gitignore 的密钥/本机配置（不覆盖新 clone 的代码）。
SECRET_FILES=(
  site.local.json
  stacks/audiobookshelf/.env
  stacks/econaudio/.env
  stacks/edge/.env
  stacks/edge/cloudflared/tunnel-credentials.json
  stacks/edge/ipv6/dns-auth.json
  stacks/immich/.env
  stacks/lr-bridge/.env
  stacks/lr-bridge/config.json
  stacks/meta-bridge/.env
  stacks/pansou/.env
  stacks/transcription-manager/.env
  stacks/webdav/.env
)

say "文明备份 → 本机（$([[ $APPLY -eq 1 ]] && echo APPLY || echo DRY-RUN)）"
echo "backup : $BACKUP"
echo "home   : $TARGET_HOME"
echo "repo   : $ROOT"
echo "oldhome: $OLD_HOME"
echo "rescue : $RESCUE"
if [[ $APPLY -eq 1 ]]; then
  mkdir -p "$RESCUE"
  chmod 700 "$RESCUE"
fi

run_rsync() {
  # $1 = source (dir or file), $2 = destination, $3 = backup subdir
  local src="$1" dst="$2" bk="$3"
  if [[ $APPLY -eq 1 ]]; then
    rsync -a --no-specials --exclude='.DS_Store' --backup --backup-dir="$RESCUE/$bk" "$src" "$dst"
  fi
}

# 单文件拷贝：目标已存在就先 cp 到 rescue，再 ditto 覆盖（不依赖 rsync 的 mtime/size 快速判断）。
restore_file() {
  local src="$1" dst="$2" rescue_dir="$3"
  mkdir -p "$(dirname "$dst")" "$rescue_dir"
  if [[ -e "$dst" || -L "$dst" ]]; then
    cp -p "$dst" "$rescue_dir/$(basename "$dst")" 2>/dev/null || true
  fi
  ditto "$src" "$dst"
}

say "1/4 恢复家目录数据与 AI 状态（${#HOME_ITEMS[@]} 项）"
for rel in "${HOME_ITEMS[@]}"; do
  src="$BACKUP/home/$rel"
  dst="$TARGET_HOME/$rel"
  if [[ ! -e "$src" && ! -L "$src" ]]; then
    echo "  skip (备份无): $rel"
    continue
  fi
  echo "  + $rel"
  if [[ $APPLY -eq 1 ]]; then
    mkdir -p "$(dirname "$dst")"
    if [[ -d "$src" && ! -L "$src" ]]; then
      mkdir -p "$dst"
      if [[ "$rel" == "Documents" ]]; then
        # 不让旧仓库覆盖当前 clone；旧仓库里被 gitignore 的密钥另外补回。
        rsync -a --checksum --no-specials --exclude='.DS_Store' --exclude='Codex/mossdock-homelab' \
          --backup --backup-dir="$RESCUE/home/Documents" "$src/" "$dst/"
      else
        rsync -a --checksum --no-specials --exclude='.DS_Store' --backup --backup-dir="$RESCUE/home/$rel" \
          "$src/" "$dst/"
      fi
    else
      restore_file "$src" "$dst" "$RESCUE/home"
    fi
  fi
done

say "2/4 恢复 App 配置（~/Library 整份合并=${FULL_LIBRARY}，白名单 ${#LIB_ITEMS[@]} 项，不含 Keychains/旧 Docker VM）"
if [[ $FULL_LIBRARY -eq 1 ]]; then
  echo "  ~/Library 整份合并（排除 Keychains/Caches/Docker 容器）——Safari/Messages/Mail/Containers/Group Containers 一并恢复"
  if [[ $APPLY -eq 1 ]]; then
    if rsync -a --checksum --no-specials --exclude='.DS_Store' --exclude='Keychains' --exclude='Caches' \
      --exclude='Containers/com.docker.docker' --backup --backup-dir="$RESCUE/Library" \
      "$BACKUP/Library/" "$TARGET_HOME/Library/" 2>>"$RESCUE/library-warnings.txt"; then
      :
    else
      echo "WARN: 整份 ~/Library 有少量系统保护文件没恢复（见 $RESCUE/library-warnings.txt）；其余已恢复。"
    fi
  fi
fi
for rel in "${LIB_ITEMS[@]}"; do
  src="$BACKUP/Library/$rel"
  dst="$TARGET_HOME/Library/$rel"
  if [[ ! -e "$src" && ! -L "$src" ]]; then
    continue
  fi
  echo "  + Library/$rel"
  if [[ $APPLY -eq 1 ]]; then
    mkdir -p "$(dirname "$dst")"
    if [[ -d "$src" && ! -L "$src" ]]; then
      mkdir -p "$dst"
      rsync -a --checksum --no-specials --exclude='.DS_Store' --backup --backup-dir="$RESCUE/Library/$rel" \
        "$src/" "$dst/"
    else
      restore_file "$src" "$dst" "$RESCUE/Library/$(dirname "$rel")"
    fi
  fi
done

say "3/4 补回当前仓库的 gitignore 密钥文件（${#SECRET_FILES[@]} 项）"
BK_REPO="$BACKUP/home/Documents/Codex/mossdock-homelab"
for rel in "${SECRET_FILES[@]}"; do
  src="$BK_REPO/$rel"
  dst="$ROOT/$rel"
  if [[ ! -f "$src" ]]; then
    echo "  skip (备份无): $rel"
    continue
  fi
  echo "  + $rel"
  if [[ $APPLY -eq 1 ]]; then
    restore_file "$src" "$dst" "$RESCUE/repo/$(dirname "$rel")"
  fi
done

# relay 的 node_modules 被 gitignore：备份仓库里有就离线补回，避免新机 deploy 时还要联网 npm ci。
RELAY_DEPS_REL="stacks/dsbot-relay/app/node_modules"
if [[ -d "$BK_REPO/$RELAY_DEPS_REL" && ! -e "$ROOT/$RELAY_DEPS_REL" ]]; then
  echo "  + $RELAY_DEPS_REL（来自备份）"
  if [[ $APPLY -eq 1 ]]; then
    mkdir -p "$ROOT/$(dirname "$RELAY_DEPS_REL")"
    rsync -a --no-specials "$BK_REPO/$RELAY_DEPS_REL/" "$ROOT/$RELAY_DEPS_REL"
  fi
fi

say "4/4 修正指向旧 HOME 的绝对软链（旧 HOME: $OLD_HOME → $TARGET_HOME；旧仓库 → $ROOT）"
if [[ $APPLY -eq 1 ]]; then
  OLD_HOME_NOSLASH="${OLD_HOME%/}"
  OLD_REPO_AT_OLD_HOME="$OLD_HOME_NOSLASH/Documents/Codex/mossdock-homelab"
  RELINK_COUNT=0
  # 只扫描可能含绝对软链的目录，避免遍历整个 Documents / Applications。
  RELINK_ROOTS=(
    .agents .cc-switch .claude .codex .codex-chatgpt-web .config .dsh .grok
    .hindsight .litreview .local .mnemon .openviking .ssh .win-pilot
    Library
    "Library/Application Support/@deepseek-ai"
    "Library/Application Support/Codex"
    "Library/Application Support/Codex Web GPT"
    "Library/Application Support/OpenAI"
    "Library/Application Support/com.openai.codex"
  )
  for relroot in "${RELINK_ROOTS[@]}"; do
    top="$TARGET_HOME/$relroot"
    [[ -d "$top" ]] || continue
    while IFS= read -r -d '' link; do
      target="$(readlink "$link")"
      new="$target"
      case "$target" in
        "$OLD_REPO_AT_OLD_HOME"|"$OLD_REPO_AT_OLD_HOME"/*) new="$ROOT${target#"$OLD_REPO_AT_OLD_HOME"}" ;;
        "$OLD_HOME_NOSLASH"|"$OLD_HOME_NOSLASH"/*) new="$TARGET_HOME${target#"$OLD_HOME_NOSLASH"}" ;;
      esac
      if [[ "$new" != "$target" ]]; then
        ln -sfn "$new" "$link"
        RELINK_COUNT=$((RELINK_COUNT + 1))
        echo "  relink: ${link#"$TARGET_HOME"/} -> ${new}"
      fi
    done < <(find "$top" -type l -print0 2>/dev/null || true)
  done
  echo "  relink 总数: $RELINK_COUNT"
fi

if [[ $APPLY -eq 1 ]]; then
  say "收紧敏感目录/文件权限"
  for d in "$TARGET_HOME/.ssh" "$TARGET_HOME/.dsh" "$TARGET_HOME/.codex" \
           "$TARGET_HOME/.cc-switch" "$TARGET_HOME/.codex-chatgpt-web" \
           "$TARGET_HOME/.claude" "$TARGET_HOME/.openviking" "$TARGET_HOME/.mnemon" \
           "$TARGET_HOME/.hindsight"; do
    [[ -d "$d" ]] && chmod 700 "$d" 2>/dev/null || true
  done
  for rel in "${SECRET_FILES[@]}"; do
    [[ -f "$ROOT/$rel" ]] && chmod 600 "$ROOT/$rel" 2>/dev/null || true
  done
  echo
  echo "恢复完成。被覆盖的新机原文件备份在: $RESCUE"
else
  echo
  echo "(dry-run: 没有写任何文件；加 --apply 实际执行)"
fi
