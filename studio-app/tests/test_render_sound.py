"""Sound section of the Render page (render_api ops 'sound' and 'sound_preview'): settings saved through the same validation as the Inspector, a music file can only be
switched on once its licence is set, nothing changes while a render runs, and the 20 s preview really contains the narration with the music ducked under it. Real Session."""
import json, os, re, subprocess, sys, tempfile, wave
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import render_api as A
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); return np.zeros(2400, np.float32), 24000
aligner = lambda path, ws: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
act = lambda a: A.act(S, root, a)
ok_n = 0
def ok(c, what):
    global ok_n; assert c, what; ok_n += 1

ok(act({"op": "sound", "music": "generated"})["ok"] is False, "no video open")
S.new_video("History", 1, "V1", ["The walls stood for a thousand years."], "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
st = act({"op": "state"}); json.dumps(st)
ok(st["sound"]["music"] == "none" and st["sound"]["duck"] is True and st["sound"]["file"] == "", f"defaults: {st['sound']}")
ok(act({"op": "sound_preview"})["error"].startswith("Music is off"), "preview needs music")
r = act({"op": "sound", "music": "generated", "mood": "tense", "music_db": -18, "sfx_cuts": True})
ok(r["ok"] and r["sound"]["mood"] == "tense" and r["sound"]["music_db"] == -18 and S.get("render").soundtrack.sfx_cuts, f"saved: {r}")
ok(act({"op": "state"})["sig"] != st["sig"], "state signature changes with the sound settings")
ok(act({"op": "sound", "music_db": -3})["ok"] is False and S.get("render").soundtrack.music_db == -18, "out-of-range level refused, nothing changed")
ok(act({"op": "sound", "mood": "happy"})["ok"] is False, "unknown mood refused")
q = act({"op": "sound", "music": "file"}); ok(q["ok"] is False and "licence" in q["error"], f"file without licence refused: {q}")
ok(act({"op": "sound", "music_file": "x.mp3"})["ok"] is True and S.get("render").soundtrack.music_file == "", "keys outside the page's list are ignored")
S.render_state = {"state": "running"}
ok("running" in act({"op": "sound", "music": "none"})["error"], "locked while a render runs")
S.render_state = {}

# preview without narration: music alone
r = act({"op": "sound_preview"}); ok(r["ok"] and not r["voice"] and os.path.isfile(r["path"]), f"music-only preview: {r}")
def level(p, a, b):
    with wave.open(p) as w:
        sr, n, ch = w.getframerate(), w.getnframes(), w.getnchannels(); x = np.frombuffer(w.readframes(n), "<i2").reshape(-1, ch).mean(axis=1) / 32768
    seg = x[int(a * sr):int(b * sr)]; return 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9), len(x) / sr
lv, dur = level(r["path"], 5, 15); ok(abs(dur - 20) < 0.1 and lv > -45, f"20 s, music audible ({lv:.1f} dB)")

# preview with narration: speech for 0-8 s, silence 8-20 s -> the music is lower while speech plays
sr = 24000; t = np.arange(20 * sr) / sr
voice = np.where(t < 8, 0.25 * np.sin(2 * np.pi * 180 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t)), 0.0)
with wave.open(os.path.join(S.dir, "episode.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((voice * 32767).astype("<i2").tobytes())
r = act({"op": "sound_preview"}); ok(r["ok"] and r["voice"], f"preview with narration: {r}")
def band(p, a, b, lo, hi):           # level of the music band only (above the 180 Hz voice tone), with an FFT
    with wave.open(p) as w:
        fr, n = w.getframerate(), w.getnframes(); x = np.frombuffer(w.readframes(n), "<i2").reshape(-1, 2).mean(axis=1) / 32768
    s = x[int(a * fr):int(b * fr)]; F = np.fft.rfft(s * np.hanning(len(s))); f = np.fft.rfftfreq(len(s), 1 / fr)
    return 10 * np.log10(np.sum(np.abs(F[(f > lo) & (f < hi)]) ** 2) + 1e-12)
during, after = band(r["path"], 2, 7, 300, 4000), band(r["path"], 13, 18, 300, 4000)
ok(after - during > 3, f"music ducked under the voice: {after - during:.1f} dB")
act({"op": "sound", "duck": False}); r2 = act({"op": "sound_preview"})
d2 = band(r2["path"], 13, 18, 300, 4000) - band(r2["path"], 2, 7, 300, 4000)
ok(d2 < (after - during) - 2, f"mutation: with ducking off the dip is smaller ({d2:.1f} dB)")
print(f"render sound OK ({ok_n} checks)")
# film look switch on the same page
ok(act({"op": "film_look", "film_look": "vintage"})["ok"] is False, "unknown film look refused")
r = act({"op": "film_look", "film_look": "soft"}); ok(r["ok"] and S.get("render").film_look == "soft" and act({"op": "state"})["film_look"] == "soft", "film look saved")
print(f"render sound + look OK ({ok_n} checks)")
r = act({"op": "film_look", "transition": "dip_paragraph"}); ok(r["ok"] and r["transition"] == "dip_paragraph" and r["film_look"] == "soft", "scene change saved, film look kept")
ok(act({"op": "film_look", "transition": "wipe"})["ok"] is False and S.get("render").transition == "dip_paragraph", "unknown scene change refused")
print(f"render sound + look + transition OK ({ok_n} checks)")
