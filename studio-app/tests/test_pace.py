"""studio/pace.py: slower/faster narration at the same pitch. A synthetic 'voice' (110 Hz harmonics in syllable-like bursts) is stretched
with both engines; duration must follow the pace and pitch must stay put. 1.0 is a no-op, bad values are refused. Needs ffmpeg."""
import os, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import pace as P

ok_n = 0
def ok(c, what):
    global ok_n; assert c, what; ok_n += 1

if not shutil.which("ffmpeg"):
    print("SKIP test_pace: ffmpeg missing"); sys.exit(0)

sr, f0 = 24000, 110.0
t = np.arange(int(sr * 4.0)) / sr
voice = sum(np.sin(2 * np.pi * f0 * k * t) / k for k in range(1, 9))
env = (np.sin(2 * np.pi * 2.5 * t) > -0.3).astype(np.float32)          # bursts with short gaps, like syllables
x = (0.2 * voice * env).astype(np.float32)

def pitch(y):
    """Median f0 by autocorrelation over 60 ms windows where there is sound."""
    n, out = int(0.06 * sr), []
    for s in range(0, len(y) - n, n):
        w = y[s:s + n]
        if np.sqrt(np.mean(w ** 2)) < 0.03:
            continue
        w = w - w.mean()
        ac = np.correlate(w, w, "full")[n - 1:]
        lo, hi = int(sr / 400), int(sr / 60)
        out.append(sr / (lo + int(np.argmax(ac[lo:hi]))))
    return float(np.median(out))

base = pitch(x)
ok(abs(base - f0) < 3, f"reference pitch {base}")
ok(P.stretch(x, sr, 1.0) is not None and np.array_equal(P.stretch(x, sr, 1.0), x), "1.0 leaves samples untouched")
ok(P.stretch(np.zeros(0, np.float32), sr, 0.9).size == 0, "empty clip stays empty")
engines = ["atempo"] + (["rubberband"] if P.has_rubberband() else [])
for eng in engines:
    for pc in (0.85, 1.15):
        y = P.stretch(x, sr, pc, engine=eng)
        want = len(x) / pc
        ok(abs(len(y) - want) / want < 0.03, f"{eng} {pc}: length {len(y)} vs {want:.0f}")
        ok(abs(pitch(y) - base) < 3, f"{eng} {pc}: pitch {pitch(y):.1f} vs {base:.1f}")
        ok(np.all(np.isfinite(y)) and np.max(np.abs(y)) < 1.0, f"{eng} {pc}: finite, no clipping")
for bad in (0.5, 1.5, True, "1.1", None):
    try:
        P.stretch(x, sr, bad); ok(False, f"{bad!r} accepted")
    except P.PaceError:
        ok(True, "refused")
ok("rubberband=tempo=0.9000" in P.stretch_filter(0.9, "rubberband") and P.stretch_filter(1.1, "atempo") == "atempo=1.1000", "filters")
print(f"test_pace OK ({ok_n} checks, engines: {', '.join(engines)})")
