"""Scenes step backend (v3-08a): state shape + counts (same rule as steps.py), drop / replace / keep both / duplicate / undo / purge, tag + picture type + source mapping (USER 2026-12-07),
Library reuse, prefs, banner, hostile uploads, disk errors. Real Session, no browser."""
import json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import scenes_api as A, media_api as MA, media_ctl as MC, steps, render, library as LIB, looks as L
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda path, ws: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
TEXTS = ["The arches carried the water across the valley.", "The channel ran on below the hill.", "The last arch still stands today.", "A fourth paragraph about the crew."]
root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
assert A.act(S, root, {"op": "state"})["error"] == "Open or create a video first."
S.new_video("History", 1, "V1", TEXTS, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}); I = [b.id for b in S.beats()]
up = MA.upload_root(); os.makedirs(up, exist_ok=True); src = tempfile.mkdtemp(dir=up)
act = lambda a: A.act(S, root, a)

# ---- state: JSON, counts = the rule steps.py uses, beat json carries tag / ptype / dup info
st = act({"op": "state"}); json.dumps(st)
assert st["ok"] and st["counts"] == {"total": 4, "ready": 0, "need": 4, "blocked": 0, "cards": 0} and st["next"] == I[0] and st["prefs"] == {"beat": 0, "filter": "all"} and st["limits"]["mb"] == 500
assert [t[0] for t in st["tags"]] == ["none", "ai", "legend", "disputed", "speculation"] and dict(st["tags"])["speculation"] == "Reconstruction" and [p[0] for p in st["ptypes"]] == ["none", "photoreal", "stylised"]
assert st["beats"][0]["tag"] == "none" and st["beats"][0]["media_id"] == "" and st["beats"][0]["dup_of"] == []
assert act({"op": "state", "sig": st["sig"]}) == {"ok": True, "same": True} and act({"op": "poll"})["sig"] == st["sig"]
assert render.CLAIM_TAGS["speculation"] == "Reconstruction" == MC.CLAIMS["speculation"]       # one word for the one tag everywhere

# ---- drop: upload folder only; a fresh upload is blocked until source + picture type are set
png = F.png(src, "a.png", "1920x1080")
r = act({"op": "drop", "beat": I[0], "path": png, "name": "Pic.png"}); json.dumps(r)
assert r["ok"] and r["beat"]["state"] == "blocked" and r["beat"]["media"]["orig_name"] == "Pic.png" and r["counts"]["blocked"] == 1 and r["undo"] is None and r["next"] == I[1], r
for bad in (None, "", "/etc/passwd", os.path.join(src, "nope.png"), 5):
    q = act({"op": "drop", "beat": I[1], "path": bad}); assert q["ok"] is False and "upload was not found" in q["error"], bad
assert len(S.media().items()) == 1
mid0 = r["beat"]["media_id"]
# source / ptype / tag: the ONE select maps to two fields
assert act({"op": "source", "beat": I[0], "origin": "nonsense"})["ok"] is False
assert act({"op": "source", "beat": I[0], "origin": "other"})["ok"] is False                          # 'other' needs a licence note
q = act({"op": "source", "beat": I[0], "origin": "ai_flow"}); assert q["ok"] and q["beat"]["media"]["origin"] == "ai_flow" and q["beat"]["state"] == "blocked"
q = act({"op": "ptype", "beat": I[0], "value": "photoreal"}); assert q["beat"]["ptype"] == "photoreal" and q["beat"]["tag"] == "ai" and q["beat"]["state"] == "ready" and S.media().get(mid0)["label"] == "AI illustration"      # the registry fills the default label for realistic AI
q = act({"op": "source", "beat": I[0], "label": ""}); assert q["beat"]["state"] == "blocked" and "on-screen tag" in q["beat"]["detail"] and q["beat"]["tag"] == "none"      # cleared by hand: realistic AI is blocked until a label or an explicit None
q = act({"op": "tag", "beat": I[0], "value": "ai"}); assert q["beat"]["tag"] == "ai" and q["beat"]["state"] == "ready" and S.media().get(mid0)["label"] == "AI illustration"
q = act({"op": "tag", "beat": I[0], "value": "none"}); assert q["beat"]["tag"] == "none" and q["beat"]["state"] == "ready" and mid0 in S.review().get("no_label", [])        # explicit 'no label' for realistic AI
q = act({"op": "tag", "beat": I[0], "value": "legend"}); assert q["beat"]["tag"] == "legend" and q["beat"]["claim"] == "legend"
q = act({"op": "ptype", "beat": I[0], "value": "stylised"}); assert q["beat"]["state"] == "ready" and mid0 not in S.review().get("no_label", [])
q = act({"op": "tag", "beat": I[0], "value": "speculation"}); assert q["beat"]["claim"] == "speculation" and S.media().get(mid0)["label"] == ""
q = act({"op": "tag", "beat": I[0], "value": "ai"}); assert q["beat"]["claim"] == "" and S.media().get(mid0)["label"] == "AI-generated image"      # one tag at a time on non-realistic pictures
assert act({"op": "tag", "beat": I[1], "value": "legend"})["error"] == "This beat has no media yet." and act({"op": "tag", "beat": I[0], "value": "zzz"})["ok"] is False
q = act({"op": "ptype", "beat": I[0], "value": "none"}); assert q["beat"]["state"] == "ready" and act({"op": "tag", "beat": I[0], "value": "none"})["beat"]["tag"] == "none"
st = act({"op": "state"}); assert st["counts"]["ready"] == 1 and st["counts"]["need"] == 3
# the Scenes count is the steps.py count
d = steps.derive(steps.facts_open(S)); assert d["steps"][3]["count"] == "1/4", d["steps"][3]["count"]

