import sys, os, json, tempfile, subprocess, shutil, time; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import store, assets, spec
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
from studio.progress_hook import Cancelled

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        for i in range(1, 4): on_iter(i)
        n = int(24000 * len(text) / 13.0)
        return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def heard(path): return None
def aligner(path, words): return [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
TEXTS = ["Engineers had two choices: go around the valley, or build across it.", "The Romans chose to build, and the arches carried water for centuries."]

root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
try: S.get("render")
except ValueError as e: assert "no video is open" in str(e)
else: raise AssertionError
S.new_video("History", 2, "How Aqueducts Worked", TEXTS, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
try: S.new_video("History", 2, "How Aqueducts Worked", TEXTS, "narrator")
except ValueError as e: assert "already exists" in str(e)
else: raise AssertionError

# local images instead of the network
img = os.path.join(root, "pic.jpg")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=1600x900:r=1", "-frames:v", "1", img], check=True)
assets.fetch = lambda a, folder, **k: (os.makedirs(folder, exist_ok=True), shutil.copy(img, os.path.join(folder, a["id"] + ".jpg")))[1]

# before audio exists: a clear block list, not a crash
assert any("no combined audio" in t for lv, t in S.check_ready())
# paste: subtitle style with a name -> applied and saved as a reusable preset
r = S.apply_paste(json.dumps({"section": "subtitle_style", "name": "Gold Words", "data": {"size": 70, "highlight_color": "#ffd54a"}}))
assert "saved as preset" in r[0] and S.presets("subtitle_style") == ["Gold Words"] and S.get("subtitle_style").size == 70
assert S.get("subtitle_style").highlight_color == "#FFD54A"
# bad paste changes nothing and says where
try: S.apply_paste(json.dumps([{"section": "render", "data": {"crf": 20}}, {"section": "subtitle_style", "data": {"shift": 9}}]))
except spec.SpecError as e: assert "[1]subtitle_style.shift" in str(e)
else: raise AssertionError
assert "render" not in S.sections
# scene plan beyond the script is refused
try: S.apply_paste(json.dumps({"section": "scene_plan", "data": {"scenes": [{"paragraph": 5}]}}))
except ValueError as e: assert "paragraph 5" in str(e)
else: raise AssertionError
# script: same count updates text; changed count refused
S.apply_paste(json.dumps({"section": "script", "data": {"title": "x", "paragraphs": [TEXTS[0], TEXTS[1] + " Still true."]}}))
assert S.project["paragraphs"][1]["text"].endswith("Still true.")
try: S.apply_paste(json.dumps({"section": "script", "data": {"title": "x", "paragraphs": ["only one"]}}))
except spec.SpecError as e: assert "paragraphs" in str(e)
else: raise AssertionError

# generate audio (fake), then plan + render
S.engine.start(); S.engine.join(60)
assert S.engine.snapshot()["state"] == "done", S.engine.snapshot()
A = dict(source="cleveland", id="1985.35", url="https://openaccess-cdn.clevelandart.org/a.jpg", licence="CC0", title="Aqueduct", creator="Bertin", page_url="https://clevelandart.org/art/1985.35")
S.apply_paste(json.dumps({"section": "scene_plan", "data": {"scenes": [
    {"paragraph": 1, "asset": A}, {"paragraph": 1, "starts_at": "build across it", "asset": {**A, "id": "2"}},
    {"paragraph": 2, "asset": {**A, "id": "3"}}, {"paragraph": 2, "starts_at": "arches carried"}]}}))
segs, warns = S.timeline()
assert len(segs) == 4 and segs[0].start == 0 and abs(segs[-1].end - S.engine.paragraph_spans()[-1]["end"]) < 1e-6
assert any("scene 4: no image yet" in w for w in warns), warns
assert not [l for l, t in S.check_ready() if l == "block"], S.check_ready()
st = S.render("draft", blocking=True)
assert st["state"] == "done", st
from studio.render import probe_duration
assert abs(probe_duration(st["out"]) - S.engine.paragraph_spans()[-1]["end"]) < 0.3
rights = json.load(open(os.path.join(S.dir, "rights.json")))
assert [r["id"] for r in rights] == ["1985.35", "2", "3"] and all(r["size_px"] == [1600, 900] for r in rights)
# soft-image warning
import studio.session as SSmod; _old = SSmod.SOFT_MIN_PX; SSmod.SOFT_MIN_PX = 2000
_, _, probs = S.fetch_images(); assert any("may look soft" in p for p in probs); SSmod.SOFT_MIN_PX = _old; assert not any("may look soft" in p for p in S.fetch_images()[2])
# second render while none runs is fine; render without a plan is blocked
S2 = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S2.new_video("History", 3, "T", ["Hello there world."], "n")
S2.engine.start(); S2.engine.join(30)
try: S2.render("draft")
except ValueError as e: assert "cannot render" in str(e) and "scene plan" in str(e)
else: raise AssertionError
# package: credits come from the rights record
S.apply_paste(json.dumps({"section": "package", "data": {"title": "How Aqueducts Worked", "description": "Intro.", "chapters": [{"at_s": 0, "title": "Start"}, {"at_s": 12, "title": "Arches"}, {"at_s": 24, "title": "End"}]}}))
pk = S.package_text(); assert "Images (cropped" in pk["description"] and "Bertin" in pk["description"]
assert any("'End' starts at 0:24, after the end of the video" in x for x in pk["problems"]), pk["problems"]               # the fake audio is only ~12 s long: chapters past the end are reported
# reopening keeps the sections; info cards answer on demand
S3 = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S3.open_video("History", 2, "How Aqueducts Worked")
assert S3.get("subtitle_style").size == 70 and len(S3.sections["scene_plan"].scenes) == 4
i = S3.info(); assert i["paragraphs"] == 2 and i["render"]["state"] == "idle"
assert S3.info(0)["paragraph"] == 1
assert "RULES FOR THE AI" in S3.docs("scene_plan")
print("session ok")
# style preview makes a real picture, with and without an image, and follows the style
p1 = S.style_preview(); assert os.path.getsize(p1) > 10000; shutil.copy(p1, p1 + ".first.png"); p1 += ".first.png"
S.apply_paste(json.dumps({"section": "subtitle_style", "data": {"position": "top", "uppercase": True}})); p2 = S.style_preview()
from PIL import Image, ImageChops
assert ImageChops.difference(Image.open(p1).convert("RGB"), Image.open(p2).convert("RGB")).getbbox(), "style change did not change the picture"
print("style preview ok")
# Drive sync: sections, rights and renders are queued for the copy
class Rec:
    def __init__(self): self.pending, self.state, self.got = [], "ok", []
    def enqueue(self, rel): self.got.append(rel)
rec = Rec()
S4 = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner, rec)); S4.new_video("History", 4, "Sync", ["Hello there world."], "n")
S4.apply_paste(json.dumps({"section": "render", "data": {}})); assert "sections.json" in rec.got
S4.engine.start(); S4.engine.join(30)
S4.apply_paste(json.dumps({"section": "scene_plan", "data": {"scenes": [{"paragraph": 1, "asset": A}]}}))
S4.render("draft", blocking=True); assert "draft.mp4" in rec.got and "rights.json" in rec.got and any(r.startswith("images") for r in rec.got), rec.got
print("sync enqueue ok")

