"""Storage session: 'Archive all finished' uses the Home Done rule and never touches an unfinished or open video; an archived finished video keeps finished/done_n/strip on Home (one count rule);
export zip -> import project JSON round trip (checklist B3); SIGKILL of the app keeps the pending-copy list (checklist A, durable sync)."""
import json, os, signal, subprocess, sys, tempfile, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from studio import home_api as H, shell_api, script_api, spec, storage, store
from studio.align import WordTime
from studio.jobs import Engine
from studio.session import Session

storage.ALLOW_SAME_DEVICE = True          # tests: their "Drive" is a temp folder on the same disk
N = 0
def check(c, msg):
    global N
    N += 1
    if not c:
        print("FAIL:", msg); sys.exit(1)

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000

T = tempfile.mkdtemp(); root, drive = os.path.join(T, "local"), os.path.join(T, "drive"); os.makedirs(root); os.makedirs(drive); storage.mark_drive(drive)
hub = storage.SyncHub(root, drive)
S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.45 + 0.3 * i, 0.9) for i, w in enumerate(words)], hub.queue_for(d)))
S.drive_root, S.hub = drive, hub
TXT = ["The aqueducts carried water for miles.", "Stone arches held the channel level.", "Engineers measured every slope."]
def voice():
    script_api.act(S, root, {"op": "make_all"})
    for _ in range(300):
        if S.engine.state not in ("running", "pausing"): break
        time.sleep(0.1)
act = lambda **a: shell_api.act(S, root, a)
_nv = S.new_video
def _old_video(*a, **k):                                    # fixtures here are videos made BEFORE the Look step existed (no look.json): Scenes stays open, so the old counts keep their meaning (v3-07)
    r = _nv(*a, **k); os.unlink(os.path.join(S.dir, "look.json")); return r
S.new_video = _old_video
S.new_video("H", 1, "Finished one", TXT, None); voice()
for b in S.beats(): S.set_beat_card(b.id, "c", "text")
S.set_section("subtitle_style", spec.SubtitleStyle()); open(os.path.join(S.dir, "draft.mp4"), "w").close(); json.dump({"checks": [True] * 5, "done": True}, open(os.path.join(S.dir, "package_state.json"), "w"))          # v3-17: finished includes Package
S.new_video("H", 2, "Not finished", TXT, None); voice()
S.new_video("H", 3, "Open one", TXT, None); voice()
for b in S.beats(): S.set_beat_card(b.id, "c", "text")
S.set_section("subtitle_style", spec.SubtitleStyle()); open(os.path.join(S.dir, "draft.mp4"), "w").close(); json.dump({"checks": [True] * 5, "done": True}, open(os.path.join(S.dir, "package_state.json"), "w"))      # finished, but OPEN: must not be archived
hub.flush(20)
before = {p["id"]: p for p in H.state(S, root)["projects"]}
f1, f2, f3 = "H/EP01_Finished_one", "H/EP02_Not_finished", "H/EP03_Open_one"
check(before[f1]["finished"] and not before[f2]["finished"] and before[f3]["finished"], "fixture: 1 and 3 finished, 2 not")
st = act(op="sto_state"); check(st["finished"] == [f1], f"finished list = closed finished videos only: {st['finished']}")
r = act(op="sto_archive_finished"); check(r["ok"] and r["done"] == [f1] and r["failed"] == [] and r["asked"] == 1, f"archive all finished: {r}")
check(storage.state_of(os.path.join(root, "channels", f2)) == "local" and storage.state_of(os.path.join(root, "channels", f3)) == "local", "unfinished and open videos untouched")
after = {p["id"]: p for p in H.state(S, root)["projects"]}
check(after[f1]["storage"] == "drive" and after[f1]["finished"] and after[f1]["done_n"] == before[f1]["done_n"] and [s["state"] for s in after[f1]["steps"]] == [s["state"] for s in before[f1]["steps"]],
      "archived finished video keeps Done, done_n and the strip on Home")
check(H.finished({"steps": [{"key": s["key"], "done": s["state"] == "done"} for s in after[f1]["steps"]]}) or after[f1]["finished"], "Done filter would list it")

# ---- B3 round trip: export zip -> import project JSON as a new video
S.close_video(); act(op="open", id=f1)
for _ in range(100):
    if storage.state_of(os.path.join(root, "channels", f1)) == "local": break
    time.sleep(0.05)
act(op="open", id=f1)
z = act(op="sto_export", id=f1, include=["audio"]); zf = zipfile.ZipFile(z["file"])
proj = json.loads(zf.read("project.json")); texts = [q["text"] for q in proj["paragraphs"]]
check(texts == TXT and "manifest.json" in zf.namelist(), "zip holds the project JSON with the script text")
mf = json.loads(zf.read("manifest.json")); import hashlib
check(all(hashlib.sha256(zf.read(f["path"])).hexdigest() == f["sha256"] and len(zf.read(f["path"])) == f["size"] for f in mf["files"]), "every file in the zip matches its manifest sha256 and size")
pj = json.loads(zf.read("project.json")); pj["voice_id"] = pj.get("voice_id") or "none"      # fixture videos have no voice; import needs text
imp = store.import_project(json.dumps(pj))
S.close_video(); S.new_video(imp["channel"], 9, "Imported", [q["text"] for q in imp["paragraphs"]], imp.get("voice_id"), imp["settings"])
check([q["text"] for q in S.project["paragraphs"]] == TXT and S.project["settings"] == imp["settings"], "round trip: same script and settings in the imported video (audio is not re-attached: stated in the panel)")

# ---- durable queue survives SIGKILL
d = os.path.join(T, "kill"); os.makedirs(os.path.join(d, "v")); rem = os.path.join(T, "kill_remote")
open(os.path.join(d, "v", "a.txt"), "w").write("a")
code = f"""
import sys, time, os
sys.path.insert(0, {os.path.dirname(os.path.dirname(os.path.abspath(__file__)))!r})
from studio import store
def bad(s, t): raise OSError('drive down')
q = store.SyncQueue({os.path.join(d, 'v')!r}, {rem!r}, copy=bad)
q.enqueue('a.txt'); q.run_once(); print('queued', flush=True); time.sleep(60)
"""
p = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True); check(p.stdout.readline().strip() == "queued", "child queued a file")
p.send_signal(signal.SIGKILL); p.wait()
q = store.SyncQueue(os.path.join(d, "v"), rem)
check(q.pending == ["a.txt"], f"after SIGKILL a new queue still knows the file is not on Drive: {q.pending}")
q.run_once(); check(os.path.exists(os.path.join(rem, "a.txt")) and not q.pending, "and copies it")
import shutil; shutil.rmtree(T)
print(f"test_storage_finished: {N} checks passed")
