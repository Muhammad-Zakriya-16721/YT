import sys, os, json, tempfile, time, threading, shutil
sys.path.insert(0, os.environ.get("SA","/home/user/YT/studio-app")); sys.path.insert(0, os.environ.get("SA","/home/user/YT/studio-app")+"/tests")
import numpy as np
from studio import app as A, voices, audio, script_api, voice_api, store, looks as L, look_api, scenes_api, steps as T
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright
SHOTS = "/home/user/YT/notes/reviews/shots"
GATE = {"delay": 0.0}
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        for k in range(4):
            time.sleep(GATE["delay"] / 4); on_iter(k + 1)
            if should_cancel(): break
        n = int(24000 * max(len(text), 30) / 13.0); t = np.linspace(0, 1, n)
        return (0.12 * np.sin(2 * np.pi * (180 + seed % 40) * t) * (0.4 + 0.6 * np.abs(np.sin(7 * t)))).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
def setup(port=7990, paras=("This is a Demo", "So be ready"), look=True, audio_done=True):
    root = tempfile.mkdtemp()
    S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=port, quiet=True)
    clip = os.path.join(root, "clip.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 12))).astype(np.float32), 24000)
    v = voices.save_voice(S.shared, "narrator_v2", clip, prompt_text="Hello there, this is a test of the voice clip words.", consent_note="My own voice."); voices.set_transcript(S.shared, v["id"], "Hello there, this is a test of the voice clip words.", True)
    r = script_api.act(S, root, {"op": "create", "channel": "History", "number": 1, "title": "Demo 3", "text": "\n\n".join(paras), "voice": "narrator_v2"}); assert r["ok"], r
    voice_api.ensure_hook(S)
    if audio_done: S.engine.set_flag(None, "audio", True); S.engine.start(); S.engine.join(120)
    if look: look_api.act(S, root, {"op": "choose", "id": "marble-daylight"})
    return S, root, clip
errors = []
def open_page(b, port=7990, w=1920, h=970, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, **kw)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)[:300])); pg.on("console", lambda m: errors.append("console: " + m.text[:200]) if m.type == "error" else None)
    pg.goto(f"http://127.0.0.1:{port}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8); return ctx, pg
def launch(p): return p.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
def shot(pg, name): pg.screenshot(path=f"{SHOTS}/{name}.png")
