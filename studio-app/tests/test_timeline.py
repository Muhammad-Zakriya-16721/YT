import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio.spec import validate
from studio.timeline import resolve, find_phrase

def words(text, start, per=0.4):
    return [[w, start + i * per, start + i * per + 0.3] for i, w in enumerate(text.split())]
P1 = words("Engineers had two choices: go around the valley, or build across it.", 0)      # 12 words -> 0..4.7
P2 = words("The siphon pushed water down and back up again.", 6)                           # 9 words
paras = [{"start": 0, "end": 5.5, "words": P1}, {"start": 5.5, "end": 10.0, "words": P2}]
A = dict(source="cleveland", id="1", url="https://openaccess-cdn.clevelandart.org/a.jpg", licence="CC0")
sc = lambda **k: {"paragraph": 1, **k}
plan = validate("scene_plan", {"scenes": [sc(asset=A), sc(starts_at="build across it", asset=A), {"paragraph": 2, "asset": A}]})
segs, w = resolve(plan, paras, total=10.5)
assert [round(s.start, 2) for s in segs] == [0, 3.6, 5.5], [(s.start, s.end) for s in segs]     # "build" is word index 9 -> 3.6 s
assert all(abs(segs[i].end - segs[i + 1].start) < 1e-9 for i in range(len(segs) - 1)) and segs[-1].end == 10.5 and segs[0].start == 0
assert [x for x in w if "repeats" not in x] == [], w
assert [s.motion for s in segs] == ["push", "pull", "push"]                                      # push_pull alternates
# phrase not found -> warning + even spacing; unknown paragraph -> warning; missing asset -> placeholder warning
plan = validate("scene_plan", {"scenes": [sc(asset=A), sc(starts_at="never said"), {"paragraph": 9, "asset": A}]})
segs, w = resolve(plan, paras)
assert any("not found" in x for x in w) and any("paragraph 9 does not exist" in x for x in w) and any("no image yet" in x for x in w), w
assert abs(segs[1].start - 2.75) < 1e-6 and any("paragraph 2 has no scene" in x for x in w), (segs[1].start, w)
# three scenes, two unmatched in a row: evenly spaced
plan = validate("scene_plan", {"scenes": [sc(asset=A), sc(starts_at="zzz", asset=A), sc(starts_at="yyy", asset=A)]})
segs, _ = resolve(plan, paras)
assert [round(s.start, 3) for s in segs[:3]] == [0, 1.833, 3.667], [s.start for s in segs]
# long scene warns using the channel look
from studio.spec import ChannelLook
plan = validate("scene_plan", {"scenes": [sc(asset=A), {"paragraph": 2, "asset": A}]})
_, w = resolve(plan, [{"start": 0, "end": 20, "words": P1}, {"start": 20, "end": 25, "words": P2}], look=ChannelLook(auto_split=False))
assert any("stays 20.0s" in x for x in w), w
assert find_phrase(P1, "Go, Around!") == 4 and find_phrase(P1, "") is None and find_phrase(P1, "valley or", 0) == 7
# auto-split: a 20 s scene becomes shots of about shot_target_s, contiguous, first shot is the base view, others are sub-crops
segs, w = resolve(plan, [{"start": 0, "end": 20, "words": P1}, {"start": 20, "end": 25, "words": P2}], look=ChannelLook())
first = [g for g in segs if g.paragraph == 1]
assert len(first) == 5 and first[0].start == 0 and abs(first[-1].end - 20) < 1e-9 and all(abs(a.end - b.start) < 1e-9 for a, b in zip(first, first[1:])), [(g.start, g.end) for g in first]
assert first[0].crop is None and all(g.crop and g.crop["w"] < 1 and g.auto for g in first[1:]) and any("split into 5 shots" in x for x in w), w
assert [g.motion for g in first[:3]] == ["push", "pan", "pull"]
# explicit crop is the base of the auto crops; a scene without an image is never split
plan2 = validate("scene_plan", {"scenes": [sc(asset=A, crop={"x": .2, "y": .2, "w": .5, "h": .5}), {"paragraph": 2}]})
segs, _ = resolve(plan2, [{"start": 0, "end": 20, "words": P1}, {"start": 20, "end": 40, "words": P2}])
assert all(g.crop["x"] >= .2 - 1e-9 and g.crop["x"] + g.crop["w"] <= .7 + 1e-9 for g in segs if g.paragraph == 1), [g.crop for g in segs]
assert len([g for g in segs if g.paragraph == 2]) == 1
try: validate("scene_plan", {"scenes": [sc(crop={"x": .8, "y": 0, "w": .5, "h": .5})]})
except Exception as e: assert "inside the image" in str(e)
else: raise AssertionError
print("timeline ok")
# annotations: phrase timing, clipping to the scene, no auto-split, clutter warning
B = lambda **k: dict(kind="box", x=.1, y=.1, w=.2, h=.2, **k)
plan = validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": A, "annotations": [B(at="build across it", duration_s=2), B(start_s=1.0), B(start_s=1.5), B(at="zzz never")]}]})
segs, w = resolve(plan, [{"start": 0, "end": 20, "words": P1}], total=20)
assert len(segs) == 1, "annotated scene must not be auto-split"
an = segs[0].annotations
assert abs(an[0]["t0"] - 3.6) < 1e-6 and abs(an[0]["t1"] - 5.6) < 1e-6 and an[1]["t0"] == 1.0 and an[3]["t0"] == 0.0, [(a["t0"], a["t1"]) for a in an]
assert any("'zzz never' not found" in x for x in w) and any("4 annotations visible at once" in x or "3 annotations visible at once" in x for x in w), w
try: validate("scene_plan", {"scenes": [{"paragraph": 1, "annotations": [B(duration_s=0.6)]}]})
except Exception as e: assert "duration_s" in str(e)
else: raise AssertionError
print("timeline annotations ok")

