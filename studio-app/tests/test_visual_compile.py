import sys, os, json, copy, tempfile, subprocess, shutil; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import spec, timeline, store, assets
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
from studio.visual import beats as B, compile as C

HERE = os.path.dirname(os.path.abspath(__file__))
P1 = ("12:30 was the hour the crew met at St. Martin in Nîmes. [pause 1.5] They paid $5 for 1,000 stones. The water ran down the channel. "
      "The water ran down the hill, and the arches held it. Short one. Done.")
P2 = "The arches carried the water across the valley for centuries."
look = spec.ChannelLook()


def cand(n, host="upload.wikimedia.org", licence="PD", credit=""):
    return {"source": "wikimedia", "id": f"File:{n}.jpg", "url": f"https://{host}/{n}.jpg", "page_url": f"https://commons.wikimedia.org/wiki/File:{n}.jpg",
            "title": f"T{n}", "creator": "X", "licence": licence, "credit": credit, "date": "1900", "thumb": "https://x/t.jpg"}


def setup(texts):
    bs = B.split_beats(texts)
    words = {i: B.words_of(t) for i, t in enumerate(texts, 1)}
    cands = {str(b.id): [cand(f"{b.id}_{k}") for k in range(1, 4)] for b in bs}
    plan = {"beats": [{"beat": b.id, "sha": b.sha, "show": "picture", "queries": ["Pont du Gard"], "picks": [f"{b.id}.2"]} for b in bs]}
    return bs, words, cands, plan


def run(plan, bs, words, cands, lk=look):
    return C.compile_plan(spec.validate("visual_plan", plan), bs, words, cands, lk)


def blocks(pr): return [t for lv, t, _b in pr if lv == "block"]


# ---- end to end: split -> compile -> resolve: no "not found", every scene starts at its beat's first word
texts = [P1, P2]
bs, words, cands, plan = setup(texts)
plan["beats"][1]["picks"] = ["2.1", "2.3"]                                      # beat 2 gets two scenes spread over the beat
sp, pr = run(plan, bs, words, cands)
assert sp and not blocks(pr), pr
assert [s["starts_at"] == "" for s in sp["scenes"] if s["paragraph"] == 2] == [True]       # first scene of a paragraph never carries starts_at
assert sp["scenes"][0]["starts_at"] == "" and all(s["beat"] for s in sp["scenes"])
assert len([s for s in sp["scenes"] if s["beat"] == 2]) == 2
model = spec.validate("scene_plan", sp)
paras, t = [], 0.0
for i, text in enumerate(texts):
    ws = [[w[0], t + 0.3 + 0.5 * k, t + 0.3 + 0.5 * k + 0.4] for k, w in enumerate(words[i + 1])]
    paras.append({"index": i, "start": t, "end": ws[-1][2] + 0.5, "words": ws}); t = ws[-1][2] + 0.5
segs, warns = timeline.resolve(model, paras, look, total=t)
assert not [w for w in warns if "not found" in w], warns
first = {}
for sg in segs: first.setdefault(sg.scene, sg)
checked = 0
for n, sc in enumerate(model.scenes, 1):
    bt = bs[sc.beat - 1]
    if sc.starts_at and not (sc.beat == 2 and n == 3):                         # beat 2's second scene starts inside the beat (checked below)
        assert abs(first[n].start - paras[bt.paragraph - 1]["words"][bt.tok0][1]) < 1e-6, (n, sc.beat, first[n].start); checked += 1
    elif not sc.starts_at:
        assert first[n].start == paras[bt.paragraph - 1]["start"]
assert checked >= 3, checked
# the second scene of beat 2 starts on a word inside beat 2
inner = [s for s in model.scenes if s.beat == 2][1]
k = timeline.find_phrase(paras[0]["words"], inner.starts_at, 0)
assert bs[1].tok0 < k < bs[1].tok0 + bs[1].n_tok, k
# idempotent
assert run(plan, bs, words, cands)[0] == sp
# generated visuals: diagram from the shipped siphon spec, card
dg = json.load(open(os.path.join(HERE, "..", "studio", "diagrams", "siphon.json")))
p2 = copy.deepcopy(plan); p2["beats"][2] = {"beat": 3, "sha": bs[2].sha, "show": "diagram", "diagram": dg}
p2["beats"][3] = {"beat": 4, "sha": bs[3].sha, "show": "card", "card": {"title": "Nîmes", "text": "62 BCE"}}
sp2, pr2 = run(p2, bs, words, cands)
assert sp2 and [s["generated"]["kind"] for s in sp2["scenes"] if s["generated"]] == ["diagram", "text_card"], pr2
# ---- BLOCKS: nothing is produced
def blocked(mut, expect):
    p = copy.deepcopy(plan); mut(p)
    sp, pr = run(p, bs, words, cands)
    assert sp is None and any(expect in t for t in blocks(pr)), (expect, pr)
blocked(lambda p: p["beats"][0].update(sha="deadbeef"), "stale")
blocked(lambda p: p["beats"].pop(1), "no record")
blocked(lambda p: p["beats"][0].update(picks=["1.9"]), "out of range")
blocked(lambda p: p["beats"][0].update(picks=[]), "no pick")
blocked(lambda p: p["beats"][0].update(picks=["2.1"]), "belongs to beat 2")
blocked(lambda p: p["beats"].append({"beat": 99, "sha": "00000000", "show": "card", "card": {"title": "x"}}), "beat 99")
# search results are checked, not trusted: wrong host, disallowed licence, CC-BY without credit
for c, exp in ((cand("1_2", host="evil.example.com"), "does not belong"), (cand("1_2", licence="CC-BY"), "credit"), (cand("1_2", licence="CC-BY-SA"), "Input should be")):
    cc = copy.deepcopy(cands); cc["1"][1] = c
    sp, pr = run(plan, bs, words, cc); assert sp is None and any(exp in t for t in blocks(pr)), (exp, pr)
