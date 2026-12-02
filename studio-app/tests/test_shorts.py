import sys, os, subprocess, tempfile, shutil, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image, ImageDraw
import studio.render as R
from studio import generated, ass as assmod
from studio.spec import validate
from studio.timeline import Seg, resolve
from studio.subtitles import Word

d = tempfile.mkdtemp()
rs = lambda **k: validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "burn_captions": False, "loudness_lufs": None, **k})
# frame sizes
assert [R.frame_size(rs(aspect=a, resolution=r)) for a, r in (("16:9", "1080p"), ("9:16", "1080p"), ("9:16", "480p"), ("9:16", "1440p"), ("9:16", "720p"))] == \
       [(1920, 1080), (1080, 1920), (480, 854), (1440, 2560), (720, 1280)]
# fit rules: vertical output fills landscape pictures, still fits squares/panoramas decisions for landscape output unchanged
def img(name, w, h, fn=None):
    im = Image.new("RGB", (w, h), (128, 128, 128)); fn and fn(ImageDraw.Draw(im)); p = f"{d}/{name}.png"; im.save(p); return p
land, sq, port, pano = img("land", 1600, 900), img("sq", 1000, 1000), img("port", 1000, 1500), img("pano", 3000, 800)
assert not R.needs_fit(land, 480, 854) and R.needs_fit(sq, 480, 854) and not R.needs_fit(port, 480, 854)     # vertical output
assert R.needs_fit(port, 854, 480) and R.needs_fit(pano, 854, 480) and not R.needs_fit(land, 854, 480)        # landscape output as before
# a landscape picture FILLS a vertical frame: left half red / right half blue, centre window shows both halves edge to edge, no blurred bars
half = img("half", 1600, 900, lambda g: (g.rectangle((0, 0, 799, 900), fill=(220, 30, 30)), g.rectangle((800, 0, 1600, 900), fill=(30, 40, 230))))
def px(path, t, fx, fy, W, H):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", path, "-frames:v", "1", "-vf", f"crop=6:6:{int(fx * W) - 3}:{int(fy * H) - 3},scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).astype(int)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=220:d=4", f"{d}/a.wav"], check=True)
o = R.render([Seg(0, 2, 1, 1, {"x": 1}, "none")], f"{d}/a.wav", None, f"{d}/v.mp4", rs(aspect="9:16"), {1: half})
sz = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", o], capture_output=True, text=True).stdout.strip()
assert sz == "480,854", sz
l, r_, top = px(o, 1.0, 0.04, 0.5, 480, 854), px(o, 1.0, 0.96, 0.5, 480, 854), px(o, 1.0, 0.5, 0.02, 480, 854)
assert l[0] > 150 and l[2] < 90 and r_[2] > 150 and r_[0] < 90, (l, r_)                  # red at the left edge, blue at the right edge: filled
assert top[0] > 100 or top[2] > 100, top                                                  # the top rows are picture, not dark bars
# scene.fit=True shows the whole picture over blurred bars: top rows dark, centre still picture
sgf = Seg(0, 2, 1, 1, {"x": 1}, "none"); sgf.fit = True
o2 = R.render([sgf], f"{d}/a.wav", None, f"{d}/v2.mp4", rs(aspect="9:16"), {1: half})
assert px(o2, 1.0, 0.5, 0.03, 480, 854).max() < 110 and px(o2, 1.0, 0.1, 0.5, 480, 854)[0] > 150, (px(o2, 1.0, 0.5, 0.03, 480, 854), px(o2, 1.0, 0.1, 0.5, 480, 854))
# a cue on the far right of a landscape picture stays visible in the narrow vertical window (annotation focus), and the box is red-dominant around the white square
sqr = img("sqr", 1600, 900, lambda g: g.rectangle((0.80 * 1600, 0.40 * 900, 0.90 * 1600, 0.60 * 900), fill=(255, 255, 255)))
sgA = Seg(0, 3, 1, 1, {"x": 1}, "none")
sgA.annotations = [dict(kind="box", x=0.77, y=0.35, w=0.16, h=0.30, color="red", anim="fade", at="", start_s=0, duration_s=3, text="", n=1, x2=None, y2=None, t0=0.0, t1=3.0)]
o3 = R.render([sgA], f"{d}/a.wav", None, f"{d}/v3.mp4", rs(aspect="9:16"), {1: sqr})
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "1.5", "-i", o3, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
f = np.frombuffer(raw, np.uint8).reshape(854, 480, 3).astype(int)
assert ((f[..., 0] - f[..., 2] > 60) & (f[..., 0] > 150)).sum() > 150 and (f.min(axis=2) > 230).sum() > 500, "annotated square/box not in the vertical frame"
# focus maths
sg = Seg(0, 3, 1, 1, {"x": 1}, "push"); sg.annotations = [dict(kind="box", x=.7, y=.2, w=.1, h=.2), dict(kind="check", x=.9, y=.9)]
c = R.annotation_focus(sg); assert 0 <= c["x"] and c["x"] + c["w"] <= 1 + 1e-9 and 0 <= c["y"] and c["y"] + c["h"] <= 1 + 1e-9 and c["x"] < .7 and c["x"] + c["w"] > .9, c
sg.annotations = [dict(kind="check", x=.5, y=.5)]; c = R.annotation_focus(sg); assert c["w"] >= 0.3 and c["h"] >= 0.3          # never zooms into a few pixels
# captions keep 1080-wide sizes in a vertical frame, bigger frames in landscape scale by height as before
st = validate("subtitle_style", {"size": 64})
ws = [Word(w, i * 0.3, i * 0.3 + 0.25) for i, w in enumerate("one two three".split())]
assert "Style: Main,Inter,64," in assmod.build_ass(ws, st, 1080, 1920) and "Style: Main,Inter,64," in assmod.build_ass(ws, st, 1920, 1080) and "Style: Main,Inter,128," in assmod.build_ass(ws, st, 3840, 2160)
assert "PlayResX: 1080" in assmod.build_ass(ws, st, 1080, 1920) and "PlayResY: 1920" in assmod.build_ass(ws, st, 1080, 1920)
# drawn diagrams are letterboxed on the same parchment in a vertical frame; text cards fill it
from studio import diagram
g = diagram.render_frame(diagram.validate(generated.spec_of({"kind": "siphon", "title": ""}))[0], 9.0, 540, 960)
assert g.size == (540, 960) and tuple(np.asarray(g)[5, 270]) == (244, 239, 228) and tuple(np.asarray(g)[955, 270]) == (244, 239, 228)
assert generated.frame({"kind": "text_card", "title": "1453", "text": "x"}, 1.0, 540, 960).size == (540, 960)
# the schema carries the new fields and docs mention them
from studio.spec import docs
assert "aspect" in docs("render") and "9:16" in docs("render") and "scenes[].fit" in docs("scene_plan")
plan = validate("scene_plan", {"scenes": [{"paragraph": 1, "fit": True}]}); P = [{"start": 0, "end": 3, "words": [["a", 0, 1]]}]
assert resolve(plan, P)[0][0].fit is True
print("shorts ok")

