"""A8: Compile handlers, restore, timeline, the 9-tick checklist (table-driven), Visuals info card, compile chip. Real Session, fake voice, no browser."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import ui_text as U, visuals_ctl as V
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime

HERE = os.path.dirname(os.path.abspath(__file__))
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def aligner(path, ws): return [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
SET = {"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
S = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
def tick(n): return {r[0]: r[2] for r in V.checklist(S)}[n]
def chip(step): return {s: (g, w) for s, g, w in V.chips(S)}[step]

# ---- no video: every tick 'not yet', messages not exceptions
assert [r[2] for r in V.checklist(S)] == ["not yet"] * 9 and V.compile_run(S)[0].text == "Open or create a video first." and V.visuals_info(S) == "Open or create a video first."
assert V.timeline_view(S)[2].level == "error" and V.restore_scene(S).level == "error"
S.new_video("History", 1, "V1", DEMO, "narrator", settings=SET); bs = S.beats(); I = [b.id for b in bs]
assert [tick(n) for n in range(1, 10)] == ["done"] + ["not yet"] * 8, V.checklist(S)           # only the script exists
assert V.checklist_markdown(S).splitlines()[-1].startswith("**Next:** 2. Voice (Script)")

# ---- compile with a plan that lacks picks: strict blocks with a next action, draft writes placeholders
def cand(b, k): return {"source": "wikimedia", "id": f"File:c{b}_{k}.jpg", "url": f"https://upload.wikimedia.org/c{b}_{k}.jpg", "page_url": "https://commons.wikimedia.org/wiki/File:x.jpg",
                        "title": f"T{b}", "creator": "Ann", "date": "1890", "licence": "CC-BY", "credit": "Photo: Ann, CC BY 4.0", "thumb": "https://x/t.jpg", "width": 2000, "height": 1300}
S.save_candidates({str(i): [cand(i, 1), cand(i, 2)] for i in I})
def rec(b, **kw): return {"beat": b.id, "sha": b.sha, "show": "picture", "queries": [f"q{b.id}"], **kw}
V.apply_plan(S, json.dumps({"beats": [rec(bs[0], picks=[f"{I[0]}.1"])] + [rec(b) for b in bs[1:]]}))
msg, rows, credits = V.compile_run(S); assert msg.level == "error" and msg.text == f"Not compiled: {len(I) - 1} problems. scene_plan is unchanged." and rows[0][:2] == ["✖ BLOCK", I[1]], msg
assert "Pick a result in step 4" in rows[0][3] and "scene_plan" not in S.sections and chip("compile") == ("○", "not yet")
msg, rows, credits = V.compile_run(S, allow_gaps=True)
assert msg.level == "warn" and msg.text.startswith("DRAFT:") and f"{len(I) - 1} beat(s) have no image yet" in msg.text and "Final render will be refused" in msg.text, msg
assert credits.count("\n") == 0 and "Photo: Ann, CC BY 4.0" in credits and sum(1 for r in rows if r[0] == "▲ warn") >= len(I) - 1
assert chip("compile") == ("▲", f"draft, {len(I) - 1} gaps") and tick(6) == "not yet" and "draft with gaps" in [r for r in V.checklist(S) if r[0] == 6][0][3]
assert any("no image (placeholder)" in t for lv, t in S.check_ready("final") if lv == "block")
# ---- pick everything, strict compile, restore the draft
for b in I[1:]: assert V.choose(S, b, 1).level == "ok"
msg, rows, credits = V.compile_run(S); assert msg.level == "ok" and msg.text.startswith(f"Compiled {len(I)} scenes") and len(credits.splitlines()) == len(I), (msg, credits)
assert chip("compile") == ("✔", f"{len(I)} scenes") and V.restore_scene(S).level == "ok" and chip("compile")[0] == "▲"            # the draft is back
assert V.compile_run(S)[0].level == "ok"; assert V.restore_scene(S).level == "ok"
S2 = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S2.new_video("History", 2, "V2", DEMO, "narrator", settings=SET)
assert "no previous scene plan" in V.restore_scene(S2).text and V.restore_scene(S2).level == "error"

# ---- changing the script makes the scene plan out of date, in the chip and the checklist
V.compile_run(S)
S.apply_paste(json.dumps({"section": "script", "data": {"title": "V1", "paragraphs": [DEMO[0] + " More words here."] + DEMO[1:]}}))
assert chip("compile") == ("▲", "out of date") and tick(6) == "not yet" and tick(3) == "not yet"

# ---- voice, timeline, the full checklist (table-driven)
S.apply_paste(json.dumps({"section": "script", "data": {"title": "V1", "paragraphs": DEMO}}))
rows, warns, err = V.timeline_view(S); assert rows == [] and "no paragraph has finished audio" in warns
S.engine.start(); S.engine.join(60); assert tick(2) == "done"
V.apply_plan(S, json.dumps({"beats": [rec(b, picks=[f"{b.id}.1"]) for b in S.beats()]})); assert tick(3) == "done" and tick(5) == "done" and tick(4) == "done"
assert V.compile_run(S)[0].level == "ok"
rows, warns, err = V.timeline_view(S); assert err is None and len(rows) >= len(I) and rows[0][3] != "" and warns is not None
assert tick(6) == "done" and tick(7) == "not yet" and tick(9) == "not yet"
S.render_state = {**S.render_state, "kind": "draft", "state": "done"}; assert tick(7) == "done" and tick(8) == "not yet"
S.render_state = {**S.render_state, "kind": "final", "state": "done"}; assert tick(8) == "done" and tick(7) == "not yet"
S.apply_paste(json.dumps({"section": "package", "data": {"title": "T", "description": "D", "tags": ["a"]}}))
assert tick(9) == ("done" if not S.package_text()["problems"] else "not yet")
md = V.checklist_markdown(S); assert md.count("| ✔ |") + md.count("| ○ |") == 9 and "→" not in md
# ---- info card: facts about this video, nothing about GPU or timing
info = V.visuals_info(S)
assert "Wikimedia contact" in info and ("missing" in info or "| set |" in info) and "Beats" in info and "Scenes" in info
assert not any(w in info.lower() for w in ("gpu", "vram", "cuda", "seconds total", "generation_seconds", "wikimedia_contact:"))
print("test_ui_a_8 OK")
