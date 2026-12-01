"""Regression tests for the app/security audit (2026-12-02). Each case misbehaved before."""
import sys, os, json, tempfile, shutil, time, threading, subprocess; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import assets, spec, store
from studio.session import Session
from studio.jobs import Engine
from studio.align import WordTime

class FakeTTS:
    def __init__(self, delay=0.0): self.delay = delay
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); time.sleep(self.delay); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda p, w: [WordTime(x, .2 + .3 * i, .45 + .3 * i, .9) for i, x in enumerate(w)]
def mk(root=None, delay=0.0): return Session(root or tempfile.mkdtemp(), lambda pr, d: Engine(pr, d, FakeTTS(delay), None, aligner))
CLE = "https://openaccess-cdn.clevelandart.org/a.jpg"
A = dict(source="cleveland", id="1", url=CLE, licence="CC0", title="Aqueduct", creator="Bertin", page_url="https://clevelandart.org/art/1")
plan = lambda *assets_: json.dumps({"section": "scene_plan", "data": {"scenes": [{"paragraph": 1, "asset": a} for a in assets_]}})
shutil_pic = tempfile.mkdtemp() + "/p.jpg"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=1600x900:r=1", "-frames:v", "1", shutil_pic], check=True)
assets.fetch = lambda a, folder, **k: (os.makedirs(folder, exist_ok=True), shutil.copy(shutil_pic, os.path.join(folder, a["id"] + ".jpg")))[1]

# --- C7: a paragraph edited after the audio was made must block the render, and a stale combined file too
S = mk(); S.new_video("H", 1, "T", ["Hello there world.", "Second paragraph here."], "n"); S.engine.start(); S.engine.join(30)
S.apply_paste(plan(A)); assert not [x for x in S.check_ready() if x[0] == "block"], S.check_ready()
S.engine.update_text(0, "A completely different first paragraph now.")
blk = [t for lv, t in S.check_ready() if lv == "block"]; assert any("paragraph(s) 1 have no finished audio" in t for t in blk), blk
S.engine.start(); S.engine.join(30); assert not [x for x in S.check_ready() if x[0] == "block"]
ep = os.path.join(S.dir, "episode.wav"); os.utime(ep, (time.time() - 3600,) * 2)                     # combined file older than the paragraph audio
assert any("combined audio is older" in t for lv, t in S.check_ready() if lv == "block")

# --- B1: channel_look decides which sources/licences a plan may use (and a look in the same paste counts)
S.apply_paste(json.dumps({"section": "channel_look", "data": {"sources": ["cleveland"]}}))
W = dict(source="wellcome", id="w1", url="https://iiif.wellcomecollection.org/image/V1/full/1600,/0/default.jpg", licence="PD", title="Segovia")
try: S.apply_paste(plan(A, W))
except spec.SpecError as e: assert "source 'wellcome' is not allowed" in str(e), str(e)
else: raise AssertionError("source outside channel_look.sources accepted")
S.apply_paste(json.dumps([{"section": "channel_look", "data": {"sources": ["cleveland", "wellcome"]}}, {"section": "scene_plan", "data": {"scenes": [{"paragraph": 1, "asset": W}]}}]))
S.apply_paste(json.dumps({"section": "channel_look", "data": {"licences": ["CC0"]}}))
try: S.apply_paste(plan(W))
except spec.SpecError as e: assert "licence 'PD' is not allowed" in str(e), str(e)
else: raise AssertionError
S.apply_paste(json.dumps({"section": "channel_look", "data": {}}))

# --- B2: credits follow the CURRENT plan, before any render
ccby = dict(source="wikimedia", id="Pont.jpg", url="https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Pont.jpg/1600px-Pont.jpg", licence="CC-BY", credit="Jane Doe, Pont, CC BY 4.0, via Wikimedia Commons", title="Pont du Gard")
S.apply_paste(plan(A, ccby)); S.apply_paste(json.dumps({"section": "package", "data": {"title": "T", "description": "d"}}))
assert not os.path.exists(os.path.join(S.dir, "rights.json"))
d1 = S.package_text()["description"]; assert "Jane Doe, Pont, CC BY 4.0" in d1 and "Bertin" in d1, d1
S.apply_paste(plan(A)); d2 = S.package_text()["description"]; assert "Jane Doe" not in d2 and "Bertin" in d2                                  # remove the picture: the credit goes too
S.apply_paste(json.dumps({"section": "scene_plan", "data": {"scenes": [{"paragraph": 1}]}})); assert any("no pictures" in p for p in S.package_text()["problems"])

