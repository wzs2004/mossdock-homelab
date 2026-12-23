#!/usr/bin/env bash
# backup_machine_config.sh — 生成脱敏后的本机配置快照（默认 machine/config-backup）。
#
# 只读取本机配置；不会修改任何原始配置。写入前会在 staging 目录里做密钥扫描，
# 扫描不通过就放弃发布，不覆盖旧快照。
#
# 用法:
#   bash scripts/backup_machine_config.sh            # 生成 / 刷新快照
#   bash scripts/backup_machine_config.sh --scan-only # 只扫描已发布的快照
#   bash scripts/backup_machine_config.sh --out /tmp/x --home /Users/me
#
# 退出码: 0 成功；1 扫描发现疑似明文密钥 / 生成失败；2 参数错误。

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="$REPO_ROOT/machine/config-backup"
TARGET_HOME="${HOME:-}"
SCAN_ONLY=0

usage() {
  sed -n '2,14p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --out) [[ $# -ge 2 ]] || { echo "--out 需要一个目录参数" >&2; exit 2; }; OUT_DIR="$2"; shift 2 ;;
    --out=*) OUT_DIR="${1#*=}"; shift ;;
    --home) [[ $# -ge 2 ]] || { echo "--home 需要一个目录参数" >&2; exit 2; }; TARGET_HOME="$2"; shift 2 ;;
    --home=*) TARGET_HOME="${1#*=}"; shift ;;
    --scan-only) SCAN_ONLY=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "backup_machine_config.sh: 未知参数 $1" >&2; usage >&2; exit 2 ;;
  esac
done

[[ -n "$TARGET_HOME" && -d "$TARGET_HOME" ]] || { echo "HOME 目录不存在: $TARGET_HOME" >&2; exit 2; }

export BACKUP_REPO_ROOT="$REPO_ROOT"
export BACKUP_OUT_DIR="$OUT_DIR"
export BACKUP_TARGET_HOME="$TARGET_HOME"
export BACKUP_SCAN_ONLY="$SCAN_ONLY"

exec python3 - <<'PY'
import datetime
import json
import os
import plistlib
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(os.environ["BACKUP_REPO_ROOT"])
OUT = Path(os.environ["BACKUP_OUT_DIR"])
HOME = Path(os.path.expanduser(os.environ["BACKUP_TARGET_HOME"]))
SCAN_ONLY = os.environ.get("BACKUP_SCAN_ONLY") == "1"
TODAY = datetime.date.today().isoformat()

# ---------------------------------------------------------------------------
# Secret patterns / redaction
# ---------------------------------------------------------------------------

TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"(?:sk-(?:ant-)?[A-Za-z0-9_\-]{8,}"
    r"|[a-z0-9]{1,8}_sk_[A-Za-z0-9_\-]{10,}"
    r"|gho_[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{10,}|github_pat_[A-Za-z0-9_]{10,}"
    r"|eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}(?:\.[A-Za-z0-9_\-]+)?"
    r"|xox[baprs]-[A-Za-z0-9\-]{8,}"
    r"|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{20,}|glpat-[A-Za-z0-9_\-]{10,}"
    r"|npm_[A-Za-z0-9]{20,}|pypi-[A-Za-z0-9_\-]{20,}"
    r"|Bearer [A-Za-z0-9_\-\.=]{8,})"
)
HEX_RE = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{32,}(?![0-9A-Fa-f])")
SENSITIVE_LINE_RE = re.compile(
    r"^(\s*(?:-\s*)?(?:export\s+)?)([\"']?)([A-Za-z_][A-Za-z0-9_\-]*)\2(\s*[:=]\s*)(.*)$"
)


