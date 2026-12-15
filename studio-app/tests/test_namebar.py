"""Name bar (lower third) on a beat, the way the Scenes page sets it: saved on any kind of beat (no media needed), kept when the picture is replaced or the
beat becomes a card, removed by an empty big line, rejected without a big line, and compiled onto the beat's FIRST scene only. Real Session, no browser."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import scenes_api as A, media_api as MA
from studio.visual import compile as VC
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda path, ws: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
S.new_video("History", 1, "V1", ["Constantinople fell in May 1453 after a long siege.", "The walls had stood for a thousand years."], "narrator",
            settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
I = [b.id for b in S.beats()]
act = lambda a: A.act(S, root, a)
n = 0
def ok(cond, what):
    global n; assert cond, what; n += 1

st = act({"op": "state"}); json.dumps(st)
ok(st["beats"][0]["lower_third"] is None, "no bar by default")
q = act({"op": "lower_third", "beat": I[0], "title": "  Constantinople ", "subtitle": "May 1453"})
ok(q["ok"] and q["beat"]["lower_third"] == {"title": "Constantinople", "subtitle": "May 1453"}, f"saved on a beat with no media, trimmed: {q}")
ok(act({"op": "lower_third", "beat": I[1], "title": "", "subtitle": "only small"})["ok"] is False, "small line without a big line is refused")
ok(act({"op": "lower_third", "beat": I[1], "title": "x" * 49})["ok"] is False, "over 48 characters is refused")
ok(act({"op": "state"})["beats"][1]["lower_third"] is None, "a refused save changes nothing")

# kept when the visual changes (it belongs to the words): media dropped, then turned into a card
up = MA.upload_root(); os.makedirs(up, exist_ok=True); src = tempfile.mkdtemp(dir=up)
q = act({"op": "drop", "beat": I[0], "path": F.png(src, "a.png", "1920x1080"), "name": "a.png"})
ok(q["ok"] and q["beat"]["lower_third"]["title"] == "Constantinople", "kept when media is attached")
S.set_beat_card(I[0], "The fall")
ok(act({"op": "state"})["beats"][0]["lower_third"]["title"] == "Constantinople", "kept when the beat becomes a card")
S.set_beat_card(I[1], "The walls")

# compile: only the first scene of the beat carries it
plan = S.sections["visual_plan"]
recs = plan.model_dump(exclude_none=True)["beats"]
ok(recs[0]["lower_third"] == {"title": "Constantinople", "subtitle": "May 1453"}, "stored in the visual plan")
# compile: two picks on one beat -> two scenes, the bar only on the first
from studio import spec
from studio.visual import beats as B
texts = ["The great walls of Constantinople were breached on the twenty ninth of May after weeks of cannon fire from the hills.", "The city became the new capital."]
bs = B.split_beats(texts); words = {i: B.words_of(t) for i, t in enumerate(texts, 1)}
cand = lambda k: {"source": "wikimedia", "id": f"File:{k}.jpg", "url": f"https://upload.wikimedia.org/{k}.jpg", "page_url": f"https://commons.wikimedia.org/wiki/File:{k}.jpg",
                  "title": "T", "creator": "X", "licence": "PD", "credit": "", "date": "1900", "thumb": "https://x/t.jpg"}
cands = {str(b.id): [cand(f"{b.id}_{k}") for k in range(1, 4)] for b in bs}
vp = {"beats": [{"beat": b.id, "sha": b.sha, "show": "picture", "queries": ["walls"], "picks": [f"{b.id}.1", f"{b.id}.2"] if b.id == bs[0].id else [f"{b.id}.1"],
                 **({"lower_third": {"title": "Constantinople", "subtitle": "May 1453"}} if b.id == bs[0].id else {})} for b in bs]}
sp, probs = VC.compile_plan(spec.validate("visual_plan", vp), bs, words, cands, spec.validate("channel_look", {}))
ok(sp is not None, f"compiles: {[p.text for p in probs]}")
first = [sc for sc in sp["scenes"] if sc["beat"] == bs[0].id]
ok(len(first) == 2 and first[0]["lower_third"]["title"] == "Constantinople" and first[0]["lower_third"]["start_s"] == 0.6 and first[1].get("lower_third") is None,
   f"bar on the first scene only, spec defaults filled: {[sc.get('lower_third') for sc in first]}")
ok(all(sc.get("lower_third") is None for sc in sp["scenes"] if sc["beat"] != bs[0].id), "other beats have none")

q = act({"op": "lower_third", "beat": I[0], "title": "", "subtitle": ""})
ok(q["ok"] and q["beat"]["lower_third"] is None and "lower_third" not in S.sections["visual_plan"].model_dump(exclude_none=True)["beats"][0], "empty big line removes it")
print(f"name bar OK ({n} checks)")
