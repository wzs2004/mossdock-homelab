#!/usr/bin/env bash
# 把本机 Mnemon 记忆（runtime + documents）与 DS Bot 记忆导出为 homelab 的文本快照。
# 只读本机源目录，写仓库 memory/；不碰 key / token / 会话记录（~/.dsh/sessions 不在范围内）。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${1:-$ROOT/memory}"
MNEMON_SRC="${MNEMON_HOME:-$HOME/.mnemon}"
BOT_SRC="${DSH_BOT_MEMORY:-$HOME/.dsh/bot/memory}"

if [[ ! -d "$MNEMON_SRC/runtime" || ! -d "$MNEMON_SRC/documents" || ! -d "$BOT_SRC" ]]; then
  echo "找不到记忆源：$MNEMON_SRC/{runtime,documents} 或 $BOT_SRC" >&2
  exit 1
fi

TMP="$(mktemp -d "${TMPDIR:-/tmp}/memory-snapshot.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/mnemon" "$TMP/dsbot"
rsync -a --no-specials --exclude='.DS_Store' "$MNEMON_SRC/runtime/" "$TMP/mnemon/runtime/"
rsync -a --no-specials --exclude='.DS_Store' "$MNEMON_SRC/documents/" "$TMP/mnemon/documents/"
rsync -a --no-specials --exclude='.DS_Store' "$BOT_SRC/" "$TMP/dsbot/"

python3 - "$TMP" "$DEST" <<'PY'
import datetime, hashlib, json, os, sys
from pathlib import Path

tmp = Path(sys.argv[1])
dest = Path(sys.argv[2])

def tree_info(path):
    files = sorted(p for p in path.rglob('*') if p.is_file() and not p.is_symlink())
    digest = hashlib.sha256()
    total = 0
    for p in files:
        rel = p.relative_to(path).as_posix()
        data = p.read_bytes()
        total += len(data)
        digest.update(rel.encode('utf-8') + b'\0' + hashlib.sha256(data).digest() + b'\n')
    return {'files': len(files), 'bytes': total, 'treeSha256': digest.hexdigest()}

manifest = {
    'schema': 'mossdock-memory-snapshot/v1',
    'createdAt': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
    'source': '~/ .mnemon/runtime + .mnemon/documents + .dsh/bot/memory（运行时文本副本）',
    'components': {
        'mnemon-runtime': tree_info(tmp / 'mnemon' / 'runtime'),
        'mnemon-documents': tree_info(tmp / 'mnemon' / 'documents'),
        'dsbot-memory': tree_info(tmp / 'dsbot'),
    },
    'excludedFromRepo': [
        '~/.openviking（旧 OpenViking provider 的遗留 pending 队列，含隐私内容）',
        '~/.hindsight（云端 Hindsight 的诊断/日志，不含页面库）',
        '~/.dsh/sessions、~/.dsh/bot/{secrets.json,*.sqlite,ledger}（会话记录与密钥，原始文件仍在 NAS 全量备份）',
    ],
    'import': 'bash install/restore_memory.sh --dry-run 后 --apply（只用于新机/空记忆；已有记忆会先备份）',
}
(tmp / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
for k, v in manifest['components'].items():
    print(f"{k}: {v['files']} files, {v['bytes']} bytes")
print(f"createdAt: {manifest['createdAt']}")
PY

mkdir -p "$DEST"
rsync -a --delete "$TMP/mnemon/" "$DEST/mnemon/"
rsync -a --delete "$TMP/dsbot/" "$DEST/dsbot/"
cp "$TMP/manifest.json" "$DEST/manifest.json"
echo "已导出记忆快照 → $DEST"
