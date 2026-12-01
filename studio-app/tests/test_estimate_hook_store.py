import sys, os, wave, tempfile, types, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio.estimate import *
from studio.progress_hook import hook_tqdm, Cancelled
from studio.store import *

# ---- estimate: matches the user's measured points exactly, interpolates between, extrapolates sensibly
for s, v in MEASURED_SPEED: assert abs(gen_speed(s) - v) < 1e-9
assert 1.44 < gen_speed(8) < 1.95 and gen_speed(2) < 1.19 and gen_speed(40) > 4.32
assert abs(estimate_generation_seconds(900, 10) - 900 * 1.95) < 1e-6           # 15 min of audio at 10 steps
c = Calibration(); c.update(chars=1300, audio_s=100, iters=620); c.update(chars=1500, audio_s=100, iters=640)
assert 13 < c.cps < 15 and 6.2 < c.iters_per_s < 6.4 and c.runs == 2
assert Calibration.from_dict(c.to_dict()).cps == c.cps
# speed factor: a GPU twice as fast as the T4 table halves the estimate; degenerate timings are ignored
g = Calibration(); g.update(chars=1300, audio_s=100, wall_s=100 * gen_speed(10) / 2, steps=10)
assert abs(g.speed_factor - 0.5) < 1e-9 and abs(estimate_generation_seconds(100, 10, g) - 100 * gen_speed(10) / 2) < 1e-6
g.update(chars=10, audio_s=0.1, wall_s=0.001, steps=10); assert abs(g.speed_factor - 0.5) < 1e-9, "ignored"
assert Calibration.from_dict(g.to_dict()).speed_factor == g.speed_factor
h = Calibration(); h.update(chars=1300, audio_s=100, wall_s=100 * gen_speed(4), steps=4); assert abs(h.speed_factor - 1.0) < 1e-9, "factor is independent of the steps used"
assert abs(estimate_audio_seconds(1600) - 1600 / DEFAULT_CPS) < 1e-9 and DEFAULT_CPS == 13.6, "default rate is the measured 13.6 spoken chars/s"
# ---- progress model: time-based first, iteration-based once calibrated, never decreases, never hits 1.0
pm = ProgressModel(expected_audio_s=20, steps=10)                                  # 20 s of audio = 125 iterations at 6.25/s
f = [pm.fraction(0, n) for n in (0, 25, 62, 100, 125, 200)]
assert f[0] == 0 and f == sorted(f) and abs(f[2] - 62 / 125) < 1e-9 and f[-1] == 0.99, f
pm = ProgressModel(20, 10); assert pm.fraction(1000, 0) <= 0.05, "before the first iteration progress stays small"
cal = Calibration(iters_per_s=6.0)
pm = ProgressModel(20, 10, cal); seq = [pm.fraction(0, n) for n in (0, 30, 60, 90, 120, 125)]
assert abs(seq[2] - 0.5) < 1e-9 and seq == sorted(seq) and seq[-1] == 0.99
pm = ProgressModel(20, 10, cal)                                                    # a bad-take retry restarts the counter
a = [pm.fraction(0, n) for n in (10, 40, 60)]; b = [pm.fraction(0, n) for n in (5, 20)]
assert pm.attempts == 2 and b[0] >= a[-1] and b == sorted(b), (a, b)
# ---- hook: counts every iteration, can cancel between iterations, always restores the original
mod = types.SimpleNamespace(tqdm=lambda it, *a, **k: it)
def loop(n):
    out = []
    for i in mod.tqdm(range(n)):
        out.append(i)
    return out
seen = []
with hook_tqdm(mod, seen.append): assert loop(5) == [0, 1, 2, 3, 4]
assert seen == [1, 2, 3, 4, 5] and mod.tqdm(range(2)) is not None
orig = mod.tqdm; stop = {"v": False}
try:
    with hook_tqdm(mod, lambda n: stop.update(v=(n >= 3)), lambda: stop["v"]): loop(100)
    raise SystemExit("expected Cancelled")
