"""v3-15 Review step, server side: decision keys (what resets an approval), the checks and their blockers, approvals / flags / watch, the older-video rule, damaged files, paste validation, facts agreement
between an open and a closed video, the Inspector section, hostile inputs, 300 beats. Plain script (no pytest)."""
import sys, os, json, time, shutil, tempfile, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import numpy as np
import review_fixture as F
import media_fixtures as MF
from studio import review_core as RC, review_api as RA, steps as T, store, spec, vidguard, inspector_api as IA, subtitle_api as SA, media_ctl as MC, audio, home_api as H

N = [0]
def ok(c, m=""):
    N[0] += 1
    assert c, m
def api(S, root, **a): return RA.act(S, root, a)
def view(S, force=False): RC._VIEW.pop(S.dir, None); return RC.view(S, force=force)
def beat(v, n): return next(b for b in v["beats"] if b["id"] == n)
def codes(b): return sorted({x["code"] for x in b["blockers"] + b["notes"]})
def fresh(**kw):
    S, root = F.video(**kw); return S, root

# ================================================================= 1. a clean video: keys, counts, panel
S, root = fresh()
v = view(S); cnt = v["cnt"]
ok(cnt["n"] == 8 and cnt["approved"] == 0 and cnt["blocked_beats"] == 0 and not cnt["done"], cnt)
keys = [b["key"] for b in v["beats"]]; ok(len(set(keys)) == 8, keys)
ok([b["key"] for b in view(S)["beats"]] == keys, "keys are stable between calls")
st = api(S, root, op="state"); ok(st["ok"] and st["counts"]["n"] == 8 and st["gate"] and not st["older"] and len(st["panel"]["rows"]) == 6, st.get("error"))
ok(api(S, root, op="state", sig=st["sig"])["same"] is True, "same signature -> no body")
ok(st["step"]["unlocked"] and st["step"]["state"] == "todo", st["step"])
ok(any(b["notes"] for b in v["beats"]), "the fixture has one pacing note")
ok(all(b["start"] is not None and b["end"] is not None and b["end"] >= b["start"] for b in v["beats"]))
ok(all(v["beats"][i]["end"] == v["beats"][i + 1]["start"] for i in range(7)), "beats are gap free")
ok(RC.read_report(S)["findings"] and os.path.exists(os.path.join(S.dir, "ai_report.json")), "ai_report.json written")
ok(not os.path.exists(os.path.join(S.dir, "review_state.json")), "a read never creates the state file")

# ================================================================= 2. decisions: approve / next / wrap / key check
clean = [b["id"] for b in v["beats"] if not b["notes"] and not b["blockers"]]
r = api(S, root, op="approve", beat=1, key=beat(v, 1)["key"]); ok(r["ok"] and r["next"] == 2, r)
r = api(S, root, op="approve", beat=2, key="deadbeefdeadbeef"); ok(r["ok"] is False and r["changed"] is True and "changed" in r["error"], r)
v = view(S); ok(beat(v, 1)["state"] == "approved" and v["cnt"]["approved"] == 1)
for n in (2, 3, 4, 5, 6, 7): api(S, root, op="approve", beat=n, key=beat(view(S), n)["key"])
r = api(S, root, op="approve", beat=8, key=beat(view(S), 8)["key"]); ok(r["ok"] and r["next"] is None and r["done"], r)        # every beat approved: ends at the checklist
v = view(S); ok(v["cnt"]["approved"] == 8 and not v["cnt"]["done"], "not done without the watch")
r = api(S, root, op="unapprove", beat=3); ok(r["ok"]); v = view(S); ok(beat(v, 3)["state"] == "todo" and v["cnt"]["approved"] == 7)
r = api(S, root, op="approve", beat=3, key=beat(v, 3)["key"]); ok(r["next"] is None, "wraps: no open beat is left")
S2 = None
# wrap: approve beat 8 first, next open must wrap to 1
S, root = fresh(); v = view(S)
r = api(S, root, op="approve", beat=8, key=beat(v, 8)["key"]); ok(r["next"] == 1, r)
r = api(S, root, op="approve", beat=1, key=beat(view(S), 1)["key"]); ok(r["next"] == 2, r)
ok(api(S, root, op="approve", beat=99)["ok"] is False and api(S, root, op="approve", beat="abc")["ok"] is False and api(S, root, op="approve")["ok"] is False, "hostile beat values are refused, not raised")

