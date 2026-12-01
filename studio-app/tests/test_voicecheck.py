import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio.voicecheck import *
sr = 24000; rng = np.random.default_rng(0)
def voice(sec, f0=120.0, vib=0.08, gaps=True, level=0.3):
    t = np.arange(int(sec * sr)) / sr
    ph = 2 * np.pi * np.cumsum(f0 * (1 + vib * np.sin(2 * np.pi * 1.7 * t))) / sr          # wandering pitch like speech
    x = sum(np.sin(k * ph) / k for k in (1, 2, 3, 4))
    env = (np.sin(2 * np.pi * 3 * t) > -0.3).astype(float) if gaps else 1.0
    return level * x * env / 2 + 0.0005 * rng.standard_normal(len(t))
# pitch tracking is accurate and does not jump an octave
for f in (100.0, 120.0, 180.0, 220.0):
    p = pitch_track(voice(3, f0=f, vib=0.0), sr); assert len(p) > 50 and abs(np.median(p) - f) / f < 0.03, (f, np.median(p))
# stats: pace from characters and trimmed duration; leading/trailing silence is ignored
x = np.concatenate([np.zeros(sr), voice(6), np.zeros(sr * 2)])
st = voice_stats(x, sr, chars=78); assert abs(st["dur"] - 6.0) < 0.35 and abs(st["cps"] - 13.0) < 1.0 and abs(st["f0_med"] - 120) < 8, st
ref = voice_stats(voice(8), sr, chars=104)
# same voice at the same pace: no flags
assert compare(voice_stats(voice(6.1), sr, chars=79), ref) == []
# too fast, too slow, different pitch, flat/robotic: each is flagged with the right kind
kinds = lambda s: [k for k, _ in compare(s, ref)]
assert "pace" in kinds(voice_stats(voice(4), sr, chars=104)) and "pace" in kinds(voice_stats(voice(12), sr, chars=104))
assert "pitch" in kinds(voice_stats(voice(8, f0=160), sr, chars=104))
assert "flat" in kinds(voice_stats(voice(8, vib=0.0), sr, chars=104)), voice_stats(voice(8, vib=0.0), sr, chars=104)
# an explicit target pace overrides the reference pace
assert compare(voice_stats(voice(8), sr, chars=104), ref, target_cps=20.0) and not compare(voice_stats(voice(8), sr, chars=104), ref, target_cps=13.0)
assert voice_stats(np.zeros(sr), sr)["f0_med"] is None
print("voicecheck tests passed")
