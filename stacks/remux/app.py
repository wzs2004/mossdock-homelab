#!/usr/bin/env python3
"""115 → 浏览器可播：MKV 转封装 + 内嵌字幕，供学习库 / asbplayer 使用。

一次性把 MKV 转成完整 MP4（faststart + mov_text 字幕）存到缓存，
之后按 Range 提供，asbplayer 才能拿到时长、拖动、正常播放。

    GET /info?u=<播放地址>                流信息 JSON
    GET /subs?u=<播放地址>&i=<序号>        提取一条文本字幕（SRT）
    GET /prepare?u=<播放地址>             触发/查询转封装进度（JSON）
    GET /file?u=<播放地址>                提供已缓存的 MP4（支持 Range）
    GET /open?u=<播放地址>                转封装完成后跳到 asbplayer 的中间页
    GET /stream?u=<播放地址>              兼容旧的边转边播（时长未知，仅供预览）
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TEXT_CODECS = {"subrip", "ass", "ssa", "mov_text", "webvtt", "text"}
PUBLIC_HOSTS = {"dav6.mossdock.autos", "play.mossdock.autos"}
INTERNAL_BASE = "http://mossdock-accelerator:8084"
CACHE_DIR = os.environ.get("CACHE_DIR", "/cache")
CACHE_MAX_GB = float(os.environ.get("CACHE_MAX_GB", "80"))
CHUNK = 1 << 16
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

_lock = threading.Lock()
_running = {}   # key -> {"started": ts, "size": int, "error": str|None}


def internalize(url):
    parsed = urllib.parse.urlparse(url)
    if parsed.hostname in PUBLIC_HOSTS:
        return INTERNAL_BASE + parsed.path + (("?" + parsed.query) if parsed.query else "")
    return url


def key_of(url, minutes=0):
    return hashlib.md5((url + "|" + str(minutes)).encode()).hexdigest()[:16]


def cache_path(key):
    return os.path.join(CACHE_DIR, key + ".mp4")


def ffprobe(url):
    cmd = ["ffprobe", "-v", "error", "-user_agent", UA, "-print_format", "json",
           "-show_streams", "-show_format", url]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if out.returncode != 0:
        raise RuntimeError((out.stderr or "ffprobe failed").strip()[:500])
    return json.loads(out.stdout or "{}")


def build_cmd(url, info, out_path, minutes=0):
    streams = info.get("streams", [])
    subs = [s for s in streams if s.get("codec_type") == "subtitle"
            and (s.get("codec_name") or "") in TEXT_CODECS]
    audios = [s for s in streams if s.get("codec_type") == "audio"]

    def rank(s):
        lang = ((s.get("tags") or {}).get("language") or "").lower()
        return {"eng": 0, "en": 0, "chi": 1, "zho": 1, "cmn": 1}.get(lang, 2)

    chosen = sorted(audios, key=rank)[:2]
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-user_agent", UA,
           "-i", url, "-map", "0:v:0"]
    for a in chosen:
        cmd += ["-map", "0:%d" % int(a["index"])]
    for s in subs[:4]:
        cmd += ["-map", "0:%d" % int(s["index"])]
    if minutes and minutes > 0:
        cmd += ["-t", str(int(minutes) * 60)]
    cmd += ["-c:v", "copy"]
    if chosen:
        cmd += ["-c:a", "aac", "-b:a", "160k", "-ac", "2"]
    if subs:
        cmd += ["-c:s", "mov_text"]
    cmd += ["-movflags", "+faststart", "-f", "mp4", out_path]
    return cmd


def evict_if_needed(keep_key):
    try:
        files = [(os.path.getmtime(os.path.join(CACHE_DIR, n)), os.path.join(CACHE_DIR, n))
                 for n in os.listdir(CACHE_DIR) if n.endswith(".mp4")]
    except FileNotFoundError:
        os.makedirs(CACHE_DIR, exist_ok=True)
        return
    total = sum(os.path.getsize(p) for _, p in files)
    limit = CACHE_MAX_GB * (1 << 30)
    for _, path in sorted(files):
        if total <= limit:
            break
        if path.endswith(keep_key + ".mp4"):
            continue
        try:
            size = os.path.getsize(path)
            os.remove(path)
            total -= size
        except OSError:
            pass


def prepare(url, minutes=0):
    """返回 (state, info)；state ∈ ready | running | error"""
    key = key_of(url, minutes)
    path = cache_path(key)
    if os.path.exists(path):
        return "ready", {"key": key, "size": os.path.getsize(path)}
    with _lock:
        job = _running.get(key)
        if job and job.get("error"):
            return "error", {"key": key, "error": job["error"]}
        if job:
            return "running", {"key": key, "size": job.get("size", 0),
                               "total": job.get("total", 0),
                               "elapsed": int(time.time() - job["started"])}
        _running[key] = {"started": time.time(), "size": 0, "error": None}

    def worker():
        tmp = path + ".part"
        try:
            info = ffprobe(internalize(url))
            _running[key]["total"] = int(float((info.get("format") or {}).get("size") or 0))
            evict_if_needed(key)
            cmd = build_cmd(internalize(url), info, tmp, minutes)
            last_err = ""
            for attempt in range(3):          # 115 偶发 403/断流，重试几次
                proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                while proc.poll() is None:
                    time.sleep(2)
                    try:
                        _running[key]["size"] = os.path.getsize(tmp)
                    except OSError:
                        pass
                last_err = (proc.stderr.read() or b"").decode(errors="replace").strip()
                if proc.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 1024:
                    break
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                time.sleep(2 * (attempt + 1))
            else:
                raise RuntimeError(last_err[-400:] or "ffmpeg failed")
            os.replace(tmp, path)
            _running[key]["size"] = os.path.getsize(path)
        except Exception as exc:  # noqa: BLE001
            _running[key]["error"] = str(exc)[:400]
            try:
                os.remove(tmp)
            except OSError:
                pass

    threading.Thread(target=worker, daemon=True).start()
    return "running", {"key": key, "size": 0, "elapsed": 0}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "mossdock-remux"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def body(self, code, data, ctype="application/json; charset=utf-8", extra=None):
        body = data.encode() if isinstance(data, str) else data
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        for k, v in (extra or []):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/")
        q = urllib.parse.parse_qs(parsed.query)
        url = (q.get("u") or [""])[0]
        if not url.startswith("http"):
            return self.body(400, json.dumps({"error": "missing u"}))
        try:
            if path.endswith("/info"):
                info = ffprobe(internalize(url))
                streams = [{"index": s.get("index"), "type": s.get("codec_type"),
                            "codec": s.get("codec_name"),
                            "lang": (s.get("tags") or {}).get("language"),
                            "title": (s.get("tags") or {}).get("title")}
                           for s in info.get("streams", [])]
                return self.body(200, json.dumps({"streams": streams}, ensure_ascii=False))
            if path.endswith("/subs"):
                idx = int((q.get("i") or ["0"])[0])
                out = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error",
                                      "-user_agent", UA, "-i", internalize(url),
                                      "-map", "0:s:%d" % idx, "-f", "srt", "pipe:1"],
                                     capture_output=True, timeout=300)
                if out.returncode != 0:
                    return self.body(502, out.stderr.decode(errors="replace")[:300],
                                     "text/plain; charset=utf-8")
                return self.body(200, out.stdout, "text/plain; charset=utf-8")
            minutes = int((q.get("m") or ["0"])[0] or 0)
            if path.endswith("/prepare"):
                state, meta = prepare(url, minutes)
                meta["state"] = state
                return self.body(200, json.dumps(meta, ensure_ascii=False))
            if path.endswith("/file"):
                return self.serve_file(url, minutes)
            if path.endswith("/open"):
                return self.open_page(url, minutes)
            return self.stream(url)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # noqa: BLE001
            try:
                self.body(500, json.dumps({"error": str(exc)[:300]}, ensure_ascii=False))
            except Exception:
                pass

    def open_page(self, url, minutes=0):
        html = (OPEN_HTML.replace("__U__", urllib.parse.quote(url, safe=""))
                          .replace("__M__", str(int(minutes))))
        return self.body(200, html, "text/html; charset=utf-8")

    def serve_file(self, url, minutes=0):
        path = cache_path(key_of(url, minutes))
        if not os.path.exists(path):
            return self.body(404, json.dumps({"error": "not ready"}))
        size = os.path.getsize(path)
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        code = 200
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m:
                if m.group(1):
                    start = int(m.group(1))
                if m.group(2):
                    end = min(int(m.group(2)), size - 1)
                code = 206
        length = end - start + 1
        self.send_response(code)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        self.send_header("Access-Control-Allow-Origin", "*")
        if code == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.end_headers()
        with open(path, "rb") as fh:
            fh.seek(start)
            left = length
            while left > 0:
                buf = fh.read(min(CHUNK, left))
                if not buf:
                    break
                self.wfile.write(buf)
                left -= len(buf)

    def stream(self, url):
        info = ffprobe(internalize(url))
        cmd = build_cmd(internalize(url), info, "-")[:-2]          # 去掉 -f mp4 输出目标
        cmd[cmd.index("+faststart")] = "frag_keyframe+empty_moov+default_base_moof"
        cmd += ["-f", "mp4", "pipe:1"]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.send_response(200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        try:
            while True:
                buf = proc.stdout.read(CHUNK)
                if not buf:
                    break
                self.wfile.write(b"%x\r\n" % len(buf) + buf + b"\r\n")
            self.wfile.write(b"0\r\n\r\n")
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            proc.kill()


OPEN_HTML = r"""<!doctype html><html lang=zh-CN><meta charset=utf-8>
<title>准备中…</title>
<style>body{background:#141618;color:#e6e8ea;font:15px/1.7 -apple-system,"Segoe UI",sans-serif;
display:flex;align-items:center;justify-content:center;height:100vh;margin:0}
#box{max-width:520px;text-align:center}h1{font-size:18px;font-weight:600}
#bar{height:6px;background:#22272d;border-radius:3px;overflow:hidden;margin:18px 0}
#bar>i{display:block;height:100%;width:0;background:#4dabf7;transition:width .4s}
.dim{color:#8b9299;font-size:13px}a{color:#4dabf7}</style>
<div id=box><h1 id=t>正在把片子转成可播放格式…</h1>
<div id=bar><i></i></div><div class=dim id=s>首次需要等一会，之后再看这部就是秒开</div>
<div class=dim id=alt style="margin-top:14px"></div></div>
<script>
const U=__U__;
const M=__M__;
if (M > 0) {
  const a = document.createElement('a');
  a.href = location.pathname + '?u=' + encodeURIComponent(U) + '&m=0';
  a.textContent = '要整部？点这里（很慢，可能几十分钟）';
  document.getElementById('alt').appendChild(a);
}
const API=location.pathname.replace(/\/open$/,"");
async function poll(){
 try{const r=await fetch(API+"/prepare?u="+encodeURIComponent(U)+"&m="+M);const d=await r.json();
  const mb=(d.size||0)/1048576;
  if(d.state==="ready"){document.getElementById("t").textContent="准备好了，正在打开 asbplayer…";
   document.getElementById("bar").firstElementChild.style.width="100%";
   location.href="https://app.asbplayer.dev/?video="+encodeURIComponent(location.origin+API+"/file?u="+encodeURIComponent(U)+"&m="+M);return}
  if(d.state==="error"){document.getElementById("t").textContent="转换失败";
   document.getElementById("s").textContent=d.error||"未知错误";return}
  const tot=(d.total||0)/1048576;
  const pct=tot>0?Math.min(99,Math.round(mb/tot*100)):0;
  document.getElementById("bar").firstElementChild.style.width=pct+"%";
  const el=d.elapsed||0;
  const eta=(pct>2&&el>5)?Math.max(1,Math.round(el*(100-pct)/pct)):0;
  document.getElementById("s").textContent="已转 "+mb.toFixed(0)+" MB"+(tot>0?" / "+tot.toFixed(0)+" MB（"+pct+"%）":"")+
    " · 用了 "+el+" 秒"+(eta?" · 预计还需约 "+Math.round(eta/60)+" 分钟":"")+
    (M?"　（只转前 "+M+" 分钟）":"");
 }catch(e){document.getElementById("s").textContent="等待服务…"}
 setTimeout(poll,3000)}
poll();
</script>"""


def main():
    os.makedirs(CACHE_DIR, exist_ok=True)
    port = int(sys.argv[1] if len(sys.argv) > 1 else 8080)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
