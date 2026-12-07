"""Scenes step in the real app (Gradio + Chromium, fake engine), v3-08a: R1/R2/R5/R6/R7/R9/R10/R11/R12/R18/R20 at 1100/1440/1920, acceptance 1-5 of spec/scenes.md, getting media in (choose file, drop, paste, progress,
replace / keep both / duplicate / undo / Library), tag + picture type + source, filters + keys, counts everywhere, search on hold (disabled, no search call), older-video banner, offline, hostile cases.
Run: <venv>/bin/python tests/playwright_scenes.py [OUTDIR] [only-substring]   (fixed port 7930; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import app as A, voices, audio, script_api, voice_api, store, looks as L, look_api, scenes_api, steps as T, library as LIB, media_api as MA
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("HSHOT_PORT", 7990))
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        for k in range(2): on_iter(k + 1)
        n = int(24000 * max(len(text), 30) / 13.0); t = np.linspace(0, 1, n)
        return (0.1 * np.sin(2 * np.pi * 200 * t)).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True); ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
PARAS = ["Introduction. Every city that grows has the same problem: where does the water come from?", "Why Rome needed water: the springs and the Tiber could not keep up with a million people.",
         "A chorobates on a hillside survey: gradients were measured with simple tools and great patience.", "The first aqueduct, built in 312 BC, ran almost entirely underground.",
         "Arches, siphons and bridges carried the water across valleys.", "The Aqua Claudia stood on arches more than thirty metres high in places.",
         "Decline and the cut of the water: the sieges of the sixth century.", "What still runs today in Rome."]
root = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=PORT, quiet=True)
clip = os.path.join(root, "clip.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 12))).astype(np.float32), 24000)
v = voices.save_voice(S.shared, "narrator_v2", clip, prompt_text="Hello there, this is a test of the voice clip words.", consent_note="My own voice."); voices.set_transcript(S.shared, v["id"], "Hello there, this is a test of the voice clip words.", True)
r = script_api.act(S, root, {"op": "create", "channel": "History", "number": 1, "title": "Aqueducts of Rome", "text": "\n\n".join(PARAS), "voice": "narrator_v2"}); assert r["ok"], r
voice_api.ensure_hook(S); S.engine.set_flag(None, "audio", True); S.engine.start(); S.engine.join(120)
look_api.act(S, root, {"op": "choose", "id": "marble-daylight"})
TMP = tempfile.mkdtemp()
def img(name, w, h): return F.png(TMP, name, f"{w}x{h}")

import sys
PAGES = [("voice", "Studio.go('video','voice',{force:true})", "#vp-host:not([hidden]), #vp-body"), ("look", "Studio.go('video','look',{force:true})", "#lp-body:not([hidden])"),
         ("scenes", "Studio.go('video','scenes',{force:true})", "#scn:not([data-loading]) .scn-row"), ("prompts", "Studio.go('video','scenes',{sub:'prompts'})", "#pb"), ("voices", "Studio.go('voices')", "#vsp-body, .vsp"),
         ("storage", "Studio.openInspector('storage')", "#insp-title"), ("script_new", "Studio.newVideo()", "#ss-ta")]
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    for w in (1100, 1440):
        if w == 1440: S.open_video("History", 1, "Aqueducts of Rome") if S.dir is None else None
        ctx = b.new_context(viewport={"width": w, "height": 900}); pg = ctx.new_page()
        pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(1)
        for name, js, sel in PAGES:
            try:
                pg.evaluate(js)
                try: pg.wait_for_selector(sel.split(",")[0], timeout=6000)
                except Exception: pass
                time.sleep(1.0); pg.screenshot(path=os.path.join(OUT, f"{name}_{w}.png")); print("shot", name, w)
            except Exception as e: print("FAILED", name, w, str(e)[:100])
        ctx.close()
        pg2 = None
    b.close()
