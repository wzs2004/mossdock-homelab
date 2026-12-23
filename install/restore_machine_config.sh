#!/usr/bin/env bash
# restore_machine_config.sh — 把 machine/config-backup 的脱敏快照按清单还原到当前 HOME。
#
# 安全约束：
#   * 默认 dry-run，只打印将写入/跳过/拒绝的项；--apply 才落盘。
#   * 覆盖已有文件前先备份到 ~/Library/Application Support/machine-config-restore/backups/<ts>/。
#   * 目标文件里若有疑似明文密钥（sk-/eyJ... 等），除非显式 --force，否则拒绝覆盖。
#   * 快照里的 <REDACTED:NAME> 需要 --secrets 文件（仓库外，NAME=value）来填；
#     <REDACTED>（旧机 hash 等）无法命名，需人工补，或 --apply --allow-placeholders 先接受占位符。
#   * 不会执行 launchctl load；不会写快照里的 README/参考文件，只写 restore-manifest.tsv 的行。
#
# 用法:
#   bash install/restore_machine_config.sh                         # dry-run
#   bash install/restore_machine_config.sh --only shell --apply   # 只还原 shell
#   bash install/restore_machine_config.sh --apply --secrets ~/.config/machine-config-secrets.env
#   bash install/restore_machine_config.sh --apply --allow-placeholders
#
# 选项: --snapshot DIR  --secrets FILE  --only CATEGORY[,CATEGORY|snapshot/path]  --force  --home DIR
# 退出码: 0 成功/仅 dry-run；1 拒绝或出错；2 参数错误；3 apply 遇到未解析占位符且未 --allow-placeholders。

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SNAPSHOT_DIR="$REPO_ROOT/machine/config-backup"
TARGET_HOME="${HOME:-}"
APPLY=0
FORCE=0
ALLOW_PLACEHOLDERS=0
SECRETS_FILE=""
ONLY=""

usage() {
  sed -n '2,21p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --snapshot) [[ $# -ge 2 ]] || { echo "--snapshot 需要目录" >&2; exit 2; }; SNAPSHOT_DIR="$2"; shift 2 ;;
    --snapshot=*) SNAPSHOT_DIR="${1#*=}"; shift ;;
    --secrets) [[ $# -ge 2 ]] || { echo "--secrets 需要文件" >&2; exit 2; }; SECRETS_FILE="$2"; shift 2 ;;
    --secrets=*) SECRETS_FILE="${1#*=}"; shift ;;
    --only) [[ $# -ge 2 ]] || { echo "--only 需要类别或路径" >&2; exit 2; }; ONLY="$2"; shift 2 ;;
    --only=*) ONLY="${1#*=}"; shift ;;
    --home) [[ $# -ge 2 ]] || { echo "--home 需要目录" >&2; exit 2; }; TARGET_HOME="$2"; shift 2 ;;
    --home=*) TARGET_HOME="${1#*=}"; shift ;;
    --apply) APPLY=1; shift ;;
    --dry-run) APPLY=0; shift ;;
    --force) FORCE=1; shift ;;
    --allow-placeholders) ALLOW_PLACEHOLDERS=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "restore_machine_config.sh: 未知参数 $1" >&2; usage >&2; exit 2 ;;
  esac
done

[[ -n "$TARGET_HOME" ]] || { echo "HOME 为空" >&2; exit 2; }
if [[ ! -d "$TARGET_HOME" ]]; then
  echo "目标 HOME 不存在: $TARGET_HOME" >&2
  exit 2
fi

export RESTORE_REPO_ROOT="$REPO_ROOT"
export RESTORE_SNAPSHOT="$SNAPSHOT_DIR"
export RESTORE_HOME="$TARGET_HOME"
export RESTORE_APPLY="$APPLY"
export RESTORE_FORCE="$FORCE"
export RESTORE_ALLOW_PLACEHOLDERS="$ALLOW_PLACEHOLDERS"
export RESTORE_SECRETS_FILE="$SECRETS_FILE"
export RESTORE_ONLY="$ONLY"

