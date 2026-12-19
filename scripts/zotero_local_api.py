#!/usr/bin/env python3
"""Portable Zotero 7 local-API helper (macOS/Windows/Linux).

Discovery:
- API key: localAPIKeys.json under Zotero profile dirs (no hardcoded user/path).
- serverID: Zotero-Server-ID response header from any authenticated local request.
- base URL: http://127.0.0.1:23119 (Zotero local API).

File upload follows Zotero's authorize → multipart upload → register flow and
refreshes If-Match from the actual current file md5 each time, so it can be
called repeatedly to replace the same attachment.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:23119"
API_VERSION = "3"


def profile_roots() -> list[Path]:
    home = Path.home()
    roots = []
    if sys.platform == "darwin":
        roots.append(home / "Library/Application Support/Zotero/Profiles")
    elif sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        if appdata:
            roots.append(Path(appdata) / "Zotero/Profiles")
    else:
        roots.append(home / ".config/zotero/profiles")
    return [r for r in roots if r.exists()]


def discover_key() -> str:
    for root in profile_roots():
        for path in sorted(root.glob("*/localAPIKeys.json"), reverse=True):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                keys = data.get("keys") or []
                if keys:
                    # Prefer the most recently created key.
                    keys.sort(key=lambda k: str(k.get("createdAt", "")))
                    return str(keys[-1]["key"])
            except Exception:
                continue
    return ""


class LocalAPI:
    def __init__(self, key: str | None = None, server_id: str | None = None):
        self.key = key or discover_key()
        if not self.key:
            raise RuntimeError("未找到 Zotero 本地 API key：请在 Zotero 设置中开启本地 API，或手动填写 key")
        self.server_id = server_id or ""
        self.headers = {
            "Zotero-API-Key": self.key,
            "Zotero-API-Version": API_VERSION,
        }
        if self.server_id:
            self.headers["Zotero-Server-ID"] = self.server_id
        if not self.server_id:
            # Any authenticated request returns Zotero-Server-ID in headers.
            status, body, headers = self.call("GET", "/api/users/0/items?limit=1")
            if status == 200:
                self.server_id = headers.get("Zotero-Server-ID", "")
                if self.server_id:
                    self.headers["Zotero-Server-ID"] = self.server_id
        if not self.server_id:
            raise RuntimeError("无法获取 Zotero-Server-ID；请确认 Zotero 7 正在运行且本地 API 已开启")

    def call(self, method: str, path: str, data: bytes | None = None,
             extra: dict | None = None):
        headers = dict(self.headers)
        if extra:
            headers.update(extra)
        req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.status, r.read().decode("utf-8", "ignore"), dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "ignore"), dict(e.headers)

    def get_item(self, key: str) -> dict:
        status, body, _ = self.call("GET", f"/api/users/0/items/{key}?format=json")
        if status != 200:
            raise RuntimeError(f"读取 Zotero 条目 {key} 失败: {status} {body[:200]}")
        return json.loads(body)

    def list_items(self, limit: int = 100, item_type: str | None = None) -> list[dict]:
        path = f"/api/users/0/items?limit={limit}&format=json"
        if item_type:
            path += f"&itemType={urllib.parse.quote(item_type)}"
        status, body, _ = self.call("GET", path)
        if status != 200:
            raise RuntimeError(f"列出 Zotero 条目失败: {status} {body[:200]}")
        data = json.loads(body)
        return [x.get("data", x) for x in (data if isinstance(data, list) else [])]

    def upload_file(self, item_key: str, src: Path | str, filename: str | None = None):
        """Replace an existing attachment's file; returns dict with md5/key."""
        src = Path(src)
        payload = src.read_bytes()
        new_md5 = hashlib.md5(payload).hexdigest()
        filename = filename or src.name
        item = self.get_item(item_key)
        storage = Path.home() / "Zotero/storage" / item_key / filename
        if storage.exists():
            cur_md5 = hashlib.md5(storage.read_bytes()).hexdigest()
        else:
            cur_md5 = str(item.get("data", item).get("md5") or "")
        if cur_md5 == new_md5:
            return {"ok": True, "skipped": "unchanged", "md5": new_md5, "item": item_key}

        form = urllib.parse.urlencode({
            "md5": new_md5, "filename": filename, "filesize": len(payload),
            "mtime": int(time.time() * 1000), "params": "1",
        }).encode()
        status, body, _ = self.call(
            "POST", f"/api/users/0/items/{item_key}/file?params=1", form,
            {"If-Match": f'"{cur_md5}"', "Content-Type": "application/x-www-form-urlencoded"})
        if status != 200:
            return {"ok": False, "error": f"authorize {status} {body[:200]}", "item": item_key}
        info = json.loads(body)
        upkey = info["uploadKey"]
        boundary = "----zoteroLocal" + upkey[:8]
        multipart = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                     f'filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode() \
                    + payload + b"\r\n" + f"--{boundary}--\r\n".encode()
        status, body, _ = self.call(
            "POST", info["url"].replace(BASE, ""), multipart,
            {"Content-Type": f"multipart/form-data; boundary={boundary}"})
        if status not in (200, 201):
            return {"ok": False, "error": f"upload {status} {body[:200]}", "item": item_key}
        status, body, _ = self.call(
            "POST", f"/api/users/0/items/{item_key}/file",
            urllib.parse.urlencode({"upload": upkey}).encode(),
            {"If-Match": f'"{cur_md5}"', "Content-Type": "application/x-www-form-urlencoded"})
        if status != 204:
            return {"ok": False, "error": f"register {status} {body[:200]}", "item": item_key}
        return {"ok": True, "md5": new_md5, "item": item_key, "filename": filename}


def main():
    api = LocalAPI()
    print(json.dumps({"key_found": bool(api.key), "server_id": api.server_id}, ensure_ascii=False))


if __name__ == "__main__":
    main()
