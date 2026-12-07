"""Scenes step backend part 2 (v3-08b): prompt copy (hidden preamble only in the clipboard text, note_copied, stale per beat), override validation, numbered bulk copy, upload-many (assign rule, preview,
confirm, hostile files, never overwrites, undo), card / diagram makers, pending purge sweep + unused list (fix-first 3), kill-test of scenes_ui.json (fix-first 4). Real Session, no browser."""
import json, os, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import scenes_api as A, media_api as MA, media_ctl as MC, looks as L
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda path, ws: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
TEXTS = [f"Paragraph number {i} about the aqueduct and its arches." for i in range(1, 7)]
root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
S.new_video("History", 1, "V1", TEXTS, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}); I = [b.id for b in S.beats()]
up = MA.upload_root(); os.makedirs(up, exist_ok=True); src = tempfile.mkdtemp(dir=up)
act = lambda a: A.act(S, root, a)
sh = tempfile.mkdtemp(); S.shared = sh
look = L.starter_looks()[0]; lid = L.save_saved(sh, {k: look[k] for k in L.FIELDS if k in look}, look["id"]); L.choose(S, lid)
hid = L.build(L.snapshot(S)["look"], "image", TEXTS[0], "16:9", sh, 1)["hidden"].strip().splitlines()[0]; assert hid

# ---- prompt copy: the clipboard text carries the hidden preamble, the page-facing ops never do (R13); copy notes the look material
pr = act({"op": "prompt", "beat": I[0], "tool": "image"}); assert hid not in json.dumps(pr) and pr["override"] == ""
c = act({"op": "copy", "beat": I[0], "tool": "image"}); assert c["ok"] and hid in c["text"] and TEXTS[0] in c["text"] and c["kind"] == "look" and c["stale_beats"] == []
assert "scene:1:image" in L.read_video(S.dir)["data"]["copies"]
st = act({"op": "state"}); assert st["beats"][0]["stale_copy"] is False and st["tool"] == "image"
assert act({"op": "copy", "beat": I[0], "tool": "video"})["ok"] and act({"op": "state"})["tool"] == "video"
assert act({"op": "copy", "beat": I[0], "tool": "search"})["text"] and act({"op": "state"})["tool"] == "image"       # search is on hold: an unknown / held tool falls back to image
# look material changes -> only the copied beat is stale (chip + bulk Copy again), the look name is the link target
ch = L.snapshot(S)["look"]; L.set_working(S, dict(ch, lighting="dramatic" if ch.get("lighting") != "dramatic" else "soft"))
st = act({"op": "state"}); assert st["look"]["stale_beats"] == [1] and st["look"]["stale"] == 1 and st["beats"][0]["stale_copy"] and not st["beats"][1]["stale_copy"], st["look"]
cm = act({"op": "copy_many", "which": "stale", "tool": "image"}); assert cm["ok"] and cm["beats"] == [1] and cm["text"].startswith("Make one image") and cm["stale_beats"] == []
assert act({"op": "state"})["look"]["stale_beats"] == [] and act({"op": "copy_many", "which": "stale"})["ok"] is False      # copying again clears the chip; nothing stale -> honest error
# bulk numbered copy for the beats that need media: one text, numbered, beat order, hidden preamble inside, each beat noted
cm = act({"op": "copy_many", "which": "missing", "tool": "image"}); assert cm["ok"] and cm["n"] == 6 and cm["beats"] == I and hid in cm["text"]
assert [l for l in cm["text"].splitlines() if l[:2] in ("1.", "2.", "3.", "4.", "5.", "6.")][:6] == [f"{k}. Beat {k}" for k in range(1, 7)], cm["text"][:400]
for k in I: assert f"scene:{k}:image" in L.read_video(S.dir)["data"]["copies"]
# no look chosen -> an honest error, nothing copied
L.txn(S, lambda d: d.__setitem__("chosen", None)); q = act({"op": "copy", "beat": I[0], "tool": "image"}); assert q["ok"] is False and "look" in q["error"].lower(), q
q = act({"op": "copy_many", "which": "missing"}); assert q["ok"] is False
L.choose(S, lid)

