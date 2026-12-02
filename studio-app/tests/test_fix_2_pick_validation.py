"""BUG-3: a pick that compile would reject is refused at pick time with the reason, and the picks state / chip / checklist never say 'ok / all picked' for it."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import visuals_ctl as V
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
from studio.visual import state as ST

HERE = os.path.dirname(os.path.abspath(__file__))
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def aligner(path, ws): return [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
S = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S.new_video("History", 1, "V1", DEMO, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
bs = S.beats(); I = [b.id for b in bs]
def cand(b, k, **kw): return {"source": "wikimedia", "id": f"File:c{b}_{k}.jpg", "url": f"https://upload.wikimedia.org/c{b}_{k}.jpg", "page_url": "https://commons.wikimedia.org/wiki/File:x.jpg",
                              "title": f"T{b}", "creator": "Ann", "licence": "PD", "credit": "", "thumb": "https://x/t.jpg", "width": 2000, "height": 1300, **kw}
cands = {str(i): [cand(i, 1), cand(i, 2, url="https://evil.example.com/x.jpg"), cand(i, 3, licence="CC-BY", credit="")] for i in I}
S.save_candidates(cands)
V.apply_plan(S, json.dumps({"beats": [{"beat": b.id, "sha": b.sha, "show": "picture", "queries": ["q"]} for b in bs]}))

# ---- refused at pick time, with the reason, nothing stored
m = V.choose(S, I[0], 2); assert m.level == "error" and "does not belong to source 'wikimedia'" in m.text and m.text.startswith(f"Beat {I[0]}: pick {I[0]}.2"), m.text
assert S.sections["visual_plan"].beats[0].picks == [] and V.picks_rows(S)[0][0][1].startswith("○ needs pick")
m = V.choose(S, I[0], 3); assert m.level == "error" and "credit" in m.text, m.text                      # CC-BY without a credit line (spec.Asset)
look = S.get("channel_look").model_dump(); look["licences"] = ["CC0"]; S.apply_paste(json.dumps({"section": "channel_look", "data": look}))
m = V.choose(S, I[0], 1); assert m.level == "error" and "licence 'PD' is not allowed by channel_look.licences" in m.text, m.text
S.apply_paste(json.dumps({"section": "channel_look", "data": {**look, "licences": ["CC0", "PD", "CC-BY"]}}))
assert V.choose(S, I[0], 1).level == "ok"
m = V.choose(S, I[1], 1, add=False); assert m.level == "ok"
m = V.choose(S, I[1], 2, add=True); assert m.level == "error" and S.sections["visual_plan"].beats[1].picks == [f"{I[1]}.1"], m.text      # an extra bad pick is refused too

# ---- a bad pick that got into the plan another way (pasted JSON, or candidates changed later) is 'blocked', never ok / all picked
V.apply_plan(S, json.dumps({"beats": [{"beat": b.id, "sha": b.sha, "show": "picture", "queries": ["q"], "picks": [f"{b.id}.2" if b.id == I[2] else f"{b.id}.1"]} for b in bs]}))
st = S.beat_states(); assert st[I[2]].state == ST.BLOCKED and "does not belong to source" in st[I[2]].detail and all(st[i].state == ST.OK for i in I if i != I[2]), st
row = [r for r in V.picks_rows(S)[0] if r[0] == I[2]][0]; assert row[1].startswith("✖ blocked"), row
chip = {s: (g, w) for s, g, w in V.chips(S)}["picks"]; assert chip == ("✖", "1 blocked"), chip                       # not '✔ all picked'
assert {r[0]: r[2] for r in V.checklist(S)}[5] == "not yet"
assert any(p.level == "block" and p.beat == I[2] for p in S.plan_problems())                                          # the same validation compile uses
print("test_fix_2 OK")
