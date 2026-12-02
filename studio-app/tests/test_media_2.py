"""M2 (spec / compile / timeline / check_ready / package): show 'media' records, Scene.media, claim, shot-length policy, blockers. No rendering here (see test_media_2_render.py)."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import media as M, spec, timeline, visuals_ctl as V
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
from studio.visual import beats as B, compile as C

def bad(model, section, data, part):
    try: spec.validate(section, data)
    except spec.SpecError as e: assert part in str(e.errors), (part, e.errors); return
    raise AssertionError("accepted " + str(data))
sha = "a" * 8
# ---- visual_plan records
ok = spec.validate("visual_plan", {"beats": [{"beat": 1, "sha": sha, "show": "media", "media_id": "m3", "media_in_s": 1.5, "media_mode": "loop", "media_fit": "fill", "claim": "legend"}]}).beats[0]
assert (ok.media_id, ok.media_in_s, ok.media_mode, ok.media_fit, ok.claim) == ("m3", 1.5, "loop", "fill", "legend")
bad(0, "visual_plan", {"beats": [{"beat": 1, "sha": sha, "show": "media"}]}, "needs media_id")
bad(0, "visual_plan", {"beats": [{"beat": 1, "sha": sha, "show": "media", "media_id": "m1", "queries": ["x"]}]}, "takes no queries")
bad(0, "visual_plan", {"beats": [{"beat": 1, "sha": sha, "show": "media", "media_id": "../etc"}]}, "media_id")
bad(0, "visual_plan", {"beats": [{"beat": 1, "sha": sha, "show": "picture", "queries": ["x"], "media_id": "m1"}]}, "takes no media_id")
bad(0, "visual_plan", {"beats": [{"beat": 1, "sha": sha, "show": "media", "media_id": "m1", "claim": "proven"}]}, "claim")
assert "media_id" in spec.docs("visual_plan") and "default [] " not in spec.docs("visual_plan").split("media_id")[1].split("\n")[0]
# ---- scene_plan: media is exclusive with asset / generated; crop and annotations are allowed (they work on media pictures)
spec.validate("scene_plan", {"scenes": [{"paragraph": 1, "media": {"id": "m1", "mode": "slow", "fit": "fit", "in_s": 2}}]})
bad(0, "scene_plan", {"scenes": [{"paragraph": 1, "media": {"id": "m1"}, "generated": {"kind": "text_card", "title": "t"}}]}, "not several")
bad(0, "scene_plan", {"scenes": [{"paragraph": 1, "media": {"id": "bad id"}}]}, "media")

# ---- compile: a media record becomes a media scene with the claim; a missing id blocks with the beat
texts = ["The arches carried the water across the valley for centuries.", "The channel ran on below the hill, and the crew checked it twice a year."]
bs = B.split_beats(texts); words = {i: B.words_of(t) for i, t in enumerate(texts, 1)}
def plan(*recs): return spec.validate("visual_plan", {"beats": list(recs)})
r = lambda b, **kw: {"beat": b.id, "sha": b.sha, **kw}
look = spec.ChannelLook()
sp, pr = C.compile_plan(plan(r(bs[0], show="media", media_id="m1", claim="disputed", media_mode="slow"), r(bs[1], show="card", card={"title": "T", "text": "x"})), bs, words, {}, look, media={"m1": {"id": "m1"}})
assert sp and [(s.get("media") or {}).get("id") for s in sp["scenes"]] == ["m1", None] and sp["scenes"][0]["claim"] == "disputed" and sp["scenes"][0]["media"]["mode"] == "slow" and sp["scenes"][1]["claim"] is None, sp
sp, pr = C.compile_plan(plan(r(bs[0], show="media", media_id="m9"), r(bs[1], show="card", card={"title": "T", "text": "x"})), bs, words, {}, look, media={"m1": {}})
assert sp is None and any(p.level == "block" and p.beat == bs[0].id and "media m9 does not exist" in p.text for p in pr), pr
sp, pr = C.compile_plan(plan(r(bs[0], show="media", media_id="m1"), r(bs[1], show="media", media_id="m1")), bs, words, {}, look)            # no registry passed: still a block, not a crash
assert sp is None and len(pr) == 2

# ---- shot-length policy (pure)
P = M.shot_policy
assert P(10, 4, None, "video") == {"speed": 1.0, "loop": False, "hold": False, "note": ""}                                   # long enough: trim
assert P(3.4, 4, None, "video")["speed"] == 0.85 and not P(3.4, 4, None, "video")["hold"] and "slowed to 85%" in P(3.4, 4, None, "video")["note"]   # within 20 % short: slowed
h = P(3.0, 7.0, None, "video"); assert h["hold"] and h["speed"] == 1.0 and h["note"] == "clip 3.0 s, shot 7.0 s: the last frame holds for 4.0 s", h        # the message from the brief
assert P(3.0, 7.0, None, "gif")["loop"] and "plays again" in P(3.0, 7.0, None, "gif")["note"]                                  # GIF default: loop
assert P(3.0, 7.0, "loop", "video")["loop"] and not P(3.0, 7.0, "hold", "gif")["loop"] and P(3.0, 7.0, "hold", "gif")["hold"]
s = P(3.0, 4.0, "slow", "video"); assert s["speed"] == 0.75 and not s["hold"]
s = P(1.0, 4.0, "slow", "video"); assert s["speed"] == 0.5 and s["hold"] and "then the last frame holds" in s["note"]          # slow stops at 0.5x
assert P(0, 3, None, "video")["hold"]                                                                                          # an empty remainder (in-point at the end) holds, never divides by zero
assert M.source_seconds({"kind": "image"}, 5) == float("inf") and M.source_seconds({"kind": "video", "probe": {"duration": 10}}, 4) == 6 and M.source_seconds({"kind": "video", "probe": {"duration": 3}}, 4) == 0

# ---- timeline: Seg carries media and claim; clips are never auto-split; warnings say what will happen
paras = [{"index": 0, "start": 0.0, "end": 20.0, "words": [[w, i * 0.4, i * 0.4 + 0.3] for i, w in enumerate("the arches carried the water across the valley for centuries".split())]}]
reg = {"m1": {"id": "m1", "kind": "video", "probe": {"duration": 3.0}}, "m2": {"id": "m2", "kind": "image", "probe": {}}, "m3": {"id": "m3", "kind": "gif", "probe": {"duration": 1.0}}}
def tl(scenes, media=reg): return timeline.resolve(spec.validate("scene_plan", {"scenes": scenes}), paras, look, total=20.0, media=media)
segs, warns = tl([{"paragraph": 1, "media": {"id": "m1"}, "claim": "legend"}])
assert len(segs) == 1 and segs[0].media["id"] == "m1" and segs[0].claim == "legend" and segs[0].asset is None, segs          # 20 s on one clip: NOT split into generic crops
assert any("clip 3.0 s, shot 20.0 s: the last frame holds for 17.0 s" in w for w in warns) and not any("placeholder" in w for w in warns), warns
segs, warns = tl([{"paragraph": 1, "media": {"id": "m3"}}]); assert any("plays again" in w for w in warns)
segs, warns = tl([{"paragraph": 1, "media": {"id": "m1", "in_s": 2.5}, "annotations": [{"kind": "check", "x": 0.5, "y": 0.5}]}]); assert any("annotations are not supported on video" in w for w in warns), warns
segs, warns = tl([{"paragraph": 1, "media": {"id": "m2"}, "annotations": [{"kind": "check", "x": 0.5, "y": 0.5}]}]); assert not any("annotation" in w for w in warns), warns     # a media PICTURE can be annotated
segs, warns = tl([{"paragraph": 1, "media": {"id": "m1"}, "crop": {"x": 0, "y": 0, "w": 0.5, "h": 0.5}}]); assert any("crop is ignored on a video" in w for w in warns)
segs, warns = tl([{"paragraph": 1, "media": {"id": "m7"}}]); assert any("media m7 is not in this video's media list" in w for w in warns)
segs, warns = tl([{"paragraph": 1, "media": {"id": "m2"}, "starts_at": ""}, {"paragraph": 1, "starts_at": "water", "media": {"id": "m2"}}]); assert any("repeats the image of scene 1" in w for w in warns), warns
segs, warns = tl([{"paragraph": 1, "media": {"id": "m2"}}, {"paragraph": 1, "starts_at": "water", "media": {"id": "m2", "in_s": 1}}]); assert not any("repeats" in w for w in warns)        # a different in-point is a different shot

# ---- Session: registry feeds compile / timeline; check_ready blockers; review.json; package note
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda path, ws: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
S = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
S.new_video("History", 1, "V1", texts, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
bs = S.beats(); src = tempfile.mkdtemp()
e1 = S.import_media(F.mp4(src, "a.mp4", t=2))                          # no origin / ai_class yet
e2 = S.import_media(F.png(src), origin="ai_flow", ai_class="photoreal", tool_note="Flow")
assert e2["label"] == "AI illustration"
def apply(*recs): return V.apply_plan(S, json.dumps({"beats": list(recs)}))[0]
rec = lambda b, **kw: {"beat": b.id, "sha": b.sha, **kw}
assert apply(rec(bs[0], show="media", media_id=e1["id"]), rec(bs[1], show="media", media_id=e2["id"], claim="speculation")).level == "ok"
st = S.beat_states(); assert all(v.state == "ok" and v.detail == "your media" for v in st.values()), st
res = S.compile_visuals(); assert res["written"] and not res["draft"], res
assert [sc.media.id for sc in S.get("scene_plan").scenes] == [e1["id"], e2["id"]] and S.get("scene_plan").scenes[1].claim == "speculation"
def blockers(): return S.media_blockers(S.get("scene_plan"))
b = blockers(); assert len(b) == 1 and f"media {e1['id']}: choose where it comes from" in b[0], b
assert any(lv == "block" and "choose where it comes from" in t for lv, t in S.check_ready()), S.check_ready()                  # surfaces in the checklist and blocks the render
S.media().update(e1["id"], origin="ai_flow", ai_class="photoreal"); b = blockers(); assert b == [], b                          # photoreal video: default label "AI-generated video"
S.media().update(e2["id"], label=""); b = blockers(); assert len(b) == 1 and f"media {e2['id']} is photoreal AI: give it an on-screen label" in b[0], b
S.set_no_label(e2["id"]); assert blockers() == [] and S.review()["no_label"] == [e2["id"]]                                          # the explicit tick (app-only review.json)
assert json.loads(open(os.path.join(S.dir, "review.json")).read()) == {"no_label": [e2["id"]]}
S.set_no_label(e2["id"], False); assert len(blockers()) == 1
S.media().update(e2["id"], label="Dramatisation"); assert blockers() == []
os.remove(os.path.join(S.dir, e1["file"])); b = blockers(); assert len(b) == 1 and "is missing from the project" in b[0]
try: S.set_no_label("m99"); raise AssertionError
except ValueError as ex: assert "no media m99" in str(ex)
# render info: labels are read at render time (editing one needs no recompile); AI flag drives the description line
ri = S.render_media(S.get("scene_plan")); assert ri[e2["id"]]["label"] == "Dramatisation" and ri[e1["id"]]["kind"] == "video" and ri[e1["id"]]["ai"] is True and os.path.isabs(ri[e2["id"]]["path"])
# package: the AI line only when AI media is used; credits unchanged (media has none)
S.apply_paste(json.dumps({"section": "package", "data": {"title": "T", "description": "Intro text.", "tags": ["a"]}}))
d = S.package_text()["description"]; assert "Some visuals are AI-generated." in d and d.index("Some visuals") < d.index("Intro text.") + 200
S.media().update(e1["id"], origin="own", ai_class="none"); S.media().update(e2["id"], origin="own", ai_class="none", label="")
assert "AI-generated" not in S.package_text()["description"] and S.credit_entries() == [] and not S.uses_ai_media()
print("test_media_2 OK")
