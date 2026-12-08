"""v3-13 Subtitles studio, server side: karaoke ASS, word overrides (storage, engine hook, hash drop, edits, hostile text), saved styles (folder, migration, name check, update everywhere, fake Drive queue),
api (state, JSON check, fix_pacing, overlaps, contrast, export, damaged files, vidguard). Plain script."""
import sys, os, tempfile, json, shutil; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import numpy as np
from studio import ass, spec, store, subtitle_api as A, subtitle_styles as ST, subtitle_words as SW, vidguard, audio
from studio.subtitles import Word
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
al = lambda p, ws: [WordTime(w, .2 + .3 * i, .45 + .3 * i, .9) for i, w in enumerate(ws)]
root = tempfile.mkdtemp(); S = Session(root, lambda p, d: Engine(p, d, FakeTTS(), None, al))
S.new_video("History", 1, "Alpha", ["The arches carried the water across the valley for many miles.", "The channel ran on under the hills and through the town."], "narrator")
S.engine.set_flag(None, "audio", True); S.engine.start(); S.engine.join(60)
st = spec.validate("subtitle_style", {})
# ---- karaoke
ws = [Word(w, 1 + i * .3, 1.25 + i * .3) for i, w in enumerate("Rome built roads that outlasted".split())]
k = ass.build_ass(ws, spec.validate("subtitle_style", {"highlight_mode": "karaoke"})); w_ = ass.build_ass(ws, st); n_ = ass.build_ass(ws, spec.validate("subtitle_style", {"highlight_mode": "none"}))
assert "{\\kf30}Rome" in k and "{\\k30}" not in k
assert "{\\k30}Rome" in w_ and "\\kf" not in w_
assert "\\k" not in n_.split("[Events]")[1]
assert ",&H00FFFFFF," in k.split("Style: Main")[1].splitlines()[0]
# ---- words: hostile text and edits on local lists
base = [["a", .2, .45], ["b", .5, .9], ["c", 1.0, 1.3]]
assert SW.clean_text("x\x00y​z‮") == "xyz"
for bad in ("", "   ", "x" * 61): 
    try: SW.edit_text(base, 0, bad); assert False, bad
    except SW.Bad: pass
new, n = SW.edit_text(base, 1, "ab {\\an8} \\N"); assert n == 3 and [w[0] for w in new][1:4] == ["ab", "{\\an8}", "\\N"] and abs(new[-2][2] - .9) < 1e-9
try: SW.set_times(base, 1, .6, .6, 9); assert False
except SW.Bad as e_: assert "after the start" in str(e_) or "no room" in str(e_)
try: SW.set_times(base, 1, .8, .7, 9); assert False
except SW.Bad as e_: assert "after the start" in str(e_)
for args in ((1, 5, 4), (1, -1, 1), (1, "x", 1), (1, float("nan"), 1)):
    try: SW.set_times(base, *args, 9); assert False, args
    except SW.Bad: pass
out, cl = SW.set_times(base, 1, .1, 5, 9); assert cl and out[1][1] == .45 and out[1][2] == 1.0               # stops at both neighbours
out, cl = SW.nudge(base, 1, .5, 9); assert cl and out[1][2] <= 1.0 + 1e-9
assert SW.merge(base, 0)[0][0] == "ab"; 
try: SW.merge(base, 2); assert False
except SW.Bad: pass
try: SW.delete([["a", 0, 1]], 0); assert False
except SW.Bad: pass
try: SW.check_list([["a", 1, 2], ["b", 1.5, 3]]); assert False
except SW.Bad: pass
assert SW.diff_against(base, base) == [None, None, None]
d = SW.diff_against(base, [["a", .2, .45], ["b", .6, .9], ["c", 1.0, 1.3]]); assert d[0] is None and d[1]["d"] == 0.1
# ---- override storage + engine hook + audio hash
ab = os.path.join(S.dir, S.engine.p["paragraphs"][0]["audio_file"])
raw0 = [list(w) for w in S.engine.p["paragraphs"][0]["words"]]
r = A.act(S, root, {"op": "word_text", "pi": 0, "idx": 0, "text": "THE"}); assert r["ok"], r
assert S.engine.global_words()[0][0] == "THE" and S.engine.paragraph_spans(overrides=False)[0]["words"][0][0] == "The"
assert r["amber"] and r["n_amber"] == 1
data = SW.read(S.dir); assert data["paragraphs"]["0"]["audio"] == SW.audio_hash(ab)
x, sr = audio.read_wav(ab); audio.write_wav(ab, (x * .5).astype(np.float32), sr)                            # the clip is remade
assert S.engine.global_words()[0][0] == "The", "an edit for another clip must not apply"
assert A.reconcile(S) == [0] and not SW.read(S.dir)["paragraphs"] and SW.read(S.dir)["notices"][0]["kind"] == "remade" and "1 word edit" in SW.read(S.dir)["notices"][0]["text"]
# back to the aligner words removes the override
A.act(S, root, {"op": "word_text", "pi": 1, "idx": 0, "text": "Z"}); A.act(S, root, {"op": "word_text", "pi": 1, "idx": 0, "text": S.engine.p["paragraphs"][1]["words"][0][0]})
assert "1" not in SW.read(S.dir)["paragraphs"]
# paragraph without words / audio
S.engine.p["paragraphs"][1]["words"] = None
r = A.act(S, root, {"op": "word_text", "pi": 1, "idx": 0, "text": "x"}); assert r["ok"] is False and "Re-align" in r["error"]
assert any(w[4] == -1 for w in A.gather(S)[0]), "estimated words are marked"
# ---- JSON check
c = A.check_json('{"size": 5,\n "zzz": 1}'); assert not c["valid"] and {e["path"] for e in c["errors"]} == {"size", "zzz"} and all(e["line"] for e in c["errors"]), c
assert A.check_json('{"font": "Nope"}')["warnings"] and A.check_json("{}")["valid"] and not A.check_json("")["valid"] and not A.check_json("[1,")["valid"]
assert not A.check_json('{"section":"render","data":{}}')["valid"]
# ---- fix pacing / derive / export / contrast / overlaps on the real words
words = A.gather(S)[0]
tight = spec.validate("subtitle_style", {"max_chars": 16, "max_lines": 1}).model_dump()
f = A.fix_pacing(tight, words); assert f["after"] <= f["before"] and (f["before"] == 0 or f["changes"] or f["left"]), f
sh = A.derive_short(st.model_dump()); assert sh["position"] == "middle" and sh["max_lines"] == 1 and sh["size"] > 64
e = A.act(S, root, {"op": "export", "kind": "srt"}); assert e["ok"] and e["name"] == "EP01_Alpha-subtitles.srt" and e["text"].startswith("1\n"); assert not A.act(S, root, {"op": "export", "kind": "exe"})["ok"]
assert A.contrast(S, st.model_dump(), 0, "16:9", ["abc"])["fine"] and not A.contrast(S, {**st.model_dump(), "text_color": "#161514", "outline_width": 0}, 0, "16:9", ["abc"])["fine"]
cj = A.cues_json(words, st); rect = A.block_rect(st.model_dump(), ["x" * 30], "16:9"); assert 0 <= rect[0] < rect[2] <= 100 and rect[3] > 85
# ---- saved styles: folder, name check, migration, update everywhere, fake Drive queue
class Q:
    def __init__(s): s.pending = []
    def enqueue(s, rel): s.pending.append(rel)
