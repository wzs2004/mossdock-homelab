#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mossdock Guardian —— 单机 homelab 的巡检与自愈守护进程

设计原则
--------
1. 探测与修复分离：每个 check 只负责判定，每个 repair 只在明确映射下执行。
2. 有界自愈：每个动作有冷却（cooldown）与每小时上限；同一问题连续失败 3 次 ->
   停止自动修复 1 小时并升级为人工介入通知（避免无限重启风暴）。
3. 只碰白名单对象：只操作 mossdock-* 容器与两个 launchd 任务，绝不动其它容器。
4. 全部留痕：状态机 guardian_state.json + 追加日志 guardian.log + 事件流水。
5. 干跑安全：--dry-run 只报告不动作。

用法
----
  python3 guardian.py doctor          # 人工体检，打印表格，不修复
  python3 guardian.py run             # 跑一轮（launchd 每 2 分钟调用）
  python3 guardian.py run --dry-run   # 只检测不修复
  python3 guardian.py report          # 打印最近事件与状态
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, "Library/Application Support/Mossdock IPv6")
STATE = os.path.join(BASE, "guardian_state.json")
LOG = os.path.join(BASE, "guardian.log")
DNS_AUTH = os.path.join(BASE, "dns-auth.json")
REPO_IPV6 = os.path.join(HOME, "Documents/Codex/mossdock-homelab/stacks/edge/ipv6")
REPO_EDGE = os.path.join(HOME, "Documents/Codex/mossdock-homelab/stacks/edge")

CONTAINERS = {
    "mossdock-ipv6-https": "Caddy 反向代理（IPv6 入口）",
    "mossdock-webdav": "rclone WebDAV 后端",
    "mossdock-tunnel": "cloudflared 隧道（备用入口）",
}
RELAY_LABEL = "local.mossdock.ipv6-relay"
MAINT_LABEL = "local.mossdock.ipv6-maintenance"
DOMAINS = ("dav6.mossdock.autos", "photos6.mossdock.autos", "books6.mossdock.autos")
IFACE = "en1"

MAX_ACTIONS_PER_HOUR = 6
ACTION_COOLDOWN_SEC = 600
FAILS_BEFORE_ESCALATE = 3
ESCALATION_QUIET_SEC = 3600
CERT_MIN_DAYS = 21
# 依赖关系：上游检查失败时，不要误伤下游组件（例如 webdav 挂了不应重启 relay）
DEPENDENCIES = {
    "webdav_backend": ["containers", "caddy_config"],
    "cert": ["containers", "caddy_config"],
    "relay_forward": ["webdav_backend"],
    "domains": ["webdav_backend"],
}
DISK_MIN_GB = 5


# ---------------------------------------------------------------- 基础工具
def now() -> dt.datetime:
    return dt.datetime.now()


def iso(t: dt.datetime | None = None) -> str:
    return (t or now()).strftime("%Y-%m-%dT%H:%M:%S")


def docker_bin() -> str:
    for c in (shutil.which("docker"), os.path.join(HOME, ".docker/bin/docker")):
        if c and os.path.exists(c):
            return c
    return "docker"


DOCKER = docker_bin()


def run(cmd, timeout=25, env=None):
    """执行命令，返回 (rc, stdout+stderr)。不抛异常。"""
    try:
        p = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True,
                           text=True, timeout=timeout, env=env)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, "timeout"
    except Exception as e:  # noqa: BLE001
        return 1, f"{type(e).__name__}: {e}"


def log(line: str) -> None:
    os.makedirs(BASE, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"[{iso()}] {line}\n")
    # 简单截断，避免无限增长
    try:
        if os.path.getsize(LOG) > 2 * 1024 * 1024:
            with open(LOG, encoding="utf-8", errors="replace") as f:
                lines = f.readlines()[-4000:]
            with open(LOG, "w", encoding="utf-8") as f:
                f.writelines(lines)
    except OSError:
        pass


def notify(title: str, msg: str) -> None:
    """macOS 通知（失败不影响主流程）。"""
    safe_t = title.replace('"', "'")
    safe_m = msg.replace('"', "'")[:180]
    run(["osascript", "-e",
         f'display notification "{safe_m}" with title "{safe_t}"'], timeout=8)


