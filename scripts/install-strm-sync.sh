#!/bin/bash
# 安装 / 卸载 strm 自动同步（launchd LaunchAgent + Docker）
#
#   bash scripts/install-strm-sync.sh            # 安装（每天 04:17、16:17）
#   bash scripts/install-strm-sync.sh --now      # 安装并立即跑一次
#   bash scripts/install-strm-sync.sh --uninstall
#
# 为什么用 Docker：macOS 的 TCC 不允许后台任务读 ~/Documents 或写 /Volumes/NAS，
# 直接跑会报 Operation not permitted。Docker Desktop 有这些权限，所以任务在容器里跑：
#   /Volumes/NAS 原样挂进容器（路径不变），脚本副本放 ~/Library/Application Support/mossdock-strm。
# 前置：Docker Desktop 必须在运行（它是登录项）。
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LABEL="com.mossdock.strmsync"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
RUNTIME="$HOME/Library/Application Support/mossdock-strm"
LOG="$HOME/Library/Logs/mossdock-strm-sync.log"
DOCKER="$(command -v docker || echo /Users/a997/.docker/bin/docker)"
IMAGE="python:3.12-alpine"

if [[ "${1:-}" == "--uninstall" ]]; then
  launchctl unload "$PLIST" 2>/dev/null || true
  rm -f "$PLIST"
  echo "已卸载 $LABEL"
  exit 0
fi

mkdir -p "$RUNTIME/bin" "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
cp "$ROOT/scripts/strm_sync.py" "$RUNTIME/bin/strm_sync.py"
cp "$ROOT/scripts/strm_jellyfin_mirror.py" "$RUNTIME/bin/strm_jellyfin_mirror.py"
cp "$ROOT/site.json" "$RUNTIME/site.json"
chmod +x "$RUNTIME/bin/strm_sync.py"

cat > "$PLIST" <<PLISTEOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>$LABEL</string>
    <key>ProgramArguments</key>
    <array>
        <string>$DOCKER</string>
        <string>run</string><string>--rm</string>
        <string>--add-host</string><string>host.docker.internal:host-gateway</string>
        <string>-e</string><string>STRM_MCP_HOST=host.docker.internal</string>
        <string>-v</string><string>/Volumes/NAS:/Volumes/NAS</string>
        <string>-v</string><string>$RUNTIME:/app</string>
        <string>-w</string><string>/app</string>
        <string>$IMAGE</string>
        <string>/bin/sh</string><string>-c</string>
        <string>python /app/bin/strm_sync.py &amp;&amp; python /app/bin/strm_jellyfin_mirror.py</string>
    </array>
    <key>StartCalendarInterval</key>
    <array>
        <dict><key>Hour</key><integer>4</integer><key>Minute</key><integer>17</integer></dict>
        <dict><key>Hour</key><integer>16</integer><key>Minute</key><integer>17</integer></dict>
    </array>
    <key>RunAtLoad</key><false/>
    <key>StandardOutPath</key><string>$LOG</string>
    <key>StandardErrorPath</key><string>$LOG</string>
    <key>ProcessType</key><string>Background</string>
</dict>
</plist>
PLISTEOF

launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
echo "已安装 $LABEL"
echo "运行方式: docker ($IMAGE) 每天 04:17 / 16:17"
echo "日志: $LOG"

if [[ "${1:-}" == "--now" ]]; then
  launchctl start "$LABEL"
  echo "已触发一次"
fi
