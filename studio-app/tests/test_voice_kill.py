"""Voice step crash safety (v3-05): kill -9 in the middle of generation and between a finished clip and its take record; a partial wav is never listed; takes.json stays valid; the next start repairs
and finishes; every file the Voice step writes is queued for the Drive copy; a full disk shows a plain message (not "the model stopped"). Run: python3 tests/test_voice_kill.py"""
import sys, os, subprocess, tempfile, time, json, signal; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import voice_api as V, takes, storage, store, audio
from studio.session import Session
from studio.jobs import Engine
HERE = os.path.dirname(os.path.abspath(__file__))
n_checks = 0
def ok(c, msg=""):
    global n_checks; n_checks += 1; assert c, msg
CHILD = r'''
import sys, os, time, numpy as np; sys.path.insert(0, %r)
from studio import voice_api as V, takes
from studio.session import Session
from studio.jobs import Engine
root, mode = sys.argv[1], sys.argv[2]
class TTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        for k in range(4):
            time.sleep(0.15); on_iter(k + 1)
        n = int(24000 * 3); return (0.1 * np.sin(np.linspace(0, 300, n))).astype(np.float32), 24000
S = Session(root, lambda proj, d: Engine(proj, d, TTS(), None, None)); S.open_video("History", 1, "Kill test")
V.ensure_hook(S)
if mode == "between":                      # die right after the wav is written, before the take record exists
    orig = S.engine.on_audio_done
    def die(pi):
        if pi == 1: os._exit(9)
        orig(pi)
    S.engine.on_audio_done = die
print("READY", flush=True)
V.act(S, root, {"op": "make_all"})
time.sleep(60)
''' % os.path.join(HERE, "..")
class TTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); return (0.1 * np.sin(np.linspace(0, 300, 24000 * 3))).astype(np.float32), 24000
def make_root():
    root = tempfile.mkdtemp(); S = Session(root, lambda proj, d: Engine(proj, d, TTS(), None, None))
    S.new_video("History", 1, "Kill test", ["Paragraph %d of the kill test." % i for i in range(8)], None); return root, S
# --- kill -9 mid generation
root, S = make_root(); script = os.path.join(root, "child.py"); open(script, "w").write(CHILD)
p = subprocess.Popen([sys.executable, script, root, "mid"], stdout=subprocess.PIPE, text=True); ok(p.stdout.readline().strip() == "READY")
vdir = S.dir; t0 = time.time()
while time.time() - t0 < 20 and len([f for f in os.listdir(os.path.join(vdir, "audio")) if f.endswith(".wav")] if os.path.isdir(os.path.join(vdir, "audio")) else []) < 3: time.sleep(0.05)
p.send_signal(signal.SIGKILL); p.wait(); ok(p.returncode == -9)
S2 = Session(root, lambda proj, d: Engine(proj, d, TTS(), None, None)); S2.open_video("History", 1, "Kill test"); V.ensure_hook(S2)
st = V.state(S2, root); wavs = sorted(f for f in os.listdir(os.path.join(vdir, "audio")) if f.endswith(".wav"))
ok(st["counts"]["audio"] == len(wavs) and 3 <= len(wavs) < 8, (st["counts"], wavs))
lf = storage.list_files(vdir); ok(not any(f.endswith(".part") for f in lf) and all(f in lf for f in ["project.json"] + ["audio/" + w for w in wavs]), lf)
ok(all(p_["has_audio"] == (("p%02d.wav" % (p_["i"] + 1)) in wavs) for p_ in st["paragraphs"]), "a clip is listed only if its finished wav exists")
for w in wavs: audio.read_wav(os.path.join(vdir, "audio", w))                           # every listed wav is complete
tj = os.path.join(vdir, "takes.json"); ok(not os.path.exists(tj) or isinstance(json.load(open(tj)), dict))
r = V.act(S2, root, {"op": "make_all"}); S2.engine.join(60); st = V.state(S2, root); ok(r["ok"] and st["counts"]["audio"] == 8 and st["counts"]["failed"] == 0, st["counts"])
# --- kill between the clip and its take record: repaired by the next look at that paragraph
root, S = make_root(); script = os.path.join(root, "child.py"); open(script, "w").write(CHILD)
p = subprocess.Popen([sys.executable, script, root, "between"], stdout=subprocess.PIPE, text=True); p.stdout.readline(); p.wait(30); ok(p.returncode == 9, p.returncode)
S2 = Session(root, lambda proj, d: Engine(proj, d, TTS(), None, None)); S2.open_video("History", 1, "Kill test"); V.ensure_hook(S2)
ok(os.path.exists(os.path.join(S2.dir, "audio", "p02.wav")) and takes.listing(S2.dir, 1) == [], "clip exists, no take record yet")
d = V.detail(S2, root, 1); ok(len(d["takes"]) == 1 and d["takes"][0]["current"] and os.path.exists(os.path.join(S2.dir, d["takes"][0]["url"]["rel"])), d["takes"])
# --- every file the Voice step writes is queued for the Drive copy (fake sync queue)
class Sync:
    state = "ok"
    def __init__(s): s.pending, s.q = [], []
    def enqueue(s, rel): s.q.append(rel)
