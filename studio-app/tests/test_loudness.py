"""Two-pass loudness: render.measure_loudness reads the narration, loudnorm_filter turns the measurement into a linear gain.
Checks the result lands on the target (VERIFIED here on a speech-like test signal) and that silence falls back to one pass."""
import os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from types import SimpleNamespace as N
from studio import render

fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({info})" if info else ""))
    if not ok: fails.append(name)

def integrated(path, af):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", af + "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])

d = tempfile.mkdtemp()
speech = os.path.join(d, "speech.wav")      # syllable-like bursts of band-limited noise with pauses, quiet like raw TTS
import numpy as np, wave
sr = 48000; t = np.arange(20 * sr) / sr
rng = np.random.default_rng(1)
x = np.convolve(rng.standard_normal(t.size), np.hanning(40) / 20, "same")          # soft low-pass
env = np.where((t % 0.5) < 0.3, 1.0, 0.05) * np.where((t % 6) < 5, 1.0, 0.02)
x = 0.05 * x * env / np.abs(x).max()
with wave.open(speech, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x * 32767).astype("<i2").tobytes())
s = N(loudness_lufs=-14.0)
m = render.measure_loudness(speech, s)
check("measures narration", m is not None and m["input_i"] < -20, m and f"input {m['input_i']} LUFS")
two = integrated(speech, render.loudnorm_filter(s, m))
check("two-pass lands on -14 LUFS (±1)", abs(two + 14) <= 1.0, f"{two} LUFS")
check("linear mode used", "linear=true" in render.loudnorm_filter(s, m))
check("off when loudness is None", render.loudnorm_filter(N(loudness_lufs=None), m) == "" and render.measure_loudness(speech, N(loudness_lufs=None)) is None)
silent = os.path.join(d, "silent.wav")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "3", silent], check=True)
check("silence falls back to one pass", render.measure_loudness(silent, s) is None)
check("bad file falls back to one pass", render.measure_loudness(os.path.join(d, "missing.wav"), s) is None)
print("FAILED: " + ", ".join(fails) if fails else "ALL PASS")
sys.exit(1 if fails else 0)