# --- red-team fixes: failed download stops the render; sources reach the description; dropped sections reported; duplicates warned
S5 = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S5.new_video("History", 5, "Guard", ["Hello there world, this is a test."], "n")
S5.engine.start(); S5.engine.join(30)
real_fetch = assets.fetch
def failing(a, folder, **k): raise ValueError("HTTP 404")
assets.fetch = failing
S5.apply_paste(json.dumps({"section": "scene_plan", "data": {"scenes": [{"paragraph": 1, "asset": A}]}}))
st = S5.render("draft", blocking=True)
assert st["state"] == "failed" and "images missing" in st["error"] and not os.path.exists(os.path.join(S5.dir, "draft.mp4")), st
assets.fetch = real_fetch
S5.apply_paste(json.dumps({"section": "script", "data": {"title": "x", "sources": ["Vitruvius, De Architectura", "https://example.org"], "paragraphs": ["Hello there world, this is a test."]}}))
S5.apply_paste(json.dumps({"section": "package", "data": {"title": "T", "description": "d"}}))
pk = S5.package_text(); assert "Sources:\n- Vitruvius" in pk["description"] and not any("no sources" in p for p in pk["problems"]), pk
S6 = Session(S5.root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S6.open_video("History", 5, "Guard")
assert "script" in S6.sections and S6.sections["script"].sources[0].startswith("Vitruvius")
sj = json.load(open(os.path.join(S5.dir, "sections.json"))); sj["render"] = {"crf": 99}; json.dump(sj, open(os.path.join(S5.dir, "sections.json"), "w"))
S7 = Session(S5.root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S7.open_video("History", 5, "Guard")
assert S7.dropped == ["render"] and S7.info()["sections_dropped_on_open"] == ["render"]
S5.apply_paste(json.dumps({"section": "scene_plan", "data": {"scenes": [{"paragraph": 1, "asset": A}, {"paragraph": 1, "starts_at": "this is", "asset": A}]}}))
assert any("repeats the image" in w for w in S5.timeline()[1]), S5.timeline()[1]
# outro: final render is longer than the audio by outro_s
S5.apply_paste(json.dumps({"section": "scene_plan", "data": {"scenes": [{"paragraph": 1, "asset": A}]}}))
S5.apply_paste(json.dumps({"section": "render", "data": {"resolution": "480p", "x264_preset": "veryfast", "outro_s": 2}}))
fin = S5.render("final", blocking=True); assert fin["state"] == "done", fin
assert abs(probe_duration(fin["out"]) - (S5.engine.paragraph_spans()[-1]["end"] + 2)) < 0.2
print("red-team fixes ok")