# ================================================================= 3. flags
S, root = fresh(); v = view(S); k1 = beat(v, 1)["key"]
r = api(S, root, op="flag", beat=1, key=k1); ok(r["ok"] is False and r["field"] == "reason", r)
r = api(S, root, op="flag", beat=1, key=k1, reason="bogus"); ok(r["ok"] is False and r["field"] == "reason", r)
r = api(S, root, op="flag", beat=1, key=k1, reason="other", note="   "); ok(r["ok"] is False and r["field"] == "note", r)
r = api(S, root, op="flag", beat=1, key=k1, reason="timing", note="x" * 1001); ok(r["ok"] is False and r["field"] == "note", r)
r = api(S, root, op="flag", beat=1, key=k1, reason="timing", note="x" * 5000); ok(r["ok"] is False, "5000 characters are refused, not cut")
r = api(S, root, op="flag", beat=1, key=k1, reason="timing", note="Too fast\x00 \x1b[31m here‮ now\n\n"); ok(r["ok"] and r["fix"] == "voice", r)
fl = RC.read_state(S)["flags"]; ok(len(fl) == 1 and "\x00" not in fl[0]["note"] and "\x1b" not in fl[0]["note"] and "‮" not in fl[0]["note"] and "\n" not in fl[0]["note"], fl)
r = api(S, root, op="flag", beat=1, key=k1, reason="picture", note="Again"); ok(r["ok"]); fl = RC.read_state(S)["flags"]
ok(len(fl) == 1 and fl[0]["reason"] == "picture" and fl[0]["note"] == "Again", "the same beat flagged twice is ONE flag, updated")
v = view(S); ok(beat(v, 1)["state"] == "flagged" and v["cnt"]["flags"] == 1 and not v["cnt"]["done"])
ok("Flag: Wrong picture" in RA.row_json(beat(v, 1))["line"], RA.row_json(beat(v, 1))["line"])
r = api(S, root, op="approve", beat=1, key=k1); ok(r["ok"] is False and r["need_flag"] is True, r)
r = api(S, root, op="approve", beat=1, key=k1, close_flag=True); ok(r["ok"], r); v = view(S)
ok(beat(v, 1)["state"] == "approved" and v["cnt"]["flags"] == 0 and RC.read_state(S)["flags"][0]["state"] == "resolved" and RC.read_state(S)["flags"][0]["resolved_by"] == "approve")
api(S, root, op="flag", beat=2, key=beat(v, 2)["key"], reason="subtitle", note="typo")
api(S, root, op="approve", beat=2, key=beat(view(S), 2)["key"], close_flag=True)
api(S, root, op="flag", beat=2, key=beat(view(S), 2)["key"], reason="subtitle", note="typo again")
fid = RC.read_state(S)["flags"][-1]["id"]; r = api(S, root, op="resolve", flag=fid); ok(r["ok"] and view(S)["cnt"]["flags"] == 0)
ok(api(S, root, op="resolve", flag=fid)["ok"] is False, "a closed flag cannot be closed twice")
# flag, then the beat changes: the flag stays open and says so
S, root = fresh(); v = view(S); api(S, root, op="flag", beat=1, key=beat(v, 1)["key"], reason="picture", note="n")
S.attach_media(1, MF.png(tempfile.mkdtemp(), "x.png", "1920x1080"), orig_name="x.png", origin="own", ai_class="none")
v = view(S); b1 = beat(v, 1); ok(b1["state"] == "flagged" and b1["flag_changed"] and "Changed since flagged" in RA.row_json(b1)["line"], (b1["state"], b1["flag_changed"]))
d = api(S, root, op="beat", beat=1); ok(d["flag_changed"] and d["flag"]["reason"] == "picture")
r = api(S, root, op="resolve", flag=b1["flag"]["id"]); ok(r["ok"] and beat(view(S), 1)["state"] == "todo")
# flag then fix then approve
api(S, root, op="flag", beat=2, key=beat(view(S), 2)["key"], reason="licence", note="x"); S.attach_media(2, MF.png(tempfile.mkdtemp(), "y.png", "1920x1080"), orig_name="y.png", origin="own", ai_class="none")
r = api(S, root, op="approve", beat=2, key=beat(view(S), 2)["key"], close_flag=True); ok(r["ok"] and beat(view(S), 2)["state"] == "approved")

