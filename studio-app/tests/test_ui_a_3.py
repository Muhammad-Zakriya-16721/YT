"""A3: background search job: start / state / cancel, busy guards, cancel inside net.Client waits, job file -> 'interrupted' after a restart."""
import json, os, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import assets, finder, net
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
from studio.visual import job as J

HERE = os.path.dirname(os.path.abspath(__file__))
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def aligner(path, ws): return [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
class Rec:
    def __init__(s): s.pending, s.state, s.got = [], "ok", []
    def enqueue(s, rel): s.got.append(rel)
SET = {"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
def mk(n, root=None, rec=None):
    S = Session(root or tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner, rec))
    if root is None: S.new_video("History", n, f"V{n}", DEMO, "narrator", settings=SET)
    else: S.open_video("History", n, f"V{n}")
    return S
def cand(b, k): return {"source": "wikimedia", "id": f"File:c{b}_{k}.jpg", "url": f"https://upload.wikimedia.org/c{b}_{k}.jpg", "page_url": "https://commons.wikimedia.org/wiki/File:x.jpg",
                        "title": f"T{b}", "creator": "X", "licence": "PD", "credit": "", "thumb": "https://x/t.jpg"}
def paste(S, plan): S.apply_paste(json.dumps({"section": "visual_plan", "data": plan}))
def plan_for(S, ids):
    bs = {b.id: b for b in S.beats()}
    return {"beats": [{"beat": i, "sha": bs[i].sha, "show": "picture", "queries": [f"q{i}"]} for i in ids]}
def wait(cond, t=10):
    end = time.time() + t
    while time.time() < end:
        if cond(): return True
        time.sleep(0.01)
    raise AssertionError("timeout")

assets.SEARCHERS = {"wikimedia": lambda q, n=12, get=None: []}
sheets = []
finder.contact_sheet = lambda b, c, path, get=None, **k: (sheets.append(b["id"]), open(path, "wb").write(b"png"))
gate, entered = threading.Event(), []
def slow_find(todo, sources, get=None, **k):                         # one beat per call; beat 2 and later wait for the gate
    b = todo[0]; entered.append(b["id"])
    if b["id"] != todo_ids[0]: assert gate.wait(10)
    return {b["id"]: [cand(b["id"], 1), cand(b["id"], 2)]}, {"wikimedia": net.status_ok()}
finder.find = slow_find

rec = Rec(); S = mk(1, rec=rec); ids = [b.id for b in S.beats() if b.id][:3]; todo_ids = ids
paste(S, plan_for(S, ids))
assert S.search_state()["state"] == "idle"

# ---- lifecycle: running with progress, then done; candidates, meta and job file written; synced
st = S.start_search(); assert st["state"] == "running" and st["total"] == 3, st
wait(lambda: S.search_state()["done"] == 1)
s = S.search_state(); assert s["state"] == "running" and s["current"] == ids[1] and s["searched"] == [ids[0]], s       # "beat 2 of 3"
# ---- busy guards while it runs
def busy(f, *a):
    try: f(*a)
    except ValueError as e: assert str(e).startswith("busy: an image search is running"), e; return True
    raise AssertionError("not refused")
assert busy(S.compile_visuals) and busy(S.open_video, "History", 1, "V1") and busy(S.new_video, "History", 9, "V9", DEMO, "narrator") and busy(S.start_search)
SCENES = {"scenes": [{"paragraph": 1, "starts_at": "", "generated": {"kind": "text_card", "title": "T", "text": "x"}}]}
assert busy(S.apply_paste, json.dumps({"section": "scene_plan", "data": SCENES}))
before = S.get("render").model_dump()
assert busy(S.apply_paste, json.dumps([{"section": "render", "data": {"fps": 24}}, {"section": "scene_plan", "data": SCENES}]))   # all or nothing: render NOT applied
assert S.get("render").model_dump() == before and before["fps"] != 24
assert S.apply_paste(json.dumps({"section": "render", "data": {}})) == ["render: applied"]       # other sections stay editable
gate.set(); wait(lambda: S.search_state()["state"] == "done")
s = S.search_state(); assert s["done"] == 3 and s["searched"] == ids and s["status"]["wikimedia"]["state"] == "ok" and s["current"] is None, s
cj = json.load(open(os.path.join(S.dir, "visual", "candidates.json"))); assert sorted(cj, key=int) == [str(i) for i in ids] and len(cj[str(ids[0])]) == 2
meta = json.load(open(os.path.join(S.dir, "visual", "search_meta.json"))); assert sorted(meta["beats"], key=int) == [str(i) for i in ids]
assert sheets == ids and all(os.path.exists(os.path.join(S.dir, "visual", "sheets", f"contact_{i}.png")) for i in ids)
assert {"visual/candidates.json", "visual/search_meta.json", "visual/search_job.json"} <= set(rec.got), rec.got
assert S.compile_visuals() is not None                                                                  # not busy any more

# ---- cancel mid-run: finished beats are kept, state cancelled
sheets.clear(); entered.clear(); gate.clear()
S.save_candidates({}); 
st = S.start_search(); wait(lambda: S.search_state()["done"] == 1)
wait(lambda: len(entered) == 2)                                                                          # beat 2 is inside find, waiting
assert S.cancel_search() is True and S.search_state()["cancelling"] is True
gate.set(); wait(lambda: S.search_state()["state"] == "cancelled")
s = S.search_state(); assert s["searched"] == ids[:2] and s["done"] == 2 and s["current"] is None, s          # the beat already inside find finishes (the fake ignores cancel); beat 3 never starts
cj = json.load(open(os.path.join(S.dir, "visual", "candidates.json"))); assert sorted(cj, key=int) == [str(i) for i in ids[:2]], cj       # partial results kept
assert S.cancel_search() is False                                                                        # nothing running

# ---- reload shows a running job (same Session) and a restart shows 'interrupted' (a new Session on the same folder, job file says running)
entered.clear(); gate.clear(); S.save_candidates({})
S.start_search(); wait(lambda: S.search_state()["done"] == 1)
S2 = mk(1, root=S.root); s2 = S2.search_state()
assert s2["state"] == "interrupted" and "interrupted" in s2["error"] and s2["done"] == 1, s2
assert json.load(open(os.path.join(S.dir, "visual", "search_job.json")))["state"] == "interrupted"     # (the file now says so; the live job is unaffected in memory)
assert S.search_state()["state"] == "running"
gate.set(); wait(lambda: S.search_state()["state"] == "done")

# ---- failure: an exception in the job -> failed, error text without the contact address
CONTACT = "tester-contact@example.invalid"
import studio.session as SM
open(os.path.join(S.root, "settings.json"), "w").write(json.dumps({"wikimedia_contact": CONTACT})); SM.SETTINGS_FILE = os.path.join(S.root, "nope.json")
def bad_find(todo, sources, get=None, **k): raise RuntimeError(f"boom for {CONTACT}")
finder.find = bad_find
S.start_search(); wait(lambda: S.search_state()["state"] == "failed"); e = S.search_state()["error"]
assert "boom" in e and CONTACT not in e and "<contact>" in e, e
try: S.search_visuals()
except ValueError as ex: assert "boom" in str(ex) and CONTACT not in str(ex)
else: raise AssertionError

# ---- cancel INSIDE a net.Client wait: a 60 s Retry-After must not delay the cancel
class R429:
    status_code, headers, content = 429, {"Retry-After": "60"}, b""
    def json(s): return {}
    def raise_for_status(s): import requests; raise requests.HTTPError("HTTP 429")
Orig = net.Client
net.Client = lambda contact=None, cancel=None, **k: Orig(contact, get=lambda *a, **kw: R429(), cancel=cancel)
J.net.Client = net.Client
reqs = []
assets.SEARCHERS = {"wikimedia": lambda q, n=12, get=None: reqs.append(q) or get("https://commons.wikimedia.org/w/api.php")}
import importlib; from studio import finder as F2
importlib.reload(F2); finder = F2; J.finder = F2; finder.contact_sheet = lambda *a, **k: None
t0 = time.time(); S.start_search(); wait(lambda: reqs)
time.sleep(0.6); assert S.cancel_search()
wait(lambda: S.search_state()["state"] == "cancelled", 5)
assert time.time() - t0 < 5, time.time() - t0
print("test_ui_a_3 OK")
