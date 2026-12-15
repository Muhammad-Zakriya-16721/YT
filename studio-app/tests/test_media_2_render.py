"""M2 renderer: a 3-shot video with a picture, a GIF and a clip (and portrait / short / tagged variants) at 480p; checked with ffprobe: frame counts, size, colour tags, audio; labels and claim tags
are burned in; held frames really hold; the clip cache reacts to media changes; a missing file stops the render with a message."""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import media_fixtures as F
from studio import media as M, render, spec
from studio.timeline import Seg

def probe_v(path, count=True):
    r = subprocess.run(["ffprobe", "-v", "error", *(["-count_frames"] if count else []), "-select_streams", "v:0", "-show_entries", "stream=width,height,pix_fmt,color_space,color_range,color_transfer,color_primaries,r_frame_rate,nb_read_frames,codec_name", "-of", "json", path], capture_output=True, text=True)
    return json.loads(r.stdout)["streams"][0]
def frame(path, t):
    out = path + f".{t}.png"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", path, "-frames:v", "1", out], check=True); im = np.asarray(Image.open(out).convert("RGB")).astype(int); os.remove(out); return im
def entry(reg, mid):
    e = reg.items()[[x["id"] for x in reg.items()].index(mid)]
    return {"path": os.path.join(reg.dir, e["file"]), "kind": e["kind"], "probe": e["probe"], "label": e.get("label") or "", "sha8": e["sha8"], "ai": True}

vd, src = tempfile.mkdtemp(), tempfile.mkdtemp(); reg = M.Registry(vd)
png = reg.import_file(F.png(src, s="1280x720"), origin="own", ai_class="none")                       # picture
gf = reg.import_file(F.gif(src, s="160x90", r=10, t=1), origin="ai_flow", ai_class="stylised")        # 1 s GIF (loops by default)
clip = reg.import_file(F.mp4(src, "clip.mp4", s="320x180", r=25, t=4), origin="ai_flow", ai_class="photoreal", label="AI-generated video")   # 4 s clip with a label
short = reg.import_file(F.mp4(src, "short.mp4", s="320x180", r=25, t=1), origin="own", ai_class="none")   # 1 s: holds in a 2 s shot
port = reg.import_file(F.rotated(src), origin="own", ai_class="none")                                 # portrait via display matrix
media = {e["id"]: entry(reg, e["id"]) for e in (png, gf, clip, short, port)}
FPS, W, H = 30, 854, 480
rs = spec.validate("render", {"resolution": "480p", "x264_preset": "veryfast", "crf": 28})
audio = os.path.join(src, "a.wav"); F.ff("-f", "lavfi", "-i", "sine=f=220:d=12", audio)
def seg(a, b, n, mid, **kw): return Seg(a, b, 1, n, None, "none", media={"id": mid, "in_s": kw.pop("in_s", 0.0), "mode": kw.pop("mode", None), "fit": kw.pop("fit", "auto")}, **kw)
def run(segs, cache, med=media, name="out.mp4"):
    out = os.path.join(src, name); render.render(segs, audio, None, out, rs, {}, cache_dir=cache, media=med); return out

# ---- the brief's test: 3 shots (picture, GIF, clip) -> exact frames, 854x480, bt709 tv yuv420p, narration audio kept, source audio dropped
cache = os.path.join(src, "cache"); os.makedirs(cache)
out = run([seg(0, 2, 1, png["id"]), seg(2, 4, 2, gf["id"]), seg(4, 6, 3, clip["id"], in_s=0.5)], cache)
v = probe_v(out); assert (v["width"], v["height"], v["pix_fmt"], v["color_space"], v["color_range"], v["color_primaries"], v["color_transfer"], v["r_frame_rate"]) == (W, H, "yuv420p", "bt709", "tv", "bt709", "bt709", "30/1"), v
assert int(v["nb_read_frames"]) == 6 * FPS, v
streams = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.split(); assert streams == ["video", "audio"], streams
clips = sorted(os.listdir(cache)); assert len(clips) == 3
for c in clips:                                                                                  # every shot clip: exactly 2 s of frames, same colour tags, no audio
    cv = probe_v(os.path.join(cache, c)); assert int(cv["nb_read_frames"]) == 60 and (cv["width"], cv["height"], cv["color_space"], cv["color_range"]) == (W, H, "bt709", "tv"), cv
    assert "audio" not in subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", os.path.join(cache, c)], capture_output=True, text=True).stdout
# ---- the same inputs reuse the cached clips; a changed in-point / label / claim / fit makes a new clip
before = set(os.listdir(cache)); run([seg(0, 2, 1, png["id"]), seg(2, 4, 2, gf["id"]), seg(4, 6, 3, clip["id"], in_s=0.5)], cache); assert set(os.listdir(cache)) == before, "unchanged shots must not re-render"
run([seg(4, 6, 3, clip["id"], in_s=1.0)], cache, name="b.mp4"); assert len(set(os.listdir(cache)) - before) == 1
m2 = {**media, clip["id"]: {**media[clip["id"]], "label": "Dramatisation"}}; n0 = len(os.listdir(cache)); run([seg(4, 6, 3, clip["id"], in_s=0.5)], cache, m2, "c.mp4"); assert len(os.listdir(cache)) == n0 + 1, "a new label is a new clip"
n0 = len(os.listdir(cache)); run([seg(4, 6, 3, clip["id"], in_s=0.5, claim="legend")], cache, name="d.mp4"); assert len(os.listdir(cache)) == n0 + 1, "a claim tag is a new clip"
n0 = len(os.listdir(cache)); run([seg(4, 6, 3, clip["id"], in_s=0.5, fit="fit")], cache, name="e.mp4"); assert len(os.listdir(cache)) == n0 + 1, "fit vs fill is a new clip"
m3 = {**media, png["id"]: {**media[png["id"]], "sha8": "deadbeef"}}; n0 = len(os.listdir(cache)); run([seg(0, 2, 1, png["id"])], cache, m3, "f.mp4"); assert len(os.listdir(cache)) == n0 + 1, "different file content is a new clip"

