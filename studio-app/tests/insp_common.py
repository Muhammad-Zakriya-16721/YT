"""Shared fixture for the Inspector browser tests: a real app (Gradio + Chromium) with two videos and fake TTS. Not a test file (run_all only runs test_*.py)."""
import sys, os, json, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import app as A, spec, script_api
from studio.jobs import Engine
from studio.align import WordTime


class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000


aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
mk = lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)


def voice_all(S, root):
    script_api.act(S, root, {"op": "make_all"})
    for _ in range(300):
        if S.engine.state not in ("running", "pausing"): break
        time.sleep(0.1)
    assert all(q.get("audio_file") for q in S.project["paragraphs"]), "fixture audio failed"


def make_app(port):
    root = tempfile.mkdtemp()
    S, demo = A.launch(root, mk, prevent_thread_lock=True, server_port=port, quiet=True)
    S.new_video("History", 1, "Aqueducts of Rome", DEMO[:3], None); voice_all(S, root)
    S.new_video("History", 2, "The Pantheon dome", DEMO[:3], None); voice_all(S, root)
    S.open_video("History", 1, "Aqueducts of Rome")
    return root, S, demo


def ready(pg, url):
    pg.goto(url); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && window.Studio.openInspector"); time.sleep(0.8)
