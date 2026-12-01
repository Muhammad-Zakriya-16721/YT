import sys, os, subprocess, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image, ImageDraw
from studio import annotate, render
from studio.spec import validate
from studio.timeline import Seg

d = tempfile.mkdtemp()
# image: mid-grey 1600x900 with a bright WHITE square at fractions (0.55..0.65, 0.40..0.60)
im = Image.new("RGB", (1600, 900), (110, 110, 110)); ImageDraw.Draw(im).rectangle((0.55 * 1600, 0.40 * 900, 0.65 * 1600, 0.60 * 900), fill=(255, 255, 255)); im.save(d + "/i.png")
W, H, FPS = 640, 360, 25
RED = (213, 94, 0)                                                           # palette 'red'
def seg(motion, anns, dur=3.0):
    s = Seg(0, dur, 1, 1, {"x": 1}, motion)
    s.annotations = [dict(a, t0=a.get("t0", 0.0), t1=a.get("t1", dur)) for a in anns]
    return s
def frames(path, ts):
    out = {}
    for t in ts:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        out[t] = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(int)
    return out
def is_red(f): return (f[..., 0] - f[..., 2] > 60) & (f[..., 0] > 150)       # red-dominant: survives h264 chroma subsampling
BOX = dict(kind="box", x=0.53, y=0.37, w=0.14, h=0.26, color="red", anim="draw", duration_s=3.0)
bx = validate("scene_plan", {"scenes": [{"paragraph": 1, "annotations": [BOX]}]}).scenes[0].annotations[0].model_dump()
# 1) the box stays glued to the white square while the camera pushes in and pans: red pixels surround the square at every sampled time
for motion in ("push", "pull", "pan", "none"):
    out = annotate.render_clip(seg(motion, [dict(bx, t0=0.0, t1=3.0)]), d + "/i.png", W, H, FPS, f"{d}/{motion}.mp4")
    F = frames(out, [0.04, 1.5, 2.6])
    assert not is_red(F[0.04]).any() or is_red(F[0.04]).sum() < is_red(F[1.5]).sum() * 0.6, "draw-on should start almost empty"
    for t in (1.5, 2.6):
        f = F[t]; white = (f.min(axis=2) > 230); ys, xs = np.nonzero(white)
        assert len(xs) > 200, (motion, t, "square not visible")
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        r = is_red(f); ry, rx = np.nonzero(r)
        assert len(rx) > 150, (motion, t, "box not drawn")
        # box lines must lie OUTSIDE the white square on all four sides, and close to it (within 40% of its size)
        assert rx.min() < x0 and rx.max() > x1 and ry.min() < y0 and ry.max() > y1, (motion, t, (rx.min(), rx.max(), ry.min(), ry.max()), (x0, x1, y0, y1))
        assert rx.min() > x0 - 0.5 * (x1 - x0) and rx.max() < x1 + 0.5 * (x1 - x0), (motion, t, "box drifted away from the square")
# 2) timing: a cue that starts at 1.0 s is absent before and present after; it fades out before its end
out = annotate.render_clip(seg("none", [dict(bx, t0=1.0, t1=2.0)]), d + "/i.png", W, H, FPS, d + "/t.mp4")
F = frames(out, [0.5, 1.8, 2.5])
assert is_red(F[0.5]).sum() == 0 and is_red(F[1.8]).sum() > 150 and is_red(F[2.5]).sum() == 0
# 3) spotlight darkens the outside and leaves the inside
sp = dict(kind="spotlight", x=0.53, y=0.37, w=0.14, h=0.26, color="white", anim="fade", at="", start_s=0.0, duration_s=3.0, text="", n=1, x2=None, y2=None)
out = annotate.render_clip(seg("none", [dict(sp, t0=0.0, t1=3.0)]), d + "/i.png", W, H, FPS, d + "/sp.mp4")
f = frames(out, [1.5])[1.5]
assert f[20:40, 20:40].mean() < 70 and f[150:210, 380:420].mean() > 200, (f[20:40, 20:40].mean(), f[150:210, 380:420].mean())
# 4) every kind renders without error and draws something visible; label/number/check use text and size
kinds = [dict(kind="ellipse", x=.5, y=.35, w=.2, h=.3), dict(kind="arrow", x=.2, y=.2, x2=.5, y2=.45), dict(kind="highlight", x=.1, y=.7, w=.3, h=.08),
         dict(kind="check", x=.8, y=.2), dict(kind="cross", x=.8, y=.5), dict(kind="number", x=.1, y=.2, n=3), dict(kind="label", x=.5, y=.85, text="Channel slopes gently")]
base = Image.open(d + "/i.png"); ref = np.array(base.resize((W, H))).astype(int)
for kd in kinds:
    a = validate("scene_plan", {"scenes": [{"paragraph": 1, "annotations": [dict(kd, anim="fade")]}]}).scenes[0].annotations[0].model_dump()
    out = annotate.render_clip(seg("none", [dict(a, t0=0.0, t1=3.0)]), d + "/i.png", W, H, FPS, d + "/k.mp4")
    f = frames(out, [1.4])[1.4]
    assert np.abs(f - ref).sum(axis=2).astype(bool).sum() > 300, ("nothing drawn", kd["kind"])
# 5) full pipeline: annotated shot inside a normal render keeps total length and audio sync
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=220:d=6", d + "/a.wav"], check=True)
segs = [Seg(0, 2, 1, 1, {"x": 1}, "push"), seg("pull", [dict(bx, t0=2.5, t1=4.5)], 3.0), Seg(5, 6, 2, 3, {"x": 1}, "none")]
segs[1].start, segs[1].end, segs[1].scene = 2, 5, 2
out = render.render(segs, d + "/a.wav", None, d + "/o.mp4", validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "burn_captions": False}), {1: d + "/i.png", 2: d + "/i.png", 3: d + "/i.png"})
assert abs(render.probe_duration(out) - 6.0) < 0.12, render.probe_duration(out)
assert not [x for x in os.listdir(d) if x.startswith("annot_")], "temp clips not cleaned"
print("annotate ok")

# --- 1440p: annotated and generated clips come out at the right size (time per second of video printed, not asserted)
import time as _t
from studio import generated
t0 = _t.time(); out = annotate.render_clip(seg("push", [dict(bx, t0=0.0, t1=1.0)], 1.0), d + "/i.png", 2560, 1440, 10, d + "/hd.mp4"); ta = _t.time() - t0
sz = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,nb_frames", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
assert sz.startswith("2560,1440"), sz
g = Seg(0, 1, 1, 1, None, "none"); g.generated = {"kind": "slope", "title": "", "text": "", "phase": "all"}
t0 = _t.time(); out = generated.render_clip(g, 2560, 1440, 10, d + "/hg.mp4"); tg = _t.time() - t0
assert subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip() == "2560,1440"
print(f"1440p clips ok (10 frames: annotated {ta:.1f}s, generated {tg:.1f}s)")
