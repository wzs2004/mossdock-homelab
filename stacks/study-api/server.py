#!/usr/bin/env python3
"""study-api — 学习站后端（零依赖 Python 标准库 + SQLite）。

接口：
  GET  /health
  POST /register {username,password}
  POST /login    {username,password}    -> Set-Cookie sid=...
  POST /logout
  GET  /me                              -> {username}
  GET  /progress                        -> {data}
  PUT  /progress                        <- {data}
  GET  /llm/status                      -> {ok, model}
  POST /chat      {messages:[...], max_tokens?}     -> {reply}
  GET  /annotations                     -> Zotero 上本书 PDF 的划线
  GET  /records  ?book=slug             -> [{id,node,question,answer,correct,created}]
  POST /records   {book,node,question,answer,correct,note}
  POST /note      {book, html, title?}  -> 写 Zotero 子笔记
  GET  /mn/<book>                       -> MarginNote 同步 JSON（无则 404）
  PUT  /mn/<book>  (X-MN-Token)         <- 写入 MarginNote 同步 JSON
"""
import json, os, re, sqlite3, secrets, hashlib, time, threading, urllib.request, urllib.error
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from http.cookies import SimpleCookie

DATA_DIR = os.environ.get('STUDY_DATA', '/data')
DB = os.path.join(DATA_DIR, 'study.db')
os.makedirs(DATA_DIR, exist_ok=True)
_lock = threading.Lock()

try:
    CFG = json.load(open(os.path.join(DATA_DIR, 'llm.json'), encoding='utf-8'))
except Exception:
    CFG = {}

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'


def conn():
    c = sqlite3.connect(DB, timeout=10)
    c.execute('PRAGMA journal_mode=WAL')
    return c


