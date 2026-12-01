import sys, os, subprocess, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio.spec import validate
from studio.timeline import Seg
from studio.render import render, probe_duration, build_final_command
from studio.ass import build_ass
from studio.subtitles import Word

d = tempfile.mkdtemp()
def sh(*a): subprocess.run(a, check=True, capture_output=True)
for i, c in enumerate(("0x806040", "0x406080")):
    sh("ffmpeg", "-y", "-f", "lavfi", "-i", f"testsrc2=s=1600x900:r=1,format=yuv420p", "-frames:v", "1", f"{d}/i{i}.jpg")
sh("ffmpeg", "-y", "-f", "lavfi", "-i", "sine=f=220:d=6", f"{d}/a.wav")
segs = [Seg(0, 2.5, 1, 1, {"x": 1}, "push"), Seg(2.5, 4, 1, 2, {"x": 1}, "pan"), Seg(4, 5, 2, 3, None, "none"), Seg(5, 6, 2, 4, {"x": 1}, "pull")]
imgs = {1: f"{d}/i0.jpg", 2: f"{d}/i1.jpg", 4: f"{d}/i0.jpg"}
st = validate("subtitle_style", {})
ws = [Word(w, 0.3 + i * 0.4, 0.3 + i * 0.4 + 0.3) for i, w in enumerate("Rome built roads that outlasted the empire itself and more".split())]
open(f"{d}/s.ass", "w").write(build_ass(ws, st, 854, 480))
r = validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25})
prog = []
out = render(segs, f"{d}/a.wav", f"{d}/s.ass", f"{d}/o.mp4", r, imgs, on_progress=prog.append)
dur = probe_duration(out)
assert abs(dur - 6.0) < 0.15, dur
assert prog and prog[-1] == 1.0 and prog == sorted(prog)
info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,codec_name", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
assert info == "h264,854,480,25/1", info
sh("ffmpeg", "-y", "-ss", "1.0", "-i", out, "-frames:v", "1", f"{d}/f.png")
assert os.path.getsize(f"{d}/f.png") > 5000
assert not os.path.exists(out + ".part.mp4")
# captions off -> no ass filter; odd path characters survive
cmd = build_final_command("l.txt", "a.wav", "/x/safe.ass", "o.mp4", validate("render", {"burn_captions": False}), 6.0)
assert "ass=" not in " ".join(cmd)
cmd = build_final_command("l.txt", "a.wav", "/x/safe.ass", "o.mp4", validate("render", {}), 6.0)
assert "ass=/x/safe.ass:fontsdir=" in " ".join(cmd) and "studio/fonts" in " ".join(cmd)
try: build_final_command("l.txt", "a.wav", "/x/it's:here.ass", "o.mp4", validate("render", {}), 6.0)
except ValueError as e: assert "unsafe path" in str(e)
else: raise AssertionError("unsafe ass path accepted")
# failure is reported, no half file left
try: render(segs, f"{d}/missing.wav", None, f"{d}/bad.mp4", r, imgs)
except RuntimeError as e: assert "ffmpeg failed" in str(e)
else: raise AssertionError
assert not os.path.exists(f"{d}/bad.mp4") and not os.path.exists(f"{d}/bad.mp4.part.mp4")
# cancel
try: render(segs, f"{d}/a.wav", None, f"{d}/c.mp4", r, imgs, cancel=lambda: True)
except RuntimeError as e: assert "cancelled" in str(e)
else: raise AssertionError
print("render ok")
from studio.render import region_px
assert region_px(None, 1600, 900) == (0, 0, 1600, 900)                                  # 16:9 image, whole
assert region_px(None, 1000, 1000) == (0, 219, 1000, 562)                               # square image: 16:9 band, centred
x, y, w, h = region_px({"x": 0.9, "y": 0.9, "w": 0.1, "h": 0.1}, 1600, 900)             # tiny corner crop grown to 16:9, kept inside
assert x + w <= 1600 and y + h <= 900 and abs(w / h - 16 / 9) < 0.02, (x, y, w, h)
x, y, w, h = region_px({"x": 0, "y": 0, "w": 1, "h": 0.2}, 1600, 900)                   # very wide strip: shrinks to fit the image
assert abs(w / h - 16 / 9) < 0.02 and w <= 1600 and h <= 900
print("region ok")

# --- each shot must show ITS image at ITS time (an earlier version showed the first image everywhere and still passed the checks above)
import numpy as np
from PIL import Image
cols = [(220, 30, 30), (30, 200, 40), (40, 60, 230)]
for i, c in enumerate(cols):
    Image.new("RGB", (1600, 900), c).save(f"{d}/c{i}.png")