# ---- tags: the AI label is burned into the top-left corner, the claim tag into the top-right; the rest of the picture is unchanged
c2 = os.path.join(src, "cache2"); os.makedirs(c2)
nolabel, withlabel = media, {**media, png["id"]: {**media[png["id"]], "label": "AI illustration"}}                  # (a still picture: static content, so frames can be compared)
base = frame(run([seg(0, 2, 1, png["id"])], c2, nolabel, "u.mp4"), 1.0)                                             # no tags at all
lab = frame(run([seg(0, 2, 1, png["id"])], c2, withlabel, "l.mp4"), 1.0)                                            # AI label only
clm = frame(run([seg(0, 2, 1, png["id"], claim="disputed")], c2, nolabel, "c.mp4"), 1.0)                            # claim tag only
d = lambda x, y, box: np.abs(x - y)[box].mean()
TL, TR, BOT = (slice(0, 70), slice(0, 300)), (slice(0, 70), slice(W - 300, W)), (slice(H // 2, H), slice(None))
assert d(lab, base, TL) > 6 and d(lab, base, TR) < 2.5 and d(lab, base, BOT) < 2.5, ("AI label top-left", d(lab, base, TL), d(lab, base, TR), d(lab, base, BOT))
assert d(clm, base, TR) > 6 and d(clm, base, TL) < 2.5 and d(clm, base, BOT) < 2.5, ("claim tag top-right", d(clm, base, TR), d(clm, base, TL), d(clm, base, BOT))
# tag PNG: transparent except the two boxes
png_path = render.tag_png({"tl": "AI illustration", "tr": "Legend"}, W, H, os.path.join(src, "tag.png")); a = np.asarray(Image.open(png_path))[:, :, 3]
assert a[H // 2, W // 2] == 0 and a[:60, :260].max() > 150 and a[:60, -260:].max() > 150 and a[-60:, :].max() == 0
assert render.shot_tags(seg(0, 1, 1, clip["id"], claim="documented"), media) == {"tl": "AI-generated video", "tr": None, "lt": None}              # 'documented' draws no tag

# ---- hold: a 1 s clip in a 2 s shot freezes (frames after the clip ends are identical); a long clip does not
cv = os.path.join(src, "cache3"); os.makedirs(cv)
o = run([seg(0, 2, 1, short["id"])], cv, name="h.mp4"); f1, f2 = frame(o, 1.4), frame(o, 1.9); assert np.abs(f1 - f2).mean() < 1.0, "held last frame"
o = run([seg(0, 2, 1, clip["id"])], cv, {**media, clip["id"]: {**media[clip["id"]], "label": ""}}, "m.mp4"); assert np.abs(frame(o, 0.4) - frame(o, 1.9)).mean() > 3, "a long clip keeps moving"
# ---- GIF loops to fill the shot (1 s GIF, 2 s shot): frame count exact
o = run([seg(0, 2, 1, gf["id"])], cv, name="g.mp4"); assert int(probe_v(o)["nb_read_frames"]) == 60
# ---- portrait clip under 16:9 -> fit (centred over a blurred copy); size exact; an explicit fill also works
o = run([seg(0, 2, 1, port["id"])], cv, name="pt.mp4"); fr = frame(o, 1.0); assert fr.shape[:2] == (H, W)
assert np.abs(fr[:, :40] - fr[:, 60:100]).mean() < 80                                                      # bars are the blurred copy (smooth), the picture is in the middle
o = run([seg(0, 2, 1, port["id"], fit="fill")], cv, name="pf.mp4"); assert probe_v(o)["height"] == H
# ---- HDR clip is tone-mapped to bt709; alpha WebM is flattened
hd = reg.import_file(F.hdr(src), origin="own", ai_class="none"); al = reg.import_file(F.webm_alpha(src), origin="own", ai_class="none")
m4 = {**media, hd["id"]: entry(reg, hd["id"]), al["id"]: entry(reg, al["id"])}
for mid in (hd["id"], al["id"]):
    o = run([seg(0, 1, 1, mid)], cv, m4, f"x{mid}.mp4"); v = probe_v(o); assert (v["color_space"], v["pix_fmt"], int(v["nb_read_frames"])) == ("bt709", "yuv420p", 30), v
# ---- a missing media entry / file stops the render with a plain message; the final file is not created
for med, why in (({}, "is missing"), ({**media, clip["id"]: {**media[clip["id"]], "path": os.path.join(src, "nope.mp4")}}, "is missing")):
    try: run([seg(0, 2, 1, clip["id"])], os.path.join(src, "c9"), med, "z.mp4"); raise AssertionError("rendered without the file")
    except RuntimeError as e: assert why in str(e) and "upload it again" in str(e), e
    assert not os.path.exists(os.path.join(src, "z.mp4"))
# ---- a normal archive-image render still works next to media (PIL steps are skipped for video only)
img = os.path.join(src, "arch.jpg"); F.jpg(src, "arch.jpg", s="640x360")
sg = Seg(0, 2, 1, 1, {"source": "wikimedia", "id": "x"}, "push"); o = os.path.join(src, "arch.mp4"); render.render([sg, seg(2, 4, 2, clip["id"], in_s=0.0)], audio, None, o, rs, {1: img}, cache_dir=os.path.join(src, "c10"), media=media)
assert int(probe_v(o)["nb_read_frames"]) == 4 * FPS
print("test_media_2_render OK")
