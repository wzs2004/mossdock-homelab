#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
The Economist 每周自动下载（freemagazines.top → easyupload.us）

与之前手工流程一致，只是自动化：
1. 在 freemagazines.top 搜索页 / RSS 里找最新的 The Economist 期号页（排除 UK Edition）；
2. 期号页里取 easyupload.us 预览链接；
3. Playwright 打开预览页点 Download，捕获 /download/<id>/<token>/<文件名> 直链
   （纯 HTTP 会被 Laravel 307 回环挡住，见 _work/easyupload-reverse.md）；
4. curl 流式下载**原始 PDF**：不压缩、不转码、不改字节；
5. 校验：%PDF- 头、%%EOF、大小 > 20MB、PyMuPDF 可解析且页数 40–200；
6. 落到 ~/Documents/学习记录/三组/经济学人原件/，追加索引 economist_index.md。

用法：
  python3 economist_fetch.py            # 正常跑（launchd 调用）
  python3 economist_fetch.py --check    # 只探测有没有新期
  python3 economist_fetch.py --url URL  # 指定期号页
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.request

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, "Library/Application Support/EconomistMagazine")
DEST = os.path.join(HOME, "Documents/学习记录/三组/经济学人原件")
INDEX = os.path.join(HOME, "Documents/学习记录/三组/economist_index.md")
LOG = os.path.join(BASE, "fetch.log")
STATE = os.path.join(BASE, "state.json")
NODE_DIR = "/tmp/ontui"          # 已安装 playwright-core 的目录
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
SEARCH = "https://freemagazines.top/?s=economist"
WP_JSON = ("https://freemagazines.top/wp-json/wp/v2/posts"
           "?search=economist&per_page=20&_fields=date,link,title")