# ================================================================= 4. what resets an approval
S, root = fresh(); tmp = tempfile.mkdtemp(); v = view(S)
for b in v["beats"]: api(S, root, op="approve", beat=b["id"], key=b["key"]) if not b["blockers"] else None
v = view(S); ok(v["cnt"]["approved"] == 8)
base = {b["id"]: b["key"] for b in v["beats"]}
S.attach_media(3, MF.png(tmp, "n.png", "1920x1080"), orig_name="n.png", origin="own", ai_class="none")                  # media swapped
v = view(S); ok(beat(v, 3)["state"] == "changed" and beat(v, 3)["key"] != base[3] and v["cnt"]["approved"] == 7 and v["cnt"]["changed"] == 1 and all(beat(v, n)["key"] == base[n] for n in (1, 2, 4, 5, 6, 7, 8)))
ok("Changed since you approved it" == RA.row_json(beat(v, 3))["line"], RA.row_json(beat(v, 3))["line"])
ok(api(S, root, op="state")["counts"]["changed"] == 1)
r = api(S, root, op="approve", beat=3, key=beat(v, 3)["key"]); ok(r["ok"] and view(S)["cnt"]["approved"] == 8)
# subtitle word edit resets only that clip's beats
b4 = {b["id"]: b["key"] for b in view(S)["beats"]}
r = SA.act(S, root, {"op": "word_text", "pi": 1, "idx": 0, "text": "THE"}); ok(r["ok"], r)
v = view(S); ch = [b["id"] for b in v["beats"] if b["key"] != b4[b["id"]]]; ok(ch and set(ch) <= {3, 4}, ch)           # paragraph 2 holds beats 3 and 4
# ... but not when the setting says words do not reset
api(S, root, op="state")
for b in view(S)["beats"]: api(S, root, op="approve", beat=b["id"], key=b["key"]) if not b["blockers"] else None
IA.apply(S, root, {"section": "review", "value": {**IA.read_value(S, "review", {})[0], "reset_words": False}, "scope": "video"})
b5 = {b["id"]: b["key"] for b in view(S)["beats"]}
SA.act(S, root, {"op": "word_text", "pi": 1, "idx": 1, "text": "ARCH"}); ok(all(b["key"] == b5[b["id"]] for b in view(S)["beats"]), "reset_words off: a word edit keeps the approvals")
IA.apply(S, root, {"section": "review", "value": {**IA.read_value(S, "review", {})[0], "reset_words": True}, "scope": "video"})
# the style changes every approval; with reset_style off it does not
b6 = {b["id"]: b["key"] for b in view(S)["beats"]}
S.set_section("subtitle_style", spec.validate("subtitle_style", {"size": 60})); v = view(S); ok(all(b["key"] != b6[b["id"]] for b in v["beats"]), "style change resets every key")
S.set_section("subtitle_style", spec.validate("subtitle_style", {}))
IA.apply(S, root, {"section": "review", "value": {**IA.read_value(S, "review", {})[0], "reset_style": False}, "scope": "video"}); b7 = {b["id"]: b["key"] for b in view(S)["beats"]}
S.set_section("subtitle_style", spec.validate("subtitle_style", {"size": 61})); ok(all(b["key"] == b7[b["id"]] for b in view(S)["beats"]), "reset_style off: style changes keep keys")
IA.apply(S, root, {"section": "review", "value": {**IA.read_value(S, "review", {})[0], "reset_style": True}, "scope": "video"}); S.set_section("subtitle_style", spec.validate("subtitle_style", {}))
# audio remade (same words, new file) resets the beats of that paragraph
b8 = {b["id"]: b["key"] for b in view(S)["beats"]}; ab = os.path.join(S.dir, S.engine.p["paragraphs"][0]["audio_file"]); x, sr = audio.read_wav(ab); audio.write_wav(ab, (x * .9).astype(np.float32), sr)
v = view(S); ok(beat(v, 1)["key"] != b8[1] and beat(v, 8)["key"] == b8[8], "a remade clip resets its beats only")
# approvals follow content when the numbers shift (synthetic rows, same judge())
st0 = {"approvals": [{"beat": 1, "key": "A", "at": 1}, {"beat": 2, "key": "B", "at": 1}], "flags": [{"id": "f1", "beat": 2, "key": "B", "reason": "timing", "note": "", "at": 1, "state": "open"}], "watch": None, "chat": None, "config": {}}
rows = [{"id": i + 1, "paragraph": 1, "text": t, "key": k, "start": i, "end": i + 1, "dur": 1, "card": {"kind": "card", "claim": ""}} for i, (t, k) in enumerate([("new", "N"), ("a", "A"), ("b", "B")])]
bs, c = RC.judge(None, st0, RC.config_of(st0), rows, {"findings": {}})
ok([b["state"] for b in bs] == ["todo", "approved", "flagged"] and c["changed"] == 0 and bs[2]["flag"]["id"] == "f1", ([b["state"] for b in bs], c))
rows[1]["key"] = "A2"; bs, c = RC.judge(None, st0, RC.config_of(st0), rows, {"findings": {}}); ok(bs[1]["state"] == "todo" or bs[1]["state"] == "changed", bs[1]["state"])
# two identical beats are two decisions
st1 = {"approvals": [{"beat": 1, "key": "Z", "at": 1}], "flags": [], "watch": None, "chat": None, "config": {}}
rows2 = [{"id": 1, "paragraph": 1, "text": "same", "key": "Z", "start": 0, "end": 1, "dur": 1, "card": {"kind": "card", "claim": ""}}, {"id": 2, "paragraph": 1, "text": "same", "key": "Z#2", "start": 1, "end": 2, "dur": 1, "card": {"kind": "card", "claim": ""}}]
bs, c = RC.judge(None, st1, RC.config_of(st1), rows2, {"findings": {}}); ok([b["state"] for b in bs] == ["approved", "todo"], [b["state"] for b in bs])
S, root = fresh(paras=[F.PARAS[0], F.PARAS[0]]); v = view(S); ok(len({b["key"] for b in v["beats"]}) == len(v["beats"]), "identical paragraphs still give unique keys")