# --- C1: a failing item in a list changes nothing (style, preset, script)
S2 = mk(); S2.new_video("H", 2, "T", ["One two three four.", "Five six seven eight."], "n"); S2.engine.start(); S2.engine.join(30)
before = (S2.get_json("subtitle_style"), S2.presets("subtitle_style"), S2.project["paragraphs"][0]["text"])
try: S2.apply_paste(json.dumps([{"section": "script", "data": {"title": "x", "paragraphs": ["Changed one.", "Five six seven eight."]}},
                                 {"section": "subtitle_style", "name": "temp", "data": {"size": 99}}, {"section": "scene_plan", "data": {"scenes": [{"paragraph": 9}]}}]))
except spec.SpecError as e: assert "paragraph 9" in str(e)
else: raise AssertionError
assert (S2.get_json("subtitle_style"), S2.presets("subtitle_style"), S2.project["paragraphs"][0]["text"]) == before and S2.engine.snapshot()["paragraphs"][0]["audio"] == "done"

# --- C4: a section that no longer validates is reported, kept in the file through other saves, and cleared when a valid one replaces it
d = S2.dir; sj = json.load(open(d + "/sections.json")) if os.path.exists(d + "/sections.json") else {}; sj["render"] = {"crf": 99}; json.dump(sj, open(d + "/sections.json", "w"))
S3 = mk(S2.root); S3.open_video("H", 2, "T"); assert S3.dropped == ["render"] and S3.info()["sections_dropped_on_open"] == ["render"]
S3.apply_paste(json.dumps({"section": "package", "data": {"title": "x"}})); assert json.load(open(d + "/sections.json"))["render"] == {"crf": 99}, "raw invalid section was deleted"
S3.apply_paste(json.dumps({"section": "render", "data": {"crf": 22}})); assert S3.dropped == [] and json.load(open(d + "/sections.json"))["render"]["crf"] == 22

# --- C2/C3: no switching videos while the voice engine or a render is busy
S4 = mk(delay=0.4); S4.new_video("H", 3, "A", ["a b c d e f g h.", "i j k l m n o p."], "n"); S4.engine.start(); time.sleep(0.3)
for call in (lambda: S4.new_video("H", 4, "B", ["x y z."], "n"), lambda: S4.open_video("H", 3, "A")):
    try: call()
    except ValueError as e: assert "voice generation is running" in str(e)
    else: raise AssertionError("switched videos while the engine ran")
S4.engine.join(60)
S4.apply_paste(plan(A)); S4.apply_paste(json.dumps({"section": "render", "data": {"resolution": "1080p", "x264_preset": "medium"}}))
r = S4.render("draft"); time.sleep(0.2)
try: S4.render("draft")
except ValueError as e: assert "already running" in str(e)
else: raise AssertionError("second render started")
try: S4.new_video("H", 5, "C", ["x y z."], "n")
except ValueError as e: assert "a render is running" in str(e)
else: raise AssertionError("opened a video during a render")
S4._rt.join(120); st = S4.render_state; assert st["state"] == "done"
from studio.render import probe_duration
assert subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", st["out"]], capture_output=True, text=True).stdout.strip() == "854,480", "draft is not 480p"
S4.new_video("H", 5, "C", ["x y z."], "n")                                                                       # idle again: allowed
# cancel: a cancelled render ends as 'cancelled' and leaves no file
S5 = mk(); S5.new_video("H", 6, "D", ["Hello there world, this is a longer test sentence for cancelling."], "n"); S5.engine.start(); S5.engine.join(30)
S5.apply_paste(plan(A)); S5.apply_paste(json.dumps({"section": "render", "data": {"resolution": "1080p", "x264_preset": "medium"}}))
S5.render("final"); S5.cancel_render(); S5._rt.join(120); assert S5.render_state["state"] == "cancelled" and not os.path.exists(os.path.join(S5.dir, "final.mp4")), S5.render_state