# --- session: vertical renders get their own file name, the 3-minute / 1080p notes appear, preview frame is vertical
from studio.session import Session
from studio import assets, store
from studio.jobs import Engine
from studio.align import WordTime
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
S = Session(tempfile.mkdtemp(), lambda proj, dd: Engine(proj, dd, FakeTTS(), None, aligner)); S.new_video("History", 7, "Short", ["Rome built roads that outlasted the empire itself."], "n")
S.engine.start(); S.engine.join(30)
shutil.copy(half, f"{d}/pic.jpg") if False else None
assets.fetch = lambda a, folder, **k: (os.makedirs(folder, exist_ok=True), shutil.copy(half, os.path.join(folder, a["id"] + ".png")))[1]
A = dict(source="cleveland", id="1", url="https://openaccess-cdn.clevelandart.org/a.jpg", licence="CC0")
S.apply_paste(json.dumps({"section": "scene_plan", "data": {"scenes": [{"paragraph": 1, "asset": A}]}}))
S.apply_paste(json.dumps({"section": "render", "data": {"aspect": "9:16", "resolution": "480p", "x264_preset": "veryfast"}}))
st = S.render("draft", blocking=True); assert st["state"] == "done" and st["out"].endswith("draft_vertical.mp4"), st
assert subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", st["out"]], capture_output=True, text=True).stdout.strip() == "480,854"
S.apply_paste(json.dumps({"section": "render", "data": {"aspect": "9:16", "resolution": "1440p", "outro_s": 30}}))
_real_tl = S.timeline; S.timeline = lambda: ([Seg(0, 160, 1, 1, None, "none")], [])                 # 160 s of video + 30 s end card = 190 s
w = [t for lv, t in S.check_ready()]
assert any("over 3 minutes" in x for x in w) and any("1080p as the maximum" in x for x in w), w
S.apply_paste(json.dumps({"section": "render", "data": {"aspect": "16:9", "resolution": "1440p", "outro_s": 30}}))
assert not any("3 minutes" in t or "Shorts" in t for lv, t in S.check_ready())                # landscape: no Shorts notes
S.timeline = _real_tl
S.apply_paste(json.dumps({"section": "render", "data": {"aspect": "9:16", "resolution": "720p"}}))
pv = S.style_preview(); assert Image.open(pv).size == (720, 1280), Image.open(pv).size
print("shorts session ok")

# vertical: an explicit landscape crop that would cut a cue off is replaced by one centred on the cues (Colab test 2026-12-02: spotlight clipped at the edge)
from studio.timeline import Seg as _Seg
_sg = _Seg(start=0, end=3, paragraph=1, scene=1, motion="push", crop={"x": 0.05, "y": 0.2, "w": 0.6, "h": 0.5},
           annotations=[{"kind": "spotlight", "x": 0.42, "y": 0.31, "w": 0.16, "h": 0.34}], asset={"source": "own"})
assert not R.cues_inside(_sg, 1600, 900, 9 / 16), "old crop should cut the spotlight"
_sg.crop = R.annotation_focus(_sg)
assert R.cues_inside(_sg, 1600, 900, 9 / 16), "focus crop must contain it"
print("cue window ok")
