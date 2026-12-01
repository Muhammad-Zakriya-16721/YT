"""Regression tests for the render audit (2026-12-02): every case here crashed or produced a wrong video before."""
import sys, os, subprocess, tempfile, shutil, time, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image, ImageDraw
import studio.render as R
from studio.spec import validate
from studio.timeline import Seg, resolve

d = tempfile.mkdtemp()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=220:d=40:sample_rate=48000", "-ac", "1", f"{d}/a.wav"], check=True)
RS = lambda **k: validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "burn_captions": False, "loudness_lufs": None, **k})
def frame(path, t, W, H):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-vf", "scale=in_color_matrix=bt709:out_color_matrix=rgb:out_range=pc,format=rgb24", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(int)
ann = lambda **k: dict(kind="box", x=.2, y=.2, w=.3, h=.3, color="red", anim="fade", at="", start_s=0, duration_s=2, text="", n=1, x2=None, y2=None, t0=0.0, t1=2.0, **k)

# 1) EXIF orientation 6 (phone portrait): plain and annotated shots both render, and the picture is upright (red band along the image TOP ends up at the LEFT after rotation 6)
im = Image.new("RGB", (300, 200), (90, 90, 90)); ImageDraw.Draw(im).rectangle((0, 0, 300, 40), fill=(220, 30, 30)); ex = im.getexif(); ex[0x0112] = 6; im.save(f"{d}/rot.jpg", exif=ex, quality=95)
o = R.render([Seg(0, 1, 1, 1, {"x": 1}, "none")], f"{d}/a.wav", None, f"{d}/rot1.mp4", RS(), {1: f"{d}/rot.jpg"})
f = frame(o, 0.5, 854, 480); mid = f[240, 427]; assert abs(mid - 90).max() < 30, mid                          # picture (grey) is in the middle, shown whole on bars
sg = Seg(0, 1, 1, 1, {"x": 1}, "none"); sg.annotations = [ann()]
o = R.render([sg], f"{d}/a.wav", None, f"{d}/rot2.mp4", RS(), {1: f"{d}/rot.jpg"}); assert os.path.getsize(o) > 1000
# 2) 16-bit grey PNG stays mid-grey (was pure white); transparent PNG shows the dark backdrop (was black)
Image.fromarray(np.full((200, 300), 32768, np.uint16)).save(f"{d}/g16.png")
sg = Seg(0, 1, 1, 1, {"x": 1}, "none"); sg.annotations = [ann()]
o = R.render([sg], f"{d}/a.wav", None, f"{d}/g16.mp4", RS(), {1: f"{d}/g16.png"}); g = frame(o, 0.5, 854, 480)[400, 800]; assert abs(g - 128).max() < 12, g
Image.new("RGBA", (300, 200), (255, 255, 255, 0)).save(f"{d}/tr.png")
o = R.render([Seg(0, 1, 1, 1, {"x": 1}, "none")], f"{d}/a.wav", None, f"{d}/tr.mp4", RS(), {1: f"{d}/tr.png"}); g = frame(o, 0.5, 854, 480)[240, 427]; assert abs(g - np.array([23, 22, 20])).max() < 12, g
# 3) identical shots rendered by several workers no longer collide on one temp file (10 of 10 runs failed before)
for _ in range(3):
    o = R.render([Seg(i * 2, (i + 1) * 2, 1, i + 1, None, "none") for i in range(6)], f"{d}/a.wav", None, f"{d}/col.mp4", RS(), {}, workers=4); assert abs(R.probe_duration(o) - 12) < 0.15
