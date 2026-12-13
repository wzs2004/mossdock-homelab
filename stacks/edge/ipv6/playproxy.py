#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
115 播放中转（play proxy）

背景：.strm → https://dav6/<secret>/d/<pickcode>/<name>，Caddy 转到 115-Desktop
(127.0.0.1:11500)，它只回 302 到 115 CDN；而本机到该 CDN 的 TLS 会被重置，
播放器拿不到数据。本服务把 302 目标取出来，用 curl 经本机代理拉流，
再把状态码/Content-Range/Content-Type 与字节流原样回给播放器。

实现要点：不用 Python 自建 CONNECT 隧道（Clash 会 SSLEOFError），
而是直接调用 curl（已验证可通），逐行读它的响应头再流式转发 body。
"""
from __future__ import annotations

import http.client
import os
import subprocess
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = ("127.0.0.1", 11500)
CURL = "/usr/bin/curl"
PROXY = os.environ.get("PLAY_PROXY", "http://127.0.0.1:7897")
LISTEN = ("127.0.0.1", int(os.environ.get("PLAY_LISTEN_PORT", "11501")))
UA = "VidHub/3.0.4"
PASS_HEADERS = ("content-range", "content-length", "content-type", "accept-ranges",
                "etag", "last-modified", "cache-control")


def get_redirect(path: str) -> str | None:
    try:
        c = http.client.HTTPConnection(*UPSTREAM, timeout=15)
        c.request("GET", path, headers={"User-Agent": UA})
        r = c.getresponse()
        loc = r.getheader("Location")
        r.read(4096)
        c.close()
        return loc
    except OSError:
        return None


_CDN_BAD_UNTIL = 0.0


def _cdn_ok(url: str, rng: str | None, timeout: int = 6) -> bool:
    """带负缓存：失败后 10 分钟内不再探测 CDN，直接走 302 回退（避免刺激 115 风控）。"""
    import time
    global _CDN_BAD_UNTIL
    if time.time() < _CDN_BAD_UNTIL:
        return False
    """快速预检：能否从 CDN 取到至少 1 字节（直连或经代理，任一成功即可）。"""
    probes = [[], ["--proxy", PROXY]]
    for extra in probes:
        cmd = [CURL, "-s", "-o", "/dev/null", "-w", "%{http_code}", "-m", str(timeout),
               "--suppress-connect-headers", "-r", (rng or "0-1023"), *extra, url]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 4)
        except subprocess.TimeoutExpired:
            continue
        if r.stdout.strip() in ("200", "206"):
            _CDN_BAD_UNTIL = 0.0
            return True
    import time
    _CDN_BAD_UNTIL = time.time() + 600
    return False


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _serve(self, method: str) -> None:
        loc = get_redirect(self.path)
        if not loc:
            self.send_error(502, "115-Desktop unreachable")
            return

        # 预检 CDN：本机/代理都取不到时，直接 302 交给播放器自己的网络去拉，
        # 避免「中转失败」把原本能播的链路一起弄坏。
        if not _cdn_ok(loc, self.headers.get("Range")):
            self.send_response(302)
            self.send_header("Location", loc)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
            return
        cmd = [CURL, "-sS", "-D", "-", "-A", UA, "--proxy", PROXY,
               "--suppress-connect-headers", "--max-time", "1800", loc]
        if method == "HEAD":
            cmd.insert(1, "-I")
        rng = self.headers.get("Range")
        if rng:
            cmd += ["-H", f"Range: {rng}"]
        ifr = self.headers.get("If-Range")
        if ifr:
            cmd += ["-H", f"If-Range: {ifr}"]
        try:
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 bufsize=0)
        except OSError as e:
            self.send_error(502, f"curl spawn failed: {e}")
            return

        assert p.stdout is not None
        status = 502
        headers: list[tuple[str, str]] = []
        try:
            # curl -D - 把响应头写在最前面，逐行读到空行为止
            while True:
                line = p.stdout.readline()
                if not line:
                    break
                if line in (b"\r\n", b"\n"):
                    break
                try:
                    text = line.decode("iso-8859-1").rstrip("\r\n")
                except UnicodeDecodeError:
                    continue
                if text.upper().startswith("HTTP/"):
                    parts = text.split()
                    if len(parts) >= 2 and parts[1].isdigit():
                        status = int(parts[1])
                    headers = []          # 新的响应块（含 1xx/重定向链）
                    continue
                if ":" in text:
                    k, v = text.split(":", 1)
                    headers.append((k.strip(), v.strip()))

            self.send_response_only(status)
            sent = set()
            for k, v in headers:
                lk = k.lower()
                if lk in PASS_HEADERS and lk not in sent:
                    self.send_header(k, v)
                    sent.add(lk)
            self.send_header("Connection", "close")
            self.end_headers()

            if method != "HEAD":
                while True:
                    buf = p.stdout.read(262144)
                    if not buf:
                        break
                    self.wfile.write(buf)
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            try:
                p.kill()
            except OSError:
                pass

    def do_GET(self):
        self._serve("GET")

    def do_HEAD(self):
        self._serve("HEAD")


def main() -> int:
    srv = ThreadingHTTPServer(LISTEN, Handler)
    srv.daemon_threads = True
    print(f"play proxy {LISTEN[0]}:{LISTEN[1]} -> {UPSTREAM[0]}:{UPSTREAM[1]} via {PROXY}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