exec python3 - <<'PY'
import datetime
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(os.environ["RESTORE_REPO_ROOT"]).resolve()
SNAP = Path(os.environ["RESTORE_SNAPSHOT"]).resolve()
HOME = Path(os.environ["RESTORE_HOME"]).resolve()
APPLY = os.environ["RESTORE_APPLY"] == "1"
FORCE = os.environ["RESTORE_FORCE"] == "1"
ALLOW_PLACEHOLDERS = os.environ["RESTORE_ALLOW_PLACEHOLDERS"] == "1"
SECRETS_FILE = os.environ.get("RESTORE_SECRETS_FILE", "")
ONLY = os.environ.get("RESTORE_ONLY", "")

TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"(?:sk-(?:ant-)?[A-Za-z0-9_\-]{8,}"
    r"|gho_[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{10,}|github_pat_[A-Za-z0-9_]{10,}"
    r"|eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}(?:\.[A-Za-z0-9_\-]+)?"
    r"|xox[baprs]-[A-Za-z0-9\-]{8,}"
    r"|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{20,}|glpat-[A-Za-z0-9_\-]{10,}"
    r"|npm_[A-Za-z0-9]{20,}|pypi-[A-Za-z0-9_\-]{20,}"
    r"|Bearer [A-Za-z0-9_\-\.=]{8,})"
)
NAMED_PH = re.compile(r"<REDACTED:([A-Z0-9_]+)>")
ANY_PH = re.compile(r"<REDACTED:[A-Z0-9_]+>|<REDACTED>")


def die(msg, code=1):
    print(f"restore: {msg}", file=sys.stderr)
    sys.exit(code)


def rel_to_home(p: Path):
    try:
        return "~/" + p.relative_to(HOME).as_posix()
    except Exception:
        return str(p)


# --- Load manifest ---------------------------------------------------------
manifest_p = SNAP / "manifest.json"
tsv_p = SNAP / "restore-manifest.tsv"
if not manifest_p.is_file() or not tsv_p.is_file():
    die(f"快照不完整（缺 manifest.json 或 restore-manifest.tsv）: {SNAP}")

try:
    import json

    manifest = json.loads(manifest_p.read_text(encoding="utf-8"))
except Exception as exc:
    die(f"manifest.json 无法解析: {exc}")

source_home = str(manifest.get("source_home") or "")
rows = []
for i, line in enumerate(tsv_p.read_text(encoding="utf-8").splitlines(), 1):
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    parts = line.split("\t")
    if len(parts) != 4:
        die(f"restore-manifest.tsv 第 {i} 行不是 4 列")
    rows.append(tuple(parts))

if ONLY:
    tokens = [t.strip() for t in ONLY.split(",") if t.strip()]
    def matches(row):
        snap_rel, dest_rel, _mode, cat = row
        for t in tokens:
            if t == cat or t == snap_rel or t == dest_rel or snap_rel.startswith(t):
                return True
        return False
    rows = [r for r in rows if matches(r)]
    if not rows:
        die(f"--only {ONLY!r} 没有匹配任何清单行")
else:
    tokens = []

# Validate dest_rel: relative, no traversal, not absolute
for snap_rel, dest_rel, mode_s, cat in rows:
    if dest_rel.startswith("/") or ".." in Path(dest_rel).parts or dest_rel in ("", "."):
        die(f"清单里的目标路径不安全: {dest_rel!r}")
    if not (SNAP / snap_rel).is_file():
        die(f"快照缺文件: {snap_rel}")

