import sys, os, json, copy, tempfile, subprocess, threading, io, contextlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from PIL import Image
from studio import spec, timeline, store, assets, finder, diagram_schema
import studio.session as SM
import studio.render as RM
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
from studio.visual import beats as B, compile as C

HERE = os.path.dirname(os.path.abspath(__file__))
CONTACT = "tester-contact@example.invalid"                                      # a fake address: the real one must never appear in tests or code
OLD_UA = dict(assets.UA)

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def aligner(path, ws): return [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
class Rec:
    def __init__(self): self.pending, self.state, self.got = [], "ok", []
    def enqueue(self, rel): self.got.append(rel)
SET = {"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
DG = json.load(open(os.path.join(HERE, "..", "studio", "diagrams", "siphon.json")))
COL = {1: (220, 30, 30), 4: (30, 200, 30), 5: (30, 30, 220), 6: (220, 220, 30), 7: (200, 30, 200)}      # picture colour by beat id


def cand(b, k=1, **kw):
    return {"source": "wikimedia", "id": f"File:c{b}_{k}.jpg", "url": f"https://upload.wikimedia.org/c{b}_{k}.jpg", "page_url": "https://commons.wikimedia.org/wiki/File:x.jpg",
            "title": f"T{b}", "creator": "X", "licence": "PD", "credit": "", "thumb": "https://x/t.jpg", **kw}

def fake_fetch(a, folder, **k):                                                  # a solid-colour picture per candidate: the colour tells which scene is on screen
    os.makedirs(folder, exist_ok=True)
    b = int(a["id"].split("File:c")[1].split("_")[0]); p = os.path.join(folder, a["id"].replace(":", "_"))
    Image.new("RGB", (1600, 900), COL.get(b, (90, 90, 90))).save(p, "JPEG"); return p
assets.fetch = fake_fetch

def mk(texts, n, sync=None):
    S = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner, sync))
    S.new_video("History", n, f"V{n}", texts, "narrator", settings=SET); return S

def pic_plan(S, extra=None):
    bs = S.beats(); S.save_candidates({str(b.id): [cand(b.id, k) for k in (1, 2, 3)] for b in bs})
    recs = {b.id: {"beat": b.id, "sha": b.sha, "show": "picture", "queries": ["q"], "picks": [f"{b.id}.1"]} for b in bs}
    recs.update(extra or {})
    return {"beats": [recs[b.id] for b in bs]}

def paste(S, plan): return S.apply_paste(json.dumps({"section": "visual_plan", "name": "", "data": plan}))