# ================================================================= 5. the checks
S, root = fresh(origins=[{"origin": "own", "ai_class": "none"}, {"origin": None, "ai_class": None}, {"origin": "ai_chatgpt", "ai_class": "photoreal", "label": ""},
                          {"origin": "other", "ai_class": "none", "licence_note": "Wikimedia, CC BY-SA 4.0"}, {"origin": "other", "ai_class": "none", "licence_note": "x", "credit": {"licence": "CC BY", "source": "Wikimedia", "author": "", "title": "T", "url": ""}},
                          {"origin": "other", "ai_class": "none", "licence_note": "Some site (licence not verified)"}, {"origin": "ai_flow", "ai_class": "stylised"}, {"origin": "other", "ai_class": "none", "licence_note": "Wikimedia, CC0", "credit": {"licence": "CC0", "source": "Wikimedia"}}])
v = view(S); cd = {b["id"]: codes(b) for b in v["beats"]}
ok("licence" in cd[2] and "label" in cd[2] and beat(v, 2)["blockers"], cd)                     # nothing said about origin / AI
ok("label" in cd[3] and not [x for x in beat(v, 3)["blockers"] if x["code"] == "licence"], cd[3])    # photoreal AI without a label
ok("licence" in cd[4] and any("BY-SA" in x["title"] for x in beat(v, 4)["blockers"]), cd[4])
ok(any("author" in x["detail"] and "link" in x["detail"] for x in beat(v, 5)["blockers"]), [x["detail"] for x in beat(v, 5)["blockers"]])
ok("source" in cd[6] and not beat(v, 6)["blockers"], cd[6])                                       # unverified = note
ok(not beat(v, 7)["blockers"] and not beat(v, 8)["blockers"], (cd[7], cd[8]))
ok(all(x["why"] and x["fix"] in ("scenes", "voice", "subtitles", "") for b in v["beats"] for x in b["blockers"] + b["notes"]), "every finding names its rule")
ok(v["cnt"]["blocked_beats"] == 4 and not v["cnt"]["done"] and v["cnt"]["clean"] >= 1, v["cnt"])
r = api(S, root, op="approve", beat=2, key=beat(v, 2)["key"]); ok(r["ok"] is False and r["blocked"] and "Fix this first" in r["error"], r)
r = api(S, root, op="approve_clean", expect=v["cnt"]["clean"]); ok(r["ok"] and r["count"] == v["cnt"]["clean"], r)
ok(not any(beat(view(S), n)["state"] == "approved" for n in (2, 3, 4, 5)), "approve all never touches a blocked beat")
S.set_no_label(S._media_by_id() and [m["id"] for m in S.media().items() if m["origin"] == "ai_chatgpt"][0]); ok("label" not in codes(beat(view(S), 3)), "the 'no label' tick clears the label blocker")
# levels in the settings: licence to note -> not a blocker; label off -> gone
val = IA.read_value(S, "review", {})[0]; IA.apply(S, root, {"section": "review", "value": {**val, "check_licence": "note", "check_label": "off"}, "scope": "video"}); v = view(S)
ok(v["cnt"]["blocked_beats"] == 0 and any(x["code"] == "licence" and x["sev"] == "note" for x in beat(v, 4)["notes"]) and not any(x["code"] == "label" for b in v["beats"] for x in b["notes"] + b["blockers"]), v["cnt"])
IA.apply(S, root, {"section": "review", "value": val, "scope": "video"}); ok(view(S)["cnt"]["blocked_beats"] >= 3)
# low resolution + long still + clip timing + claim tag
S, root = fresh(size="1280x720"); v = view(S); ok(all("lowres" in codes(b) for b in v["beats"]) and "1920 x 1080" in beat(v, 1)["notes"][0]["title"] + " ".join(x["title"] for x in beat(v, 1)["notes"]), codes(beat(v, 1)))
S, root = fresh(); val = IA.read_value(S, "review", {})[0]; IA.apply(S, root, {"section": "review", "value": {**val, "long_still_s": 3}, "scope": "video"}); ok(any("timing" in codes(b) for b in view(S)["beats"]), "long still limit is a setting")
ok(not any("lowres" in codes(b) for b in view(S)["beats"]))
S, root = fresh(); tmp = tempfile.mkdtemp(); S.attach_media(2, MF.mp4(tmp, "c.mp4", "640x360", 25, 1), orig_name="c.mp4", origin="own", ai_class="none"); v = view(S)
ok(any(x["code"] == "timing" and "last frame holds" in x["detail"] for x in beat(v, 2)["notes"]), beat(v, 2)["notes"])
MC.adjust(S, 3, "auto", 0.0, "", "legend"); v = view(S); ok(any(x["code"] == "claim" and "Legend" in x["title"] for x in beat(v, 3)["notes"]), beat(v, 3)["notes"])
MC.adjust(S, 3, "auto", 0.0, "", "speculation"); ok(any("Reconstruction" in x["title"] for x in beat(view(S), 3)["notes"]), "the word shown on screen is Reconstruction")
# audio sync from the Whisper result: hard differences only
q = S.engine.p["paragraphs"][1]; q["check_result"] = {"ok": False, "ratio": .7, "hard": [["arches", "arch is"]], "soft": [["fergana", "ferghana"]], "heard": "x"}; v = view(S)
ok(any(x["code"] == "sync" and "arch is" in x["title"] for b in v["beats"] for x in b["notes"]) and not any("ferghana" in x["title"] for b in v["beats"] for x in b["notes"]), "hard diffs are listed, soft are not")
ok(next(r for r in api(S, root, op="state")["panel"]["rows"] if r["group"] == "sync")["summary"].startswith("1 of 4 paragraphs compared"))
# one check failing must not stop the others
orig = RC._licence_findings
def boom(*a, **k): raise RuntimeError("licence broke")
RC._licence_findings = boom
try:
    v = view(S, force=True); ok([f["check"] for f in v["rep"]["failed"]] == ["licence"] and "sync" in v["rep"]["ran"] and v["cnt"]["n"] == 8, v["rep"]["failed"])
    st = api(S, root, op="state"); ok(st["ok"] and next(r for r in st["panel"]["rows"] if r["group"] == "licence")["state"] == "failed" and st["panel"]["failed"])
    r = api(S, root, op="approve", beat=1, key=beat(view(S), 1)["key"]); ok(r["ok"], "human review stays possible when a check failed")