# --- Optional secrets file -------------------------------------------------
secrets = {}
if SECRETS_FILE:
    sp = Path(SECRETS_FILE).expanduser()
    try:
        sp_real = sp.resolve(strict=True)
    except Exception:
        die(f"--secrets 文件不存在: {sp}")
    try:
        if os.path.commonpath([str(REPO), str(sp_real)]) == str(REPO):
            die("--secrets 文件不能放在仓库目录里（明文密钥禁止入库）；请放到仓库外，例如 ~/.config/machine-config-secrets.env")
    except ValueError:
        pass
    if not sp_real.is_file():
        die(f"--secrets 不是普通文件: {sp}")
    mode_bits = sp_real.stat().st_mode & 0o777
    if mode_bits & 0o077:
        print(f"restore: 警告：{sp} 权限 {oct(mode_bits)[2:]} 对 group/other 可读，建议 chmod 600", file=sys.stderr)
    try:
        for lineno, raw in enumerate(sp_real.read_text(encoding="utf-8").splitlines(), 1):
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("export "):
                s = s[7:].lstrip()
            if "=" not in s:
                die(f"--secrets 第 {lineno} 行不是 NAME=value 形式")
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip()
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k):
                die(f"--secrets 第 {lineno} 行变量名不合法")
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                q = v[0]
                v = v[1:-1]
                if q == '"':
                    v = v.replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"').replace("\\\\", "\\")
            elif " #" in v:
                v = v.split(" #", 1)[0].rstrip()
            secrets[k] = v
    except SystemExit:
        raise
    except Exception as exc:
        die(f"--secrets 读取失败: {exc}")
    known = set(NAMED_PH.findall(tsv_p.read_text(encoding="utf-8")))  # placeholder text rarely in tsv; below we collect from files
    all_ph = set()
    for snap_rel, *_ in rows:
        all_ph.update(NAMED_PH.findall((SNAP / snap_rel).read_text(encoding="utf-8", errors="replace")))
    unused = sorted(set(secrets) - all_ph)
    if unused:
        print(f"restore: 提示：secrets 有 {len(unused)} 个条目在选中文件里没用到: {', '.join(unused[:12])}{' …' if len(unused) > 12 else ''}")

# --- Build plan -------------------------------------------------------------
plan = []  # dict(snap, dest, text, mode, unresolved_names, generic_count, action)
all_unresolved_names = set()
generic_hits = []
snapshot_leak = []

for snap_rel, dest_rel, mode_s, cat in rows:
    raw = (SNAP / snap_rel).read_text(encoding="utf-8", errors="replace")
    # Never restore a snapshot that itself contains raw token-shaped secrets.
    if TOKEN_RE.search(raw):
        snapshot_leak.append(snap_rel)
    text = raw
    if source_home and source_home != str(HOME):
        text = text.replace(source_home, str(HOME))
    # Substitute named placeholders only; unknown ones stay visible.
    def sub(m):
        name = m.group(1)
        if name in secrets:
            return secrets[name]
        all_unresolved_names.add(name)
        return m.group(0)
    text = NAMED_PH.sub(sub, text)
    unresolved = sorted(set(NAMED_PH.findall(text)))
    generic_count = text.count("<REDACTED>")
    if generic_count:
        generic_hits.append((dest_rel, generic_count))
    try:
        mode = int(mode_s, 8)
    except Exception:
        mode = 0o644
    target = HOME / dest_rel
    plan.append({
        "snap": snap_rel, "dest_rel": dest_rel, "target": target,
        "text": text, "mode": mode, "unresolved": unresolved,
        "generic": generic_count, "category": cat,
    })

if snapshot_leak:
    die("快照本身含有明文密钥样式的值，拒绝恢复；先运行备份脚本的密钥扫描/重新生成快照: " + ", ".join(snapshot_leak[:10]), 1)

# Refusals / state per target (do not print secret values)
refusals = []
states = []
for p in plan:
    t = p["target"]
    state = "write"
    if t.is_symlink():
        refusals.append((p, "目标是符号链接，请手工处理"))
        state = "refuse"
    elif t.exists() and not t.is_file():
        refusals.append((p, "目标已存在但不是普通文件"))
        state = "refuse"
    else:
        old = None
        if t.is_file():
            old = t.read_bytes()
        new = p["text"].encode("utf-8")
        if t.is_file() and old == new and (t.stat().st_mode & 0o777) == p["mode"]:
            state = "same"
        elif t.is_file() and TOKEN_RE.search(old.decode("utf-8", errors="replace")) and not FORCE:
            refusals.append((p, "目标文件里已有疑似明文密钥（未脱敏）；拒绝覆盖（先备份/确认，或加 --force）"))
            state = "refuse"
        elif t.is_file() and old != new:
            state = "overwrite"
    p["state"] = state

unresolved_total = sum(len(p["unresolved"]) for p in plan) + sum(g for _, g in generic_hits)

# --- Print plan (dry-run or pre-apply) --------------------------------------
print(f"snapshot : {SNAP}")
print(f"home     : {HOME}   (snapshot source_home: {source_home or '?'})")
print(f"mode     : {'APPLY' if APPLY else 'DRY-RUN (不会写任何文件；加 --apply 才落盘)'}")
if ONLY:
    print(f"only     : {ONLY}")
