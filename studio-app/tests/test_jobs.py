import sys, os, tempfile, threading, time, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import store, audio, estimate
from studio.jobs import Engine
from studio.progress_hook import Cancelled
from studio.align import WordTime

class FakeTTS:
    def __init__(self, iters=12, delay=0.0): self.calls, self.iters, self.delay, self.before, self.fail_on = [], iters, delay, None, None
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        self.calls.append(text)
        if self.fail_on == len(self.calls): raise RuntimeError("CUDA out of memory")
        if self.before: self.before(len(self.calls), text)
        for i in range(1, self.iters + 1):
            if should_cancel(): raise Cancelled()
            on_iter(i)
            if self.delay: time.sleep(self.delay)
        n = int(24000 * len(text) / 13.0)
        return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000

def fake_checker(path):                                            # pretends to be Whisper; mishears one name
    idx = int(os.path.basename(path)[1:3])
    return HEARD[idx]
HEARD = {}
def fake_aligner(path, words):
    return [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]

TEXTS = ["In the second century BCE, Zhang Qian rode west.", "He was captured twice, and he returned in 126 BCE.", "Silk became the currency of that ambition."]
def make(tmp=None, tts=None, **kw):
    tmp = tmp or tempfile.mkdtemp()
    proj = store.new_project("History", 1, "Silk Road", TEXTS, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "both"})
    return Engine(proj, tmp, tts or FakeTTS(), kw.get("checker", fake_checker), kw.get("aligner", fake_aligner), kw.get("sync")), tmp
def spoken(i): return {1: "in the second century b c e zhang qian rode west", 2: "he was captured twice and he returned in one twenty six b c e", 3: "silk became the currency of that ambition"}[i]
def reset_heard(): HEARD.update({1: "In the second century BCE, Zhang Qian rode west.", 2: spoken(2).replace("captured", "kidnapped"), 3: "Silk became the currency of that ambition"})
reset_heard()

# 1) full run: files, project.json, calibration, check flags, subtitles, export
e, d = make(); e.start(); e.join()
s = e.snapshot()
assert s["state"] == "done" and s["error"] is None, s
assert all(os.path.exists(os.path.join(d, f)) for f in ("audio/p01.wav", "audio/p02.wav", "audio/p03.wav", "episode.wav", "subtitles.srt", "subtitles.vtt", "project.json"))
assert [p["audio"] for p in s["paragraphs"]] == ["done"] * 3 and [p["check"] for p in s["paragraphs"]] == ["ok", "warn", "ok"], s["paragraphs"]
saved = store.load_project(os.path.join(d, "project.json")); assert saved["paragraphs"][1]["check_result"]["hard"] == [["captured", "kidnapped"]]
assert e.calib.runs == 3 and e.calib.cps and e.calib.iters_per_s, e.calib
srt = open(os.path.join(d, "subtitles.srt"), encoding="utf-8").read(); assert srt.startswith("1\n00:00:") and "Zhang Qian" in srt and "126 BCE" in srt, srt   # display text, not spoken form
assert abs(audio.duration(os.path.join(d, "episode.wav")) - (sum(p["duration"] for p in saved["paragraphs"]) + 2 * 0.6)) < 0.01
# the model got spoken forms, with numbers and eras expanded
assert e.tts.calls[1] == "He was captured twice, and he returned in one twenty-six B C E." and e.tts.calls[0].endswith("west.")
# 2) late binding: Whisper switched off for paragraph 3 while paragraph 1 is still generating -> skipped
tts = FakeTTS(); e, d = make(tts=tts)
def before(n, text):
    if n == 1: e.set_flag(2, "check", False)