finally:
    RC._licence_findings = orig
v = view(S, force=True); ok(not v["rep"]["failed"], "Re-run fixes it")
ok(api(S, root, op="rerun")["ok"])

# ---- Continue anyway: a typed reason, kept, dropped when the beat changes
S, root = fresh(origins=[{"origin": "own", "ai_class": "none"}, {"origin": "other", "ai_class": "none", "licence_note": "Wikimedia, CC BY-SA 4.0"}]); v = view(S)
k2 = beat(v, 2)["key"]; ok(beat(v, 2)["blockers"])
r = api(S, root, op="override", beat=2, key=k2, reason="no"); ok(r["ok"] is False and r["field"] == "reason", r)
r = api(S, root, op="override", beat=1, key=beat(v, 1)["key"], reason="not needed here"); ok(r["ok"] is False and "no blocker" in r["error"], r)
r = api(S, root, op="override", beat=2, key=k2, reason="Own scan of a 1900 print, licence is fine"); ok(r["ok"], r)
v = view(S); ok(not beat(v, 2)["blockers"] and beat(v, 2)["notes"][0]["title"].startswith("Overridden") and "1900 print" in beat(v, 2)["notes"][0]["detail"] and v["cnt"]["blocked_beats"] == 3)
r = api(S, root, op="approve", beat=2, key=k2); ok(r["ok"], "an overridden beat can be approved")
ok("Overridden blockers" in api(S, root, op="export_md")["text"] and "1900 print" in api(S, root, op="export_md")["text"], "listed in the summary")
S.attach_media(2, MF.png(tempfile.mkdtemp(), "o.png", "1920x1080"), orig_name="o.png", origin="other", ai_class="none", licence_note="CC BY-SA again")
ok(beat(view(S), 2)["blockers"], "a changed beat loses the override")

# ================================================================= 6. approve all clean (COMBO)
S, root = fresh(); v = view(S); n_clean = v["cnt"]["clean"]; ok(0 < n_clean < 8)
r = api(S, root, op="approve_clean", expect=n_clean + 1); ok(r["ok"] is False and "changed" in r["error"] and r["count"] == n_clean, r)
r = api(S, root, op="approve_clean", expect=n_clean); ok(r["ok"] and r["count"] == n_clean and len(r["beats"]) == n_clean, r)
v = view(S); ok(v["cnt"]["approved"] == n_clean and all(b["state"] == "todo" for b in v["beats"] if b["notes"]))
r = api(S, root, op="approve_clean"); ok(r["ok"] is False and "No beat is clean" in r["error"], r)                                  # 0 AI-clean beats: refused with the reason
r = api(S, root, op="undo_approvals", beats=[{"beat": 0, "key": x["key"]} for x in r.get("beats", [])] or [{"key": b["key"]} for b in v["beats"] if b["state"] == "approved"]); ok(r["ok"] and view(S)["cnt"]["approved"] == 0, "undo removes exactly those approvals")
# all beats clean (no notes)
S, root = fresh(); IA.apply(S, root, {"section": "review", "value": {**IA.read_value(S, "review", {})[0], "check_subtitle": "off"}, "scope": "video"}); v = view(S)
ok(v["cnt"]["clean"] == 8, v["cnt"]); r = api(S, root, op="approve_clean", expect=8); ok(r["ok"] and view(S)["cnt"]["approved"] == 8)

