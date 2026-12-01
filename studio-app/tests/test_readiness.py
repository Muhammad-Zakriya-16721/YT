"""Tests for the gaps the readiness audit found: validated import/export, background Drive sync + restore, stop/switches in the subtitle stage,
fingerprint covers voice/cfg/chunk size, saves are thread-safe."""
import sys, os, tempfile, json, threading, time; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import store, textprep
from studio.jobs import Engine
from studio.align import WordTime

class TTS:
    def __init__(s): s.calls = []
    def __call__(s, text, steps, cfg, seed, on_iter, cancel):
        s.calls.append(text); n = int(24000 * len(text) / 13); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def al(path, words): return [WordTime(w, 0.2 + 0.3 * i, 0.45 + 0.3 * i, .9) for i, w in enumerate(words)]
def mk(texts, tts=None, aligner=al, sync=None, **kw):
    p = store.new_project("H", 1, "T", texts, "v", settings={"steps": 10, "pause": 0.6}, **kw); d = tempfile.mkdtemp()
    return Engine(p, d, tts or TTS(), None, aligner, sync), d

# ---- import / export / validation
p = store.new_project("H", 3, "Silk Road", ["One.", "Two."], "narr", voice_sig="abc")
txt = store.export_project(p); back = store.import_project(txt)
assert [q["text"] for q in back["paragraphs"]] == ["One.", "Two."] and back["voice_sig"] == "abc" and back["number"] == 3
assert all(q["audio_file"] is None for q in back["paragraphs"]), "default export is portable: no audio paths"
bad = [
    "not json", "[]", json.dumps({"paragraphs": []}), json.dumps({"schema": 99, "paragraphs": [{"text": "x"}]}),
    json.dumps({"paragraphs": [{"text": "x" * 20001}]}), json.dumps({"paragraphs": [{"text": 5}]}),
    json.dumps({"paragraphs": [{"text": "x", "audio_file": "../../etc/passwd"}]}), json.dumps({"paragraphs": [{"text": "x", "audio_file": "/etc/passwd"}]}),
    json.dumps({"paragraphs": [{"text": "x"}], "settings": {"steps": 10 ** 9}}), json.dumps({"paragraphs": [{"text": "x"}], "settings": {"cfg": "high"}}),
    json.dumps({"paragraphs": [{"text": "x"}], "settings": {"pause": True}}), json.dumps({"paragraphs": [{"text": "x"}], "pronunciations": {"a": 1}}),
]
for b in bad:
    try: store.import_project(b); raise SystemExit("hostile project accepted: " + b[:60])
    except ValueError: pass
ok = store.import_project(json.dumps({"paragraphs": [{"text": "x"}], "settings": {"steps": 8, "cfg": 1.6}}))
assert ok["settings"]["steps"] == 8 and ok["paragraphs"][0]["flags"] == {"audio": True, "check": True, "subs": True}
# pause markers are capped
assert textprep.lead_pause("[pause 99999s] Hi") == textprep.MAX_PAUSE
assert [pt.pause_after for pt in textprep.prepare_paragraph("A. [pause 99999s] B.")] == [textprep.MAX_PAUSE, 0.0]

# ---- fingerprint covers voice signature, cfg and chunk size -> only then audio is queued again
t = TTS(); e, d = mk(["Hello there friend."], t, voice_sig="v1"); e.start(); e.join(); n0 = len(t.calls)
e.set_setting("sub_shift", 0.1); e.start(); e.join(); assert len(t.calls) == n0, "subtitle shift must not regenerate audio"
e.set_setting("cfg", 1.6); assert e.snapshot()["paragraphs"][0]["audio"] == "queued"; e.start(); e.join(); assert len(t.calls) == n0 + 1
e.set_setting("max_chunk_chars", 300); e.start(); e.join(); assert len(t.calls) == n0 + 2
e.p["voice_sig"] = "v2"; e._refresh_stale(); e.start(); e.join(); assert len(t.calls) == n0 + 3, "another clip/transcript must regenerate"

# ---- subtitle stage honours stop and switches, per paragraph
holder = {}
def al_stop(path, words):
    if words and words[0] == "one": holder["e"].request_stop("after")
    return al(path, words)
e, d = mk(["One.", "Two.", "Three."], aligner=al_stop); holder["e"] = e; e.start(); e.join()
sn = e.snapshot(); assert e.state == "idle" and [p["subs"] for p in sn["paragraphs"]] == ["done", "queued", "queued"], (e.state, sn["paragraphs"])
def al_off(path, words):
    if words and words[0] == "one": holder["e"].set_flag(2, "subs", False)       # switched off while paragraph 1 is being timed
    return al(path, words)
e, d = mk(["One.", "Two.", "Three."], aligner=al_off); holder["e"] = e; e.start(); e.join()
assert e.state == "done" and [p["subs"] for p in e.snapshot()["paragraphs"]] == ["done", "done", "off"], e.snapshot()["paragraphs"]

# ---- saving is thread-safe while the UI toggles switches
e, d = mk(["Alpha beta."] * 12); stop = threading.Event(); errs = []
def hammer():
    i = 0
    while not stop.is_set():
        try: e.set_flag(i % 12, "check", i % 2 == 0); e.update_text(i % 12, f"Alpha beta {i % 7}."); i += 1
        except Exception as ex: errs.append(repr(ex)); break
th = threading.Thread(target=hammer); th.start(); e.start(); e.join(); stop.set(); th.join()
assert not errs and e.state in ("done", "idle"), (errs, e.state, e.error)
json.load(open(os.path.join(d, "project.json")))                                # file on disk is valid JSON

# ---- background Drive sync, flush, and restore after a "Colab reset"
local, remote = tempfile.mkdtemp(), tempfile.mkdtemp()
q = store.SyncQueue(local, remote); q.start(interval=0.05)
e, d = mk(["One.", "Two."], sync=None); e.dir = local; e.sync = q; e.start(); e.join()
assert q.flush(10) and os.path.exists(os.path.join(remote, "project.json")) and os.path.exists(os.path.join(remote, "audio", "p01.wav")); q.stop()
fresh = tempfile.mkdtemp(); got = store.restore_project(remote, fresh)
assert "project.json" in got and os.path.join("audio", "p02.wav") in got and store.restore_project(remote, fresh) == []
p2 = store.load_project(os.path.join(fresh, "project.json")); e2 = Engine(p2, fresh, TTS(), None, al)
assert [x["audio"] for x in e2.snapshot()["paragraphs"]] == ["done", "done"], "resume after reset finds the restored audio"
print("readiness tests passed")
