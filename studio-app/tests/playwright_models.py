"""v3-22 models + Colab honesty, real browser, fake models: the pinned Whisper row (lock, 'Always on', no policy / minutes / Unload), 'Free GPU memory', the idle card (never the pinned model,
real measured seconds), open of a video with the voice model unloaded (answers at once, notice with seconds, no 'Reconnecting', Session.lock free, opens by itself), and the pinned model loaded at start.
Run: <venv>/bin/python tests/playwright_models.py"""
import sys, os, time, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from insp_common import FakeTTS, aligner, DEMO, voice_all
from studio import app as A, storage, shell_api, settings_api
from studio.jobs import Engine
from studio.models import Models
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("VS_PORT", "7911")); URL = f"http://127.0.0.1:{PORT}"
storage.ALLOW_SAME_DEVICE = True
T = tempfile.mkdtemp(); root, drive = os.path.join(T, "local"), os.path.join(T, "drive"); os.makedirs(root); os.makedirs(drive); storage.mark_drive(drive)
hub = storage.SyncHub(root, drive)
DELAY = {"voice": 0.0, "checker": 0.0}
def loader(k):
    def f():
        time.sleep(DELAY.get(k, 0)); return object()
    return f
fake = Models(loaders={k: loader(k) for k in ("voice", "checker", "aligner")})
fake.load(("voice", "aligner"))                                       # Whisper (checker) is NOT loaded: app start must load it (pinned)
mk = lambda proj, d: (fake.get("voice"), Engine(proj, d, FakeTTS(), None, aligner, hub.queue_for(d)))[1]
S, demo = A.launch(root, mk, models=fake, prevent_thread_lock=True, server_port=PORT, quiet=True, drive_root=drive, hub=hub)
clock = [time.time()]; S.idle.clock = lambda: clock[0]
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra)
def act(**a): return shell_api.act(S, root, a)
t0 = time.time()
while not fake.loaded("checker") and time.time() - t0 < 10: time.sleep(0.1)
check("the pinned model (Whisper) is loaded at app start even though it was not loaded before", fake.loaded("checker"))
S.new_video("History", 1, "Aqueducts of Rome", DEMO[:3], None); voice_all(S, root); S.close_video(); hub.flush(30)
V1 = "History/EP01_Aqueducts_of_Rome"
def vis(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && !e.hidden && e.getClientRects().length > 0; }", sel)
def txt(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return e ? e.innerText : ''; }", sel)
def go(pg, page, step=None): pg.evaluate("([p, s]) => Studio.go(p, s, {force: true})", [page, step]); time.sleep(0.9)
def newpage(b, w=1440, h=900):
    ctx = b.new_context(viewport={"width": w, "height": h}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
    pg.goto(URL); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state()"); time.sleep(1.0); return ctx, pg
def opts(pg): return pg.evaluate("[...document.querySelectorAll('#sto-card tr[data-pinned] *')].length")

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = newpage(b)
    # ---------------------------------------------------------------- Settings > AI models
    go(pg, "settings"); pg.click("[data-sec=storage]"); pg.wait_for_selector("#sto-card .stk"); time.sleep(0.6)
    row = pg.query_selector("#sto-card tr[data-pinned=checker]")
    check("Settings: the pinned Whisper row exists, says 'Always on', shows the lock reason", row and "Always on" in row.inner_text() and "Always loaded: the app needs it for every check" in row.inner_text(), row and row.inner_text()[:120])
    check("pinned row has no policy control, no minutes field and no Unload button", pg.evaluate("(() => { const r = document.querySelector('#sto-card tr[data-pinned=checker]'); return !r.querySelector('button, input, [role=radiogroup]'); })()"))
    others = pg.evaluate("[...document.querySelectorAll('#sto-card tr[data-unl], #sto-card [data-unl]')].map(b => b.dataset.unl)")
    check("the other two models keep their Unload button", sorted(others) == ["aligner", "voice"], str(others))
    check("the big button is called 'Free GPU memory' (not 'Unload all')", "Free GPU memory" in txt(pg, "#sto-unl-all") and "Unload all" not in txt(pg, "#sto-card"))
    check("docs do not claim the pinned model keeps Colab alive", "colab" not in txt(pg, "#sto-card").lower() or "stop" not in txt(pg, "#sto-card").lower())
    pg.click("#sto-unl-all"); time.sleep(1.5)
    check("Free GPU memory unloads the voice model and aligner but keeps Whisper", not fake.loaded("voice") and not fake.loaded("aligner") and fake.loaded("checker"))
    check("the table shows Whisper still on after Free GPU memory", "Always on" in txt(pg, "#sto-card tr[data-pinned=checker]"))
    # the pinned model cannot be unloaded by the API either (UI has no button: this is the server rule)
    r = act(op="sto_unload", kind="checker"); check("API refuses with the real reason", not r["ok"] and "Always loaded" in r["error"] and fake.loaded("checker"))
    # ---------------------------------------------------------------- idle card: only unloadable models, measured seconds
    fake.load(("voice", "aligner")); fake.load_s["voice"] = 97.6
    raw = settings_api.read(S, "app_prefs"); raw["storage"]["auto_archive"] = "off"; settings_api.apply(S, "app_prefs", raw)          # only models in this part
    go(pg, "home"); S.idle.last = {}; [S.idle.touch("model:" + k) for k in ("voice", "checker", "aligner")]
    clock[0] += 40 * 60; S._storage_cache = {}
    pg.wait_for_selector("#sto-idle", timeout=20000); time.sleep(0.4)
    it = txt(pg, "#sto-idle")
    check("idle card names the voice model (first, biggest), never Whisper", "Voice model" in it and "Whisper" not in it, it[:100])
    check("idle card says the real time to load again: 'about 98 s ... (97.6 s last time)'", "about 98 s to load again" in it and "97.6 s last time" in it, it)
    check("idle card never says 'a few seconds'", "few seconds" not in it)
    items = pg.evaluate("[...document.querySelectorAll('#sto-idle .hd b')].map(b => b.innerText)")
    pg.click("#sto-idle [data-a=extend]"); time.sleep(1.5)
    more = txt(pg, "#sto-idle") if vis(pg, "#sto-idle") else ""
    check("after Extend, the next idle card (aligner) also never shows Whisper", "Whisper" not in more)
    pg.evaluate("document.querySelectorAll('#sto-idle').forEach(e => e.remove())")
    # ---------------------------------------------------------------- open with the voice model unloaded
    S.idle.snoozed = {}; fake.unload("voice"); DELAY["voice"] = 3.0; fake.load_s["voice"] = 3.0
    go(pg, "home"); pg.wait_for_selector(".hp-row")
    t = time.time(); pg.evaluate("(id) => { window.__openP = Studio.openVideo(id); }", V1)
    pg.wait_for_selector(".vs-toast", timeout=5000)
    toast_t = time.time() - t
    check("the page answers within 2 s with a 'Loading the voice model, about N s' notice", toast_t < 2.0 and "Loading the voice model, about 3 s" in txt(pg, ".vs-toasts"), f"{toast_t:.1f}s {txt(pg, '.vs-toasts')[:80]}")
    got = S.lock.acquire(timeout=0.3); S.lock.release() if got else None
    check("Session.lock is free while the model loads", got)
    time.sleep(1.2)
    state = pg.evaluate("[window.__vsConn.state, !!document.querySelector('#recon:not([hidden])')]")
    check("while it loads the page stays 'connected' and shows no Reconnecting banner", state == ["connected", False], str(state))
    pg.wait_for_function("Studio.state() && Studio.state().open", timeout=20000); time.sleep(0.6)
    check("when the model is ready the video opens by itself", S.dir and S.dir.endswith("EP01_Aqueducts_of_Rome") and "Loading the voice model" not in txt(pg, ".vs-toasts"), txt(pg, ".vs-toasts")[:80])
    check("no errors in the console", not errors, str(errors[:3]))
    b.close()
shutil.rmtree(T, ignore_errors=True)
bad = [n for n, ok in checks if not ok]
print(f"playwright_models: {len(checks) - len(bad)}/{len(checks)} passed")
sys.exit(1 if bad else 0)