# ================================================================= 7. watch the whole video, done, derive agreement
S, root = fresh(); IA.apply(S, root, {"section": "review", "value": {**IA.read_value(S, "review", {})[0], "check_subtitle": "off"}, "scope": "video"})
api(S, root, op="approve_clean", expect=8); fd = T.derive(T.facts_open(S)); rv = next(s for s in fd["steps"] if s["key"] == "review")
ok(not rv["done"] and rv["state"] == "progress" and rv["count"] == "8/8" and not rv["next"]["enabled"] and rv["footer"]["missing"][0]["text"] == "watch the whole video once", (rv["state"], rv["footer"]["missing"]))
pk = next(s for s in fd["steps"] if s["key"] == "package"); ok(not pk["unlocked"] and "Review" in pk["reason"], pk)
pl = api(S, root, op="player"); ok(pl["ok"] and pl["audio"]["have"] and pl["words"] and pl["cues"] and len(pl["beats"]) == 8 and pl["total"] > 10 and not pl["watch"], list(pl))
ok(all(os.path.isfile(pl["audio"]["path"]) for _ in [0]) and pl["style"]["font"] and pl["fonts"], "player data: audio, style, fonts")
r = api(S, root, op="watch_done", via="played"); ok(r["ok"]); fd = T.derive(T.facts_open(S)); rv = next(s for s in fd["steps"] if s["key"] == "review"); ok(rv["done"] and rv["state"] == "done" and rv["next"]["enabled"], rv["footer"])
pk = next(s for s in fd["steps"] if s["key"] == "package"); rd = next(s for s in fd["steps"] if s["key"] == "render"); ok(rd["unlocked"] and not pk["unlocked"] and "Render" in pk["reason"], (rd, pk))          # v3-16: Review done opens Render; Package waits for a rendered video
ok(fd["done_n"] == 6 and fd["current"] == "render", (fd["done_n"], fd["current"]))
# the closed video reads the same numbers (R15)
facts_open = T.facts_open(S); S.close_video(); fdisk = T.facts_disk(os.path.join(root, "channels", "History", [d for d in os.listdir(os.path.join(root, "channels", "History"))][0]))
for k in ("review_gate", "review_n", "review_approved", "review_flags", "review_blockers", "review_watch"): ok(fdisk[k] == facts_open[k], (k, fdisk[k], facts_open[k]))
fd2 = T.derive(fdisk); ok(fd2["done_n"] == 6 and [s["state"] for s in fd2["steps"]] == [s["state"] for s in fd["steps"]], ([s["state"] for s in fd2["steps"]], [s["state"] for s in fd["steps"]]))
# content changes after the watch: a changed beat count invalidates it, one changed picture does not (only that approval)
S.open_video("History", 1, "Aqueducts of Rome"); v = view(S); ok(v["cnt"]["watch"])
st = RC.read_state(S); st["watch"]["n"] = 9; RC.write_state(S, st); v = view(S); ok(not v["cnt"]["watch"] and v["cnt"]["watch_old"], "a changed number of beats asks for the watch again")
api(S, root, op="watch_reset"); ok(not view(S)["cnt"]["watch"])
ok(api(S, root, op="export_md")["text"].startswith("# Review: Aqueducts of Rome") and "| 1 |" in api(S, root, op="export_md")["text"])