# 4) shots shorter than a frame occupy no frame: later shots start on time (30 tiny shots used to push everything 0.7 s late)
cols = [(220, 30, 30), (30, 200, 40)]
for i, c in enumerate(cols): Image.new("RGB", (1600, 900), c).save(f"{d}/s{i}.png")
segs = [Seg(0, 1.0, 1, 1, {"x": 1}, "none")] + [Seg(1.0 + i * 0.01, 1.0 + (i + 1) * 0.01, 1, 2, {"x": 1}, "none") for i in range(30)] + [Seg(1.3, 3.0, 2, 3, {"x": 1}, "none")]
o = R.render(segs, f"{d}/a.wav", None, f"{d}/tiny.mp4", RS(), {1: f"{d}/s0.png", 2: f"{d}/s0.png", 3: f"{d}/s1.png"})
assert abs(R.probe_duration(o) - 3.0) < 0.1 and frame(o, 1.45, 854, 480)[240, 427][1] > 150 and frame(o, 1.15, 854, 480)[240, 427][0] > 150, "late shots"     # green must start at 1.3 s
# 5) an unusual ASS path (= ' , [ ]) works: the render copies it to a safe name first
odd = f"{d}/we=ird ' name, [x]"; os.makedirs(odd)
from studio import ass as A
from studio.subtitles import Word
open(f"{odd}/c.ass", "w").write(A.build_ass([Word("Hello", 0.2, 0.6), Word("world", 0.7, 1.1)], validate("subtitle_style", {}), 854, 480))
o = R.render([Seg(0, 2, 1, 1, None, "none")], f"{d}/a.wav", f"{odd}/c.ass", f"{d}/odd.mp4", RS(burn_captions=True), {}); assert os.path.getsize(o) > 1000
# 6) make_fit on extreme shapes stays small (a 100x12000 picture needed ~7 GB): run in a subprocess limited to 2.5 GB of address space
code = "import resource,sys; resource.setrlimit(resource.RLIMIT_AS,(2500*2**20,)*2); sys.path.insert(0,%r)\nfrom studio import render as R\nfrom PIL import Image\nImage.new('RGB',(100,12000),(5,60,200)).save(%r)\nR.make_fit(%r,1920,1080,%r)\nprint('fit ok')" % (os.path.join(os.path.dirname(__file__), ".."), f"{d}/tall.png", f"{d}/tall.png", f"{d}/tall_fit.jpg")
r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True); assert "fit ok" in r.stdout, r.stderr[-300:]
# 7) a long portrait scene (auto-split) shows the picture in EVERY shot, not only the blurred bars
Image.new("RGB", (600, 900), (200, 30, 30)).save(f"{d}/port.png")
plan = validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": dict(source="cleveland", id="1", url="https://openaccess-cdn.clevelandart.org/a.jpg", licence="CC0")}]})
segs, _ = resolve(plan, [{"start": 0, "end": 20, "words": [["w", 0, 1]]}], total=20); assert len(segs) > 2
o = R.render(segs, f"{d}/a.wav", None, f"{d}/split.mp4", RS(), {1: f"{d}/port.png"})
for t in (2.0, 9.0, 17.0):
    c = frame(o, t, 854, 480)[240, 427]; assert c[0] > 150 and c[1] < 90, (t, c)
# 8) draft and final share one cache: alternating resolutions does not throw the other's clips away; editing the drawing code does invalidate them
calls = []; _real = R.render_shot
R.render_shot = lambda *a, **k: (calls.append(1), _real(*a, **k))[1]
sg3 = [Seg(0, 2, 1, 1, None, "none")]; cd = f"{d}/cache_alt"
R.render(sg3, f"{d}/a.wav", None, f"{d}/x1.mp4", RS(resolution="480p"), {}, cache_dir=cd); R.render(sg3, f"{d}/a.wav", None, f"{d}/x2.mp4", RS(resolution="720p"), {}, cache_dir=cd)
n = len(calls); R.render(sg3, f"{d}/a.wav", None, f"{d}/x3.mp4", RS(resolution="480p"), {}, cache_dir=cd); assert len(calls) == n == 2, (n, len(calls))
old = R.CODE_SIG; R.CODE_SIG = "changed"; R.render(sg3, f"{d}/a.wav", None, f"{d}/x4.mp4", RS(resolution="480p"), {}, cache_dir=cd); R.CODE_SIG = old
assert len(calls) == 3, "changing the drawing code did not invalidate the clip"
R.render_shot = _real
print("audit render fixes ok")

# --- diagnosability: when the clip encoder cannot start, the error is ffmpeg's message (it was a BrokenPipeError), and nothing is left running
try: R.pipe_frames(f"{d}/no_such_dir/x.mp4", 64, 64, 25, (b"\0" * (64 * 64 * 3) for _ in range(5)), 12)
except RuntimeError as e: assert "clip encoder failed" in str(e), str(e)
else: raise AssertionError
# long text card titles shrink to fit instead of running off the frame
from studio import generated
card = generated.frame({"kind": "text_card", "title": "A very long title that would never fit on one line of a phone screen", "text": "", "phase": "all"}, 1.0, 540, 960)
arr = np.asarray(card).astype(int); lit = np.nonzero((arr.sum(axis=2) > 200).any(axis=0))[0]
assert lit.min() > 0 and lit.max() < 539, (lit.min(), lit.max())
print("audit render extras ok")
