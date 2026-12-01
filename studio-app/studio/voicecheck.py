"""Does a generated paragraph still sound like the reference voice? Pace and pitch measured with numpy only.

Why: measured on the real model, three similar paragraphs came out at 12.2, 15.9 and 18.1 characters/second (1.5x apart): every
call drifts a little in pace and style even with the same reference clip. These checks catch drift so the engine can retry.
Limits: pace and pitch catch "too fast/slow" and "different pitch/flat" takes. They do not prove the timbre matches.
"""
import numpy as np


def _active_bounds(x, sr, db=-40.0, win=0.025):
    n = max(1, int(sr * win))
    if len(x) < n:
        return 0, len(x)
    peak = np.max(np.abs(x)) + 1e-12
    thr = peak * 10 ** (db / 20)
    rms = np.sqrt(np.convolve(x * x, np.ones(n) / n, mode="same"))
    idx = np.nonzero(rms > thr)[0]
    return (int(idx[0]), int(idx[-1]) + 1) if len(idx) else (0, len(x))


def pitch_track(x, sr, fmin=70.0, fmax=400.0, win=0.04, hop=0.01, voiced=0.3, gate_db=-35.0):
    """Autocorrelation pitch of voiced frames (Hz). Picks the shortest strong lag to avoid octave-down errors."""
    n, h = int(win * sr), int(hop * sr)
    if len(x) < n:
        return np.array([])
    lo, hi = int(sr / fmax), int(sr / fmin)
    nfft = 1 << int(np.ceil(np.log2(2 * n)))
    w = np.hanning(n)
    peak = np.max(np.abs(x)) + 1e-12
    out = []
    for i in range(0, len(x) - n + 1, h):
        fr = x[i:i + n]
        if 20 * np.log10(np.sqrt(np.mean(fr ** 2)) / peak + 1e-12) < gate_db:
            continue
        fr = (fr - fr.mean()) * w
        sp = np.fft.rfft(fr, nfft)
        ac = np.fft.irfft(sp * np.conj(sp))[:hi + 2]
        if ac[0] <= 0:
            continue
        r = ac / ac[0]
        seg = r[lo:hi + 1]
        top = seg.max()
        if top < voiced:
            continue
        peaks = [k for k in range(1, len(seg) - 1) if seg[k] >= seg[k - 1] and seg[k] >= seg[k + 1] and seg[k] >= 0.9 * top]
        k = peaks[0] if peaks else int(np.argmax(seg))
        out.append(sr / (lo + k))
    return np.array(out)


def voice_stats(samples, sr, chars=None):
    x = np.asarray(samples, dtype=np.float64)
    a, b = _active_bounds(x, sr)
    xt = x[a:b]
    dur = len(xt) / sr
    f0 = pitch_track(xt, sr) if len(xt) else np.array([])
    st = {"dur": round(dur, 3), "chars": chars, "cps": (chars / dur) if chars and dur > 0 else None,
          "f0_med": None, "f0_spread": None, "voiced_frames": int(len(f0))}
    if len(f0) >= 10:
        med = float(np.median(f0))
        st["f0_med"], st["f0_spread"] = med, float((np.percentile(f0, 75) - np.percentile(f0, 25)) / med)
    return st


def compare(st, ref, pace_tol=0.15, pitch_tol=0.12, target_cps=None):
    """Flags (list of (kind, message)) where a paragraph differs from the reference voice."""
    flags = []
    want = target_cps or ref.get("cps")
    if st.get("cps") and want:
        r = st["cps"] / want
        if abs(r - 1) > pace_tol:
            flags.append(("pace", f"{(r - 1) * 100:+.0f}% pace vs the reference"))
    if st.get("f0_med") and ref.get("f0_med"):
        r = st["f0_med"] / ref["f0_med"]
        if abs(r - 1) > pitch_tol:
            flags.append(("pitch", f"{(r - 1) * 100:+.0f}% pitch vs the reference"))
    if st.get("f0_spread") is not None and ref.get("f0_spread") and ref["f0_spread"] > 0.03:
        r = st["f0_spread"] / ref["f0_spread"]
        if r < 0.4:
            flags.append(("flat", "much flatter than the reference (robotic?)"))
        elif r > 2.5:
            flags.append(("wild", "pitch varies much more than the reference"))
    return flags