# --- info card contents
i = S5.info(); assert i["paragraphs"] == 1 and i["audio_done"] == 1 and i["video"].startswith("EP06") and i["voice"] == "n" and "render" in i and i["engine"] in ("done", "idle"), i
ip = S5.info(0); assert ip["paragraph"] == 1 and ip["characters"] > 20 and ip["audio"] == "done" and ip["duration_s"] > 1, ip

# --- spec: single-line text where it ends up in a description or an ASS file; font name charset
for sec, bad in (("package", {"title": " "}), ("package", {"title": "x", "chapters": [{"at_s": 0, "title": "a\nb"}]}), ("package", {"title": "x", "tags": ["ok", " "]}),
                 ("package", {"title": "x\ny"}), ("subtitle_style", {"font": "Inter\nDialogue: 0,0:00:00.00,0:00:09.00,Main,,0,0,0,,HACKED"})):
    try: spec.validate(sec, bad)
    except spec.SpecError: pass
    else: raise AssertionError((sec, bad))
print("audit app fixes ok")

# --- input helpers used by the app boxes (empty Number box, Windows line endings, paragraph 0)
from studio.session import split_paragraphs, whole_number
assert split_paragraphs("One.\r\n\r\nTwo.\n\n\n  \nThree.\r\rFour.") == ["One.", "Two.", "Three.", "Four."] and split_paragraphs("") == [] and split_paragraphs("   \n\n  ") == []
for bad in (None, 1.5, 0, -2, True, float("nan") if False else 2.5):
    try: whole_number(bad, "Number")
    except ValueError as e: assert "Number must be" in str(e)
    else: raise AssertionError(bad)
assert whole_number(3.0, "N", 1, 5) == 3 and whole_number(1, "N", 1, 5) == 1 and whole_number(5, "N", 1, 5) == 5
for bad in (0, 6):
    try: whole_number(bad, "Paragraph", 1, 5)
    except ValueError as e: assert "between 1 and 5" in str(e)
    else: raise AssertionError(bad)
try: S5.info(5)
except ValueError as e: assert "does not exist" in str(e)
else: raise AssertionError
try: S5.info(-1)
except ValueError: pass
else: raise AssertionError("negative paragraph index silently wrapped around")
# --- YouTube text limits at their exact edges (mutation testing showed these boundaries were unchecked)
from studio.package import assemble, chapter_problems
P = lambda **k: spec.validate("package", {"title": "T", **k})
ch = lambda *a: [{"at_s": t, "title": n} for t, n in a]
assert assemble(P(title="x" * 100), [])[1] == [] and spec.validate("package", {"title": "x" * 100})
try: spec.validate("package", {"title": "x" * 101})
except spec.SpecError: pass
else: raise AssertionError
d5000, pr = assemble(P(description="x" * 5000), []); assert pr == []
_, pr = assemble(P(description="x" * 4990), [{"source": "cleveland", "id": "1", "title": "t" * 30, "licence": "CC0", "credit": ""}]); assert any("5000" in x for x in pr), pr
assert chapter_problems(P(chapters=ch((0, "a"), (10, "b"), (20, "c"))).chapters, 40) == []                       # exactly 10 s apart is fine
assert any("shorter than 10" in x for x in chapter_problems(P(chapters=ch((0, "a"), (9.9, "b"), (30, "c"))).chapters, 60))
assert chapter_problems(P(chapters=ch((0, "a"), (10, "b"), (20, "c"))).chapters, 30) == []                       # last chapter exactly 10 s long
assert any("less than 10 s before the end" in x for x in chapter_problems(P(chapters=ch((0, "a"), (10, "b"), (21, "c"))).chapters, 30))
print("audit app helpers ok")
