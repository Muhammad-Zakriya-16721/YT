import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio.clipcheck import check_clip
sr = 24000; rng = np.random.default_rng(0)
def speechlike(sec, level=0.3, floor=0.0005):
    t = np.arange(int(sec * sr)) / sr
    env = (np.sin(2 * np.pi * 3 * t) > -0.2).astype(float) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t))   # bursts like syllables
    return level * env * np.sin(2 * np.pi * 180 * t) + floor * rng.standard_normal(len(t))
good = check_clip(speechlike(12), sr); assert good["ok"], good
assert any("short" in m for _, m in check_clip(speechlike(2.5), sr)["issues"])
assert any("long" in m for _, m in check_clip(speechlike(40), sr)["issues"])
assert any("clipping" in m for _, m in check_clip(np.clip(speechlike(10, 3.0), -1, 1), sr)["issues"])
assert any("quiet" in m for _, m in check_clip(speechlike(10, 0.02), sr)["issues"])
silent = np.concatenate([speechlike(3), np.zeros(sr * 9)]); assert any("silence" in m for _, m in check_clip(silent, sr)["issues"])
noisy = speechlike(10, 0.3, floor=0.1); assert any("noisy" in m for _, m in check_clip(noisy, sr)["issues"]), check_clip(noisy, sr)
assert any("sample rate" in m for _, m in check_clip(speechlike(10), 8000)["issues"])
assert check_clip(np.zeros(0), sr)["issues"], "empty clip is flagged"
from studio import clipcheck as C
assert (C.WPS_STOP_LOW, C.WPS_STOP_HIGH, C.WPS_WARN_LOW, C.WPS_WARN_HIGH, C.SIMILARITY_WARN) == (0.8, 5.0, 1.5, 3.8, 0.60)
W = lambda n: " ".join(["word"] * n)
assert C.words_check("Hi", 26)["level"] == "stop" and C.words_check(W(21), 26)["level"] == "warn" and C.words_check(W(20), 26)["level"] == "stop"      # 0.8 w/s = 20.8 words
assert C.words_check(W(130), 26)["level"] == "warn" and C.words_check(W(131), 26)["level"] == "stop"
assert C.words_check(W(38), 26)["level"] == "warn" and C.words_check(W(39), 26)["level"] == "ok" and C.words_check(W(98), 26)["level"] == "ok" and C.words_check(W(99), 26)["level"] == "warn"
assert C.words_check("", 26)["level"] == "stop" and C.words_check("Hi", 2.9)["level"] == "ok" and C.words_check("[pause 1] -", 10)["level"] == "stop"
assert C.count_words("Hello, [pause 0.5] world - 3 times") == 4
assert C.similarity("the cat sat on the mat", "the cat sat on the mat") == 1.0 and C.similarity("a b", "") == 0.0
assert C.words_check(W(60), 26, "nothing alike at all")["level"] == "warn" and C.words_check(W(60), 26, W(60))["similarity"] == 1.0
assert C.words_check("Hi", 26, "x")["level"] == "stop"                       # a stop never turns into a warning
r = {x["id"]: x for x in C.rows(check_clip(speechlike(12), sr))}
assert "dB" in r["level"]["note"] and "dB quieter" in r["noise"]["note"] or "very clean" in r["noise"]["note"], r
# v3-25: the default reading text in the New-voice drawer passes the words check (level ok, no warning) for a 13 to 20 s recording
import re
_js = open(os.path.join(os.path.dirname(__file__), "..", "studio", "static", "voice_page.js"), encoding="utf-8").read()
_txt = re.search(r"DR\.text = DR\.text \|\| '([^']*)'", _js).group(1)
for _d in (13, 14, 16, 18, 20):
    _r = C.words_check(_txt, _d)
    assert _r["level"] == "ok", (_d, _r)
assert C.count_words(_txt) < 50, C.count_words(_txt)
print("clipcheck tests passed")