def init():
    with conn() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, salt BLOB NOT NULL, hash BLOB NOT NULL, created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, username TEXT NOT NULL, exp INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS progress(username TEXT PRIMARY KEY, data TEXT NOT NULL, updated INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS records(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL, book TEXT, node TEXT, question TEXT, answer TEXT,
            correct INTEGER, note TEXT, created INTEGER NOT NULL);
        ''')


init()
SESSION_TTL = 30 * 24 * 3600
MAX_BODY = 1024 * 1024


def hash_pw(pw, salt):
    return hashlib.pbkdf2_hmac('sha256', pw.encode('utf-8'), salt, 200_000)


def call_llm(messages, max_tokens=1200, temperature=0.6):
    llm = CFG.get('llm') or {}
    if not llm.get('api_key'):
        raise RuntimeError('llm 未配置')
    url = llm['base_url'].rstrip('/') + '/chat/completions'
    payload = {'model': llm.get('model') or 'deepseek-v4.1-flash', 'messages': messages,
               'max_tokens': max_tokens, 'temperature': temperature}
    headers = {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + llm['api_key'], 'User-Agent': UA}
    for k, v in (llm.get('headers') or {}).items():
        headers[k] = v
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=200) as r:
        d = json.loads(r.read().decode('utf-8'))
    ch = d.get('choices') or []
    content = ((ch[0].get('message') or {}).get('content') or '') if ch else ''
    return content.strip(), d.get('usage') or {}


_SECTIONS = {}
DEFAULT_BOOK = 'oral-prosthodontics'
MN_DIR = os.path.join(DATA_DIR, 'mn')
os.makedirs(MN_DIR, exist_ok=True)
MN_TOKEN_FILE = os.path.join(DATA_DIR, 'mn_token')


def mn_path(book):
    book = (book or '').strip()
    if not re.fullmatch(r'[a-z0-9-]{1,40}', book):
        return None
    return os.path.join(MN_DIR, book + '.json')


def mn_token():
    try:
        return open(MN_TOKEN_FILE, encoding='utf-8').read().strip()
    except Exception:
        return ''


def write_atomic(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def load_sections(book=None):
    """按书 slug 读 sections（多书）。缺失时回退旧单文件 sections.json。"""
    book = (book or DEFAULT_BOOK).strip()
    if not re.fullmatch(r'[a-z0-9-]{1,40}', book):
        book = DEFAULT_BOOK
    if book in _SECTIONS:
        return _SECTIONS[book]
    data = None
    for path in (os.path.join(DATA_DIR, 'sections', book + '.json'),
                 os.path.join(DATA_DIR, 'sections.json')):
        try:
            with open(path, encoding='utf-8') as f:
                data = json.load(f)
            break
        except Exception:
            continue
    _SECTIONS[book] = data or {}
    return _SECTIONS[book]


def zotero_api(method, path, body=None, extra_headers=None):
    z = CFG.get('zotero') or {}
    base = (z.get('base') or '').rstrip('/')
    if not base:
        raise RuntimeError('zotero 未配置')
    headers = {'Zotero-API-Key': z.get('api_key', ''), 'Zotero-Server-ID': z.get('server_id', ''),
               'Content-Type': 'application/json', 'Zotero-API-Version': '3',
               'Host': '127.0.0.1:23119'}
    for k, v in (extra_headers or {}).items():
        headers[k] = v
    data = json.dumps(body).encode('utf-8') if body is not None else None
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    try:
        return json.loads(raw.decode('utf-8')) if raw else None
    except Exception:
        return raw


def get_annotations():
    z = CFG.get('zotero') or {}
    att = z.get('pdf_attachment') or ''
    items = zotero_api('GET', '/api/users/0/items?itemType=annotation&limit=100&format=json') or []
    out = []
    for it in items:
        d = it.get('data', {})
        if att and d.get('parentItem') != att:
            continue
        out.append({'key': it.get('key'), 'text': d.get('annotationText', ''), 'comment': d.get('annotationComment', ''),
                    'pageLabel': d.get('annotationPageLabel', ''), 'color': d.get('annotationColor', ''),
                    'type': d.get('annotationType', '')})
    return out


class H(BaseHTTPRequestHandler):
    server_version = 'study-api/2.0'

    def log_message(self, fmt, *args):
        print('[study-api]', fmt % args, flush=True)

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

    # ---------- GET ----------
    def do_GET(self):
        path = self.path.split('?')[0]
        if path == '/health':
            return self._send(200, {'ok': True, 'ts': int(time.time())})
        if path == '/me':
            u, _ = self._session_user()
            return self._send(200, {'username': u}) if u else self._send(401, {'error': 'not_logged_in'})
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
        if path == '/section':
            from urllib.parse import parse_qs
            qs = parse_qs(self.path.split('?', 1)[1]) if '?' in self.path else {}
            node = (qs.get('node') or [''])[0]
            book = (qs.get('book') or [DEFAULT_BOOK])[0]
            secs = load_sections(book)
            if node not in secs:
                return self._send(404, {'error': 'not_found', 'book': book})
            return self._send(200, secs[node])
        if path == '/llm/status':
            llm = CFG.get('llm') or {}
            return self._send(200, {'ok': bool(llm.get('api_key')), 'model': llm.get('model')})
        if path == '/annotations':
            u, _ = self._session_user()
            if not u:
                return self._send(401, {'error': 'not_logged_in'})
            try:
                return self._send(200, {'items': get_annotations()})
            except Exception as e:
                return self._send(502, {'error': 'zotero_failed', 'msg': str(e)[:200]})
        if path == '/records':
            u, _ = self._session_user()
            if not u:
                return self._send(401, {'error': 'not_logged_in'})
            qs = dict(p.split('=', 1) for p in self.path.split('?', 1)[1].split('&') if '=' in p) if '?' in self.path else {}
            book = qs.get('book', '')
            with conn() as c:
                rows = c.execute('SELECT id,book,node,question,answer,correct,note,created FROM records WHERE username=? AND (?=\'\' OR book=?) ORDER BY id DESC LIMIT 200',
                                 (u, book, book)).fetchall()
            return self._send(200, {'items': [{'id': r[0], 'book': r[1], 'node': r[2], 'question': r[3], 'answer': r[4], 'correct': r[5], 'note': r[6], 'created': r[7]} for r in rows]})
        if path.startswith('/mn/'):
            p = mn_path(path[4:])
            if not p or not os.path.exists(p):
                return self._send(404, {'error': 'not_found'})
            try:
                with open(p, encoding='utf-8') as f:
                    return self._send(200, json.load(f))
            except Exception as e:
                return self._send(500, {'error': 'bad_mn_file', 'msg': str(e)[:200]})
        return self._send(404, {'error': 'not_found'})

    # ---------- POST ----------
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
                    c.execute('INSERT INTO users(username,salt,hash,created) VALUES(?,?,?,?)', (username, salt, h, int(time.time())))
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
                c.execute('INSERT INTO sessions(token,username,exp) VALUES(?,?,?)', (token, username, int(time.time()) + SESSION_TTL))
            return self._send(200, {'ok': True, 'username': username}, [('Set-Cookie', f'sid={token}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age={SESSION_TTL}')])

        if path == '/logout':
            _, tok = self._session_user()
            if tok:
                with conn() as c:
                    c.execute('DELETE FROM sessions WHERE token=?', (tok,))
            return self._send(200, {'ok': True}, [('Set-Cookie', 'sid=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax')])

        if path == '/chat':
            u, _ = self._session_user()
            if not u:
                return self._send(401, {'error': 'not_logged_in'})
            msgs = body.get('messages')
            if not isinstance(msgs, list) or not msgs:
                return self._send(400, {'error': 'bad_messages'})
            mt = int(body.get('max_tokens') or 1400)
            mt = max(256, min(mt, 3000))
            try:
                reply, usage = call_llm(msgs, max_tokens=mt)
                return self._send(200, {'reply': reply, 'usage': usage})
            except Exception as e:
                return self._send(502, {'error': 'llm_failed', 'msg': str(e)[:300]})

        if path == '/records':
            u, _ = self._session_user()
            if not u:
                return self._send(401, {'error': 'not_logged_in'})
            rec = (u, str(body.get('book') or ''), str(body.get('node') or ''), str(body.get('question') or ''),
                   str(body.get('answer') or ''), 1 if body.get('correct') else 0, str(body.get('note') or '')[:4000], int(time.time()))
            with conn() as c:
                c.execute('INSERT INTO records(username,book,node,question,answer,correct,note,created) VALUES(?,?,?,?,?,?,?,?)', rec)
            return self._send(200, {'ok': True})

        if path == '/note':
            u, _ = self._session_user()
            if not u:
                return self._send(401, {'error': 'not_logged_in'})
            z = CFG.get('zotero') or {}
            parent = z.get('book_item')
            bk = str(body.get('book') or '')
            if bk:
                parent = (z.get('book_items') or {}).get(bk) or parent
            html = str(body.get('html') or '')
            if not parent or not html:
                return self._send(400, {'error': 'bad_request'})
            try:
                res = zotero_api('POST', '/api/users/0/items', [{'itemType': 'note', 'parentItem': parent, 'note': html}],
                                 {'Zotero-Write-Token': secrets.token_hex(16)})
                return self._send(200, {'ok': True, 'result': res})
            except urllib.error.HTTPError as e:
                return self._send(502, {'error': 'zotero_failed', 'msg': f'{e.code} {e.read()[:200]!r}'})
            except Exception as e:
                return self._send(502, {'error': 'zotero_failed', 'msg': str(e)[:200]})

        return self._send(404, {'error': 'not_found'})

    # ---------- PUT ----------
    def do_PUT(self):
        path = self.path.split('?')[0]
        if path.startswith('/mn/'):
            p = mn_path(path[4:])
            if not p:
                return self._send(400, {'error': 'bad_book'})
            tok = self.headers.get('X-MN-Token') or ''
            want = mn_token()
            if not want or not secrets.compare_digest(tok, want):
                return self._send(401, {'error': 'bad_mn_token'})
            body = self._json_body()
            if not isinstance(body, dict) or not isinstance(body.get('nodes', []), list) or not isinstance(body.get('cards', []), list):
                return self._send(400, {'error': 'bad_body', 'msg': '需要 {nodes:[], cards:[]}'})
            body.setdefault('schema', 'mn-sync/1')
            body['book'] = path[4:]
            body['updatedAt'] = int(body.get('updatedAt') or time.time())
            try:
                write_atomic(p, body)
            except Exception as e:
                return self._send(500, {'error': 'write_failed', 'msg': str(e)[:200]})
            return self._send(200, {'ok': True, 'updatedAt': body['updatedAt'],
                                    'nodes': len(body.get('nodes') or []), 'cards': len(body.get('cards') or [])})
        if path != '/progress':
            return self._send(404, {'error': 'not_found'})
        u, _ = self._session_user()
        if not u:
            return self._send(401, {'error': 'not_logged_in'})
        body = self._json_body()
        if body is None or 'data' not in body:
            return self._send(400, {'error': 'bad_body', 'msg': '需要 {"data": ...}'})
        raw = json.dumps(body['data'], ensure_ascii=False)
        if len(raw) > 500 * 1024:
            return self._send(413, {'error': 'too_large'})
        now = int(time.time())
        with conn() as c:
            c.execute('INSERT INTO progress(username,data,updated) VALUES(?,?,?) ON CONFLICT(username) DO UPDATE SET data=excluded.data, updated=excluded.updated',
                      (u, raw, now))
        return self._send(200, {'ok': True, 'updated': now})


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('0.0.0.0', 8000), H)
    print('study-api v2 listening on :8000, db =', DB, flush=True)
    srv.serve_forever()
