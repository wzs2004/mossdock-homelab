#!/usr/bin/env bash
# 全机「文明备份」：把标了不要丢的 AI 状态、个人资料、App 配置和系统级自装件复制到 NAS。
# 不走 Git（脱敏后的配置已从 machine/ 入库）；含 /Applications、/usr/local、系统 LaunchDaemons。
# 本备份含未脱敏的登录态/密钥——只能留在 NAS，禁止提交。
# 用法: bash scripts/backup_civilization.sh [--dry-run] [DEST]
set -euo pipefail

DRY=0
if [[ "${1:-}" == "--dry-run" ]]; then DRY=1; shift; fi
TS="${TS:-$(date +%Y%m%d-%H%M%S)}"
DEST="${1:-/Volumes/NAS/Backups/civilization-${TS}}"
HOME_DIR="${HOME:-/Users/a997}"

if [[ ! -d /Volumes/NAS ]]; then
  echo "ABORT: /Volumes/NAS 未挂载，不能备份。" >&2
  exit 1
fi

# 路径相对 $HOME / $HOME/Library；不存在跳过并记录
HOME_PATHS=(
  ".dsh"
  ".dsh/sessions"
  ".dsh/bot/workspace"
  ".cache"
  ".config"
  ".docker"
  ".grok"
  ".litreview"
  ".local"
  ".npm"
  ".npmrc"
  ".ssh"
  ".study_outline_sync.json"
  ".swiftpm"
  ".win-pilot"
  ".zcompdump"
  ".zsh_sessions"
  ".zshenv"
  ".CFUserTextEncoding"
  ".DS_Store"
  ".Trash"
  ".codex"
  ".cc-switch"
  ".codex-chatgpt-web"
  ".claude"
  ".claude.json"
  ".agents"
  ".openviking"
  ".mnemon"
  ".hindsight"
  "Zotero"
  "Documents"
  "Pictures"
  "Desktop"
  "Downloads"
  "go"
  ".zshrc"
  ".zprofile"
  ".zsh_history"
  "Applications"
  "Movies"
  "Music"
  "Public"
  "115网盘"
  "Audiobookshelf-Import"
  "EchoReactorExtension"
)
LIB_PATHS=(
  "Library/LaunchAgents"
  "Library/Application Support/Claude-3p"
  "Library/Application Support/Codex"
  "Library/Application Support/Codex Web GPT"
  "Library/Application Support/Google/Chrome"
)
# 系统级自装件：不在 HOME / /Applications，却决定 Tailscale、iSecSP、UURemote、macFUSE 等能否运行。
# 只备份可读部分；root-only 文件（如 Tailscale 的 700 状态目录）会记入 WARNINGS，不影响其余备份。
SYS_PATHS=(
  "/Library/LaunchDaemons"
  "/Library/LaunchAgents"
  "/Library/PrivilegedHelperTools"
  "/Library/Application Support"
  "/Library/Preferences"
  "/Library/Tailscale"
  "/Library/Filesystems/macfuse.fs"
  "/Library/Extensions"
  "/Library/Keychains"
  "/Library/Google"
  "/usr/local"
  "/opt"
  "/Users/Shared"
  "/etc/hosts"
  "/etc/pf.conf"
)

if [[ $DRY -eq 1 ]]; then
  echo "DRY RUN → $DEST"
  printf '  %s\n' "${HOME_PATHS[@]}" "${LIB_PATHS[@]}" "${SYS_PATHS[@]}"
  exit 0
fi

umask 077
mkdir -p "$DEST"
chmod 700 "$DEST"
echo "→ $DEST"
MANIFEST="$DEST/MANIFEST.txt"
: > "$MANIFEST"

for p in "${HOME_PATHS[@]}"; do
  src="$HOME_DIR/$p"
  if [[ -e "$src" ]]; then
    printf '%s\n' "$p" >> "$MANIFEST"
    mkdir -p "$DEST/home/$(dirname "$p")"
    rsync -a --no-specials "$src" "$DEST/home/$(dirname "$p")/"
  else
    echo "skip (missing): $src"
  fi
done

for p in "${LIB_PATHS[@]}"; do
  src="$HOME_DIR/$p"
  if [[ -e "$src" ]]; then
    printf '%s\n' "$p" >> "$MANIFEST"
    mkdir -p "$DEST/$(dirname "$p")"
    rsync -a --no-specials "$src" "$DEST/$(dirname "$p")/"
  else
    echo "skip (missing): $src"
  fi
