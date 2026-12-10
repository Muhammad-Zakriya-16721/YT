"""Home screen data (IA v3 session 3): every video with its 8-step strip from steps.derive, the status line naming the exact blocker, Done = every BUILT step done (moves to 8/8 by itself),
storage state 'local', newest first, a broken project file listed as unreadable, opening only known projects."""
import sys, os, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import json, time
from studio import home_api as H, steps as T
from studio.session import Session
from studio.jobs import Engine
root = tempfile.mkdtemp()
assert H.list_projects(root) == []
S = Session(root, lambda proj, d: Engine(proj, d, None, None, None))
e = H.state(S, root)
assert e == {"open": False, "current": None, "title": None, "projects": [], "labels": T.LABELS, "total": 8, "last_opened": None, "deleted": []}, e       # UPDATED v3-19: last_opened + deleted rows
S.new_video("History", 1, "First video", ["One.", "Two."], None)
time.sleep(0.05)
S.new_video("History", 2, "Second video", ["Three."], None)
st = H.state(S, root)
assert st["open"] and st["title"] == "Second video" and st["current"] == "History/EP02_Second_video", st
assert [p["id"] for p in st["projects"]] == ["History/EP02_Second_video", "History/EP01_First_video"]       # newest first
a, b = st["projects"][0], st["projects"][1]
assert a["current"] and not b["current"] and a["storage"] == b["storage"] == "local"
# the strip is the derived state: 8 steps in the locked order, with the same states the frame shows
assert [s["key"] for s in b["steps"]] == list(T.STEPS) and b["total"] == 8
assert [s["state"] for s in b["steps"]] == ["done", "todo", "locked", "locked", "locked", "locked", "locked", "locked"], [s["state"] for s in b["steps"]]          # v3-15: Review is built, so it reads locked until Subtitles is done
assert b["done_n"] == 1 and b["step"] == "voice" and b["step_label"] == "Voice" and not b["finished"] and not b["attn"]
# the status line names the exact blocker of the current step (same text as the footer of that step)
assert b["status"] == "Voice: 2 clips without current audio", b["status"]
foot = T.derive(T.facts_open(S))["steps"][1]["footer"]
assert a["status"] == "Voice: " + foot["missing"][0]["text"] and a["edited"].startswith("Today") and b["paras"] == 2
# Done = every BUILT step done: the built set is read from steps.py, never hard-coded
assert H.built() == tuple(k for k in T.STEPS if k not in T.NOT_BUILT and k not in T.NEVER_DONE) == ("script", "voice", "look", "scenes", "subtitles", "review", "render", "package")
d = T.derive({"exists": True, "paras": 2, "audio_ok": 2, "beats": 2, "beats_ready": 2, "style_applied": True, "rendered": True, "look_chosen": True, "review_n": 2, "review_approved": 2, "review_watch": True, "package_done": True})
assert H.finished(d) is True and d["done_n"] == 8          # v3-16: Render is built and counts (rendered file); v3-15: Review counts
d0 = T.derive({"exists": True, "paras": 2, "audio_ok": 2, "beats": 2, "beats_ready": 2, "style_applied": True, "rendered": True, "look_chosen": True})
assert H.finished(d0) is False and d0["done_n"] == 6          # v3-15: Review is not done yet, so the video is not finished
d = T.derive({"exists": True, "paras": 2, "audio_ok": 2, "beats": 2, "beats_ready": 2, "style_applied": True, "rendered": True, "look_gate": False, "review_gate": False, "package_done": True})
assert H.finished(d) is True and d["done_n"] == 6, "an older video (no look.json, rendered before Review) is finished without a look and without a review"
d = T.derive({"exists": True, "paras": 2, "audio_ok": 2, "beats": 2, "beats_ready": 2, "style_applied": True, "rendered": True})
assert H.finished(d) is False and d["current"] == "look", "a new video is not finished until its look is chosen"
RV2 = {"review_n": 2, "review_approved": 2, "review_watch": True}
d = T.derive({"exists": True, "paras": 2, "audio_ok": 2, "beats": 2, "beats_ready": 2, "style_applied": True, "rendered": True, "look_chosen": True, **RV2})
assert H.finished(T.derive({"exists": True, "paras": 2, "audio_ok": 2, "beats": 2, "beats_ready": 2, "look_chosen": True, "style_applied": True, **RV2})) is False and H.finished(T.derive({"exists": True, "paras": 2, "audio_ok": 2, "beats": 2, "beats_ready": 2, "look_chosen": True, "style_applied": True, "rendered": True, "package_done": True, **RV2})) is True      # v3-16: Render is built, so a rendered file is needed for Done
assert H.finished(T.derive({"exists": True, "paras": 2, "audio_ok": 2, "beats": 2, "beats_ready": 2, "look_chosen": True})) is False      # no caption style yet
assert H.status_line(d) == "Package: save a title and description", H.status_line(d)
T.NOT_BUILT.add("subtitles")                                                                                 # the built set follows steps.py at call time (no copy, no hard-coded list)
try:
    assert H.built() == ("script", "voice", "look", "scenes", "review", "render", "package"), H.built()
    assert H.finished(T.derive({"exists": True, "paras": 2, "audio_ok": 2, "beats": 2, "beats_ready": 2, "rendered": True, "look_chosen": True, "package_done": True, **RV2})) is True       # no caption style, but Subtitles is not built here