# ======== A1 persistence, dropped section, Drive sync
rec = Rec(); S = mk(DEMO, 1, rec)
plan = pic_plan(S); paste(S, plan)
assert "visual/candidates.json" in rec.got and "sections.json" in rec.got, rec.got
assert S.compile_visuals()["written"]
S.compile_visuals(); assert "visual/scene_plan.prev.json" in rec.got, rec.got
S2 = Session(S.root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S2.open_video("History", 1, "V1")
assert S2.sections["visual_plan"] == S.sections["visual_plan"] and S2.get("scene_plan") == S.get("scene_plan") and not S2.dropped
assert S2.compile_visuals()["written"]                                           # candidates.json came back from disk too
sp = os.path.join(S.dir, "sections.json"); raw = json.load(open(sp)); raw["visual_plan"] = {"beats": [{"beat": 1, "bogus": 1}]}; json.dump(raw, open(sp, "w"))
S3 = Session(S.root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S3.open_video("History", 1, "V1")
assert S3.dropped == ["visual_plan"] and "visual_plan" not in S3.sections and "scene_plan" in S3.sections
try: S3.compile_visuals()
except ValueError as e: assert "no visual_plan" in str(e)
else: raise AssertionError
S3.apply_paste(json.dumps({"section": "render", "data": {}}))                    # saving another section keeps the untrusted raw text
assert json.load(open(sp))["visual_plan"] == {"beats": [{"beat": 1, "bogus": 1}]}
paste(S3, plan); assert not S3.dropped and json.load(open(sp))["visual_plan"]["beats"][0]["beat"] == 1
print("A1 ok")

# ======== A2 docs
d = spec.docs("visual_plan")
assert "DIAGRAMS" in d and diagram_schema.instructions()[:60] in d and "picks" in d and "RULES FOR THE AI" in d and "visual_plan" in spec.all_docs()
# ======== B1 beats table in the session docs
tab = S.beats_table().splitlines()
assert tab[0] == "id | paragraph | sha | est_s | text" and len(tab) == 7, tab
b3 = S.beats()[2]; assert tab[3] == f"{b3.id} | {b3.paragraph} | {b3.sha} | {b3.est_s} | {b3.text}", tab[3]
assert tab[3] in S.docs("visual_plan") and "BEATS" in S.docs("visual_plan") and "BEATS" not in S.docs("scene_plan")
print("A2/B1 ok")

# ======== A3 end to end: voice, plan (picture + diagram + card), compile, 480p draft, check the frame at each scene start
texts = DEMO[:3] + [DEMO[3] + " The water pressure pushed it back up the far side of the valley again."] + DEMO[4:]
S = mk(texts, 2); bs = S.beats()
assert len(bs) == 7 and [b.paragraph for b in bs] == [1, 2, 3, 4, 4, 5, 6] and bs[4].tok0 > 0
S.engine.start(); S.engine.join(60); assert S.engine.snapshot()["state"] == "done"
plan = pic_plan(S, {2: {"beat": 2, "sha": bs[1].sha, "show": "diagram", "diagram": DG},
                    3: {"beat": 3, "sha": bs[2].sha, "show": "card", "card": {"title": "Nîmes", "text": "62 BCE"}}})
paste(S, plan); res = S.compile_visuals(); assert res["written"] and res["scenes"] == 7, res
S.apply_paste(json.dumps({"section": "render", "data": {"burn_captions": False}}))
st = S.render("draft", blocking=True); assert st["state"] == "done", st
segs, warns = S.timeline(); spans = S.engine.paragraph_spans()
assert not [w for w in warns if "not found" in w], warns
def frame(t):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", st["out"], "-frames:v", "1", "-vf", "crop=24:24:6:200,scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).astype(int)
def which(t):
    px = frame(t); os.environ.get('DBG') and print('px', round(t, 2), px)
    near = [k for k, c in COL.items() if np.abs(px - np.array(c)).max() < 45]
    return near[0] if near else ("card" if px.max() < 60 else "diagram" if px.min() > 150 else "?")
first = {}
for sg in segs: first.setdefault(sg.scene, sg)
for n, sc in enumerate(S.get("scene_plan").scenes, 1):
    b = bs[sc.beat - 1]; sp_ = spans[b.paragraph - 1]
    want = sp_["start"] if not sc.starts_at else sp_["words"][b.tok0][1]
    assert abs(first[n].start - want) < 0.02, (n, first[n].start, want)           # scene starts at its beat's first word
    exp = COL and ("diagram" if b.id == 2 else "card" if b.id == 3 else b.id)
    assert which(want + 0.25) == exp, (b.id, which(want + 0.25), exp)             # and that visual is what is on screen
    if n > 1: assert which(want - 0.25) != exp, (b.id, "previous visual still there before the start")
print("A3 ok")

# ======== A4 edge cases (compile + timeline.resolve on word lists built from the script)
look = spec.ChannelLook()
def resolve_scenes(texts, show=None):
    bs = B.split_beats(texts); words = {i: B.words_of(t) for i, t in enumerate(texts, 1)}
    cands = {str(b.id): [cand(b.id)] for b in bs}
    plan = spec.validate("visual_plan", {"beats": [{"beat": b.id, "sha": b.sha, "show": "picture", "queries": ["q"], "picks": [f"{b.id}.1"]} for b in bs]})
    sp, pr = C.compile_plan(plan, bs, words, cands, look)
    if sp is None: return bs, None, pr
    paras = []; t = 0.0
    for i, w in enumerate(words.values()):
        ws = [[x[0], t + 0.3 + 0.5 * k, t + 0.8 + 0.5 * k] for k, x in enumerate(w)]; paras.append({"index": i, "start": t, "end": (ws[-1][2] if ws else t + 1) + 0.5, "words": ws}); t = paras[-1]["end"]
    segs, warns = timeline.resolve(spec.validate("scene_plan", sp), paras, look, total=t)
    assert not [w for w in warns if "not found" in w], warns
    out = {}
    for sg in segs: out.setdefault(sg.scene, sg)
    return bs, [(sc, out[n].start, paras[sc["paragraph"] - 1]) for n, sc in enumerate(sp["scenes"], 1)], pr
# a beat that starts with a digit
bs_, sc_, _ = resolve_scenes(["The crew arrived early in the morning of that day. 1,000 men built the arches in Nîmes before the winter ended."])
assert len(bs_) == 2 and sc_[1][0]["starts_at"].startswith("1,000") and abs(sc_[1][1] - sc_[1][2]["words"][bs_[1].tok0][1]) < 1e-6
# two identical sentences in one paragraph: placeable when text follows, warned (approximate timing) when they end the paragraph
S1 = "The water ran down the long channel to the city."
bs_, sc_, _ = resolve_scenes([S1 + " " + S1 + " Then it stopped at the old gate in the wall."])
assert len(bs_) == 3 and bs_[0].sha == bs_[1].sha and abs(sc_[1][1] - sc_[1][2]["words"][bs_[1].tok0][1]) < 1e-6
bs_, sc_, pr = resolve_scenes([S1 + " " + S1])
assert sc_ and [x[0]["starts_at"] for x in sc_] == ["", ""] and any(lv == "warn" and "approximate" in t for lv, t, _b in pr), pr   # no unique phrase: evenly spaced, with a warning
assert sc_[1][1] > sc_[0][1]
# a paragraph that is only a pause marker: one empty beat, still gets a scene
bs_, sc_, pr = resolve_scenes(["The arches carried the water across the valley.", "[pause 2]", "The channel ran on below the hill."])
assert [b.n_tok for b in bs_] == [8, 0, 7] and bs_[1].text == "" and [s[0]["paragraph"] for s in sc_] == [1, 2, 3], (bs_, pr)
# pronunciation changed after planning: sha changes, the beat blocks, the scene plan stays
S = mk(["Rome built the arches across the valley in a few years.", "The water ran down the channel to the city."], 3)
paste(S, pic_plan(S)); assert S.compile_visuals()["written"]; before = S.get("scene_plan").model_dump(); old = S.beats()
S.engine.set_auto_pronunciations({"Rome": "Roam"}); new = S.beats()
assert new[0].sha != old[0].sha and new[1].sha == old[1].sha
res = S.compile_visuals(); assert not res["written"] and any("beat 1: stale" in t for lv, t, _b in res["problems"]) and S.get("scene_plan").model_dump() == before
# a script edit that changes the beat count
S = mk(["Rome built the arches across the valley in a few years.", "The water ran down the channel to the city."], 4)
paste(S, pic_plan(S)); assert S.compile_visuals()["written"]; before = S.get("scene_plan").model_dump()
S.set_section("script", spec.validate("script", {"title": "t", "paragraphs": ["Rome built the arches across the valley in a few years.", "The water ran down the channel to the city. It reached the market square before the sun was fully up."]}))
assert len(S.beats()) == 3
res = S.compile_visuals(); assert not res["written"] and any("beat 3: no record" in t for lv, t, _b in res["problems"]) and S.get("scene_plan").model_dump() == before
print("A4 ok")

# ======== compile refused during a real render; B3 the render works from ONE snapshot of the plan
S = mk(["Hello there world, this is a test.", "The Romans chose to build, and the arches carried water."], 5)
S.engine.start(); S.engine.join(60)
def asset(n): return {"source": "wikimedia", "id": f"File:c{n}_1.jpg", "url": f"https://upload.wikimedia.org/c{n}_1.jpg", "licence": "PD"}
planA = spec.validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": asset(1)}, {"paragraph": 2, "asset": asset(4)}]})
planB = spec.validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": asset(5)}]})
S.set_section("scene_plan", planA)
go, seen, orig_render = threading.Event(), {}, RM.render
def stub(segs, wav, ass, out, rs, paths, **k):
    seen["segs"], seen["paths"] = segs, paths; go.wait(20)
    assert all(sg.scene in paths for sg in segs if sg.asset), ("plan changed between timeline and image fetch", [sg.scene for sg in segs], list(paths))
RM.render = stub
orig_tl = S.timeline
def tl(*a, **k):
    r = orig_tl(*a, **k)
    if threading.current_thread() is S._rt: S.sections["scene_plan"] = planB    # a compile landing between the two reads
    return r
S.timeline = tl
S.render("draft")
try: S.compile_visuals()
except ValueError as e: assert "render is running" in str(e)
else: raise AssertionError
go.set(); S._rt.join(30); RM.render = orig_render
assert S.render_state["state"] == "done", S.render_state
print("render snapshot ok")

# ======== B2 search_visuals: queries -> candidates.json + sheets (not synced); contact only in the User-Agent
rec = Rec(); S = mk(DEMO, 6, rec); bs = S.beats()
calls = []
contacts = []
def fake_search(q, n=12, get=None): calls.append(q); contacts.append(get.contact); return [cand(len(calls), k, id=f"File:c{len(calls)}_{k}.jpg", title=f"{q} {k}") for k in (1, 2, 3)]
assets.SEARCHERS = {"wikimedia": fake_search, "cleveland": lambda q, n=12, get=None: []}
finder._thumb = lambda *a, **k: None
recs = {b.id: {"beat": b.id, "sha": b.sha, "show": "picture", "queries": [f"query {b.id}"]} for b in bs}
recs[2] = {"beat": 2, "sha": bs[1].sha, "show": "card", "card": {"title": "x"}}
recs[3] = {**recs[3], "picks": ["3.1"]}                                           # already picked: its candidates must not be reshuffled
paste(S, {"beats": [recs[b.id] for b in bs]})
S.save_candidates({"3": [cand(3, 1)]})
sf = os.path.join(S.root, "settings.json"); json.dump({"wikimedia_contact": CONTACT}, open(sf, "w")); SM.SETTINGS_FILE = os.path.join(S.root, "nope.json")   # found via the shared folder
buf = io.StringIO()
with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
    res = S.search_visuals()
assert CONTACT not in json.dumps(res, default=str) and CONTACT not in buf.getvalue() and not res["warnings"], res
assert set(contacts) == {CONTACT} and assets.UA == OLD_UA, "the Client carries the contact; the global UA is untouched"
assert sorted(calls) == [f"query {i}" for i in (1, 4, 5, 6)], calls               # not the card, not the already-picked beat
c = json.load(open(os.path.join(S.dir, "visual", "candidates.json")))
assert sorted(c) == ["1", "3", "4", "5", "6"] and c["3"][0]["id"] == "File:c3_1.jpg" and len(c["1"]) == 3
assert all(os.path.exists(os.path.join(S.dir, "visual", "sheets", f"contact_{i}.png")) for i in (1, 4, 5, 6))
assert "visual/candidates.json" in rec.got and not any("sheets" in r for r in rec.got), rec.got
mt = json.load(open(os.path.join(S.dir, "visual", "search_meta.json")))                  # A2: written at search end, synced, no address in it
assert sorted(mt["beats"], key=int) == ["1", "4", "5", "6"] and mt["beats"]["1"] == bs[0].sha and "visual/search_meta.json" in rec.got and CONTACT not in json.dumps(mt), mt
assert not os.path.exists(os.path.join(S.dir, "visual", "sheets", "candidates.json"))   # finder.run's stray file is gone
# no settings anywhere: generic User-Agent and a warning (that never contains an address)
os.unlink(sf); contacts.clear(); S.save_candidates({})
res = S.search_visuals(); assert any("wikimedia_contact" in w for w in res["warnings"]) and set(contacts) == {None}, res
print("B2 ok")

# ======== licence/source re-checked at fetch and in check_ready (channel_look can change after the plan was written)
S = mk(["Hello there world, this is a test.", "The Romans chose to build, and the arches carried water."], 7)
S.engine.start(); S.engine.join(60)
S.set_section("scene_plan", spec.validate("scene_plan", {"scenes": [{"paragraph": 1, "asset": asset(1)}, {"paragraph": 2, "asset": asset(4)}]}))
fetched = []; _f = assets.fetch; assets.fetch = lambda a, folder, **k: (fetched.append(a["id"]), _f(a, folder))[1]
assert not [t for lv, t in S.check_ready() if "no longer allowed" in t] and S.fetch_images()[2] == [] and len(fetched) == 2
S.apply_paste(json.dumps({"section": "channel_look", "data": {"sources": ["cleveland"]}})); fetched.clear()
assert any(lv == "block" and "scene 1: source 'wikimedia' is no longer allowed" in t for lv, t in S.check_ready())
paths, _, probs = S.fetch_images(); assert not paths and fetched == [] and len(probs) == 2, (paths, probs)
try: S.render("draft")
except ValueError as e: assert "cannot render" in str(e) and "no longer allowed" in str(e)
else: raise AssertionError
S.apply_paste(json.dumps({"section": "channel_look", "data": {"licences": ["CC0"]}}))
S.apply_paste(json.dumps({"section": "channel_look", "data": {"sources": ["wikimedia"], "licences": ["CC0"]}}))
assert any("licence 'PD' is no longer allowed" in t for lv, t in S.check_ready() if lv == "block")
S.apply_paste(json.dumps({"section": "channel_look", "data": {}})); assert not [t for lv, t in S.check_ready() if "no longer allowed" in t]
assets.fetch = _f
print("licence recheck ok")
