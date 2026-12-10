"""Shared fixture for the Home / Video home / Preview browser tests (IA v3 session 3): a real app (Gradio + fake TTS) with videos in known step states.
A Aqueducts (voiced only: Scenes open, later steps locked, 2 of 8 done), B Pantheon (voice, scenes, subtitles style, draft render: every built step done, 5 of 8), C Byzantine (one stale clip: Voice needs attention),
D Short draft (script only), E Roman roads (voice only), F stale beat (Scenes needs attention), G locked-but-done flags (2 of 8, not 4), H very long title."""
import sys, os, json, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import app as A, script_api, spec
from studio.jobs import Engine
from studio.align import WordTime

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]


class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000


aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
mk = lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)


def voice_all(S, root):
    script_api.act(S, root, {"op": "make_all"})
    for _ in range(300):
        if S.engine.state not in ("running", "pausing"): break
        time.sleep(0.1)
    assert all(q.get("audio_file") for q in S.project["paragraphs"]), "fixture audio failed"


def build(port, extra=0):
    root = tempfile.mkdtemp()
    S, demo = A.launch(root, mk, prevent_thread_lock=True, server_port=port, quiet=True)
    _nv = S.new_video
    def _old_video(*a, **k):                                # these fixtures are videos made BEFORE the Look step existed (no look.json): Scenes stays open, so the old counts and blockers keep their meaning (v3-07)
        r = _nv(*a, **k); os.unlink(os.path.join(S.dir, "look.json")); return r
    S.new_video = _old_video
    S.new_video("History", 1, "Aqueducts of Rome", DEMO[:3], None); voice_all(S, root)
    S.new_video("History", 2, "The Pantheon dome", DEMO[:3], None); voice_all(S, root)
    for b in S.beats(): S.set_beat_card(b.id, "Card " + str(b.id), "text")
    S.set_section("subtitle_style", spec.SubtitleStyle()); open(os.path.join(S.dir, "draft.mp4"), "w").close()
    json.dump({"checks": [True] * 5, "done": True}, open(os.path.join(S.dir, "package_state.json"), "w"))          # v3-17: Package counts, so a finished video has it done
    S.new_video("History", 3, "Byzantine fire: what we know", DEMO[:3], None); voice_all(S, root)
    json.dump({"stale": {"0": 1}}, open(os.path.join(S.dir, "script_ui.json"), "w"))
    S.new_video("Shorts", 4, "Short: Concrete that heals", DEMO[:2], None)
    time.sleep(0.05)
    S.new_video("History", 5, "Roman roads: the 400,000 km myth", DEMO[:3], None); voice_all(S, root)
    S.new_video("History", 6, "Stale beat video", DEMO[:3], None); voice_all(S, root)
    for b in S.beats(): S.set_beat_card(b.id, "Card " + str(b.id), "text")
    S.set_section("subtitle_style", spec.SubtitleStyle()); open(os.path.join(S.dir, "draft.mp4"), "w").close()
    sp = os.path.join(S.dir, "sections.json"); S.close_video()
    sec = json.load(open(sp)); sec["visual_plan"]["beats"][0]["sha"] = sec["visual_plan"]["beats"][1]["sha"]; json.dump(sec, open(sp, "w"))       # the text under beat 1 'changed': its card is stale, Scenes needs attention
    S.new_video("History", 7, "Locked but done flags", DEMO[:3], None); voice_all(S, root)
    S.set_section("subtitle_style", spec.SubtitleStyle()); open(os.path.join(S.dir, "draft.mp4"), "w").close()            # style + render exist while Scenes is not done: the locked steps must not count
    S.new_video("History", 8, "A very long title about aqueducts and arches and more arches and still more arches", DEMO[:3], None); voice_all(S, root)
    for i in range(extra):
        S.new_video("Bulk", 100 + i, f"Bulk video {i:03d}", DEMO[:2], None)
    S.open_video("History", 1, "Aqueducts of Rome")
    return root, S
