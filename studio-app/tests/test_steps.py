"""Shared step state (steps.py): the 8-step list (R15), unlock rules, user decisions of 2026-12-03 (Look/Review passable, Package never auto-done, max 5/8),
one derivation for row 2 / footer / switcher, and the facts from a real Session (subtitle style only when applied, render from files on disk, no beats = not done)."""
import sys, os, tempfile, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import steps as T
from studio.session import Session
from studio.jobs import Engine
from studio import spec

# R15: the step list is locked
assert T.STEPS == ("script", "voice", "look", "scenes", "subtitles", "review", "render", "package"), T.STEPS
assert T.NOT_BUILT == set() and T.NEVER_DONE == set()          # v3-07: Look is built; v3-15: Review is built
S8 = lambda f: {s["key"]: s for s in T.derive(f)["steps"]}
# empty studio / new video: everything locked after Script, Script is 'todo' and its footer says Ready (never a green Done)
d = T.derive({})
st = {s["key"]: s for s in d["steps"]}
assert [s["key"] for s in d["steps"]] == list(T.STEPS) and d["done_n"] == 0 and d["current"] == "script"
assert st["script"]["state"] == "todo" and st["script"]["footer"]["lead"] == "Ready" and st["script"]["footer"]["tone"] == "info"
assert st["voice"]["state"] == "locked" and st["voice"]["reason"] == "Unlocks when Script is done"
assert st["script"]["next"]["enabled"] is False and "Start process" in st["script"]["next"]["reason"]
# script created: Voice open, others locked; Look is not built and never locked-by-itself
f = {"exists": True, "paras": 12}
st = S8(f)
assert st["script"]["state"] == "done" and st["voice"]["state"] == "todo" and st["look"]["state"] == "locked" and not st["look"]["unlocked"] and st["scenes"]["state"] == "locked"
assert st["voice"]["footer"]["lead"] == "Not started"
# partial voice
f.update(audio_ok=11, audio_running=True, heard=9)
d = T.derive(f); st = {s["key"]: s for s in d["steps"]}
assert st["voice"]["state"] == "progress" and st["voice"]["count"] == "11/12" and d["done_n"] == 1
assert st["voice"]["footer"]["missing"] and st["voice"]["next"]["enabled"] is False and st["voice"]["next"]["key"] == "look"
assert "Voice is done" in st["voice"]["next"]["reason"]
# voice done: Look opens; Scenes waits for the look (v3-07). A video without look.json (made before Look) keeps Scenes open and Look optional
f.update(audio_ok=12, audio_running=False)
st = S8(f)
assert st["voice"]["state"] == "done" and st["look"]["state"] == "todo" and st["look"]["unlocked"] and not st["scenes"]["unlocked"] and st["scenes"]["state"] == "locked"
assert st["look"]["next"]["enabled"] is False and st["look"]["done"] is False and "Look" in st["look"]["next"]["reason"]
st = S8({**f, "look_chosen": True, "look_name": "X"}); assert st["look"]["done"] and st["scenes"]["unlocked"] and st["scenes"]["state"] == "todo" and st["look"]["next"]["enabled"] is True
st = S8({**f, "look_gate": False}); assert st["look"]["state"] == "todo" and st["look"]["optional"] and st["scenes"]["unlocked"] and st["look"]["next"]["enabled"] is True
f.update(look_chosen=True, look_name="X")                   # the rest of this file is about later steps: their video has a look
# stale or failed audio is not done and shows attention
st = S8({**f, "audio_ok": 11, "audio_stale": 1}); assert st["voice"]["state"] == "attn" and not st["voice"]["done"]
# scenes: no beats = not done (never vacuous); all ready + none blocked = done; blocked = attn
assert S8({**f, "beats": 0})["scenes"]["done"] is False
assert S8({**f, "beats": 14, "beats_ready": 14})["scenes"]["done"] is True
st = S8({**f, "beats": 14, "beats_ready": 13, "beats_blocked": 1}); assert st["scenes"]["state"] == "attn" and st["scenes"]["count"] == "13/14"
# subtitles / render / package chain; the counter can never pass 5/8
RV = {"review_n": 14, "review_approved": 14, "review_watch": True}          # v3-15: Review done = every beat approved, no flag, no blocker, watched once
full = {**f, "beats": 14, "beats_ready": 14, "style_applied": True, "rendered": True, **RV}
d = T.derive(full); st = {s["key"]: s for s in d["steps"]}
assert d["done_n"] == 7 and st["render"]["done"] and st["render"]["state"] == "done" and st["package"]["unlocked"] and not st["package"]["done"] and st["package"]["state"] == "todo", d["done_n"]          # v3-16: Render is built; a rendered file on disk = done = Package open
assert st["review"]["unlocked"] and st["render"]["unlocked"]
assert d["current"] == "package" and st["package"]["next"]["enabled"] is False          # Continue lands on Package (MAIN-decided Q2; session 17 revisits)
assert st["render"]["footer"]["text"].startswith("A rendered video exists")
assert d["hints"]["render"].startswith("A rendered video exists")
assert "reminders ticked" in st["package"]["footer"]["text"]
# Next never skips Render any more; no step is 'notbuilt'
st = S8({**f, "beats": 14, "beats_ready": 14, "style_applied": True, **RV})
nx = st["review"]["next"]; assert nx["key"] == "render" and nx["enabled"] and "skips" not in nx and "note" not in nx, nx
assert st["render"]["state"] == "todo" and st["render"]["next"]["key"] == "package" and st["render"]["next"]["enabled"] is False and "Render" in st["render"]["next"]["reason"]          # Package waits for a rendered video
assert "skips" not in st["scenes"]["next"] and st["scenes"]["next"]["key"] == "subtitles"
nx = st["subtitles"]["next"]; assert nx["key"] == "review" and nx["enabled"] and "skips" not in nx
d = T.derive({**f, "beats": 14, "beats_ready": 14, "style_applied": True, **RV}); assert d["current"] == "render"          # nothing rendered yet: Continue lands on Render
d = T.derive({**f, "beats": 14, "beats_ready": 14, "style_applied": True}); assert d["current"] == "review"          # v3-15: Review holds back Render until it is done
d = T.derive({**f, "beats": 14, "beats_ready": 14}); assert d["current"] == "subtitles"
assert not any(x["state"] == "notbuilt" for x in T.derive(full)["steps"])
# a user is never locked out of an already rendered video: older video (no Review gate) + rendered = Render and Package open
st = S8({**f, "beats": 14, "beats_ready": 14, "style_applied": True, "rendered": True, "review_gate": False}); assert st["render"]["done"] and st["package"]["unlocked"]
# the set still drives it: a step put back in NOT_BUILT is skipped by Next
saved = set(T.NOT_BUILT)
try:
    T.NOT_BUILT.add("render")
    st3 = S8({**f, "beats": 14, "beats_ready": 14, "style_applied": True, **RV}); assert st3["review"]["next"]["key"] == "package" and st3["review"]["next"]["skips"] == ["Render"]
