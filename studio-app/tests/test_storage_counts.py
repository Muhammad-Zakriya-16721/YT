"""(copy of the fixture of test_home_consistency, extended in v3-19) One derivation (IA v3 session 3 brief): the Home counter, the frame's 'n of 8' (shell_api.poll), Video home and the strips must agree for several fixture states, for videos that are
open AND for videos that are only on disk (Home reads them from files, the frame from the open video). Also: Home opening a video then reading the same video gives the same strip."""
import sys, os, tempfile, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from studio import home_api as H, shell_api as SA, spec, steps as T
from studio.session import Session
from studio.jobs import Engine
from studio.align import WordTime
from studio import script_api, storage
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

# ---------------- v3-19: ONE count rule across Home / frame switcher / frame (open) / manifest summary / archived row, in 8 states incl. the stale beat
storage.ALLOW_SAME_DEVICE = True          # tests: their "Drive" is a temp folder on the same disk
T2 = tempfile.mkdtemp(); drive = os.path.join(T2, "drive"); os.makedirs(drive); storage.mark_drive(drive); S.drive_root = drive
disk = {p["id"]: p for p in H.state(S, root)["projects"]}
sw = {p["id"]: p for p in SA.projects(S, root)}
bad = []
for pid, dp in disk.items():
    if dp["done_n"] != sw[pid]["done_n"] or dp["step"] != sw[pid]["step"]:
        bad.append((dp["title"], "home", dp["done_n"], dp["step"], "switcher", sw[pid]["done_n"], sw[pid]["step"]))
assert not bad, bad
assert sw["H/EP06_Stale_beat"]["done_n"] == 3 and sw["H/EP06_Stale_beat"]["step"] == "scenes", sw["H/EP06_Stale_beat"]       # was 5/8 Package in the switcher (file-only estimate)
for pid, dp in disk.items():
    ch, v = pid.split("/"); vdir = os.path.join(root, "channels", ch, v)
    proj = json.load(open(os.path.join(vdir, "project.json")))
    S.open_video(proj["channel"], proj["number"], proj["title"])
    frame = SA.poll(S, root)["steps"]; swo = {p["id"]: p for p in SA.projects(S, root)}[pid]
    assert frame["done_n"] == dp["done_n"] == swo["done_n"] and frame["current"] == dp["step"] == swo["step"], (dp["title"], frame["done_n"], dp["done_n"], swo["done_n"])
    S.close_video()
    storage.manifest_writer(root)(vdir)                                                                         # the manifest summary written when a video's queue drains
    m = storage.read_manifest(vdir); sm = m["summary"]
    assert sm["done_n"] == dp["done_n"] and sm["step"] == dp["step"] and [s["state"] for s in sm["steps"]] == [s["state"] for s in dp["steps"]], (dp["title"], sm["done_n"], dp["done_n"])
    storage.archive_video(root, drive, vdir)
    ar = [p for p in H.state(S, root)["projects"] if p["id"] == pid][0]
    swa = {p["id"]: p for p in SA.projects(S, root)}[pid]
    assert ar["storage"] == "drive" and ar["done_n"] == dp["done_n"] == swa["done_n"] and ar["step"] == dp["step"] == swa["step"] and ar["finished"] == dp["finished"], (dp["title"], ar["done_n"], dp["done_n"], swa["done_n"])
    assert [(s["key"], s["state"], s["count"]) for s in ar["steps"]] == [(s["key"], s["state"], s["count"]) for s in dp["steps"]], dp["title"]
    files = shell_files = A_files = None
    from studio import storage_api as SAPI
    f = SAPI.files(S, root, pid); assert f["state"] == "drive" and len(f["files"]) == len(m["files"]), (dp["title"], len(f["files"]), len(m["files"]))
print("test_storage_counts OK: 8 states equal in Home / switcher / frame / manifest / archived row / Files list")
