"""Soundtrack: a music bed under the narration (your own licensed file, or a pad the app writes itself) and small sound effects at scene changes.
Mixed in the final ffmpeg pass: the narration is normalised alone (as before), the music is ducked under it with a sidechain compressor, then
everything is summed and peak-limited. Off by default: music is a taste and rights decision (spec.Soundtrack).

Ideas borrowed (no code copied): sidechain ducking under speech and synthesised SFX from mromidev/claude-animated-shorts (MIT);
-14 LUFS speech-first mixing from sarpstar/cinecode (MIT); "music bed + voice" from harry0703/MoneyPrinterTurbo (MIT).
The generated pad and SFX are synthesised here from sine waves and noise, so they carry no third-party rights (licence GENERATED).
"""
import math
import os
import wave

import numpy as np

SR = 48000

# ---------------------------------------------------------------- generated music: a seamless ambient loop
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def _hz(name, octave):
    return 440.0 * 2 ** ((NOTE[name] - 9) / 12 + (octave - 4))


# Each mood: chords as (root, octave, intervals in semitones), seconds per chord, brightness (0 dark .. 1 bright), pulse (0 = none).
MOODS = {
    "solemn": {"chords": [("A", 2, (0, 7, 12, 15)), ("F", 2, (0, 7, 12, 16)), ("C", 3, (0, 7, 12, 16)), ("E", 2, (0, 7, 12, 15))], "sec": 9.0, "bright": 0.25, "pulse": 0.0},
    "tense": {"chords": [("D", 2, (0, 7, 13, 15)), ("D", 2, (0, 6, 12, 15)), ("A#", 1, (0, 7, 12, 16)), ("A", 1, (0, 7, 13, 16))], "sec": 7.0, "bright": 0.15, "pulse": 0.9},
    "wonder": {"chords": [("C", 3, (0, 7, 14, 16)), ("A", 2, (0, 7, 14, 15)), ("F", 2, (0, 7, 14, 18)), ("G", 2, (0, 7, 14, 17))], "sec": 8.0, "bright": 0.6, "pulse": 0.0},
    "warm": {"chords": [("D", 3, (0, 4, 7, 11)), ("B", 2, (0, 3, 7, 10)), ("G", 2, (0, 4, 7, 11)), ("A", 2, (0, 4, 7, 10))], "sec": 8.0, "bright": 0.45, "pulse": 0.0},
}


def _voice(f, n, sr, rng, bright):
    """One pad note: three slightly detuned sines (chorus) plus a quiet octave, so it is soft but not a pure test tone."""
    t = np.arange(n) / sr
    x = np.zeros(n)
    for cents in (-6, 0, 7):
        fd = f * 2 ** (cents / 1200)
        x += np.sin(2 * math.pi * fd * t + rng.uniform(0, 2 * math.pi))
    x += bright * 0.35 * np.sin(2 * math.pi * 2 * f * t + rng.uniform(0, 2 * math.pi))
    return x / 3.0


def _reverb_circular(x, sr, mix=0.35):
    """Small Schroeder reverb (4 combs + 2 allpasses) run twice over the loop so the tail wraps around and the loop stays seamless."""
    def comb(sig, d, g):
        y = np.zeros_like(sig)
        buf = np.zeros(d)
        for i in range(0, len(sig), d):                         # block form: y[n] = x[n] + g*y[n-d]
            seg = sig[i:i + d]
            out = seg + g * buf[:len(seg)]
            y[i:i + len(seg)] = out
            buf[:len(seg)] = out
        return y

    def allpass(sig, d, g):
        y = np.zeros_like(sig)
        xb, yb = np.zeros(d), np.zeros(d)
        for i in range(0, len(sig), d):                         # y[n] = -g x[n] + x[n-d] + g y[n-d]
            seg = sig[i:i + d]
            k = len(seg)
            out = -g * seg + xb[:k] + g * yb[:k]
            y[i:i + k] = out
            xb[:k], yb[:k] = seg, out
        return y

    two = np.concatenate([x, x])
    wet = sum(comb(two, int(sr * s), g) for s, g in ((0.0297, 0.84), (0.0371, 0.83), (0.0411, 0.82), (0.0437, 0.81))) / 4
    for s, g in ((0.005, 0.7), (0.0017, 0.7)):
        wet = allpass(wet, int(sr * s), g)
    wet = wet[len(x):]                                          # second pass: already contains the tail of the first
    return (1 - mix) * x + mix * wet


