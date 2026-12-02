"""A2: structured per-source status (ok | rate_limited | failed + retry_after); search_meta.json; search without finder.run's stray candidates.json."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import requests
from studio import assets, net
from studio.visual import beats as B, search as S

class Resp:
    def __init__(s, status=200, headers=None): s.status_code, s.headers = status, headers or {}
    def json(s): return {}
    def raise_for_status(s):
        if s.status_code >= 400: raise requests.HTTPError(f"HTTP {s.status_code}")
def client(script):
    sleeps, t = [], [100.0]
    def get(url, params=None, headers=None, timeout=None): return script.pop(0) if script else Resp()
    def sleep(x): sleeps.append(x); t[0] += x
    return net.Client(get=get, clock=lambda: t[0], sleep=sleep), sleeps

# 429 all the way: rate_limited with the server's Retry-After; no text matching needed
c, sl = client([Resp(429, {"Retry-After": "7"})] * 4)
_, st = assets.search("x", ["aic"], 3, get=c)
assert st["aic"].state == "rate_limited" and st["aic"].retry_after == 7.0 and "429" in st["aic"], st
c, _ = client([Resp(429)] * 4)                                                   # no usable header: retry_after unknown, still rate_limited
_, st = assets.search("x", ["aic"], 3, get=c); assert st["aic"].state == "rate_limited" and st["aic"].retry_after is None
assert sl == [7.0, 7.0, 7.0]                                                     # waited the server's Retry-After between the 4 tries
# other failures and unbuilt sources are 'failed'; success is 'ok'
c, _ = client([Resp(500)] * 3); _, st = assets.search("x", ["aic", "nosuch"], 3, get=c)
assert st["aic"].state == "failed" and st["nosuch"].state == "failed", st
c, _ = client([]); _, st = assets.search("x", ["aic"], 3, get=c); assert st["aic"].state == "ok" and st["aic"] == "ok"
# JSON form for the UI / search_meta
j = net.status_to_json({"a": net.SourceStatus("HTTP 429 rate limited, retry after 7s", "rate_limited", 7.0), "b": "ok", "c": "plain failure"})
assert j["a"] == {"state": "rate_limited", "text": "HTTP 429 rate limited, retry after 7s", "retry_after": 7.0} and j["b"]["state"] == "ok" and j["c"]["state"] == "failed", j
import pickle, copy; assert copy.deepcopy(net.SourceStatus("t", "rate_limited", 3)).state == "rate_limited"

# search_meta: write / merge / stale detection
bs = B.split_beats(["The arches carried the water across the valley.", "The channel ran on below the hill."])
d = tempfile.mkdtemp(); p = os.path.join(d, "search_meta.json")
assert S.read_meta(p) is None and S.stale_beats(None, bs) == []
S.write_meta(p, ["aic"], [1], bs, {"aic": net.status_ok()}, now=0)
m = S.read_meta(p); assert m["time"] == "1970-01-01T00:00:00Z" and m["sources"] == ["aic"] and m["beats"] == {"1": bs[0].sha} and m["status"]["aic"]["state"] == "ok", m
S.write_meta(p, ["aic"], [2], bs, {}, now=1); assert S.read_meta(p)["beats"] == {"1": bs[0].sha, "2": bs[1].sha}      # earlier beat kept
assert S.stale_beats(S.read_meta(p), bs) == []
bs2 = B.split_beats(["The arches carried the water across the valley.", "The channel ran on below the hill, changed."])
assert S.stale_beats(S.read_meta(p), bs2) == [2]                                 # text changed -> stale
assert S.stale_beats(S.read_meta(p), bs2[:1]) == [2]                             # beat gone -> stale
open(p, "w").write("{broken"); assert S.read_meta(p) is None

# search_plan: no stray candidates.json in the sheets folder, sheets are built by contact_sheet, one net.Client serves both
from studio import finder
calls = []
finder.find = lambda todo, sources, get=None, **k: ({t["id"]: [] for t in todo}, {"aic": net.status_ok()}) if calls.append(("find", type(get).__name__)) is None else None
finder.contact_sheet = lambda b, c, path, get=None, **k: calls.append(("sheet", os.path.basename(path)))
from studio import spec
plan = spec.validate("visual_plan", {"beats": [{"beat": 1, "sha": bs[0].sha, "show": "picture", "queries": ["q"]}]})
sd = os.path.join(d, "sheets"); found, searched, st, w = S.search_plan(bs, plan, ["aic"], sd, "me@example.invalid")
assert searched == [1] and ("find", "Client") in calls and ("sheet", "contact_1.png") in calls and not os.path.exists(os.path.join(sd, "candidates.json")), calls
print("test_ui_a_2 OK")
