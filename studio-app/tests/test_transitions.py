"""Scene change (Render > Picture > Scene change): cut (default, unchanged), dip_paragraph and dip_scene. A dip fades the old shot to black and the new one in, inside
their own time, so the video length and the narration sync do not move. The app's own re-crops stay cuts; shots too short for the fade keep a cut. Real renders."""
import os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from PIL import Image
from studio.spec import validate
from studio.timeline import Seg
from studio import render as R

def segs():
    return [Seg(0, 3, 1, 1, {"x": 1}, "none"), Seg(3, 6, 1, 2, {"x": 2}, "none"), Seg(6, 9, 1, 2, {"x": 2}, "none", auto=True), Seg(9, 12, 2, 3, {"x": 3}, "none"), Seg(12, 12.3, 3, 4, {"x": 4}, "none")]
st = lambda **k: validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "burn_captions": False, "loudness_lufs": None, **k})
dips = lambda mode: [s.dip for s in R.mark_dips(segs(), st(transition=mode, dip_s=0.6), 25)]
assert dips("cut") == [None] * 5
assert dips("dip_paragraph") == [None, None, (0.0, 0.3), (0.3, 0.0), None], dips("dip_paragraph")         # the 0.3 s last shot is too short: cut there
assert dips("dip_scene") == [(0.0, 0.3), (0.3, 0.0), (0.0, 0.3), (0.3, 0.0), None], dips("dip_scene")    # scene 2 -> its auto re-crop stays a cut
assert "dip" not in R.shot_tags(segs()[0], {}), "no dip key unless set: older cached clips keep their names"

d = tempfile.mkdtemp()
cols = {1: (200, 40, 40), 2: (40, 200, 40), 3: (40, 40, 200)}
for k, c in cols.items():
    Image.new("RGB", (1600, 900), c).save(f"{d}/{k}.png")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "6", f"{d}/a.wav"], check=True)
W, H = 854, 480
def run(mode):
    out = f"{d}/{mode}.mp4"
    R.render([Seg(0, 3, 1, 1, {"x": 1}, "none"), Seg(3, 6, 2, 3, {"x": 3}, "none")], f"{d}/a.wav", None, out, st(transition=mode, dip_s=0.6),
             {1: f"{d}/1.png", 3: f"{d}/3.png"}, cache_dir=f"{d}/cache")      # one shared cache: a cut clip and a dipped clip must not collide
    def lum(t):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", out, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(float).mean()
    return R.probe_duration(out), [round(lum(t), 1) for t in (1.5, 2.96, 3.02, 4.5)]
dc, lc = run("cut"); dd, ld = run("dip_paragraph")
print("cut", dc, lc, "dip", dd, ld)
assert abs(dc - 6) < 0.05 and abs(dd - 6) < 0.05, "length unchanged"
assert min(lc) > 60, "cut: no dark frames"
assert ld[1] < 15 and ld[2] < 15 and ld[0] > 60 and ld[3] > 60, "dip: dark at the paragraph change only"
print("transitions OK")
