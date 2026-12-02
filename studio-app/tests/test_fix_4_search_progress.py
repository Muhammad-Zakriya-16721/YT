"""BUG-5: the search panel says what it is doing (which beat, thumbnails, waiting for a rate-limited source with a countdown), why only some beats are searched, and that a cancel is in progress."""
import json, os, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
import requests
from studio import assets, finder, net, ui_text as U, visuals_ctl as V
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
from studio.visual import job as J

HERE = os.path.dirname(os.path.abspath(__file__))
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def aligner(path, ws): return [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
def wait(cond, t=10):
    end = time.time() + t
    while time.time() < end:
        if cond(): return True
        time.sleep(0.02)
    raise AssertionError("timeout")

# ---- 1. net.Client tells what a long wait is for (and that it ended)
class R:
    def __init__(s, code, ra=None): s.status_code, s.headers, s.content = code, ({"Retry-After": str(ra)} if ra else {}), b""
    def json(s): return {}
    def raise_for_status(s):
        if s.status_code >= 400: raise requests.HTTPError(f"HTTP {s.status_code}")
t = [100.0]; notes = []; script = [R(429, 20), R(200)]
c = net.Client(get=lambda *a, **k: script.pop(0), clock=lambda: t[0], sleep=lambda x: t.__setitem__(0, t[0] + x), cancel=lambda: False, note=notes.append)
c("https://commons.wikimedia.org/w/api.php")
real = [n for n in notes if n]; assert real and real[0]["kind"] == "rate_limited" and real[0]["host"] == "commons.wikimedia.org" and 19 <= real[0]["left"] <= 20 and real[-1]["left"] < real[0]["left"], real[:3]
assert notes[-1] is None, "the note is cleared when the wait ends"
notes.clear(); c2 = net.Client(get=lambda *a, **k: R(200), clock=lambda: t[0], sleep=lambda x: None, note=notes.append); c2("https://aic.example/x"); assert notes == [], "no note without a long wait"

# ---- 2. texts
def pt(**k): return U.progress_text({"state": "running", "total": 6, "done": 2, "cancelling": False, "skipped": 0, "with_picks": 0, "activity": None, **k})
assert pt(activity={"kind": "searching", "beat": 7, "index": 3, "total": 6}) == "Searching beat 7 (3 of 6). 2 done."
assert pt(skipped=4, activity={"kind": "searching", "beat": 7, "index": 3, "total": 6}) == "Searching beat 7 (3 of 6). 2 done. 4 other beats already have results and are skipped."
assert pt(activity={"kind": "thumbnails", "beat": 7}) == "Beat 7: downloading thumbnails. 2 of 6 done."
assert pt(activity={"kind": "rate_limited", "host": "commons.wikimedia.org", "left": 41.2}).startswith("Waiting for Wikimedia (rate limited), retry in 42 s")
assert pt(activity={"kind": "rate_limited", "host": "api.artic.edu", "left": 3}).startswith("Waiting for Art Institute of Chicago (rate limited), retry in 3 s")
assert pt(cancelling=True, activity={"kind": "searching", "beat": 7, "index": 3, "total": 6}).startswith("Cancelling: finishing the current request")
assert pt(with_picks=2, total=1, done=0, activity=None).endswith("2 beats with picks are not searched (clear a pick to search it again).")

# ---- 3. the job reports its phases, the wait countdown, the skip counts, and the cancel
S = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S.new_video("History", 1, "V1", json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"], "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
bs = S.beats(); I = [b.id for b in bs]
def cand(b, k): return {"source": "wikimedia", "id": f"File:c{b}_{k}.jpg", "url": f"https://upload.wikimedia.org/c{b}_{k}.jpg", "page_url": "https://commons.wikimedia.org/wiki/File:x.jpg", "title": f"T{b}", "creator": "x", "licence": "PD", "credit": "", "thumb": "https://x/t.jpg"}
S.save_candidates({str(I[0]): [cand(I[0], 1)], str(I[1]): [cand(I[1], 1)]})                         # two beats already have results
V.apply_plan(S, json.dumps({"beats": [{"beat": b.id, "sha": b.sha, "show": "picture", "queries": ["q"], **({"picks": [f"{b.id}.1"]} if b.id == I[2] else {})} for b in bs]}))
class R429:
    status_code, headers, content = 429, {"Retry-After": "30"}, b""
    def json(s): return {}
    def raise_for_status(s): raise requests.HTTPError("HTTP 429")
Orig = net.Client
net.Client = lambda contact=None, cancel=None, note=None, **k: Orig(contact, get=lambda *a, **kw: R429(), cancel=cancel, note=note)
J.net.Client = net.Client
assets.SEARCHERS = {"wikimedia": lambda q, n=12, get=None: get("https://commons.wikimedia.org/w/api.php")}
finder.contact_sheet = lambda *a, **k: None
S.start_search(only_missing=True)
s = S.search_state(); assert s["skipped"] == 2 and s["with_picks"] == 1 and s["total"] == len(I) - 3, s                 # 2 skipped (have results), 1 has a pick, the rest searched
wait(lambda: (S.search_state()["activity"] or {}).get("kind") == "rate_limited")
a = S.search_state()["activity"]; assert a["host"] == "commons.wikimedia.org" and 0 < a["left"] <= 30, a
txt = V.search_view(S)[0]; assert txt.startswith("Waiting for Wikimedia (rate limited), retry in") and "2 other beats already have results and are skipped" in txt and "1 beat with a pick is not searched" in txt, txt
t0 = time.time(); assert V.search_cancel(S).level == "info"
assert V.search_view(S)[0].startswith("Cancelling: finishing the current request"), V.search_view(S)[0]
wait(lambda: S.search_state()["state"] == "cancelled", 5); assert time.time() - t0 < 4, time.time() - t0
assert S.search_state()["activity"] is None and "cancelled" in V.search_view(S)[0]
print("test_fix_4 OK")