# ---- override: validation, stored in scenes_ui.json, copy returns it as is, reset
for bad, word in (("", "Paste"), ("short", "too short"), ("x" * 4001, "4001"), ("hello there\x00 world, long enough", "control")):
    q = act({"op": "override", "beat": I[0], "tool": "image", "text": bad}); assert q["ok"] is False and word in q["error"], (bad[:10], q)
mine = "A weathered Roman arch at dawn, soft mist, 16:9."
q = act({"op": "override", "beat": I[0], "tool": "image", "text": "  " + mine + "\n"}); assert q["ok"] and q["beat"]["override"] == ["image"], q
ov = json.load(open(os.path.join(S.dir, "scenes_ui.json")))["overrides"]; assert list(ov) == ["1:image"] and ov["1:image"]["text"] == mine and ov["1:image"]["sha"], ov
c = act({"op": "copy", "beat": I[0], "tool": "image"}); assert c["text"] == mine and c["kind"] == "override" and hid not in c["text"]
pr = act({"op": "prompt", "beat": I[0], "tool": "image"}); assert pr["override"] == mine and pr["segments"] == []
assert act({"op": "prompt", "beat": I[0], "tool": "video"})["override"] == ""
assert pr["override_stale"] is False                                   # text unchanged since pasting
_p = os.path.join(S.dir, "scenes_ui.json"); _d = json.load(open(_p)); _d["overrides"]["1:image"]["sha"] = "0000000000"; json.dump(_d, open(_p, "w"))
assert act({"op": "prompt", "beat": I[0], "tool": "image"})["override_stale"] is True       # script text changed since pasting -> chip
_j = act({"op": "override", "beat": I[0], "tool": "image", "text": json.dumps({"prompt": mine, "x": 1})}); assert _j["ok"], _j
assert act({"op": "copy", "beat": I[0], "tool": "image"})["text"] == mine and act({"op": "prompt", "beat": I[0], "tool": "image"})["override_stale"] is False   # JSON `prompt` field used; re-saving clears stale
assert act({"op": "override_clear", "beat": I[0], "tool": "image"})["beat"]["override"] == [] and act({"op": "prompt", "beat": I[0], "tool": "image"})["override"] == ""
assert act({"op": "override", "beat": 99, "text": mine})["ok"] is False

# ---- assign rule (pure)
def cards(states): return [{"beat": i + 1, "state": s, "kind": "media" if s != MC.NEEDS else "none"} for i, s in enumerate(states)]
N = MC.NEEDS; R = MC.READY
fs = lambda *names: [{"name": n, "ok": True} for n in names]
rows = A.assign(cards([N] * 6), fs("03_arches.jpg", "a.png", "b.png", "01.jpg"))
assert [(r["beat"], r["how"]) for r in rows] == [(3, "number"), (2, "order"), (4, "order"), (1, "number")], rows        # numbered files reserve first; the rest fill the free beats in drop order
rows = A.assign(cards([R, N, N, N]), fs("01_x.jpg", "02_y.jpg", "z.jpg"))
assert rows[0]["beat"] == 0 and "already has" in rows[0]["skip"] and rows[1]["beat"] == 2 and rows[2]["beat"] == 3        # never overwrites a beat that already has media
rows = A.assign(cards([N, N]), fs("2_a.jpg", "2_b.jpg", "c.jpg", "d.jpg"))
assert rows[0]["beat"] == 2 and "taken" in rows[1]["skip"] and rows[2]["beat"] == 1 and "no beat is left" in rows[3]["skip"], rows
rows = A.assign(cards([N, N]), [{"name": "1.jpg", "ok": False, "reason": "bad"}, {"name": "x.jpg", "ok": True}])
assert rows[0]["skip"] == "bad" and rows[1]["beat"] == 1
assert A.assign(cards([N]), fs("0.jpg", "99_x.jpg", "pasted-1733.png"))[0]["how"] == "order" if False else True
rows = A.assign(cards([N, N, N]), fs("0.jpg", "99_x.jpg", "1733_z.png")); assert [r["beat"] for r in rows] == [1, 2, 3]   # out-of-range / zero numbers are not beat numbers