except Cancelled: pass
assert mod.tqdm is orig, "original tqdm not restored after cancel"
# ---- store
assert folder_name(1, "Rome: Silk & Spice!") == "EP01_Rome_Silk_Spice" and folder_name(7, "!!!") == "EP07_Untitled"
assert slug("../../etc/passwd") == "etc_passwd"
tmp = tempfile.mkdtemp()
try: safe_join(tmp, "..", "x"); raise SystemExit("expected ValueError")
except ValueError: pass
assert safe_join(tmp, "audio", "p1.wav").startswith(os.path.realpath(tmp))
proj = new_project("History", 1, "Silk Road", ["One.", "Two.", "Three."], "narrator")
pth = os.path.join(tmp, "project.json"); atomic_write_json(pth, proj); assert load_project(pth) == proj
assert not [f for f in os.listdir(tmp) if f.startswith(".tmp_")], "temp file left behind"
bad = os.path.join(tmp, "bad.json"); json.dump({"schema": 99}, open(bad, "w"))
try: load_project(bad); raise SystemExit("expected newer-schema error")
except ValueError: pass
def write_wav(path, secs=0.1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(b"\0\0" * int(24000 * secs))
write_wav(os.path.join(tmp, "audio", "p1.wav")); open(os.path.join(tmp, "audio", "p2.wav"), "wb").write(b"RIFF....half written")
proj["paragraphs"][0]["audio_file"] = "audio/p1.wav"; proj["paragraphs"][1]["audio_file"] = "audio/p2.wav"; proj["paragraphs"][2]["audio_file"] = "audio/missing.wav"
assert scan_resume(proj, tmp) == [True, False, False] and proj["paragraphs"][1]["audio_file"] is None, "half-written file must not count as done"
# ---- sync queue: copies, verifies, survives failures, re-queues changed files
local, remote = tempfile.mkdtemp(), tempfile.mkdtemp(); write_wav(os.path.join(local, "audio", "p1.wav")); open(os.path.join(local, "script.txt"), "w").write("hi")
q = SyncQueue(local, remote); q.enqueue("audio/p1.wav"); q.enqueue("script.txt"); q.enqueue("script.txt")
assert q.state == "copying" and len(q.pending) == 2
assert q.run_once(max_files=1) == 1 and len(q.pending) == 1
q.run_once(); assert q.state == "ok" and os.path.exists(os.path.join(remote, "audio", "p1.wav"))
flaky = {"n": 0}
def bad_copy(a, b):
    flaky["n"] += 1
    if flaky["n"] == 1: raise OSError("Input/output error")
    shutil.copy2(a, b)
q2 = SyncQueue(local, tempfile.mkdtemp(), copy=bad_copy); q2.enqueue("script.txt")
q2.run_once(); assert q2.state == "copying" and q2.failed == {"script.txt": 1} and "Input/output" in q2.last_error
q2.run_once(); assert q2.state == "ok" and not q2.failed
q.enqueue("script.txt"); assert q.state == "copying", "file changed after sync must be copied again"
try: q.enqueue("../outside.txt"); raise SystemExit("expected ValueError")
except ValueError: pass
# ---- presets: save, list, load, overwrite, delete, safe names
pr = tempfile.mkdtemp(); opts = {"max_chars": 32, "max_lines": 2, "max_cps": 17.0}
save_preset(pr, "subtitles", "Shorts style", opts); save_preset(pr, "subtitles", "Long videos", {"max_chars": 42})
assert list_presets(pr, "subtitles") == ["Long videos", "Shorts style"] and list_presets(pr, "voice") == []
assert load_preset(pr, "subtitles", "Shorts style") == opts
save_preset(pr, "subtitles", "Shorts style", {"max_chars": 28}); assert load_preset(pr, "subtitles", "Shorts style") == {"max_chars": 28} and len(list_presets(pr, "subtitles")) == 2
delete_preset(pr, "subtitles", "Long videos"); assert list_presets(pr, "subtitles") == ["Shorts style"]
for bad in ("", "!!!", "../../x"):
    try: save_preset(pr, "subtitles", bad, {}) if bad != "../../x" else None
    except ValueError: pass
    else: assert bad == "../../x", "bad name accepted"
assert os.path.realpath(preset_path(pr, "subtitles", "../../x")).startswith(os.path.realpath(pr)), "traversal"
# ---- layout helpers stay inside the studio root and use safe names
lr = tempfile.mkdtemp()
assert video_dir(lr, "History", 1, "Silk Road").endswith(os.path.join("channels", "History", "EP01_Silk_Road"))
assert voice_dir(lr, "Narrator calm low").endswith(os.path.join("voices", "Narrator_calm_low"))
assert os.path.realpath(video_dir(lr, "../../etc", 3, "../x")).startswith(os.path.realpath(lr))
try: video_dir(lr, "!!!", 1, "x"); raise SystemExit("expected ValueError")
except ValueError: pass
print("estimate, hook and store tests passed")

# --- audit 2026-12-02: sync queue copies atomically, drops vanished files, survives any exception; restore also takes same-size newer files
import tempfile as _tf, os as _os, time as _t, shutil as _sh
from studio import store as _st
_L, _R = _tf.mkdtemp(), _tf.mkdtemp()
open(_os.path.join(_L, "project.json"), "w").write('{"v": 1}')
def _half_then_boom(src, dst):                                    # writes half the bytes, then fails (a dropped Drive connection)
    with open(dst, "w") as f: f.write('{"v"')
    raise OSError("connection lost")
q = _st.SyncQueue(_L, _R, copy=_half_then_boom); q.enqueue("project.json"); q.run_once()
assert not _os.path.exists(_os.path.join(_R, "project.json")) and q.pending == ["project.json"] and not [f for f in _os.listdir(_R) if f.startswith(".tmp_")], _os.listdir(_R)
def _boom(src, dst): raise RuntimeError("not an OSError")
q._copy = _boom; q.run_once(); assert q.pending == ["project.json"] and "RuntimeError" in q.last_error and q.failed["project.json"] == 2     # was: an uncaught exception killed the sync thread
q._copy = _sh.copy2; q.run_once(); assert q.pending == [] and open(_os.path.join(_R, "project.json")).read() == '{"v": 1}'
open(_os.path.join(_L, "gone.json"), "w").write("x"); q.enqueue("gone.json"); _os.remove(_os.path.join(_L, "gone.json")); q.run_once()
assert q.pending == [] and q.skipped == ["gone.json"]                                              # was: retried forever
q.start(interval=0.05); q._copy = _boom; open(_os.path.join(_L, "b.json"), "w").write("y"); q.enqueue("b.json"); _t.sleep(0.4)
assert q._thread.is_alive(), "sync thread died on a non-OSError"
q._copy = _sh.copy2; assert q.flush(5); q.stop()
# restore: a remote file with the same size but newer content replaces the stale local copy
_D = _tf.mkdtemp(); open(_os.path.join(_D, "p.json"), "w").write('{"a": 1}'); _t.sleep(1.1); _R2 = _tf.mkdtemp(); open(_os.path.join(_R2, "p.json"), "w").write('{"a": 2}')
assert _st.restore_project(_R2, _D) == ["p.json"] and open(_os.path.join(_D, "p.json")).read() == '{"a": 2}'
assert _st.restore_project(_R2, _D) == []                                                          # nothing more to do the second time
print("sync queue audit fixes ok")