print("")

counts = {"write": 0, "overwrite": 0, "same": 0, "refuse": 0}
for p in plan:
    state = p["state"]
    counts[state] += 1
    label = {"write": "WOULD WRITE" if not APPLY else "WRITE",
             "overwrite": "WOULD OVERWRITE" if not APPLY else "OVERWRITE",
             "same": "UNCHANGED", "refuse": "REFUSE"}[state]
    extra = []
    if p["unresolved"]:
        extra.append(f"{len(p['unresolved'])} 个命名占位符未填")
    if p["generic"]:
        extra.append(f"{p['generic']} 个通用 <REDACTED>")
    suffix = ("   <-- " + "; ".join(extra)) if extra else ""
    print(f"[{label:15s}] {p['snap']}  ->  {rel_to_home(p['target'])}{suffix}")

for p, reason in refusals:
    print(f"\nREFUSE: {rel_to_home(p['target'])}: {reason}", file=sys.stderr)

print("")
print(f"summary: {counts['write']} new, {counts['overwrite']} overwrite, {counts['same']} unchanged, {counts['refuse']} refused")
if all_unresolved_names:
    print(f"未填的命名占位符（{len(all_unresolved_names)} 个）: {', '.join(sorted(all_unresolved_names))}")
if generic_hits:
    print(f"通用 <REDACTED> 占位符（{sum(g for _, g in generic_hits)} 处，无法按名填）: " +
          ", ".join(f"{d}({n})" for d, n in generic_hits))

if refusals:
    die("有被拒绝的目标；未写入任何文件。" if not APPLY else "有被拒绝的目标；未写入任何文件。", 1)

# apply-only gates
if APPLY:
    if unresolved_total and not ALLOW_PLACEHOLDERS:
        print(f"\nrestore: 还有 {unresolved_total} 处未解析占位符，拒绝 --apply。"
              f"\n  先按 machine/config-backup/restore-secrets.template 生成仓库外 secrets 文件并填值；"
              f"\n  旧机 hash 类 <REDACTED> 需人工替换，或显式加 --allow-placeholders 先接受占位符。", file=sys.stderr)
        sys.exit(3)

    to_write = [p for p in plan if p["state"] in ("write", "overwrite")]
    existing = [p for p in to_write if p["target"].is_file()]
    backup_root = None
    if existing:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        base = HOME / "Library/Application Support/machine-config-restore/backups"
        backup_root = base / stamp
        n = 2
        while backup_root.exists():
            backup_root = base / f"{stamp}-{n}"
            n += 1
        backup_root.mkdir(parents=True, exist_ok=False)
        bm = ["# dest_rel\tbackup_rel\tmode"]
        for p in existing:
            rel = Path(p["dest_rel"])
            dst = backup_root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p["target"], dst)
            bm.append(f"{p['dest_rel']}\t{rel.as_posix()}\t{oct(p['mode'])[2:]}")
        (backup_root / "backup-manifest.tsv").write_text("\n".join(bm) + "\n", encoding="utf-8")

    written = 0
    for p in to_write:
        t = p["target"]
        t.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".machine-config-restore.", dir=str(t.parent))
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(p["text"].encode("utf-8"))
            os.chmod(tmp_name, p["mode"])
            os.replace(tmp_name, t)
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise
        written += 1

    print(f"\nAPPLY OK: wrote {written} file(s); {counts['same']} already identical; backups: {backup_root if backup_root else 'none'}")
    if backup_root:
        print(f"  备份清单: {backup_root / 'backup-manifest.tsv'}")
    if unresolved_total:
        print(f"  注意：仍有 {unresolved_total} 处未解析占位符已写入；补齐前相关程序可能无法启动。")
    la = sum(1 for p in to_write if p["category"] == "launch-agents")
    if la:
        print(f"  LaunchAgents: 写了 {la} 个 plist（未执行 launchctl）。确认路径后按需 launchctl bootstrap gui/$UID ~/Library/LaunchAgents/<name>.plist")
    print("  下一步: 重新登录或重启相关 App；密钥从原机/密码管理器补填到仓库外的真实配置，不要写进本仓库。")
else:
    print("\n(dry-run: 没有写任何文件)")
PY