def pad_loop(mood="solemn", seed=1, sr=SR):
    """Stereo float array (n, 2): one seamless loop of the mood's chords. Loop it to any length."""
    m = MOODS[mood]
    rng = np.random.default_rng(seed)
    per = int(m["sec"] * sr)
    n = per * len(m["chords"])
    fade = int(min(2.5, m["sec"] / 3) * sr)
    out = np.zeros((n, 2))
    for ci, (root, octv, ivs) in enumerate(m["chords"]):
        f0 = _hz(root, octv)
        length = per + 2 * fade
        env = np.ones(length)
        ramp = 0.5 - 0.5 * np.cos(np.linspace(0, math.pi, fade))
        env[:fade], env[-fade:] = ramp, ramp[::-1]              # raised-cosine crossfade into the neighbours
        for ch in range(2):
            sig = sum(_voice(f0 * 2 ** (iv / 12) * (1 + (ch - 0.5) * 0.0015), length, sr, rng, m["bright"]) for iv in ivs) / len(ivs)
            sig += 0.5 * np.sin(2 * math.pi * f0 / 2 * np.arange(length) / sr)          # sub drone an octave down
            start = ci * per - fade
            idx = (np.arange(length) + start) % n               # wrap: the last chord fades into the first
            np.add.at(out[:, ch], idx, sig * env)
    t = np.arange(n) / sr
    loop_s = n / sr
    out *= (0.85 + 0.15 * np.sin(2 * math.pi * t * round(loop_s / 6) / loop_s))[:, None]    # slow swell, a whole number of cycles per loop
    if m["pulse"]:
        beats = max(1, round(loop_s / 1.1))                     # a soft heartbeat-like pulse for tension
        pulse = np.maximum(0, np.sin(2 * math.pi * beats * t / loop_s)) ** 8
        out *= (1 - 0.35 * m["pulse"] + 0.35 * m["pulse"] * pulse)[:, None]
    for ch in range(2):
        out[:, ch] = _reverb_circular(out[:, ch], sr)
    out -= out.mean(axis=0)
    return out / (np.abs(out).max() + 1e-9) * 0.7               # about -3 dBFS peak


# ---------------------------------------------------------------- sound effects
def _noise(n, rng):
    return rng.standard_normal(n)


def _onepole_lp(x, a):
    """y[n] = (1-a) x[n] + a y[n-1], with a per-sample array (a sweeping filter). Vectorised in chunks is not worth it for <1 s sounds."""
    y = np.empty_like(x)
    prev = 0.0
    for i in range(len(x)):
        prev = (1 - a[i]) * x[i] + a[i] * prev
        y[i] = prev
    return y


def whoosh(dur=0.7, sr=SR, seed=3):
    """Air swish for a scene change: noise through a filter that opens then closes, with a quick rise and a long fall."""
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    t = np.linspace(0, 1, n)
    cutoff = 300 + 5000 * np.sin(math.pi * t) ** 2                # Hz, opens and closes
    a = np.exp(-2 * math.pi * cutoff / sr)
    x = _onepole_lp(_noise(n, rng), a)
    x -= _onepole_lp(x, np.full(n, math.exp(-2 * math.pi * 150 / sr)))   # remove rumble below ~150 Hz
    env = np.where(t < 0.35, (t / 0.35) ** 2, np.exp(-(t - 0.35) * 6))
    x *= env
    return x / (np.abs(x).max() + 1e-9) * 0.8


def boom(dur=1.6, sr=SR):
    """Low cinematic hit for a title card: a sine falling from 90 to 38 Hz with a fast attack and long decay, plus a short noise thump."""
    n = int(dur * sr)
    t = np.arange(n) / sr
    f = 38 + 52 * np.exp(-t * 6)
    ph = 2 * math.pi * np.cumsum(f) / sr
    x = np.sin(ph) * np.exp(-t * 2.2)
    rng = np.random.default_rng(5)
    th = _onepole_lp(_noise(n, rng), np.full(n, math.exp(-2 * math.pi * 400 / sr))) * np.exp(-t * 30)
    x = x + 0.6 * th / (np.abs(th).max() + 1e-9)
    x[: int(0.004 * sr)] *= np.linspace(0, 1, int(0.004 * sr))   # no click
    return x / (np.abs(x).max() + 1e-9) * 0.9


def sfx_events(segs, st):
    """[(time, kind)] from the shot list: 'whoosh' where the scene really changes (not where the app re-crops the same picture),
    'boom' when a text card starts. Never two within min_gap_s; never in the first 0.3 s."""
    ev, last = [], -1e9
    prev_scene = None
    for sg in segs:
        kind = None
        is_card = bool(sg.generated and sg.generated.get("kind") == "text_card")
        if st.sfx_cards and is_card and sg.scene != prev_scene:
            kind = "boom"
        elif st.sfx_cuts and prev_scene is not None and sg.scene != prev_scene and not sg.auto:
            kind = "whoosh"
        prev_scene = sg.scene
        if kind and sg.start >= 0.3 and sg.start - last >= st.sfx_min_gap_s:
            lead = 0.25 if kind == "whoosh" else 0.0           # a whoosh peaks a little after it starts: start it just before the cut
            ev.append((max(0.0, sg.start - lead), kind))
            last = sg.start
    return ev


def write_wav(path, x, sr=SR):
    x = np.asarray(x)
    if x.ndim == 1:
        x = x[:, None]
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return path


