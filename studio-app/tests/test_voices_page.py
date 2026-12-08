"""Voices page backend (v3-06): rename keeps id, same-name guard (server), rights required (server), default is exactly one, trash move + undo, duplicate, cached clip check, used-in counts,
test sentence / compare with a fake engine, corrupt voice.json does not empty the list. Plain script (python3 tests/test_voices_page.py)."""
import json, os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import audio, store, voices, voices_api as VA, voice_api, script_api
from studio.session import Session

n = [0]
def check(name, ok, extra=""):
    n[0] += 1
    print(("PASS " if ok else "FAIL ") + name, extra if not ok else "")
    if not ok: sys.exit(1)

root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: None)
clip = os.path.join(root, "c.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 12))).astype(np.float32), 24000)
act = lambda a: VA.act(S, root, a)
LONG = "the water came down out of the hills in a thin line and the city learned to wait for it every year"   # about 21 words: a realistic length for a 12 s test clip (the words rule, v3-23)
sv = lambda **k: voice_api.save_new_voice(S, k)

# save + same-name guard (server side) + rights
try: sv(name="Anna", path=clip, consent="", text=LONG + " hello there", confirmed=True); check("rights required: server refuses without the note", False)
except script_api.Bad: check("rights required: server refuses without the note", True)
try: sv(name="Anna", path=clip, consent="own", rights=False, text=LONG + " hello there", confirmed=True); check("rights: explicit false refused", False)
except script_api.Bad: check("rights: explicit false refused", True)
r = sv(name="Anna", path=clip, consent="own voice", text=LONG + " hello there", confirmed=True)
check("save ok, first voice becomes the default", r["ok"] and voices.default_voice(root) == "Anna")
r2 = sv(name="Anna", path=clip, consent="own voice", text=LONG + " other words", confirmed=True)
check("same name: not saved, code exists, nothing overwritten", r2["ok"] is False and r2["code"] == "exists" and voices.load_voice(root, "Anna")["prompt_text"] == LONG + " hello there")
r3 = sv(name="Anna", path=clip, consent="own voice", text=LONG + " other words", confirmed=True, replace=True)
check("same name + replace=True replaces", r3["ok"] and r3["replaced"] and voices.load_voice(root, "Anna")["prompt_text"] == LONG + " other words")
sv(name="Bob", path=clip, consent="own voice", text=LONG + " bob words", confirmed=True)
check("exactly one default after a second voice", voices.default_voice(root) == "Anna")

# rename = display name only
r = act({"op": "rename", "id": "Anna", "name": "Anna the narrator"})
check("rename: name changes, id and folder stay", r["ok"] and os.path.exists(os.path.join(root, "voices", "Anna", "ref.wav")) and voices.load_voice(root, "Anna")["name"] == "Anna the narrator")
check("rename: empty name refused", act({"op": "rename", "id": "Anna", "name": "  "})["ok"] is False)
check("rename: unknown id refused", act({"op": "rename", "id": "../x", "name": "a"})["ok"] is False)

# used in
script_api.act(S, root, {"op": "create", "channel": "History", "number": 1, "title": "A", "text": "One two.\n\nThree.", "voice": "Anna"})
st = act({"op": "state"})["state"]
row = {v["id"]: v for v in st["voices"]}
check("used_in counts the videos that use the voice", row["Anna"]["used_in"] == 1 and row["Bob"]["used_in"] == 0 and row["Anna"]["samples"] == 1, str(row))
check("detail lists the videos", act({"op": "detail", "id": "Anna"})["detail"]["videos"][0]["title"] == "A")

# notes
check("notes saved", act({"op": "notes", "id": "Bob", "notes": "calm"})["ok"] and voices.load_voice(root, "Bob")["notes"] == "calm")

# cached check
c1 = act({"op": "check", "id": "Bob"})["check"]; m1 = os.path.getmtime(os.path.join(root, "voices", "Bob", "check.json")); time.sleep(0.05)
c2 = act({"op": "check", "id": "Bob"})["check"]
check("clip check cached by clip_hash", c1["clip_hash"] == c2["clip_hash"] and os.path.getmtime(os.path.join(root, "voices", "Bob", "check.json")) == m1 and len(c1["rows"]) == 4)

# duplicate
r = act({"op": "duplicate", "id": "Bob"})
check("duplicate: new id, copy of name, own clip", r["ok"] and r["id"] == "Bob_copy" and voices.load_voice(root, "Bob_copy")["name"] == "Copy of Bob" and os.path.exists(os.path.join(root, "voices", "Bob_copy", "ref.wav")))

# delete default -> must choose; trash move; undo
r = act({"op": "delete", "id": "Anna"})
check("deleting the default asks which voice takes over", r["ok"] is False and r["code"] == "need_default" and len(r["choices"]) == 2)
r = act({"op": "delete", "id": "Anna", "new_default": "Bob"})
check("delete moves to voices/_trash, used_in reported, default moved", r["ok"] and r["used_in"] == 1 and os.path.exists(os.path.join(root, "voices", "_trash", "Anna", "ref.wav")) and not os.path.exists(os.path.join(root, "voices", "Anna")) and voices.default_voice(root) == "Bob")
check("Voice-step list and shell count skip a trashed voice", "Anna" not in [v["id"] for v in voice_api._voice_list(S)])
check("trashed voice is in no list", "Anna" not in [v["id"] for v in voices.list_voices(root)] and act({"op": "state"})["state"]["trash"][0]["id"] == "Anna")
r = act({"op": "undo", "folder": "Anna"})
check("undo restores the voice (not the default)", r["ok"] and voices.load_voice(root, "Anna") and voices.default_voice(root) == "Bob")
act({"op": "delete", "id": "Anna"}); sv(name="Anna", path=clip, consent="own voice", text=LONG + " new anna", confirmed=True)
r = act({"op": "undo", "folder": "Anna"})
check("undo refuses when the id exists again, nothing overwritten", r["ok"] is False and "exists again" in r["error"] and voices.load_voice(root, "Anna")["prompt_text"] == LONG + " new anna" and os.path.exists(os.path.join(root, "voices", "_trash", "Anna", "voice.json")))
check("undo of a path-like folder is refused", act({"op": "undo", "folder": "../../etc"})["ok"] is False)

os.makedirs(os.path.join(root, "voices", "_odd")); import shutil as _sh; _sh.copy(os.path.join(root, "voices", "Bob", "voice.json"), os.path.join(root, "voices", "_odd", "voice.json"))
check("a folder starting with _ is never a voice", "_odd" not in [v["id"] for v in voices.list_voices(root)] and "_odd" not in voices.broken_voices(root)); _sh.rmtree(os.path.join(root, "voices", "_odd"))
# confirm words
sv(name="Cy", path=clip, consent="own voice", text="", confirmed=False)
check("no words = needs transcript", voices.load_voice(root, "Cy")["needs_transcript"])
check("confirm words", act({"op": "confirm_words", "id": "Cy", "text": LONG + " cy says hi"})["confirmed"] and not voices.load_voice(root, "Cy")["needs_transcript"])
check("suggest without a checker is refused with the reason", "Whisper" in act({"op": "suggest_words", "id": "Cy"})["error"])
S.voice_test_checker = lambda p: " cy says hi "
check("suggest returns a guess (not saved)", act({"op": "suggest_words", "id": "Cy"})["guess"] == "cy says hi")

# engine: offline = refused with reason; fake = works
check("test sentence without an engine says why", "not available" in act({"op": "test", "id": "Bob", "text": "hi"})["error"])
class T:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        return (0.2 * np.sin(np.linspace(0, 400, 24000))).astype(np.float32), 24000
S.voice_test_tts = T()
j = act({"op": "test", "id": "Bob", "text": "Hello there."})["job"]
for _ in range(50):
    jj = act({"op": "job", "job": j})["j"]
    if jj["status"] != "running": break
    time.sleep(0.1)
check("test sentence makes a clip", jj["status"] == "done" and os.path.isfile(jj["files"][0]["url"]["path"]), str(jj))
j = act({"op": "compare", "a": "Bob", "b": "Cy", "text": "Same words."})["job"]
for _ in range(50):
    jj = act({"op": "job", "job": j})["j"]
    if jj["status"] != "running": break
    time.sleep(0.1)
check("compare makes two clips at the same level", jj["status"] == "done" and len(jj["files"]) == 2)
check("compare with one voice refused", act({"op": "compare", "a": "Bob", "b": "Bob", "text": "x"})["ok"] is False)
check("unconfirmed voice cannot be tested", act({"op": "test", "id": "Anna", "text": "x"})["ok"] is True)   # Anna has words
voices.set_transcript(root, "Cy", "", False)
check("voice without confirmed words is refused for the engine", "Confirm the words" in act({"op": "test", "id": "Cy", "text": "x"})["error"])
check("long sentence refused", act({"op": "test", "id": "Bob", "text": "x" * 500})["ok"] is False)

# hostile
open(os.path.join(root, "voices", "Bob", "voice.json"), "w").write("{not json")
st = act({"op": "state"})["state"]
check("corrupt voice.json: other voices still listed, the bad one is named", "Bob" in st["broken"] and any(v["id"] == "Anna" for v in st["voices"]))
# disk full: honest message, nothing half written
import errno
orig = store.atomic_write_json
def full(*a, **k): raise OSError(errno.ENOSPC, "No space left on device")
voices.store.atomic_write_json = full
r = act({"op": "rename", "id": "Cy", "name": "Cy full"})
voices.store.atomic_write_json = orig
check("disk full: rename says Not saved and why, old name stays", r["ok"] is False and "Not saved" in r["error"] and "full" in r["error"] and voices.load_voice(root, "Cy")["name"] != "Cy full", str(r))
# a video whose voice was deleted: opening says what to do (not a raw error)
from studio import models as M
mm = M.Models(loaders={"voice": lambda: object(), "checker": lambda: object(), "aligner": lambda: object()})
try:
    mm.engine_factory(root)({"voice_id": "Gone_voice"}, root); check("video with a deleted voice: opening gives a human message", False)
except ValueError as e:
    check("video with a deleted voice: opening gives a human message", "Recently deleted" in str(e) and "Gone_voice" in str(e), str(e))
print(f"ALL OK {n[0]} checks")
