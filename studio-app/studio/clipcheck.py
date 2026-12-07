"""Quality check for a voice reference clip, before it is saved.
Limits: 5 to 30 s is the range VoxCPM's usage guide calls practical (official docs, read 2026-11-27). Clipping, silence and noise
thresholds are MY defaults, not from a source, and are returned as advice with the measured numbers so you can judge.
"""
import numpy as np


def _frames_db(x, sr, win=0.025, hop=0.010):
    n, h = int(sr * win), int(sr * hop)
    if len(x) < n:
        n = max(1, len(x)); h = n
    idx = np.arange(0, len(x) - n + 1, h)
    rms = np.array([np.sqrt(np.mean(x[i:i + n] ** 2) + 1e-12) for i in idx])
    return 20 * np.log10(rms + 1e-12)


def check_clip(samples, sr):
    x = np.asarray(samples, dtype=np.float64)
    dur = len(x) / sr
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    clipped = float(np.mean(np.abs(x) >= 0.99)) if len(x) else 0.0
    db = _frames_db(x, sr) if len(x) else np.array([-120.0])
    speech_db = float(np.percentile(db, 90))
    noise_db = float(np.percentile(db, 10))
    silent = float(np.mean(db < speech_db - 40))                      # frames 40 dB below the speech level
    issues = []
    if dur < 5:
        issues.append(("warn", f"short: {dur:.1f} s (5 to 30 s works best)"))
    elif dur > 30:
        issues.append(("warn", f"long: {dur:.1f} s (5 to 30 s works best)"))
    if clipped > 0.001:
        issues.append(("warn", f"clipping: {clipped * 100:.2f}% of samples at the limit"))
    if peak < 0.1:
        issues.append(("warn", f"very quiet: peak {20 * np.log10(peak + 1e-9):.0f} dBFS"))
    if silent > 0.4:
        issues.append(("warn", f"mostly silence: {silent * 100:.0f}% of the clip"))
    if speech_db - noise_db < 25 and speech_db > -60:
        issues.append(("warn", f"noisy background: only {speech_db - noise_db:.0f} dB between speech and background"))
    if sr < 16000:
        issues.append(("warn", f"low sample rate: {sr} Hz"))
    return {"duration": round(dur, 2), "peak": round(peak, 3), "clipped": round(clipped, 5), "silent": round(silent, 3),
            "speech_db": round(speech_db, 1), "noise_db": round(noise_db, 1), "issues": issues, "ok": not issues}


def rows(c, sr=None):
    """The checks as rows for the pages (same rows in the new-voice drawer and on the Voices page)."""
    quiet = not (c["speech_db"] - c["noise_db"] < 25 and c["speech_db"] > -60)
    return [{"id": "length", "ok": 5 <= c["duration"] <= 30, "label": f"Length {c['duration']:.0f} s", "note": "5 to 30 s works best"},
            {"id": "clipping", "ok": c["clipped"] <= 0.001, "label": "No clipping" if c["clipped"] <= 0.001 else f"Clipping {c['clipped'] * 100:.2f}% of samples", "note": "keep the level below the limit"},
            {"id": "level", "ok": c["peak"] >= 0.1, "label": "Level good" if c["peak"] >= 0.1 else "Very quiet", "note": f"peak {c['peak']:.2f}"},
            {"id": "noise", "ok": quiet, "label": "Background quiet" if quiet else "Background noise", "note": f"{c['speech_db'] - c['noise_db']:.0f} dB between speech and background"}]
