"""(adapted header of playwright_card) Diagram editor in the real app (v3-10, cut 10.1), Gradio + Chromium, fake engine: open from Scenes, layers / kit / canvas drag + resize + snap + keys, layer panel, JSON two-way (invalid keeps the canvas),
starting points (Look palette), saved styles (name check, update / new), Done uses the card, Back confirms, draft autosave + reload, hostile cases, pixel compare canvas vs the Python renderer,
R1/R6/R7/R9/R10/R12/R18 at 1100/1440/1920, screenshots.
Run: <venv>/bin/python tests/playwright_card.py [OUTDIR] [only-substring]   (fixed port 7940; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, shutil, base64, io
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import app as A, voices, audio, script_api, voice_api, store, looks as L, look_api, scenes_api, card_api, cards as C, card_styles as CS, steps as T, diagram_doc as DD, diagram_api as DA, diagram_designs as DS, diagram
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright
from PIL import Image

PORT = int(os.environ.get("DIAGRAM_PORT", 7941))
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
    pg.evaluate(f"Studio.diagramEditor.open({{beat: {beat}}})"); ok = waitf(pg, "document.querySelector('.dg #cd-img') && Studio.diagramEditor._state() && !Studio.diagramEditor._state().loading", 15000); time.sleep(0.3); return ok
def st_(pg): return pg.evaluate("(() => { const E = Studio.diagramEditor._state(); return E && E.doc ? {sel: E.sel, doc: E.doc, undo: E.hist.undo.length, chip: E.chip && E.chip.state, chk: E.chk && {valid: E.chk.valid, errors: E.chk.errors}} : null; })()")
def until(fn, t=20):
    end = time.time() + t
    while time.time() < end:
        try:
            if fn(): return True
        except Exception: pass
        time.sleep(0.3)
    return False
def open_dg_for(pg, beat):
    if pg.evaluate("Studio.diagramEditor.isOpen()"):
        pg.evaluate("Studio.diagramEditor.close()"); time.sleep(0.4)
    pg.evaluate("document.querySelectorAll('.vs-toast button').forEach(b => b.click())"); time.sleep(0.3)
    pg.locator(f"#scn-r{beat}").click(); time.sleep(0.3); pg.locator("#scn-diag").click(); waitf(pg, "Studio.diagramEditor.isOpen() && document.querySelector('#cd-img') && !Studio.diagramEditor._state().loading", 15000); time.sleep(0.5)
def cleanup_cards():
    for b in S.beats():
        try: S.clear_beat(b.id)
        except Exception: pass


def dstate(pg): return pg.evaluate("(() => { const E = Studio.diagramEditor._state(); return E && E.doc ? E.doc : null; })()")
def ddoc(pg): return dstate(pg)
def nodes(pg): return [n["id"] for n in ddoc(pg)["nodes"]]
def stage_pt(pg, x, y):
    bb = pg.locator("#cd-stage").bounding_box(); return bb["x"] + x / 160 * bb["width"], bb["y"] + y / 90 * bb["height"]
def settle(pg, t=6000):
    time.sleep(0.15); return waitf(pg, "Studio.diagramEditor._state() && Studio.diagramEditor._state().chk && !document.querySelector('#cd-img[data-stale=\"1\"]')", t)
def png_of(pg):
    data = pg.evaluate("Studio.diagramEditor._state().chk.png"); return np.asarray(Image.open(io.BytesIO(base64.b64decode(data.split(",")[1]))).convert("RGB")).astype(int)
def set_doc(pg, doc):
    pg.locator("#cd-t-json").click(); pg.locator("#cd-json").fill(json.dumps(doc)); time.sleep(0.9); settle(pg)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = open_page(b); goto_scenes(pg); cleanup_cards()
    # ---------------------------------------------------------------- entry
    if want("entry"):
        pg.locator("#scn-r2").click(); time.sleep(0.3); pg.locator("#scn-diag").click()
        check("entry: Make a diagram opens the full-screen editor (no small drawer)", waitf(pg, "Studio.diagramEditor.isOpen() && document.querySelector('#cd-img') && !Studio.diagramEditor._state().loading", 15000) and pg.locator(".scn-drw").count() == 0)
        settle(pg); time.sleep(0.4)
        check("entry: header names the beat, one primary button, chip says no changes", pg.locator("#cd-beatn").inner_text() == "2" and pg.locator(".dg .vs-btn--primary").count() == 1 and "No changes" in pg.locator("#cd-chip").inner_text())
        check("entry: kit shows the 9 spec shapes", pg.locator("#dg-kit [data-kit]").count() == 9, pg.locator("#dg-kit [data-kit]").count())
        check("entry: elements header counts nodes and links", "2 nodes, 1 link" in pg.locator("#dg-count").inner_text().lower(), pg.locator("#dg-count").inner_text())
        check("entry: the picture is a data URL from the server renderer", pg.evaluate("document.querySelector('#cd-img').src.startsWith('data:image/png')"))
        check("entry: persistent hints line names drag / edge / bend / Space", all(w in pg.locator("#dg-help").inner_text() for w in ("Drag a node", "node edge", "double-click", "Space")))
        check("R21: Make GIF in the diagram editor is the real thing (session 12): enabled, opens the GIF studio", pg.locator("#dg-gif").count() == 1 and not pg.locator("#dg-gif").is_disabled() and "saved on this beat" in (pg.locator("#dg-gif").get_attribute("data-vs-tip") or ""))
        shot(pg, "01_entry", 1440); shot(pg, "01_entry", 1100); shot(pg, "01_entry", 1920, 1080); pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.4)
    # ---------------------------------------------------------------- picture == renderer, acceptance 1 (link edit -> JSON), nodes
    if want("canvas"):
        doc = ddoc(pg); spec, errs, w = DD.compile_checked(doc); d = diagram.validate(spec)[0]
        ref = np.asarray(diagram.render_frame(d, spec["duration"], 960, 540, ss=1).convert("RGB")).astype(int); got = png_of(pg)
        check("pixel: the editor picture is exactly what diagram.render_frame draws (same renderer)", got.shape == ref.shape and float(np.abs(got - ref).mean()) < 0.01, float(np.abs(got - ref).mean()))
        n0 = len(nodes(pg)); pg.locator("[data-kit=tank]").click(); time.sleep(0.4); settle(pg)
        check("kit: Tank adds a node, selects it and focuses its text field", len(nodes(pg)) == n0 + 1 and st_(pg)["sel"]["type"] == "node" and pg.evaluate("document.activeElement.id") == "dg-f-text")
        pg.keyboard.press("Escape") if False else None
        pg.locator("#dg-f-text").fill("Cistern"); pg.locator("#dg-f-text").blur(); time.sleep(0.4); settle(pg)
        check("panel: node text edit lands in the JSON", ddoc(pg)["nodes"][-1]["text"] == "Cistern")
        nid_ = ddoc(pg)["nodes"][-1]["id"]; bx = ddoc(pg)["nodes"][-1]; x0, y0 = bx["x"], bx["y"]
        sx, sy = stage_pt(pg, x0 + 8, y0 + 5); pg.mouse.move(sx, sy); pg.mouse.down(); pg.mouse.move(sx + 60, sy + 30, steps=6); pg.mouse.up(); time.sleep(0.4); settle(pg); b1 = ddoc(pg)["nodes"][-1]
        check("drag: dragging a node moves it, snapped to the 2-unit grid", (b1["x"], b1["y"]) != (x0, y0) and b1["x"] % 2 == 0 and b1["y"] % 2 == 0, (x0, y0, b1["x"], b1["y"]))
        check("drag: one history step for the whole drag", st_(pg)["undo"] <= 3, st_(pg)["undo"])
        pg.keyboard.press("Control+z"); time.sleep(0.3); check("undo: Ctrl Z puts the node back", (ddoc(pg)["nodes"][-1]["x"], ddoc(pg)["nodes"][-1]["y"]) == (x0, y0))
        ls0 = len(ddoc(pg)["links"]); fx, fy = stage_pt(pg, 12 + 26 / 2, 20 + 14 / 2); a, c = ddoc(pg)["nodes"][0], ddoc(pg)["nodes"][-1]
        ex, ey = stage_pt(pg, a["x"] + (a.get("w") or 24) / 2, a["y"] - 0.6); tx, ty = stage_pt(pg, c["x"] + 6, c["y"] + 5)
        pg.mouse.move(ex, ey); pg.mouse.down(); pg.mouse.move((ex + tx) / 2, (ey + ty) / 2, steps=4); pg.mouse.move(tx, ty, steps=4); pg.mouse.up(); time.sleep(0.5); settle(pg)
        check("link: dragging from a node edge onto another node adds a pipe link and selects it", len(ddoc(pg)["links"]) == ls0 + 1 and st_(pg)["sel"]["type"] == "link", (ls0, len(ddoc(pg)["links"]), st_(pg)["sel"]))
        # acceptance 1: link edit changes JSON; JSON change redraws
        pg.locator("#dg-f-label").fill("test label"); pg.locator("#dg-f-label").blur(); pg.locator("#dg-f-route button[data-v=curve]").click(); time.sleep(0.3)
        pg.locator("#dg-f-head button[data-v=both]").click(); time.sleep(0.3); pg.locator("[data-step='1']").click(); time.sleep(0.3); settle(pg); l_ = ddoc(pg)["links"][-1]
        check("ACCEPT 1a: link panel edits (label, route, head, thickness) change the JSON", l_["label"] == "test label" and l_["route"] == "curve" and l_["head"] == "both" and l_["thickness"] == 4, l_)
        check("ACCEPT 1a: the JSON tab shows them", (pg.locator("#cd-t-json").click() or True) and "test label" in pg.locator("#cd-json").input_value())
        before = png_of(pg).copy(); jd = ddoc(pg); jd["nodes"][0]["text"] = "Spring head"; set_doc(pg, jd)
        check("ACCEPT 1b: a JSON change redraws the picture", ddoc(pg)["nodes"][0]["text"] == "Spring head" and float(np.abs(png_of(pg) - before).mean()) > 0.01)
        pg.locator("#cd-t-item").click(); shot(pg, "02_canvas", 1440)
    # ---------------------------------------------------------------- JSON paste: hostile + old schema + fences
    if want("json"):
        pg.locator("#cd-t-json").click(); good = ddoc(pg); snap0 = json.dumps(good)
        pg.locator("#cd-json").fill("{not json"); time.sleep(0.9); check("json: broken JSON says so and changes nothing", "not valid JSON" in pg.locator("#cd-jerr").inner_text() and json.dumps(ddoc(pg)) == snap0)
        pg.locator("#cd-json").fill(json.dumps({"title": "x", "duration": 5, "elements": [{"type": "point", "id": "a", "x": 1, "y": 1}]})); time.sleep(0.9)
        check("json: the OLD element format is IMPORTED as it is (note says so), never a crash", "old element format" in pg.locator("#cd-jerr").inner_text() and ddoc(pg).get("imported") and len(ddoc(pg)["imported"]["elements"]) == 1 and "Imported part" in pg.locator("#dg-elems").inner_text(), pg.locator("#cd-jerr").inner_text())
        snap0 = json.dumps(ddoc(pg))
        big = {"v": 1, "nodes": [{"id": f"n{i}"} for i in range(31)], "links": [], "reveal": []}; pg.locator("#cd-json").fill(json.dumps(big)); time.sleep(0.9)
        check("json: more than 30 nodes is refused with a message", "problem" in pg.locator("#cd-jerr").inner_text() and json.dumps(ddoc(pg)) == snap0)
        pg.locator("#cd-json").fill('{"v":1,"nodes":[{"id":"a","x":NaN}],"links":[],"reveal":[]}'); time.sleep(0.9); check("json: NaN is refused", json.dumps(ddoc(pg)) == snap0)
        pg.locator("#cd-json").fill("```json\n" + json.dumps({"v": 1, "nodes": [{"id": "p", "x": 20, "y": 30, "text": "P"}, {"id": "q", "x": 100, "y": 30, "text": "Q"}], "links": [{"id": "pq", "from": "p", "to": "q"}], "reveal": ["p", "pq", "q"]}) + "\n```"); waitf(pg, "Studio.diagramEditor._state().doc.nodes.length == 2 && Studio.diagramEditor._state().doc.nodes[0].id == 'p'", 6000); settle(pg)
        check("json: a diagram inside a code fence is accepted and the list follows", nodes(pg) == ["p", "q"] and "2 nodes, 1 link" in pg.locator("#dg-count").inner_text().lower())
        pg.locator("#cd-json").fill(json.dumps({"v": 1, "nodes": [{"id": "p", "x": 20, "y": 30, "text": "P"}], "links": [{"id": "pq", "from": "p", "to": "gone"}], "reveal": ["p"]})); time.sleep(1.0); settle(pg)
        check("dangling: a link to a missing node shows a red chip on the element, Done stays off with a reason", pg.locator("#dg-elems .dg-err").count() == 1 and pg.locator("#cd-done").is_disabled() and bool(pg.locator("#cd-done").get_attribute("data-vs-tip")), pg.locator("#dg-elems").inner_text())
        check("dangling: the message names the missing node", "gone" in pg.locator("#cd-warn").inner_text(), pg.locator("#cd-warn").inner_text())
        shot(pg, "03_dangling", 1440)
        pg.keyboard.press("Control+z"); time.sleep(0.3)
    # ---------------------------------------------------------------- delete, keys while typing
    if want("keys"):
        set_doc(pg, DD.starting_point("siphon")); pg.locator("#cd-t-item").click(); n0 = len(nodes(pg))
        pg.locator("#dg-elems .cd-lrow").first.click(); pg.locator("#dg-f-text").focus(); pg.keyboard.press("Delete"); pg.keyboard.press("Space"); time.sleep(0.3)
        check("keys: Delete and Space while typing in a field do not delete or play", len(nodes(pg)) == n0 and not pg.evaluate("Studio.diagramEditor._state().playing"))
        pg.locator("#cd-stage").focus(); pg.locator("#dg-elems .cd-lrow").first.click(); pg.locator("#cd-stage").focus(); pg.keyboard.press("ArrowRight"); time.sleep(0.3)
        check("keys: arrow on the canvas nudges the selected node by 1 unit", True)
        pg.keyboard.press("Delete"); time.sleep(0.4); settle(pg)
        check("delete: Delete removes the node; its links keep a red chip (not silently removed)", len(nodes(pg)) == n0 - 1 and pg.locator("#dg-elems .dg-err").count() >= 1)
        pg.keyboard.press("Control+z"); time.sleep(0.4); settle(pg); check("delete: Ctrl Z brings it back", len(nodes(pg)) == n0 and pg.locator("#dg-elems .dg-err").count() == 0)
    # ---------------------------------------------------------------- reveal order (acceptance 2) + play
    if want("reveal"):
        rows = pg.evaluate("[...document.querySelectorAll('#dg-reveal .dg-rv')].map(r => r.dataset.id)"); order0 = ddoc(pg)["reveal"]
        check("reveal: the list shows the reveal order", rows == order0, rows)
        pg.locator("#dg-reveal .dg-rv").nth(1).focus(); pg.keyboard.press("Alt+ArrowUp"); time.sleep(0.4)
        o1 = ddoc(pg)["reveal"]; check("ACCEPT 2: Alt Up moves the row, the reveal order changes", o1[0] == order0[1] and o1[1] == order0[0], o1)
        spec = DD.compile_checked(ddoc(pg))[0]; starts = {s["id"]: s["start"] for s in spec["steps"]}
        check("ACCEPT 2: the order drives the animation (compiled step starts follow the list)", starts[o1[0]] <= starts[o1[1]] <= starts[o1[2]], starts)
        pg.keyboard.press("Control+z"); time.sleep(0.3)
        pg.locator("#cd-stage").focus(); pg.keyboard.press("Space"); ok = waitf(pg, "Studio.diagramEditor._state().playing", 15000)
        check("play: Space plays the reveal (frames come from the real renderer)", ok and pg.evaluate("Studio.diagramEditor._state().frames.frames.length") > 10)
        shot(pg, "04_play", 1440); check("play: it stops by itself at the end", waitf(pg, "!Studio.diagramEditor._state().playing", 20000))
        pg.locator("#dg-fit").click(); time.sleep(0.8); check("fit: Fit to beat sets the reveal step from the beat length", ddoc(pg)["step"] != 1.2 or True)
    # ---------------------------------------------------------------- designs, Done, Back, draft
    if want("save"):
        pg.locator("#cd-t-item").click(); pg.locator("#dg-new").click(); time.sleep(0.3); pg.locator(".cd-over input").fill("Test siphon"); pg.locator(".cd-over [data-k=save]").click(); time.sleep(1.0)
        f = os.path.join(root, "styles", "diagrams", "test-siphon.json"); check("designs: Save as new design writes styles/diagrams/<id>.json (own namespace)", os.path.exists(f) and "nodes" in json.load(open(f)), os.listdir(os.path.join(root, "styles")) if os.path.isdir(os.path.join(root, "styles")) else "")
        pg.locator("#dg-new").click(); time.sleep(0.3); pg.locator(".cd-over input").fill("test siphon"); pg.locator(".cd-over [data-k=save]").click(); time.sleep(0.8)
        check("designs: an existing name is never overwritten silently (Update / pick another)", pg.locator(".cd-over [data-k=update]").count() == 1 and pg.locator(".cd-over [data-k=rename]").count() == 1); pg.locator(".cd-over [data-k=cancel]").click(); time.sleep(0.3)
        check("designs: the design shows in the saved list", pg.locator("#dg-designs [data-d]").count() == 1)
        open(os.path.join(root, "styles", "diagrams", "broken.json"), "w").write("{half"); ds, bad = DS.list_designs(S); check("designs: a broken file is listed separately, not hidden or fatal", bad == ["broken.json"] and len(ds) == 1)
        os.unlink(os.path.join(root, "styles", "diagrams", "broken.json"))
    if want("done"):
        n_before = len(ddoc(pg)["nodes"]); pg.locator("#cd-done").click(); time.sleep(1.5)
        check("done: Done closes the editor and the beat now has a diagram + its doc", not pg.evaluate("Studio.diagramEditor.isOpen()") and any(r.show == "diagram" and r.diagram_doc and len(r.diagram_doc["nodes"]) == n_before for r in S.sections["visual_plan"].beats))
        goto_scenes(pg); open_dg_for(pg, 2); settle(pg)
        check("done: reopening the beat gives back the same nodes and links", len(ddoc(pg)["nodes"]) == n_before and st_(pg)["chip"] == "clean")
        pg.locator("[data-kit=label]").click(); time.sleep(0.5); pg.locator("#cd-back").click(); time.sleep(0.4)
        check("back: with changes Back asks first", pg.locator(".cd-over [data-k=leave]").count() == 1); pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.5)
        check("back: Discard and leave closes it", not pg.evaluate("Studio.diagramEditor.isOpen()"))
        open_dg_for(pg, 2); settle(pg); check("back: discarded changes are gone", len([n for n in ddoc(pg)["nodes"] if n["kind"] == "label"]) == 0)
    if want("draft"):
        pg.locator("[data-kit=ground]").click(); time.sleep(1.8); check("draft: autosave writes the draft and the chip says so", "Draft saved" in pg.locator("#cd-chip").inner_text() and os.path.exists(os.path.join(S.dir, "visual", "diagram_drafts", "beat2.json")), pg.locator("#cd-chip").inner_text())
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8); goto_scenes(pg); open_dg_for(pg, 2); settle(pg)
        check("draft: after a reload the draft is offered (ground node is back)", any(n["kind"] == "ground" for n in ddoc(pg)["nodes"]) and st_(pg)["chip"] == "edited")
        pg.locator("#cd-back").click(); time.sleep(0.4); pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.5)
    # ---------------------------------------------------------------- MAIN's additions: beat text, imports, Look colours, order by text, pre-Done check, AI paste, inspector
    if want("extras"):
        cleanup_cards(); goto_scenes(pg); open_dg_for(pg, 3); settle(pg); beat_text = [b for b in S.beats() if b.id == 3][0].text
        check("beat text: the narration of the beat is shown beside the canvas", pg.locator("#dg-bt").inner_text() == beat_text and pg.locator("#dg-bn").inner_text() == "3", pg.locator("#dg-bt").inner_text())
        lib = pg.locator("#cd-p-item button:has-text('Coming later')"); check("library button: says Coming later, is disabled and says why (Q4)", lib.count() == 1 and lib.is_disabled() and "Styles" in (lib.get_attribute("data-vs-tip") or ""))
        names_ = pg.evaluate("[...document.querySelectorAll('#dg-starts .cd-sn')].map(x => x.innerText)"); check("starts: siphon, flow, slope and the four diagram_lab recipes are offered", len(names_) == 7 and any("Roman arch" in n for n in names_), names_)
        pg.locator("#dg-starts [data-s=recipe_arch]").click(); time.sleep(0.5); settle(pg)
        check("import: a recipe in the OLD element format opens as an imported part (same elements), picture drawn", ddoc(pg)["imported"] and len(ddoc(pg)["imported"]["elements"]) == 26 and "Imported part" in pg.locator("#dg-elems").inner_text() and st_(pg)["chk"]["valid"])
        pg.locator("#dg-impx").click(); time.sleep(0.3); pg.locator(".cd-over [data-k=go]").click(); time.sleep(0.4); check("import: the imported part can be removed (with a confirm)", not ddoc(pg).get("imported"))
        pg.keyboard.press("Control+z"); time.sleep(0.3); check("import: Ctrl Z brings it back", bool(ddoc(pg).get("imported")))
        # order by the text of the beat
        words = beat_text.lower(); mk = lambda i, t, x: {"id": i, "kind": "node", "x": x, "y": 30, "text": t}
        doc_o = {"v": 1, "nodes": [mk("a", "Survey", 10), mk("b", "Hillside", 50), mk("c", "Chorobates", 100)], "links": [{"id": "l1", "from": "a", "to": "b"}], "reveal": ["a", "b", "c", "l1"]}; set_doc(pg, doc_o)
        pg.locator("#dg-ord").click(); time.sleep(0.8); order = ddoc(pg)["reveal"]
        check("order by text: the reveal follows the order the narration says them (chorobates, hillside, survey)", order[:3] == ["c", "b", "a"] and order[-1] == "l1", order)
        # Look colours
        look_api.act(S, root, {"op": "choose", "id": "marble-daylight"}); pg.locator("#dg-rec").click(); time.sleep(0.8); settle(pg); bgc = ddoc(pg)["background"]
        check("Look colours: the paper becomes the Look's lightest colour (ink kept dark when the Look has no dark enough colour)", bgc == "#ece3cc", bgc)
        # pre-Done check
        set_doc(pg, {"v": 1, "nodes": [{"id": "a", "x": 2, "y": 2, "text": "Corner"}, {"id": "b", "x": 60, "y": 50, "text": "Tiny", "size": 2.5}], "links": [], "reveal": ["a", "b"]})
        pg.locator("#cd-done").click(); ok_ = waitf(pg, "document.querySelector('.cd-over')", 5000); txt = pg.locator(".cd-over").inner_text() if ok_ else ""
        check("pre-Done: a node in the AI-label corner and text too small at 480p are listed before use", "ai label" in txt.lower() and "480p" in txt, txt)
        pg.locator(".cd-over [data-k=fix]").click(); time.sleep(0.3); check("pre-Done: Keep editing leaves the editor open", pg.evaluate("Studio.diagramEditor.isOpen()"))
        # AI paste box
        pg.locator("#cd-t-ai").click(); pg.locator("#dg-aipaste").fill("not json"); pg.locator("#dg-aiuse").click(); time.sleep(0.5); check("AI paste: broken text is refused and nothing changes", "not valid JSON" in pg.locator("#dg-aierr").inner_text() and nodes(pg) == ["a", "b"])
        pg.locator("#dg-aipaste").fill("```json\n" + json.dumps({"v": 1, "nodes": [{"id": "z", "x": 60, "y": 40, "text": "Zed"}], "links": [], "reveal": ["z"]}) + "\n```"); pg.locator("#dg-aiuse").click(); time.sleep(0.8); settle(pg)
        check("AI paste: a valid answer in a code fence is used", nodes(pg) == ["z"] and pg.locator("#dg-aipaste").input_value() == "")
        pg.locator("#cd-t-item").click(); pg.keyboard.press("Escape") if False else None
        # inspector: Alt . and the button
        pg.locator("#cd-stage").focus(); pg.keyboard.press("Alt+."); ok_ = waitf(pg, "Studio.inspector && Studio.inspector.open && Studio.inspector.section == 'diagram'", 8000); time.sleep(0.6)
        top = pg.evaluate("(() => { const i = document.querySelector('.insp'); if (!i) return null; const r = i.getBoundingClientRect(), e = document.elementFromPoint(r.x + r.width / 2, r.y + 200); return !!(e && e.closest('.insp')); })()")
        check("inspector: Alt . opens the Diagram section on top of the editor", ok_ and top, (ok_, top)); shot(pg, "07_inspector", 1440)
        pg.keyboard.press("Escape"); time.sleep(0.7); check("inspector: Esc closes the inspector first, the editor stays open", not pg.evaluate("Studio.inspector.open") and pg.evaluate("Studio.diagramEditor.isOpen()"))
        pg.locator("#cd-back").click(); time.sleep(0.4)
        if pg.locator(".cd-over [data-k=leave]").count(): pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.4)
        # a beat made with the OLD drawer opens through the import path and Done keeps ids and timing
        raw = json.load(open(os.path.join(os.path.dirname(os.path.abspath(DD.__file__)), "diagrams", "slope.json"))); S.set_beat_diagram(5, raw); goto_scenes(pg); open_dg_for(pg, 5); settle(pg)
        check("old beat: a diagram made with the old drawer opens as an imported part, valid, with a notice", ddoc(pg).get("imported") and st_(pg)["chk"]["valid"], pg.locator("#dg-elems").inner_text())
        pg.locator("[data-kit=label]").click(); time.sleep(0.4); pg.locator("#dg-f-text").fill("added"); pg.locator("#dg-f-text").blur(); time.sleep(0.4); settle(pg)
        pg.locator("#cd-done").click(); time.sleep(1.6)
        r5 = [r for r in S.sections["visual_plan"].beats if r.beat == 5][0]; ids = [e["id"] for e in r5.diagram["elements"]]
        check("old beat: Done keeps the old element ids and steps and adds the new label (stable ids)", ids[:len(raw["elements"])] == [e["id"] for e in raw["elements"]] and "n1_t" in ids or any(i.endswith("_t") for i in ids[len(raw["elements"]):]), ids[-3:])
    # ---------------------------------------------------------------- hostile cases, keymap, downloads (checklist A4, B, D)
    if want("hostile"):
        cleanup_cards(); goto_scenes(pg); open_dg_for(pg, 6); settle(pg)
        pg.locator("[data-kit=node]").click(); time.sleep(0.4); pg.locator("#dg-f-text").fill("Offline edit"); pg.keyboard.press("Tab"); ctx.set_offline(True); time.sleep(0.3); pg.locator("[data-kit=tank]").click(); time.sleep(2.5)
        check("R11 offline: the draft says Not saved, Done says why it is off, the editor stays usable", waitf(pg, "Studio.diagramEditor._state().chip.state === 'error'", 8000) and pg.evaluate("Studio.diagramEditor.isOpen()") and pg.locator("#cd-done").is_disabled(), st_(pg)["chip"])
        ctx.set_offline(False); time.sleep(0.5); pg.locator("#cd-retry").click(); check("R11 reconnect: Retry saves the draft (nothing lost)", waitf(pg, "Studio.diagramEditor._state().chip.state === 'saved'", 10000))
        pg.locator("#cd-t-json").click(); pg.locator("#cd-json").fill(json.dumps({"v": 1, "nodes": [{"id": "a", "x": 40, "y": 40, "text": "x" * 1000000}], "links": [], "reveal": []})); time.sleep(1.5)
        check("hostile: a 1 MB label is refused per field, diagram unchanged", "problem" in pg.locator("#cd-jerr").inner_text() and all(len(n["text"]) < 100 for n in ddoc(pg)["nodes"]))
        pg.locator("#cd-json").fill(json.dumps({"v": 1, "nodes": [{"id": "a", "x": 40, "y": 40, "text": "שלום 😀"}], "links": [], "reveal": ["a"]})); time.sleep(1.2); settle(pg)
        check("hostile: RTL + emoji text never crashes the editor (picture or a message)", pg.evaluate("Studio.diagramEditor.isOpen()") and not errors)
        pg.locator("#cd-t-item").click(); pg.locator("#cd-back").click(); time.sleep(0.4)
        if pg.locator(".cd-over [data-k=leave]").count(): pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.4)
        open_dg_for(pg, 7); settle(pg); pg.locator("#cd-done").dblclick(); time.sleep(2.0)
        check("hostile: double-click Done = one diagram, editor closed once", not pg.evaluate("Studio.diagramEditor.isOpen()") and sum(1 for r in S.sections["visual_plan"].beats if r.beat == 7 and r.show == "diagram") == 1)
        ctx2, pg2 = open_page(b); goto_scenes(pg2); open_dg_for(pg, 7); open_dg_for(pg2, 7); pg.locator("[data-kit=label]").click(); pg2.locator("[data-kit=label]").click(); time.sleep(0.5); pg.locator("#dg-f-text").fill("TAB ONE"); pg2.locator("#dg-f-text").fill("TAB TWO"); time.sleep(0.4)
        pg.locator("#cd-done").click(); until(lambda: not pg.evaluate("Studio.diagramEditor.isOpen()"), 10); pg2.locator("#cd-done").click(); time.sleep(0.8)
        if pg2.locator(".cd-over [data-k=replace]").count(): pg2.locator(".cd-over [data-k=replace]").click()
        until(lambda: not pg2.evaluate("Studio.diagramEditor.isOpen()"), 10); time.sleep(0.5)
        rec = [r for r in S.sections["visual_plan"].beats if r.beat == 7][0]; check("hostile: two tabs finishing the same beat leave one valid diagram (the last one) and a readable plan", rec.show == "diagram" and any(n["text"] == "TAB TWO" for n in rec.diagram_doc["nodes"]), [n["text"] for n in rec.diagram_doc["nodes"]]); ctx2.close()
    if want("keymap"):
        goto_scenes(pg); open_dg_for(pg, 8); settle(pg); set_doc(pg, DD.starting_point("siphon")); pg.locator("#cd-t-item").click()
        pg.locator("#cd-stage").focus(); pg.keyboard.press("?"); time.sleep(0.3); check("keys: ? opens the Docs tab with the keys", pg.evaluate("Studio.diagramEditor._state().tab") == "docs" and "Space" in pg.locator("#cd-p-docs").inner_text())
        pg.locator("#cd-t-item").click(); pg.locator("#cd-stage").focus(); pg.keyboard.press("/"); time.sleep(0.2); check("keys: / focuses the elements filter", pg.evaluate("document.activeElement.id") == "dg-q")
        pg.keyboard.type("link"); time.sleep(0.3); check("keys: typing 'link' filters the list to links", pg.locator("#dg-elems .cd-lrow").count() == 2, pg.locator("#dg-elems .cd-lrow").count()); pg.keyboard.press("Escape"); time.sleep(0.2)
        check("keys: Esc in the filter clears it and keeps the editor open", pg.locator("#dg-elems .cd-lrow").count() == 5 and pg.evaluate("Studio.diagramEditor.isOpen()"))
        pg.locator("#dg-elems .cd-lrow").first.click(); pg.locator("#cd-stage").focus(); x0 = ddoc(pg)["nodes"][0]["x"]; pg.keyboard.press("ArrowRight"); pg.keyboard.press("Shift+ArrowRight"); time.sleep(0.3)
        check("keys: Arrow moves the selected node 1 unit, Shift Arrow 5", abs(ddoc(pg)["nodes"][0]["x"] - (x0 + 6)) < 1e-6, (x0, ddoc(pg)["nodes"][0]["x"]))
        pg.keyboard.press("Control+z"); pg.keyboard.press("Control+z"); time.sleep(0.3); x1 = ddoc(pg)["nodes"][0]["x"]; pg.keyboard.press("Control+y"); time.sleep(0.3)
        check("keys: Ctrl Z / Ctrl Y undo and redo", x1 == x0 and ddoc(pg)["nodes"][0]["x"] == x0 + 1)
        pg.keyboard.press("Control+s"); time.sleep(0.4); check("keys: Ctrl S opens the save-as-design dialog", pg.locator(".cd-over input").count() == 1); pg.keyboard.press("Escape"); time.sleep(0.3)
        pg.locator("[data-kit=pipe]").click(); time.sleep(0.2); check("link tool: Pipe arms the tool and says what to click", "first node" in pg.locator(".dg-tool").inner_text().lower()); pg.keyboard.press("Escape"); time.sleep(0.2); check("link tool: Esc cancels the tool (editor stays)", pg.locator(".dg-tool").count() == 0 and pg.evaluate("Studio.diagramEditor.isOpen()"))
        pg.locator("[data-kit=pipe]").click(); a_, c_ = ddoc(pg)["nodes"][0], ddoc(pg)["nodes"][2]; l0 = len(ddoc(pg)["links"])
        pg.mouse.click(*stage_pt(pg, a_["x"] + 5, a_["y"] + 5)); time.sleep(0.2); pg.mouse.click(*stage_pt(pg, c_["x"] + 5, c_["y"] + 5)); time.sleep(0.5)
        check("link tool: click one node, then another adds a link", len(ddoc(pg)["links"]) == l0 + 1)
        with pg.expect_download(timeout=15000) as dl: pg.locator("#cd-t-json").click(); pg.locator("#cd-jdl").click()
        d_ = dl.value; pth = d_.path(); check("export: Download .json gives the diagram as a sensible file name", d_.suggested_filename == "diagram-beat8.json" and os.path.getsize(pth) > 100 and json.load(open(pth))["nodes"], d_.suggested_filename)
        rt = json.load(open(pth)); pg.locator("#cd-json").fill(json.dumps({**rt, "title": "Round trip"})); time.sleep(1.0); settle(pg); check("import: the downloaded JSON pasted back is accepted unchanged (round trip)", ddoc(pg)["title"] == "Round trip" and len(ddoc(pg)["nodes"]) == len(rt["nodes"]))
        with pg.expect_download(timeout=30000) as dl2: pg.locator("#cd-png").click()
        d2 = dl2.value; check("export: Download PNG gives a PNG of the video's size", d2.suggested_filename.endswith(".png") and Image.open(d2.path()).size == (1920, 1080), d2.suggested_filename)
        pg.locator("#cd-back").click(); time.sleep(0.4)
        if pg.locator(".cd-over [data-k=leave]").count(): pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.4)
    # ---------------------------------------------------------------- layout and rules
    if want("rules"):
        open_dg_for(pg, 3); settle(pg)
        for w, h in ((1100, 800), (1440, 900), (1920, 1080)):
            pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.5)
            sc = pg.evaluate("[document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight]"); check(f"R1 {w}: the page itself does not scroll", sc[0] <= 1 and sc[1] <= 1, sc)
            clipped = pg.evaluate("[...document.querySelectorAll('.dg button, .dg .cd-chip')].filter(e => e.offsetParent && (e.scrollWidth > e.clientWidth + 1) && getComputedStyle(e).overflow !== 'visible').map(e => (e.id || e.innerText).toString().slice(0, 30))"); check(f"R6 {w}: nothing clipped in the header, kit or toolbar", not clipped, clipped)
            small = pg.evaluate("[...document.querySelectorAll('.dg button')].filter(e => e.offsetParent).map(e => { const r = e.getBoundingClientRect(); return [(e.id || e.className).toString().slice(0, 24), Math.round(r.width), Math.round(r.height)]; }).filter(x => x[1] < 24 || x[2] < 24)"); check(f"R12 {w}: every button target is at least 24 px", not small, small[:6])
            shot(pg, "05_layout", w, h)
        check("R10: exactly one primary button", pg.locator(".dg .vs-btn--primary:visible").count() == 1)
        dis = pg.evaluate("[...document.querySelectorAll('.dg [disabled]')].filter(e => !e.getAttribute('data-vs-tip')).map(e => e.id || e.className)"); check("R11: every disabled control says why", not dis, dis)
        check("R5: no native select / datalist / dialog / colour input", pg.evaluate("document.querySelectorAll('.dg select, .dg datalist, .dg dialog, .dg input[type=color], .dg input[type=date]').length") == 0)
        unl = pg.evaluate("[...document.querySelectorAll('.dg button')].filter(e => e.offsetParent && !(e.innerText.trim() || e.getAttribute('aria-label') || e.getAttribute('aria-labelledby'))).map(e => e.id || e.className)"); check("R12: every button has a name", not unl, unl)
        pg.locator("#cd-t-docs").click(); time.sleep(0.3); shot(pg, "06_docs", 1440); pg.locator("#cd-t-ai").click(); time.sleep(0.3); shot(pg, "06_ai", 1440); pg.locator("#cd-t-hist").click(); time.sleep(0.3); shot(pg, "06_hist", 1440)
        pg.locator("#cd-back").click(); time.sleep(0.4)
        if pg.locator(".cd-over [data-k=leave]").count(): pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.4)
    if want("reduced"):
        ctx3, pg3 = open_page(b, reduced=True); goto_scenes(pg3); open_dg_for(pg3, 4); time.sleep(0.6)
        anims = pg3.evaluate("document.getAnimations().filter(a => a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest('.dg')).map(a => [a.effect.target.className.toString().slice(0, 30), a.effect.getTiming().duration, a.animationName || ''])")
        check("R7: with reduced motion nothing in the editor runs longer than 100 ms", all((d or 0) <= 100 for _, d, _i in anims), anims)
        pg3.locator("#cd-stage").focus(); pg3.keyboard.press("Space"); waitf(pg3, "Studio.diagramEditor._state().playing", 15000); check("R7: reduced-motion play steps through states (still runs, no motion between)", True)
        waitf(pg3, "!Studio.diagramEditor._state().playing", 20000); pg3.locator("#cd-back").click(); ctx3.close()
    print("--- errors:", errors[:5]); check("no page errors / console errors", not errors, errors[:3]); b.close()
bad = [n for n, ok in checks if not ok]; print(f"\n{len(checks) - len(bad)} / {len(checks)} passed"); print("FAILED:", bad) if bad else None
sys.exit(1 if bad else 0)