finally:
    T.NOT_BUILT.clear(); T.NOT_BUILT.update(saved)
# render needs subtitles done (and Review): until then it is locked, whatever files exist
st = S8({**f, "beats": 14, "beats_ready": 14, "rendered": True}); assert st["subtitles"]["state"] == "todo" and st["render"]["state"] == "done" and st["render"]["unlocked"] and st["package"]["unlocked"]          # v3-16: a rendered video is never locked away
st = S8({**f, "beats": 14, "beats_ready": 14}); assert st["render"]["state"] == "locked" and st["package"]["state"] == "locked"          # not rendered: the gate holds
# one derivation: row-2 counts equal footer numbers equal hint inputs
d = T.derive({**f, "audio_ok": 11}); v = {s["key"]: s for s in d["steps"]}["voice"]
assert v["count"] == "11/12" and v["footer"]["text"].startswith("11 of 12 clips ready")
# facts from a real Session
root = tempfile.mkdtemp()
S = Session(root, lambda proj, dd: Engine(proj, dd, None, None, None))
assert T.facts_open(S)["exists"] is False
S.new_video("History", 1, "Aq", ["One two three.", "Four five six."], None)
fo = T.facts_open(S)
assert fo["exists"] and fo["paras"] == 2 and fo["audio_ok"] == 0 and fo["style_applied"] is False and fo["rendered"] is False and fo["beats"] >= 1 and fo["beats_ready"] == 0, fo
assert not T.derive(fo)["steps"][3]["done"]
# a subtitle style that exists only as a default never counts; applying one does
assert "subtitle_style" not in S.sections
S.set_section("subtitle_style", spec.SubtitleStyle())
assert T.facts_open(S)["style_applied"] is True
# render: the in-memory render state is ignored, files on disk decide
S.render_state["state"] = "done"; assert T.facts_open(S)["rendered"] is False
open(os.path.join(S.dir, "draft.mp4"), "w").close(); assert T.facts_open(S)["rendered"] is True
# disk facts (switcher rows) agree with the open facts on what both can know
fd = T.facts_disk(S.dir)
for k in ("exists", "paras", "audio_ok", "style_applied", "rendered", "beats"):
    assert fd[k] == T.facts_open(S)[k], (k, fd[k], T.facts_open(S)[k])
