"""A4: compile_visuals(allow_gaps) + DRAFT stamp + Final blocked; pick warnings (low resolution, duplicate pick) as structured codes; CC-BY credit lines."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import spec
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
from studio.visual import checks as K, compile as C

HERE = os.path.dirname(os.path.abspath(__file__))
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def aligner(path, ws): return [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
SET = {"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
S = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S.new_video("History", 1, "V1", DEMO, "narrator", settings=SET)
bs = S.beats(); I = [b.id for b in bs][:3]; sha = {b.id: b.sha for b in bs}
def cand(b, k, w=2000, h=1300, lic="PD", credit="", **kw):
    return {"source": "wikimedia", "id": f"File:c{b}_{k}.jpg", "url": f"https://upload.wikimedia.org/c{b}_{k}.jpg", "page_url": "https://commons.wikimedia.org/wiki/File:x.jpg",
            "title": f"T{b}", "creator": "Ann", "licence": lic, "credit": credit, "thumb": "https://x/t.jpg", "width": w, "height": h, **kw}
def setplan(picks, card=()):
    recs = [{"beat": i, "sha": sha[i], "show": "picture", "queries": ["q"], **({"picks": picks[i]} if picks.get(i) else {})} for i in I]
    S.apply_paste(json.dumps({"section": "visual_plan", "data": {"beats": recs + [{"beat": b.id, "sha": b.sha, "show": "card", "card": {"title": "t", "text": "x"}} for b in bs[3:]]}}))
S.save_candidates({str(i): [cand(i, 1), cand(i, 2)] for i in I})

# ---- strict is the default: a picture beat without a pick blocks
setplan({I[0]: [f"{I[0]}.1"], I[1]: None, I[2]: [f"{I[2]}.2"]})
r = S.compile_visuals(); assert not r["written"] and r["draft"] is False and any(p.level == "block" and p.beat == I[1] and "no pick" in p.text for p in r["problems"]), r
assert "scene_plan" not in S.sections
# ---- allow_gaps: written, stamped draft, the gap is a placeholder scene with a warn that carries the beat id
r = S.compile_visuals(allow_gaps=True)
assert r["written"] and r["draft"] is True and r["gaps"] == [I[1]], r
assert any(p.level == "warn" and p.beat == I[1] and "placeholder" in p.text for p in r["problems"]) and not any(p.level == "block" for p in r["problems"])
gap = [sc for sc in S.get("scene_plan").scenes if sc.beat == I[1]]; assert len(gap) == 1 and gap[0].asset is None and gap[0].generated is None and gap[0].note.startswith(C.GAP_NOTE), gap
# a WRONG pick still blocks under allow_gaps (only a missing pick is allowed to be a gap)
setplan({I[0]: [f"{I[0]}.9"], I[1]: None, I[2]: [f"{I[2]}.2"]})
r = S.compile_visuals(allow_gaps=True); assert not r["written"] and any(p.level == "block" and "out of range" in p.text for p in r["problems"]), r
# ---- Final render refuses placeholders; a draft is only warned by the timeline
setplan({I[0]: [f"{I[0]}.1"], I[1]: None, I[2]: [f"{I[2]}.2"]}); assert S.compile_visuals(allow_gaps=True)["draft"]
fin = [t for lv, t in S.check_ready("final") if lv == "block" and "no image (placeholder)" in t]; assert fin and f"{[n for n, sc in enumerate(S.get('scene_plan').scenes, 1) if sc.asset is None][0]}" in fin[0], fin
assert not [t for lv, t in S.check_ready() if "no image (placeholder)" in t and lv == "block"] and not [t for lv, t in S.check_ready("draft") if lv == "block" and "no image (placeholder)" in t]
try: S.render("final")
except ValueError as e: assert "no image (placeholder)" in str(e), e
else: raise AssertionError("final render accepted a placeholder")
# ---- picks filled in + strict compile: not a draft, Final no longer blocked for that reason
setplan({I[0]: [f"{I[0]}.1"], I[1]: [f"{I[1]}.1"], I[2]: [f"{I[2]}.2"]})
r = S.compile_visuals(); assert r["written"] and r["draft"] is False and r["gaps"] == [], r
assert not [t for lv, t in S.check_ready("final") if "no image (placeholder)" in t]

# ---- pick warnings: pure function, structured codes
plan = spec.validate("visual_plan", {"beats": [{"beat": i, "sha": sha[i], "show": "picture", "queries": ["q"], "picks": [f"{i}.1"]} for i in I]})
F = (1920, 1080)
c = {str(I[0]): [cand(I[0], 1, 800, 600)], str(I[1]): [cand(I[1], 1, 1536, 900)], str(I[2]): [cand(I[2], 1, None, None)]}   # 800 < 80% of 1920; 1536 = exactly 80%; unknown size is not judged
w = K.pick_warnings(plan, c, F); assert [(x.code, x.beat) for x in w] == [("low_res", I[0])] and "800x600" in w[0].text, w
vc = {str(I[0]): [cand(I[0], 1, 3000, 2000)], str(I[1]): [cand(I[1], 1, 1500, 900)], str(I[2]): [cand(I[2], 1, 4000, 2800)]}         # vertical 1080x1920: judge the SHORT side vs 80% of 1920 = 1536
assert [(x.code, x.beat) for x in K.pick_warnings(plan, vc, (1080, 1920))] == [("low_res", I[1])], K.pick_warnings(plan, vc, (1080, 1920))
# the same image picked for two beats
same = {str(i): [cand(I[0], 1)] for i in I[:2]}; same[str(I[2])] = [cand(I[2], 1)]
w = K.pick_warnings(plan, same, F); assert [(x.code, x.beat) for x in w] == [("duplicate_pick", I[1])] and f"beat {I[0]}" in w[0].text, w
assert K.pick_warnings(plan, {}, F) == [] and K.pick_warnings(plan, {str(I[0]): []}, F) == []                       # unresolved picks are compile_plan's business
# Session.pick_checks and the warns inside the compile result (warn level, carry the beat)
S.save_candidates({str(I[0]): [cand(I[0], 1, 800, 600)], str(I[1]): [cand(I[1], 1)], str(I[2]): [cand(I[2], 1, 800, 600), cand(I[2], 2)]})
setplan({I[0]: [f"{I[0]}.1"], I[1]: [f"{I[1]}.1"], I[2]: [f"{I[2]}.1"]})
pc = S.pick_checks(); assert sorted(x.beat for x in pc if x.code == "low_res") == [I[0], I[2]], pc
r = S.compile_visuals(); assert r["written"] and sum(1 for p in r["problems"] if p.level == "warn" and "look soft" in p.text) == 2, r["problems"]

# ---- CC-BY credit preview lines on the compiled plan (CC0 / PD are not listed)
S.save_candidates({str(I[0]): [cand(I[0], 1, lic="CC-BY", credit="Photo: Ann, CC BY 4.0")], str(I[1]): [cand(I[1], 1)], str(I[2]): [cand(I[2], 1)]})
r = S.compile_visuals(); assert len(r["credits"]) == 1 and "Photo: Ann, CC BY 4.0" in r["credits"][0] and "CC-BY" in r["credits"][0], r["credits"]
assert K.credit_lines({"scenes": []}) == [] and K.credit_lines(S.get("scene_plan")) == r["credits"]
print("test_ui_a_4 OK")
