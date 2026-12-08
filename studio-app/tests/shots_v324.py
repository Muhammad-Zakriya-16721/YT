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

PORT = int(os.environ.get("SCENES_PORT", 7930))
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
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra if not ok or extra else "")
def want(name): return not ONLY or ONLY in name
def waitf(pg, js, t=8000):
    try: pg.wait_for_function(js, timeout=t); return True
    except Exception: return False
def shot(pg, name, w=None, h=None):
    if w: pg.set_viewport_size({"width": w, "height": h or (1080 if w >= 1920 else 900)}); time.sleep(0.7)
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w or pg.viewport_size['width']}.png"))
def open_page(b, w=1440, h=900, reduced=False, init=None, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    if init: ctx.add_init_script(init)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)[:300] + " | " + str(getattr(e, "stack", ""))[:500])); pg.on("console", lambda m: errors.append("console: " + m.text[:200]) if m.type == "error" else None)
    pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8); return ctx, pg
def goto(pg, first=True):
    if pg.evaluate("typeof Studio") == 'undefined' or not pg.evaluate("!!(window.Studio && Studio.state && Studio.state())"):
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=30000); time.sleep(1)
    pg.evaluate("Studio.go('video','scenes',{force:true})")
    try: pg.wait_for_selector("#scn:not([data-loading]) .scn-row", timeout=20000)
    except Exception:
        print("GOTO FAILED", pg.evaluate("[typeof Studio.scenesStep, (document.querySelector('#vs-layer')||{}).innerHTML?.slice(0, 200), Studio.scenesStep && JSON.stringify(Studio.scenesStep._state()).slice(0, 300)]"), errors[:6]); raise
    time.sleep(0.5)
    if first and pg.locator('#scn-r1').count(): pg.locator('#scn-r1').click(); time.sleep(0.3)
def st(): return scenes_api.state(S, root)
def beats(): return [b for b in st()["beats"]]
def reset_media():
    for b in S.beats():
        try: S.remove_beat_media(b.id)
        except Exception: pass
    for e in list(S.media().items()): S.media().remove(e["id"])
    S.edit_records(lambda recs, bs: [recs.__setitem__(i, S._placeholder(bs[i])) for i in recs])
def set_ready(n):
    for k, b in enumerate(S.beats()[:n]):
        e = S.attach_media(b.id, img(f"r{k}_{time.time_ns()}.png", 640 + 8 * k, 360), origin="own", ai_class="none")
def until(fn, t=20):
    end = time.time() + t
    while time.time() < end:
        try:
            if fn(): return True
        except Exception: pass
        time.sleep(0.3)
    return False
def sync(pg, t=12000):
    """wait until the page has the server's current state (it polls every 3 s)"""
    ok = waitf(pg, f"Studio.scenesStep._state() && Studio.scenesStep._state().sig === '{st()['sig']}'", t); 
    try: pg.evaluate("Studio.refresh(true)")
    except Exception: pass
    time.sleep(1.2); return ok
def pick(pg, sid, val):
    pg.locator(f"#{sid} .vs-select__btn").click(); time.sleep(0.3); pg.locator(f".vs-list [data-value={val}]:visible").first.click(); time.sleep(0.2)
def Studio_cur(pg): return pg.evaluate("Studio.scenesStep._cur()")

OUTD = os.path.join(HERE, "..", "design_shots", "v3-24"); os.makedirs(OUTD, exist_ok=True)
SIZES = ((1100, 700), (1440, 900), (1920, 1080))
def snap(pg, name, w, h): pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.8); pg.screenshot(path=os.path.join(OUTD, f"{name}_{w}.png"))
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = open_page(b, permissions=["clipboard-read", "clipboard-write"])
    PASTE = json.dumps({"name": "Aqueduct blueprint", "medium": "blueprint", "palette": ["#1b2a4a", "#f2efe6", "#6fb3b0"], "lighting": "soft", "grain": "none", "detail": "high", "avoid": ["people"]})
    # Look: nothing chosen -> pasted (flow card) -> used
    for fn in ("look.json",):
        try: os.unlink(os.path.join(S.dir, fn))
        except OSError: pass
    looks.init_video(S) if False else L.init_video(S)
    pg.evaluate("Studio.go('video','look',{force:true})"); pg.wait_for_selector("#lp-body:not([hidden])", timeout=15000); time.sleep(0.8)
    for w, h in SIZES: snap(pg, "look_start", w, h)
    pg.set_viewport_size({"width": 1440, "height": 900}); pg.fill("#lp-ta", PASTE); pg.click("#lp-check"); time.sleep(1.2)
    for w, h in SIZES: snap(pg, "look_flow_card", w, h)
    pg.set_viewport_size({"width": 1440, "height": 900}); pg.click("#lp-use"); time.sleep(1.5)
    for w, h in SIZES: snap(pg, "look_chosen", w, h)
    pg.locator("#lp-thumbs .lp-fig").nth(1).click(); time.sleep(0.6); snap(pg, "look_enlarged", 1440, 900); pg.keyboard.press("Escape")
    # Scenes
    reset_media()
    for k, (nm, sz) in enumerate([("s1", (2688, 1512)), ("s2", (1920, 1080))]): S.attach_media(S.beats()[k].id, img(nm + ".png", *sz), origin="own" if k == 0 else None, ai_class="none" if k == 0 else None)
    scenes_api.act(S, root, {"op": "make_card", "beat": S.beats()[2].id, "title": "Rome, 312 BC", "text": "The first aqueduct"})
    for w, h in SIZES:
        pg.set_viewport_size({"width": w, "height": h}); goto(pg, first=False)
        pg.locator("#scn-r1").click(); time.sleep(0.6); snap(pg, "scenes_ready", w, h)
        pg.locator("#scn-r2").click(); time.sleep(0.6); snap(pg, "scenes_blocked_quick_row", w, h)
        pg.locator("#scn-r4").click(); time.sleep(0.6); snap(pg, "scenes_empty", w, h)
    pg.set_viewport_size({"width": 1100, "height": 700}); goto(pg, first=False); pg.locator("#scn-r1").click(); time.sleep(0.5); pg.evaluate("document.getElementById('scn-main').scrollTop = 400"); snap(pg, "scenes_sticky", 1100, 700)
    pg.locator("#scn-r2").click(); time.sleep(0.5); pg.locator("#scn-q-ai").click(); time.sleep(0.5); snap(pg, "scenes_ai_made_row", 1440, 900)
    pg.set_viewport_size({"width": 1440, "height": 900}); pg.locator("#scn-r4").click(); time.sleep(0.4); pg.set_input_files("#scn-file", img("shot_up.png", 1600, 900)); time.sleep(2.0); snap(pg, "scenes_toast", 1440, 900)
    b.close()
demo.close(); print("shots in", OUTD)