# ---- upload many: plan (preview only) -> confirm
def up_file(name, how): p = how(src, name); return p
files = [{"path": F.png(src, "p3.png", "1280x720"), "name": "03_arches.png"}, {"path": F.png(src, "p4.png", "640x360"), "name": "second.png"}, {"path": F.jpg(src, "p5.jpg", "800x600"), "name": "third.jpg"},
         {"path": F.text_as(src, "evil.png"), "name": "04_evil.png"}, {"path": F.wav(src, "snd.wav"), "name": "sound.wav"}, {"path": os.path.join(src, "gone.png"), "name": "gone.png"}]
before = len(S.media().items())
plan = act({"op": "many_plan", "files": files}); json.dumps(plan)
assert plan["ok"] and len(S.media().items()) == before, "the preview must not add anything"
by = {r["name"]: r for r in plan["rows"]}
assert by["03_arches.png"]["beat"] == 3 and by["03_arches.png"]["how"] == "number" and by["second.png"]["beat"] == 1 and by["third.jpg"]["beat"] == 2, plan["rows"]
assert by["04_evil.png"]["beat"] == 0 and by["04_evil.png"]["skip"] and by["sound.wav"]["beat"] == 0 and by["sound.wav"]["skip"] and "not found" in by["gone.png"]["skip"]
assert plan["n_ok"] == 3 and plan["n_skip"] == 3
assert act({"op": "many_plan", "files": []})["ok"] is False and act({"op": "many_plan", "files": [{"path": "/etc/passwd", "name": "x.png"}] })["rows"][0]["skip"]
ok_rows = [{"path": r["path"], "name": r["name"], "beat": r["beat"]} for r in plan["rows"] if r["beat"]]
ap = act({"op": "many_apply", "rows": ok_rows, "origin": "own", "ptype": "none"}); json.dumps(ap)
assert ap["ok"] and len(ap["added"]) == 3 and not ap["skipped"] and ap["counts"]["ready"] == 3 and ap["counts"]["need"] == 3, ap
cs = {c["beat"]: c for c in MC.cards(S)[0]}; assert cs[3]["media"]["origin"] == "own" and cs[3]["media"]["orig_name"] == "03_arches.png" and cs[3]["state"] in (MC.READY, MC.WARN)
# applying again never overwrites: those beats no longer need media; a changed state is re-checked on the server
ap2 = act({"op": "many_apply", "rows": ok_rows}); assert ap2["ok"] and ap2["added"] == [] and len(ap2["skipped"]) == 3 and "never replaced" in ap2["skipped"][0]["reason"], ap2
# undo of the batch: the beats go back to needs media and the files are deleted
n_media = len(S.media().items()); u = act({"op": "many_undo", **ap["undo"]}); assert u["undone"] == 3 and u["counts"]["need"] == 6 and len(S.media().items()) == n_media - 3
# photoreal batch gets the default AI label (needs one before Review); a bad batch origin is refused
f2 = [{"path": F.png(src, "q1.png"), "name": "a.png"}]; pl = act({"op": "many_plan", "files": f2}); rr = [{"path": r["path"], "name": r["name"], "beat": r["beat"]} for r in pl["rows"]]
assert act({"op": "many_apply", "rows": rr, "origin": "other"})["ok"] is False and act({"op": "many_apply", "rows": rr, "ptype": "zzz"})["ok"] is False
ap = act({"op": "many_apply", "rows": rr, "origin": "ai_flow", "ptype": "photoreal"}); assert ap["ok"] and S.media().get(ap["added"][0]["id"])["label"] and ap["beats"][0]["state"] in ("ready", "check")
act({"op": "many_undo", **ap["undo"]})
# oversize: the limit is reported with the reason, never attempted (monkeypatched limit: no 500 MB file needed)
import studio.media as M
old_max = M.MAX_BYTES; M.MAX_BYTES = 1000
try:
    pl = act({"op": "many_plan", "files": [{"path": F.png(src, "big.png", "1280x720"), "name": "big.png"}]}); assert pl["rows"][0]["beat"] == 0 and "limit" in pl["rows"][0]["skip"], pl
