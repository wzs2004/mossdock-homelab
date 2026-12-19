#!/bin/bash
# 新电脑一键准备：依赖检查 → site.local.json → 渲染配置 → 安装 DSH agent 配置。
# 用法: bash install/bootstrap.sh
# 不处理：密钥（见 docs/SECRETS.md）、NAS 数据恢复（见 docs/BACKUP.md）。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
say() { printf '\n==> %s\n' "$*"; }

say "检查基础依赖"
command -v python3 >/dev/null || { echo "缺少 python3：xcode-select --install"; exit 1; }

say "准备 site.local.json（本机密钥，不进 git）"
if [ ! -f site.local.json ]; then
  cp site.local.example.json site.local.json
  python3 - <<'PY'
import json, pathlib, secrets
p = pathlib.Path('site.local.json')
d = json.loads(p.read_text())
d.setdefault('play', {})['path_secret'] = secrets.token_hex(8)
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
PY
  echo "已生成 site.local.json（play secret 随机）。要沿用旧播放链接就改成旧值。"
fi

say "渲染配置"
python3 scripts/render.py

say "安装 DSH agent 配置（全局协议 + 技能）"
mkdir -p "$HOME/.dsh" "$HOME/.agents/skills"
backup_if_real() {  # 已有真实文件/目录先备份，再换成符号链接
  if [ -e "$1" ] && [ ! -L "$1" ]; then
    mv "$1" "$1.bak-$(date +%Y%m%d%H%M%S)"
    echo "   已备份旧文件: $1"
  fi
}
backup_if_real "$HOME/.dsh/AGENTS.md"
ln -sfn "$ROOT/agent/AGENTS.md" "$HOME/.dsh/AGENTS.md"
backup_if_real "$HOME/.dsh/USER-PROFILE.md"
ln -sfn "$ROOT/agent/USER-PROFILE.md" "$HOME/.dsh/USER-PROFILE.md"
backup_if_real "$HOME/.dsh/profile-log.md"
ln -sfn "$ROOT/agent/profile-log.md" "$HOME/.dsh/profile-log.md"
backup_if_real "$HOME/.dsh/homelab"
ln -sfn "$ROOT" "$HOME/.dsh/homelab"
for s in "$ROOT"/skills/*/; do
  [ -f "$s/SKILL.md" ] || continue
  dest="$HOME/.agents/skills/$(basename "$s")"
  backup_if_real "$dest"
  ln -sfn "${s%/}" "$dest"
  echo "   skill: $(basename "$s")"
done
echo "   全局协议 -> ~/.dsh/AGENTS.md；画像 -> ~/.dsh/USER-PROFILE.md；仓库 -> ~/.dsh/homelab（都是符号链接，改仓库即生效）"

say "检查 Docker"
if ! command -v docker >/dev/null; then
  echo "缺少 Docker Desktop：https://www.docker.com/products/docker-desktop/ 安装后再跑一次"
elif ! (docker compose version >/dev/null 2>&1 || docker-compose version >/dev/null 2>&1); then
  echo "Docker 已安装但 compose 不可用：启动 Docker Desktop 后重跑"
else
  echo "docker + compose 就绪"
fi

cat <<'NEXT'

下一步（密钥与数据必须人工处理，一步都不能省）：
  1. 按 docs/SECRETS.md 填 stacks/*/.env（从各自 .env.example 复制）
  2. 挂载 NAS 到 site.json 的 nas_root，按 docs/BACKUP.md 恢复数据
  3. bash scripts/deploy.sh
NEXT