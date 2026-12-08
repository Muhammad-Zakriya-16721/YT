"""Voice step backend (v3-05): state, counts equal to steps.py, make/make-all/remake-stale/stop, takes (cap 3, use, outdated, delete, kill repair), old clip plays while a new one is made, heard marks, edit -> stale,
voice change -> stale, lock seed, the < 1 s rule with 300 paragraphs, corrupt/zero-byte/wrong-rate wavs, concurrent writers, the new-voice drawer checks. Run: python3 tests/test_voice_api.py"""
import sys, os, tempfile, json, time, threading, wave; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import voice_api as V, script_api as SA, steps, takes, voices, audio, storage, store
from studio.session import Session
from studio.jobs import Engine
from studio.align import WordTime
from studio.progress_hook import Cancelled

GATE = {"on": False, "ev": threading.Event(), "seen": threading.Event()}
class FakeTTS:
    fail = False
    def __call__(self, text, steps_, cfg, seed, on_iter, should_cancel):
        if FakeTTS.fail: raise RuntimeError("model out of memory (fake)")
        if GATE["on"]:
            GATE["seen"].set(); GATE["ev"].wait(20)
            if should_cancel(): raise Cancelled()
        on_iter(1); n = int(24000 * len(text) / 13.0); t = np.linspace(0, 1, n)
        return (0.1 * np.sin(2 * np.pi * (200 + seed % 50) * t)).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
