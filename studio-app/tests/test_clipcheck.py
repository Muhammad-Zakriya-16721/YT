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
print("clipcheck tests passed")
