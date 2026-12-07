import json, os, sys, tempfile
sys.path.insert(0, "/home/claude/YT/studio-app"); sys.path.insert(0, "/home/claude/YT/studio-app/tests")
import numpy as np
from studio import scenes_api as A, media_api as MA
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
import media_fixtures as F
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n=int(24000*len(text)/13.0); return (0.1*np.sin(np.linspace(0,400,n))).astype(np.float32), 24000
al = lambda p, ws: [WordTime(w, .2+.3*i, .45+.3*i, .9) for i, w in enumerate(ws)]
root = tempfile.mkdtemp(); S = Session(root, lambda p, d: Engine(p, d, FakeTTS(), None, al))
T = ["The arches carried the water.", "The channel ran on."]
S.new_video("History", 1, "Alpha", T, "narrator"); A_dir = S.dir; beatsA = [b.id for b in S.beats()]
up = MA.upload_root(); os.makedirs(up, exist_ok=True); src = tempfile.mkdtemp(dir=up)
S.new_video("History", 2, "Beta", T, "narrator"); B_dir = S.dir
# "tab A" still shows Alpha and drops a picture on its beat 1; the server has Beta open
r = A.act(S, root, {"op": "drop", "beat": beatsA[0], "path": F.png(src, "a.png", "1920x1080"), "name": "a.png"})
print("drop ok:", r.get("ok"), "| media in Alpha:", os.listdir(os.path.join(A_dir, "media")) if os.path.isdir(os.path.join(A_dir, "media")) else [], "| media in Beta:", os.listdir(os.path.join(B_dir, "media")))
# media.json damaged -> next import
mj = os.path.join(B_dir, "media.json"); before = json.load(open(mj)); open(mj, "w").write(before and json.dumps(before)[:-5])
r2 = A.act(S, root, {"op": "drop", "beat": beatsA[1], "path": F.png(src, "b.png", "1280x720"), "name": "b.png"})
after = json.load(open(mj)); print("items before:", [i["id"] for i in before["items"]], "after:", [(i["id"], i["file"]) for i in after["items"]])