cc = copy.deepcopy(cands); cc["1"][1] = cand("1_2", licence="CC-BY", credit="Photo by X, CC BY")
assert run(plan, bs, words, cc)[0]
sp, pr = run(plan, bs, words, cands, spec.ChannelLook(licences=["CC0"])); assert sp is None and any("licence 'PD'" in t for t in blocks(pr))
# CC-BY credit survives into the scene; AI text never reaches the asset (extra keys in a candidate are dropped)
cc = copy.deepcopy(cands); cc["1"][1]["evil"] = "x"; cc["1"][1]["thumb"] = "https://z"
assert "evil" not in run(plan, bs, words, cc)[0]["scenes"][0]["asset"]
# ---- plan schema: unknown key, bad shapes, text screening, paste cap
def bad(rec, expect):
    try: spec.validate("visual_plan", {"beats": [rec]})
    except spec.SpecError as e: assert expect in str(e), (expect, str(e))
    else: raise AssertionError(rec)
ok = {"beat": 1, "sha": "abcdef01", "show": "picture", "queries": ["a"], "picks": []}
spec.validate("visual_plan", {"beats": [ok]})
bad({**ok, "extra": 1}, "Extra inputs"); bad({**ok, "queries": []}, "at least one query"); bad({**ok, "queries": ["x" * 81]}, "1-80")
bad({**ok, "picks": ["12"]}, "beat.image"); bad({**ok, "picks": ["1.1"] * 5}, "at most 4"); bad({**ok, "show": "card"}, "takes no queries")
bad({"beat": 1, "sha": "abcdef01", "show": "card", "card": {"title": "see www.x.com"}}, "links")
bad({"beat": 1, "sha": "abcdef01", "show": "card", "card": {"title": "a<b>"}}, "links")
bad({"beat": 1, "sha": "abcdef01", "show": "card", "card": {"title": "x" * 61}}, "at most 60")
bad({"beat": 1, "sha": "abcdef01", "show": "diagram", "diagram": {"nope": 1}}, "diagram")
d2 = copy.deepcopy(dg); d2["title"] = "mail me@x.com"
bad({"beat": 1, "sha": "abcdef01", "show": "diagram", "diagram": d2}, "links")
try: spec.parse_paste(" " * (spec.MAX_PASTE + 1), "visual_plan")
except spec.SpecError as e: assert "limit" in str(e)
else: raise AssertionError
assert "visual_plan" in spec.all_docs() and "picks" in spec.docs("visual_plan")

# ---- Session: compile, refuse while busy, previous plan kept, demo script end to end
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def aligner(path, ws): return [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
demo = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
S.new_video("History", 3, "Demo", demo, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
dbs = S.beats()
assert [b.id for b in dbs] == [1, 2, 3, 4, 5, 6]
try: S.compile_visuals()
except ValueError as e: assert "no visual_plan" in str(e)
else: raise AssertionError
dc = {str(b.id): [cand(f"d{b.id}_{k}") for k in range(1, 4)] for b in dbs}
S.save_candidates(dc)
assert json.load(open(os.path.join(S.dir, "visual", "candidates.json")))["3"][0]["id"] == "File:d3_1.jpg"
dplan = {"beats": [{"beat": b.id, "sha": b.sha, "show": "picture", "queries": ["aqueduct"], "picks": [f"{b.id}.1"]} for b in dbs]}
dplan["beats"][4] = {"beat": 5, "sha": dbs[4].sha, "show": "diagram", "diagram": dg}
r = S.apply_paste(json.dumps({"section": "visual_plan", "name": "", "data": dplan})); assert r == ["visual_plan: applied"]
assert "visual_plan" in json.load(open(os.path.join(S.dir, "sections.json")))
res = S.compile_visuals()
assert res["written"] and res["scenes"] == 6 and not os.path.exists(os.path.join(S.dir, "visual", "scene_plan.prev.json")), res
plan1 = S.get("scene_plan").model_dump()
assert [sc["paragraph"] for sc in plan1["scenes"]] == [1, 2, 3, 4, 5, 6] and plan1["scenes"][4]["generated"]["kind"] == "diagram"
S.compile_visuals()                                                              # twice: same scene plan, previous one saved
assert S.get("scene_plan").model_dump() == plan1
assert json.load(open(os.path.join(S.dir, "visual", "scene_plan.prev.json"))) == plan1
# a stale record blocks and changes nothing
S.set_section("script", spec.validate("script", {"title": "Demo", "paragraphs": [demo[0] + " Really."] + demo[1:]}))
res = S.compile_visuals()
assert not res["written"] and any("stale" in t for lv, t, _b in res["problems"]) and S.get("scene_plan").model_dump() == plan1
# refused while a render or the engine runs
S._rt = type("T", (), {"is_alive": lambda self: True})()
try: S.compile_visuals()
except ValueError as e: assert "render is running" in str(e)
else: raise AssertionError
S._rt = None
S.engine.state = "running"
try: S.compile_visuals()
except ValueError as e: assert "voice generation is running" in str(e)
else: raise AssertionError
S.engine.state = "idle"
print("visual compile: ok")