# ---- replace / keep both / undo / purge: nothing is deleted before the toast ends
png2 = F.png(src, "b.png", "1280x720")
q = act({"op": "drop", "beat": I[0], "path": png2, "name": "B.png"}); assert q["need_choice"] and q["can_keep"] and q["next"] == I[1] and len(S.media().items()) == 1          # asked first, nothing imported
q = act({"op": "drop", "beat": I[0], "path": png2, "name": "B.png", "mode": "replace"}); assert q["ok"] and q["undo"]["old"] == mid0 and q["undo"]["new"] != mid0 and len(S.media().items()) == 2
newid = q["undo"]["new"]; assert S.media().get(mid0) is not None and os.path.exists(os.path.join(S.dir, S.media().get(mid0)["file"]))                      # the old file is still there
u = act({"op": "undo", "beat": I[0], "old": mid0, "new": newid}); assert u["ok"] and u["beat"]["media_id"] == mid0 and S.media().get(newid) is None and len(S.media().items()) == 1
q = act({"op": "drop", "beat": I[0], "path": png2, "name": "B.png", "mode": "replace"}); newid = q["undo"]["new"]
assert act({"op": "purge", "ids": [mid0, "m999", 7]})["purged"] == 1 and S.media().get(mid0) is None and S.media().get(newid) is not None          # purge removes only unused known ids
assert act({"op": "undo", "beat": I[0], "old": mid0, "new": newid})["ok"] is False                                                                    # after the purge there is nothing to restore: honest error
q = act({"op": "drop", "beat": I[0], "path": png, "name": "A.png", "mode": "keep"}); assert q["ok"] and q["moved_to"] == I[1] and q["beat"]["beat"] == I[1]
assert S.sections["visual_plan"].beats[0].media_id == newid and any(b.beat == I[1] and b.show == "media" for b in S.sections["visual_plan"].beats)         # keep both: the old stays on beat 1, the new one went to the next empty beat
for b in I[2:]: q = act({"op": "drop", "beat": b, "path": F.png(src, f"c{b}.png", f"{700 + 20 * b}x450"), "name": f"c{b}.png"}); assert q["ok"]
q = act({"op": "drop", "beat": I[0], "path": png2, "name": "x.png"}); assert q["need_choice"] and q["can_keep"] is False and q["next"] == 0                # no empty beat: keep both is not offered
assert act({"op": "drop", "beat": I[0], "path": png2, "name": "x.png", "mode": "keep"})["ok"] is False