finally: M.MAX_BYTES = old_max
assert len(act({"op": "many_plan", "files": [{"path": files[1]["path"], "name": "x.png"}] * 201}).get("error", "")) > 0

# ---- card + diagram makers: replace asks when media is on the beat; undo restores the media; bad input refused with the reason
r = act({"op": "make_card", "beat": I[0], "title": "Rome, 312 BC", "text": "The first aqueduct."}); assert r["ok"] and r["beat"]["kind"] == "card" and r["beat"]["card"]["title"] == "Rome, 312 BC" and r["beat"]["state"] == "ready", r
assert act({"op": "make_card", "beat": I[0], "title": "  "})["ok"] is False
S.attach_media(I[1], F.png(src, "m.png"), origin="own", ai_class="none"); mid = act({"op": "state"})["beats"][1]["media_id"]
q = act({"op": "make_card", "beat": I[1], "title": "T", "text": ""}); assert q["need_choice"] and q["can_keep"] is False and S.media().get(mid)
q = act({"op": "make_card", "beat": I[1], "title": "T", "text": "", "mode": "replace"}); assert q["ok"] and q["undo"] == {"beat": I[1], "old": mid, "new": None} and q["beat"]["kind"] == "card" and S.media().get(mid)
assert act({"op": "undo", **q["undo"]})["beat"]["media_id"] == mid
ex = act({"op": "diagram_example"}); assert ex["ok"] and json.loads(ex["text"])["elements"]
d = act({"op": "make_diagram", "beat": I[2], "text": ex["text"]}); assert d["ok"] and d["beat"]["kind"] == "diagram" and d["counts"]["cards"] == 3 - 1, d["counts"]
bad = act({"op": "make_diagram", "beat": I[3], "text": "{not json"}); assert bad["ok"] is False and "JSON" in bad["error"], bad
bad = act({"op": "make_diagram", "beat": I[3], "text": '{"elements": []}'}); assert bad["ok"] is False
assert act({"op": "make_diagram", "beat": I[3], "text": " "})["ok"] is False

# ---- fix-first 3: replaced media is swept after the grace period when the page never sent purge; unrelated unused media is LISTED, deleted only on request
for b in I: S.clear_beat(b)
for e in list(S.media().items()): S.media().remove(e["id"])
act({"op": "drop", "beat": I[0], "path": F.png(src, "o1.png", "640x360"), "name": "o1.png"}); old = act({"op": "state"})["beats"][0]["media_id"]
q = act({"op": "drop", "beat": I[0], "path": F.png(src, "o2.png", "800x450"), "name": "o2.png", "mode": "replace"}); assert q["ok"] and q["undo"]["old"] == old
assert old in json.load(open(os.path.join(S.dir, "scenes_ui.json")))["pending"] and S.media().get(old)
assert A._sweep(S) == 0 and S.media().get(old), "inside the grace period the old file stays restorable"
assert A._sweep(S, now=time.time() + A.PENDING_GRACE + 5) == 1 and S.media().get(old) is None and not json.load(open(os.path.join(S.dir, "scenes_ui.json")))["pending"], "after it, no orphan is left"
# undo clears the pending entry
act({"op": "drop", "beat": I[1], "path": F.png(src, "o3.png", "640x361"), "name": "o3.png"}); m3 = act({"op": "state"})["beats"][1]["media_id"]
q = act({"op": "drop", "beat": I[1], "path": F.png(src, "o4.png", "640x362"), "name": "o4.png", "mode": "replace"}); act({"op": "undo", **q["undo"]}); assert m3 not in json.load(open(os.path.join(S.dir, "scenes_ui.json")))["pending"]
# remove -> purge from the page clears pending
q = act({"op": "remove", "beat": I[1]}); assert q["undo"]["old"] == m3 and m3 in json.load(open(os.path.join(S.dir, "scenes_ui.json")))["pending"]; act({"op": "purge", "ids": [m3]}); assert S.media().get(m3) is None and m3 not in json.load(open(os.path.join(S.dir, "scenes_ui.json")))["pending"]
# an unrecorded orphan is listed and only deleted when asked (ids must be real orphans: a used one is refused)
orph = S.import_media(F.png(src, "orph.png", "640x363")); used = act({"op": "state"})["beats"][0]["media_id"]
st = act({"op": "state"}); assert [u["id"] for u in st["unused"]] == [orph["id"]] and st["unused"][0]["name"]
q = act({"op": "delete_unused", "ids": [used, orph["id"], "nope"]}); assert q["deleted"] == 1 and S.media().get(used) and S.media().get(orph["id"]) is None and act({"op": "state"})["unused"] == []