def snake(s: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", s)
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", s)
    return s.strip("_").upper()


def is_sensitive_key(key) -> bool:
    k = str(key).strip().lower()
    if not k:
        return False
    if k.endswith("env") or "envvar" in k:
        return False
    if k.endswith("path") or k.endswith("file") or k.endswith("filepath"):
        return False
    if k in {"token_count", "tokenizer", "tokens", "maxtokens", "max_tokens", "contextwindow"}:
        return False
    if any(s in k for s in ("password", "passwd", "secret", "credential", "cookie", "authorization")):
        return True
    if k == "token" or k.endswith("token") or k.startswith("token"):
        return True
    if "apikey" in k or "api_key" in k or "api-key" in k or k in {
        "accesskey", "access_key", "privatekey", "private_key",
        "encryptionkey", "encryption_key",
    }:
        return True
    if "session" in k and (k.startswith("x-") or "header" in k):
        return True
    if k in {"tunnelid", "tunnel_id", "x-opencode-session"}:
        return True
    if "bearer" in k:
        return True
    return False


class Redactor:
    """Deterministic, named placeholders. Same (prefix,key,value) reuses a name;
    a different value under the same generated name gets a numeric suffix."""

    def __init__(self):
        self.values = {}  # placeholder name -> original value (never written out)

    def named(self, prefix: str, key: str, original: str) -> str:
        name = snake(f"{prefix}_{key}") if prefix else snake(key)
        if not name:
            name = "SECRET"
        base, i = name, 2
        while name in self.values and self.values[name] != original:
            name = f"{base}_{i}"
            i += 1
        self.values[name] = original
        return f"<REDACTED:{name}>"

    def placeholder_names(self):
        return sorted(self.values)


RED = Redactor()


def redact_text(text: str, prefix: str) -> str:
    lines = text.splitlines(keepends=True)
    out = []
    for line in lines:
        ending = "\n" if line.endswith("\n") else ""
        body = line[:-1] if ending else line
        m = SENSITIVE_LINE_RE.match(body)
        if m and is_sensitive_key(m.group(3)):
            lead, quote, key, assign, rest = m.groups()
            val = rest.strip()
            if val not in ("", "null", "None", "~", "''", '""', "[]", "{}") and not val.startswith("<REDACTED"):
                ph = RED.named(prefix, key, val)
                if len(val) >= 2 and val[0] in "\"'" and val[-1] == val[0]:
                    body = f"{lead}{quote}{key}{quote}{assign}{val[0]}{ph}{val[0]}"
                else:
                    body = f"{lead}{quote}{key}{quote}{assign}{ph}"
                out.append(body + ending)
                continue
        body = TOKEN_RE.sub(lambda mm: RED.named(prefix, "TOKEN", mm.group(0)), body)
        body = HEX_RE.sub("<REDACTED>", body)
        out.append(body + ending)
    return "".join(out)


def redact_string_value(s: str, prefix: str, key: str = "") -> str:
    if s.strip().startswith("<REDACTED"):
        return s
    stripped = s.strip()
    if len(stripped) >= 32 and re.fullmatch(r"[0-9A-Fa-f]{32,}", stripped):
        return "<REDACTED>"
    if "\n" in s:
        return redact_text(s, prefix)
    return TOKEN_RE.sub(lambda mm: RED.named(prefix, key or "TOKEN", mm.group(0)), s)


def redact_obj(obj, prefix: str, parent_key: str = ""):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if isinstance(v, str) and v.strip() and is_sensitive_key(k):
                out[k] = RED.named(prefix, k, v)
            else:
                out[k] = redact_obj(v, prefix, str(k))
        return out
    if isinstance(obj, list):
        return [redact_obj(v, prefix, parent_key) for v in obj]
    if isinstance(obj, str):
        return redact_string_value(obj, prefix, parent_key)
    return obj


def json_for_snapshot(obj) -> str:
    # Placeholders contain '<' '>' which json.dumps keeps as-is (not HTML-escaping).
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


# ---------------------------------------------------------------------------
# Secret scan (run against the staging tree before publishing)
# ---------------------------------------------------------------------------

def walk_strings(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk_strings(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk_strings(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        yield path, obj


def scan_snapshot(root: Path):
    findings = []
    files = sorted(p for p in root.rglob("*") if p.is_file())
    for p in files:
        rel = p.relative_to(root).as_posix()
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception as exc:  # pragma: no cover
            findings.append((rel, 0, f"unreadable: {exc}"))
            continue
        for m in TOKEN_RE.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            findings.append((rel, line, "token-pattern"))
        # key: value style leaks (TOML/YAML/shell/plist-ish text).
        # JSON is checked structurally below, so skip its line form here.
        if p.suffix != ".json":
            for i, line in enumerate(text.splitlines(), 1):
                m = SENSITIVE_LINE_RE.match(line)
                if not m or not is_sensitive_key(m.group(3)):
                    continue
                val = m.group(5).strip().rstrip(",")
                if val in ("", "null", "None", "~", "''", '""', "[]", "{}"):
                    continue
                if val.lstrip("\"'").startswith("<REDACTED"):
                    continue
                findings.append((rel, i, f"sensitive-key-value ({m.group(3)})"))
        if p.suffix == ".json":
            try:
                data = json.loads(text)
            except Exception:
                data = None
            if data is not None:
                for path, s in walk_strings(data):
                    leaf = re.split(r"[.\[]", path)[-1]
                    if is_sensitive_key(leaf) and s.strip() and not s.lstrip().startswith("<REDACTED"):
                        findings.append((rel, 0, f"sensitive-json-key ({path})"))
                    elif TOKEN_RE.search(s):
                        findings.append((rel, 0, f"token-in-json ({path})"))
                    elif re.fullmatch(r"[0-9A-Fa-f]{32,}", s.strip()):
                        findings.append((rel, 0, f"long-hex-in-json ({path})"))
    return findings, len(files)


# ---------------------------------------------------------------------------
# Generation helpers
# ---------------------------------------------------------------------------

MISSING = []  # home-relative paths that were absent (optional sources)
RESTORE_ROWS = []  # (snapshot_rel, dest_rel, mode_str, category)
CATEGORY_FILES = {}


def ensure_dir(path: Path):
    path.mkdir(parents=True, exist_ok=True)


WRITE_ROOT = None  # set to the staging dir once it exists; never write into OUT before the swap


def write_file(rel: str, data, mode: int = 0o644):
    if WRITE_ROOT is None:
        raise RuntimeError("write_file called before staging dir is ready")
    p = WRITE_ROOT / rel
    ensure_dir(p.parent)
    if isinstance(data, str):
        data = data.encode("utf-8")
    p.write_bytes(data)
    os.chmod(p, mode)
    return p


def copy_restorable(src: Path, snap_rel: str, dest_rel: str, category: str, transform: str):
    """transform: json (string path is parsed), text, plist."""
    if not src.exists():
        MISSING.append(str(src.relative_to(HOME)))
        return None
    mode = stat.S_IMODE(src.stat().st_mode)
    if transform == "plist":
        try:
            data = plistlib.loads(src.read_bytes())
            data = redact_obj(data, f"LAUNCH_AGENT_{snap_rel.rsplit('/', 1)[-1].split('.')[0]}")
            payload = plistlib.dumps(data, fmt=plistlib.FMT_XML, sort_keys=False)
        except Exception:
            payload = redact_text(src.read_text(encoding="utf-8", errors="replace"), "LAUNCH_AGENT").encode("utf-8")
    elif transform == "json":
        raw = src.read_text(encoding="utf-8", errors="replace")
        try:
            obj = json.loads(raw)
        except Exception:
            payload = redact_text(raw, "CONFIG").encode("utf-8")
        else:
            payload = json_for_snapshot(redact_obj(obj, "CONFIG")).encode("utf-8")
    else:
        payload = redact_text(src.read_text(encoding="utf-8", errors="replace"), "CONFIG").encode("utf-8")
    write_file(snap_rel, payload, mode)
    RESTORE_ROWS.append((snap_rel, dest_rel, oct(mode)[2:], category))
    CATEGORY_FILES.setdefault(category, []).append(snap_rel)
    return snap_rel


# ---------------------------------------------------------------------------
# Scan-only mode
# ---------------------------------------------------------------------------

if SCAN_ONLY:
    if not OUT.is_dir():
        print(f"scan: snapshot directory missing: {OUT}", file=sys.stderr)
        sys.exit(1)
    findings, nfiles = scan_snapshot(OUT)
    if findings:
        print(f"scan: FAIL — {len(findings)} finding(s) in {nfiles} files")
        for rel, line, kind in findings[:200]:
            print(f"  {rel}:{line} {kind}")
        sys.exit(1)
    print(f"scan: PASS — {nfiles} files checked, 0 secret patterns found")
    sys.exit(0)

# ---------------------------------------------------------------------------
# Generate into a staging directory
# ---------------------------------------------------------------------------

# Guard: never blow away an arbitrary non-empty directory that is not a snapshot.
if OUT.exists():
    if not OUT.is_dir():
        print(f"refuse: {OUT} exists and is not a directory", file=sys.stderr)
        sys.exit(1)
    if any(OUT.iterdir()) and not (OUT / "manifest.json").is_file():
        print(f"refuse: {OUT} is a non-empty directory without manifest.json; refusing to replace", file=sys.stderr)
        sys.exit(1)

parent = OUT.parent
ensure_dir(parent)
stage = Path(tempfile.mkdtemp(prefix=".config-backup.tmp.", dir=parent))
real_out = OUT
WRITE_ROOT = stage


def stage_write(rel: str, data, mode: int = 0o644):
    p = stage / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf-8")
    p.write_bytes(data)
    os.chmod(p, mode)
    return p


def S(rel: str) -> Path:
    return stage / rel


# --- DSH desktop profile ---------------------------------------------------
dsh_src = HOME / ".dsh/profiles/desktop"
for name, kind in (("package.json", "json"), ("cordis.yml", "text"), ("cordis.patch.yml", "text")):
    p = dsh_src / name
    if not p.exists():
        MISSING.append(f".dsh/profiles/desktop/{name}")
        continue
    if kind == "json":
        obj = json.loads(p.read_text(encoding="utf-8"))
        payload = json_for_snapshot(redact_obj(obj, "DSH"))
    else:
        payload = redact_text(p.read_text(encoding="utf-8"), "DSH")
    write_file(f"dsh/{name}", payload, stat.S_IMODE(p.stat().st_mode))
    RESTORE_ROWS.append((f"dsh/{name}", f".dsh/profiles/desktop/{name}", oct(stat.S_IMODE(p.stat().st_mode))[2:], "dsh"))
    CATEGORY_FILES.setdefault("dsh", []).append(f"dsh/{name}")
dsh_pkg = json.loads((dsh_src / "package.json").read_text(encoding="utf-8"))


# --- CC Switch --------------------------------------------------------------
cc_src = HOME / ".cc-switch"
cc_settings_p = cc_src / "settings.json"
if cc_settings_p.exists():
    obj = json.loads(cc_settings_p.read_text(encoding="utf-8"))
    write_file("cc-switch/settings.json", json_for_snapshot(redact_obj(obj, "CC_SWITCH")), stat.S_IMODE(cc_settings_p.stat().st_mode))
    RESTORE_ROWS.append(("cc-switch/settings.json", ".cc-switch/settings.json", oct(stat.S_IMODE(cc_settings_p.stat().st_mode))[2:], "cc-switch"))
    CATEGORY_FILES.setdefault("cc-switch", []).append("cc-switch/settings.json")
else:
    MISSING.append(".cc-switch/settings.json")

cc_db = cc_src / "cc-switch.db"
providers_out = []
mcp_out = []
providers_count = 0
if cc_db.exists():
    con = sqlite3.connect(f"file:{cc_db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        for row in con.execute("SELECT * FROM providers ORDER BY app_type, sort_index, id"):
            d = dict(row)
            _sid = snake(str(d.get("id", "")))
            pfx = _sid if _sid.startswith("CC_SWITCH_") else "CC_SWITCH_" + _sid
            sc = d.get("settings_config")
            if isinstance(sc, str) and sc.strip():
                try:
                    d["settings_config"] = redact_obj(json.loads(sc), pfx)
                except Exception:
                    d["settings_config"] = redact_text(sc, pfx)
            else:
                d["settings_config"] = None
            mt = d.get("meta")
            if isinstance(mt, str) and mt.strip():
                try:
                    d["meta"] = redact_obj(json.loads(mt), pfx)
                except Exception:
                    d["meta"] = redact_text(mt, pfx)
            else:
                d["meta"] = None
            d["base_urls"] = collect_base_urls(d.get("settings_config")) if "collect_base_urls" in globals() else []
            providers_out.append(d)
        providers_count = len(providers_out)
        con.row_factory = sqlite3.Row
        for row in con.execute("SELECT * FROM mcp_servers ORDER BY id"):
            d = dict(row)
            cfg = d.get("server_config")
            if isinstance(cfg, str) and cfg.strip():
                try:
                    d["server_config"] = redact_obj(json.loads(cfg), "CC_SWITCH_MCP_" + snake(str(d.get("id", ""))))
                except Exception:
                    d["server_config"] = redact_text(cfg, "CC_SWITCH_MCP")
            mcp_out.append(d)
        schema_rows = con.execute(
            "SELECT type, name, sql FROM sqlite_master "
            "WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL ORDER BY type, name"
        ).fetchall()
        schema_sql = "-- CC Switch sqlite schema (structure only, no rows). Generated %s\n" % TODAY
        schema_sql += "-- Source: ~/.cc-switch/cc-switch.db (the .db/.db-wal/.db-shm files themselves are NOT copied).\n\n"
        schema_sql += ";\n\n".join(r["sql"].strip() for r in schema_rows) + ";\n"
        write_file("cc-switch/schema.sql", schema_sql)
    finally:
        con.close()
else:
    MISSING.append(".cc-switch/cc-switch.db")


def collect_base_urls(obj):
    found = []

    def rec(x, kname=""):
        if isinstance(x, dict):
            for k, v in x.items():
                rec(v, str(k))
        elif isinstance(x, list):
            for v in x:
                rec(v, kname)
        elif isinstance(x, str):
            kl = kname.lower().replace("_", "")
            if ("baseurl" in kl or kl == "url") and re.match(r"^https?://", x.strip()) and x.strip() not in found:
                found.append(x.strip())
            for m in re.finditer(r"(?m)^\s*[A-Za-z0-9_]*base_url\s*=\s*[\"']([^\"']+)[\"']", x):
                if m.group(1) not in found:
                    found.append(m.group(1))

    rec(obj)
    return found


def collect_models(obj):
    found = set()

    def rec(x, kname=""):
        if isinstance(x, dict):
            for k, v in x.items():
                kl = str(k).lower().replace("_", "")
                if isinstance(v, str) and (kl == "model" or kl.endswith("model") or kl == "defaultmodel"):
                    if 0 < len(v) < 120 and "\n" not in v:
                        found.add(v)
                elif kl == "models" and isinstance(v, dict):
                    for mk in v:
                        if isinstance(mk, str) and 0 < len(mk) < 120:
                            found.add(mk)
                rec(v, str(k))
        elif isinstance(x, list):
            for v in x:
                rec(v, kname)

    rec(obj)
    return found


# populate derived fields now that helpers are defined
for d in providers_out:
    d["base_urls"] = collect_base_urls(d.get("settings_config"))
    models = collect_models(d.get("settings_config"))
    # also pull model names out of the embedded TOML config strings / modelCatalog
    for path, s in walk_strings(d.get("settings_config")):
        if isinstance(s, str) and ("model" in s.lower() and ("=" in s or "\n" in s)):
            for m in re.finditer(r"(?m)^\s*model\s*=\s*[\"']([^\"']+)[\"']", s):
                models.add(m.group(1))
    for mv in (d.get("settings_config") or {}).get("modelCatalog", []) if isinstance(d.get("settings_config"), dict) else []:
        if isinstance(mv, dict):
            for k in ("model", "id"):
                if isinstance(mv.get(k), str):
                    models.add(mv[k])
    d["models"] = sorted(models)

if cc_db.exists():
    write_file("cc-switch/providers.json", json_for_snapshot({
        "source": "~/.cc-switch/cc-switch.db → table providers (rows redacted; derived base_urls/models)",
        "note": "settings_config 与 meta 中的敏感值已替换为 <REDACTED:...> 占位符。原数据库文件未复制。",
        "rows": providers_count,
        "providers": providers_out,
    }))
    write_file("cc-switch/mcp-servers.json", json_for_snapshot({
        "source": "~/.cc-switch/cc-switch.db → table mcp_servers (rows redacted)",
        "rows": len(mcp_out),
        "servers": mcp_out,
    }))

# CC Switch README (human-readable summary of providers)
if providers_out:
    lines = [
        "# CC Switch 供应商结构摘要",
        "",
        "本目录的 `providers.json` 是从 `~/.cc-switch/cc-switch.db` 的 `providers` 表导出的**脱敏骨架**，",
        "`schema.sql` 是同一数据库的结构摘要（不含任何行）。**数据库文件本身没有复制**，",
        "因为它包含完整请求日志与明文凭据。重装后请在 CC Switch 界面里逐个供应商重建。",
        "",
        "## 供应商（%d 条）" % providers_count,
        "",
        "| App | 供应商 | 当前 | base URL | 模型 | 含密钥占位符 |",
        "|---|---|---|---|---|---|",
    ]

    def placeholder_names_in(obj):
        names = set()
        for _, s in walk_strings(obj):
            for m in re.finditer(r"<REDACTED:([A-Z0-9_]+)>", s):
                names.add(m.group(1))
        return sorted(names)

    for d in providers_out:
        ph = placeholder_names_in(d.get("settings_config")) + placeholder_names_in(d.get("meta"))
        ph = sorted(set(ph))
        lines.append("| {} | {} | {} | {} | {} | {} |".format(
            d.get("app_type") or "",
            (d.get("name") or "").replace("|", "\\|"),
            "是" if d.get("is_current") else "否",
            "<br>".join(d.get("base_urls") or []) or "—",
            ", ".join(d.get("models") or []) or "—",
            ", ".join(f"`{x}`" for x in ph) or "—",
        ))
    lines += [
        "",
        "## 恢复提示",
        "",
        "1. 在 CC Switch 中新建同名供应商（app_type 与 id 见 `providers.json`）。",
        "2. 把 `settings_config` 里的 `<REDACTED:...>` 用真实密钥替换；密钥从原机 / 密码管理器获取，不要写进本仓库。",
        "3. `dsh` 供应商对应 DSH 的 `cordis.patch.yml`；`codex` / `claude` / `grokbuild` / `opencode` / `gemini` 对应各 CLI 的配置。",
        "4. `meta` 里的 `usage_script` 也保留为脱敏骨架（若有占位符同样需要填）。",
        "",
    ]
    write_file("cc-switch/README.md", "\n".join(lines))


# --- Codex -----------------------------------------------------------------
codex_src = HOME / ".codex"
for name in ("config.toml", "AGENTS.md"):
    p = codex_src / name
    if p.exists():
        write_file(f"codex/{name}", redact_text(p.read_text(encoding="utf-8"), "CODEX"), stat.S_IMODE(p.stat().st_mode))
        RESTORE_ROWS.append((f"codex/{name}", f".codex/{name}", oct(stat.S_IMODE(p.stat().st_mode))[2:], "codex"))
        CATEGORY_FILES.setdefault("codex", []).append(f"codex/{name}")
    else:
        MISSING.append(f".codex/{name}")

cg = HOME / ".codex-chatgpt-web/config.json"
if cg.exists():
    write_file("codex/chatgpt-web.config.json", json_for_snapshot(redact_obj(json.loads(cg.read_text(encoding="utf-8")), "CODEX_CHATGPT_WEB")), stat.S_IMODE(cg.stat().st_mode))
    RESTORE_ROWS.append(("codex/chatgpt-web.config.json", ".codex-chatgpt-web/config.json", oct(stat.S_IMODE(cg.stat().st_mode))[2:], "codex"))
    CATEGORY_FILES.setdefault("codex", []).append("codex/chatgpt-web.config.json")
else:
    MISSING.append(".codex-chatgpt-web/config.json")


def skills_tree():
    root = codex_src / "skills"
    if not root.is_dir():
        return "# ~/.codex/skills not found\n"
    out = ["# ~/.codex/skills tree (structure only, generated %s)" % TODAY, ""]
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        filenames.sort()
        rel = Path(dirpath).relative_to(root)
        depth = 0 if str(rel) == "." else len(rel.parts)
        if depth > 0:
            out.append("  " * (depth - 1) + rel.parts[-1] + "/")
        for name in list(dirnames):
            p = Path(dirpath) / name
            if p.is_symlink():
                out.append("  " * depth + name + " -> " + os.readlink(p))
        for name in filenames:
            p = Path(dirpath) / name
            if p.is_symlink():
                out.append("  " * depth + name + " -> " + os.readlink(p))
            else:
                out.append("  " * depth + name)
    return "\n".join(out) + "\n"


write_file("codex/skills-tree.txt", skills_tree())


# --- Claude / Grok / opencode desktop -------------------------------------
claude_src = HOME / ".claude"
if (claude_src / "settings.json").exists():
    p = claude_src / "settings.json"
    write_file("claude/settings.json", json_for_snapshot(redact_obj(json.loads(p.read_text(encoding="utf-8")), "CLAUDE")), stat.S_IMODE(p.stat().st_mode))
    RESTORE_ROWS.append(("claude/settings.json", ".claude/settings.json", oct(stat.S_IMODE(p.stat().st_mode))[2:], "claude"))
    CATEGORY_FILES.setdefault("claude", []).append("claude/settings.json")
else:
    MISSING.append(".claude/settings.json")
if (HOME / ".claude.json").exists():
    p = HOME / ".claude.json"
    write_file("claude/claude.json", json_for_snapshot(redact_obj(json.loads(p.read_text(encoding="utf-8")), "CLAUDE_JSON")), stat.S_IMODE(p.stat().st_mode))
    RESTORE_ROWS.append(("claude/claude.json", ".claude.json", oct(stat.S_IMODE(p.stat().st_mode))[2:], "claude"))
    CATEGORY_FILES.setdefault("claude", []).append("claude/claude.json")
else:
    MISSING.append(".claude.json")

grok_p = HOME / ".grok/config.toml"
if grok_p.exists():
    write_file("grok/config.toml", redact_text(grok_p.read_text(encoding="utf-8"), "GROK"), stat.S_IMODE(grok_p.stat().st_mode))
    RESTORE_ROWS.append(("grok/config.toml", ".grok/config.toml", oct(stat.S_IMODE(grok_p.stat().st_mode))[2:], "grok"))
    CATEGORY_FILES.setdefault("grok", []).append("grok/config.toml")
else:
    MISSING.append(".grok/config.toml")

oc_app = HOME / "Library/Application Support/ai.opencode.desktop"
oc_settings = oc_app / "opencode.settings"
if oc_settings.exists():
    write_file("opencode-desktop/opencode.settings.json", json_for_snapshot(redact_obj(json.loads(oc_settings.read_text(encoding="utf-8")), "OPENCODE_DESKTOP")), stat.S_IMODE(oc_settings.stat().st_mode))
    RESTORE_ROWS.append(("opencode-desktop/opencode.settings.json", "Library/Application Support/ai.opencode.desktop/opencode.settings", oct(stat.S_IMODE(oc_settings.stat().st_mode))[2:], "opencode-desktop"))
    CATEGORY_FILES.setdefault("opencode-desktop", []).append("opencode-desktop/opencode.settings.json")
else:
    MISSING.append("Library/Application Support/ai.opencode.desktop/opencode.settings")

# --- Shell -----------------------------------------------------------------
for name in (".zshrc", ".zprofile", ".zshenv"):
    p = HOME / name
    if p.exists():
        write_file(f"shell/{name}", redact_text(p.read_text(encoding="utf-8"), "SHELL"), stat.S_IMODE(p.stat().st_mode))
        RESTORE_ROWS.append((f"shell/{name}", name, oct(stat.S_IMODE(p.stat().st_mode))[2:], "shell"))
        CATEGORY_FILES.setdefault("shell", []).append(f"shell/{name}")
    else:
        MISSING.append(name)

# Sources that are absent on this machine but explicitly part of the inventory
for rel in (".gitconfig", ".ssh/config", ".config/opencode"):
    if not (HOME / rel).exists():
        if rel not in MISSING:
            MISSING.append(rel)

write_file("ssh/README.md", "\n".join([
    "# SSH 配置",
    "",
    "- 本机检查时 `~/.ssh/config` 不存在，未生成主机清单。",
    "- 私钥、`known_hosts`、`authorized_keys` 一律不复制、不备份。",
    "- 新机手动 `ssh-keygen -t ed25519`，再按需把公钥加到 GitHub / 目标服务器；如需 config，按旧机手动重建。",
    "- 参考：`docs/SECRETS.md` 说明凭据放在哪里；本仓库不保存任何私钥。",
    "",
]))

# --- LaunchAgents ----------------------------------------------------------
LA_DIR = HOME / "Library/LaunchAgents"
PURPOSE = {
    "com.chief.dsh-plugin-doctor.plist": "DSH 插件自愈医生（每 5 分钟）",
    "com.google.GoogleUpdater.wake.plist": "Google 更新器唤醒（Google 软件自带）",
    "com.google.keystone.agent.plist": "Google Keystone 更新代理（空壳占位）",
    "com.google.keystone.xpcservice.plist": "Google Keystone XPC 服务（空壳占位）",
    "com.mossdock.mn-sync.plist": "MarginNote ↔ 学习站同步 watcher",
    "com.mossdock.strmsync.plist": "NAS strm 同步（docker 一次性任务）",
    "com.mossdock.study-outline-sync.plist": "学习站目录/大纲同步 watcher",
    "com.shimily.115-desktop.plist": "115 桌面端自启",
    "com.shimily.115-desktop.plist.bak-122825": "115 桌面端自启的旧备份（不生效）",
    "io.github.clash-verge-rev.clash-verge-rev.plist": "Clash Verge 登录自启",
    "local.audiobookshelf.auto-import.plist": "Audiobookshelf 自动导入",
    "local.audiobookshelf.native-asr.plist": "Audiobookshelf 本地 ASR 服务",
    "local.audiobookshelf.nightly-batch.plist": "Audiobookshelf 每晚批处理",
    "local.economist.audio.weekly.plist": "经济学人周刊音频同步",
    "local.economist.learning.weekly.plist.disabled": "经济学人学习（已禁用，不生效）",
    "local.economist.magazine.fetch.plist": "经济学人杂志抓取",
    "local.mossdock.guardian.plist": "mossdock 服务守护/自愈",
    "local.mossdock.ipv6-maintenance.plist": "IPv6 维护",
    "local.mossdock.ipv6-relay.plist": "IPv6 中继",
    "local.mossdock.playproxy.plist": "playproxy 代理（端口 11503）",
    "local.natgeo.audio.weekly.plist": "国家地理周刊音频同步",
    "org.webcodex.webcodex-runner-501.plist": "WebCodex runner（登录常驻）",
    "org.webcodex.webcodex.plist": "WebCodex server（登录常驻）",
}


def schedule_desc(pl):
    bits = []
    if pl.get("RunAtLoad"):
        bits.append("RunAtLoad（登录/加载时）")
    si = pl.get("StartInterval")
    if si:
        bits.append(f"每 {si} 秒")
    sc = pl.get("StartCalendarInterval")
    if sc:
        items = sc if isinstance(sc, list) else [sc]
        parts = []
        wdmap = {0: "周日", 1: "周一", 2: "周二", 3: "周三", 4: "周四", 5: "周五", 6: "周六", 7: "周日"}
        for it in items:
            wd = it.get("Weekday")
            hh = int(it.get("Hour", 0))
            mm = int(it.get("Minute", 0))
            if wd is not None:
                parts.append(f"{wdmap.get(wd, wd)} {hh:02d}:{mm:02d}")
            else:
                parts.append(f"每天 {hh:02d}:{mm:02d}")
        bits.append("、".join(parts))
    if pl.get("KeepAlive"):
        bits.append("KeepAlive（常驻）")
    if not bits:
        bits.append("无调度触发器（空壳/仅占位）")
    return "；".join(bits)


la_rows = []
if LA_DIR.is_dir():
    for p in sorted(LA_DIR.iterdir()):
        if not p.is_file():
            continue
        name = p.name
        snap_rel = f"launch-agents/plists/{name}"
        mode = stat.S_IMODE(p.stat().st_mode)
        try:
            pl = plistlib.loads(p.read_bytes())
            payload = plistlib.dumps(redact_obj(pl, "LAUNCH_AGENT_" + snake(name.split(".plist")[0])), fmt=plistlib.FMT_XML, sort_keys=False)
            label = pl.get("Label") or "—"
            sched = schedule_desc(pl)
        except Exception:
            pl = None
            payload = redact_text(p.read_text(encoding="utf-8", errors="replace"), "LAUNCH_AGENT").encode("utf-8")
            label = "（无法解析 plist）"
            sched = "—"
        write_file(snap_rel, payload, mode)
        RESTORE_ROWS.append((snap_rel, f"Library/LaunchAgents/{name}", oct(mode)[2:], "launch-agents"))
        CATEGORY_FILES.setdefault("launch-agents", []).append(snap_rel)
        la_rows.append((name, label, sched, PURPOSE.get(name, "（用途未登记，见 plist）")))
else:
    MISSING.append("Library/LaunchAgents")

index_lines = [
    "# LaunchAgents 索引",
    "",
    "生成日期：%s；共 %d 个文件（含 `.disabled` 与 `.bak`，均只做快照，**恢复脚本不会执行 launchctl**）。" % (TODAY, len(la_rows)),
    "",
    "| 文件 | Label | 调度 | 用途 |",
    "|---|---|---|---|",
]
for name, label, sched, purpose in la_rows:
    index_lines.append(f"| [plists/{name}](plists/{name}) | `{label}` | {sched} | {purpose} |")
index_lines += [
    "",
    "提示：`*.disabled` 与 `*.bak-*` 是历史文件，原样保存，不加载。原机 plist 里的 `/Users/a997` 路径在恢复时会被重写为当前 `$HOME`。",
    "",
]
write_file("launch-agents/INDEX.md", "\n".join(index_lines))
la_count = len(la_rows)


# --- Manifests -------------------------------------------------------------
def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return None
        return r.stdout.strip()
    except Exception:
        return None


sysinfo = []
sysinfo.append(f"generated_on: {TODAY}")
prod = run(["sw_vers", "-productVersion"])
build = run(["sw_vers", "-buildVersion"])
sysinfo.append(f"macos: {prod or '?'} ({build or '?'})")
sysinfo.append(f"arch: {run(['uname', '-m']) or '?'}")
sysinfo.append(f"kernel: {run(['uname', '-sr']) or '?'}")
sysinfo.append(f"home: {HOME}")
shell_env = os.environ.get("SHELL", "")
dscl = run(["dscl", ".", "-read", f"/Users/{HOME.name}", "UserShell"]) or ""
user_shell = dscl.split("UserShell:")[-1].strip() if "UserShell:" in dscl else "?"
sysinfo.append(f"shell_env: {shell_env or '?'}")
sysinfo.append(f"user_shell: {user_shell}")
sysinfo.append(f"python3: {run(['python3', '--version']) or '?'}")
sysinfo.append(f"node: {run(['node', '--version']) or '?'}")
sysinfo.append(f"npm: {run(['npm', '--version']) or '?'}")
sysinfo.append(f"git: {run(['git', '--version']) or '?'}")
brew = shutil.which("brew")
sysinfo.append(f"brew: {brew if brew else 'not installed'}")
write_file("manifests/system.txt", "\n".join(sysinfo) + "\n")

app_lines = ["# /Applications 与 ~/Applications 的顶层条目（不含版本）", ""]
for base, title in ((Path("/Applications"), "/Applications"), (HOME / "Applications", "~/Applications")):
    app_lines.append(f"## {title}")
    if base.is_dir():
        for p in sorted(base.iterdir(), key=lambda x: x.name.lower()):
            app_lines.append(p.name + ("/" if p.is_dir() else ""))
    else:
        app_lines.append("（不存在）")
    app_lines.append("")
write_file("manifests/applications.txt", "\n".join(app_lines))

# DSH plugins: bundles + node dependencies
bundles = set()
bundles_list = (((dsh_pkg.get("dsh") or {}).get("profile") or {}).get("bundles") or [])
if isinstance(bundles_list, dict):
    bundles = set(bundles_list.keys())
else:
    bundles = set(map(str, bundles_list))
deps = dsh_pkg.get("dependencies") or {}
plugin_names = sorted(bundles | set(deps.keys()))
pt = ["# DSH desktop profile 插件/依赖（来源 ~/.dsh/profiles/desktop/package.json）",
      "# name\tversion\tin_bundles\tdependency"]
for n in plugin_names:
    v = deps.get(n, "")
    if isinstance(v, dict):
        v = v.get("version", "")
    pt.append(f"{n}\t{v or '-'}\t{'yes' if n in bundles else 'no'}\t{'yes' if n in deps else 'no'}")
write_file("manifests/dsh-plugins.tsv", "\n".join(pt) + "\n")
dsh_plugin_count = len(plugin_names)

npm_json = run(["npm", "ls", "-g", "--depth=0", "--json"])
npm_names = []
if npm_json:
    try:
        nd = json.loads(npm_json)
        for n, v in sorted((nd.get("dependencies") or {}).items()):
            npm_names.append((n, v.get("version", "?")))
    except Exception:
        npm_names = []
nl = ["# npm -g --depth=0（只列名字和版本）", ""]
nl += [f"{n}\t{v}" for n, v in npm_names] or ["（npm 不可用或没有全局包）"]
write_file("manifests/npm-global.txt", "\n".join(nl) + "\n")

pip_out = run(["python3", "-m", "pip", "list", "--not-required", "--format=freeze"])
if pip_out is None:
    pip_out = run(["pip3", "list", "--not-required", "--format=freeze"])
pl = ["# Python 顶层包（pip list --not-required --format=freeze）", ""]
pl += (pip_out.splitlines() if pip_out else ["（pip 不可用）"])
write_file("manifests/pip.txt", "\n".join(pl) + "\n")

if brew:
    leaves = run(["brew", "leaves"]) or ""
    casks = run(["brew", "list", "--cask"]) or ""
    write_file("manifests/brew-leaves.txt", "# brew leaves\n" + leaves + "\n")
    write_file("manifests/brew-casks.txt", "# brew list --cask\n" + casks + "\n")
    brew_count = len(leaves.splitlines()) + len(casks.splitlines())
else:
    write_file("manifests/brew-leaves.txt", f"# brew not installed on this machine ({TODAY})\n")
    write_file("manifests/brew-casks.txt", f"# brew not installed on this machine ({TODAY})\n")
    brew_count = 0


# --- Placeholders / secrets template --------------------------------------
PH = RED.placeholder_names()
ph_lines = ["placeholder\tname"]
for n in PH:
    ph_lines.append(f"<REDACTED:{n}>\t{n}")
write_file("placeholders.tsv", "\n".join(ph_lines) + "\n")

tpl = [
    "# 复制本文件到仓库外的私有位置（例如 ~/.config/machine-config-secrets.env），",
    "# 填好等号后面的值，然后：",
    "#   bash install/restore_machine_config.sh --apply --secrets ~/.config/machine-config-secrets.env",
    "# 本文件只有占位符名字，不含真实值。不要 commit 填好的文件。",
    "",
]
tpl += [f"{n}=" for n in PH]
write_file("restore-secrets.template", "\n".join(tpl) + "\n")

# --- Restore manifest ------------------------------------------------------
rm_lines = ["# snapshot_rel\tdest_rel\tmode\tcategory"]
for snap_rel, dest_rel, mode_s, cat in RESTORE_ROWS:
    rm_lines.append(f"{snap_rel}\t{dest_rel}\t{mode_s}\t{cat}")
write_file("restore-manifest.tsv", "\n".join(rm_lines) + "\n")

# Count generic placeholders / occurrences after all files are written
generic_count = 0
named_count = len(PH)
for p in stage.rglob("*"):
    if p.is_file():
        t = p.read_text(encoding="utf-8", errors="replace")
        generic_count += t.count("<REDACTED>")

restore_cats = {}
for _, _, _, cat in RESTORE_ROWS:
    restore_cats[cat] = restore_cats.get(cat, 0) + 1

manifest = {
    "schema": 1,
    "generated_on": TODAY,
    "generator": "scripts/backup_machine_config.sh",
    "source_home": str(HOME),
    "macos": f"{prod or '?'} ({build or '?'})",
    "arch": run(["uname", "-m"]) or "?",
    "counts": {
        "categories": len(restore_cats),
        "restore_files": len(RESTORE_ROWS),
        "named_placeholders": named_count,
        "generic_placeholder_occurrences": generic_count,
        "providers": providers_count,
        "launch_agents": la_count,
        "dsh_plugins_or_deps": dsh_plugin_count,
        "npm_global_packages": len(npm_names),
        "brew_packages": brew_count,
    },
    "restore_categories": restore_cats,
    "missing_optional_sources": sorted(MISSING),
    "not_migrated": [
        "Keychain / 系统钥匙串与证书",
        "Apple ID / iCloud / App Store 登录与许可证",
        "OAuth 登录态、Cookie、浏览器 storage-state（含 ~/.codex-chatgpt-web 的登录态）",
        "DSH 的 ~/.dsh/.credentials.yaml 与运行状态目录",
        "Codex ~/.codex/auth.json、~/.codex/.env、sessions 历史",
        "CC Switch 的 cc-switch.db 原库（含明文凭据与请求日志）",
        "ssh 私钥 / known_hosts",
        "所有真实 API key / token / password",
        "LaunchAgents 的运行状态（未执行 launchctl load）",
    ],
    "restore_tool": "install/restore_machine_config.sh",
    "docs": "docs/CONFIG_BACKUP.md",
}
write_file("manifest.json", json_for_snapshot(manifest))

# --- README ----------------------------------------------------------------
readme = [
    "# 本机配置脱敏快照",
    "",
    "生成日期：%s。来源：`%s`（macOS %s / %s）。" % (TODAY, HOME, prod or "?", run(["uname", "-m"]) or "?"),
    "生成器：`scripts/backup_machine_config.sh`（可重复执行，结果确定；先写临时目录，密钥扫描通过后才替换本目录）。",
    "",
    "## 这个目录是什么",
    "",
    "- **可自动还原的脱敏配置**：`restore-manifest.tsv` 列出的 %d 个文件（%d 类），真实密钥全部替换为 `<REDACTED:NAME>` 或 `<REDACTED>` 占位符。" % (len(RESTORE_ROWS), len(restore_cats)),
    "- **只读参考的结构骨架**：`cc-switch/providers.json`（13 个供应商的 settings_config / meta 脱敏骨架）、`cc-switch/schema.sql`、`codex/skills-tree.txt`、`launch-agents/INDEX.md`、`manifests/*`。",
    "- **不含**：任何真实的 key / token / password / cookie；CC Switch 的 `.db` 文件；ssh 私钥；Codex auth.json；浏览器登录态。",
    "",
    "## 重新生成",
    "",
    "```bash",
    "bash scripts/backup_machine_config.sh             # 生成 / 刷新",
    "bash scripts/backup_machine_config.sh --scan-only # 只扫描",
    "```",
    "",
    "## 恢复（先读 docs/CONFIG_BACKUP.md）",
    "",
    "```bash",
    "bash install/restore_machine_config.sh                 # 默认 dry-run",
    "cp machine/config-backup/restore-secrets.template ~/.config/machine-config-secrets.env   # 仓库外",
    "# 填实际密钥后：",
    "bash install/restore_machine_config.sh --apply --secrets ~/.config/machine-config-secrets.env",
    "```",
    "",
    "## 占位符",
    "",
    "- 命名占位符 `<REDACTED:NAME>`：`restore --secrets` 用 `NAME=value` 行替换；清单见 `placeholders.tsv` 与 `restore-secrets.template`。",
    "- 通用占位符 `<REDACTED>`（如 trusted_hash 等旧机派生值，共 %d 处）：无法枚举名字，恢复脚本默认会列出未解析项并拒绝落盘，需人工补值或显式 `--allow-placeholders`。" % generic_count,
    "",
    "## 还原清单（%d 个文件）" % len(RESTORE_ROWS),
    "",
    "| 类别 | 数量 |",
    "|---|---|",
]
for cat in sorted(restore_cats):
    readme.append(f"| {cat} | {restore_cats[cat]} |")
readme += [
    "",
    "## 参考文件",
    "",
    "- [cc-switch/providers.json](cc-switch/providers.json) — 13 家供应商骨架（含 base_urls / models 派生字段）",
    "- [cc-switch/schema.sql](cc-switch/schema.sql) — CC Switch 数据库结构",
    "- [cc-switch/mcp-servers.json](cc-switch/mcp-servers.json) — MCP 服务器脱敏配置",
    "- [codex/skills-tree.txt](codex/skills-tree.txt) — Codex skills 结构与符号链接",
    "- [launch-agents/INDEX.md](launch-agents/INDEX.md) — 23 个 LaunchAgents 文件索引",
    "- [manifests/system.txt](manifests/system.txt)、[applications.txt](manifests/applications.txt)、[dsh-plugins.tsv](manifests/dsh-plugins.tsv)、[npm-global.txt](manifests/npm-global.txt)、[pip.txt](manifests/pip.txt)",
    "",
    "## 缺失的可选来源（本机不存在）",
    "",
]
for m in sorted(MISSING):
    readme.append(f"- `~/{m}`")
readme += [
    "",
    "## 不迁移的内容",
    "",
]
for m in manifest["not_migrated"]:
    readme.append(f"- {m}")
readme += [
    "",
    "完整说明（逐来源覆盖表、恢复步骤、手动项、验证记录）见 [docs/CONFIG_BACKUP.md](../../docs/CONFIG_BACKUP.md)。",
    "",
]
write_file("README.md", "\n".join(readme))

# --- Secret scan before publishing ----------------------------------------
findings, nfiles = scan_snapshot(stage)
if findings:
    print(f"SECRET SCAN FAILED — {len(findings)} finding(s); snapshot NOT published", file=sys.stderr)
    for rel, line, kind in findings[:200]:
        print(f"  {rel}:{line} {kind}", file=sys.stderr)
    shutil.rmtree(stage, ignore_errors=True)
    sys.exit(1)

manifest["safety_scan"] = {"status": "pass", "files_scanned": nfiles, "pattern": "TOKEN_RE + sensitive-key scan"}
(stage / "manifest.json").write_text(json_for_snapshot(manifest), encoding="utf-8")
os.chmod(stage / "manifest.json", 0o644)
findings2, nfiles2 = scan_snapshot(stage)
if findings2:
    print(f"SECRET SCAN FAILED (post-manifest) — {len(findings2)} finding(s); snapshot NOT published", file=sys.stderr)
    for rel, line, kind in findings2[:200]:
        print(f"  {rel}:{line} {kind}", file=sys.stderr)
    shutil.rmtree(stage, ignore_errors=True)
    sys.exit(1)

# Swap in the new snapshot
if real_out.exists():
    old = Path(tempfile.mkdtemp(prefix=".config-backup.old.", dir=parent))
    os.rmdir(old)
    os.replace(real_out, old)
    os.replace(stage, real_out)
    shutil.rmtree(old, ignore_errors=True)
else:
    os.replace(stage, real_out)

print(f"snapshot written: {real_out}")
print(f"  restore files: {len(RESTORE_ROWS)} in {len(restore_cats)} categories")
print(f"  providers: {providers_count}; launch agents: {la_count}; named placeholders: {named_count}; generic <REDACTED>: {generic_count}")
print(f"  secret scan: PASS ({nfiles2} files)")
PY
