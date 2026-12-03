"""Script page backend: create + validation, edit -> stale, Undo, heard marks (cleared on edit), make one / make all, peaks, error messages."""
import sys, os, tempfile, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import script_api as A
from studio.session import Session
from studio.jobs import Engine
from studio.align import WordTime
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
st = A.act(S, root, {"op": "poll"})["state"]
assert st["open"] is False and st["channels"] == [] and st["voices"] == []
# live counts
c = A.act(S, root, {"op": "count", "text": "One two three.\n\nIn 1066 [pause 1.5] it happened."})
assert c["paragraphs"] == 2 and c["words"] == 7 and c["est_s"] > 2.5, c
# validation is per field, nothing is created
r = A.act(S, root, {"op": "create", "channel": "", "number": 1.5, "title": " ", "text": ""})
assert not r["ok"] and set(r["errors"]) == {"channel", "number", "title", "text"}, r
assert A.act(S, root, {"op": "create", "channel": "../x", "number": 1, "title": "t", "text": "a"})["errors"]["channel"]
assert A.act(S, root, {"op": "create", "channel": "H", "number": 1, "title": "t", "text": "a" * 5000})["errors"]["text"]
assert A.act(S, root, {"op": "edit", "i": 0, "text": "x"}) == {"ok": False, "error": "Open or create a video first."}
r = A.act(S, root, {"op": "create", "channel": "History", "number": 1, "title": "Aqueducts", "text": "First paragraph here.\n\nSecond one follows.\n\nThird."})
assert r["ok"] and r["state"]["open"] and len(r["state"]["paragraphs"]) == 3 and r["state"]["channels"] == [{"name": "History", "next": 2}]
assert [p["status"] for p in r["state"]["paragraphs"]] == ["no audio"] * 3
assert not A.act(S, root, {"op": "create", "channel": "History", "number": 1, "title": "Aqueducts", "text": "x"})["ok"]          # same video again
# make audio for ONE paragraph only
r = A.act(S, root, {"op": "make", "i": 1}); assert r["ok"], r
S.engine.join(60)
st = A.act(S, root, {"op": "poll"})["state"]
assert [p["status"] for p in st["paragraphs"]] == ["no audio", "to hear", "no audio"], [p["status"] for p in st["paragraphs"]]
p1 = st["paragraphs"][1]
assert p1["audio"]["path"].endswith("p02.wav") and p1["duration"] > 0 and len(p1["peaks"]) == A.PEAKS and max(p1["peaks"]) == 1.0
assert st["counts"] == {"n": 3, "audio": 1, "heard": 0} and st["estimates"]["remaining_n"] == 2
# heard back: needs audio, persists, shown in the rail status and the counts
assert A.act(S, root, {"op": "heard", "i": 0, "mark": "ok"})["error"] == "There is no audio to mark yet."
r = A.act(S, root, {"op": "heard", "i": 1, "mark": "ok"}); assert r["state"]["paragraphs"][1]["status"] == "heard" and r["state"]["counts"]["heard"] == 1
assert A.act(S, root, {"op": "heard", "i": 1, "mark": "redo"})["state"]["paragraphs"][1]["status"] == "redo"
assert A.act(S, root, {"op": "heard", "i": 1, "mark": "ok"})["ok"]
# reload keeps it: a new Session over the same folder sees the same marks and selection
assert A.act(S, root, {"op": "select", "i": 2})["state"]["selected"] == 2
S2 = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S2.open_video("History", 1, "Aqueducts")
s2 = A.state(S2, root); assert s2["selected"] == 2 and s2["paragraphs"][1]["heard"] == "ok"
# editing text: audio becomes stale, heard mark cleared, Undo restores the text
r = A.act(S, root, {"op": "edit", "i": 1, "text": "Second one follows, changed."})
p = r["state"]["paragraphs"][1]; assert p["status"] == "stale" and p["heard"] is None and p["audio"] is None and p["stale"]["dur"] == p1["duration"] and p["can_undo"], p
assert A.act(S, root, {"op": "edit", "i": 1, "text": "   "})["error"] == "A paragraph cannot be empty."
assert A.act(S, root, {"op": "edit", "i": 9, "text": "x"})["error"] == "paragraph 9 does not exist"
r = A.act(S, root, {"op": "undo", "i": 1}); assert r["text"] == "Second one follows." and r["state"]["paragraphs"][1]["status"] == "stale"
assert A.act(S, root, {"op": "undo", "i": 1})["error"] == "Nothing to undo for this paragraph."
# regenerate the stale one, then make everything else
assert A.act(S, root, {"op": "make", "i": 1})["ok"]; S.engine.join(60)
assert A.act(S, root, {"op": "make_all"})["ok"]; S.engine.join(60)
st = A.act(S, root, {"op": "poll"})["state"]
assert [p["status"] for p in st["paragraphs"]] == ["to hear", "to hear", "to hear"] and st["counts"]["audio"] == 3 and st["engine"]["state"] == "done", (st["engine"], [p["status"] for p in st["paragraphs"]])
# paste the script section: count must match; changed paragraphs become stale with Undo
j = json.loads(A.act(S, root, {"op": "script_json"})["text"]); j["data"]["paragraphs"][2] = "Third, rewritten."
r = A.act(S, root, {"op": "paste", "text": json.dumps(j)}); assert r["ok"] and r["state"]["paragraphs"][2]["status"] == "stale" and r["state"]["paragraphs"][2]["can_undo"], r
j["data"]["paragraphs"].append("extra"); assert not A.act(S, root, {"op": "paste", "text": json.dumps(j)})["ok"]
assert "script" in A.act(S, root, {"op": "ai"})["text"].lower()
# writing aids, paste cleanup, rail filter memory
sp, hints = A.reading("Built in 312 BC."); assert sp == "Built in three twelve B C." and hints == []
assert A.reading("Plain words only.") == (None, []) and A.reading("a_b | c")[1][0].startswith("The voice may stumble on")
assert "chunks" in A.reading("word " * 120)[1][-1] and A.clean_text("\u201cHi\u201d\u00a0there   x\t\u200bok\n\nNext") == '"Hi" there x ok\n\nNext'
r = A.act(S, root, {"op": "filter", "filter": "stale"}); assert r["state"]["filter"] == "stale" and not A.act(S, root, {"op": "filter", "filter": "nope"})["ok"]
st = A.act(S, root, {"op": "poll"})["state"]; assert "spoken" in st["paragraphs"][0] and "hints" in st["paragraphs"][0]
r = A.act(S, root, {"op": "create", "channel": "History", "number": 7, "title": "Clean", "text": "\u201cOne\u201d  here.\n\nTwo.", "clean": True}); assert r["ok"] and r["state"]["paragraphs"][0]["text"] == '"One" here.'
# a failing engine shows a message, per-paragraph failed state and Retry works
class Boom:
    def __call__(self, *a, **k): raise RuntimeError("model out of memory")
S3 = Session(root, lambda proj, d: Engine(proj, d, Boom(), None, aligner)); S3.new_video("History", 2, "Broken", ["One paragraph only."], None)
A.act(S3, root, {"op": "make_all"}); S3.engine.join(60)
st = A.act(S3, root, {"op": "poll"})["state"]
e = st["paragraphs"][0]["error"]
assert st["paragraphs"][0]["status"] == "failed" and "model out of memory" in e["raw"] and e["msg"].startswith("The graphics card ran out of memory"), st["paragraphs"][0]
assert st["estimates"]["gen_eta_s"] is None                                    # no measured speed yet: the time-to-generate estimate must not be shown
assert A.human_error("weird").startswith("The voice model stopped") and "voice clip" in A.human_error("FileNotFoundError: clip.wav")
assert A.act(S3, root, {"op": "nope"})["error"].startswith("unknown action")
print("test_script_api OK")