root = tempfile.mkdtemp(); sy = Sync(); S = Session(root, lambda proj, d: Engine(proj, d, TTS(), None, None, sy))
S.new_video("History", 1, "Sync test", ["One paragraph here.", "Two paragraphs here."], None); V.ensure_hook(S)
V.act(S, root, {"op": "make", "i": 0}); S.engine.join(30); V.act(S, root, {"op": "heard", "i": 0, "mark": "ok"}); V.detail(S, root, 0)
ok({"audio/takes/p01_t1.wav", "takes.json"} <= set(sy.q), "a recorded take and its list are queued for Drive at once: " + str(sorted(set(sy.q))))
V.act(S, root, {"op": "make", "i": 0, "redo": True}); S.engine.join(30)
V.act(S, root, {"op": "peaks", "i": 0}); V.act(S, root, {"op": "use_take", "i": 0, "take": 1}); q = set(sy.q)
ok({"project.json", "audio/p01.wav", "audio/takes/p01_t1.wav", "audio/takes/p01_t2.wav", "takes.json", "script_ui.json", "audio/peaks.json"} <= q, sorted(q))
# --- a deleted take: gone from the file list / manifest, and a still-queued copy of it is skipped (never retried); Drive data itself is never deleted by the app
root = tempfile.mkdtemp(); remote = tempfile.mkdtemp(); q = store.SyncQueue(root, remote, persist=False)
S = Session(root, lambda proj, d: Engine(proj, d, TTS(), None, None, q)); S.new_video("History", 1, "Del test", ["One paragraph here."], None); V.ensure_hook(S)
V.act(S, root, {"op": "make", "i": 0}); S.engine.join(30); V.act(S, root, {"op": "make", "i": 0, "redo": True}); S.engine.join(30); V.detail(S, root, 0)
q.run_once(); ok(not q.failed and "audio/takes/p01_t1.wav" in storage.list_files(S.dir))
V.act(S, root, {"op": "make", "i": 0, "redo": True}); S.engine.join(30); V.detail(S, root, 0); q.pending.append("audio/takes/p01_t2.wav") if "audio/takes/p01_t2.wav" not in q.pending else None
r = V.act(S, root, {"op": "delete_take", "i": 0, "take": 2}); ok(r["ok"], r)
ok("audio/takes/p01_t2.wav" not in storage.list_files(S.dir), "the manifest is built from the file list: a deleted take is gone from it")
q.run_once(); ok("audio/takes/p01_t2.wav" not in q.pending and not q.failed, (q.pending, q.failed))
# --- a full disk: the clip fails with a plain message about the disk, Retry works afterwards
root, S = make_root(); V.ensure_hook(S); orig = audio.write_wav
def full(path, samples, sr): raise OSError(28, "No space left on device")
audio.write_wav = full; V.act(S, root, {"op": "make", "i": 0}); S.engine.join(30); st = V.state(S, root); p0 = st["paragraphs"][0]
ok(p0["status"] == "failed" and "disk is full" in p0["error"]["msg"] and "model" not in p0["error"]["msg"].lower() and st["queue"]["rows"][0]["state"] == "failed" and not any(f.endswith(".part") for f in storage.list_files(S.dir)), p0)
audio.write_wav = orig; ok(V.act(S, root, {"op": "make", "i": 0})["ok"]); S.engine.join(30); ok(V.state(S, root)["paragraphs"][0]["status"] == "to hear")
print(f"test_voice_kill OK ({n_checks} checks)")
