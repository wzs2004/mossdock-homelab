#!/bin/zsh
# IPv6 WebDAV 全栈自检：relay → Caddy → rclone，以及 Caddyfile 挂载是否还在
D="/Users/a997/Library/Application Support/Mossdock IPv6"
LOG="$D/health.log"
ts() { date '+%F %T'; }

# 1) Caddy 容器里能否看到配置（单文件挂载掉了会表现为目录为空）
if ! ${DOCKER:-$(command -v docker || echo $HOME/.docker/bin/docker)} exec mossdock-ipv6-https test -f /etc/caddy/Caddyfile 2>/dev/null; then
  printf '%s caddy config MISSING -> recreating\n' "$(ts)" >> "$LOG"
  ${DOCKER:-$(command -v docker || echo $HOME/.docker/bin/docker)} restart mossdock-ipv6-https >/dev/null 2>&1
  sleep 6
fi

# 2) relay → Caddy 的本地通路（应返回 401）
code=$(/usr/bin/curl -sk -o /dev/null -w '%{http_code}' -m 8 --resolve "dav6.mossdock.autos:443:[::1]" https://dav6.mossdock.autos/ 2>/dev/null)
if [[ "$code" != "401" && "$code" != "207" && "$code" != "200" ]]; then
  printf '%s relay health=%s -> restart relay\n' "$(ts)" "$code" >> "$LOG"
  /bin/launchctl kickstart -k gui/$(id -u)/local.mossdock.ipv6-relay
  sleep 3
  code=$(/usr/bin/curl -sk -o /dev/null -w '%{http_code}' -m 8 --resolve "dav6.mossdock.autos:443:[::1]" https://dav6.mossdock.autos/ 2>/dev/null)
fi

# 3) rclone WebDAV 后端是否活着（容器内直连应 401）
rc=$(${DOCKER:-$(command -v docker || echo $HOME/.docker/bin/docker)} exec mossdock-ipv6-https wget -q -S -O /dev/null http://mossdock-webdav:8080/ 2>&1 | grep -c "401")
if (( rc < 1 )); then
  printf '%s rclone backend unreachable -> restart webdav\n' "$(ts)" >> "$LOG"
  ${DOCKER:-$(command -v docker || echo $HOME/.docker/bin/docker)} restart mossdock-webdav >/dev/null 2>&1
fi

printf '%s ok relay=%s stack=up\n' "$(ts)" "$code" >> "$LOG"