# ---- duplicate: same bytes already in the video -> a warning, never a block; Use existing shares the media
S2root = tempfile.mkdtemp(); S2 = Session(S2root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S2.new_video("Dup", 1, "V2", TEXTS[:2], "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
act2 = lambda a: A.act(S2, S2root, a); J = [b.id for b in S2.beats()]
p = F.png(src, "d.png", "640x360"); assert act2({"op": "drop", "beat": J[0], "path": p})["ok"]
q = act2({"op": "drop", "beat": J[1], "path": p}); assert q["duplicate"] and q["beats"] == [J[0]] and len(S2.media().items()) == 1
q2 = act2({"op": "use_existing", "beat": J[1], "media_id": q["media_id"]}); assert q2["ok"] and q2["beat"]["dup_of"] == [J[0]] and len(S2.media().items()) == 1
S2.remove_beat_media(J[1]); q = act2({"op": "drop", "beat": J[1], "path": p, "dup_ok": True}); assert q["ok"] and len(S2.media().items()) == 2 and q["beat"]["dup_of"] == [J[0]]      # Add anyway = a second entry; the sha8 matches so both beats show the warning
assert act2({"op": "state"})["beats"][0]["dup_of"] == [J[1]]

# ---- a low-resolution picture is 'check' (ready with a note) and still counts as ready; realistic AI keeps its label under a claim tag
lo = act2({"op": "state"}); assert lo["counts"]["ready"] == 0
act2({"op": "source", "beat": J[0], "origin": "own"}); q = act2({"op": "ptype", "beat": J[0], "value": "none"}); assert q["beat"]["state"] == "check" and q["counts"]["ready"] == 1, q["beat"]["state"]
act2({"op": "ptype", "beat": J[0], "value": "photoreal"}); lab = S2.media().get(q["beat"]["media_id"])["label"]; assert lab
q = act2({"op": "tag", "beat": J[0], "value": "disputed"}); assert q["beat"]["claim"] == "disputed" and S2.media().get(q["beat"]["media_id"])["label"] == lab

# ---- remove keeps the file until purge; undo restores
q = act({"op": "remove", "beat": I[2]}); old = q["undo"]["old"]; assert q["beat"]["state"] == "needs media" and S.media().get(old) is not None
assert act({"op": "undo", "beat": I[2], "old": old, "new": None})["beat"]["media_id"] == old
assert act({"op": "remove", "beat": I[0]})["ok"] and act({"op": "remove", "beat": I[0]})["ok"] is False

# ---- adjust / confirm (script text changed)
assert act({"op": "adjust", "beat": I[2], "fit": "fit", "in_s": 0.5})["beat"]["fit"] == "fit" and act({"op": "adjust", "beat": I[2], "fit": "fit", "in_s": "abc"})["ok"] is False
before = act({"op": "state"})["beats"][3]["state"]
# ---- prefs and banner
assert act({"op": "prefs", "beat": I[2], "filter": "blocked"})["ok"] and act({"op": "state"})["prefs"] == {"beat": I[2], "filter": "blocked"} and os.path.exists(os.path.join(S.dir, "scenes_ui.json"))
assert act({"op": "prefs", "filter": "bogus"})["ok"] and act({"op": "state"})["prefs"]["filter"] == "blocked"
os.remove(os.path.join(S.dir, "look.json")); b0 = act({"op": "state"}); assert b0["banner"] is True and b0["look"]["chosen"] is False       # an older video: banner, Scenes stays open
assert act({"op": "banner_done"})["ok"] and act({"op": "state"})["banner"] is False
# ---- prompt: visible parts only, never the hidden preamble
pr = act({"op": "prompt", "beat": I[0]}); assert pr["ok"] and pr["chosen"] is False
L.init_video(S) if hasattr(L, "init_video") else None
sh = tempfile.mkdtemp(); S.shared = sh
look = L.starter_looks()[0]; lid = L.save_saved(sh, {k: look[k] for k in L.FIELDS if k in look}, look["id"]); L.choose(S, lid)
pr = act({"op": "prompt", "beat": I[0], "tool": "image"}); assert pr["chosen"] and pr["hidden_lines"] > 0 and not any(s["kind"] == "hidden" for s in pr["segments"]) and TEXTS[0] in json.dumps(pr)
hid = L.build(L.snapshot(S)["look"], "image", TEXTS[0], "16:9", sh, 1)["hidden"].strip().splitlines()[0]; assert hid and hid not in json.dumps(pr)
assert act({"op": "state"})["look"]["chosen"] is True and act({"op": "state"})["banner"] is False

# ---- Library reuse: one click, licence + credit filled in; replace asks first
LIB_PNG = F.png(src, "lib.png", "1024x576")
it = LIB.add(sh, LIB_PNG, "Roman road.png", {"name": "Roman road", "licence": "CC BY", "source": "Wikimedia Commons", "author": "A. Author", "title": "Roman road", "source_url": "https://example.org/x", "kind": "image"}) if True else None
rows = act({"op": "library", "q": "roman"}); assert rows["ok"] and rows["total"] == 1 and rows["rows"][0]["licence"] == "CC BY", rows
S.remove_beat_media(I[3]); q = act({"op": "use_library", "beat": I[3], "id": rows["rows"][0]["id"]}); assert q["ok"] and q["beat"]["credit"]["author"] == "A. Author" and q["beat"]["media"]["origin"] == "other" and q["beat"]["state"] in ("ready", "check")
q = act({"op": "use_library", "beat": I[3], "id": rows["rows"][0]["id"]}); assert q["need_choice"]
assert act({"op": "use_library", "beat": I[3], "id": "nope"})["ok"] is False

# ---- errors: unknown op, bad beat, disk full / read-only is reported, never "saved"
assert act({"op": "zzz"})["ok"] is False and act({"op": "tag", "beat": 99, "value": "none"})["ok"] is False
import studio.store as store
orig = store.atomic_write_json
def boom(*a, **k): raise OSError(28, "No space left on device")
store.atomic_write_json = boom
try:
    q = act({"op": "prefs", "beat": 1}); assert q["ok"] is False and q["error"].startswith("Not saved"), q
finally:
    store.atomic_write_json = orig
print("test_scenes_api OK")
