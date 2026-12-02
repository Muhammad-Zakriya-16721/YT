"""A1: problems carry the beat id (typed Problem); strict wrong-section paste rejection."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import spec
from studio.visual import compile as C

p = C.Problem("block", "x", 3); lv, t, b = p
assert (p.level, p.text, p.beat) == ("block", "x", 3) == (lv, t, b) and C.Problem("warn", "y").beat is None

# compile_plan: per-beat problems carry the beat id, plan-level ones carry None
from studio.visual import beats as B
texts = ["The arches carried the water across the valley.", "The channel ran on below the hill."]
bs = B.split_beats(texts); words = {i: B.words_of(t) for i, t in enumerate(texts, 1)}
def beat(b, **kw): return {"beat": b.id, "sha": b.sha, "show": "card", "card": {"title": "T", "text": "x"}, **kw}
def go(recs): return C.compile_plan(spec.validate("visual_plan", {"beats": recs}), bs, words, {}, spec.ChannelLook())[1]
pr = go([beat(bs[0], sha="0" * len(bs[0].sha))])                                         # beat 1 stale, beat 2 missing
assert (("block", "stale") and any(q.beat == 1 and "stale" in q.text for q in pr)), pr
assert any(q.beat == 2 and "no record" in q.text for q in pr), pr
pr = go([beat(bs[0]), beat(bs[1]), {**beat(bs[0]), "beat": 9}])                           # record for a beat that no longer exists
assert any(q.beat == 9 and q.level == "block" for q in pr), pr

env = json.dumps({"section": "scene_plan", "data": {"scenes": []}})
def rejected(**kw):
    try: spec.parse_paste(env, "visual_plan", **kw)
    except spec.SpecError as e: return str(e.errors)
    return None
msg = rejected(strict_section=True)
assert msg and "this box takes visual_plan; that looks like scene_plan" in msg, msg
assert "this box takes" not in (rejected() or "")           # default behaviour unchanged (fails later on validation, not on section)
ok = json.dumps({"section": "visual_plan", "data": {"beats": []}})
assert spec.parse_paste(ok, "visual_plan", strict_section=True)[0][0] == "visual_plan"
assert spec.parse_paste('{"beats": []}', "visual_plan", strict_section=True)[0][0] == "visual_plan"   # bare data still fine
print("test_ui_a_1 OK")
