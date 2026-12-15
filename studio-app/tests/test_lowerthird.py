"""Lower third: validated in the scene plan, carried to every shot of a split scene (with the claim tag, which split shots used to lose),
and in a real render it is absent before its time, slides in from the left, sits at the lower left, and is gone after its time."""
import sys, os, subprocess, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image
from studio.spec import validate
from studio.timeline import Seg, _split
from studio.render import render, probe_duration, shot_tags

try: validate("scene_plan", {"scenes": [{"paragraph": 1, "lower_third": {"title": ""}}]})
except Exception as e: assert "title" in str(e)
else: raise AssertionError("empty lower third title accepted")
try: validate("scene_plan", {"scenes": [{"paragraph": 1, "lower_third": {"title": "Rome", "accent": "gold"}}]})
except Exception as e: assert "RRGGBB" in str(e)
else: raise AssertionError("bad accent accepted")

look = validate("channel_look", {})
lt = {"title": "Constantinople", "subtitle": "May 1453", "accent": "#F2C14E", "start_s": 0.6, "duration_s": 4.5, "t0": 0.6, "t1": 5.1}
big = Seg(0, 20, 1, 1, {"source": "aic", "id": "1"}, "push", claim="legend", lower_third=lt)
parts = _split(big, look)
assert len(parts) > 1 and all(p.lower_third == lt and p.claim == "legend" for p in parts), [(p.lower_third, p.claim) for p in parts]
assert shot_tags(parts[0], {})["lt"]["a"] == 0.6 and shot_tags(parts[-1], {})["lt"] is None, "only overlapping shots draw it"

d = tempfile.mkdtemp()
Image.new("RGB", (1600, 900), (90, 140, 200)).save(f"{d}/i.png")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "4", f"{d}/a.wav"], check=True)
lt2 = {**lt, "t0": 1.0, "t1": 3.4}
out = render([Seg(0, 4, 1, 1, {"x": 1}, "none", lower_third=lt2)], f"{d}/a.wav", None, f"{d}/o.mp4",
             validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "burn_captions": False}), {1: f"{d}/i.png"})
assert abs(probe_duration(out) - 4.0) < 0.1
W, H = 854, 480
def frame(t):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", out, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(int)
def dark_extent(f):
    """Rightmost column of the dark bar in the lower-third band (row just above 70% height)."""
    row = f[int(H * 0.70) - 4]
    cols = np.where(row.sum(axis=1) < 150)[0]
    return cols.max() if len(cols) else -1
bg = frame(0.5); mid = frame(1.12); full = frame(2.2); after = frame(3.8)
assert dark_extent(bg) == -1, "bar visible before its time"
assert dark_extent(full) > W * 0.25, f"bar not drawn: {dark_extent(full)}"
assert 0 <= dark_extent(mid) < dark_extent(full) - 20 or dark_extent(mid) == -1, f"no slide in: {dark_extent(mid)} vs {dark_extent(full)}"
assert dark_extent(after) == -1, "bar still visible after its time"
assert abs(full[int(H * 0.2), int(W * 0.5)] - bg[int(H * 0.2), int(W * 0.5)]).max() < 12, "the rest of the frame changed"
print("lower third OK")
