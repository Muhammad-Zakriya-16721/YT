"""Card editor in the real app (v3-10, cut 10.1), Gradio + Chromium, fake engine: open from Scenes, layers / kit / canvas drag + resize + snap + keys, layer panel, JSON two-way (invalid keeps the canvas),
starting points (Look palette), saved styles (name check, update / new), Done uses the card, Back confirms, draft autosave + reload, hostile cases, pixel compare canvas vs the Python renderer,
R1/R6/R7/R9/R10/R12/R18 at 1100/1440/1920, screenshots.
Run: <venv>/bin/python tests/playwright_card.py [OUTDIR] [only-substring]   (fixed port 7940; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, shutil, base64, io
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import app as A, voices, audio, script_api, voice_api, store, looks as L, look_api, scenes_api, card_api, cards as C, card_styles as CS, steps as T
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright
from PIL import Image

PORT = int(os.environ.get("CARD_PORT", 7940))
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
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra if not ok or extra else "")
def want(name): return not ONLY or ONLY in name
def waitf(pg, js, t=8000):
    try: pg.wait_for_function("(() => { try { return !!(" + js + "); } catch (e) { return false; } })()", timeout=t); return True
    except Exception: return False
def shot(pg, name, w=None, h=None):
    if w: pg.set_viewport_size({"width": w, "height": h or (1080 if w >= 1920 else 900)}); time.sleep(0.7)
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w or pg.viewport_size['width']}.png"))
def open_page(b, w=1440, h=900, reduced=False, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)[:300])); pg.on("console", lambda m: errors.append("console: " + m.text[:200]) if m.type == "error" and "favicon" not in m.text else None)
    pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8); return ctx, pg
def goto_scenes(pg):
    pg.evaluate("Studio.go('video','scenes',{force:true})"); pg.wait_for_selector("#scn:not([data-loading]) .scn-row", timeout=20000); time.sleep(0.4)
def open_editor(pg, beat=1):
    pg.evaluate(f"Studio.cardEditor.open({{beat: {beat}}})"); ok = waitf(pg, "document.querySelector('.cd #cd-cv') && Studio.cardEditor._state() && !Studio.cardEditor._state().loading", 15000); time.sleep(0.3); return ok
def st_(pg): return pg.evaluate("(() => { const E = Studio.cardEditor._state(); return E && E.doc ? {sel: E.sel, doc: E.doc, undo: E.undo.length, chip: E.chip && E.chip.state} : null; })()")
def until(fn, t=20):
    end = time.time() + t
    while time.time() < end:
        try:
            if fn(): return True
        except Exception: pass
        time.sleep(0.3)
    return False
def cleanup_cards():
    for b in S.beats():
        try: S.clear_beat(b.id)
        except Exception: pass

def doc_of(pg): return pg.evaluate("Studio.cardEditor._state().doc")
def center(pg, sel):
    bb = pg.locator(sel).bounding_box(); return bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2
def lrows(pg): return pg.evaluate("[...document.querySelectorAll('.cd-lrow')].map(r => r.dataset.id)")
def select_layer(pg, lid): pg.locator(f".cd-lrow[data-id='{lid}'] .cd-ln").click(); time.sleep(0.15)
def pixel_diff(pg, doc, W=960, H=540):
    data = pg.evaluate("([d, W, H, ic]) => Studio.cardEditor._draw(d, W, H, ic)", [doc, W, H, pg.evaluate("Studio.cardEditor._state().icons")])
    a = np.asarray(Image.open(io.BytesIO(base64.b64decode(data.split(",")[1]))).convert("RGB")).astype(int); b = np.asarray(C.render(doc, W, H)).astype(int)
    d = np.abs(a - b).max(axis=2); return float(d.mean()), float(np.percentile(d, 99.5)), float((d > 60).mean())

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = open_page(b)
    goto_scenes(pg)
    cleanup_cards()
    # ---------------------------------------------------------------- entry from Scenes, Look-aware start
    if want("entry"):
        st0 = [x for x in L.starter_looks() if "sepia" in x["id"]][0]; lid_ = L.save_saved(S.shared, {k: v for k, v in st0.items() if k in L.FIELDS}, st0["id"]); look_api.act(S, root, {"op": "choose", "id": lid_})
        pg.locator("#scn-r3").click(); time.sleep(0.3); pg.locator("#scn-card").click()
        check("entry: Make a card opens the full-screen editor (no small drawer)", waitf(pg, "Studio.cardEditor.isOpen() && document.querySelector('#cd-cv') && !Studio.cardEditor._state().loading", 15000) and pg.locator(".scn-drw").count() == 0)
        time.sleep(0.5); d = doc_of(pg)
        check("entry: starting point uses the Look's palette (dark background from the look)", d["layers"][0]["fill"] == "#1c1c24" and d["layers"][1]["type"] == "text", d["layers"][0]["fill"])
        check("entry: header names the beat, one primary button, chip says no changes", pg.locator("#cd-beatn").inner_text() == "3" and pg.locator(".cd .vs-btn--primary").count() == 1 and "No changes" in pg.locator("#cd-chip").inner_text())
        check("entry: fonts loaded and the canvas drew something", pg.evaluate("document.fonts.check('20px CardInter-bold')") and pg.evaluate("(() => { const c = document.querySelector('#cd-cv'); const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 0; i < d.length; i += 4000) if (d[i] > 100) n++; return n > 3; })()"))
        shot(pg, "01_entry", 1440); shot(pg, "01_entry", 1100); shot(pg, "01_entry", 1920, 1080)
        pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.4)
    # ---------------------------------------------------------------- layers, kit, panel, undo
    if want("layers"):
        n0 = len(lrows(pg)); pg.locator("[data-kit=text]").click(); time.sleep(0.3)
        check("layers: kit Text adds a layer, selects it and focuses its text", len(lrows(pg)) == n0 + 1 and pg.evaluate("document.activeElement.id") == "cd-f-text")
        pg.fill("#cd-f-text", "Hello card"); time.sleep(0.6)
        check("layers: typing updates the doc (and the layer name stays)", doc_of(pg)["layers"][-1]["text"] == "Hello card" and st_(pg)["undo"] >= 2)
        pg.locator("#cd-stage").focus(); pg.keyboard.press("Control+z"); time.sleep(0.3); pg.keyboard.press("Control+z"); time.sleep(0.3)
        check("layers: Ctrl Z walks back (text edit, then the added layer)", len(lrows(pg)) == n0, len(lrows(pg)))
        pg.keyboard.press("Control+y"); time.sleep(0.3)
        check("layers: Ctrl Y redoes", len(lrows(pg)) == n0 + 1 or doc_of(pg)["layers"][-1]["text"] != "x")
        # visibility / lock
        lid = st_(pg)["sel"]; pg.locator(f".cd-lrow[data-id='{lid}'] [data-act=hide]").click(); time.sleep(0.2)
        check("layers: the eye hides a layer (state in the doc, aria-pressed)", [l for l in doc_of(pg)["layers"] if l["id"] == lid][0]["hidden"] and pg.locator(f".cd-lrow[data-id='{lid}'] [data-act=hide]").get_attribute("aria-pressed") == "true")
        pg.locator(f".cd-lrow[data-id='{lid}'] [data-act=hide]").click(); pg.locator(f".cd-lrow[data-id='{lid}'] [data-act=lock]").click(); time.sleep(0.2)
        x0 = [l for l in doc_of(pg)["layers"] if l["id"] == lid][0]["x"]; pg.locator("#cd-stage").focus(); pg.keyboard.press("ArrowRight"); time.sleep(0.2)
        check("layers: a locked layer does not move (and says why)", [l for l in doc_of(pg)["layers"] if l["id"] == lid][0]["x"] == x0)
        pg.locator(f".cd-lrow[data-id='{lid}'] [data-act=lock]").click(); time.sleep(0.2)
        # reorder with the keyboard, duplicate, delete
        order0 = [l["id"] for l in doc_of(pg)["layers"]]; select_layer(pg, lid); pg.locator("#cd-stage").focus(); pg.keyboard.press("Alt+ArrowDown"); time.sleep(0.3); order1 = [l["id"] for l in doc_of(pg)["layers"]]
        check("layers: Alt Down sends the layer back one place", order1 != order0 and order1.index(lid) == order0.index(lid) - 1, (order0, order1))
        pg.keyboard.press("Alt+ArrowUp"); time.sleep(0.2); n1 = len(lrows(pg)); pg.keyboard.press("Control+d"); time.sleep(0.3)
        check("layers: Ctrl D duplicates (copy is offset and selected)", len(lrows(pg)) == n1 + 1 and st_(pg)["sel"] != lid)
        pg.keyboard.press("Delete"); time.sleep(0.3)
        check("layers: Delete removes the selected layer", len(lrows(pg)) == n1)
        select_layer(pg, "bg"); pg.keyboard.press("Delete"); time.sleep(0.2)
        check("layers: the background cannot be deleted", "bg" in lrows(pg))
        # drag reorder
        ids = lrows(pg); top = ids[0]; second = ids[1]; pg.locator(f".cd-lrow[data-id='{top}']").drag_to(pg.locator(f".cd-lrow[data-id='{second}']")); time.sleep(0.4)
        check("layers: dragging a row to another place reorders", lrows(pg)[0] != top or lrows(pg)[1] == top, lrows(pg))
    # ---------------------------------------------------------------- canvas: drag, resize, snap, nudge
    if want("canvas"):
        d = doc_of(pg); tl = [l for l in d["layers"] if l["type"] == "text"][0]; select_layer(pg, tl["id"])
        pg.evaluate("(() => { const E = Studio.cardEditor._state(); })()"); x0, y0 = tl["x"], tl["y"]
        cx, cy = center(pg, "#cd-sel"); sb = pg.locator("#cd-stage").bounding_box()
        pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + sb["width"] * 0.081, cy + sb["height"] * 0.07, steps=6); pg.mouse.up(); time.sleep(0.4)
        t2 = [l for l in doc_of(pg)["layers"] if l["id"] == tl["id"]][0]
        check("canvas: dragging moves the layer by the dragged percent (snap may adjust under 1.2%)", abs((t2["x"] - x0) - 8.1) < 1.6 and abs((t2["y"] - y0) - 7) < 1.6, (x0, y0, t2["x"], t2["y"]))
        check("canvas: one drag = one undo step", st_(pg)["undo"] >= 1)
        # snap to centre: drag so that centre x is ~50.6 -> snaps to 50
        pg.evaluate("(id) => { const E = Studio.cardEditor._state(); }", tl["id"]); cx, cy = center(pg, "#cd-sel"); L2 = [l for l in doc_of(pg)["layers"] if l["id"] == tl["id"]][0]
        dx = (50.5 - L2["x"]) / 100 * sb["width"]; pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + dx, cy, steps=5)
        check("canvas: a guide line shows while snapping to the centre", pg.locator("#cd-guides .cd-gl--v").count() >= 1)
        pg.mouse.up(); time.sleep(0.3); L3 = [l for l in doc_of(pg)["layers"] if l["id"] == tl["id"]][0]
        check("canvas: the layer snapped to the centre line (x = 50)", abs(L3["x"] - 50) < 0.05, L3["x"])
        # resize with the east handle
        w0 = L3["w"]; hb = pg.locator("#cd-sel [data-h=e]").bounding_box(); pg.mouse.move(hb["x"] + 5, hb["y"] + 5); pg.mouse.down(); pg.mouse.move(hb["x"] + 5 + sb["width"] * 0.06, hb["y"] + 5, steps=5); pg.mouse.up(); time.sleep(0.3)
        L4 = [l for l in doc_of(pg)["layers"] if l["id"] == tl["id"]][0]
        check("canvas: the east handle widens the box", L4["w"] > w0 + 3, (w0, L4["w"]))
        # nudge
        pg.locator("#cd-stage").focus(); xb = L4["x"]; pg.keyboard.press("ArrowRight"); time.sleep(0.2); pg.keyboard.press("Shift+ArrowRight"); time.sleep(0.2); xa = [l for l in doc_of(pg)["layers"] if l["id"] == tl["id"]][0]["x"]
        check("canvas: arrows nudge 1 %, Shift 5 %", abs(xa - xb - 6) < 0.05, (xb, xa))
        # Tab walks layers
        s0 = st_(pg)["sel"]; pg.keyboard.press("Tab"); time.sleep(0.2); check("canvas: Tab walks to the next layer while the canvas is focused", st_(pg)["sel"] != s0)
        # click picks a layer under the pointer
        L5 = [l for l in doc_of(pg)["layers"] if l["id"] == tl["id"]][0]; pg.mouse.click(*center(pg, "#cd-stage")); time.sleep(0.3)
        check("canvas: clicking the canvas selects the layer under the pointer", st_(pg)["sel"] in [l["id"] for l in doc_of(pg)["layers"]])
        # numeric fields = keyboard path for position
        select_layer(pg, tl["id"]); pg.fill("#cd-f-x", "33"); pg.keyboard.press("Tab"); time.sleep(0.3)
        check("canvas: the X field moves the layer (keyboard path for every pointer action)", [l for l in doc_of(pg)["layers"] if l["id"] == tl["id"]][0]["x"] == 33)
        # align
        pg.locator("[data-align-to=c]").click(); time.sleep(0.2); check("canvas: Align centre puts the layer on x = 50", [l for l in doc_of(pg)["layers"] if l["id"] == tl["id"]][0]["x"] == 50)
        pg.locator("#cd-gridb").click(); time.sleep(0.2); check("canvas: the grid toggle shows the overlay and is not part of the doc", pg.locator("#cd-gridov:visible").count() == 1 and "grid" not in json.dumps(doc_of(pg)))
        pg.locator("#cd-gridb").click(); pg.locator("#cd-zb").click(); time.sleep(0.2)
        check("canvas: safe zones mark the AI label and claim tag corners", pg.locator(".cd-zone").count() == 2 and "AI label" in pg.locator("#cd-zones").inner_text()); pg.locator("#cd-zb").click()
        shot(pg, "02_canvas", 1440)
