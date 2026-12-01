"""Edge paths the coverage check showed were never run: em-dash tokens in subtitles, redo of check/subs, MP3 export (real ffmpeg), sync size mismatch."""
import sys, os, tempfile, shutil, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import store, audio, textprep
from studio.jobs import Engine
from studio.align import WordTime
class TTS:
    def __call__(s, text, steps, cfg, seed, on_iter, cancel): n = int(24000 * len(text) / 13); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def al(path, words): return [WordTime(w, 0.2 + 0.3 * i, 0.45 + 0.3 * i, .9) for i, w in enumerate(words)]
checks = []
def checker(path): checks.append(path); return "rome fell in four hundred seventy six"
def mk(texts, **settings):
    st = {"steps": 10, "pause": 0.6}; st.update(settings)
    p = store.new_project("H", 1, "T", texts, "v", settings=st); d = tempfile.mkdtemp()
    return Engine(p, d, TTS(), checker, al), d

# punctuation-only tokens (the spaced em dash we now create) stay attached to the previous word, never get their own time slot or vanish
e, d = mk(["Rome — fell in 476 CE."]); e.start(); e.join()
words = e.p["paragraphs"][0]["words"]; texts = [w[0] for w in words]
assert e.state == "done" and texts[0] == "Rome —" and texts[1] == "fell", texts
assert "—" in json.load(open(os.path.join(d, "words.json")))[0]["text"]
srt = open(os.path.join(d, "subtitles.srt"), encoding="utf-8").read(); assert "Rome —" in srt or "Rome" in srt

# redo(check) re-runs only the Whisper check and subtitles; the audio is not regenerated
e, d = mk(["Rome fell in 476 CE."]); e.start(); e.join(); n_checks = len(checks); a = e.p["paragraphs"][0]["audio_file"]; fp = e.p["paragraphs"][0]["fingerprint"]
e.redo(0, "check"); assert e.snapshot()["paragraphs"][0]["check"] == "queued" and e.p["paragraphs"][0]["words"] is None
e.start(); e.join(); assert len(checks) == n_checks + 1 and e.p["paragraphs"][0]["fingerprint"] == fp and e.state == "done" and e.p["paragraphs"][0]["words"]
e.redo(0, "subs"); assert e.p["paragraphs"][0]["words"] is None; e.start(); e.join(); assert e.p["paragraphs"][0]["words"]

# MP3 export with the real ffmpeg; a missing ffmpeg must not break the run
if shutil.which("ffmpeg"):
    e, d = mk(["One two three four five."], mp3=True); e.start(); e.join()
    assert e.state == "done" and os.path.getsize(os.path.join(d, "episode.mp3")) > 500, os.listdir(d)
    old_path = os.environ["PATH"]; os.environ["PATH"] = ""
    try: e, d = mk(["One two three four five."], mp3=True); e.start(); e.join(); assert e.state == "done" and not os.path.exists(os.path.join(d, "episode.mp3"))
    finally: os.environ["PATH"] = old_path

# sync: a copy that ends with the wrong size is retried, not counted as done
local, remote = tempfile.mkdtemp(), tempfile.mkdtemp(); open(os.path.join(local, "a.txt"), "w").write("hello")
def bad_copy(src, dst): open(dst, "w").write("x")
q = store.SyncQueue(local, remote, copy=bad_copy); q.enqueue("a.txt"); q.run_once()
assert q.pending == ["a.txt"] and q.failed["a.txt"] == 1 and "size mismatch" in q.last_error
q._copy = shutil.copy2; q.run_once(); assert q.state == "ok" and open(os.path.join(remote, "a.txt")).read() == "hello"
# atomic write leaves no temp file behind when the data cannot be serialised
dd = tempfile.mkdtemp()
try: store.atomic_write_json(os.path.join(dd, "x.json"), {"bad": object()}); raise SystemExit("should have failed")
except TypeError: pass
assert os.listdir(dd) == [], os.listdir(dd)
print("edge tests passed")
