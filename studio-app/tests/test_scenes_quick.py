"""v3-24 S14: scenes_api op 'quick' (one click on the Blocked bar) and the shared wording of the beat detail (S11). Real Session, no browser."""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import scenes_api as A, media_ctl as MC
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime

n = [0]
def ok(c, m=""):
    n[0] += 1
    assert c, m

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); k = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, k))).astype(np.float32), 24000
aligner = lambda path, ws: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
S.new_video("History", 1, "V1", [f"Paragraph number {i} about the aqueduct." for i in range(1, 6)], "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
I = [b.id for b in S.beats()]; tmp = tempfile.mkdtemp()
act = lambda a: A.act(S, root, a)
def blocked(k, name):
    S.attach_media(I[k], F.png(tmp, name, "1920x1080"), origin=None, ai_class=None)
    return act({"op": "state"})["beats"][k]

# the blocked bar names the missing things in this page's words (Source, Picture type)
b = blocked(0, "a.png"); ok(b["state"] == "blocked" and b["detail"] == "choose the source and the picture type", b["detail"])
ok("where it comes from" in MC.cards(S)[0][0]["detail"], "the shared checker keeps its own sentence for the other pages")
# My own: source own, not AI, in one write
r = act({"op": "quick", "beat": I[0], "choice": "own"}); ok(r["ok"] and r["beat"]["state"] == "ready" and r["beat"]["media"]["origin"] == "own" and r["beat"]["ptype"] == "none", r)
# Public domain: Other source with the licence "Public domain", not AI
b = blocked(1, "b.png"); r = act({"op": "quick", "beat": I[1], "choice": "public_domain"}); m = r["beat"]["media"]
ok(r["ok"] and r["beat"]["state"] == "ready" and m["origin"] == "other" and m["licence_note"] == "Public domain" and r["beat"]["ptype"] == "none", r)
# AI-made needs the tool AND the picture type; a missing answer writes nothing
b = blocked(2, "c.png")
for a in ({"choice": "ai"}, {"choice": "ai", "tool": "ai_flow"}, {"choice": "ai", "tool": "nope", "ptype": "stylised"}, {"choice": "ai", "tool": "ai_flow", "ptype": "none"}):
    r = act({"op": "quick", "beat": I[2], **a}); ok(r["ok"] is False, r)
ok(act({"op": "state"})["beats"][2]["media"]["origin"] == "" and act({"op": "state"})["beats"][2]["state"] == "blocked")
r = act({"op": "quick", "beat": I[2], "choice": "ai", "tool": "ai_chatgpt", "ptype": "stylised"}); ok(r["ok"] and r["beat"]["state"] == "ready" and r["beat"]["media"]["origin"] == "ai_chatgpt" and r["beat"]["ptype"] == "stylised", r)
b = blocked(3, "d.png"); r = act({"op": "quick", "beat": I[3], "choice": "ai", "tool": "ai_flow", "ptype": "photoreal"})
ok(r["ok"] and r["beat"]["ptype"] == "photoreal" and r["beat"]["media"]["origin"] == "ai_flow" and r["beat"]["state"] == "ready" and r["beat"]["tag"] == "ai", r)          # realistic AI gets its default tag text, so it is not blocked
# unknown choice, no media
ok(act({"op": "quick", "beat": I[3], "choice": "x"})["ok"] is False and act({"op": "quick", "beat": I[4], "choice": "own"})["ok"] is False)
# an already chosen picture type is kept by the source choices
b = blocked(4, "e.png"); act({"op": "ptype", "beat": I[4], "value": "stylised"}); r = act({"op": "quick", "beat": I[4], "choice": "own"}); ok(r["ok"] and r["beat"]["ptype"] == "stylised" and r["beat"]["media"]["origin"] == "own", r)
print(f"test_scenes_quick OK ({n[0]} checks)")