# ================================================================= 8. older videos and Skip: never a lock
S, root = fresh(); fdd = T.derive(T.facts_open(S)); ok(next(s for s in fdd["steps"] if s["key"] == "review")["optional"] is False)
open(os.path.join(S.dir, "draft.mp4"), "w").close(); RC._VIEW.clear()                                    # a video rendered before Review existed: no state file + a render file
fdd = T.derive(T.facts_open(S)); rv = next(s for s in fdd["steps"] if s["key"] == "review"); pk = next(s for s in fdd["steps"] if s["key"] == "package")
ok(rv["optional"] and rv["unlocked"] and pk["unlocked"] and not rv["done"] and fdd["current"] == "package", (rv, pk["reason"]))
st = api(S, root, op="state"); ok(st["older"] and not st["gate"] and not st["banner_done"])
api(S, root, op="banner_done"); ok(api(S, root, op="state")["banner_done"])
api(S, root, op="approve", beat=1, key=beat(view(S), 1)["key"]); ok(RC.read_state(S)["era"] is False and not api(S, root, op="state")["gate"], "the first write keeps an older video un-gated")
S, root = fresh(); api(S, root, op="skip", on=True); fdd = T.derive(T.facts_open(S)); ok(next(s for s in fdd["steps"] if s["key"] == "render")["unlocked"] and next(s for s in fdd["steps"] if s["key"] == "review")["footer"]["text"] == "Review skipped for this video")
ok(api(S, root, op="state")["skipped"] and not api(S, root, op="state")["gate"]); api(S, root, op="skip", on=False); ok(api(S, root, op="state")["gate"] and not next(s for s in T.derive(T.facts_open(S))["steps"] if s["key"] == "package")["unlocked"], "turning Review back on gates again")
# a skipped video that has decisions keeps them
api(S, root, op="approve", beat=1, key=beat(view(S), 1)["key"]); api(S, root, op="skip", on=True); ok(view(S)["cnt"]["approved"] == 1)

# ================================================================= 9. damaged state / report files
S, root = fresh(); open(os.path.join(S.dir, "review_state.json"), "w").write("{broken")
st = api(S, root, op="state"); ok(st["ok"] and st["damaged"] and "damaged" in st["damaged"], st)
ok(os.path.exists(os.path.join(S.dir, "review_state.json.damaged")), "the raw file is kept aside")
fd = T.derive(T.facts_open(S)); ok(next(s for s in fd["steps"] if s["key"] == "review")["state"] in ("todo", "progress", "attn"), "a damaged file does not crash the frame")
S, root = fresh(); view(S); open(os.path.join(S.dir, "ai_report.json"), "w").write("[]"); v = view(S); ok(v["cnt"]["n"] == 8 and os.path.exists(os.path.join(S.dir, "ai_report.json.damaged")) and isinstance(RC.read_report(S), dict), "a damaged report is moved aside and rebuilt")
S, root = fresh(); api(S, root, op="approve", beat=1, key=beat(view(S), 1)["key"]); ok(json.load(open(os.path.join(S.dir, "review_state.json")))["v"] == 1)
# disk full / read-only: the write answers 'Not saved' and nothing is half written
S, root = fresh(); real = store.atomic_write_json
def full(path, obj):
    if path.endswith("review_state.json"): raise OSError(28, "No space left on device")
    return real(path, obj)
store.atomic_write_json = full
try:
    r = api(S, root, op="approve", beat=1, key=beat(view(S), 1)["key"]); ok(r["ok"] is False and r["error"].startswith("Not saved"), r)
finally:
    store.atomic_write_json = real
ok(not os.path.exists(os.path.join(S.dir, "review_state.json")) and view(S)["cnt"]["approved"] == 0, "nothing was stored")

# ================================================================= 10. packet and paste (the optional chat check)
S, root = fresh(); v = view(S); pk = api(S, root, op="packet"); ok(pk["ok"] and pk["n"] == 8 and pk["text"].startswith("Check the material against the narration"), pk["text"][:80])    # the hidden review preamble comes first (R13)
ok('"item": 3' in pk["text"] and "narration" in pk["text"] and "p2.png" in pk["text"], "packet names beats and files")
bad = ["", "   ", "not json", "{}", "[1]", '[{"item": 3}]', '[{"item": 3, "problem": "x", "extra": 1}]', '[{"item": 99, "problem": "x"}]', '[{"item": true, "problem": "x"}]', '[{"item": 3, "problem": ""}]', '[{"item": 3, "problem": 5}]', json.dumps([{"item": 1, "problem": "p"}] * 201)]
for t in bad:
    r = api(S, root, op="paste", text=t); ok(r["ok"] is False and r["error"], (t[:30], r))
