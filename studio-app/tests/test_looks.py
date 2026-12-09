"""Looks (v3-07): validation, starter looks, saved files, video snapshot, gating in steps.py, prompt builder (hidden preamble in the clipboard, not in the visible text), stale marking, paste-in,
'look changed' diff, delete with used-in count, damaged look.json, legacy text on read, inspector section."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import looks as L, look_api as A, steps as T, preambles, inspector_api as IA, store
from studio.session import Session
from studio.jobs import Engine

n = [0]
def ok(c, m=""):
    n[0] += 1
    assert c, m

def mk(paras=("One two three four.", "Five six.", "Seven eight nine.", "Ten.")):
    root = tempfile.mkdtemp(); S = Session(root, lambda proj, d: Engine(proj, d, None, None, None)); S.new_video("H", 1, "Aqueducts of Rome", list(paras), None); return S, root

# ---- creation queues look.json for Drive (found by playwright_storage: 'Verify on Drive' listed it as missing)
_orig = Session._enq; _seen = []; Session._enq = lambda self, rel: (_seen.append(rel), _orig(self, rel))[1]
mk(); Session._enq = _orig; ok("look.json" in _seen, _seen)

# ---- validation
c, e = L.validate({"name": "x"}); ok(c and not e and c["medium"] == "engraving")
c, e = L.validate({"name": "", "medium": "nope", "palette": ["#12", "red", "#abc"], "bogus": 1, "avoid": [3], "preambles": {"image": "no beat here {nope}", "audio": "x"}})
paths = {x["path"] for x in e}; ok(c is None and {"name", "medium", "palette", "palette[0]", "palette[1]", "bogus", "avoid", "preambles.image", "preambles.audio"} <= paths | {"palette"}, paths)
ok(any("{nope}" in x["msg"] for x in e) and any("must contain {beat}" in x["msg"] for x in e))
c, e = L.validate({"name": "a", "palette": ["#ABC", "#112233", "#fff"]}); ok(c["palette"] == ["#aabbcc", "#112233", "#ffffff"])
c, e = L.validate({"name": "a", "avoid": ["Logos", "logos", " text "]}); ok(c["avoid"] == ["Logos", "text"])
ok(L.validate("x")[0] is None and L.validate([])[0] is None)
ok(len(L.starter_looks()) == 4 and all(L.validate({k: v for k, v in s.items() if k != "id"})[0] for s in L.starter_looks()))
ok(L.nearest_name("#3a3228") == "umber" and L.norm_hex("#FFF") == "#ffffff" and L.norm_hex("zz") is None)

# ---- saved looks (shared files)
S, root = mk()
lid = L.save_saved(S.shared, L.starter_looks()[0]); ok(lid == "engraved-sepia", lid)
ok(L.save_saved(S.shared, L.starter_looks()[0]) == "engraved-sepia-2")
os.makedirs(L.looks_dir(S.shared), exist_ok=True); open(os.path.join(L.looks_dir(S.shared), "broken.json"), "w").write("{not json")
lst, bad = L.list_saved(S.shared); ok(len(lst) == 2 and bad == ["broken.json"], (len(lst), bad))
try:
    L.get_saved(S.shared, "../../etc/passwd"); ok(False)
except (OSError, ValueError):
    pass
try:
    L.save_saved(S.shared, {"name": "x", "palette": ["#zz", "#111", "#222"]}); ok(False)
except ValueError as ex:
    ok("1 problem" in str(ex) or "problem" in str(ex))

# ---- a NEW video is in the Look era and gated; a video without look.json is not (older videos)
ok(os.path.exists(os.path.join(S.dir, "look.json")))
def derive(S, **kw):
    f = T.facts_open(S); f.update(kw); return T.derive(f)
ok(L.video_facts(S.dir) == {"look_gate": True, "look_chosen": False, "look_name": "", "look_unsaved": False})
full = dict(paras=4, audio_ok=4)
d = T.derive({**T.facts_open(S), **full}); st = {s["key"]: s for s in d["steps"]}
ok(st["voice"]["done"] and st["look"]["state"] == "todo" and st["look"]["unlocked"] and not st["scenes"]["unlocked"], [(s["key"], s["state"]) for s in d["steps"]])
ok(st["scenes"]["reason"] == "Unlocks when Look is done" and st["look"]["next"]["key"] == "scenes" and not st["look"]["next"]["enabled"] and "Unlocks when Look is done" in st["look"]["next"]["reason"])
ok(st["look"]["footer"]["missing"] == [{"text": "choose a look", "step": "look"}] and d["done_n"] == 2)
d = T.derive({**T.facts_open(S), **full, "look_chosen": True, "look_name": "Engraved sepia"}); st = {s["key"]: s for s in d["steps"]}
ok(st["look"]["done"] and st["scenes"]["unlocked"] and st["look"]["next"]["enabled"] and d["done_n"] == 3 and "Engraved sepia" in st["look"]["footer"]["text"])
old = {**full, "exists": True, "look_gate": False}; d = T.derive({**T.facts_open(S), **old}); st = {s["key"]: s for s in d["steps"]}
ok(st["look"]["state"] == "todo" and not st["look"]["done"] and st["scenes"]["unlocked"] and st["look"]["footer"]["missing"] == [] and st["look"]["footer"]["optional"], "older video: Scenes open, never auto-assigned")
ok(T.NOT_BUILT == {"review", "render"} and st["look"]["state"] != "notbuilt")
os.unlink(os.path.join(S.dir, "look.json")); ok(L.video_facts(S.dir)["look_gate"] is False)           # a video made before Look
L.init_video(S); ok(L.video_facts(S.dir)["look_gate"] is True)

# ---- choose: snapshot, base, overrides, reset, save as new
ch = L.choose(S, lid); ok(ch["id"] == lid and ch["look"]["name"] == "Engraved sepia" and ch["base"] == ch["look"])
ok(L.video_facts(S.dir) == {"look_gate": True, "look_chosen": True, "look_name": "Engraved sepia", "look_unsaved": False})
w = dict(ch["look"]); w["grain"] = "high"; L.set_working(S, w); ok(L.snapshot(S)["look"]["grain"] == "high" and [x["field"] for x in L.working_diff(S)] == ["grain"])
ok(L.get_saved(S.shared, lid)["grain"] == "low", "per-video override never forks or changes the saved look")
L.reset_working(S); ok(L.snapshot(S)["look"]["grain"] == "low" and L.working_diff(S) == [])
try:
    L.set_working(S, {**w, "palette": ["#111"]}); ok(False)
except ValueError:
    pass
ok(L.snapshot(S)["look"]["grain"] == "low", "an invalid change changes nothing")
# the saved look changes later: notice with before/after, never automatic
s2 = L.get_saved(S.shared, lid); s2.pop("id"); s2["avoid"] = ["only this"]; L.save_saved(S.shared, s2, lid)
sc = L.saved_changed(S); ok(sc["state"] == "changed" and sc["diff"][0]["field"] == "avoid" and sc["diff"][0]["after"] == ["only this"] and "logos" in sc["diff"][0]["before"])
ok(L.snapshot(S)["look"]["avoid"] != ["only this"], "video keeps its snapshot")
L.update_from_saved(S); ok(L.snapshot(S)["look"]["avoid"] == ["only this"] and L.saved_changed(S)["state"] == "same")
# delete: used-in count, video keeps the snapshot
ok(L.used_counts(root) == {lid: 1})
r = A.act(S, root, {"op": "delete", "id": lid}); ok(r["ok"] is False and r["need_confirm"] and r["used"] == 1)
r = A.act(S, root, {"op": "delete", "id": lid, "confirm": True}); ok(r["ok"] and L.saved_changed(S)["state"] == "deleted" and L.snapshot(S)["look"]["name"] == "Engraved sepia")
ok(L.video_facts(S.dir)["look_chosen"] is True)
nid = L.save_working_as_new(S, "Kept copy"); ok(nid == "kept-copy" and L.saved_changed(S)["state"] == "same" and L.snapshot(S)["id"] == nid)
# unsaved (new) look is not 'chosen' for the gate
A.act(S, root, {"op": "new"}); ok(L.snapshot(S)["id"] is None and L.video_facts(S.dir)["look_chosen"] is False)
ok(A.act(S, root, {"op": "state"})["step"]["state"] != "done" and not A.act(S, root, {"op": "state"})["done"])
r = A.act(S, root, {"op": "save_new", "name": "Fresh"}); ok(r["ok"] and r["done"] and L.video_facts(S.dir)["look_name"] == "Fresh")

# ---- prompts: hidden preamble in the clipboard, not in the visible text; same function for every caller
look = L.snapshot(S)["look"]; P = preambles.texts()
p = L.build(look, "image", "A chorobates on a hillside survey.", "16:9", S.shared, 3)
ok(P["image_ai"] in p["clipboard"] and P["image_ai"] not in p["visible"] and "chorobates" in p["visible"] and L.look_block(look) in p["visible"] and "Aspect" not in p["visible"], p["visible"])
ok(p["hidden_lines"] >= 3 and "{" not in p["clipboard"] and "Subject: A chorobates" in p["clipboard"])
ok(all(P[k] in L.build(look, t, "x", "9:16", S.shared)["clipboard"] for k, t in (("image_ai", "image"), ("video_ai", "video"))) and L.SEARCH_RULES in L.build(look, "search", "x")["clipboard"])
lk2 = {**look, "preambles": {"image": "Custom rules. {aspect}\n{look}\n{beat}"}}; p2 = L.build(lk2, "image", "B", "16:9", S.shared)
ok(p2["clipboard"].startswith("Custom rules. 16:9") and P["image_ai"] not in p2["clipboard"] and L.resolve(lk2, S.shared)["video"]["from"] == "default")
ok(L.sig(look, "image", S.shared) != L.sig(lk2, "image", S.shared) and L.sig(look, "video", S.shared) == L.sig(lk2, "video", S.shared))
try:
    L.build(look, "nope", "x"); ok(False)
except ValueError:
    pass
tp = A.act(S, root, {"op": "test", "tool": "image", "which": "three"}); ok(len(tp["prompts"]) == 3 and [x["beat"] for x in tp["prompts"]] == sorted({x["beat"] for x in tp["prompts"]}) and "hidden" not in tp["prompts"][0], [x["beat"] for x in tp["prompts"]])
ok(all(P["image_ai"] in x["clipboard"] and P["image_ai"] not in x["visible"] for x in tp["prompts"]))
ok(A.act(S, root, {"op": "test", "tool": "image", "which": "one", "beat": 99})["prompts"][0]["beat"] == len(S.beats()), "beat 99 clamps to the last beat")
ok("beat" in json.dumps(A.state(S, root)) and P["image_ai"] not in json.dumps(A.state(S, root)), "the hidden text never goes into the page state (R13)")

# ---- stale: copy, then change the look
A.act(S, root, {"op": "copied", "tool": "image"}); ok(L.stale_copies(S) == [])
w = dict(L.snapshot(S)["look"]); w["palette"] = ["#111111", "#222222", "#333333"]; L.set_working(S, w); ok(L.stale_copies(S) == ["look-test:image"])
L.note_copied(S, "image", "look-test:image"); ok(L.stale_copies(S) == [])
L.note_copied(S, "video", "beat:2:video"); w["preambles"] = {"image": "R {look} {beat}"}; L.set_working(S, w); ok(L.stale_copies(S) == ["look-test:image"], "only the tool whose template changed is stale")
w2 = dict(w); w2["grain"] = "high"; L.set_working(S, w2); ok(sorted(L.stale_copies(S)) == ["beat:2:video", "look-test:image"])
# global default changed -> flagged, not silent
ok(L.rules_changed(S) == [])
os.makedirs(S.shared, exist_ok=True); json.dump({"video_ai": "NEW GLOBAL VIDEO RULES."}, open(os.path.join(S.shared, "preambles.json"), "w"))
ok(L.rules_changed(S) == ["video"] and "NEW GLOBAL" in L.build(L.snapshot(S)["look"], "video", "x", "16:9", S.shared)["clipboard"] and "beat:2:video" in L.stale_copies(S))
L.accept_rules(S); ok(L.rules_changed(S) == [])
os.unlink(os.path.join(S.shared, "preambles.json"))

# ---- paste in
r = L.parse_text(json.dumps({"name": "Fresco", "medium": "fresco", "palette": ["#c4694a", "#ece3cc", "#2f7a7a"]})); ok(r["looks"] and not r["errors"] and r["looks"][0]["medium"] == "fresco")
r = L.parse_text("```json\n" + json.dumps({"section": "look", "name": "x", "data": {"name": "Wrapped"}}) + "\n```"); ok(r["looks"] and r["looks"][0]["name"] == "Wrapped", r)
r = L.parse_text(json.dumps([{"name": "A"}, {"name": "B", "medium": "oil"}, {"name": "C", "palette": ["#111"]}])); ok(not r["looks"] and any("look 3" in e["msg"] for e in r["errors"]), r["errors"])
r = L.parse_text('{"name": 1,'); ok(r["errors"] and "not valid" in r["errors"][0]["msg"])
r = L.parse_text("Roman fresco: warm terracotta and cream plaster, soft daylight, low grain, high detail. Avoid text in the image and logos."); l0 = r["looks"][0]
ok(l0["medium"] == "fresco" and len(l0["palette"]) >= 3 and l0["lighting"] == "soft" and l0["grain"] == "low" and l0["detail"] == "high" and "text in the image" in l0["avoid"], r)
r = L.parse_text("make it nice"); ok(not r["looks"] and r["errors"], r)
ok(L.parse_text("")["errors"] and L.parse_text("x" * 70000)["errors"])
before = json.dumps(L.snapshot(S)); r = A.act(S, root, {"op": "paste", "text": '{"name": "ok", "palette": ["#1"]}'}); ok(r["applied"] is False and r["errors"] and json.dumps(L.snapshot(S)) == before, "nothing changes until valid")
r = A.act(S, root, {"op": "paste", "text": json.dumps([{"name": "P1"}, {"name": "P2", "medium": "oil"}, {"name": "P3", "medium": "photo"}])}); ok(r["applied"] and r["proposed"] == 3 and len(r["state"]["proposals"]) == 3)
r = A.act(S, root, {"op": "propose_use", "i": 1}); ok(r["ok"] and r["chosen"]["name"] == "P2" and r["done"] and len(r["proposals"]) == 2)
ok(A.act(S, root, {"op": "propose_dismiss", "i": 0})["proposals"][0]["name"] == "P3")
ins = A.act(S, root, {"op": "instructions", "count": 3})["text"]; ok(ins.startswith(preambles.texts()["strict_json"]) and "Aqueducts of Rome" in ins and "# Section: look" in ins and "exactly 3 looks" in ins)

# ---- starters when nothing is saved; chosen starter is saved as a real look
S3, root3 = mk(); st3 = A.state(S3, root3); ok(st3["starters"] and [x["id"] for x in st3["saved"]] == [s["id"] for s in L.starter_looks()] and all(x["starter"] for x in st3["saved"]))
r = A.act(S3, root3, {"op": "choose", "id": "blueprint"}); ok(r["done"] and r["starters"] and [x["id"] for x in r["saved"]] == ["blueprint", "engraving-sepia", "marble-daylight", "torchlight-night"] and r["saved"][0]["chosen"] and not r["saved"][0]["starter"] and all(x["starter"] and not x["chosen"] for x in r["saved"][1:]), "v3-24 L4: the list keeps the starters, the saved one first and marked chosen")
r = A.act(S3, root3, {"op": "choose", "id": "marble-daylight"}); ok([x["id"] for x in L.list_saved(S3.shared)[0]] == ["marble-daylight", "blueprint"] or sorted(x["id"] for x in L.list_saved(S3.shared)[0]) == ["blueprint", "marble-daylight"], "choosing a second starter saves it too and keeps the first")
ok(len(r["saved"]) == 4 and sum(1 for x in r["saved"] if x["chosen"]) == 1 and next(x for x in r["saved"] if x["chosen"])["id"] == "marble-daylight" and sum(1 for x in r["saved"] if x["starter"]) == 2)
A.act(S3, root3, {"op": "delete", "id": "blueprint", "confirm": True}); r = A.act(S3, root3, {"op": "state"}); ok(any(x["id"] == "blueprint" and x["starter"] for x in r["saved"]) and len(r["saved"]) == 4, "a deleted starter-made look comes back as a starter")
ok(len({json.dumps(x["palette"]) for x in st3["saved"]}) == 4, "starter thumbnails come from four different palettes")

# ---- damaged look.json: reported, never overwritten silently, steps do not crash
S4, root4 = mk(); open(os.path.join(S4.dir, "look.json"), "w").write("{half")
r = A.state(S4, root4); ok(r["damaged"] and r["chosen"] is None and not r["done"])
f = L.video_facts(S4.dir); ok(f["look_gate"] is True and f["look_chosen"] is False)
r = A.act(S4, root4, {"op": "choose", "id": "x"}); ok(r["ok"] is False)
r = A.act(S4, root4, {"op": "start_over"}); ok(r["ok"] and not r["damaged"] and os.path.exists(os.path.join(S4.dir, "look.json.damaged")) and open(os.path.join(S4.dir, "look.json.damaged")).read() == "{half")
# a look.json that is valid JSON of another kind
open(os.path.join(S4.dir, "look.json"), "w").write("[]"); ok(A.state(S4, root4)["damaged"])

# ---- older video: banner, never auto-assigned
S5, root5 = mk(); os.unlink(os.path.join(S5.dir, "look.json"))
r = A.state(S5, root5); ok(r["banner"] and not r["era"] and r["chosen"] is None and not r["done"])
r = A.act(S5, root5, {"op": "banner_done"}); ok(r["ok"] and not r["banner"])
ok(T.facts_disk(S5.dir)["look_gate"] is False)

# ---- legacy media prefs text is derived on read only; media_prefs.json is not written for it
ok(S.media_prefs()["look"].startswith(L.look_block(L.snapshot(S)["look"])[:30]) and not os.path.exists(os.path.join(S.dir, "media_prefs.json")))

# ---- inspector section
v, extra = IA.read_value(S, "look", {}); ok(v["name"] == L.snapshot(S)["look"]["name"] and v["preambles"]["image"].count("{beat}") == 1 and extra["from"]["image"] in ("look", "default"))
v["grain"] = "none"; v["preambles"]["video"] = L.default_templates(S.shared)["video"]
IA.apply(S, root, {"section": "look", "value": v}); cur = L.snapshot(S)["look"]; ok(cur["grain"] == "none" and "video" not in cur["preambles"], "a template equal to the default is not an override")
v["preambles"]["image"] = "no variables at all"
try:
    IA.apply(S, root, {"section": "look", "value": v}); ok(False)
except ValueError as ex:
    ok("{beat}" in str(ex))
S6, root6 = mk()
try:
    IA.read_value(S6, "look", {}); ok(False)
except ValueError as ex:
    ok("Choose or create a look" in str(ex))
# ---- poll signature: the same sig returns no body
sg = A.state(S, root)["sig"]; ok(A.act(S, root, {"op": "state", "sig": sg}) == {"ok": True, "same": True} and A.act(S, root, {"op": "state", "sig": "x"}).get("chosen"))
# ---- v3-24 L1: a pasted / new look that is filled in but not saved says the real reason in the footer and the step row
S4, root4 = mk(); A.act(S4, root4, {"op": "paste", "text": json.dumps({"name": "Pasted blueprint", "medium": "blueprint", "palette": ["#1b2a4a", "#f2efe6", "#6fb3b0"]})})
ok(L.video_facts(S4.dir)["look_unsaved"] and not L.video_facts(S4.dir)["look_chosen"])
d = T.derive({**T.facts_open(S4), "paras": 4, "audio_ok": 4}); st = {s["key"]: s for s in d["steps"]}
ok(st["look"]["next"]["reason"] == "Press Use this look first" and st["scenes"]["reason"] == "Press Use this look first" and not st["look"]["next"]["enabled"], st["look"]["next"])
ok(st["look"]["footer"]["missing"] == [{"text": "press Use this look", "step": "look"}] and "not saved yet" in st["look"]["footer"]["text"], st["look"]["footer"])
r = A.act(S4, root4, {"op": "save_new", "name": "My blueprint"}); ok(r["ok"] and r["done"] and r["chosen"]["name"] == "My blueprint" and r["chosen"]["id"], "Use this look = save as new look with the typed name, and it is chosen")
d = T.derive({**T.facts_open(S4), "paras": 4, "audio_ok": 4}); st = {s["key"]: s for s in d["steps"]}
ok(st["look"]["done"] and st["scenes"]["unlocked"] and st["look"]["next"]["enabled"] and not L.video_facts(S4.dir)["look_unsaved"])
# ---- compare
r = A.act(S, root, {"op": "compare", "a": "__video__", "b": "blueprint" if os.path.exists(os.path.join(L.looks_dir(S.shared), "blueprint.json")) else nid, "tool": "image", "beat": 2}); ok(r["ok"] and len(r["sides"]) == 2 and r["sides"][0]["visible"] and P["image_ai"] not in json.dumps(r))
# ---- storage: look.json is queued for Drive on every write, listed in the manifest, and travels in the per-video zip; saved looks are plain files in the shared folder
from studio import storage, home_api
sent = []; S._enq = lambda rel: sent.append(rel)
L.choose(S, nid); L.note_copied(S, "image", "k"); L.txn(S, lambda d: d.__setitem__("banner_done", True)); ok(set(sent) == {"look.json"} and len(sent) == 3, sent)
ok("look.json" in storage.list_files(S.dir) and "look.json" in storage.build_manifest(S.dir)["files"] if isinstance(storage.build_manifest(S.dir).get("files"), dict) else "look.json" in json.dumps(storage.build_manifest(S.dir)))
import zipfile; zp = os.path.join(tempfile.mkdtemp(), "v.zip"); storage.export_zip(S.dir, zp); ok("look.json" in zipfile.ZipFile(zp).namelist())
ok(home_api.video_info(S)["look"] == L.snapshot(S)["name"], "Video home panel shows the look name")
# ---- disk full is a sentence
ok(A.human(OSError(28, "No space left on device")).startswith("Not saved: the disk is full"))
print(f"test_looks OK ({n[0]} checks)")
