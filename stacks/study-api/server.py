#!/usr/bin/env python3
"""study-api — 学习进度同步后端（零依赖 Python 标准库 + SQLite）。

部署：docker compose，挂载 /data 存 study.db
路由（Caddy handle_path 曾剥离前缀）：
  GET  /health
  POST /register {username,password}
  POST /login    {username,password}    -> Set-Cookie sid=...
  POST /logout
  GET  /me                              -> {username}
  GET  /progress                        -> {data}
  PUT  /progress                        <- {data}
"""
import json, os, sqlite3, secrets, hashlib, time, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from http.cookies import SimpleCookie

DATA_DIR = os.environ.get('STUDY_DATA', '/data')
DB = os.path.join(DATA_DIR, 'study.db')
os.makedirs(DATA_DIR, exist_ok=True)

_lock = threading.Lock()

def conn():
    c = sqlite3.connect(DB, timeout=10)
    c.execute('PRAGMA journal_mode=WAL')
    return c

def init():
    with conn() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS users(
            username TEXT PRIMARY KEY,
            salt BLOB NOT NULL,
            hash BLOB NOT NULL,
            created INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS sessions(
            token TEXT PRIMARY KEY,
            username TEXT NOT NULL,
            exp INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS progress(
            username TEXT PRIMARY KEY,
            data TEXT NOT NULL,
            updated INTEGER NOT NULL
        );
        ''')
init()

SESSION_TTL = 30*24*3600
MAX_BODY = 1024*1024

def hash_pw(pw, salt):
    return hashlib.pbkdf2_hmac('sha256', pw.encode('utf-8'), salt, 200_000)

class H(BaseHTTPRequestHandler):
    server_version = 'study-api/1.0'

    def log_message(self, fmt, *args):
        print('[study-api]', fmt % args, flush=True)

    # ---------- helpers ----------
    def _json_body(self):
        try:
            n = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            n = 0
        if n <= 0 or n > MAX_BODY:
            return {}
        raw = self.rfile.read(n)
        try:
            return json.loads(raw.decode('utf-8'))
        except Exception:
            return None

    def _send(self, code, obj, extra_headers=None):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        for k, v in (extra_headers or []):
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def _session_user(self):
        ck = SimpleCookie(self.headers.get('Cookie') or '')
        tok = ck.get('sid').value if 'sid' in ck else None
        if not tok:
            return None, None
        with conn() as c:
            row = c.execute('SELECT username, exp FROM sessions WHERE token=?', (tok,)).fetchone()
            if not row:
                return None, tok
            if row[1] < time.time():
                c.execute('DELETE FROM sessions WHERE token=?', (tok,))
                return None, tok
            return row[0], tok

    # ---------- routes ----------
    def do_GET(self):
        path = self.path.split('?')[0]
        if path == '/health':
            return self._send(200, {'ok': True, 'ts': int(time.time())})
        if path == '/me':
            u, _ = self._session_user()
            if not u:
                return self._send(401, {'error': 'not_logged_in'})
            return self._send(200, {'username': u})
        if path == '/progress':
            u, _ = self._session_user()
            if not u:
                return self._send(401, {'error': 'not_logged_in'})
            with conn() as c:
                row = c.execute('SELECT data, updated FROM progress WHERE username=?', (u,)).fetchone()
            if not row:
                return self._send(200, {'data': None, 'updated': 0})
            try:
                data = json.loads(row[0])
            except Exception:
                data = None
            return self._send(200, {'data': data, 'updated': row[1]})
        return self._send(404, {'error': 'not_found'})

    def do_POST(self):
        path = self.path.split('?')[0]
        body = self._json_body()
        if body is None:
            return self._send(400, {'error': 'bad_json'})

        if path == '/register':
            username = str(body.get('username') or '').strip()
            password = str(body.get('password') or '')
            if not (2 <= len(username) <= 32) or not all(ch.isalnum() or ch in '_-.' for ch in username):
                return self._send(400, {'error': 'bad_username', 'msg': '用户名 2-32 位，字母数字_-.'})
            if len(password) < 4:
                return self._send(400, {'error': 'bad_password', 'msg': '密码至少 4 位'})
            salt = secrets.token_bytes(16)
            h = hash_pw(password, salt)
            with conn() as c:
                try:
                    c.execute('INSERT INTO users(username,salt,hash,created) VALUES(?,?,?,?)',
                              (username, salt, h, int(time.time())))
                except sqlite3.IntegrityError:
                    return self._send(409, {'error': 'exists', 'msg': '用户名已存在'})
            return self._send(200, {'ok': True, 'username': username})

        if path == '/login':
            username = str(body.get('username') or '').strip()
            password = str(body.get('password') or '')
            with conn() as c:
                row = c.execute('SELECT salt, hash FROM users WHERE username=?', (username,)).fetchone()
            if not row or not secrets.compare_digest(hash_pw(password, bytes(row[0])), bytes(row[1])):
                return self._send(401, {'error': 'bad_credentials', 'msg': '用户名或密码不对'})
            token = secrets.token_urlsafe(32)
            with conn() as c:
                c.execute('INSERT INTO sessions(token,username,exp) VALUES(?,?,?)',
                          (token, username, int(time.time()) + SESSION_TTL))
            cookie = f'sid={token}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age={SESSION_TTL}'
            return self._send(200, {'ok': True, 'username': username}, [('Set-Cookie', cookie)])

        if path == '/logout':
            _, tok = self._session_user()
            if tok:
                with conn() as c:
                    c.execute('DELETE FROM sessions WHERE token=?', (tok,))
            return self._send(200, {'ok': True}, [('Set-Cookie', 'sid=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax')])

        return self._send(404, {'error': 'not_found'})

    def do_PUT(self):
        path = self.path.split('?')[0]
        if path != '/progress':
            return self._send(404, {'error': 'not_found'})
        u, _ = self._session_user()
        if not u:
            return self._send(401, {'error': 'not_logged_in'})
        body = self._json_body()
        if body is None or 'data' not in body:
            return self._send(400, {'error': 'bad_body', 'msg': '需要 {"data": ...}'})
        data = body['data']
        # 只接受对象，限制体积
        raw = json.dumps(data, ensure_ascii=False)
        if len(raw) > 500*1024:
            return self._send(413, {'error': 'too_large'})
        now = int(time.time())
        with conn() as c:
            c.execute('INSERT INTO progress(username,data,updated) VALUES(?,?,?) '
                      'ON CONFLICT(username) DO UPDATE SET data=excluded.data, updated=excluded.updated',
                      (u, raw, now))
        return self._send(200, {'ok': True, 'updated': now})


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('0.0.0.0', 8000), H)
    print('study-api listening on :8000, db =', DB, flush=True)
    srv.serve_forever()