tts.before = before; e.start(); e.join(); s = e.snapshot()
assert s["paragraphs"][2]["check"] == "off" and s["paragraphs"][0]["check"] == "ok", s["paragraphs"]
assert any("skipped for paragraph 3" in m["msg"] for m in s["log"])
# 3) whole-script switch off: no subtitles file; audio switched off for paragraph 2: it is skipped, others done
tts = FakeTTS(); e, d = make(tts=tts); e.set_flag(None, "subs", False); e.set_flag(1, "audio", False); e.start(); e.join(); s = e.snapshot()
assert not os.path.exists(os.path.join(d, "subtitles.srt")) and [p["audio"] for p in s["paragraphs"]] == ["done", "off", "done"] and len(tts.calls) == 2
# 4) pause acts at the paragraph boundary, resume continues without redoing finished work
tts = FakeTTS(); e, d = make(tts=tts)
tts.before = lambda n, t: e.request_pause() if n == 1 else None
e.start(); e.join(); assert e.state == "paused" and len(tts.calls) == 1 and e.snapshot()["paragraphs"][0]["audio"] == "done"
tts.before = None; e.start(); e.join(); assert e.state == "done" and len(tts.calls) == 3
# 5) stop after: finishes the current paragraph, then idles
tts = FakeTTS(); e, d = make(tts=tts); tts.before = lambda n, t: e.request_stop("after") if n == 2 else None
e.start(); e.join(); s = e.snapshot(); assert s["state"] == "idle" and [p["audio"] for p in s["paragraphs"]] == ["done", "done", "queued"], s["paragraphs"]
# 6) stop now: the paragraph being generated is discarded, no partial file, finished ones kept
tts = FakeTTS(iters=40, delay=0.002); e, d = make(tts=tts); tts.before = lambda n, t: e.request_stop("now") if n == 2 else None
e.start(); e.join(); s = e.snapshot()
assert s["state"] == "idle" and [p["audio"] for p in s["paragraphs"]] == ["done", "queued", "queued"] and s["paragraphs"][1]["gen"] == 0.0, s["paragraphs"]
assert not os.path.exists(os.path.join(d, "audio", "p02.wav")) and not [f for f in os.listdir(os.path.join(d, "audio")) if f.endswith(".part")]
# 7) resume after a "Colab reset": a new engine over the same folder only generates what is missing
tts1 = FakeTTS(); e, d = make(tts=tts1); tts1.before = lambda n, t: e.request_stop("after") if n == 2 else None; e.start(); e.join()
proj = store.load_project(os.path.join(d, "project.json")); tts2 = FakeTTS()
e2 = Engine(proj, d, tts2, fake_checker, fake_aligner)
assert [p["audio"] for p in e2.snapshot()["paragraphs"]] == ["done", "done", "queued"] and any("Found 2" in m["msg"] for m in e2.snapshot()["log"])
e2.start(); e2.join(); assert e2.state == "done" and len(tts2.calls) == 1
# 8) a half-written audio file from a crash is not trusted
os.makedirs(os.path.join(d, "audio"), exist_ok=True); open(os.path.join(d, "audio", "p01.wav"), "wb").write(b"RIFF....")
proj = store.load_project(os.path.join(d, "project.json")); e3 = Engine(proj, d, FakeTTS(), fake_checker, fake_aligner)
assert e3.snapshot()["paragraphs"][0]["audio"] == "queued"
# 9) a failure halts with a readable message, keeps finished work, and Retry works
tts = FakeTTS(); tts.fail_on = 2; e, d = make(tts=tts); e.start(); e.join(); s = e.snapshot()
assert s["state"] == "halted" and "CUDA out of memory" in s["error"] and [p["audio"] for p in s["paragraphs"]] == ["done", "failed", "queued"], s
tts.fail_on = None; e.start(); e.join(); assert e.state == "done" and all(p["audio"] == "done" for p in e.snapshot()["paragraphs"])
# 10) progress never goes backwards while running; snapshot() is safe from another thread
tts = FakeTTS(iters=30, delay=0.002); e, d = make(tts=tts); seen, errs = [], []
def watcher():
    while e.state in ("idle", "running"):
        try: s = e.snapshot(); seen.append((s["overall"], s["eta_s"]))
        except Exception as ex: errs.append(ex)
        time.sleep(0.003)
e.start(); w = threading.Thread(target=watcher); w.start(); e.join(); w.join()
ov = [a for a, _ in seen]; assert not errs and ov == sorted(ov) and len(ov) > 5 and 0 <= ov[0] <= ov[-1] <= 1.0, (errs, ov[:5], ov[-3:])
# 11) pause markers become real silence between parts
proj = store.new_project("H", 1, "T", ["First part. [pause 2s] Second part."], "v", settings={"steps": 10, "pause": 0.6})
tts = FakeTTS(); e = Engine(proj, tempfile.mkdtemp(), tts, None, None); e.start(); e.join()
dur = e.snapshot()["paragraphs"][0]["duration"]; speech = sum(len(c) / 13.0 for c in tts.calls)
assert len(tts.calls) == 2 and abs(dur - (speech + 2.0)) < 0.05, (dur, speech)
# 12) sync queue integration: everything the engine wrote can be copied out and verified
rem = tempfile.mkdtemp(); loc = tempfile.mkdtemp(); proj = store.new_project("H", 1, "T", TEXTS, "v"); q = store.SyncQueue(loc, rem)
e = Engine(proj, loc, FakeTTS(), fake_checker, fake_aligner, q); e.start(); e.join()
assert q.state == "copying" and e.snapshot()["sync"] == "copying"; q.run_once(); assert q.state == "ok" and os.path.exists(os.path.join(rem, "audio", "p03.wav")) and os.path.exists(os.path.join(rem, "project.json"))
# 13) calibration makes the next estimate tighter than the placeholder rate
c0 = estimate.estimate_audio_seconds(len(TEXTS[0])); c1 = estimate.estimate_audio_seconds(len(TEXTS[0]), e.calib)
assert abs(c1 - len(TEXTS[0]) / 13.0) < 1.0 and e.calib.runs == 3
# 14) sub_shift: positive = subtitles EARLIER (same sign as the preview slider); default is 0; preview + words.json written
def words_with(shift):
    st = {"steps": 10, "pause": 0.6}
    if shift is not None: st["sub_shift"] = shift
    eng = Engine(store.new_project("History", 1, "Silk Road", TEXTS, "narrator", settings=st), tempfile.mkdtemp(), FakeTTS(), fake_checker, fake_aligner)
    eng.start(); eng.join(); return eng, eng.global_words()
