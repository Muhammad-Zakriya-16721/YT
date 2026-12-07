"""v3-20 B3/B4/B19 fuzz: truncate each app JSON file of a video, then run an operation that reads, changes and writes it back. Every one must refuse (an error answer / exception) and must
keep the user's raw file (as <name>.damaged) instead of overwriting it with defaults. media.json additionally keeps refusing (ids are used by other files). Plain script."""
import sys, os, tempfile, glob, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import numpy as np
from studio import scenes_api as A, script_api as SA, shell_api as H, media_api as MA, store
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
import media_fixtures as F

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
al = lambda p, ws: [WordTime(w, .2 + .3 * i, .45 + .3 * i, .9) for i, w in enumerate(ws)]
root = tempfile.mkdtemp(); S = Session(root, lambda p, d: Engine(p, d, FakeTTS(), None, al))
S.new_video("History", 1, "Alpha", ["The arches carried the water.", "The channel ran on."], "narrator")
up = MA.upload_root(); os.makedirs(up, exist_ok=True); src = tempfile.mkdtemp(dir=up)
beat = [b.id for b in S.beats()][0]
# real files with real content first
assert A.act(S, root, {"op": "drop", "beat": beat, "path": F.png(src, "a.png", "1920x1080"), "name": "a.png"})["ok"]
A.act(S, root, {"op": "prefs", "beat": 1, "filter": "all"})
SA.act(S, root, {"op": "select", "i": 1})
S.set_media_prefs(tool="chatgpt")
H.act(S, root, {"op": "set_prefs", "key": "motion", "value": "reduce"}) if False else H.prefs_set(S, "chime", True)
H.act(S, root, {"op": "insp_apply", "section": "voice", "scope": "video", "value": dict(H.act(S, root, {"op": "insp_get", "section": "voice"})["value"], steps=20), "label": "x"})

VV = dict(H.act(S, root, {"op": "insp_get", "section": "voice"})["value"], steps=22)

def refused(fn):
    try:
        r = fn()
    except ValueError:
        return True
    return isinstance(r, dict) and r.get("ok") is False

CASES = [  # (path, op that reads+writes it)
    (os.path.join(S.dir, "media.json"), lambda: A.act(S, root, {"op": "drop", "beat": beat, "path": F.png(src, "b.png", "1280x720"), "name": "b.png"})),
    (os.path.join(S.dir, "scenes_ui.json"), lambda: A.act(S, root, {"op": "prefs", "beat": 2, "filter": "all"})),
    (os.path.join(S.dir, "script_ui.json"), lambda: SA.act(S, root, {"op": "select", "i": 0})),
    (os.path.join(S.dir, "media_prefs.json"), lambda: S.set_media_prefs(tool="flow_video")),
    (os.path.join(S.shared, "ui_prefs.json"), lambda: H.prefs_set(S, "chime", False)),
    (glob.glob(os.path.join(S.dir, "inspector", "history", "*.json"))[0], lambda: H.act(S, root, {"op": "insp_apply", "section": "voice", "scope": "video", "value": VV, "label": "y"})),
]
for path, op in CASES:
    name = os.path.relpath(path, root)
    assert os.path.isfile(path), f"fixture did not create {name}"
    good = open(path, "rb").read(); bad = good[: max(1, len(good) // 2)]
    open(path, "wb").write(bad)
    assert refused(op), f"{name}: the operation was NOT refused on a damaged file"
    kept = glob.glob(path + ".damaged*")
    assert kept and open(kept[0], "rb").read() == bad, f"{name}: raw file not kept"
    cur = open(path, "rb").read() if os.path.exists(path) else None
    assert cur in (None, bad) or name.startswith("media"), f"{name}: overwritten ({cur[:60] if cur else cur})"
    if name == "media.json":                                                           # sticky: still refused, ids are never reused over the old registry
        assert refused(op), "media.json: second try was accepted"
        assert not os.path.exists(path), "media.json was recreated empty"
    for k in kept: os.remove(k)
    open(path, "wb").write(good)                                                       # repaired: works again
# wrong top-level type is damage too
p = os.path.join(S.dir, "scenes_ui.json"); open(p, "w").write("[1, 2]")
assert refused(lambda: A.act(S, root, {"op": "prefs", "beat": 2})) and glob.glob(p + ".damaged*")
# a missing file is not damage
for k in glob.glob(p + ".damaged*"): os.remove(k)
if os.path.exists(p): os.remove(p)
assert A.act(S, root, {"op": "prefs", "beat": 2, "filter": "all"})["ok"]
print("hardening damaged OK")
