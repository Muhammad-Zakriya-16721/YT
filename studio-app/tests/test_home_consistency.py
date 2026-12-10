"""One derivation (IA v3 session 3 brief): the Home counter, the frame's 'n of 8' (shell_api.poll), Video home and the strips must agree for several fixture states, for videos that are
open AND for videos that are only on disk (Home reads them from files, the frame from the open video). Also: Home opening a video then reading the same video gives the same strip."""
import sys, os, tempfile, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from studio import home_api as H, shell_api as SA, spec, steps as T
from studio.session import Session
from studio.jobs import Engine
from studio.align import WordTime
from studio import script_api
import time


class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000


root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.45 + 0.3 * i, 0.9) for i, w in enumerate(words)]))
TXT = ["The aqueducts carried water for miles.", "Stone arches held the channel level.", "Engineers measured every slope."]


def voice(S):
    script_api.act(S, root, {"op": "make_all"})
    for _ in range(300):
        if S.engine.state not in ("running", "pausing"): break
        time.sleep(0.1)


_nv = S.new_video
def _old_video(*a, **k):                                    # fixtures here are videos made BEFORE the Look step existed (no look.json): Scenes stays open, so the old counts keep their meaning (v3-07)
    r = _nv(*a, **k); os.unlink(os.path.join(S.dir, "look.json")); return r
S.new_video = _old_video
S.new_video("H", 1, "Script only", TXT[:2], None)                                                       # 1/8
S.new_video("H", 2, "Voiced", TXT, None); voice(S)                                                       # 2/8
S.new_video("H", 3, "Half the scenes", TXT, None); voice(S); S.set_beat_card(S.beats()[0].id, "c", "text")      # scenes in progress
S.new_video("H", 4, "All scenes", TXT, None); voice(S)
for b in S.beats(): S.set_beat_card(b.id, "c", "text")                                                    # 3/8
S.set_section("subtitle_style", spec.SubtitleStyle())                                                     # 4
open(os.path.join(S.dir, "draft.mp4"), "w").close()                                                       # 5 (every built step done)
json.dump({"checks": [True] * 5, "done": True}, open(os.path.join(S.dir, "package_state.json"), "w"))          # v3-17: Package counts too (5 reminders ticked + Mark done)
S.new_video("H", 5, "Stale clip", TXT, None); voice(S); json.dump({"stale": {"0": 1}}, open(os.path.join(S.dir, "script_ui.json"), "w"))
S.new_video("H", 6, "Stale beat", TXT, None); voice(S)
for b in S.beats(): S.set_beat_card(b.id, "c", "text")
S.set_section("subtitle_style", spec.SubtitleStyle()); open(os.path.join(S.dir, "draft.mp4"), "w").close()        # every built step done ...
sp6 = os.path.join(S.dir, "sections.json")
S.close_video()
sec = json.load(open(sp6)); sec["visual_plan"]["beats"][0]["sha"] = sec["visual_plan"]["beats"][1]["sha"]; json.dump(sec, open(sp6, "w"))          # ... then the script text under one beat changes: its card is stale (blocked), Scenes needs attention
S.new_video("H", 7, "Locked but done flags", TXT, None); voice(S)
S.set_section("subtitle_style", spec.SubtitleStyle()); open(os.path.join(S.dir, "draft.mp4"), "w").close()        # style + render exist although Scenes is not done: locked steps must not count
S.new_video("H", 8, "Missing audio files", TXT, None); voice(S)
for f in os.listdir(os.path.join(S.dir, "audio"))[:1]: os.remove(os.path.join(S.dir, "audio", f))
S.close_video()
disk = {p["id"]: p for p in H.state(S, root)["projects"]}                                                   # nothing open: every row is read from files
assert len(disk) == 8 and not any(p["current"] for p in disk.values())
seen = set()
for pid, dp in disk.items():
    ch, v = pid.split("/"); proj = json.load(open(os.path.join(root, "channels", ch, v, "project.json")))
    S.open_video(proj["channel"], proj["number"], proj["title"])
    frame = SA.poll(S, root)["steps"]                                                                      # what the frame (row 2, footer, 'n of 8') shows for the open video
    row = [p for p in H.state(S, root)["projects"] if p["id"] == pid][0]                                    # Home's row for the same video, now read as the open one
    assert row["done_n"] == frame["done_n"] == dp["done_n"], (dp["title"], row["done_n"], frame["done_n"], dp["done_n"])
    assert [s["state"] for s in row["steps"]] == [s["state"] for s in frame["steps"]] == [s["state"] for s in dp["steps"]], dp["title"]
    assert [s["count"] for s in row["steps"]] == [s["count"] for s in frame["steps"]] == [s["count"] for s in dp["steps"]], dp["title"]
    assert row["step"] == frame["current"] == dp["step"] and row["status"] == dp["status"], (row["status"], dp["status"])
    seen.add(frame["done_n"])
assert seen == {1, 2, 3, 6}, seen          # v3-16: Render is built; a rendered file counts, even where an earlier step is still open
# EXACT, not approximate: a video that is only on disk is derived by the same function on the same facts as the open one (state, counts, status line, done count)
assert not any(p["approx"] for p in disk.values())
st6, st7 = disk["H/EP06_Stale_beat"], disk["H/EP07_Locked_but_done_flags"]
assert st6["steps"][3]["state"] == "attn" and st6["done_n"] == 3 and not st6["finished"] and st6["step"] == "scenes", (st6["steps"][3], st6["done_n"])       # Scenes needs attention; v3-16: only the rendered file (Render + Package open) counts after it
assert st7["done_n"] == 3 and [s["state"] for s in st7["steps"]][4:] == ["locked", "locked", "done", "todo"], (st7["done_n"], [s["state"] for s in st7["steps"]])  # ONE count rule: locked steps never count as done
assert disk["H/EP04_All_scenes"]["finished"] and disk["H/EP04_All_scenes"]["done_n"] == 6 and not disk["H/EP02_Voiced"]["finished"]
assert disk["H/EP05_Stale_clip"]["attn"] and [s["state"] for s in disk["H/EP05_Stale_clip"]["steps"]][1] == "attn"
print("test_home_consistency OK", sorted(seen))
