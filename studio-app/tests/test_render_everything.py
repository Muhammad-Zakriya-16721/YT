"""One render with every new layer at once: burned captions + generated music + effects + a lower third + a text card + a split scene.
Catches clashes the single-feature tests cannot (e.g. -vf captions next to the audio -filter_complex). 40 s at 480p."""
import sys, os, subprocess, tempfile, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image
from studio.spec import validate
from studio.timeline import Seg, _split
from studio.render import render, probe_duration
from studio.ass import build_ass
from studio.subtitles import Word

d = tempfile.mkdtemp()
for i, c in enumerate(((150, 90, 60), (60, 110, 160), (90, 140, 80))):
    Image.new("RGB", (1600, 900), c).save(f"{d}/i{i}.png")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=5000:d=40:sample_rate=48000", f"{d}/nar.wav"], check=True)
look = validate("channel_look", {})
lt = {"title": "Rome", "subtitle": "AD 117", "accent": "#F2C14E", "start_s": 0.6, "duration_s": 4, "t0": 0.6, "t1": 4.6}
segs = _split(Seg(0, 18, 1, 1, {"x": 1}, "push", claim="legend", lower_third=lt), look)
segs += [Seg(18, 22, 2, 2, generated={"kind": "text_card", "title": "Part two", "text": "The fall"}),
         Seg(22, 31, 2, 3, {"x": 1}, "pan"), Seg(31, 40, 3, 4, {"x": 1}, "pull")]
imgs = {1: f"{d}/i0.png", 3: f"{d}/i1.png", 4: f"{d}/i2.png"}
words = [Word(w, 0.4 + i * 0.5, 0.4 + i * 0.5 + 0.4) for i, w in enumerate(("Rome built roads that outlasted the empire " * 9).split())]
open(f"{d}/s.ass", "w").write(build_ass(words, validate("subtitle_style", {}), 854, 480))
rs = validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "outro_s": 0,
                         "soundtrack": {"music": "generated", "mood": "tense", "sfx_cuts": True, "sfx_cards": True}})
prog = []
out = render(segs, f"{d}/nar.wav", f"{d}/s.ass", f"{d}/o.mp4", rs, imgs, on_progress=prog.append)
assert abs(probe_duration(out) - 40) < 0.2, probe_duration(out)
streams = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", out], capture_output=True, text=True).stdout)["streams"]
kinds = sorted(s["codec_type"] for s in streams); assert kinds == ["audio", "video"], kinds
a = [s for s in streams if s["codec_type"] == "audio"][0]; assert a["channels"] == 2 and a["sample_rate"] == "48000", a
assert prog[-1] == 1.0
def frame(t):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", out, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(480, 854, 3).astype(int)
f = frame(2.5)
assert (f[400:470].max(axis=2) > 230).sum() > 200, "captions not burned in"                      # white caption text near the bottom
assert (f[int(480 * 0.70) - 4].sum(axis=1) < 150).sum() > 40, "lower third missing"
ff = frame(16.0); assert (ff[10:40, 650:850].sum(axis=2) < 150).sum() > 50, "claim tag missing on a split shot"
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", out, "-ac", "1", "-f", "f32le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, np.float32); assert np.abs(x).max() <= 0.97 and np.sqrt((x ** 2).mean()) > 0.01
print("render everything OK")