class Hub:
    def __init__(s): s.q = Q()
    def shared_queue(s): return s.q
S.hub, S.drive_root = Hub(), root
sid = ST.save(S, {"size": 70}, "Warm one"); assert os.path.exists(os.path.join(root, "styles", "subtitles", sid + ".json")) and S.hub.q.pending == [f"subtitles/{sid}.json"] and ST.pending(S) == 1
try: ST.save(S, {"size": 71}, "warm ONE"); assert False
except ST.NameTaken as e_: assert e_.sid == sid
for bad in ("", "  "):
    try: ST.save(S, {}, bad); assert False
    except ValueError: pass
sid2 = ST.save(S, {"size": 72}, "Second")
try: ST.save(S, {"size": 73}, "second", "update", sid); assert False, "renaming onto another style's name must be refused"
except ST.NameTaken: pass
try: ST.save(S, {"size": 3}, "Bad"); assert False
except spec.SpecError: pass
store.save_preset(S.shared, "subtitle_style", "Old one", {"size": 55}); store.save_preset(S.shared, "subtitle_style", "Broken", {"size": 1})
names = [s["name"] for s in ST.list_styles(S)[0]]; assert "Old one" in names and "Broken" not in names and os.path.exists(os.path.join(S.shared, "presets", "subtitle_style", "Old_one.json"))
open(os.path.join(root, "styles", "subtitles", "junk.json"), "w").write("{nope"); l, bad = ST.list_styles(S); assert bad == ["junk.json"] and len(l) == 3
os.unlink(os.path.join(root, "styles", "subtitles", "junk.json"))
def mkvid(n, size, edited=False):
    d = os.path.join(root, "channels", "History", f"EP0{n}_X"); os.makedirs(d, exist_ok=True); json.dump({"schema": 1}, open(os.path.join(d, "project.json"), "w"))
    json.dump({"id": sid, "name": "Warm one", "base": spec.validate("subtitle_style", {"size": 70}).model_dump()}, open(os.path.join(d, "subtitle_choice.json"), "w"))
    json.dump({"subtitle_style": {"size": size}}, open(os.path.join(d, "sections.json"), "w")); return d
d2, d3 = mkvid(2, 70), mkvid(3, 99)
A._apply_style(S, {"size": 70}, sid, "Warm one"); assert ST.used_counts(S) == {sid: 3}
r = A.act(S, root, {"op": "update", "id": sid, "style": {"size": 75}}); assert r["need_confirm"] and r["used"] == 3 and "this one included" in r["error"]
r = A.act(S, root, {"op": "update", "id": sid, "style": {"size": 75}, "confirm": True}); assert r["ok"] and r["updated"] == 1 and r["kept"] == 1, r
assert json.load(open(os.path.join(d2, "sections.json")))["subtitle_style"]["size"] == 75 and json.load(open(os.path.join(d3, "sections.json")))["subtitle_style"]["size"] == 99 and S.get("subtitle_style").size == 75
# ---- damaged files + vidguard
open(os.path.join(S.dir, "subtitle_words.json"), "w").write("{x"); r = A.act(S, root, {"op": "word_delete", "pi": 0, "idx": 0}); assert not r["ok"] and r["damaged"] and os.path.exists(os.path.join(S.dir, "subtitle_words.json.damaged"))
act = lambda a: vidguard.run(S, a, lambda x: A.act(S, root, x))
assert act({"op": "apply", "style": {"size": 33}, "_vid": "channels/History/EP09_Other"}).get("stale") and S.get("subtitle_style").size == 75
assert act({"op": "state"}).get("vid") == vidguard.vid(S)
assert "vidguard.run" in open(os.path.join(HERE, "..", "studio", "subtitle_ui.py"), encoding="utf-8").read() and "Studio.guard" in open(os.path.join(HERE, "..", "studio", "static", "subtitle_page.js"), encoding="utf-8").read()
print("subtitles studio OK")