assert fd["approx"] is True and T.facts_disk(os.path.join(root, "nope")) == T.BLANK
# copy: singular / plural agree ('1 beat needs', '3 beats need')
m1 = [x["text"] for x in T.derive({"exists": True, "paras": 2, "audio_ok": 2, "look_chosen": True, "beats": 3, "beats_ready": 2})["steps"][3]["footer"]["missing"]]
m3 = [x["text"] for x in T.derive({"exists": True, "paras": 2, "audio_ok": 2, "look_chosen": True, "beats": 3, "beats_ready": 0})["steps"][3]["footer"]["missing"]]
assert m1 == ["1 beat needs a picture, clip or card"] and m3 == ["3 beats need a picture, clip or card"], (m1, m3)
# ONE count rule: only a step that is really done counts; a locked step with 'done' facts and the not-built steps never do
d = T.derive({"exists": True, "paras": 2, "audio_ok": 2, "beats": 3, "beats_ready": 1, "style_applied": True, "rendered": True})
assert d["done_n"] == 3 and [s["done"] for s in d["steps"]] == [True, True, False, False, False, False, True, False], [s["done"] for s in d["steps"]]          # v3-16: a rendered file on disk makes Render done (and opens it) even when earlier steps are open

# v3-05: hearing back is optional but warned in the footer; it never blocks Next
d = T.derive({"exists": True, "paras": 12, "audio_ok": 12, "heard": 9})
v = next(s for s in d["steps"] if s["key"] == "voice")
assert v["done"] and v["next"]["enabled"] and v["footer"]["text"] == "12 of 12 clips ready (3 not listened to, optional)" and v["footer"]["lead"] == "Voice done:" and not v["footer"]["optional"] and not v["footer"]["missing"] and v["footer"]["tone"] == "ok", v["footer"]
d = T.derive({"exists": True, "paras": 12, "audio_ok": 12, "heard": 12}); v = next(s for s in d["steps"] if s["key"] == "voice")
assert v["done"] and v["footer"]["text"] == "12 of 12 clips ready" and v["footer"]["tone"] == "ok", v["footer"]
d = T.derive({"exists": True, "paras": 12, "audio_ok": 11, "heard": 5}); v = next(s for s in d["steps"] if s["key"] == "voice")
assert not v["footer"]["optional"], "the heard warning only appears once every clip is made"
assert T.voice_counts([{"audio": "done"}, {"audio": "done"}], [{"audio_file": "a.wav"}, {"audio_file": "b.wav"}], {"0": {}}, {"1": "ok"}) == {"n": 2, "audio": 1, "damaged": 0, "heard": 1, "stale": 1, "failed": 0}, "a stale mark beats an existing file"
print("test_steps OK")