done

# 系统 /Applications 单独整份备份：新机没有旧机的 App 时，deploy_new_mac.sh 的
# install_apps.sh 会从这里 ditto 回 /Applications（包括只能离线迁移的私有 App）。
if [[ -d /Applications ]]; then
  printf '%s\n' "Applications (system /Applications, via ditto)" >> "$MANIFEST"
  mkdir -p "$DEST/Applications"
  ditto /Applications "$DEST/Applications"
  echo "  system Applications → $(du -sh "$DEST/Applications" | cut -f1)"
fi

# 整份 ~/Library（含 Keychains / Messages / Safari / Containers 等；Caches 也照拷，
# 换机能省事。含未脱敏凭据，只留 NAS。上面已单独拷过的子目录会在同一路径合并。）
if [[ -d "$HOME_DIR/Library" ]]; then
  printf '%s\n' "Library (whole, incl. Keychains/Messages/Safari/Containers)" >> "$MANIFEST"
  # --no-specials 跳过 ~/Library 的 34 个 unix socket（无法复制）；
  # 少数 TCC 保护文件可能 Permission denied：记 WARNINGS，不中断整机备份。
  # Docker.raw 是 228G 的稀疏文件（实占 12G）。openrsync 不认 --sparse 会按 228G 写死，
  # 且跨卷 cp -a 实测只有约 0.4MB/s；改用下面 Docker 卷导出（总共 3.3G）。
  if rsync -a --no-specials --exclude 'Containers/com.docker.docker/Data/vms/0/data/Docker.raw' \
       "$HOME_DIR/Library/" "$DEST/Library/" 2>>"$DEST/WARNINGS.txt"; then
    :
  else
    echo "WARN: ~/Library 有少量系统保护文件读不到（见 WARNINGS.txt）；不影响换机恢复。" | tee -a "$DEST/WARNINGS.txt"
  fi
fi

# 系统级自装件（LaunchDaemons / PrivilegedHelperTools / /usr/local / macFUSE 等）。
# 新机没有这些文件时，Tailscale、iSecSP、UURemote、Docker socket helper、CleanMyMac 助手、
# macFUSE 都不会自启。它们必须用管理员权限恢复，见 install/restore_system.sh。
if [[ -d /Library || -d /usr/local ]]; then
  printf '%s\n' "system (LaunchDaemons/LaunchAgents/PrivilegedHelperTools/Application Support custom/usr/local/...)" >> "$MANIFEST"
  for p in "${SYS_PATHS[@]}"; do
    if [[ ! -e "$p" && ! -L "$p" ]]; then
      echo "skip (missing): $p"
      continue
    fi
    rel="${p#/}"
    dst="$DEST/system/$rel"
    mkdir -p "$(dirname "$dst")"
    printf '  %s\n' "$p" >> "$MANIFEST"
    if [[ -d "$p" && ! -L "$p" ]]; then
      mkdir -p "$dst"
      if rsync -a --no-specials --exclude 'com.apple.idleassetsd' "$p/" "$dst/" 2>>"$DEST/WARNINGS.txt"; then
        echo "  system: $p"
      else
        echo "WARN: 系统目录没读全: $p（root-only 部分见 WARNINGS.txt；完整版可用 sudo 重新运行备份）" | tee -a "$DEST/WARNINGS.txt"
      fi
    else
      if rsync -a "$p" "$dst" 2>>"$DEST/WARNINGS.txt"; then
        echo "  system: $p"
      else
        echo "WARN: 系统文件没读全: $p（可能 root-only）" | tee -a "$DEST/WARNINGS.txt"
      fi
    fi
  done
fi

# Docker 卷单独导出（3.3G；Docker.raw 12G 实占 / 228G 逻辑，不复制）。
# 换机恢复：docker volume create <name>; docker run --rm -v <name>:/v -v <备份>/docker-volumes:/b:ro alpine:3.20 tar xf /b/<name>.tar -C /v
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  mkdir -p "$DEST/docker-volumes"
  docker volume ls -q > "$DEST/docker-volumes/VOLUMES.txt"
  while IFS= read -r vol; do
    [[ -z "$vol" ]] && continue
    if docker run --rm -v "$vol:/v:ro" alpine:3.20 tar cf - -C /v . > "$DEST/docker-volumes/$vol.tar" 2>>"$DEST/WARNINGS.txt"; then
      echo "  docker volume: $vol → $(du -h "$DEST/docker-volumes/$vol.tar" | cut -f1)"
    else
      echo "WARN: docker volume $vol export failed" | tee -a "$DEST/WARNINGS.txt"
    fi