def mk(paras, voice="narr"):
    root = tempfile.mkdtemp(); S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
    clip = os.path.join(root, "c.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 8))).astype(np.float32), 24000)
    for vid in ("narr", "other"):
        v = voices.save_voice(S.shared, vid, clip, prompt_text="Hello there this is a test.", consent_note="mine"); voices.set_transcript(S.shared, v["id"], "Hello there this is a test.", True)
    S.new_video("History", 1, "Aqueducts", paras, voice, voice_sig=voices.signature(voices.load_voice(S.shared, voice)))
    V.ensure_hook(S)
    return root, S
def act(S, root, **a):
    ask = a.pop("ask", False)                                  # ask=True: the call shows the "this deletes older takes" question; every other make agrees (trim) so the old checks keep their meaning
    if a.get("op") in ("make", "make_all", "make_stale") and not ask:
        a["trim"] = True
    return V.act(S, root, a)
def st(S, root): return V.state(S, root)
def wait(S): S.engine.join(60)
n_checks = 0
def ok(c, msg=""):
    global n_checks; n_checks += 1; assert c, msg

root, S = mk(["First paragraph here.", "Second one follows now.", "Third and last."])
s = st(S, root)
ok(s["open"] and s["counts"] == {"n": 3, "audio": 0, "heard": 0, "stale": 0, "damaged": 0, "failed": 0}, s["counts"])
ok([p["status"] for p in s["paragraphs"]] == ["no audio"] * 3 and s["detail"]["i"] == 0 and s["detail"]["takes"] == [] and s["detail"]["audio"] is None)
ok({v["id"] for v in s["voices"]} == {"narr", "other"} and s["warm"] == {"known": False}, s["warm"])
ok(act(S, root, op="nonsense")["ok"] is False and act(S, root, op="make", i=9)["error"] == "paragraph 9 does not exist")
# --- make ONE clip: answers at once, state goes generating -> to hear, one take recorded
GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear()
t0 = time.time(); r = act(S, root, op="make", i=1); dt = time.time() - t0
ok(r["ok"] and dt < 1.0, f"make took {dt:.2f}s")
ok(GATE["seen"].wait(10)); s = st(S, root)
ok(s["paragraphs"][1]["status"] == "generating" and s["engine"]["state"] == "running" and s["queue"]["rows"][0]["state"] == "running" and s["queue"]["rows"][0]["pi"] == 1)
ok(s["paragraphs"][0]["status"] == "no audio", "others are switched off for a single make, not queued")
ok(act(S, root, op="make", i=1)["error"].startswith("A clip is being made"))
GATE["ev"].set(); wait(S); GATE["on"] = False
s = st(S, root); p1 = s["paragraphs"][1]
ok(p1["status"] == "to hear" and p1["has_audio"] and p1["duration"] > 0 and s["counts"]["audio"] == 1 and s["queue"]["rows"][0]["state"] == "done")
d = V.detail(S, root, 1); ok(len(d["takes"]) == 1 and d["takes"][0]["current"] and d["takes"][0]["usable"] and d["peaks"] and len(d["peaks"]) == V.PEAKS and d["audio"]["rel"] == "audio/p02.wav")
ok(os.path.exists(os.path.join(S.dir, "audio", "takes", "p02_t1.wav")) and json.load(open(os.path.join(S.dir, "takes.json")))["p02"][0]["id"] == 1)
# --- counts rule is the ONE rule in steps.py (rail == frame == facts)
f = steps.facts_open(S); ok(f["audio_ok"] == s["counts"]["audio"] and f["heard"] == s["counts"]["heard"] and f["audio_stale"] == s["counts"]["stale"])
# --- remake: the old clip stays a take and keeps playing while the new one is made; seed changes, 2 takes
GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear(); seed1 = S.project["paragraphs"][1]["seed"]
ok(act(S, root, op="make", i=1, redo=True)["ok"]); ok(GATE["seen"].wait(10))
d = V.detail(S, root, 1); ok(d["audio"] is None and d["old"] and d["old"]["same_text"] and d["old"]["url"]["rel"].endswith("p02_t1.wav"), d["old"])
ok(st(S, root)["counts"]["audio"] == 0 and st(S, root)["paragraphs"][1]["status"] == "generating")
GATE["ev"].set(); wait(S); GATE["on"] = False
d = V.detail(S, root, 1); ok([t["id"] for t in d["takes"]] == [1, 2] and [t["current"] for t in d["takes"]] == [False, True] and d["takes"][1]["seed"] == seed1 + 100 and d["old"] is None, d["takes"])
# --- use an earlier take: becomes current, heard/check cleared, refused while running; take 1 now current
r = act(S, root, op="use_take", i=1, take=1); ok(r["ok"] and "take 1" in r["toast"]["text"], r)
d = V.detail(S, root, 1); ok([t["current"] for t in d["takes"]] == [True, False] and S.project["paragraphs"][1]["audio_file"] == "audio/p02.wav")
ok(act(S, root, op="use_take", i=1, take=7)["error"] == "That take no longer exists.")
# --- limit of 5 UNPINNED takes (v3-23): the 6th make asks first (needs_trim), nothing is deleted silently; pinned takes are never removed by the app
for _ in range(3):
    act(S, root, op="make", i=1, redo=True); wait(S)
d = V.detail(S, root, 1); ok(sorted(t["id"] for t in d["takes"]) == [1, 2, 3, 4, 5] and d["limit"] == 5 and d["drop_next"] == [1] and d["takes"][-1]["current"], [t["id"] for t in d["takes"]])
r = act(S, root, ask=True, op="make", i=1, redo=True); ok(r["ok"] is False and r["code"] == "needs_trim" and r["drops"] == [{"i": 1, "takes": [1]}] and "deletes 1 older take" in r["error"], r)
ok(os.path.exists(os.path.join(S.dir, "audio", "takes", "p02_t1.wav")) and S.engine.state not in ("running", "pausing") and len(V.detail(S, root, 1)["takes"]) == 5)      # nothing started, nothing deleted
ok(act(S, root, op="pin_take", i=1, take=1, pinned=True)["ok"] and V.detail(S, root, 1)["takes"][0]["pinned"] and V.detail(S, root, 1)["drop_next"] == [])        # a kept take does not count against the limit of 5 unpinned
ok(act(S, root, ask=True, op="make", i=1, redo=True)["ok"]); wait(S)       # room again: no question, nothing deleted
r = act(S, root, ask=True, op="make", i=1, redo=True); ok(r["code"] == "needs_trim" and r["drops"] == [{"i": 1, "takes": [2]}], r)       # 5 unpinned again (2..6): take 2 is the oldest, take 1 is safe
ok(act(S, root, op="make", i=1, redo=True, trim=True)["ok"]); wait(S)
d = V.detail(S, root, 1); ok(sorted(t["id"] for t in d["takes"]) == [1, 3, 4, 5, 6, 7] and d["kept"] == 1 and d["takes"][0]["pinned"], [t["id"] for t in d["takes"]])
ok(os.path.exists(os.path.join(S.dir, "audio", "takes", "p02_t1.wav")) and not os.path.exists(os.path.join(S.dir, "audio", "takes", "p02_t2.wav")))
ok(json.load(open(os.path.join(S.dir, "takes.json")))["p02"][0]["pinned"] is True)
try: takes.trim(S.dir, 1, [1]); ok(False, "trim must refuse a kept take")
except ValueError as e: ok("kept take" in str(e))
ok(act(S, root, op="pin_take", i=1, take=99)["error"] == "That take no longer exists.")
ok(act(S, root, op="delete_take", i=1, take=7)["error"] == "That take is the current clip. Use another take first.")
ok(act(S, root, op="delete_take", i=1, take=1)["ok"] and len(V.detail(S, root, 1)["takes"]) == 5)       # the person's own Delete removes even a kept take
ok(V.detail(S, root, 1)["drop_next"] == [3])
# make_all / make_stale go through the same question
# --- a take made from other text cannot be used (listed as outdated)
act(S, root, op="edit", i=1, text="Second one follows, changed."); s = st(S, root); p = s["paragraphs"][1]
ok(p["status"] == "stale" and p["stale"] and not p["has_audio"] and s["counts"]["stale"] == 1)
d = V.detail(S, root, 1); ok(d["old"] and not d["old"]["same_text"] and all(not t["usable"] for t in d["takes"]), d)
ok("earlier text" in act(S, root, op="use_take", i=1, take=4)["error"])
act(S, root, op="undo", i=1); s = st(S, root); ok(s["paragraphs"][1]["status"] in ("stale", "no audio"))
r = act(S, root, ask=True, op="make", i=1); ok(r.get("code") == "needs_trim")      # 5 unpinned takes already: asks first
act(S, root, op="make", i=1, trim=True); wait(S)
# --- heard marks: need audio, persist, a text change clears them
ok(act(S, root, op="heard", i=0, mark="ok")["error"] == "There is no audio to mark yet.")
r = act(S, root, op="heard", i=1, mark="ok"); ok(r["state"]["paragraphs"][1]["status"] == "heard" and r["state"]["counts"]["heard"] == 1)
ok(act(S, root, op="heard", i=1, mark="redo")["state"]["paragraphs"][1]["status"] == "redo" and act(S, root, op="heard", i=1, mark=None)["state"]["paragraphs"][1]["status"] == "to hear")
act(S, root, op="heard", i=1, mark="ok"); act(S, root, op="edit", i=1, text="Second again."); ok(st(S, root)["paragraphs"][1]["heard"] is None)
# --- make all that are left / remake stale / stop
GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear()
r = act(S, root, ask=True, op="make_all"); ok(r.get("code") == "needs_trim" and r["drops"][0]["i"] == 1, r)      # make_all asks too (paragraph 2 has 5 unpinned takes)
r = act(S, root, op="make_all", trim=True); ok(r["ok"] and r["n"] == 3, r); GATE["seen"].wait(10); s = st(S, root)
ok(s["engine"]["state"] == "running" and s["engine"]["current"] == 0 and s["queue"]["waiting"] == [1, 2], (s["engine"], s["queue"]))
ok(act(S, root, op="make_all")["error"] == "Clips are already being made." and act(S, root, op="voice", voice="other")["error"].startswith("Clips are being made"))
r = act(S, root, op="stop"); ok(r["ok"] and r["state"]["engine"]["stopping"] is True)
GATE["ev"].set(); wait(S); GATE["on"] = False; s = st(S, root)
ok(s["engine"]["state"] == "idle" and s["counts"]["audio"] == 1 and s["paragraphs"][0]["status"] == "to hear" and s["paragraphs"][1]["status"] == "stale" and s["counts"]["stale"] == 1, (s["engine"]["state"], [p["status"] for p in s["paragraphs"]]))
ok(act(S, root, op="stop")["error"] == "Nothing is being made.")
r = act(S, root, op="make_all"); wait(S); s = st(S, root); ok(s["counts"]["audio"] == 3 and act(S, root, op="make_all")["error"] == "Every paragraph already has audio.")
ok(act(S, root, op="make_stale")["error"] == "No clip is stale.")
# --- voice change: refused for an unknown voice; marks every clip stale (old clips stay takes); remake stale queues exactly those
ok(act(S, root, op="voice", voice="nobody")["error"] == "That voice was not found.")
r = act(S, root, op="voice", voice="other"); ok(r["ok"] and r["stale"] == 3 and r["state"]["video"]["voice"] == "other" and r["state"]["counts"]["audio"] == 0 and all(p["status"] == "stale" for p in r["state"]["paragraphs"]), r)
ok(all(p["stale"]["why"] == "voice" for p in r["state"]["paragraphs"]) and V.detail(S, root, 0)["old"] is not None)
ok(act(S, root, op="voice", voice="other")["ok"])
r = act(S, root, op="make_stale", trim=True); ok(r["ok"] and r["n"] == 3); wait(S); s = st(S, root); ok(s["counts"] == {"n": 3, "audio": 3, "heard": 0, "stale": 0, "damaged": 0, "failed": 0}, s["counts"])
# a voice without a confirmed transcript is refused with the reason
v = voices.save_voice(S.shared, "raw", os.path.join(S.shared, "c.wav"), prompt_text="", consent_note="mine")
ok("confirmed transcript" in act(S, root, op="voice", voice="raw")["error"])
# --- lock seed: the seed stays on a remake
S.engine.set_setting("lock_seed", True); seed = S.project["paragraphs"][0]["seed"]; act(S, root, op="make", i=0, redo=True); wait(S); ok(S.project["paragraphs"][0]["seed"] == seed)
S.engine.set_setting("lock_seed", False); act(S, root, op="make", i=0, redo=True); wait(S); ok(S.project["paragraphs"][0]["seed"] == seed + 100)
# --- a settings change (cfg is part of the clip fingerprint) throws the clips away: they show as stale (why: settings), the old take still plays, Remake stale remakes them
S.engine.set_setting("cfg", 1.5); s = st(S, root)
ok(all(p["status"] == "stale" and p["stale"]["why"] == "settings" for p in s["paragraphs"]) and s["counts"]["stale"] == 3 and s["counts"]["audio"] == 0 and V.detail(S, root, 0)["old"] is not None, [(p["status"], p["stale"]) for p in s["paragraphs"]])
r = act(S, root, op="make_stale", trim=True); ok(r["ok"] and r["n"] == 3); wait(S); s = st(S, root); ok(s["counts"] == {"n": 3, "audio": 3, "heard": 0, "stale": 0, "damaged": 0, "failed": 0}, s["counts"])
S.engine.set_setting("cfg", 2.0); act(S, root, op="make_stale", trim=True); wait(S); ok(st(S, root)["counts"]["audio"] == 3)
# a stopped remake (same text, same settings) is NOT stale: the old take is still usable
GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear(); act(S, root, op="make", i=0, redo=True); GATE["seen"].wait(10); S.engine.request_stop("now"); GATE["ev"].set(); wait(S); GATE["on"] = False
s = st(S, root); ok(s["paragraphs"][0]["status"] == "no audio" and V.detail(S, root, 0)["old"]["same_text"] is True, s["paragraphs"][0]["status"])
act(S, root, op="make", i=0); wait(S)
# --- failure: chip failed + human message + Retry works
FakeTTS.fail = True; act(S, root, op="make", i=2, redo=True); wait(S); s = st(S, root); p = s["paragraphs"][2]
ok(p["status"] == "failed" and "ran out of memory" in p["error"]["msg"] and s["queue"]["rows"][0]["state"] == "failed" and s["counts"]["failed"] == 1 and s["engine"]["error"])
FakeTTS.fail = False; ok(act(S, root, op="make", i=2)["ok"]); wait(S); ok(st(S, root)["paragraphs"][2]["status"] == "to hear")
# --- kill repair: a clip whose take record was lost (killed between the clip and its record) is recorded the next time it is looked at; .part files never count
q = S.project["paragraphs"][0]; os.remove(os.path.join(S.dir, "takes.json")); ok(V.detail(S, root, 0)["takes"] != [] and takes.current_id(S.dir, 0, q) is not None)
open(os.path.join(S.dir, "audio", "takes", "p01_t99.wav.part"), "wb").write(b"half"); ok(all(".part" not in t["url"]["rel"] for t in V.detail(S, root, 0)["takes"]))
lf = list(storage.list_files(S.dir)); lf = [f if isinstance(f, str) else f.get("path", f.get("rel")) for f in lf]
ok(not any(f.endswith(".part") for f in lf) and any(f.startswith("audio/takes/") for f in lf) and "takes.json" in lf, lf[:14])
# --- hostile wavs: zero-byte / corrupt / wrong rate must never crash state; use_take refuses a damaged take
open(os.path.join(S.dir, "audio", "p03.wav"), "wb").close(); s = st(S, root); ok(V.detail(S, root, 2)["peaks"] is None)
tk = V.detail(S, root, 0)["takes"][-1]; open(os.path.join(S.dir, tk["url"]["rel"]), "wb").write(b"RIFFgarbage")
ok(act(S, root, op="use_take", i=0, take=tk["id"])["ok"] is False)
audio.write_wav(os.path.join(S.dir, "audio", "p01.wav"), (0.1 * np.sin(np.linspace(0, 300, 8000 * 3))).astype(np.float32), 8000); ok(V.detail(S, root, 0)["peaks"] is not None)
# damaged clips: zero-byte p03 (above) is 'damaged', not ready, not counted, blocks Next (steps agree); an 8 kHz clip uses its real length and says so
s = st(S, root); p3 = s["paragraphs"][2]
ok(p3["status"] == "damaged" and not p3["has_audio"] and p3["duration"] is None and s["counts"]["damaged"] == 1 and s["counts"]["audio"] == 2, (p3["status"], s["counts"]))
f = steps.facts_open(S); ok(f["audio_ok"] == 2 and not steps.derive(f)["steps"][1]["done"], f["audio_ok"])
audio.write_wav(os.path.join(S.dir, "audio", "p03.wav"), (0.1 * np.sin(np.linspace(0, 300, 8000 * 3))).astype(np.float32), 8000)
p3 = st(S, root)["paragraphs"][2]; ok(p3["status"] != "damaged" and abs(p3["duration"] - 3.0) < 0.1 and "Sample rate 8 kHz" in p3["note"] and "The file wins" in p3["note"], p3)
open(os.path.join(S.dir, "audio", "p03.wav"), "wb").write(b"RIFF" + b"\x00" * 80); ok(st(S, root)["paragraphs"][2]["status"] == "damaged")
r = act(S, root, op="make", i=2, redo=True); wait(S); ok(st(S, root)["paragraphs"][2]["status"] == "to hear")
# --- selection, filter persist; a paragraph over the limit is flagged, not crashed
ok(act(S, root, op="select", i=2)["state"]["selected"] == 2 and act(S, root, op="filter", filter="stale")["state"]["filter"] == "stale" and act(S, root, op="filter", filter="x")["ok"] is False)
S2 = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S2.open_video("History", 1, "Aqueducts"); s2 = V.state(S2, root); ok(s2["selected"] == 2 and s2["filter"] == "stale")
# --- concurrency: 40 heard writes from 8 threads while the page polls: no lost mark, no broken JSON
root3, S3 = mk(["Para %d is here." % i for i in range(8)]); act(S3, root3, op="make_all"); wait(S3)
def hammer(i):
    for k in range(5):
        act(S3, root3, op="heard", i=i, mark="ok"); V.state(S3, root3)
th = [threading.Thread(target=hammer, args=(i,)) for i in range(8)]; [t.start() for t in th]; [t.join() for t in th]
s3 = V.state(S3, root3); ok(s3["counts"]["heard"] == 8 and all(p["heard"] == "ok" for p in s3["paragraphs"]), s3["counts"]); json.load(open(os.path.join(S3.dir, "script_ui.json")))
# --- lost update between the Script API (edit) and the Voice step (heard marks): both take store.UI_LK
from studio import script_api as SAPI
root6, S6 = mk(["Para %d is here." % i for i in range(8)]); act(S6, root6, op="make_all"); wait(S6)
import random
def edits(n):
    for k in range(n): SAPI.act(S6, root6, {"op": "edit", "i": 0, "text": "Para zero edited %d." % (k + random.random())})
def mark_once(i, d):
    time.sleep(d); act(S6, root6, op="heard", i=i, mark="ok")
lost = 0
for rnd in range(10):
    for i in range(1, 8): act(S6, root6, op="heard", i=i, mark=None)
    th = [threading.Thread(target=edits, args=(25,))] + [threading.Thread(target=mark_once, args=(i, random.random() * 0.15)) for i in range(1, 8)]; [x.start() for x in th]; [x.join() for x in th]
    s6 = V.state(S6, root6); lost += sum(1 for i in range(1, 8) if s6["paragraphs"][i]["heard"] != "ok")
ok(lost == 0, f"{lost} heard marks lost to a concurrent edit in 10 rounds")
# --- the < 1 s rule with 300 paragraphs (one project save, not one per paragraph) and a 10k-char paragraph
big = ["Paragraph number %d of the long script." % i for i in range(300)]; big[7] = "word " * 2000
root4, S4 = mk(big); GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear()
t0 = time.time(); r = act(S4, root4, op="make", i=5); dt = time.time() - t0; ok(r["ok"] and dt < 1.0, f"300 paragraphs: make took {dt:.2f}s")
t0 = time.time(); s4 = V.state(S4, root4); dt = time.time() - t0; ok(dt < 1.0 and len(s4["paragraphs"]) == 300, f"state took {dt:.2f}s"); ok(V.detail(S4, root4, 7)["hints"])
GATE["ev"].set(); wait(S4); GATE["on"] = False
t0 = time.time(); r = act(S4, root4, op="make_all"); dt = time.time() - t0; ok(r["ok"] and dt < 1.0, f"300 paragraphs: make_all took {dt:.2f}s"); S4.engine.request_stop("now"); wait(S4)
# --- 2000 paragraphs (the limit): state and a single make stay fast
root5, S5 = mk(["Paragraph number %d of the very long script, with a few more words in it." % i for i in range(2000)])
t0 = time.time(); V.state(S5, root5); first = time.time() - t0; t0 = time.time(); V.state(S5, root5); again = time.time() - t0
GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear(); t0 = time.time(); r = act(S5, root5, op="make", i=1000); dt = time.time() - t0
ok(r["ok"] and dt < 1.5, f"2000 paragraphs: make + state took {dt:.2f}s (first state {first:.2f}s, next {again:.2f}s)"); GATE["ev"].set(); wait(S5); GATE["on"] = False
# --- poll with the same sig is cheap (no paragraphs in the answer)
s = V.state(S3, root3); r = act(S3, root3, op="poll", sig=s["sig"], slim=True)["state"]; ok(r.get("same") is True and "paragraphs" not in r and "queue" in r)
# --- the new-voice drawer: clip check rows, save needs name + consent + words, WAV only
good = os.path.join(root, "good.wav"); audio.write_wav(good, (0.3 * np.sin(np.linspace(0, 6000, 24000 * 12)) * (0.5 + 0.5 * np.sin(np.linspace(0, 30, 24000 * 12)))).astype(np.float32), 24000)
r = act(S, root, op="check_clip", path=good); ok(r["ok"] and [x["id"] for x in r["rows"]] == ["length", "clipping", "level", "noise"] and r["duration"] == 12.0, r)
short = os.path.join(root, "short.wav"); audio.write_wav(short, (0.3 * np.sin(np.linspace(0, 300, 24000 * 2))).astype(np.float32), 24000)
r = act(S, root, op="check_clip", path=short); ok(r["ok"] and r["rows"][0]["ok"] is False and r["issues"], r)
junk = os.path.join(root, "junk.wav"); open(junk, "wb").write(b"not audio"); ok("not a readable WAV" in act(S, root, op="check_clip", path=junk)["error"])
empty = os.path.join(root, "empty.wav"); open(empty, "wb").close(); ok(act(S, root, op="check_clip", path=empty)["ok"] is False)
ok(act(S, root, op="check_clip", path=os.path.join(root, "missing.wav"))["ok"] is False and "did not arrive" in act(S, root, op="check_clip", path="")["error"])
ok(act(S, root, op="save_voice", path=good, name="", text="x", consent="c")["error"] == "Give the voice a name.")
ok("Tick the box" in act(S, root, op="save_voice", path=good, name="N3", text="x", consent="")["error"])
r = act(S, root, op="save_voice", path=good, name="Narrator v3", text=" ".join(["spoken"] * 24), consent="my own", confirmed=True); ok(r["ok"] and r["id"] == "Narrator_v3" and r["ready"] and any(v["id"] == "Narrator_v3" and v["issues"] == [] or v["id"] == "Narrator_v3" for v in r["voices"]), r)
r = act(S, root, op="save_voice", path=good, name="Unconfirmed", text="Some words.", consent="my own", confirmed=False); ok(r["ok"] and r["ready"] is False)
# --- v3-23: dB wording, words rule (26 s + "Hi" refused), Whisper transcribe op, live words check
r = act(S, root, op="check_clip", path=good); lv = [x for x in r["rows"] if x["id"] == "level"][0]; nz = [x for x in r["rows"] if x["id"] == "noise"][0]
ok("dB" in lv["note"] and "0.6" not in lv["note"] and "peak 0." not in lv["note"] and "dB quieter than your voice" in nz["note"] or "very clean" in nz["note"], (lv, nz))
long26 = os.path.join(root, "long26.wav"); audio.write_wav(long26, (0.3 * np.sin(np.linspace(0, 9000, 24000 * 26)) * (0.5 + 0.5 * np.sin(np.linspace(0, 40, 24000 * 26)))).astype(np.float32), 24000)
r = act(S, root, op="save_voice", path=long26, name="Hi voice", text="Hi", consent="my own", confirmed=True); ok(r["ok"] is False and "too few" in r["error"] and "0.04 words a second" in r["error"], r)
ok(not any(v["name"] == "Hi voice" for v in act(S, root, op="voices")["voices"]))
r = act(S, root, op="save_voice", path=long26, name="Many words", text=" ".join(["word"] * 400), consent="my own", confirmed=True); ok(r["ok"] is False and "too many" in r["error"], r)
r = act(S, root, op="save_voice", path=long26, name="Right words", text=" ".join(["word"] * 60), consent="my own", confirmed=True); ok(r["ok"] is True, r)
r = act(S, root, op="save_voice", path=long26, name="Unconfirmed hi", text="Hi", consent="my own", confirmed=False); ok(r["ok"] and r["ready"] is False, r)      # an unconfirmed guess is allowed to be anything: it cannot be used until confirmed
r = act(S, root, op="check_words", path=long26, text="Hi"); ok(r["ok"] and r["check"]["level"] == "stop" and r["check"]["stop_range"] == [0.8, 5.0] and r["check"]["warn_range"] == [1.5, 3.8] and r["duration"] == 26.0, r)
r = act(S, root, op="check_words", path=long26, text=" ".join(["word"] * 30)); ok(r["check"]["level"] == "warn" and "short" in r["check"]["msg"], r)       # 1.15 words per second
r = act(S, root, op="check_words", path=long26, text=" ".join(["word"] * 60), guess="completely different sentence here"); ok(r["check"]["level"] == "warn" and r["check"]["similarity"] < 0.6 and "Whisper heard" in r["check"]["msg"], r)
r = act(S, root, op="check_words", path=short, text="Hi"); ok(r["check"]["level"] == "ok", r)      # clips under 3 s are not judged by pace
ok("not available" in act(S, root, op="transcribe_clip", path=good)["error"])
S.voice_test_checker = lambda p: " the water came down out of the hills "
r = act(S, root, op="transcribe_clip", path=good); ok(r["ok"] and r["guess"] == "the water came down out of the hills", r)
S.voice_test_checker = lambda p: "  "; ok("no words" in act(S, root, op="transcribe_clip", path=good)["error"])
S.voice_test_checker = None
ok("did not arrive" in act(S, root, op="transcribe_clip", path="")["error"])
# --- closed state is honest
Sn = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); sn = V.act(Sn, Sn.root, {"op": "poll"})["state"]; ok(sn["open"] is False and V.act(Sn, Sn.root, {"op": "make", "i": 0})["error"] == "Open or create a video first.")
print(f"test_voice_api OK ({n_checks} checks)")
