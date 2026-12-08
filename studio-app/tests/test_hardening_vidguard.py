"""v3-20 B2: a page write for another video than the open one is refused ("This tab shows another video. Reload."), nothing lands in the open video; reads are never refused;
every page server wrapper goes through vidguard and every page script sends `_vid`. Plain script."""
import sys, os, tempfile, glob, re; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import numpy as np
from studio import scenes_api as A, media_api as MA, vidguard
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
import media_fixtures as F

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
al = lambda p, ws: [WordTime(w, .2 + .3 * i, .45 + .3 * i, .9) for i, w in enumerate(ws)]
root = tempfile.mkdtemp(); S = Session(root, lambda p, d: Engine(p, d, FakeTTS(), None, al))
T = ["The arches carried the water.", "The channel ran on."]
S.new_video("History", 1, "Alpha", T, "narrator"); a_dir = S.dir; beats = [b.id for b in S.beats()]; vid_a = vidguard.vid(S)
up = MA.upload_root(); os.makedirs(up, exist_ok=True); src = tempfile.mkdtemp(dir=up)
S.new_video("History", 2, "Beta", T, "narrator"); b_dir = S.dir; vid_b = vidguard.vid(S)
assert vid_a == "channels/History/EP01_Alpha" and vid_b == "channels/History/EP02_Beta", (vid_a, vid_b)
act = lambda a: vidguard.run(S, a, lambda x: A.act(S, root, x))
def media(d): return os.listdir(os.path.join(d, "media")) if os.path.isdir(os.path.join(d, "media")) else []
# stale tab (loaded Alpha) drops a picture while Beta is open: refused, nothing written anywhere
r = act({"op": "drop", "beat": beats[0], "path": F.png(src, "a.png", "1920x1080"), "name": "a.png", "_vid": vid_a})
assert r.get("ok") is False and r.get("stale") and "another video" in r["error"] and "Reload" in r["error"], r
assert media(a_dir) == [] and media(b_dir) == [], (media(a_dir), media(b_dir))
# the same drop from a tab that shows Beta works and lands in Beta
r = act({"op": "drop", "beat": [b.id for b in S.beats()][0], "path": F.png(src, "b.png", "1920x1080"), "name": "b.png", "_vid": vid_b})
assert r.get("ok"), r; assert len(media(b_dir)) >= 1 and media(a_dir) == []
# answers are stamped with the open video; reads from a stale tab are answered (full state, never "same")
st = act({"op": "state"}); assert st.get("vid") == vid_b, st.get("vid")
st2 = act({"op": "state", "sig": st["sig"], "_vid": vid_a}); assert not st2.get("same") and st2.get("vid") == vid_b and st2.get("beats"), st2.keys()
assert act({"op": "poll", "_vid": vid_a}).get("ok") is True
# a call without _vid is not checked (older page / script)
assert act({"op": "state"}).get("ok")
# every page wrapper is guarded; every page script sends _vid through Studio.guard
st_dir = os.path.join(HERE, "..", "studio")
for f in ("card", "look", "prompts", "scenes", "script", "voice", "shell", "media", "subtitle"):
    assert "vidguard.run" in open(os.path.join(st_dir, f + "_ui.py"), encoding="utf-8").read(), f
for f in ("card_page", "look_page", "prompts_page", "scenes_page", "voice_page", "script_page", "media_cards", "shell", "subtitle_page"):
    s = open(os.path.join(st_dir, "static", f + ".js"), encoding="utf-8").read()
    assert "Studio.guard" in s, f
    assert not re.search(r"(?<![\w.])server\.act\(a\)(?!\))", s.replace("x => server.act(x)", "").replace(": server.act(a)", "")) or f == "shell", f
print("hardening vidguard OK")