# --- audit fixes: plain plans must not crash, scenes stay inside the paragraph, annotation phrases are searched inside their own scene
words12 = lambda t0: [[w, t0 + i * .5, t0 + i * .5 + .4] for i, w in enumerate("the water ran down the valley and the water ran back up again".split())]
PP = [{"start": 0, "end": 6.5, "words": words12(0)}]
def contiguous(segs, t1):
    assert all(g.end - g.start > 0 for g in segs), [(g.start, g.end) for g in segs]
    assert all(abs(a.end - b.start) < 1e-9 for a, b in zip(segs, segs[1:])) and abs(segs[-1].end - t1) < 1e-9, [(g.start, g.end) for g in segs]
# scene without starts_at followed by a scene with starts_at (was a TypeError), and an unmatched anchor followed by a matched one
for scs in ([{}, {}, {"starts_at": "and the water"}], [{}, {"starts_at": "never said"}, {"starts_at": "ran back up"}]):
    p3 = validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": A, **x} for x in scs]})
    sg, _ = resolve(p3, PP, total=6.5); contiguous(sg, 6.5)
# many anchors near the end of a short paragraph: every scene still has positive length inside the paragraph
p4 = validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": A, **x} for x in ({}, {"starts_at": "and the water"}, {"starts_at": "ran back"}, {"starts_at": "up again"}, {"starts_at": "again"})]})
sg, _ = resolve(p4, [{"start": 0, "end": 6.5, "words": words12(0)}], total=6.5); contiguous(sg, 6.5)
sg, _ = resolve(p4, [{"start": 0, "end": 1.0, "words": words12(0)}], total=1.0); contiguous(sg, 1.0)           # paragraph shorter than the minimum scene lengths
# the annotation phrase 'the water' occurs in scene 1 (word 1) AND scene 2 (word 7): a cue in scene 2 must start at the second one
p5 = validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": A}, {"paragraph": 1, "starts_at": "and the water", "asset": A,
        "annotations": [dict(kind="box", x=.1, y=.1, w=.2, h=.2, at="the water")]}]})
sg, w5 = resolve(p5, PP, total=6.5)
assert abs(sg[1].annotations[0]["t0"] - 3.5) < 1e-6 and not any("not found" in x for x in w5), (sg[1].annotations[0]["t0"], w5)      # word 7 starts at 3.5 s
try: validate("scene_plan", {"scenes": [{"paragraph": 1, "hold_s": 5}]})
except Exception as e: assert "hold_s" in str(e)
else: raise AssertionError("hold_s was removed: it never did anything")
print("timeline audit fixes ok")
