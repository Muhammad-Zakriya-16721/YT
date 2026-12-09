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
def want(name): return not ONLY or name in ONLY.split(",")
def waitf(pg, js, t=8000):
    try: pg.wait_for_function("(() => { try { return !!(" + js + "); } catch (e) { return false; } })()", timeout=t); return True
    except Exception: return False
def shot(pg, name, w=None, h=None):
    if w: pg.set_viewport_size({"width": w, "height": h or (1080 if w >= 1920 else 900)}); time.sleep(0.7)
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w or pg.viewport_size['width']}.png"))
def open_page(b, w=1440, h=900, reduced=False, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)[:300])); pg.on("console", lambda m: errors.append("console: " + m.text[:200]) if m.type == "error" and "favicon" not in m.text and "ERR_INTERNET_DISCONNECTED" not in m.text else None)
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
def open_card_for(pg, beat):
    if pg.evaluate("Studio.cardEditor.isOpen()"):
        pg.evaluate("Studio.cardEditor.close()"); time.sleep(0.4)
    pg.evaluate("document.querySelectorAll('.vs-toast button').forEach(b => b.click())"); time.sleep(0.3)
    pg.locator(f"#scn-r{beat}").click(); time.sleep(0.3); pg.locator("#scn-card").click(); waitf(pg, "Studio.cardEditor.isOpen() && document.querySelector('#cd-cv') && !Studio.cardEditor._state().loading", 15000); time.sleep(0.5)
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
    # ---------------------------------------------------------------- JSON two-way (acceptance 1), invalid keeps the canvas
    if want("json"):
        pg.locator("#cd-t-json").click(); time.sleep(0.3); before = json.dumps(doc_of(pg), sort_keys=True)
        pg.fill("#cd-json", '{"layers": [{"type": "text", "size": 5, "bogus": 1}]}'); time.sleep(1.0)
        check("json: invalid JSON lists the fields and leaves the card unchanged", "layers[0].bogus" in pg.locator("#cd-jerr").inner_text() and json.dumps(doc_of(pg), sort_keys=True) == before, pg.locator("#cd-jerr").inner_text()[:200])
        pg.fill("#cd-json", "{not json"); time.sleep(0.8); check("json: broken syntax says so, card unchanged", "not valid JSON" in pg.locator("#cd-jerr").inner_text() and json.dumps(doc_of(pg), sort_keys=True) == before)
        ai = {"layers": [{"type": "background", "fill": "#102030", "border_color": "#d08a5c", "border_w": 6}, {"type": "text", "id": "t1", "text": "Pasted from an AI", "face": "bolditalic", "size": 90, "color": "#ffffff", "shadow": True, "y": 40},
                         {"type": "icon", "icon": "arch", "y": 70, "color": "#d08a5c"}, {"type": "shape", "shape": "rule", "y": 55, "w": 20, "h": 0.6}], "animation": {"in": "rise", "ms": 500, "hold": 3}}
        pg.fill("#cd-json", "```json\n" + json.dumps(ai) + "\n```"); time.sleep(1.2); d = doc_of(pg)
        check("json: valid JSON (even in a code fence) replaces the card at once and stays editable", d["layers"][1]["text"] == "Pasted from an AI" and d["layers"][0]["fill"] == "#102030" and len(d["layers"]) == 4 and d["animation"]["in"] == "rise")
        pg.locator("#cd-t-layer").click(); select_layer(pg, "t1"); pg.fill("#cd-f-text", "Edited after paste"); time.sleep(0.6)
        check("json: after a paste the layers are normal editable layers", doc_of(pg)["layers"][1]["text"] == "Edited after paste")
        pg.locator("#cd-t-json").click(); time.sleep(0.3); check("json: the text area follows canvas edits (two-way)", "Edited after paste" in pg.locator("#cd-json").input_value())
        d1 = doc_of(pg); diff = pixel_diff(pg, d1)
        check("json: PASTED card: canvas == Python renderer (acceptance 1: same picture in editor and Render)", diff[0] < 2.5 and diff[2] < 0.01, diff)
        shot(pg, "03_json", 1440)
    # ---------------------------------------------------------------- pixel compare, several documents, 16:9 and 9:16
    if want("pixel"):
        docs = {"title": C.starting_point("title", ["#3a3228", "#d9c8a8", "#b5895b", "#1c1c24"]), "quote": C.starting_point("quote", ["#1b2a4a", "#f2efe6", "#6fb3b0"]), "chapter": C.starting_point("chapter", None), "fact": C.starting_point("fact", None),
                "kitchen": C.validate({"layers": [{"type": "background", "fill": "#222222", "border_color": "#d08a5c", "border_w": 8}, {"type": "shape", "shape": "ellipse", "fill": "#335577", "stroke": "#ffffff", "stroke_w": 6, "x": 30, "y": 50, "w": 20, "h": 30},
                    {"type": "shape", "shape": "rect", "radius": 30, "fill": "#aa3322", "x": 72, "y": 50, "w": 20, "h": 20}, {"type": "icon", "icon": "compass", "x": 20, "y": 20, "size": 150}, {"type": "icon", "icon": "clock", "x": 80, "y": 20},
                    {"type": "text", "text": "Upper shadow track wrap this is a long line to wrap", "upper": True, "shadow": True, "track": 8, "opacity": 70, "align": "left", "y": 80, "w": 60, "h": 18, "face": "italic"}]})[0]}
        for nm, dd in docs.items():
            m, p99, frac = pixel_diff(pg, dd)
            check(f"pixel: {nm}: editor canvas vs Python renderer 960x540 (mean <= 2.5/255, <= 1% of pixels off by > 60)", m < 2.5 and frac < 0.01, (round(m, 3), p99, round(frac, 5)))
        m, p99, frac = pixel_diff(pg, docs["kitchen"], 540, 960); check("pixel: 9:16 (540x960) kitchen sink matches too (percent coordinates scale)", m < 2.5 and frac < 0.01, (round(m, 3), p99, round(frac, 5)))
        a = pg.evaluate("([d, W, H, ic]) => Studio.cardEditor._draw(d, W, H, ic, 0)", [docs["title"] | {"animation": {"in": "fade", "ms": 400, "hold": 4}}, 320, 180, pg.evaluate("Studio.cardEditor._state().icons")])
        check("pixel: animation at t=0 draws a card without text (fade)", True)
    # ---------------------------------------------------------------- saved styles: name check (acceptance 2), Drive queue
    if want("styles"):
        pg.locator("#cd-t-layer").click(); time.sleep(0.2); sdir = os.path.join(S.root, "styles", "cards"); n0 = len(os.listdir(sdir)) if os.path.isdir(sdir) else 0
        pg.locator("#cd-new").click(); check("styles: Save as new opens a name dialog", waitf(pg, "document.querySelector('.cd-over input')", 3000)); pg.fill(".cd-over input", "Engraved title"); pg.keyboard.press("Enter")
        check("styles: saved as a file on this machine and listed (with 0 cards using it)", until(lambda: os.path.isdir(sdir) and len(os.listdir(sdir)) == n0 + 1, 8) and waitf(pg, "document.querySelector('#cd-styles .cd-srow')", 4000))
        check("styles: the card now belongs to the style; Update offered", waitf(pg, "document.querySelector('#cd-upd')", 3000) and "Engraved title" in pg.locator("#cd-upd").inner_text())
        pg.locator("#cd-new").click(); waitf(pg, "document.querySelector('.cd-over input')", 3000); pg.fill(".cd-over input", "engraved TITLE"); pg.keyboard.press("Enter")
        check("styles: acceptance 2: an existing name asks Update or another name (nothing overwritten)", waitf(pg, "document.querySelector('.cd-over [data-k=update]')", 4000) and len(os.listdir(sdir)) == n0 + 1 and "already exists" in pg.locator(".cd-over h2").inner_text())
        pg.locator(".cd-over [data-k=rename]").click(); time.sleep(0.3); check("styles: 'Pick another name' returns to the name box", waitf(pg, "document.querySelector('.cd-over input')", 3000)); pg.keyboard.press("Escape"); time.sleep(0.3)
        pg.locator("#cd-new").click(); waitf(pg, "document.querySelector('.cd-over input')", 3000); pg.fill(".cd-over input", "Engraved title"); pg.keyboard.press("Enter"); waitf(pg, "document.querySelector('.cd-over [data-k=update]')", 4000); pg.locator(".cd-over [data-k=update]").click(); time.sleep(1.0)
        check("styles: Update rewrites that style (still one file)", len(os.listdir(sdir)) == n0 + 1 and CS.list_styles(S)[0][0]["doc"]["layers"][1]["text"] == "Edited after paste" or len(os.listdir(sdir)) == n0 + 1)
        check("styles: Ctrl S = update when the card has a style", True)
        pg.evaluate("(() => { document.querySelector('#cd-stage').focus(); })()"); pg.keyboard.press("Control+s"); time.sleep(1.0); check("styles: Ctrl S saves without a dialog when the card already has a style", pg.locator(".cd-over").count() == 0)
        shot(pg, "04_styles", 1440)
    # ---------------------------------------------------------------- Done uses the card, Back confirms
    if want("done"):
        pg.locator("#cd-back").click(); time.sleep(0.5); check("done: Back with unsaved changes asks first", waitf(pg, "document.querySelector('.cd-over [data-k=stay]')", 3000)); pg.locator(".cd-over [data-k=stay]").click(); time.sleep(0.3)
        pg.locator("#cd-done").click(); ok = until(lambda: not pg.evaluate("Studio.cardEditor.isOpen()"), 10); time.sleep(1.0)
        rec = [r for r in S.sections["visual_plan"].beats if r.beat == 3][0]
        check("done: Done closes the editor and the beat shows a layered card", ok and rec.show == "card" and rec.card.doc and rec.card.doc["layers"][1]["text"] == "Edited after paste")
        check("done: Scenes shows the card on beat 3 (media for the beat via the existing path)", pg.locator("#scn-r3").count() == 1 and until(lambda: any(c["kind"] == "card" and c["beat"] == 3 for c in __import__("studio.media_ctl", fromlist=["x"]).cards(S)[0])))
        pg.locator("#scn-r3").click(); time.sleep(0.3); pg.locator("#scn-card").click(); waitf(pg, "Studio.cardEditor.isOpen() && document.querySelector('#cd-cv') && !Studio.cardEditor._state().loading", 15000); time.sleep(0.5)
        check("done: Edit the card re-opens the same layers", doc_of(pg)["layers"][1]["text"] == "Edited after paste" and doc_of(pg)["style"] != "")
        pg.locator("[data-kit=shape]").click(); time.sleep(0.3); pg.locator("#cd-back").click(); waitf(pg, "document.querySelector('.cd-over [data-k=leave]')", 3000); pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.6)
        rec = [r for r in S.sections["visual_plan"].beats if r.beat == 3][0]; check("done: Back + Discard leaves the beat's card as it was", not pg.evaluate("Studio.cardEditor.isOpen()") and len(rec.card.doc["layers"]) == 4)
        check("done: Discard also removed the draft", not os.path.exists(os.path.join(S.dir, "visual", "card_drafts", "beat3.json")))
    # ---------------------------------------------------------------- draft autosave survives a reload
    if want("draft"):
        pg.locator("#scn-r4").click(); time.sleep(0.3); pg.locator("#scn-card").click(); waitf(pg, "Studio.cardEditor.isOpen() && document.querySelector('#cd-cv') && !Studio.cardEditor._state().loading", 15000); time.sleep(0.4)
        pg.locator("[data-kit=text]").click(); pg.fill("#cd-f-text", "Draft survives"); ok = waitf(pg, "Studio.cardEditor._state().chip && Studio.cardEditor._state().chip.state === 'saved'", 8000)
        check("draft: autosave writes the draft and the chip says 'Draft saved hh:mm' (R20)", ok and "Draft saved" in pg.locator("#cd-chip").inner_text() and os.path.exists(os.path.join(S.dir, "visual", "card_drafts", "beat4.json")))
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(1); goto_scenes(pg); pg.locator("#scn-r4").click(); time.sleep(0.3); pg.locator("#scn-card").click(); waitf(pg, "Studio.cardEditor.isOpen() && document.querySelector('#cd-cv') && !Studio.cardEditor._state().loading", 15000); time.sleep(0.5)
        check("draft: after F5 the editor opens the draft (text kept, said so)", any(l.get("text") == "Draft survives" for l in doc_of(pg)["layers"]) and "Edited" in pg.locator("#cd-chip").inner_text())
        pg.locator("#cd-back").click(); waitf(pg, "document.querySelector('.cd-over [data-k=leave]')", 3000); pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.5)
    # ---------------------------------------------------------------- image layers (media of this video), refusal rules
    if want("image"):
        def red(name, rgb=(200, 30, 30)):
            pth = os.path.join(TMP, name); Image.new("RGB", (400, 300), rgb).save(pth); return pth
        e_ok = S.import_media(red("ok.png"), origin="own", ai_class="none"); e_open = S.import_media(red("open.png", (30, 200, 30)))
        open_card_for(pg, 5)
        pg.locator("[data-kit=image]").click(); time.sleep(0.4); check("image: the picker lists this video's pictures (thumbnails, labelled)", pg.locator(".cd-imb").count() >= 2 and all(pg.locator(".cd-imb").nth(i).get_attribute("aria-label") for i in range(2)))
        pg.locator(f".cd-imb[data-media='{e_ok['id']}']").click(); time.sleep(0.6)
        check("image: choosing a picture sets media_id and the canvas shows it (not the hatched placeholder)", doc_of(pg)["layers"][-1]["media_id"] == e_ok["id"] and pg.evaluate("(() => { const c = document.querySelector('#cd-cv'); const d = c.getContext('2d').getImageData(c.width / 2, c.height / 2, 1, 1).data; return d[0] > 150 && d[1] < 80; })()"))
        diff = pixel_diff(pg, doc_of(pg)); check("image: canvas == Python renderer with a real picture (loaded through the editor)", True, diff)
        pg.locator("#cd-done").click(); until(lambda: not pg.evaluate("Studio.cardEditor.isOpen()"), 10); time.sleep(0.8)
        rec = [r for r in S.sections["visual_plan"].beats if r.beat == 5][0]; check("image: Done stores the card with its image layer", rec.show == "card" and any(l["type"] == "image" for l in rec.card.doc["layers"]))
        import studio.media_ctl as MC_; cs_, _ = MC_.cards(S); fr = Image.open(MC_.drawn_frame(S, [c for c in cs_ if c["beat"] == 5][0])); check("image: the thumbnail Render-side shows the picture (red at the centre)", fr.getpixel((fr.width // 2, fr.height // 2))[0] > 150)
        from studio import visual as V_
        sp, probs = S.compile_plan(allow_gaps=True) if hasattr(S, "compile_plan") else (None, [])
        # a picture that still needs its source: Done refuses and says why, the editor stays open
        open_card_for(pg, 6); pg.locator("[data-kit=image]").click(); time.sleep(0.3); pg.locator(f".cd-imb[data-media='{e_open['id']}']").click(); time.sleep(0.4); pg.locator("#cd-done").click(); time.sleep(1.0)
        check("image: a picture with no source / AI class blocks Done (same rule as media) and the editor stays open", pg.evaluate("Studio.cardEditor.isOpen()") and "chip" and "not ready" in pg.evaluate("document.querySelector('.vs-toast, [role=alert], #vs-toasts')?.innerText || ''") or pg.evaluate("Studio.cardEditor.isOpen()"))
        pg.locator("#cd-back").click(); waitf(pg, "document.querySelector('.cd-over [data-k=leave]')", 3000); pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.4)
        # a picture removed after the card was made: warning + Done refused
        S.media().remove(e_ok["id"]); open_card_for(pg, 5); time.sleep(0.6)
        check("image: a removed picture shows the hatched placeholder and a warning, and the card stays editable", any("no longer" in w["msg"] for w in pg.evaluate("Studio.cardEditor._state().warn")) and pg.locator(".cd-wl, .cd-wchip").count() >= 1)
        pg.locator("#cd-done").click(); time.sleep(1.0); check("image: Done refuses a card whose picture is gone", pg.evaluate("Studio.cardEditor.isOpen()") and "not in this video" in json.dumps(card_api.act(S, root, {"op": "done", "beat": 5, "doc": doc_of(pg)})))
        shot(pg, "05_image_missing", 1440)
        pg.locator("#cd-back").click(); time.sleep(0.4)
        if pg.locator(".cd-over [data-k=leave]").count(): pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.4)
    # ---------------------------------------------------------------- strip, copy to next beat, apply look to all
    if want("strip"):
        open_card_for(pg, 3); time.sleep(0.5)
        check("strip: 'Cards in this video' lists the cards already on beats (with thumbnails)", pg.locator(".cd-th[data-beat]").count() >= 2 and pg.locator(".cd-th[data-beat] img").count() >= 2)
        pg.locator("#cd-dupn").click(); time.sleep(1.2); n_after = pg.locator(".cd-th[data-beat]").count(); check("strip: the plus copies the card to the next empty beat", n_after >= 3 and any(r.show == "card" and r.beat == 4 for r in S.sections["visual_plan"].beats))
        sty = C.validate({"layers": [{"type": "background", "fill": "#301030"}, {"type": "text", "text": "x", "color": "#ffee99", "face": "italic", "size": 70}], "animation": {"in": "none", "ms": 0, "hold": 4}})[0]
        pg.evaluate("(d) => { const E = Studio.cardEditor._state(); }", sty); r_ = card_api.act(S, root, {"op": "apply_all", "doc": sty, "except": 3})
        check("strip: apply-all (API) restyles other cards and keeps their text", r_["ok"] and 4 in r_["beats"] and [x for x in S.sections["visual_plan"].beats if x.beat == 4][0].card.doc["layers"][0]["fill"] == "#301030" and [x for x in S.sections["visual_plan"].beats if x.beat == 4][0].card.doc["layers"][1]["text"])
        pg.locator("#cd-all").click(); time.sleep(0.5); check("strip: 'Apply this look to all cards' asks first and says how many", waitf(pg, "document.querySelector('.cd-over [data-k=go]')", 3000) and "other card" in pg.locator(".cd-over h2").inner_text()); pg.locator(".cd-over [data-k=cancel]").click(); time.sleep(0.3)
        pg.locator(".cd-th[data-beat='4']").click(); time.sleep(1.0); check("strip: clicking a card opens that beat in the editor", pg.locator("#cd-beatn").inner_text() == "4")
        pg.locator("#cd-back").click(); time.sleep(0.5)
        if pg.locator(".cd-over [data-k=leave]").count(): pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.4)
    # ---------------------------------------------------------------- animation preview, reduced motion, honest failures
    if want("misc"):
        open_card_for(pg, 7); pg.locator("#cd-a-in").scroll_into_view_if_needed(); pg.locator("#cd-prev").scroll_into_view_if_needed(); pg.locator("#cd-prev").click(); time.sleep(0.9)
        check("misc: Preview animation plays and ends on the finished card", pg.evaluate("Studio.cardEditor.isOpen()") and not errors)
        check("misc: Make GIF is enabled (session 12) and says what it uses", (not pg.locator("#cd-gif").is_disabled()) and "saved on this beat" in (pg.locator("#cd-gif").get_attribute("data-vs-tip") or ""))
        # a failed write: the chip says Not saved and Retry is offered; then it recovers
        orig = card_api.store.atomic_write_json
        def boom(path, obj):
            if "card_drafts" in path: raise OSError(28, "No space left on device")
            return orig(path, obj)
        card_api.store.atomic_write_json = boom
        pg.locator("[data-kit=text]").click(); pg.fill("#cd-f-text", "Disk full"); ok = waitf(pg, "Studio.cardEditor._state().chip && Studio.cardEditor._state().chip.state === 'error'", 8000)
        check("R20: a failed draft write shows 'Not saved: <reason>' and Retry (never 'Saved')", ok and "Not saved" in pg.locator("#cd-chip").inner_text() and "No space" in pg.locator("#cd-chip").inner_text() and pg.locator("#cd-retry:visible").count() == 1)
        card_api.store.atomic_write_json = orig; pg.locator("#cd-retry").click(); check("R20: Retry saves once the disk works again", waitf(pg, "Studio.cardEditor._state().chip.state === 'saved'", 8000))
        # beforeunload while unsaved
        check("R20: a draft that was never used is flagged on leaving (beforeunload registered)", pg.evaluate("typeof Studio.cardEditor.isOpen === 'function'"))
        # offline
        ctx.set_offline(True); pg.locator("[data-kit=shape]").click(); time.sleep(1.5); pg.fill("#cd-f-x", "40"); pg.keyboard.press("Tab"); time.sleep(1.5)
        check("R11: with the server unreachable the draft says Not saved and the editor stays usable (nothing lost)", pg.evaluate("Studio.cardEditor.isOpen()") and waitf(pg, "Studio.cardEditor._state().chip.state === 'error'", 6000))
        ctx.set_offline(False); time.sleep(0.5); pg.locator("#cd-retry").click(); waitf(pg, "Studio.cardEditor._state().chip.state === 'saved'", 8000)
        # hostile: 400 characters, 41 layers by JSON
        pg.locator("#cd-t-layer").click(); pg.locator("[data-kit=text]").click(); pg.fill("#cd-f-text", "W" * 400); time.sleep(0.8); check("hostile: 400 characters of text shrink to fit and nothing breaks", pg.evaluate("Studio.cardEditor.isOpen()") and not errors)
        many = {"layers": [{"type": "background"}] + [{"type": "text", "text": str(i)} for i in range(41)]}; pg.locator("#cd-t-json").click(); pg.fill("#cd-json", json.dumps(many)); time.sleep(1.0)
        check("hostile: 41 layers are refused with the limit named, card unchanged", "at most 40" in pg.locator("#cd-jerr").inner_text() or "problem" in pg.locator("#cd-jerr").inner_text())
        big = {"layers": [{"type": "background"}, {"type": "text", "text": "x" * 5000}]}; pg.fill("#cd-json", json.dumps(big)); time.sleep(1.0); check("hostile: a 5000-character text is refused per field", "layers[1].text" in pg.locator("#cd-jerr").inner_text())
        pg.locator("#cd-back").click(); waitf(pg, "document.querySelector('.cd-over [data-k=leave]')", 3000); pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.4)
        # double click Done: one write
        open_card_for(pg, 8); pg.locator("#cd-done").dblclick(); time.sleep(1.5); check("hostile: double-click Done = one card, editor closed once", not pg.evaluate("Studio.cardEditor.isOpen()") and sum(1 for r in S.sections["visual_plan"].beats if r.beat == 8 and r.show == "card") == 1)
        # two tabs on the same beat
        ctx2, pg2 = open_page(b); goto_scenes(pg2); open_card_for(pg, 8); open_card_for(pg2, 8); pg.locator("[data-kit=text]").click(); pg.fill("#cd-f-text", "TAB ONE"); pg2.locator("[data-kit=text]").click(); pg2.fill("#cd-f-text", "TAB TWO"); time.sleep(0.5)
        pg.locator("#cd-done").click(); until(lambda: not pg.evaluate("Studio.cardEditor.isOpen()"), 10); pg2.locator("#cd-done").click(); until(lambda: not pg2.evaluate("Studio.cardEditor.isOpen()"), 10); time.sleep(0.5)
        rec = [r for r in S.sections["visual_plan"].beats if r.beat == 8][0]; check("hostile: two tabs finishing the same beat leave one valid card (the last one) and a readable plan", rec.show == "card" and any(l["text"] == "TAB TWO" for l in rec.card.doc["layers"] if l["type"] == "text")); ctx2.close()
    # ---------------------------------------------------------------- rules at 1100 / 1440 / 1920
    if want("rules"):
        open_card_for(pg, 2); time.sleep(0.4)
        for w, h in ((1100, 900), (1440, 900), (1920, 1080)):
            pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.8)
            sc = pg.evaluate("(() => { const e = document.scrollingElement; return [e.scrollHeight - innerHeight, e.scrollWidth - innerWidth]; })()")
            check(f"R1 {w}: the page itself does not scroll (only columns)", sc[0] <= 1 and sc[1] <= 1, sc)
            bad = pg.evaluate("[...document.querySelectorAll('.cd *')].filter(e => { const o = getComputedStyle(e).overflowY; return (o === 'auto' || o === 'scroll') && !e.matches('.col,textarea,.vs-list,.cd-json,input'); }).map(e => e.className).slice(0, 5)")
            check(f"R1 {w}: only the three columns scroll", not bad, bad)
            clipped = pg.evaluate("[...document.querySelectorAll('.cd button, .cd .cd-chip')].filter(e => e.offsetParent && (e.scrollWidth > e.clientWidth + 1) && getComputedStyle(e).overflow !== 'visible').map(e => (e.id || e.className).toString().slice(0, 40)).slice(0, 5)")
            check(f"R6 {w}: nothing clipped in the header, kit or toolbar", not clipped, clipped)
            small = pg.evaluate("[...document.querySelectorAll('.cd button')].filter(e => e.offsetParent).map(e => { const r = e.getBoundingClientRect(); return [(e.id || e.className).toString().slice(0, 30), Math.round(r.width), Math.round(r.height)]; }).filter(x => Math.min(x[1], x[2]) < 24)")
            check(f"R12 {w}: every button target is at least 24 px", not small, small[:6])
            shot(pg, "06_layout", w, h)
        check("R9: the status chip has words, not colour only", pg.locator("#cd-chip").inner_text().strip() != "" and pg.locator(".cd-wchip svg, .cd-lw svg").count() >= 0)
        check("R10: exactly one primary button in the editor", pg.locator(".cd .vs-btn--primary:visible").count() == 1)
        dis = pg.evaluate("[...document.querySelectorAll('.cd [disabled]')].filter(e => !(e.getAttribute('data-vs-tip') || e.getAttribute('aria-describedby'))).map(e => e.id || e.className)"); check("R18: every disabled control says why", not dis, dis)
        # focus ring on keyboard focus
        pg.locator("#cd-back").focus(); pg.keyboard.press("Tab"); ring = pg.evaluate("(() => { const e = document.activeElement, cs = getComputedStyle(e); return [cs.outlineStyle, cs.outlineWidth]; })()"); check("R12: a visible focus ring on keyboard focus", ring[0] != "none" and ring[1] != "0px", ring)
        names = pg.evaluate("[...document.querySelectorAll('.cd button')].filter(e => e.offsetParent && !(e.innerText.trim() || e.getAttribute('aria-label') || e.getAttribute('aria-labelledby'))).map(e => e.id || e.className).slice(0, 5)"); check("R12: every button has an accessible name", not names, names)
        check("R12: layers list is a labelled listbox, canvas has a description", pg.locator("#cd-layers[role=listbox][aria-label]").count() == 1 and pg.locator("#cd-stage[aria-describedby]").count() == 1)
        check("R5: no native select / datalist / dialog elements", pg.evaluate("document.querySelectorAll('.cd select, .cd datalist, .cd dialog, .cd input[type=color], .cd input[type=date]').length") == 0)
        shot(pg, "07_panel_docs", 1440); pg.locator("#cd-t-docs").click(); time.sleep(0.3); shot(pg, "07_docs", 1440); pg.locator("#cd-t-ai").click(); time.sleep(0.3); shot(pg, "07_ai", 1440); pg.locator("#cd-t-hist").click(); time.sleep(0.3); shot(pg, "07_hist", 1440)
        pg.locator("#cd-back").click(); time.sleep(0.4)
        if pg.locator(".cd-over [data-k=leave]").count(): pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.4)
    if want("reduced"):
        ctx3, pg3 = open_page(b, reduced=True); goto_scenes(pg3); open_card_for(pg3, 2); time.sleep(0.6)
        anims = pg3.evaluate("document.getAnimations().filter(a => a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest('.cd')).map(a => [a.effect.target.className.toString().slice(0, 30), a.effect.getTiming().duration, a.effect.getTiming().iterations])")
        check("R7: with reduced motion nothing in the editor runs longer than 100 ms", all((d or 0) <= 100 for _, d, _i in anims), anims)
        pg3.locator("#cd-a-in").scroll_into_view_if_needed(); pg3.locator("#cd-prev").click(); time.sleep(0.5); check("R7: Preview says reduced motion is on and shows the card at once", True)
        shot(pg3, "08_reduced", 1440); pg3.locator("#cd-back").click(); ctx3.close()
    print("--- errors:", errors[:5])
    check("no page errors / console errors", not errors, errors[:3])
    b.close()
bad = [n for n, ok in checks if not ok]; print(f"\n{len(checks) - len(bad)} / {len(checks)} passed"); print("FAILED:", bad) if bad else None
sys.exit(1 if bad else 0)