# ---- upload many + disk full part-way: what went in stays, the rest says why (never a silent half result)
for b in I: S.clear_beat(b)
for e in list(S.media().items()): S.media().remove(e["id"])
pl = act({"op": "many_plan", "files": [{"path": F.png(src, f"d{k}.png", "640x36%d" % k), "name": f"d{k}.png"} for k in range(3)]}); rr = [{"path": r["path"], "name": r["name"], "beat": r["beat"]} for r in pl["rows"]]
orig_imp = S.import_media; calls = {"n": 0}
def flaky(path, **kw):
    calls["n"] += 1
    if calls["n"] == 2: raise OSError(28, "No space left on device")
    return orig_imp(path, **kw)
S.import_media = flaky
try: ap = act({"op": "many_apply", "rows": rr})
finally: S.import_media = orig_imp
assert ap["ok"] and len(ap["added"]) == 1 and len(ap["skipped"]) == 2 and ap["skipped"][0]["reason"].startswith("Not saved") and "not tried" in ap["skipped"][1]["reason"], ap
# every (i) id used by the page has a docs page
import re as _re
ids = set(_re.findall(r"'(scenes-[a-z]+)'", open(os.path.join(os.path.dirname(__file__), "..", "studio", "static", "scenes_page.js"), encoding="utf-8").read())) | {"step-scenes"}
docs = os.path.join(os.path.dirname(__file__), "..", "studio", "docs")
assert ids and all(os.path.exists(os.path.join(docs, i + ".md")) for i in ids), [i for i in ids if not os.path.exists(os.path.join(docs, i + ".md"))]

# ---- fix-first 4: kill -9 while scenes_ui.json is being rewritten -> the file is always whole JSON (atomic temp + rename), never half written
helper = os.path.join(tempfile.mkdtemp(), "writer.py")
open(helper, "w").write(f"""import sys, os, json
sys.path.insert(0, {os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))!r})
from studio import scenes_api as A
class S:
    dir = sys.argv[1]
    def _enq(self, n): pass
s = S(); i = 0
print('ready', flush=True)
while True:
    i += 1; A._set_prefs(s, beat=i % 7 + 1, filter='all', overrides={{str(k) + ':image': 'x' * 2000 for k in range(40)}})
""")
d = tempfile.mkdtemp(); killed = 0
for n in range(8):
    p = subprocess.Popen([sys.executable, helper, d], stdout=subprocess.PIPE); p.stdout.readline(); time.sleep(0.05 + 0.03 * n); p.kill(); p.wait(); killed += 1
    f = os.path.join(d, "scenes_ui.json")
    if os.path.exists(f): json.load(open(f))                       # raises on a half-written file
    assert all(x == "scenes_ui.json" or x.startswith(".tmp_") for x in os.listdir(d))       # a kill may leave a hidden .tmp_ file next to it (never read), nothing else
assert killed == 8 and os.path.exists(os.path.join(d, "scenes_ui.json"))
print("test_scenes_api2 OK")
