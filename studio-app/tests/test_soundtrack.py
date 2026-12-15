"""Soundtrack: rights rules, the generated pad loops seamlessly, effects land on real scene changes only, and in a real render the music
dips under the voice (and does NOT when ducking is off: the mutation check), the voice level is unchanged, and an effect is audible at a cut."""
import sys, os, subprocess, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image
from studio.spec import validate
from studio.timeline import Seg
from studio.render import render, probe_duration
from studio import soundtrack as T

ok = 0
def check(cond, msg):
    global ok
    assert cond, msg
    ok += 1

# --- rights rules
def bad(data, word):
    try: validate("render", {"soundtrack": data})
    except Exception as e: check(word in str(e), f"wrong error for {data}: {e}")
    else: raise AssertionError(f"accepted {data}")
bad({"music": "file"}, "music_file")
bad({"music": "file", "music_file": "a.mp3"}, "music_licence")
bad({"music": "file", "music_file": "a.mp3", "music_licence": "CC-BY"}, "music_credit")
bad({"music": "generated", "music_credit": "a\nb"}, "one line")
check(not validate("render", {}).soundtrack.active, "soundtrack must be off by default")
check(validate("render", {"soundtrack": {"sfx_cuts": True}}).soundtrack.active, "sfx alone makes it active")

# --- generated pad: right length, safe peak, seamless loop (the jump at the seam is no bigger than a normal sample-to-sample step)
for mood in T.MOODS:
    x = T.pad_loop(mood, sr=16000)
    check(x.shape == (int(T.MOODS[mood]["sec"] * 16000) * len(T.MOODS[mood]["chords"]), 2), f"{mood} length")
    check(np.abs(x).max() <= 0.71, f"{mood} peak")
    steps = np.abs(np.diff(x, axis=0)).max()
    seam = np.abs(x[0] - x[-1]).max()
    check(seam <= steps * 1.05, f"{mood}: seam jump {seam:.4f} vs largest step {steps:.4f}")
    check(np.sqrt((x ** 2).mean()) > 0.05, f"{mood} is not near-silent")

# --- sound effect placement
st = validate("render", {"soundtrack": {"sfx_cuts": True, "sfx_cards": True, "sfx_min_gap_s": 2}}).soundtrack
segs = [Seg(0, 3, 1, 1, {"x": 1}), Seg(3, 5, 1, 1, {"x": 1}, auto=True),            # same scene re-cropped: no whoosh
        Seg(5, 9, 1, 2, {"x": 1}), Seg(9, 10, 2, 3, generated={"kind": "text_card", "title": "1453"}),
        Seg(10, 10.5, 2, 4, {"x": 1}), Seg(10.5, 14, 2, 5, {"x": 1})]
ev = T.sfx_events(segs, st)
check(ev == [(4.75, "whoosh"), (9.0, "boom")], f"events {ev}")
check(all(b[0] - a[0] >= 1.5 for a, b in zip(ev, ev[1:])), f"gap {ev}")
check((10.25, "whoosh") not in ev, f"two effects 1.5 s apart must be thinned: {ev}")
st0 = validate("render", {"soundtrack": {"sfx_cuts": False, "sfx_cards": False}}).soundtrack
check(T.sfx_events(segs, st0) == [], "effects off -> none")

# --- a real render
d = tempfile.mkdtemp()
def sh(*a): subprocess.run(a, check=True, capture_output=True)
# narration: a 6 kHz tone, on at 0-2 s and 4-6 s (stands in for speech; far above the pad's notes and the measured effect band)
sh("ffmpeg", "-y", "-f", "lavfi", "-i", "sine=f=6000:d=6:sample_rate=48000", "-af", "volume=enable='between(t,2,4)':volume=0", f"{d}/nar.wav")
for i, c in enumerate(((200, 60, 40), (40, 80, 200))):
    Image.new("RGB", (1600, 900), c).save(f"{d}/i{i}.png")
