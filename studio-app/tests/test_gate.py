"""Own login gate (studio/gate.py + login.html) around the real Gradio app: nothing before sign-in, /healthz public and tiny, 5 wrong tries -> 429 with a doubling wait,
a right password opens the app, no way around it (HTTP). Browser part (countdown UI, no status text on the page) is in playwright_shell3.py."""
import sys, os, tempfile, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import requests
from studio import app as A, gate
from studio.jobs import Engine
gate.LOCK_BASE = 2                                       # short lock for the test; production value is 30 s doubling to 15 min
root = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, None, None, None), prevent_thread_lock=True, server_port=7884, quiet=True, login=("studio", "right-pw"))
B = "http://127.0.0.1:7884"
s = requests.Session(); s.trust_env = False; s.headers["Connection"] = "close"          # uvicorn drops idle keep-alive connections after 5 s; the test sleeps longer
r = s.get(B + "/healthz"); assert r.status_code == 200 and r.json() == {"ok": True} and r.headers["cache-control"] == "no-store", r.text
r = s.get(B + "/", headers={"Accept": "text/html"}, allow_redirects=False); assert r.status_code == 302 and r.headers["location"].startswith("/login"), (r.status_code, r.headers)
for p in ("/config", "/gradio_api/info", "/gradio_api/queue/join", "/gradio_api/upload", "/gradio_api/component_server", "/gradio_api/openapi.json"):
    r = s.request("POST" if "join" in p or "upload" in p or "server" in p else "GET", B + p, json={}, headers={"Accept": "application/json"}, allow_redirects=False)
    assert r.status_code in (401, 302, 403), (p, r.status_code)                       # nothing is answered before sign-in
r = s.get(B + "/login"); assert r.status_code == 200 and "frame-ancestors 'none'" in r.headers["content-security-policy"] and "backdrop-filter" not in r.text      # flat card
assert "Voice Studio" in r.text
# wrong password: 401, five of them lock (429 + Retry-After), the wait doubles
for i in range(5):
    r = s.post(B + "/login", json={"user": "studio", "password": "nope"}, headers={"Origin": B}); assert r.status_code == 401, (i, r.status_code)
r = s.post(B + "/login", json={"user": "studio", "password": "right-pw"}, headers={"Origin": B}); assert r.status_code == 429 and r.json()["retry_in"] >= 1 and "retry-after" in r.headers, (r.status_code, r.text)   # even the right password waits
time.sleep(gate.LOCK_BASE + 1.2)
r = s.post(B + "/login", json={"user": "studio", "password": "nope"}, headers={"Origin": B}); assert r.status_code == 401
r = s.post(B + "/login", json={"user": "studio", "password": "nope"}, headers={"Origin": B}); assert r.status_code == 429 and r.json()["retry_in"] >= 3, r.text    # 6th failure: 2 s doubles to 4 s
time.sleep(5)
r = s.post(B + "/login", json={"user": "studio", "password": "right-pw"}, headers={"Origin": "http://evil.example"}); assert r.status_code == 403            # wrong origin refused
r = s.post(B + "/login", json={"user": "studio", "password": "right-pw"}, headers={"Origin": B}); assert r.status_code == 200 and r.json()["ok"] is True
assert "vs_session" in r.cookies and "HttpOnly" in r.headers["set-cookie"]
r = s.get(B + "/", headers={"Accept": "text/html"}); assert r.status_code == 200 and "gradio" in r.text.lower()
r = s.post(B + "/login?next=//evil.example", json={"user": "studio", "password": "right-pw"}, headers={"Origin": B}); assert r.json()["next"] == "/"             # no open redirect
# the no-gate launch still answers /healthz only
print("test_gate OK")