e, base = words_with(None)                                   # default
assert os.path.exists(os.path.join(e.dir, "preview.html")); wj = json.load(open(os.path.join(e.dir, "words.json")))
assert len(wj) == len(base) and wj[0]["text"] == base[0][0] and all(a["end"] <= b["start"] + 1e-6 for a, b in zip(wj, wj[1:]))
_, zero = words_with(0.0); _, half = words_with(0.5); _, mid = words_with(0.2)
assert store.DEFAULT_SUB_SHIFT == 0.0
for k in range(3, len(base)):                                # skip the first words, which clamp at 0
    assert abs(zero[k][1] - base[k][1]) < 1e-9, "default must equal shift 0"
    assert abs(base[k][1] - mid[k][1] - 0.2) < 1e-9, "shift 0.2 must start words 0.2 s EARLIER than the default"
    assert abs(base[k][1] - half[k][1] - 0.5) < 1e-9, "shift 0.5 must start words 0.5 s EARLIER than the default"
    assert abs(zero[k][2] - base[k][2]) < 1e-9 and abs(half[k][2] - base[k][2]) < 1e-9, "word ENDS do not move with sub_shift"
assert all(w[1] >= 0 for w in half), "never negative"
print("job engine tests passed (14 scenarios)")

# 15) real-use edits: only what changed is regenerated; redo; calibration survives a restart
tts = FakeTTS(); e, d = make(tts=tts); e.start(); e.join(); n0 = len(tts.calls); assert n0 == 3
e.update_text(1, "He was captured once, and he returned in 126 BCE."); e.start(); e.join()
assert len(tts.calls) == n0 + 1 and "captured once" in tts.calls[-1], "only the edited paragraph regenerates"
assert e.snapshot()["paragraphs"][1]["check"] in ("ok", "warn") and e.snapshot()["paragraphs"][1]["subs"] == "done"
n1 = len(tts.calls); e.p["pronunciations"] = {"Zhang Qian": "Jahng Chyen"}; e.start(); e.join()
assert len(tts.calls) == n1 + 1 and "Jahng Chyen" in tts.calls[-1], "a pronunciation change regenerates only paragraphs containing that name"
n2 = len(tts.calls); e.p["voice_id"] = "other_voice"; e.start(); e.join(); assert len(tts.calls) == n2 + 3, "a different voice regenerates everything"
n3 = len(tts.calls); e.redo(2); e.start(); e.join(); assert len(tts.calls) == n3 + 1, "redo regenerates just that paragraph"
n4 = len(tts.calls); e.redo(0, "subs"); e.start(); e.join(); assert len(tts.calls) == n4 and e.snapshot()["paragraphs"][0]["subs"] == "done", "later-stage redo does not touch audio"
proj = store.load_project(os.path.join(d, "project.json")); assert proj["calibration"]["runs"] >= 3
e2 = Engine(proj, d, FakeTTS(), fake_checker, fake_aligner); assert e2.calib.runs == proj["calibration"]["runs"] and e2.calib.cps
assert all(p["fingerprint"] for p in proj["paragraphs"]) and all(p["gen_settings"]["steps"] == 10 for p in proj["paragraphs"])
print("job engine real-use tests passed (scenario 15)")

# 16) automatic pronunciations: applied, user entries win, only affected paragraphs regenerate
tts = FakeTTS(); e, d = make(tts=tts); e.start(); e.join(); c0 = len(tts.calls)
e.set_auto_pronunciations({"Qian": "{CH Y EH1 N}"}); e.start(); e.join()
assert len(tts.calls) == c0 + 1 and "{CH Y EH1 N}" in tts.calls[-1], "only the paragraph containing the word regenerates"
e.p["pronunciations"] = {"Qian": "Chyen"}; e.start(); e.join()
assert "Chyen" in tts.calls[-1] and "{CH Y EH1 N}" not in tts.calls[-1], "the user's entry overrides the automatic one"
print("job engine automatic-pronunciation test passed (scenario 16)")
