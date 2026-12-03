"""Own login gate for a Gradio app, as pure ASGI middleware (covers HTTP and WebSocket, every Gradio route, one place).
Use:  demo.launch(share=True, app_kwargs=gate.app_kwargs(user, password), ssr_mode=False)
Gradio itself then runs WITHOUT auth; every request is checked here first. The share tunnel only forwards to the same local server, so it is covered."""
import hashlib, hmac, json, os, secrets, time
from urllib.parse import parse_qs, quote
from starlette.middleware import Middleware

HERE = os.path.dirname(os.path.abspath(__file__))
SESSION_S = 12 * 3600            # absolute lifetime of a login
FAIL_LIMIT, LOCK_BASE, LOCK_MAX = 5, 30, 900   # after 5 wrong tries: lock 30 s, doubling per further failure, max 15 min
# shortcut: lockout is global (one user app behind a tunnel: the client IP seen here is the tunnel's, so per-IP limits would not work); upgrade if several users.


def _hash(pw, salt):
    return hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)


class Gate:
    def __init__(self, app, user, password, public_extra=()):
        self.app, self.user = app, user.encode()
        self.salt = os.urandom(16)
        self.pw_hash = _hash(password, self.salt)      # the plain password is not kept after this
        self.sessions = {}                              # sha256(token) -> expiry; the raw token only lives in the cookie
        self.fails, self.locked_until = 0, 0.0
        self.page = open(os.path.join(HERE, "login.html"), "rb").read()

    # ---- helpers
    @staticmethod
    def _cookie(scope):
        for k, v in scope["headers"]:
            if k == b"cookie":
                for part in v.decode("latin-1").split(";"):
                    n, _, val = part.strip().partition("=")
                    if n == "vs_session":
                        return val
        return ""

    def _authed(self, scope):
        t = self._cookie(scope)
        if not t:
            return False
        h = hashlib.sha256(t.encode()).hexdigest()
        exp = self.sessions.get(h)
        if exp and exp > time.time():
            return True
        self.sessions.pop(h, None)
        return False

    @staticmethod
    def _secure(scope):
        hd = dict(scope["headers"])
        return scope["scheme"] in ("https", "wss") or hd.get(b"x-forwarded-proto", b"").startswith(b"https")

    @staticmethod
    def _same_origin(scope):
        hd = dict(scope["headers"]); o = hd.get(b"origin")
        return o is None or o.split(b"://", 1)[-1] == hd.get(b"host", b"")

    async def _send(self, send, status, body=b"", ctype="application/json", extra=()):
        h = [(b"content-type", ctype.encode()), (b"content-length", str(len(body)).encode()), (b"cache-control", b"no-store"),
             (b"x-content-type-options", b"nosniff"), (b"referrer-policy", b"no-referrer"), *extra]
        await send({"type": "http.response.start", "status": status, "headers": h})
        await send({"type": "http.response.body", "body": body})

    async def _body(self, receive, cap=2048):
        b = b""
        while True:
            m = await receive()
            b += m.get("body", b"")
            if len(b) > cap:
                return None
            if not m.get("more_body"):
                return b

    # ---- ASGI
    async def __call__(self, scope, receive, send):
        if scope["type"] == "lifespan":
            return await self.app(scope, receive, send)
        path, now = scope["path"], time.time()
        if scope["type"] == "websocket":
            if self._authed(scope):
                return await self.app(scope, receive, send)
            await send({"type": "websocket.close", "code": 4401}); return
        m = scope["method"]
        if path == "/gradio_api/startup-events" and m == "GET":     # launch() calls this on itself before the gate has a login; Gradio leaves it open with auth= too (idempotent, returns bool)
            return await self.app(scope, receive, send)
        if path == "/healthz":                           # public on purpose: no data, lets the page tell "server dead" from "logged out"
            return await self._send(send, 200, b'{"ok":true}')
        if path == "/login" and m == "GET":
            csp = b"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
            return await self._send(send, 200, self.page, "text/html; charset=utf-8", [(b"content-security-policy", csp)])
        if path == "/login" and m == "POST":
            return await self._login(scope, receive, send, now)
        if path == "/logout":
            t = self._cookie(scope)
            self.sessions.pop(hashlib.sha256(t.encode()).hexdigest(), None)
            return await self._send(send, 302, b"", "text/plain", [(b"location", b"/login"), (b"set-cookie", b"vs_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")])
        if self._authed(scope):
            return await self.app(scope, receive, send)
        accepts = dict(scope["headers"]).get(b"accept", b"")
        if m == "GET" and b"text/html" in accepts and "/gradio_api" not in path:
            nxt = quote(path + ("?" + scope["query_string"].decode() if scope["query_string"] else ""))
            return await self._send(send, 302, b"", "text/plain", [(b"location", f"/login?next={nxt}".encode())])
        await self._send(send, 401, b'{"error":"login required"}')

    async def _login(self, scope, receive, send, now):
        raw = await self._body(receive)                 # always read the request body first: answering with an unread body makes some clients see a connection reset
        if not self._same_origin(scope):
            return await self._send(send, 403, b'{"error":"bad origin"}')
        if now < self.locked_until:
            wait = int(self.locked_until - now) + 1
            return await self._send(send, 429, json.dumps({"error": "locked", "retry_in": wait}).encode(), extra=[(b"retry-after", str(wait).encode())])
        try:
            d = json.loads(raw or b"")
            u, p = str(d["user"]).encode(), str(d["password"])
        except Exception:
            return await self._send(send, 400, b'{"error":"bad request"}')
        ok_u = hmac.compare_digest(u, self.user)
        ok_p = hmac.compare_digest(_hash(p, self.salt), self.pw_hash)     # always hashed, so timing does not reveal which part was wrong
        if not (ok_u and ok_p):
            self.fails += 1
            if self.fails >= FAIL_LIMIT:
                self.locked_until = now + min(LOCK_MAX, LOCK_BASE * 2 ** (self.fails - FAIL_LIMIT))
            return await self._send(send, 401, b'{"error":"wrong"}')
        self.fails = 0
        tok = secrets.token_urlsafe(32)
        self.sessions[hashlib.sha256(tok.encode()).hexdigest()] = now + SESSION_S
        for h in [k for k, e in self.sessions.items() if e < now]:
            self.sessions.pop(h)
        ck = f"vs_session={tok}; Path=/; Max-Age={SESSION_S}; HttpOnly; SameSite=Lax" + ("; Secure" if self._secure(scope) else "")
        nxt = (parse_qs(scope["query_string"].decode()).get("next") or ["/"])[0]
        nxt = nxt if nxt.startswith("/") and not nxt.startswith("//") and "\\" not in nxt else "/"      # no open redirect
        await self._send(send, 200, json.dumps({"ok": True, "next": nxt}).encode(), extra=[(b"set-cookie", ck.encode())])


class Health:
    """Only /healthz (no login configured, e.g. local runs and tests): the connection manager needs it everywhere."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] == "/healthz":
            await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"application/json"), (b"content-length", b"11"), (b"cache-control", b"no-store")]})
            return await send({"type": "http.response.body", "body": b'{"ok":true}'})
        await self.app(scope, receive, send)


def app_kwargs(user=None, password=None):
    """No credentials = no gate (local runs, tests), but /healthz still answers. With credentials every request goes through Gate first."""
    if user and password:
        return {"middleware": [Middleware(Gate, user=user, password=password)]}
    return {"middleware": [Middleware(Health)]}
