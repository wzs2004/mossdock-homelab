#!/usr/bin/env python3
"""Minimal Zotero WebDAV storage helper using only the Python 3 standard library.

Zotero stores attachments on a user WebDAV server as:
  <webdav-url>/zotero/<itemKey>.zip   (zip contains exactly one file named item.filename)
  <webdav-url>/zotero/<itemKey>.prop  (<properties version="1"><mtime>ms</mtime><hash>md5-of-original-file</hash></properties>)

Password is NOT available in prefs.js as plaintext (Zotero encrypts it in
profile logins.json with NSS). This helper therefore never tries to decrypt it:
run `--setup` once on the target Mac, entering URL/username/password at the
prompt; the config is written with mode 0600 to ~/.config/study-sync/zotero-webdav.json.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
import zipfile
from io import BytesIO
from pathlib import Path

CONFIG = Path.home() / ".config/study-sync/zotero-webdav.json"


def discover_prefs() -> dict:
    """Read url/username from Zotero prefs.js; password is never there."""
    roots = []
    if sys.platform == "darwin":
        roots = [Path.home() / "Library/Application Support/Zotero/Profiles"]
    elif sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        if appdata:
            roots = [Path(appdata) / "Zotero/Profiles"]
    else:
        roots = [Path.home() / ".config/zotero/profiles"]
    out = {}
    for root in roots:
        for p in sorted(root.glob("*/prefs.js")):
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                m = re.match(r'user_pref\("([^"]+)",\s*"(.*)"\);', line)
                if not m:
                    continue
                key, val = m.groups()
                if key == "extensions.zotero.sync.storage.url":
                    out["url"] = val
                elif key == "extensions.zotero.sync.storage.username":
                    out["username"] = val
            if out.get("url"):
                break
    return out


def load_config() -> dict:
    cfg = {}
    if CONFIG.exists():
        try:
            cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    prefs = discover_prefs()
    cfg.setdefault("url", prefs.get("url", ""))
    cfg.setdefault("username", prefs.get("username", ""))
    url = os.environ.get("ZOTERO_WEBDAV_URL")
    if url:
        cfg["url"] = url
    user = os.environ.get("ZOTERO_WEBDAV_USERNAME")
    if user:
        cfg["username"] = user
    pw = os.environ.get("ZOTERO_WEBDAV_PASSWORD")
    if pw:
        cfg["password"] = pw
    return cfg


def setup() -> int:
    prefs = discover_prefs()
    url = input(f"WebDAV URL [{prefs.get('url', '')}]: ").strip() or prefs.get("url", "")
    user = input(f"WebDAV username [{prefs.get('username', '')}]: ").strip() or prefs.get("username", "")
    pw = getpass.getpass("WebDAV password (not echoed): ")
    if not url or not user or not pw:
        print("URL/username/password are all required", file=sys.stderr)
        return 2
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(CONFIG) + ".tmp"
    Path(tmp).write_text(json.dumps({"url": url, "username": user, "password": pw}, ensure_ascii=False, indent=1), encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, CONFIG)
    print(f"Saved (mode 0600): {CONFIG}")
    return 0


def normalize_url(url: str) -> str:
    if not url.startswith("http"):
        url = "https://" + url
    return url.rstrip("/")


def request(method: str, url: str, cfg: dict, data: bytes | None = None,
            content_type: str | None = None, extra: dict | None = None):
    headers = {"Authorization": "Basic " + base64.b64encode(
        f"{cfg.get('username', '')}:{cfg.get('password', '')}".encode()).decode()}
    if content_type:
        headers["Content-Type"] = content_type
    if extra:
        headers.update(extra)
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60, context=ssl._create_unverified_context()) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def check(cfg: dict, key: str) -> int:
    base = normalize_url(cfg.get("url", ""))
    status, body = request("PROPFIND", base + "/zotero/", cfg, extra={"Depth": "1"})
    print("PROPFIND /zotero/ ->", status)
    if status not in (200, 207):
        return 1
    status, body = request("GET", f"{base}/zotero/{key}.prop", cfg)
    print("GET", key + ".prop ->", status)
    if status == 200:
        text = body.decode("utf-8", "ignore")
        m = re.search(r"<hash>([0-9a-fA-F]{32})</hash>", text)
        mtime = re.search(r"<mtime>(\d+)</mtime>", text)
        print("remote md5:", m.group(1) if m else "<not found>")
        print("remote mtime:", mtime.group(1) if mtime else "<not found>")
    return 0 if status == 200 else 1


def push(cfg: dict, key: str, src: Path, filename: str | None = None) -> int:
    src = Path(src)
    filename = filename or src.name
    data = src.read_bytes()
    md5 = hashlib.md5(data).hexdigest()
    mtime = int(os.path.getmtime(src) * 1000)
    zipbuf = BytesIO()
    with zipfile.ZipFile(zipbuf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(filename, data)
    prop = (f'<properties version="1"><mtime>{mtime}</mtime>'
            f'<hash>{md5}</hash></properties>').encode()
    base = normalize_url(cfg.get("url", ""))
    s1, b1 = request("PUT", f"{base}/zotero/{key}.zip", cfg, zipbuf.getvalue(), "application/zip")
    print("PUT zip ->", s1, b1[:120].decode("utf-8", "ignore"))
    if s1 not in (200, 201, 204):
        return 1
    s2, b2 = request("PUT", f"{base}/zotero/{key}.prop", cfg, prop, "application/xml")
    print("PUT prop ->", s2, b2[:120].decode("utf-8", "ignore"))
    print("local md5:", md5, "mtime:", mtime)
    return 0 if s2 in (200, 201, 204) else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--setup", action="store_true", help="interactively save WebDAV creds (0600)")
    ap.add_argument("--check", metavar="KEY", help="PROPFIND /zotero/ and GET KEY.prop")
    ap.add_argument("--push", metavar="KEY", help="upload a local file as KEY.zip + KEY.prop")
    ap.add_argument("--file", help="local file for --push")
    ap.add_argument("--filename", help="filename to store inside the zip (default: --file basename)")
    args = ap.parse_args()
    if args.setup:
        return setup()
    cfg = load_config()
    if not cfg.get("url") or not cfg.get("username") or not cfg.get("password"):
        print("Missing WebDAV config. Run --setup first (or set ZOTERO_WEBDAV_* env vars).", file=sys.stderr)
        return 2
    if args.check:
        return check(cfg, args.check)
    if args.push:
        if not args.file:
            print("--push requires --file", file=sys.stderr)
            return 2
        return push(cfg, args.push, Path(args.file), args.filename)
    print(json.dumps({"url": cfg["url"], "username": cfg["username"], "config": str(CONFIG)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
