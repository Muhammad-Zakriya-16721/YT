"""Narration pace without changing the voice: time-stretch speech so it is slower or faster at the SAME pitch.

Why this exists (repo-review/PACE_AND_TONE.md): VoxCPM2 only takes a tone/pace note like "(slower)" in its reference-only
cloning mode, and on narrator_v2 that mode dropped the median pitch from ~112 Hz (the voice's own profile) to ~72 Hz, so the
voice no longer matched. The transcript mode keeps the voice but reads any note aloud. Pace can be done after generation
instead: ffmpeg's rubberband filter (fallback atempo) changes duration and keeps pitch and timbre. Measured on CPU:
pitch unchanged at 0.85x and 1.15x; plain resampling would shift pitch by about 2.5 semitones and is never used here.

Only small changes sound natural, so pace is limited to MIN_PACE..MAX_PACE. 1.0 returns the samples untouched (no ffmpeg run).
"""
import shutil
import subprocess

import numpy as np

FFMPEG = "ffmpeg"
MIN_PACE, MAX_PACE = 0.8, 1.25        # beyond this, stretch artefacts (smearing, flutter) become audible on speech
_HAS_RB = None


class PaceError(Exception):
    pass


def check_pace(v):
    """A valid pace value or PaceError with a plain message (bools and non-numbers refused)."""
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not MIN_PACE <= float(v) <= MAX_PACE:
        raise PaceError(f"The pace must be a number between {MIN_PACE} and {MAX_PACE} (1.0 = as generated).")
    return float(v)


def has_rubberband():
    """True when this ffmpeg build has the rubberband filter (better on speech than atempo). Checked once."""
    global _HAS_RB
    if _HAS_RB is None:
        try:
            out = subprocess.run([FFMPEG, "-hide_banner", "-filters"], capture_output=True, text=True, timeout=20).stdout
            _HAS_RB = any(line.split()[1:2] == ["rubberband"] for line in out.splitlines() if line.strip())
        except (OSError, subprocess.SubprocessError, IndexError):
            _HAS_RB = False
    return _HAS_RB


def stretch_filter(pace, engine=None):
    """The ffmpeg audio filter for a pace (>1 faster, <1 slower). engine: 'rubberband' | 'atempo' | None = best available."""
    engine = engine or ("rubberband" if has_rubberband() else "atempo")
    if engine == "rubberband":
        return f"rubberband=tempo={pace:.4f}:pitchq=quality:window=standard"
    if engine == "atempo":
        return f"atempo={pace:.4f}"                                  # atempo accepts 0.5..100 in one stage; our range fits
    raise PaceError(f"Unknown stretch engine '{engine}'.")


def stretch(samples, sr, pace, engine=None):
    """Samples played at `pace` (same pitch). pace == 1.0 or an empty clip returns the input unchanged."""
    pace = check_pace(pace)
    x = np.asarray(samples, dtype=np.float32)
    if abs(pace - 1.0) < 1e-6 or x.size == 0:
        return x
    if not shutil.which(FFMPEG):
        raise PaceError("ffmpeg is not installed, so the pace cannot be changed.")
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "pipe:0",
           "-af", stretch_filter(pace, engine), "-f", "f32le", "-ar", str(sr), "-ac", "1", "pipe:1"]
    p = subprocess.run(cmd, input=x.tobytes(), capture_output=True, timeout=600)
    if p.returncode != 0:
        raise PaceError("ffmpeg could not change the pace: " + p.stderr.decode("utf-8", "replace").strip()[-300:])
    y = np.frombuffer(p.stdout, dtype=np.float32).copy()
    if not np.all(np.isfinite(y)):
        raise PaceError("The pace change produced invalid audio.")
    return y