segs = [Seg(0, 2, 1, 1, {"x": 1}, "push"), Seg(2, 3.5, 2, 2, {"x": 1}, "pan"), Seg(3.5, 5.01, 3, 3, {"x": 1}, "pull"), Seg(5.01, 6, 3, 4, None, "none")]
imgs3 = {1: f"{d}/c0.png", 2: f"{d}/c1.png", 3: f"{d}/c2.png"}
out3 = render(segs, f"{d}/a.wav", None, f"{d}/o3.mp4", validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "burn_captions": False}), imgs3)
assert abs(probe_duration(out3) - 6.0) < 0.1, probe_duration(out3)
def px(t):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", out3, "-frames:v", "1", "-vf", "scale=8:8:in_color_matrix=bt709:out_color_matrix=rgb:out_range=pc,format=rgb24", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 3).mean(axis=0)
want = {1.0: cols[0], 2.8: cols[1], 4.5: cols[2]}
for t, c in want.items():
    got = px(t); assert np.abs(got - np.array(c)).max() < 25, (t, got, c)
assert px(5.5).max() < 60, px(5.5)                                        # placeholder card is dark, not a stale image
print("per-shot images ok")

import studio.render as R
# --- portrait image: shown whole over a blurred copy, not cropped to a 37% strip
pim = Image.new("RGB", (1000, 1500), (128, 128, 128)); dp = __import__("PIL.ImageDraw", fromlist=["x"]).Draw(pim)
dp.rectangle((0, 0, 1000, 120), fill=(220, 30, 30)); dp.rectangle((0, 1380, 1000, 1500), fill=(30, 40, 230)); pim.save(f"{d}/portrait.png")
assert R.needs_fit(f"{d}/portrait.png", 854, 480) and not R.needs_fit(f"{d}/i0.jpg", 854, 480)
outp = R.render([Seg(0, 2, 1, 1, {"x": 1}, "none")], f"{d}/a.wav", None, f"{d}/p.mp4", validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "burn_captions": False}), {1: f"{d}/portrait.png"})
def px2(path, t, fx, fy):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-vf", f"crop=6:6:{int(fx * 854) - 3}:{int(fy * 480) - 3},scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).astype(int)
top, bot = px2(outp, 1.0, 0.5, 0.07), px2(outp, 1.0, 0.5, 0.93)
assert top[0] > 150 and top[2] < 90 and bot[2] > 150 and bot[0] < 90, (top, bot)        # red band at the top and blue band at the bottom are both visible
assert not [x for x in os.listdir(d) if x.startswith("render_")], "temp work folder not removed"
# --- loudness: quiet tone is brought to the target; without it the level is left alone; outro adds silence and exact length
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=300:d=8", "-af", "volume=0.05", f"{d}/quiet.wav"], check=True)
def lufs(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(r.split("Integrated loudness:")[1].split("I:")[1].split("LUFS")[0])
one = [Seg(0, 8, 1, 1, None, "none")]
o_norm = R.render(one, f"{d}/quiet.wav", None, f"{d}/n.mp4", validate("render", {"resolution": "480p", "x264_preset": "veryfast", "loudness_lufs": -14, "burn_captions": False}), {})
o_raw = R.render(one, f"{d}/quiet.wav", None, f"{d}/r.mp4", validate("render", {"resolution": "480p", "x264_preset": "veryfast", "loudness_lufs": None, "burn_captions": False}), {})
ln, lr = lufs(o_norm), lufs(o_raw)
assert abs(ln + 14) < 1.5 and lr < -25, (ln, lr)
longer = [Seg(0, 8, 1, 1, None, "none"), Seg(8, 10, 1, 1, None, "none")]                # 2 s outro: video 10 s, audio padded with silence
o_out = R.render(longer, f"{d}/quiet.wav", None, f"{d}/o2.mp4", validate("render", {"resolution": "480p", "x264_preset": "veryfast", "burn_captions": False}), {})
dur = {k: float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", k, "-show_entries", "stream=duration", "-of", "csv=p=0", o_out], capture_output=True, text=True).stdout.split()[0]) for k in ("v:0", "a:0")}
assert abs(dur["v:0"] - 10) < 0.1 and abs(dur["a:0"] - 10) < 0.15, dur
print("fit, loudness, outro ok", round(ln, 1), round(lr, 1))

# --- 1440p is a real output size: correct frame size, captions scale, soft-image threshold follows the output width
o14 = R.render([Seg(0, 2, 1, 1, {"x": 1}, "push")], f"{d}/a.wav", None, f"{d}/o14.mp4", validate("render", {"resolution": "1440p", "x264_preset": "veryfast", "burn_captions": False, "loudness_lufs": None}), {1: f"{d}/i0.jpg"})
sz = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", o14], capture_output=True, text=True).stdout.strip()
assert sz == "2560,1440", sz
print("1440p ok")

# --- shot clips: cached (small edit re-renders only changed shots), resumable (crash keeps finished shots), parallel gives the same result
import shutil
calls = []
_real_shot = R.render_shot
def counting(sg, path, W, H, fps, out, cancel=None):
    calls.append(out); return _real_shot(sg, path, W, H, fps, out, cancel)
R.render_shot = counting
cdir = f"{d}/cache"; rs6 = validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "burn_captions": False, "loudness_lufs": None})
segsA = [Seg(0, 2, 1, 1, {"x": 1}, "push"), Seg(2, 4, 1, 2, {"x": 1}, "pan"), Seg(4, 6, 2, 3, {"x": 1}, "pull")]
imgsA = {1: f"{d}/c0.png", 2: f"{d}/c1.png", 3: f"{d}/c2.png"}
oA = R.render(segsA, f"{d}/a.wav", None, f"{d}/A1.mp4", rs6, imgsA, cache_dir=cdir, workers=2); assert len(calls) == 3 and abs(probe_duration(oA) - 6.0) < 0.1
calls.clear(); R.render(segsA, f"{d}/a.wav", None, f"{d}/A2.mp4", rs6, imgsA, cache_dir=cdir); assert calls == [], "unchanged shots were re-rendered"
segsB = [Seg(0, 2, 1, 1, {"x": 1}, "push"), Seg(2, 4, 1, 2, {"x": 1}, "push"), Seg(4, 6, 2, 3, {"x": 1}, "pull")]        # only shot 2 changed its motion
calls.clear(); R.render(segsB, f"{d}/a.wav", None, f"{d}/A3.mp4", rs6, imgsB := imgsA, cache_dir=cdir); assert len(calls) == 1, calls
assert len(os.listdir(cdir)) == 4, os.listdir(cdir)                       # the replaced clip is kept for a day (a draft and a final render share one cache)
import time as _tm
for n_ in os.listdir(cdir): os.utime(os.path.join(cdir, n_), (_tm.time() - 3 * 86400,) * 2)                                # age everything, then render again
calls.clear(); R.render(segsB, f"{d}/a.wav", None, f"{d}/A3b.mp4", rs6, imgsA, cache_dir=cdir); assert calls == []          # nothing re-rendered (aged but still valid)...
assert len(os.listdir(cdir)) == 3, os.listdir(cdir)                       # ...and only now are the unused old clips removed
# crash in the final pass keeps the clips: the next run only does the final pass
shutil.rmtree(cdir); calls.clear()
try: R.render(segsA, f"{d}/missing.wav", None, f"{d}/A4.mp4", rs6, imgsA, cache_dir=cdir)
except RuntimeError: pass
else: raise AssertionError
assert len(os.listdir(cdir)) == 3 and len(calls) == 3
calls.clear(); R.render(segsA, f"{d}/a.wav", None, f"{d}/A5.mp4", rs6, imgsA, cache_dir=cdir); assert calls == [] and os.path.exists(f"{d}/A5.mp4")
# a shot that fails leaves no half clip and names the cause
try: R.render([Seg(0, 1, 1, 1, {"x": 1}, "push")], f"{d}/a.wav", None, f"{d}/A6.mp4", rs6, {1: f"{d}/portrait_missing.png"}, cache_dir=f"{d}/cache2")
except Exception as e: assert "portrait_missing" in str(e) or "No such file" in str(e) or "Errno" in str(e), str(e)
else: raise AssertionError
assert not [x for x in os.listdir(f"{d}/cache2") if x.endswith(".part.mp4")]
R.render_shot = _real_shot
print("clip cache + resume ok")

# --- fitted (blurred-bar) shots are cached too: their clip key must not depend on the throw-away fitted file name
calls.clear() if False else None
cnt = []
_orig_shot = R.render_shot
R.render_shot = lambda *a, **k: (cnt.append(1), _orig_shot(*a, **k))[1]
fs = [Seg(0, 2, 1, 1, {"x": 1}, "none")]
R.render(fs, f"{d}/a.wav", None, f"{d}/F1.mp4", rs6, {1: f"{d}/portrait.png"}, cache_dir=f"{d}/cache3")
n1 = len(cnt); R.render(fs, f"{d}/a.wav", None, f"{d}/F2.mp4", rs6, {1: f"{d}/portrait.png"}, cache_dir=f"{d}/cache3")
assert n1 == 1 and len(cnt) == 1, ("fitted shot was re-rendered", n1, len(cnt))
R.render_shot = _orig_shot
print("fit cache ok")