segs = [Seg(0, 3, 1, 1, {"x": 1}, "none"), Seg(3, 6, 1, 2, {"x": 1}, "none")]       # a scene change at 3.0 s, inside the pause
imgs = {1: f"{d}/i0.png", 2: f"{d}/i1.png"}
base = {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "burn_captions": False, "loudness_lufs": None}

def make(name, snd):
    out = render([Seg(s.start, s.end, s.paragraph, s.scene, s.asset, s.motion) for s in segs], f"{d}/nar.wav", None, f"{d}/{name}.mp4",
                 validate("render", {**base, "soundtrack": snd}), imgs)
    check(abs(probe_duration(out) - 6.0) < 0.15, f"{name} duration {probe_duration(out)}")
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", out, "-map", "0:a", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32)

def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / 48000); X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))

def db(x, t0, t1):
    s = x[int(t0 * 48000):int(t1 * 48000)]
    return 20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-12)

pad = {"music": "generated", "mood": "solemn", "fade_in_s": 0, "fade_out_s": 0, "music_db": -14}
ducked, flat, voice_only = make("ducked", pad), make("flat", {**pad, "duck": False}), make("voice", {})
m_d, m_f = band(ducked, 30, 1200), band(flat, 30, 1200)
drop_d = db(m_d, 2.7, 3.8) - db(m_d, 0.5, 1.8)            # music level in the pause minus while "speaking"
drop_f = db(m_f, 2.7, 3.8) - db(m_f, 0.5, 1.8)
check(drop_d >= 6, f"music should dip at least 6 dB under the voice, dipped {drop_d:.1f}")
check(drop_f < 3, f"mutation: with ducking off it must not dip, dipped {drop_f:.1f}")
v_mix, v_only = db(band(ducked, 5500, 6500), 0.5, 1.8), db(band(voice_only, 5500, 6500), 0.5, 1.8)
check(abs(v_mix - v_only) < 1.5, f"voice level changed by the mix: {v_mix:.1f} vs {v_only:.1f} dB")
check(np.abs(ducked).max() <= 0.97, f"limiter: peak {np.abs(ducked).max():.3f}")

fx = make("fx", {"sfx_cuts": True, "sfx_db": -12})
hi_fx, hi_no = band(fx, 1000, 3000), band(voice_only, 1000, 3000)
check(db(hi_fx, 2.8, 3.3) - db(hi_no, 2.8, 3.3) > 15, f"whoosh not heard at the cut: {db(hi_fx, 2.8, 3.3):.1f} vs {db(hi_no, 2.8, 3.3):.1f}")
check(db(hi_fx, 4.2, 5.8) < db(hi_fx, 2.8, 3.3) - 20, f"an effect where there is no cut: {db(hi_fx, 4.2, 5.8):.1f} vs {db(hi_fx, 2.8, 3.3):.1f} dB")

# --- a music file: missing file is a plain error; a present one is looped to the full length
try: render(segs, f"{d}/nar.wav", None, f"{d}/x.mp4", validate("render", {**base, "soundtrack": {"music": "file", "music_file": "nope.wav", "music_licence": "CC0"}}), imgs)
except ValueError as e: check("music file not found" in str(e), str(e))
else: raise AssertionError("missing music file accepted")
sh("ffmpeg", "-y", "-f", "lavfi", "-i", "sine=f=300:d=1.5:sample_rate=48000", f"{d}/loop.wav")
lp = make("loop", {"music": "file", "music_file": "loop.wav", "music_licence": "OWN", "duck": False, "fade_in_s": 0, "fade_out_s": 0})
m1, m2 = db(band(lp, 250, 350), 0.3, 1.2), db(band(lp, 250, 350), 4.5, 5.8)
check(m1 > -60 and abs(m2 - m1) < 2, f"music file must loop past its own 1.5 s length: {m1:.1f} then {m2:.1f} dB")
print(f"music dip {drop_d:.1f} dB (no-duck {drop_f:.1f}); voice {v_mix:.1f} vs {v_only:.1f} dB")
print(f"soundtrack OK ({ok} checks)")