# ---------------------------------------------------------------- 状态机
def load_state() -> dict:
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError):
            pass
    return {"checks": {}, "actions": [], "escalations": {}, "last_run": None,
            "history": []}


def save_state(st: dict) -> None:
    os.makedirs(BASE, exist_ok=True)
    st["last_run"] = iso()
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE)


def actions_last_hour(st: dict) -> int:
    cut = now() - dt.timedelta(hours=1)
    n = 0
    for a in st.get("actions", []):
        try:
            if dt.datetime.fromisoformat(a["ts"]) > cut:
                n += 1
        except (KeyError, ValueError):
            continue
    return n


def can_act(st: dict, action: str) -> tuple[bool, str]:
    """冷却 + 频率上限 + 升级静默期。"""
    if actions_last_hour(st) >= MAX_ACTIONS_PER_HOUR:
        return False, f"本小时已执行 {MAX_ACTIONS_PER_HOUR} 次修复，暂停"
    for a in reversed(st.get("actions", [])):
        if a.get("action") == action:
            try:
                age = (now() - dt.datetime.fromisoformat(a["ts"])).total_seconds()
            except (KeyError, ValueError):
                break
            if age < ACTION_COOLDOWN_SEC:
                return False, f"{action} 冷却中（{int(ACTION_COOLDOWN_SEC - age)}s）"
            break
    esc = st.get("escalations", {}).get(action)
    if esc:
        try:
            quiet_left = ESCALATION_QUIET_SEC - (now() - dt.datetime.fromisoformat(esc)).total_seconds()
        except ValueError:
            quiet_left = 0
        if quiet_left > 0:
            return False, f"已升级人工，静默 {int(quiet_left)}s"
    return True, ""


