"""Film look (Render > Picture > Film look): none leaves the picture alone; soft and film darken the corners (vignette) and add moving grain, film more than soft;
captions are drawn after the grade, so they are not grained. Real renders of a flat grey picture at 480p."""
import os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from PIL import Image
from studio.spec import validate
from studio.timeline import Seg
from studio import render as R

try: validate("render", {"film_look": "vintage"})
except Exception as e: assert "film_look" in str(e)
else: raise AssertionError("unknown film look accepted")

d = tempfile.mkdtemp()
Image.new("RGB", (1600, 900), (128, 128, 128)).save(f"{d}/g.png")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "2", f"{d}/a.wav"], check=True)
W, H = 854, 480
def make(look):
    out = f"{d}/{look}.mp4"
    R.render([Seg(0, 2, 1, 1, {"x": 1}, "none")], f"{d}/a.wav", None, out,
             validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "burn_captions": False, "film_look": look, "loudness_lufs": None}),
             {1: f"{d}/g.png"}, cache_dir=f"{d}/cache_{look}")
    def fr(t):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", out, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(H, W).astype(float)
    a, b = fr(0.5), fr(0.54)
    centre = a[H // 2 - 40:H // 2 + 40, W // 2 - 40:W // 2 + 40].mean()
    corner = a[:40, :40].mean()
    grain = np.abs(a - b)[H // 3:2 * H // 3, W // 3:2 * W // 3].mean()        # frame-to-frame change in the middle: moving grain
    return centre - corner, grain
res = {k: make(k) for k in ("none", "soft", "film")}
print({k: (round(v[0], 1), round(v[1], 2)) for k, v in res.items()})
(v0, g0), (v1, g1), (v2, g2) = res["none"], res["soft"], res["film"]
assert abs(v0) < 3 and g0 < 0.5, "none must leave a flat picture flat and still"
assert 8 < v1 < 25 and v1 < v2 < 40, "vignette: corners darker but gentle, film darker than soft"
assert g1 > g0 + 0.5 and g2 > g1, "grain moves between frames, film more than soft"
cmd = R.build_final_command("l.txt", "a.wav", "c.ass", "o.mp4", validate("render", {"film_look": "soft"}), 10)
vf = cmd[cmd.index("-vf") + 1]
assert vf.index("vignette") < vf.index("ass") or vf.index("vignette") < vf.index("subtitles"), "the grade runs before the captions"
print("film look OK")
