"""Colours and audio format of the finished file: BT.709 matrix + tags, captions drawn in the right colour, 48 kHz AAC (YouTube's upload page)."""
import sys, os, subprocess, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image
import studio.render as R
from studio import ass as A, annotate, generated
from studio.timeline import Seg
from studio.spec import validate
from studio.subtitles import Word

d = tempfile.mkdtemp()
cols = [(230, 120, 40), (40, 160, 90), (60, 90, 200), (200, 200, 200)]
for i, c in enumerate(cols): Image.new("RGB", (1600, 900), c).save(f"{d}/c{i}.png")
Image.new("RGB", (1600, 900), (90, 90, 90)).save(f"{d}/g.png")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=220:d=10:sample_rate=24000", "-ac", "1", f"{d}/a.wav"], check=True)   # 24 kHz source like the voice model
RS = lambda **k: validate("render", {"resolution": "720p", "x264_preset": "veryfast", "loudness_lufs": None, **k})
def rgb(path, t, x=100, y=100):
    """Decode like a player does for HD video (BT.709) and read a 4x4 patch."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-vf", f"scale=in_color_matrix=bt709:out_color_matrix=rgb:out_range=pc,format=rgb24,crop=4:4:{x}:{y},scale=1:1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).astype(int)
def probe(path, sel, entries): return subprocess.run(["ffprobe", "-v", "error", "-select_streams", sel, "-show_entries", f"stream={entries}", "-of", "default=nw=1", path], capture_output=True, text=True).stdout

# plain stills: round trip within 4 levels, tags present, audio 48 kHz even though the narration is 24 kHz
segs = [Seg(i * 2, (i + 1) * 2, 1, i + 1, {"x": 1}, "none") for i in range(4)]
o = R.render(segs, f"{d}/a.wav", None, f"{d}/o.mp4", RS(burn_captions=False), {i + 1: f"{d}/c{i}.png" for i in range(4)})
for i, c in enumerate(cols):
    got = rgb(o, i * 2 + 1); assert np.abs(got - np.array(c)).max() <= 4, (c, got)
v = probe(o, "v:0", "color_space,color_primaries,color_transfer,color_range"); assert all(t in v for t in ("color_space=bt709", "color_primaries=bt709", "color_transfer=bt709", "color_range=tv")), v
assert "sample_rate=48000" in probe(o, "a:0", "sample_rate"), probe(o, "a:0", "sample_rate")
# captions: a solid box of a known colour comes out within 6 levels (libass alone shifted it by +14/+15)
ws = [Word(w, 0.2 + i * 0.25, 0.2 + i * 0.25 + 0.2) for i, w in enumerate("MMMM MMMM MMMM".split())]
st = validate("subtitle_style", {"size": 140, "box": {"enabled": True, "color": "#C81E1E", "opacity": 1.0, "padding": 60}, "position": "middle", "highlight_mode": "none", "fade_ms": 0})
open(f"{d}/c.ass", "w").write(A.build_ass(ws, st, 1280, 720))
o2 = R.render([Seg(0, 3, 1, 1, {"x": 1}, "none")], f"{d}/a.wav", f"{d}/c.ass", f"{d}/cap.mp4", RS(), {1: f"{d}/g.png"})
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "0.6", "-i", o2, "-frames:v", "1", "-vf", "scale=in_color_matrix=bt709:out_color_matrix=rgb:out_range=pc,format=rgb24", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
f = np.frombuffer(raw, np.uint8).reshape(720, 1280, 3).astype(int); red = (f[..., 0] - f[..., 2] > 100) & (f[..., 0] > 150); ys, xs = np.nonzero(red)
assert len(xs) > 1000 and np.abs(np.median(f[ys, xs], axis=0) - np.array([200, 30, 30])).max() <= 6, np.median(f[ys, xs], axis=0)
assert np.abs(f[50, 50] - 90).max() <= 4                                               # the picture under the captions keeps its colour too
# annotated shot (Python frame renderer) and drawn diagram (text card background) keep exact colours as well
sg = Seg(0, 2, 1, 1, {"x": 1}, "none"); sg.annotations = [dict(kind="highlight", x=.2, y=.2, w=.5, h=.5, color="#2E86C8", anim="fade", at="", start_s=0, duration_s=2, text="", n=1, x2=None, y2=None, t0=0.0, t1=2.0)]
o3 = R.render([sg], f"{d}/a.wav", None, f"{d}/an.mp4", RS(burn_captions=False), {1: f"{d}/g.png"}); assert np.abs(rgb(o3, 1.0, 100, 100) - 90).max() <= 4        # untouched corner of the grey picture
gg = Seg(0, 2, 1, 1, None, "none"); gg.generated = {"kind": "text_card", "title": "X", "text": "", "phase": "all"}
o4 = R.render([gg], f"{d}/a.wav", None, f"{d}/gen.mp4", RS(burn_captions=False), {}); assert np.abs(rgb(o4, 1.0, 10, 10) - np.array(generated.DARK)).max() <= 4, rgb(o4, 1.0, 10, 10)
print("colour + audio format ok")