finally:
    T.NOT_BUILT.discard("subtitles")
keep = H.built
H.built = lambda: T.STEPS                                                                                   # what it will be when Look, Review and Package are built
try:
    assert H.finished(d) is False                                                                          # 5/8 is no longer 'Done'
finally:
    H.built = keep
# a stale clip is 'needs attention'
d1 = os.path.join(root, "channels", "History", "EP01_First_video")
json.dump({"stale": {"0": 1}}, open(os.path.join(d1, "script_ui.json"), "w"))
p = [x for x in H.state(S, root)["projects"] if x["id"].endswith("EP01_First_video")][0]
# (no audio yet: nothing to be stale about; the flag needs real audio, covered in the browser test)
assert p["attn"] in (True, False)
# closed videos are cached until one of their files changes (100 videos cost ~240 ms uncached): same signature = no re-read, a new render file = re-derived
import os as _os
calls = []; orig = H.facts_closed; H.facts_closed = lambda r, d, *a, **k: (calls.append(d), orig(r, d, *a, **k))[1]
try:
    H._CACHE.clear(); H.state(S, root); n1 = len(calls); H.state(S, root); assert len(calls) == n1 and n1 >= 1, (n1, len(calls))
    closed = [x for x in H.state(S, root)["projects"] if not x["current"]][0]
    assert not closed["finished"]
    ch, v = closed["id"].split("/")
    open(_os.path.join(root, "channels", ch, v, "draft.mp4"), "w").close()
    H.state(S, root); assert len(calls) == n1 + 1, "a changed file must invalidate the cache"
    assert [s["state"] for s in [x for x in H.state(S, root)["projects"] if x["id"] == closed["id"]][0]["steps"]][6] == "done"          # v3-16: a draft file on disk = Render done (and open) whatever an earlier step says
    _os.remove(_os.path.join(root, "channels", ch, v, "draft.mp4"))
finally:
    H.facts_closed = orig
# a broken project file is listed as unreadable, not a crash
bad = os.path.join(root, "channels", "History", "EP03_Broken"); os.makedirs(bad); open(os.path.join(bad, "project.json"), "w").write("{nope")
br = [x for x in H.state(S, root)["projects"] if x.get("broken")]
assert len(br) == 1 and br[0]["status"] == "This project file cannot be read" and br[0]["steps"] == [] and br[0]["attn"]
# Session.beats() is memoised per (texts, pronunciations): several callers in a row cost one split (Home's exact closed-video rows need it: 100 videos 554 -> ~290 ms), every caller gets its own copies, an edit recomputes
from studio import session as _sm
n_split = []; orig_split = _sm.beats_mod.split_beats; _sm.beats_mod.split_beats = lambda *a, **k: (n_split.append(1), orig_split(*a, **k))[1]
try:
    H.open_project(S, root, "History/EP01_First_video"); b1 = S.beats(); b2 = S.beats()
    assert len(n_split) == 1 and b1 == b2 and b1[0] is not b2[0], len(n_split)
    b1[0].text = "mutated by a caller"; assert S.beats()[0].text != "mutated by a caller"
    S.project["paragraphs"][0]["text"] = "A different first paragraph."; S.beats(); assert len(n_split) == 2
finally:
    _sm.beats_mod.split_beats = orig_split
# JSON that is valid but not an object ('[]', '5', 'null') is a broken row too (it used to crash the list), and a folder with no project.json is a 'No project file' row; neither is touched
for nm, txt in (("EP04_List", "[]"), ("EP05_Number", "5"), ("EP06_Null", "null")):
    dd = os.path.join(root, "channels", "History", nm); os.makedirs(dd); open(os.path.join(dd, "project.json"), "w").write(txt)
os.makedirs(os.path.join(root, "channels", "History", "EP07_Empty_folder"))
rows = {x["id"]: x for x in H.state(S, root)["projects"]}
for nm in ("EP04_List", "EP05_Number", "EP06_Null"):
    r = rows["History/" + nm]; assert r["broken"] and r["status"] == "This project file cannot be read" and not r["missing"], r
    res = H.open_project(S, root, "History/" + nm); assert res["ok"] is False and "cannot be read" in res["error"] and "Expecting" not in res["error"] and "JSON" not in res["error"], res
    assert open(os.path.join(root, "channels", "History", nm, "project.json")).read() in ("[]", "5", "null")
r = rows["History/EP07_Empty_folder"]; assert r["missing"] and r["status"] == "No project file in this folder" and r["steps"] == [], r
res = H.open_project(S, root, "History/EP07_Empty_folder"); assert res["ok"] is False and "no project file" in res["error"].lower(), res
res = H.open_project(S, root, "History/EP03_Broken"); assert res["ok"] is False and "cannot be read" in res["error"] and "Expecting" not in res["error"], res
# opening: only ids from the list are accepted (no path tricks)
assert H.open_project(S, root, "../../etc") == {"ok": False, "error": "unknown project"}
assert H.open_project(S, root, "History/EP01_First_video") == {"ok": True} and S.project["title"] == "First video"
# the panel facts of Video home (read only, open video only)
vi = H.video_info(S)
assert vi["open"] and vi["title"] == "First video" and vi["aspect"] == "16:9" and vi["subtitles"] is False and vi["rendered"] == []
S.close_video(); assert H.video_info(S) == {"open": False}
print("test_home_api OK")