ok(not RC.read_state(S).get("chat"), "a refused paste stores nothing")
r = api(S, root, op="paste", text='```json\n[{"item": 3, "problem": "The picture shows a wooden frame.\\u0000 \\n"}, {"item": "beat 5", "problem": "Wrong era"}]\n```'); ok(r["ok"] and r["n"] == 2, r)
v = view(S); ok(any(x["code"] == "picture" and x["src"] == "chat" for x in beat(v, 3)["notes"]) and "\x00" not in beat(v, 3)["notes"][-1]["title"] and any(x["code"] == "picture" for x in beat(v, 5)["notes"]))
pn = next(r for r in api(S, root, op="state")["panel"]["rows"] if r["group"] == "picture"); ok(pn["state"] == "notes" and "2 notes" in pn["summary"], pn)
r = api(S, root, op="paste", text="[]"); ok(r["ok"] is False and r["need_confirm"], r)
r = api(S, root, op="paste", text="[]", replace=True); ok(r["ok"] and r["n"] == 0 and not any(x["code"] == "picture" for b in view(S)["beats"] for x in b["notes"]))
api(S, root, op="paste", text='[{"item": 2, "problem": "off"}]', replace=True); S.attach_media(2, MF.png(tempfile.mkdtemp(), "q.png", "1920x1080"), orig_name="q.png", origin="own", ai_class="none")
v = view(S); ok(not any(x["code"] == "picture" for x in beat(v, 2)["notes"]) and v["cnt"]["chat_stale"] == 1, "a pasted note is dropped when its beat changes")
api(S, root, op="clear_chat"); ok(not RC.read_state(S)["chat"])
IA.apply(S, root, {"section": "review", "value": {**IA.read_value(S, "review", {})[0], "check_picture": "off"}, "scope": "video"}); api(S, root, op="paste", text='[{"item": 1, "problem": "x"}]', replace=True)
ok(not any(x["code"] == "picture" for b in view(S)["beats"] for x in b["notes"]), "picture check off hides pasted notes")

# ================================================================= 11. the Inspector section, ops, hostile
S, root = fresh(); val, extra = IA.read_value(S, "review", {}); ok(val["check_licence"] == "blocker" and val["long_still_s"] == 20 and val["reset_words"] is True, val)
for bad in ({**val, "check_licence": "maybe"}, {**val, "long_still_s": 1}, {**val, "reset_words": "yes"}, {**val, "extra": 1}):
    try: IA.apply(S, root, {"section": "review", "value": bad, "scope": "video"}); ok(False, bad)
    except ValueError: ok(True)
ok(IA.get(S, {"section": "review"})["value"]["check_label"] == "blocker")
ok({"state", "beat", "player", "packet", "export_md"} <= set(vidguard.READ_OPS), "read ops are not refused for a stale tab")
ok(RA.act(S, root, {"op": "nope"})["ok"] is False and RA.act(S, root, None)["ok"] is False)
r = vidguard.run(S, {"op": "approve", "beat": 1, "_vid": "other/video"}, lambda a: RA.act(S, root, a)); ok(r["ok"] is False and r["stale"] is True, r)
r = vidguard.run(S, {"op": "beat", "beat": 1, "_vid": "other/video"}, lambda a: RA.act(S, root, a)); ok(r["ok"], "a read from a stale tab is allowed")
S.close_video(); r = RA.act(S, root, {"op": "state"}); ok(r["ok"] is False and "Open or create" in r["error"], r)
# two tabs: both approve the same beat at once -> one approval, no corrupt json
S, root = fresh(); k = beat(view(S), 1)["key"]
import threading
ts = [threading.Thread(target=lambda: api(S, root, op="approve", beat=1, key=k)) for _ in range(6)]; [t.start() for t in ts]; [t.join() for t in ts]
ok(len([a for a in RC.read_state(S)["approvals"] if a["beat"] == 1]) == 1 and json.load(open(os.path.join(S.dir, "review_state.json")))["v"] == 1, "six simultaneous approvals leave one entry and valid JSON")

# ================================================================= 12. one beat, 300 beats
S1, root1 = fresh(paras=["A single short beat of narration here."]); v = view(S1); ok(v["cnt"]["n"] == 1); r = api(S1, root1, op="approve", beat=1, key=v["beats"][0]["key"]); ok(r["ok"] and r["next"] is None)
paras = [f"Beat number {i} says something specific about aqueduct {i} and its channel." for i in range(300)]
from studio.session import Session
root3 = tempfile.mkdtemp(); S3 = Session(root3, F.make_engine); F.prep(S3, root3, paras); S3.set_section("subtitle_style", spec.validate("subtitle_style", {}))
for b in S3.beats(): S3.set_beat_card(b.id, "c", f"t{b.id}")
t0 = time.time(); v = view(S3); first = time.time() - t0; t0 = time.time(); api(S3, root3, op="state"); cached = time.time() - t0
ok(v["cnt"]["n"] >= 300, v["cnt"]["n"]); print(f"  300 beats: first view {first:.2f}s, cached state {cached * 1000:.0f} ms, facts_open ", end="")
t0 = time.time(); [T.facts_open(S3) for _ in range(5)]; print(f"{(time.time() - t0) / 5 * 1000:.0f} ms")
ok(first < 20 and cached < 1.0, (first, cached))
t0 = time.time(); r = api(S3, root3, op="approve_clean", expect=v["cnt"]["clean"]); ok(r["ok"], r); ap = time.time() - t0
t0 = time.time(); r = api(S3, root3, op="approve", beat=1, key=beat(view(S3), 1)["key"]); one = time.time() - t0; print(f"  approve all clean {ap:.2f}s, one approve {one * 1000:.0f} ms")
print(f"test_review OK ({N[0]} checks)")
