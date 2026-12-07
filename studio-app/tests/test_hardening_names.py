"""v3-20 B1/B10: a NEW video can never reuse the name of an existing video in ANY state (local, archived stub, Recently deleted, Drive-only);
the leftover-folder branch moves every staged file. Plain script."""
import sys, os, tempfile, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import storage, store, script_step_api as SS
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
al = lambda p, ws: [WordTime(w, .2 + .3 * i, .45 + .3 * i, .9) for i, w in enumerate(ws)]
root, drive = tempfile.mkdtemp(), tempfile.mkdtemp()
storage.ALLOW_SAME_DEVICE = True; storage.mark_drive(drive)
hub = storage.SyncHub(root, drive)
S = Session(root, lambda p, d: Engine(p, d, FakeTTS(), None, al, sync=hub.queue_for(d)))
S.drive_root, S.hub = drive, hub
def drain():
    for _ in range(6): hub.run_once()
def drive_texts(folder): return [p["text"] for p in json.load(open(os.path.join(drive, "channels", "History", folder, "project.json")))["paragraphs"]]
def refused(ch, n, t):
    try: S.new_video(ch, n, t, ["BRAND NEW."], "narrator")
    except ValueError as e: return str(e)
    return None

# 1 local project: refused (old behaviour kept)
S.new_video("History", 1, "Aqueduct", ["Old paragraph one."], "narrator"); v1 = S.dir; drain()
assert "already exists" in (refused("History", 1, "Aqueduct") or ""), "local project"
# 2 archived stub (only manifest.json locally): refused, Drive copy untouched
S.new_video("History", 2, "Other", ["x"], "narrator")
storage.archive_video(root, drive, v1)
assert storage.state_of(v1) == "archived" or not os.path.exists(os.path.join(v1, "project.json")), os.listdir(v1)
msg = refused("History", 1, "Aqueduct"); assert msg and "already exists" in msg, msg
drain(); assert drive_texts("EP01_Aqueduct") == ["Old paragraph one."], drive_texts("EP01_Aqueduct")
# 3 soft-deleted (no local folder, trash item + Drive manifest deleted_at): refused, nothing overwritten
S.new_video("History", 3, "Twin", ["Twin original words."], "narrator"); t = S.dir; drain()
S.new_video("History", 4, "Filler", ["y"], "narrator")
storage.soft_delete(root, root, "History/" + os.path.basename(t), drive_root=drive)
msg = refused("History", 3, "Twin"); assert msg and "Recently deleted" in msg, msg
drain(); assert drive_texts("EP03_Twin") == ["Twin original words."]
assert json.load(open(os.path.join(drive, "channels/History/EP03_Twin/manifest.json"))).get("deleted_at"), "deleted_at lost"
# 4 Drive-only folder with no local trace (runtime reset): refused
os.makedirs(os.path.join(drive, "channels", "History", "EP05_Ghost")); json.dump({"x": 1}, open(os.path.join(drive, "channels/History/EP05_Ghost/project.json"), "w"))
msg = refused("History", 5, "Ghost"); assert msg and "on Drive only" in msg, msg
# 5 the Script page create path uses the same check (error text on the title field)
errs = SS._check_new(S, root, {"channel": "History", "number": 5, "title": "Ghost", "text": "Hello there.", "voice": ""})[0]
assert "Drive" in errs.get("title", ""), errs
errs = SS._check_new(S, root, {"channel": "History", "number": 3, "title": "Twin", "text": "Hello there.", "voice": ""})[0]
assert "Recently deleted" in errs.get("title", ""), errs
errs = SS._check_new(S, root, {"channel": "History", "number": 9, "title": "Fresh", "text": "Hello there.", "voice": ""})[0]
assert not errs.get("title"), errs
# 6 a free name still works
S.new_video("History", 9, "Fresh", ["ok"], "narrator")
# 7 B10: leftover folder (crash residue without project.json) -> every staged file arrives, incl. sections.json (format) and look.json
ld = store.video_dir(root, "History", 7, "Leftover"); os.makedirs(ld); open(os.path.join(ld, "junk.tmp"), "w").write("x")
S.new_video("History", 7, "Leftover", ["Tall one."], "narrator", aspect="9:16")
names = set(os.listdir(ld)); assert {"project.json", "script.txt", "look.json", "sections.json"} <= names, names
assert json.load(open(os.path.join(ld, "sections.json")))["render"]["aspect"] == "9:16"
print("hardening names OK")