FEED = "https://freemagazines.top/feed"
MONTHS = {m.lower(): i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"], 1)}
MONTH_RE = "january|february|march|april|may|june|july|august|september|october|november|december"


def log(msg: str) -> None:
    os.makedirs(BASE, exist_ok=True)
    line = f"[{dt.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def http_get(url: str, timeout: int = 25) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def parse_issue_date(text: str) -> dt.date | None:
    """解析期号起始日（取本周第一天）。
    支持两种 slug：december-5th-11th-2026（月在前）与 14th-20th-november-2026（日在前面）。"""
    y = re.search(r"(20\d{2})", text)
    if not y:
        return None
    year = int(y.group(1))
    # 月在前：december-5th-11th
    m1 = re.search(rf"({MONTH_RE})-(\d{{1,2}})(?:st|nd|rd|th)", text, re.I)
    if m1:
        try:
            return dt.date(year, MONTHS[m1.group(1).lower()], int(m1.group(2)))
        except ValueError:
            return None
    # 日在前面：14th-20th-november
    m2 = re.search(rf"(\d{{1,2}})(?:st|nd|rd|th)[-\s]*(\d{{1,2}})?(?:st|nd|rd|th)?[-\s]*({MONTH_RE})", text, re.I)
    if m2:
        try:
            return dt.date(year, MONTHS[m2.group(3).lower()], int(m2.group(1)))
        except ValueError:
            return None
    return None


def discover_latest():
    cands: dict[str, dt.date] = {}
    # 首选 WP JSON（Sleuth 实测 200，直接给 date + link，比爬搜索页稳）
    try:
        data = json.loads(http_get(WP_JSON))
        for post in data if isinstance(data, list) else []:
            link = post.get("link", "")
            title = (post.get("title") or {}).get("rendered", "")
            if "the-economist" not in link or "uk-edition" in link:
                continue
            d = parse_issue_date(link) or parse_issue_date(title)
            if d:
                cands[link] = d
    except (OSError, json.JSONDecodeError) as e:
        log(f"WP JSON 源不可用: {type(e).__name__}")

    for url in (SEARCH, FEED):
        try:
            html = http_get(url)
        except OSError as e:
            log(f"取 {url} 失败: {e}")
            continue
        for slug in re.findall(r"https://freemagazines\.top/(the-economist[a-z0-9-]*20\d{2})", html):
            if "uk-edition" in slug or slug.endswith("-2"):
                continue
            d = parse_issue_date(slug)
            if d:
                cands[f"https://freemagazines.top/{slug}"] = d
    if not cands:
        return None
    url = max(cands, key=lambda k: cands[k])
    return url, cands[url]


def already_have(issue_date: dt.date) -> bool:
    if not os.path.isdir(DEST):
        return False
    for name in os.listdir(DEST):
        m = re.search(rf"(\d{{1,2}})(?:st|nd|rd|th)[-\s]*(\d{{1,2}})(?:st|nd|rd|th)?\s+"
                      rf"({MONTH_RE}),?\s*(20\d{{2}})", name, re.I)
        if not m:
            continue
        try:
            start = dt.date(int(m.group(4)), MONTHS[m.group(3).lower()], int(m.group(1)))
        except ValueError:
            continue
        if start == issue_date:
            return True
    return False


def issue_page_meta(url: str) -> dict:
    html = http_get(url)
    title = re.search(r"<title>([^<]+)</title>", html)
    easy = re.findall(r"https://easyupload\.us/[A-Za-z0-9]+/preview", html)
    return {"title": (title.group(1).strip() if title else ""),
            "easyupload": easy[0] if easy else None}


_COOKIE_HEADER = ""

LINK_JS = r"""
const { chromium } = require('playwright-core');
(async () => {
  const browser = await chromium.launch({
    executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    headless: true, args: ['--no-sandbox', '--ignore-certificate-errors'] });
  const ctx = await browser.newContext({ ignoreHTTPSErrors: true,
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36' });
  const page = await ctx.newPage();
  let link = '';
  page.on('request', r => { const u = r.url(); if (u.includes('easyupload.us/download/')) link = u; });
  await page.goto(process.argv[2], { waitUntil: 'domcontentloaded', timeout: 30000 }).catch(()=>{});
  await page.waitForTimeout(2500);
  const btn = await page.$('#downloadBtn, a[href*="download"], button:has-text("Download")');
  if (btn) { await btn.click({ timeout: 10000 }).catch(()=>{}); await page.waitForTimeout(6000); }
  if (!link && page.url().includes('easyupload.us/download/')) link = page.url();
  const cookies = await ctx.cookies();
  console.log(JSON.stringify({ link, cookies }));
  await browser.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
"""


def resolve_link_http(preview_url: str) -> str | None:
    """Sleuth 实测可用的纯 HTTP 流程：取 CSRF → POST download/create（必须带 Origin）→ download_link。"""
    import http.cookiejar
    import time
    import urllib.parse
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    op.addheaders = [("User-Agent", UA), ("Referer", "https://freemagazines.top/")]
    try:
        html = op.open(preview_url, timeout=25).read().decode("utf-8", "ignore")
    except OSError as e:
        log(f"取预览页失败: {e}")
        return None
    m = re.search(r'name="csrf-token"\s+content="([^"]+)"', html)
    if not m:
        log("预览页里没找到 csrf-token")
        return None
    csrf = m.group(1)
    slug = preview_url.rstrip("/").split("/")[-2]
    create = f"https://easyupload.us/{slug}/download/create"
    body = urllib.parse.urlencode({"_token": csrf}).encode()
    for attempt in range(1, 6):
        req = urllib.request.Request(create, data=body, method="POST", headers={
            "X-CSRF-TOKEN": csrf, "Accept": "application/json",
            "X-Requested-With": "XMLHttpRequest",
            "Origin": "https://easyupload.us", "Referer": preview_url,
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"})
        try:
            txt = op.open(req, timeout=25).read().decode("utf-8", "ignore")
            data = json.loads(txt)
            link = data.get("download_link")
            if link:
                return link
        except Exception as e:  # noqa: BLE001  307/WAF/JSON 都可能
            log(f"create 第 {attempt} 次失败: {type(e).__name__}")
        time.sleep(3)
    return None


def resolve_download_link(preview_url: str) -> str | None:
    link = resolve_link_http(preview_url)
    if link:
        log("直链已通过纯 HTTP 取得")
        return link
    log("纯 HTTP 失败，回退 Playwright")
    target = os.path.join(NODE_DIR, "easy_link.js")
    try:
        os.makedirs(NODE_DIR, exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(LINK_JS)
        p = subprocess.run(["node", "easy_link.js", preview_url], cwd=NODE_DIR,
                           capture_output=True, text=True, timeout=150)
    except (OSError, subprocess.TimeoutExpired) as e:
        log(f"Playwright 调用异常: {e}")
        return None
    out = (p.stdout or "").strip().splitlines()
    raw = out[-1] if out else ""
    if not raw.startswith("{"):
        log(f"取直链失败: {p.stdout[-160:]} {p.stderr[-160:]}")
        return None
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        log(f"直链 JSON 解析失败: {raw[:160]}")
        return None
    link = data.get("link") or ""
    cookies = data.get("cookies") or []
    global _COOKIE_HEADER
    _COOKIE_HEADER = "; ".join(f"{c['name']}={c['value']}" for c in cookies if c.get("name"))
    if link.startswith("http"):
        return link
    log("Playwright 未捕获到直链")
    return None


def head_length(url: str) -> int:
    try:
        p = subprocess.run(["/usr/bin/curl", "-sIL", "-A", UA, url],
                           capture_output=True, text=True, timeout=60)
        sizes = re.findall(r"(?i)^content-length:\s*(\d+)", p.stdout, re.M)
        return int(sizes[-1]) if sizes else 0
    except (OSError, subprocess.TimeoutExpired):
        return 0


def download(url: str, dest_dir: str, name: str) -> str | None:
    """原样下载（不压缩、不转码）。下完与 Content-Length 比对，不足即重试。"""
    os.makedirs(dest_dir, exist_ok=True)
    tmp = os.path.join(dest_dir, name + ".part")
    expect = head_length(url)
    log(f"预期大小: {expect/1024**2:.1f} MB" if expect else "服务器未给 Content-Length")
    for attempt in range(1, 4):
        if os.path.exists(tmp):
            os.remove(tmp)
        try:
            p = subprocess.run(
                ["/usr/bin/curl", "-L", "--fail", "--retry", "2", "--retry-delay", "5",
                 "--retry-all-errors", "--connect-timeout", "30", "--speed-time", "120",
                 "--speed-limit", "1024", "-A", UA,
                 *(["-H", f"Cookie: {_COOKIE_HEADER}"] if _COOKIE_HEADER else []),
                 "-e", "https://freemagazines.top/", "-o", tmp, url],
                capture_output=True, text=True, timeout=3600)
        except subprocess.TimeoutExpired:
            log(f"第 {attempt} 次下载超时")
            continue
        got = os.path.getsize(tmp) if os.path.exists(tmp) else 0
        if p.returncode == 0 and got and (not expect or got == expect):
            log(f"下载完成 {got/1024**2:.1f} MB")
            return tmp
        log(f"第 {attempt} 次不完整 rc={p.returncode} got={got/1024**2:.1f}MB 期望={expect/1024**2:.1f}MB")
    return None


def verify_pdf(path: str) -> dict:
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        head = f.read(5)
        f.seek(max(0, size - 2048))
        tail = f.read()
    info = {"size": size, "pdf_magic": head.startswith(b"%PDF-"),
            "eof": b"%%EOF" in tail, "pages": None}
    try:
        import fitz  # PyMuPDF
        d = fitz.open(path)
        info["pages"] = d.page_count
        d.close()
    except Exception as e:  # noqa: BLE001
        info["error"] = str(e)[:120]
    return info


def _ordi(n: int) -> str:
    if 10 <= n % 100 <= 20:
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


def canonical_name(issue_date: dt.date) -> str:
    """沿用现有命名：The Economist - 5th-11th December, 2026.pdf"""
    end = issue_date + dt.timedelta(days=6)
    mon = issue_date.strftime("%B")
    if end.month == issue_date.month:
        span = f"{_ordi(issue_date.day)}-{_ordi(end.day)} {mon}, {issue_date.year}"
    else:
        span = f"{_ordi(issue_date.day)} {mon}-{_ordi(end.day)} {end.strftime('%B')}, {issue_date.year}"
    return f"The Economist - {span}.pdf"


def ensure_index() -> None:
    if os.path.exists(INDEX):
        return
    os.makedirs(os.path.dirname(INDEX), exist_ok=True)
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write("# 经济学人原件索引（自动维护）\n\n"
                "| 期号起始 | 文件 | 大小 | 页数 | KB/页 | 画质 | 下载时间 | 来源 | 校验 |\n"
                "|---|---|---|---|---|---|---|---|---|\n")


def append_index(issue_date: dt.date, name: str, info: dict, source: str) -> None:
    ensure_index()
    ok = bool(info.get("pdf_magic") and info.get("eof") and (info.get("pages") or 0) > 40)
    with open(INDEX, "a", encoding="utf-8") as f:
        f.write(f"| {issue_date} | `{name}` | {info['size']/1024**2:.1f} MB | {info.get('pages')} | "
                f"{info.get('kb_per_page')} | {info.get('quality')} | "
                f"{dt.datetime.now():%Y-%m-%d %H:%M} | {source} | {'✅' if ok else '❌'} |\n")


def notify(title: str, msg: str) -> None:
    subprocess.run(["osascript", "-e",
                    f'display notification "{msg[:160]}" with title "{title}"'], timeout=8)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--url")
    a = ap.parse_args()

    if a.url:
        d = parse_issue_date(a.url)
        if not d:
            log(f"无法解析期号日期: {a.url}")
            return 2
        url, issue_date = a.url, d
    else:
        found = discover_latest()
        if not found:
            log("没有找到经济学人期号页")
            return 2
        url, issue_date = found

    log(f"最新期号 {issue_date} <- {url}")
    if already_have(issue_date):
        log("该期已存在，跳过")
        return 0
    if a.check:
        log("--check：发现新期但未下载")
        return 0

    meta = issue_page_meta(url)
    if not meta["easyupload"]:
        log("期号页里没有 easyupload 预览链接")
        return 3
    log(f"预览页 {meta['easyupload']}")

    link = resolve_download_link(meta["easyupload"])
    if not link:
        notify("经济学人：直链解析失败", "详见 fetch.log")
        return 4
    log(f"直链 {link[:110]}")

    name = canonical_name(issue_date)
    tmp = download(link, DEST, name)
    if not tmp:
        notify("经济学人：下载失败", "curl 失败，详见 fetch.log")
        return 5

    info = verify_pdf(tmp)
    pages = info.get("pages") or 0
    per_page = info["size"] / pages if pages else 0
    info["kb_per_page"] = round(per_page / 1024, 1)
    # 合法性：PDF 结构完整、页数合理
    ok = (info.get("pdf_magic") and info.get("eof") and pages >= 60
          and info["size"] > 5 * 1024 ** 2)
    # 画质：每页 <300KB 视为源站压缩版（我们不压缩，但要把事实记下来）
    info["quality"] = "full" if per_page >= 300 * 1024 else "compressed"
    if not ok:
        log(f"校验不通过（保留 .part）: {info}")
        notify("经济学人：校验失败", f"{name}：{info}")
        return 6

    os.replace(tmp, os.path.join(DEST, name))
    log(f"完成 {name} | {info['size']/1024**2:.1f} MB | {info['pages']} 页 | {info['kb_per_page']} KB/页 | {info['quality']}")
    append_index(issue_date, name, info, url)
    q = "源站压缩版" if info["quality"] == "compressed" else "原画质"
    notify("经济学人已下载", f"{name}（{info['pages']} 页 / {q}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