done < "$DEST/docker-volumes/VOLUMES.txt"
fi

# Docker 镜像单独 docker save：新机不能现场 build 已丢失的 base 镜像（如
# audiobookshelf-base、meta-bridge 的旧 base），必须原样加载 tar。
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  IMG_DIR="$DEST/docker-images"
  mkdir -p "$IMG_DIR"
  docker images --format '{{.Repository}}:{{.Tag}}' | grep -v '<none>' | sort -u > "$IMG_DIR/IMAGES.txt" || true
  IMG_ARGS=()
  while IFS= read -r tag; do
    [[ -z "$tag" ]] && continue
    IMG_ARGS+=("$tag")
  done < "$IMG_DIR/IMAGES.txt"
  if [[ ${#IMG_ARGS[@]} -gt 0 ]]; then
    if docker save -o "$IMG_DIR/mossdock-images.tar" "${IMG_ARGS[@]}"; then
      echo "  docker images (${#IMG_ARGS[@]} refs) → $(du -h "$IMG_DIR/mossdock-images.tar" | cut -f1)"
    else
      echo "WARN: docker images export failed" | tee -a "$DEST/WARNINGS.txt"
    fi
  fi
fi

COUNT=$(wc -l < "$MANIFEST" | tr -d ' ')
cat > "$DEST/README.txt" <<EOF
全机文明备份 — $(date '+%Y-%m-%d %H:%M:%S %Z')
源机器: $(hostname)
源用户: $HOME_DIR

这是本机全机备份（首次 2026-12-23，此后按需刷新）的原始数据快照，
包含未脱敏的 AI 登录态/密钥，只应留在 NAS，禁止 git add / 上传 / 公开分享。

内容：${COUNT} 个顶层路径（见 MANIFEST.txt）
- .dsh/sessions：DSH 会话原文（zstd jsonl）
- .dsh/bot/workspace：Chief 等 Bot 的工作区文件
- .codex：Codex CLI 会话/索引/登录态
- .cc-switch / .codex-chatgpt-web / Claude-3p / Codex*：各 AI 客户端配置
- .openviking / .mnemon / .hindsight：AI 记忆
- Zotero / Documents / Pictures：个人资料
- 整份 ~/Library（Keychains、Messages、Safari、Containers、Caches 等）与 ~/Applications、~/go
- /Applications 整份（Applications/，ditto；含只能离线迁移的 App）
- system/：/Library/LaunchDaemons、LaunchAgents、PrivilegedHelperTools、/Library/Application Support（除 Apple 资产）、/Library/Preferences、/Library/Tailscale、/Library/Filesystems/macfuse.fs、/Library/Extensions、/Library/Keychains、/Library/Google、/usr/local、/opt、/Users/Shared、/etc/hosts（系统级自装件；用 sudo 恢复）
- Docker 镜像 tar（docker-images/mossdock-images.tar + IMAGES.txt）与全部 Docker 卷（docker-volumes/，数量见目录）
- DS Bot 手机 relay：stacks/dsbot-relay（含 node_modules）与数据卷 mossdock-edge_relay-data
- Library/LaunchAgents：自启脚本

恢复：新 Mac 挂好 NAS 并 clone 仓库后运行
  bash install/deploy_new_mac.sh --apply
它按 install/apps.tsv 装 App、恢复 home/ 与整份 Library（Keychains/Caches 除外）、
用 sudo 恢复 system/ 里的系统自装件、补仓库密钥、加载 docker-images 并恢复 Docker 卷，
再启动全部服务。详见仓库 AI_START_HERE.md
与 docs/DEPLOY_NEW_MACHINE.md；细节矩阵见 docs/RESTORE_MATRIX.md。
EOF

echo "完成。大小："
du -sh "$DEST"
echo "清单：$MANIFEST ($COUNT 项)"