def write_sfx_track(path, events, total, sr=SR, chunk_s=10.0):
    """Mono WAV of `total` seconds with each event mixed in, written in chunks so a 30-minute video needs no big array."""
    sounds = {"whoosh": whoosh(sr=sr), "boom": boom(sr=sr)}
    n_total = int(round(total * sr))
    chunk = int(chunk_s * sr)
    placed = [(int(round(t * sr)), sounds[k]) for t, k in events]
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        for c0 in range(0, n_total, chunk):
            c1 = min(n_total, c0 + chunk)
            buf = np.zeros(c1 - c0)
            for s0, snd in placed:
                a, b = max(c0, s0), min(c1, s0 + len(snd))
                if a < b:
                    buf[a - c0:b - c0] += snd[a - s0:b - s0]
            w.writeframes((np.clip(buf, -1, 1) * 32767).astype("<i2").tobytes())
    return path


# ---------------------------------------------------------------- the final mix
def music_source(st, project_dir):
    """Path of the music file to loop, or None. Raises ValueError with a plain reason when a chosen file is missing."""
    if st.music == "none":
        return None
    if st.music == "file":
        p = st.music_file if os.path.isabs(st.music_file) else os.path.join(project_dir, st.music_file)
        if not os.path.isfile(p):
            raise ValueError(f"music file not found: {st.music_file} (put it in the video folder or give the full path)")
        return p
    return None


def prepare(segs, total, st, work, project_dir):
    """Writes what the mix needs into `work`. Returns {"music": path|None, "sfx": path|None}."""
    out = {"music": None, "sfx": None}
    if st.music == "generated":
        out["music"] = write_wav(os.path.join(work, f"pad_{st.mood}.wav"), pad_loop(st.mood, st.seed))
    else:
        out["music"] = music_source(st, project_dir)
    ev = sfx_events(segs, st) if (st.sfx_cuts or st.sfx_cards) else []
    if ev:
        out["sfx"] = write_sfx_track(os.path.join(work, "sfx.wav"), ev, total)
    return out


def preview(st, narration, out_path, project_dir, seconds=20.0, lufs=-14.0, ffmpeg="ffmpeg"):
    """A short listening sample of the CURRENT sound settings: the first `seconds` of the narration (when it exists) with the music, ducking and levels of `st`.
    Without narration the music plays alone. SFX are left out (they need the scene timings). Writes a 48 kHz stereo WAV and returns its path."""
    import subprocess
    work = os.path.dirname(out_path)
    files = {"music": None, "sfx": None}
    if st.music == "generated":
        files["music"] = write_wav(os.path.join(work, f"preview_pad_{st.mood}_{st.seed}.wav"), pad_loop(st.mood, st.seed))
    else:
        files["music"] = music_source(st, project_dir)
    has_voice = bool(narration and os.path.isfile(narration))
    voice = ["-t", f"{seconds:g}", "-i", narration] if has_voice else ["-f", "lavfi", "-t", f"{seconds:g}", "-i", "anullsrc=r=48000:cl=mono"]
    af = f"loudnorm=I={lufs:g}:TP=-1.5:LRA=11" if (has_voice and lufs is not None) else "anull"
    extra, fc = mix_args(st.model_copy(update={"sfx_cuts": False, "sfx_cards": False}), files, seconds, af, 2)
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", "0.1", "-i", "anullsrc", *voice, *extra,
           "-filter_complex", fc, "-map", "[aout]", "-t", f"{seconds:g}", "-ar", "48000", "-ac", "2", out_path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise ValueError("the sound preview could not be made: " + (r.stderr.strip().splitlines() or ["ffmpeg failed"])[-1])
    return out_path


def mix_args(st, files, total, narration_af, first_input):
    """Extra ffmpeg inputs and the -filter_complex that replaces the narration-only '-af'. first_input = index of the first extra input.
    The narration keeps its own loudness normalisation; music and SFX are levelled relative to it and never change its loudness much."""
    inputs, chains, mixes = [], [], ["[nar]"]
    fmt = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
    k = first_input
    has_music = bool(files.get("music"))
    chains.append(f"[1:a]{narration_af},{fmt}" + (",asplit=2[nar][key]" if has_music and st.duck else "[nar]"))
    if has_music:
        inputs += ["-stream_loop", "-1", "-i", files["music"]]
        fade_out = max(0.0, total - st.fade_out_s)
        m = f"[{k}:a]{fmt},volume={st.music_db:g}dB,afade=t=in:d={st.fade_in_s:g},afade=t=out:st={fade_out:.3f}:d={st.fade_out_s:g}"
        if st.duck:
            chains.append(m + "[mus]")
            chains.append(f"[mus][key]sidechaincompress=threshold={st.duck_threshold:g}:ratio={st.duck_ratio:g}:attack=20:release={st.duck_release_ms}:makeup=1[md]")
        else:
            chains.append(m + "[md]")
        mixes.append("[md]")
        k += 1
    if files.get("sfx"):
        inputs += ["-i", files["sfx"]]
        chains.append(f"[{k}:a]{fmt},volume={st.sfx_db:g}dB[sfx]")
        mixes.append("[sfx]")
    chains.append("".join(mixes) + f"amix=inputs={len(mixes)}:duration=first:normalize=0,alimiter=limit=0.95:level=disabled[aout]")
    return inputs, ";".join(chains)