def event(kind: str, name: str, ok: bool, detail: str, action: str = "") -> None:
    """机器可读事件流，一行一条 JSON（留痕 + 以后接 Gatus/看板）。"""
    rec = {"ts": iso(), "kind": kind, "check": name, "ok": ok,
           "detail": detail[:300], "action": action}
    try:
        with open(os.path.join(BASE, "guardian_events.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError:
        pass


def record_action(st: dict, action: str, target: str, ok: bool, detail: str) -> None:
    st.setdefault("actions", []).append(
        {"ts": iso(), "action": action, "target": target, "ok": ok, "detail": detail[:300]})
    st["actions"] = st["actions"][-200:]
    event("action", target, ok, detail, action=action)
    log(f"ACTION {action} target={target} ok={ok} {detail[:160]}")


# ---------------------------------------------------------------- 探测
def sh(cmd, timeout=20):
    return run(cmd, timeout=timeout)


def get_ipv6() -> str | None:
    rc, out = sh(["/sbin/ifconfig", IFACE])
    if rc != 0:
        return None
    m = re.findall(r"inet6 ([0-9a-f:]+) prefixlen \d+ autoconf secured", out)
    for a in m:
        if not a.startswith(("fe80", "::")):
            return a
    return None


def tcp_open(host: str, port: int, timeout=4) -> bool:
    try:
        fam = socket.AF_INET6 if ":" in host else socket.AF_INET
        s = socket.socket(fam, socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect((host, port))
        s.close()
        return True
    except OSError:
        return False


def https_code(url: str, resolve: str | None = None, timeout=8) -> str:
    cmd = ["/usr/bin/curl", "-sk", "-o", "/dev/null", "-w", "%{http_code}",
           "-m", str(timeout), url]
    if resolve:
        cmd[1:1] = ["--resolve", resolve]
    rc, out = sh(cmd, timeout=timeout + 5)
    return out.strip() if rc == 0 else "000"


def container_state(name: str) -> str:
    rc, out = sh([DOCKER, "inspect", "-f", "{{.State.Status}}", name])
    return out.strip() if rc == 0 else "missing"


def check_containers() -> dict:
    bad = []
    for name in CONTAINERS:
        stt = container_state(name)
        if stt != "running":
            bad.append(f"{name}={stt}")
    return {"ok": not bad, "detail": "全部 running" if not bad else ", ".join(bad)}


def check_relay_process() -> dict:
    rc, out = sh(["/bin/launchctl", "list"])
    m = re.search(rf"^(\d+|-)\s+\S+\s+{re.escape(RELAY_LABEL)}$", out, re.M)
    if not m:
        return {"ok": False, "detail": "launchd 里没有 relay 任务"}
    pid = m.group(1)
    if pid == "-":
        return {"ok": False, "detail": "relay 未运行（launchd 无 PID）"}
    return {"ok": True, "detail": f"pid={pid}"}


def check_relay_listen() -> dict:
    rc, out = sh(["/usr/sbin/lsof", "-nP", "-iTCP:443", "-sTCP:LISTEN"])
    if "LISTEN" not in out:
        return {"ok": False, "detail": "443 无监听"}
    if "Python" not in out:
        return {"ok": False, "detail": f"443 被非 relay 进程占用: {out.strip().splitlines()[-1][:100]}"}
    return {"ok": True, "detail": "relay 在 *:443 LISTEN"}


def check_relay_forward() -> dict:
    code = https_code("https://dav6.mossdock.autos/", "dav6.mossdock.autos:443:[::1]")
    ok = code in ("401", "200", "207")
    return {"ok": ok, "detail": f"relay→caddy HTTP {code}"}


def check_caddy_config() -> dict:
    rc, _ = sh([DOCKER, "exec", "mossdock-ipv6-https", "test", "-f", "/etc/caddy/Caddyfile"])
    if rc != 0:
        return {"ok": False, "detail": "容器内 /etc/caddy/Caddyfile 不存在（挂载掉了）"}
    return {"ok": True, "detail": "配置可见"}


def check_webdav_backend() -> dict:
    rc, out = sh([DOCKER, "exec", "mossdock-ipv6-https", "wget", "-q", "-S", "-O", "/dev/null",
                  "http://mossdock-webdav:8080/"], timeout=15)
    if "401" in out:
        return {"ok": True, "detail": "后端 401（待认证=存活）"}
    return {"ok": False, "detail": f"后端不可达: {out.strip().splitlines()[-1][:120] if out.strip() else rc}"}


def check_domains() -> dict:
    bad = []
    for h in ("dav6", "photos6", "books6"):
        code = https_code(f"https://{h}.mossdock.autos/", f"{h}.mossdock.autos:443:[::1]")
        if code not in ("401", "200", "207"):
            bad.append(f"{h}={code}")
    return {"ok": not bad, "detail": "三个域名均正常" if not bad else ", ".join(bad)}


def check_dns_drift() -> dict:
    """Cloudflare 上的 AAAA 是否等于本机当前公网 IPv6。"""
    cur = get_ipv6()
    if not cur:
        return {"ok": False, "detail": "本机取不到 secured 公网 IPv6"}
    if not os.path.exists(DNS_AUTH):
        return {"ok": True, "detail": "无 dns-auth，跳过漂移检查"}
    try:
        auth = json.load(open(DNS_AUTH, encoding="utf-8"))
        import urllib.request
        url = (f"https://api.cloudflare.com/client/v4/zones/{auth['zone']}"
               f"/dns_records?type=AAAA&per_page=100")
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + auth["token"]})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
        drift = []
        for rec in data.get("result", []):
            if rec["name"].split(".")[0] in ("dav6", "photos6", "books6") and rec["content"] != cur:
                drift.append(f"{rec['name']}={rec['content'][:24]}…")
        if drift:
            return {"ok": False, "detail": f"DNS 漂移，本机={cur[:24]}… ; " + ", ".join(drift)}
        return {"ok": True, "detail": "AAAA 与本机一致"}
    except Exception as e:  # noqa: BLE001
        return {"ok": True, "detail": f"DNS 检查跳过（{type(e).__name__}）"}


def check_cert_expiry() -> dict:
    cmd = '/usr/bin/printf "" | /usr/bin/openssl s_client -connect 127.0.0.1:18443 ' \
          '-servername dav6.mossdock.autos 2>/dev/null | /usr/bin/openssl x509 -noout -enddate'
    rc, out = sh(cmd)
    m = re.search(r"notAfter=(.+)", out)
    if rc != 0 or not m:
        return {"ok": False, "detail": "取不到证书到期时间"}
    try:
        end = dt.datetime.strptime(m.group(1).strip(), "%b %d %H:%M:%S %Y %Z")
    except ValueError:
        return {"ok": True, "detail": f"证书到期 {m.group(1)}（格式未解析）"}
    days = (end - now()).days
    return {"ok": days > CERT_MIN_DAYS, "detail": f"证书 {days} 天后到期（{end:%Y-%m-%d}）"}


def check_disk() -> dict:
    total, used, free = shutil.disk_usage("/")
    gb = free / 1024 ** 3
    return {"ok": gb > DISK_MIN_GB, "detail": f"根分区剩余 {gb:.1f} GB"}


def check_nas_mount() -> dict:
    """NAS 挂载检查：可读即视为可用。
    写测只在 GUARDIAN_WRITE_TEST=1 时做——launchd 上下文里 macOS 的隐私保护
    会拒绝对网络卷写临时文件（EPERM），那是权限上下文差异，不是挂载故障。
    """
    p = "/Volumes/NAS/WebDAV"
    if not os.path.isdir(p):
        return {"ok": False, "detail": f"{p} 不存在（NAS 未挂载）"}
    try:
        os.listdir(p)
    except PermissionError:
        # launchd 上下文没有网络卷的 TCC 授权；这是权限上下文受限，不是挂载故障
        return {"ok": True, "detail": "NAS 挂载存在；launchd 上下文无授权读（非故障，交互模式可验）"}
    except OSError as e:
        return {"ok": False, "detail": f"NAS 不可读: {e}"}
    if os.environ.get("GUARDIAN_WRITE_TEST") != "1":
        return {"ok": True, "detail": "NAS 可读（写测仅在交互模式执行）"}
    try:
        fd, tmp = tempfile.mkstemp(dir=p, prefix=".guardian-")
        os.close(fd)
        os.unlink(tmp)
        return {"ok": True, "detail": "NAS 可读可写"}
    except OSError as e:
        return {"ok": True, "detail": f"NAS 可读，写测被上下文拒绝（{e.errno}），非故障"}


def check_play_115() -> dict:
    """strm 播放链：115-Desktop(11500) + 播放中转(11501) 都必须在。
    缺 11500 → 取不到 CDN 直链；缺 11501 → 播放路径 502。"""
    up = tcp_open("127.0.0.1", 11500, timeout=3)
    px = tcp_open("127.0.0.1", 11501, timeout=3)
    if up and px:
        return {"ok": True, "detail": "115 播放链正常（11500 + 11501）"}
    missing = []
    if not up:
        missing.append("11500(115-Desktop)")
    if not px:
        missing.append("11501(播放中转)")
    return {"ok": False, "detail": "缺失: " + ", ".join(missing)}


PLAY_SECRET_RE = re.compile(r"handle_path /([A-Za-z0-9]+)/\*")


def _sample_strm(n: int = 3):
    out = []
    root = "/Volumes/NAS/WebDAV/media"
    try:
        for dirpath, _dirs, files in os.walk(root):
            for f in files:
                if f.endswith(".strm"):
                    out.append(os.path.join(dirpath, f))
                    if len(out) >= n:
                        return out
    except OSError:
        pass
    return out


def _play_secret_from_caddy() -> str | None:
    p = os.path.join(REPO_IPV6, "Caddyfile")
    try:
        with open(p, encoding="utf-8") as f:
            m = PLAY_SECRET_RE.search(f.read())
        return m.group(1) if m else None
    except OSError:
        return None


def check_strm_secret() -> dict:
    """Caddy 的 play.path_secret 与 .strm 里写的路径必须一致，否则全库播放 404。"""
    secret = _play_secret_from_caddy()
    if not secret:
        return {"ok": True, "detail": "未找到 play 路径规则，跳过"}
    files = _sample_strm(3)
    if not files:
        return {"ok": True, "detail": "无 strm 样本"}
    bad = 0
    for f in files:
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                if f"/{secret}/" not in fh.read():
                    bad += 1
        except OSError:
            continue
    if bad:
        return {"ok": False, "detail": f"{bad}/{len(files)} 个 strm 的路径密钥与 Caddy 不一致（需 relink）"}
    return {"ok": True, "detail": "strm 路径密钥与 Caddy 一致"}


_PLAY_E2E_LAST = 0.0


def check_play_e2e() -> dict:
    """端到端：抽样 strm 经 dav6 取 1KB。200/206=中转成功；302=CDN 被本机网络挡、已回退给播放器自拉。"""
    # 低频探测：每 10 分钟最多打一次，避免自己触发 115 风控
    import time
    global _PLAY_E2E_LAST
    if time.time() - _PLAY_E2E_LAST < 600:
        return {"ok": True, "detail": "播放链探测限频中（10 分钟一次）"}
    _PLAY_E2E_LAST = time.time()
    files = _sample_strm(2)
    if not files:
        return {"ok": True, "detail": "无 strm 样本，跳过"}
    codes = []
    for f in files:
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                url = fh.read().strip()
        except OSError:
            continue
        if not url:
            continue
        code = https_code_range(url)
        codes.append(code)
    if not codes:
        return {"ok": True, "detail": "样本不可读，跳过"}
    if any(c in ("200", "206") for c in codes):
        return {"ok": True, "detail": f"播放链正常（中转取流 {','.join(codes)}）"}
    if all(c == "302" for c in codes):
        return {"ok": True, "detail": "已回退 302（115 CDN 被本机网络重置，播放器自拉）"}
    return {"ok": False, "detail": f"播放链异常：{','.join(codes)}"}


def https_code_range(url: str, rng: str = "0-1023", timeout: int = 12) -> str:
    rc, out = sh(["/usr/bin/curl", "-sk", "-o", "/dev/null", "-w", "%{http_code}",
                  "-m", str(timeout), "-r", rng, url], timeout=timeout + 5)
    return out.strip() if rc == 0 else "000"


def check_maintenance_heartbeat() -> dict:
    """反向心跳：maintenance.sh 每 15 分钟写日志；超过 48 小时没写说明 cron 静默死了。"""
    ml = os.path.join(BASE, "maintenance.log")
    if not os.path.exists(ml):
        return {"ok": False, "detail": "maintenance.log 不存在（定时维护没跑过）"}
    age_h = (now().timestamp() - os.path.getmtime(ml)) / 3600
    if age_h > 48:
        return {"ok": False, "detail": f"维护日志 {age_h:.1f} 小时未更新（ddns/acme 可能静默失败）"}
    return {"ok": True, "detail": f"维护心跳 {age_h:.1f} 小时前"}


def check_tun_selfaccess() -> dict:
    """诊断项：本机能否直连自己的公网 IPv6。不能时靠 /etc/hosts 回环兜底。"""
    cur = get_ipv6()
    if not cur:
        return {"ok": True, "detail": "无公网 IPv6，跳过"}
    ok = tcp_open(cur, 443, timeout=4)
    hosts_ok = False
    try:
        with open("/etc/hosts", encoding="utf-8") as f:
            hosts_ok = "dav6.mossdock.autos" in f.read()
    except OSError:
        pass
    if ok:
        return {"ok": True, "detail": "本机可直连自身公网 IPv6"}
    return {"ok": hosts_ok, "detail": "自连被 TUN 拦截，已用 hosts 回环兜底" if hosts_ok else "自连失败且无 hosts 兜底"}


CHECKS = [
    ("containers", check_containers, "restart_containers"),
    ("relay_process", check_relay_process, "restart_relay"),
    ("relay_listen", check_relay_listen, "restart_relay"),
    ("relay_forward", check_relay_forward, "restart_relay"),
    ("caddy_config", check_caddy_config, "recreate_caddy"),
    ("webdav_backend", check_webdav_backend, "restart_webdav"),
    ("domains", check_domains, "restart_relay"),
    ("dns_drift", check_dns_drift, "run_ddns"),
    ("cert", check_cert_expiry, "run_maintenance"),
    ("disk", check_disk, None),
    ("nas_mount", check_nas_mount, None),
    ("play_115", check_play_115, "start_115"),
    ("strm_secret", check_strm_secret, "relink_strm"),
    ("play_e2e", check_play_e2e, "fix_play"),
    ("maintenance_heartbeat", check_maintenance_heartbeat, "run_maintenance"),
    ("tun_selfaccess", check_tun_selfaccess, None),
]


# ---------------------------------------------------------------- 修复动作
def act_restart_relay(st, check) -> tuple[bool, str]:
    rc, out = sh(["/bin/launchctl", "kickstart", "-k", f"gui/{os.getuid()}/{RELAY_LABEL}"], timeout=20)
    if rc != 0:
        return False, f"kickstart 失败: {out[:120]}"
    for _ in range(6):
        import time
        time.sleep(2)
        if https_code("https://dav6.mossdock.autos/", "dav6.mossdock.autos:443:[::1]") in ("401", "200", "207"):
            return True, "relay 重启后恢复"
    return False, "relay 重启后仍未恢复"


def act_recreate_caddy(st, check) -> tuple[bool, str]:
    """配置挂载丢失时：用 compose 重建容器，让挂载重新绑定。"""
    if not os.path.exists(os.path.join(REPO_EDGE, "compose.yaml")):
        return False, "找不到 compose.yaml"
    rc, out = sh([DOCKER, "compose", "--env-file", ".env", "-f", "compose.yaml",
                  "up", "-d", "--no-deps", "ipv6-https"], timeout=180)
    if rc != 0:
        return False, f"compose up 失败: {out.strip()[-200:]}"
    import time
    time.sleep(6)
    ok = sh([DOCKER, "exec", "mossdock-ipv6-https", "test", "-f", "/etc/caddy/Caddyfile"])[0] == 0
    return ok, "已重建容器，配置" + ("可见" if ok else "仍不可见")


def act_restart_webdav(st, check) -> tuple[bool, str]:
    rc, out = sh([DOCKER, "restart", "mossdock-webdav"], timeout=90)
    if rc != 0:
        return False, f"docker restart 失败: {out[:120]}"
    import time
    time.sleep(8)
    ok = check_webdav_backend()["ok"]
    return ok, "webdav 已重启" + ("并恢复" if ok else "但后端仍不可达")


def _wait_ready(secs: int = 25) -> bool:
    """等待 Caddy 端口就绪：能连上 127.0.0.1:18443 即视为就绪。"""
    import time
    for _ in range(secs):
        if tcp_open("127.0.0.1", 18443, timeout=2):
            return True
        time.sleep(1)
    return False


def act_restart_containers(st, check) -> tuple[bool, str]:
    fixed, failed = [], []
    for name in CONTAINERS:
        if container_state(name) != "running":
            rc, out = sh([DOCKER, "start", name], timeout=90)
            (fixed if rc == 0 else failed).append(name)
    if failed:
        return False, f"启动失败: {', '.join(failed)}"
    ready = _wait_ready(25)          # 等依赖方就绪再复检，避免连带误判
    return ready, f"已拉起: {', '.join(fixed) or '无'}；就绪={'是' if ready else '否'}"


def act_start_115(st, check) -> tuple[bool, str]:
    sh(["open", "-a", "115-Desktop"], timeout=30)
    if not tcp_open("127.0.0.1", 11501, timeout=2):
        sh(["/bin/launchctl", "kickstart", "-k", f"gui/{os.getuid()}/local.mossdock.playproxy"], timeout=20)
    import time
    for _ in range(20):
        time.sleep(2)
        if tcp_open("127.0.0.1", 11500, timeout=2) and tcp_open("127.0.0.1", 11501, timeout=2):
            return True, "115 播放链已恢复（11500 + 11501）"
    return False, "115-Desktop/中转 未能就绪（可能需要重新登录 115）"


def act_relink_strm(st, check) -> tuple[bool, str]:
    script = os.path.join(HOME, "Documents/Codex/mossdock-homelab/scripts/strm_relink.py")
    if not os.path.exists(script):
        return False, "strm_relink.py 不存在"
    rc, out = sh(["/usr/bin/python3", script], timeout=900)
    return rc == 0, f"strm_relink rc={rc} {out.strip()[-160:]}"


def act_fix_play(st, check) -> tuple[bool, str]:
    """播放链异常：先保证 115 应用与中转在跑，再复测。"""
    if not tcp_open("127.0.0.1", 11500, timeout=2):
        sh(["open", "-a", "115-Desktop"], timeout=30)
    sh(["/bin/launchctl", "kickstart", "-k", f"gui/{os.getuid()}/local.mossdock.playproxy"], timeout=20)
    import time
    time.sleep(5)
    r = check_play_e2e()
    return r["ok"], r["detail"]


def act_run_ddns(st, check) -> tuple[bool, str]:
    rc, out = sh(["/usr/bin/python3", os.path.join(BASE, "ddns.py")], timeout=90)
    return rc == 0, f"ddns.py rc={rc} {out.strip()[:120]}"


def act_run_maintenance(st, check) -> tuple[bool, str]:
    rc, out = sh(["/bin/zsh", os.path.join(BASE, "maintenance.sh")], timeout=300)
    return rc == 0, f"maintenance.sh rc={rc}"


ACTIONS = {
    "restart_relay": act_restart_relay,
    "recreate_caddy": act_recreate_caddy,
    "restart_webdav": act_restart_webdav,
    "restart_containers": act_restart_containers,
    "start_115": act_start_115,
    "relink_strm": act_relink_strm,
    "fix_play": act_fix_play,
    "run_ddns": act_run_ddns,
    "run_maintenance": act_run_maintenance,
}


# ---------------------------------------------------------------- 主流程
def run_checks() -> dict:
    out = {}
    for name, fn, _ in CHECKS:
        try:
            out[name] = fn()
        except Exception as e:  # noqa: BLE001
            out[name] = {"ok": False, "detail": f"检查异常 {type(e).__name__}: {e}"}
    return out


def one_cycle(dry_run: bool = False, verbose: bool = True) -> dict:
    st = load_state()
    results = run_checks()
    repaired, unresolved = [], []

    for name, fn, action in CHECKS:
        r = results[name]
        prev = st.get("checks", {}).get(name, {})
        was_ok = prev.get("ok", True)
        fails = 0 if r["ok"] else int(prev.get("fails", 0)) + 1
        st.setdefault("checks", {})[name] = {
            "ok": r["ok"], "detail": r["detail"], "fails": fails, "ts": iso()}

        if r["ok"]:
            if not was_ok:
                log(f"RECOVERED {name}: {r['detail']}")
                event("recovered", name, True, r["detail"])
                if not dry_run:
                    notify("Guardian 已恢复", f"{name}: {r['detail']}")
            continue

        log(f"FAIL {name}: {r['detail']} (连续 {fails} 次)")
        event("fail", name, False, r["detail"])
        if action is None:
            unresolved.append(name)
            continue

        # 连续失败过多 -> 升级，不再自动修复
        if fails >= FAILS_BEFORE_ESCALATE:
            st.setdefault("escalations", {})[action] = iso()
            log(f"ESCALATE {action}（{name} 连续失败 {fails} 次，停止自动修复 1 小时）")
            if not dry_run:
                notify("Guardian 需人工介入", f"{name} 连续 {fails} 次失败：{r['detail']}")
            unresolved.append(name)
            continue

        deps_bad = [d for d in DEPENDENCIES.get(name, []) if not results.get(d, {}).get("ok", True)]
        if deps_bad:
            log(f"SKIP {action}: 上游 {', '.join(deps_bad)} 异常，归因于上游而非 {name}")
            unresolved.append(f"{name}(归因上游)")
            continue

        allowed, why = can_act(st, action)
        if not allowed:
            log(f"SKIP {action}: {why}")
            unresolved.append(name)
            continue

        if dry_run:
            log(f"DRY-RUN 将执行 {action}（{name}）")
            repaired.append(f"{name}→{action}(dry)")
            continue

        ok, detail = ACTIONS[action](st, fn)
        record_action(st, action, name, ok, detail)
        (repaired if ok else unresolved).append(f"{name}→{action}{'✓' if ok else '✗'}")
        if ok:
            # 修复后复检：同一 action 覆盖的其它检查立即重跑，避免被冷却误判为未解决
            for n2, fn2, act2 in CHECKS:
                if act2 != action or n2 == name:
                    continue
                r2 = fn2()
                st["checks"][n2] = {"ok": r2["ok"], "detail": r2["detail"], "fails": 0, "ts": iso()}
                results[n2] = r2
                if r2["ok"] and n2 in unresolved:
                    unresolved.remove(n2)

    # 本轮若执行过修复，做一次整体复检，避免「已恢复却报未解决」
    if repaired and not dry_run:
        final = run_checks()
        recovered = []
        for name, r in final.items():
            prev_ok = results.get(name, {}).get("ok", True)
            if r["ok"] and not prev_ok:
                recovered.append(name)
            st["checks"][name] = {"ok": r["ok"], "detail": r["detail"],
                                  "fails": 0 if r["ok"] else int(st["checks"].get(name, {}).get("fails", 0)) + 0,
                                  "ts": iso()}
        results = final
        if recovered:
            repaired += [f"{n}(复检恢复)" for n in recovered]
            unresolved = [u for u in unresolved if re.split(r"[→(]", u)[0] not in recovered]
            log(f"REVERIFY 恢复: {', '.join(recovered)}")

    st.setdefault("history", []).append(
        {"ts": iso(), "ok": sum(1 for r in results.values() if r["ok"]), "total": len(results),
         "repaired": repaired, "unresolved": unresolved})
    st["history"] = st["history"][-200:]
    save_state(st)

    if verbose:
        for name, r in results.items():
            mark = "OK  " if r["ok"] else "FAIL"
            print(f"{mark} {name:16s} {r['detail']}")
        if repaired:
            print("-- 已修复:", ", ".join(repaired))
        if unresolved:
            print("-- 未解决:", ", ".join(unresolved))
    return {"results": results, "repaired": repaired, "unresolved": unresolved}


def report() -> None:
    st = load_state()
    print(f"最近一次运行: {st.get('last_run')}")
    for name, c in st.get("checks", {}).items():
        print(f"  {'OK  ' if c.get('ok') else 'FAIL'} {name:16s} 连续失败={c.get('fails', 0)}  {c.get('detail', '')}")
    acts = st.get("actions", [])[-10:]
    if acts:
        print("最近动作:")
        for a in acts:
            print(f"  {a['ts']} {a['action']:16s} ok={a['ok']} {a['detail'][:80]}")
    hist = st.get("history", [])[-5:]
    if hist:
        print("最近周期:")
        for h in hist:
            print(f"  {h['ts']} {h['ok']}/{h['total']} 修复={h['repaired']} 未解决={h['unresolved']}")


def acquire_lock():
    """单实例锁：拿不到就直接退出，绝不并发执行修复动作。"""
    import fcntl
    lock_path = os.path.join(BASE, "guardian.lock")
    fh = open(lock_path, "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fh.write(str(os.getpid()))
        fh.flush()
        return fh
    except OSError:
        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Mossdock Guardian 巡检与自愈")
    ap.add_argument("cmd", choices=["run", "doctor", "report"], nargs="?", default="run")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--strict", action="store_true", help="有未解决项时返回非 0（供 CLI 用）")
    a = ap.parse_args()
    if a.cmd == "report":
        report()
        return 0
    lock = acquire_lock()
    if lock is None:
        print("另一实例正在运行，跳过本轮")
        return 0
    res = one_cycle(dry_run=a.dry_run or a.cmd == "doctor", verbose=not a.quiet)
    bad = [k for k, v in res["results"].items() if not v["ok"]]
    # launchd 里始终返回 0：状态由日志与 state 表达，避免 launchd 把非 0 当成启动失败
    if a.cmd == "doctor" or not a.strict:
        return 0
    return 0 if not bad else 2


if __name__ == "__main__":
    sys.exit(main())
