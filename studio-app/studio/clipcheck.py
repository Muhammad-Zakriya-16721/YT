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


def peak_db(c):
    return 20 * np.log10(max(c["peak"], 1e-9))


def rows(c, sr=None):
    """The checks as rows for the pages (same rows in the new-voice drawer and on the Voices page). Levels are shown in dB (v3-23): the linear peak 0.68 read as a dB value to a non-expert."""
    gap = c["speech_db"] - c["noise_db"]
    quiet = not (gap < 25 and c["speech_db"] > -60)
    pk = peak_db(c)
    gap_txt = "more than 60 dB quieter than your voice (very clean; maybe gated)" if gap > 60 else f"{gap:.0f} dB quieter than your voice"
    return [{"id": "length", "ok": 5 <= c["duration"] <= 30, "label": f"Length {c['duration']:.0f} s", "note": "5 to 30 s works best"},
            {"id": "clipping", "ok": c["clipped"] <= 0.001, "label": "No clipping" if c["clipped"] <= 0.001 else f"Clipping {c['clipped'] * 100:.2f}% of samples", "note": "keep the level below the limit"},
            {"id": "level", "ok": c["peak"] >= 0.1, "label": "Level good" if c["peak"] >= 0.1 else "Very quiet", "note": f"loudest point {pk:.0f} dB (the limit is 0 dB)"},
            {"id": "noise", "ok": quiet, "label": "Background quiet" if quiet else "Background noise", "note": f"background is {gap_txt}; needs short pauses to measure"}]


# ---------------------------------------------------------------- the words of the sample against its length (v3-23)
# MAIN-decided Q4: these numbers are the review's own defaults. They have NO source (narration is commonly 2 to 3 words per second, UNVERIFIED); the page shows the numbers so the person can judge.
WPS_STOP_LOW, WPS_STOP_HIGH = 0.8, 5.0                # outside: the words cannot belong to this clip, saving is refused
WPS_WARN_LOW, WPS_WARN_HIGH = 1.5, 3.8                # outside: a warning, saving is allowed
SIMILARITY_WARN = 0.60                                # typed words vs what Whisper heard (share of matching words)
MIN_CHECK_S = 3.0                                     # shorter clips are not judged by pace


def count_words(text):
    """Whitespace-separated tokens that contain a letter or a digit (so a lone dash or a [pause] mark is not a word)."""
    import re
    t = re.sub(r"\[\s*pause[^\]]*\]", " ", text or "", flags=re.I)
    return sum(1 for w in t.split() if re.search(r"\w", w))


def _norm_words(text):
    import re
    return re.findall(r"[a-z0-9']+", (text or "").lower())


def similarity(a, b):
    """Share of the longer word list that is matched by the longest common word sequence (0..1)."""
    x, y = _norm_words(a), _norm_words(b)
    if not x or not y:
        return 0.0
    prev = [0] * (len(y) + 1)
    for u in x:
        cur = [0]
        for k, v in enumerate(y):
            cur.append(prev[k] + 1 if u == v else max(prev[k + 1], cur[k]))
        prev = cur
    return prev[-1] / max(len(x), len(y))


def words_check(text, duration, guess=None):
    """{level: 'ok'|'warn'|'stop', msg, words, wps, lo, hi}. 'stop' = Save is refused. `guess` = Whisper's text when there is one."""
    n = count_words(text)
    out = {"level": "ok", "msg": "", "words": n, "wps": None, "stop_range": [WPS_STOP_LOW, WPS_STOP_HIGH], "warn_range": [WPS_WARN_LOW, WPS_WARN_HIGH], "similarity": None}
    if not n:
        return {**out, "level": "stop", "msg": "Type the exact words spoken in the clip."}
    if duration and duration >= MIN_CHECK_S:
        wps = n / duration
        out["wps"] = round(wps, 2)
        lo, hi = WPS_STOP_LOW * duration, WPS_STOP_HIGH * duration
        rng = f"{n} word{'' if n == 1 else 's'} for {duration:.0f} s is {wps:.2f} words a second. A clip of this length has about {WPS_WARN_LOW * duration:.0f} to {WPS_WARN_HIGH * duration:.0f} words."
        if wps < WPS_STOP_LOW or wps > WPS_STOP_HIGH:
            return {**out, "level": "stop", "msg": ("These words are too few for this clip. " if wps < WPS_STOP_LOW else "These words are too many for this clip. ") + rng + f" Saving needs between {lo:.0f} and {hi:.0f} words."}
        if wps < WPS_WARN_LOW or wps > WPS_WARN_HIGH:
            out.update(level="warn", msg=("This text looks short for the clip. Did you type all the words? " if wps < WPS_WARN_LOW else "This text looks long for the clip. ") + rng)
    if guess and guess.strip():
        sim = similarity(text, guess)
        out["similarity"] = round(sim, 2)
        if sim < SIMILARITY_WARN:
            m = f"The words you typed match only {sim * 100:.0f}% of what Whisper heard. Check them."
            out.update(level="warn" if out["level"] == "ok" else out["level"], msg=(out["msg"] + " " + m).strip())
    return out
