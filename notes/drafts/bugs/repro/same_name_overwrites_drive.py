import json, os, sys, tempfile
sys.path.insert(0, "/home/claude/YT/studio-app")
import numpy as np
from studio import storage, store
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n=int(24000*len(text)/13.0); return (0.1*np.sin(np.linspace(0,400,n))).astype(np.float32), 24000
al = lambda p, ws: [WordTime(w, .2+.3*i, .45+.3*i, .9) for i, w in enumerate(ws)]
root, drive = tempfile.mkdtemp(), tempfile.mkdtemp()
storage.ALLOW_SAME_DEVICE = True; storage.mark_drive(drive)
hub = storage.SyncHub(root, drive)
S = Session(root, lambda p, d: Engine(p, d, FakeTTS(), None, al, sync=hub.queue_for(d)))
S.drive_root, S.hub = drive, hub
S.new_video("History", 1, "Aqueduct", ["Old paragraph one, the real work.", "Old two."], "narrator"); v1 = S.dir
hub.flush(10) if hub.run_once() is not None else None
for _ in range(5): hub.run_once()
S.new_video("History", 2, "Other", ["x"], "narrator")
r = storage.archive_video(root, drive, v1, summary=None)
print("archived:", r, "state:", storage.state_of(v1), "local files:", os.listdir(v1))
# same channel/number/title again
try:
    S.new_video("History", 1, "Aqueduct", ["BRAND NEW text."], "narrator"); print("new_video accepted; state:", storage.state_of(S.dir), "files:", sorted(os.listdir(S.dir)))
except Exception as e:
    print("refused:", e)
for _ in range(5): hub.run_once()
print("Drive project.json paragraphs now:", [p["text"] for p in json.load(open(os.path.join(drive, "channels/History/EP01_Aqueduct/project.json")))["paragraphs"]])
# soft delete path
S.new_video("History", 3, "Twin", ["Twin original words."], "narrator"); t = S.dir
for _ in range(5): hub.run_once()
S.new_video("History", 4, "Filler", ["y"], "narrator")
sh = root
storage.soft_delete(root, sh, "History/" + os.path.basename(t), drive_root=drive)
S.new_video("History", 3, "Twin", ["Twin NEW words."], "narrator")
for _ in range(5): hub.run_once()
print("Drive Twin project.json now:", [p["text"] for p in json.load(open(os.path.join(drive, "channels/History/EP03_Twin/project.json")))["paragraphs"]], "| Drive manifest deleted_at:", json.load(open(os.path.join(drive, "channels/History/EP03_Twin/manifest.json"))).get("deleted_at"))
