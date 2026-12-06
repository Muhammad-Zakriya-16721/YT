"""Tiny WAV helpers (numpy + stdlib only): PCM16 mono files, silence, concatenation."""
import os
import wave

import numpy as np


def write_wav(path, samples, sr):
    x = np.asarray(samples, dtype=np.float32)
    if not np.all(np.isfinite(x)):                                   # NaN/inf would become silence or a full-scale click
        raise ValueError("audio contains NaN or infinite samples")
    x = np.clip(x, -1.0, 1.0)
    pcm = (x * 32767.0).astype("<i2").tobytes()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".part"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm)
    os.replace(tmp, path)                      # a reader never sees a half-written file under the final name


def read_wav(path):
    with wave.open(path, "rb") as w:
        sr, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
        data = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float32) / 32767.0
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    return data, sr


def silence(seconds, sr):
    return np.zeros(int(round(max(seconds, 0.0) * sr)), dtype=np.float32)


def duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / w.getframerate()


def resample(x, sr_from, sr_to):
    """High-quality resample when librosa exists (voxcpm installs it); otherwise linear interpolation (fallback only)."""
    if sr_from == sr_to:
        return np.asarray(x, dtype=np.float32)
    try:
        import librosa
        return librosa.resample(np.asarray(x, dtype=np.float32), orig_sr=sr_from, target_sr=sr_to).astype(np.float32)
    except ImportError:
        n = int(round(len(x) * sr_to / sr_from))
        return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


_WAV = {}


def wav_info(path):
    """(ok, duration_s, sample_rate) from the WAV HEADER only (RIFF/fmt/data, size > 0): cheap, cached by file stamp. A zero-byte, truncated-header or garbage file is (False, 0.0, 0)."""
    try:
        st = os.stat(path)
        key = (path, st.st_mtime_ns, st.st_size)
        hit = _WAV.get(path)
        if hit and hit[0] == key:
            return hit[1]
        res = (False, 0.0, 0)
        if st.st_size > 44:
            try:
                with wave.open(path, "rb") as w:
                    sr, n = w.getframerate(), w.getnframes()
                    if sr > 0 and n > 0 and w.getnchannels() >= 1:
                        res = (True, n / sr, sr)
            except (wave.Error, EOFError, OSError):
                pass
        if len(_WAV) > 4000:
            _WAV.clear()
        _WAV[path] = (key, res)
        return res
    except OSError:
        return (False, 0.0, 0)

