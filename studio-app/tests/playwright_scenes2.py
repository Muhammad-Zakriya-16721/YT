"""Scenes step PART 2 in the real app (v3-08b), Gradio + Chromium, fake engine: fix-first (1100 px fit, refusal wording, orphan cleanup), prompt copy (clipboard only, hidden preamble, tools, stale, numbered bulk),
own prompt, Upload many (preview, confirm, never overwrites, hostile), card + diagram drawers, Inspector / palette / keys, R1/R6/R7/R9/R10/R12/R18/R20 at 1100/1440/1920, screenshots.
Run: <venv>/bin/python tests/playwright_scenes2.py [OUTDIR] [only-substring]   (fixed port 7931; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import app as A, voices, audio, script_api, voice_api, store, looks as L, look_api, scenes_api, steps as T, library as LIB, media_api as MA
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("SCENES2_PORT", 7931))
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
    try: pg.wait_for_function("(() => { try { return !!(" + js + "); } catch (e) { return false; } })()", timeout=t); return True      # a page that is mid-navigation has no Studio yet: not an error
    except Exception: return False
def shot(pg, name, w=None, h=None):
    if w: pg.set_viewport_size({"width": w, "height": h or (1080 if w >= 1920 else 900)}); time.sleep(0.7)
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w or pg.viewport_size['width']}.png"))
def open_page(b, w=1440, h=900, reduced=False, init=None, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    if init: ctx.add_init_script(init)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)[:300] + " :: " + str(getattr(e, "stack", ""))[:400])); pg.on("console", lambda m: errors.append("console: " + m.text[:200]) if m.type == "error" else None)
    pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8); return ctx, pg
def goto(pg, first=True):
    pg.context.add_init_script('window.__noCardEditor = 1; window.__noDiagramEditor = 1')   # session 10: Make a card opens the full Card editor (own suite playwright_card); this suite tests the small drawer fallback
    if pg.evaluate("typeof Studio") == 'undefined' or not pg.evaluate("!!(window.Studio && Studio.state && Studio.state())"):
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=30000); time.sleep(1)
    pg.evaluate('window.__noCardEditor = 1; window.__noDiagramEditor = 1'); pg.evaluate("Studio.go('video','scenes',{force:true})")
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
def ui_counts(pg): return pg.evaluate("Studio.state().steps.steps.find(s => s.key==='scenes').count")
def toast_text(pg): return pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.textContent).join(' | ')")

def clip(pg): return pg.evaluate("navigator.clipboard.readText()")
HID = L.build(L.snapshot(S)["look"], "image", PARAS[0], "16:9", S.shared, 1)["hidden"].strip().splitlines()[0][:40]
HIDV = L.build(L.snapshot(S)["look"], "video", PARAS[0], "16:9", S.shared, 1)["hidden"].strip().splitlines()[0][:40]
assert HID and HIDV
def txt(pg, sel): return pg.locator(sel).inner_text()
def ids(): return [b.id for b in S.beats()]
def prefs(): return json.load(open(os.path.join(S.dir, "scenes_ui.json"))) if os.path.exists(os.path.join(S.dir, "scenes_ui.json")) else {}
def set_look_field(v): L.set_working(S, dict(L.snapshot(S)["look"], lighting=v))
def poll_to(pg, js, t=12000): return waitf(pg, js, t)
def rows_of(pg): return pg.evaluate("[...document.querySelectorAll('.scn-many tbody tr')].map(r => [...r.children].map(c => c.textContent.trim()))")

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = open_page(b, permissions=["clipboard-read", "clipboard-write"])
    reset_media(); goto(pg)
    # ================================================================ fix-first
    if want("fix"):
        reset_media(); S.attach_media(ids()[0], img("fx.png", 1280, 720), origin="other", ai_class="none", licence_note="Public domain, my own scan"); goto(pg); sync(pg)
        for w in (1100, 1440, 1920):
            pg.set_viewport_size({"width": w, "height": 900 if w < 1920 else 1080}); time.sleep(0.8)
            m = pg.evaluate("""() => { const f = e => !e || (e.scrollWidth <= e.clientWidth + 1 && e.scrollHeight <= e.clientHeight + 1); const nx = document.querySelector('#scn-next'), sp = nx.querySelector('span'), val = document.querySelector('#scn-or .vs-select__val'), bt = document.querySelector('#scn-or .vs-select__btn');
              return {next: f(nx) && f(sp), nextTxt: sp.textContent, val: f(val) && f(bt), valTxt: val && val.textContent, nw: nx.getBoundingClientRect().width}; }""")
            check(f"fix 1 @{w}: 'Next beat that needs media' is not cut off and the Source select shows its whole value ('Other source')", m["next"] and m["val"] and m["valTxt"] == "Other source", m)
        shot(pg, "20_fit", 1100); pg.set_viewport_size({"width": 1440, "height": 900})
        check("fix 1: the long source names are still the option texts in the list (only the button is short)", pg.evaluate("[...document.querySelectorAll('#scn-or .vs-list [role=option]')].some(o => /licence note needed/.test(o.textContent))"))
        # fix 2: a refused file says Not added; a real write failure keeps Not saved (checked in playwright_scenes 'save')
        reset_media(); goto(pg); bad = os.path.join(TMP, "notimage2.png"); open(bad, "w").write("this is not a picture " * 50)
        pg.set_input_files("#scn-file", bad); ok = waitf(pg, "document.querySelector('.scn-drop.is-err')", 20000); time.sleep(0.5); chip = pg.evaluate("document.getElementById('chip-t').textContent")
        check("fix 2: a refused file shows 'Not added: <reason>' in the save chip (not 'Not saved')", ok and chip.startswith("Not added") and "Not saved" not in chip and len(chip) > 12, chip)
        pg.locator("[data-a=dismiss-up]").click(); time.sleep(0.3)
        # fix 3: orphans. (a) replaced media whose Undo toast never ended is swept after the grace period; (b) an unrecorded orphan is listed and deleted only after a question
        reset_media(); goto(pg); pg.set_input_files("#scn-file", img("o1.png", 800, 450)); waitf(pg, "Studio.scenesStep._state().beats[0].media", 15000); time.sleep(0.8)
        old = beats()[0]["media_id"]; pg.set_input_files("#scn-file", img("o2.png", 900, 500)); waitf(pg, "!!document.querySelector('.scn-over')", 15000); pg.locator(".scn-over [data-k=replace]").click(); until(lambda: beats()[0]["media_id"] != old)
        pend = prefs().get("pending", {})
        check("fix 3a: the replaced file is kept for Undo and recorded as pending (so a closed tab cannot orphan it)", S.media().get(old) is not None and old in pend, pend)
        pg.goto("about:blank"); time.sleep(0.5)                                        # the tab is closed before its Undo toast ended: the page's own purge never comes
        scenes_api.act(S, root, {"op": "state"}); check("fix 3a: inside the grace period the file is still there (Undo from another tab could still use it)", S.media().get(old) is not None)
        pend[old] = time.time() - 300; d = prefs(); d["pending"] = pend; store.atomic_write_json(os.path.join(S.dir, "scenes_ui.json"), d)
        scenes_api.act(S, root, {"op": "state"}); check("fix 3a: after the grace period the next state read deletes the file nothing shows any more (no orphan)", S.media().get(old) is None and old not in prefs().get("pending", {}))
        pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=30000); time.sleep(1); goto(pg)
        orph = S.import_media(img("orph2.png", 700, 400)); ok = waitf(pg, "(Studio.scenesStep._state().unused || []).length === 1", 15000); time.sleep(0.5)
        check("fix 3b: an unused file nobody recorded is LISTED in the left column ('1 unused file') with a Review button, and still exists", ok and "1 unused file" in txt(pg, "#scn-unusedw") and pg.locator("#scn-unusedw .vs-btn").bounding_box()["y"] < pg.locator("#scn-unusedw span").bounding_box()["y"] + 20 and S.media().get(orph["id"]) is not None)
        shot(pg, "21_unused", 1440)
        pg.locator("[data-a=unused]").click(); pg.wait_for_selector(".scn-over", timeout=5000); check("fix 3b: Review asks before deleting (Keep is focused, deletion says it cannot be undone)", "cannot be undone" in txt(pg, ".scn-over") and pg.evaluate("document.activeElement.dataset.k") == "keep")
        pg.keyboard.press("Escape"); time.sleep(0.4); check("fix 3b: Escape keeps the file", S.media().get(orph["id"]) is not None)
        pg.locator("[data-a=unused]").click(); pg.wait_for_selector(".scn-over"); pg.locator(".scn-over [data-k=delete]").click(); ok = until(lambda: S.media().get(orph["id"]) is None, 10); time.sleep(1)
        check("fix 3b: Delete removes it and the note disappears", ok and pg.locator("[data-a=unused]").count() == 0)
    # ================================================================ prompts
    if want("copy"):
        reset_media(); L.choose(S, "marble-daylight") if not L.snapshot(S) else None; set_look_field("soft"); goto(pg); sync(pg)
        pg.locator("#scn-copy").click(); ok = waitf(pg, "document.querySelector('.vs-toast') && /Prompt copied/.test(document.querySelector('.vs-toast').textContent)", 8000); c = clip(pg)
        lk = L.build(L.snapshot(S)["look"], "image", PARAS[0], "16:9", S.shared, 1)
        check("copy: Copy prompt puts exactly the built prompt (hidden preamble + look + beat text) on the clipboard and says so", ok and c == lk["clipboard"] and HID in c and PARAS[0][:30] in c, c[:120])
        tr = pg.evaluate("(() => { const t = document.querySelector('.vs-toasts').getBoundingClientRect(), s = document.getElementById('scn-side').getBoundingClientRect(); return [t.right, s.left]; })()")
        check("v3-24 S13: the 'Prompt copied' toast sits left of the prompt / source panel", tr[0] <= tr[1] + 1, str(tr))
        check("v3-24 S12/L2: Copy prompt shows 'Copied' on the pressed button in a readable colour (label vs background contrast >= 3)", pg.evaluate("""(() => { const b = document.getElementById('scn-copy'); const s = b.querySelector('span'); const lum = c => { const m = c.match(/[\\d.]+/g).map(Number).slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * m[0] + .7152 * m[1] + .0722 * m[2]; }; const a = lum(getComputedStyle(s).color), g = lum(getComputedStyle(b).backgroundColor); return b.classList.contains('is-done') ? (Math.max(a, g) + .05) / (Math.min(a, g) + .05) >= 3 : true; })()"""))
        dom = pg.evaluate("document.querySelector('#scn').innerText + document.querySelector('#scn').innerHTML + document.body.innerText")
        check("acceptance 2 / R13: the hidden preamble is on the clipboard but NOT anywhere in the page DOM or text", HID not in dom and "[look]" in dom and "[beat 1]" in dom)
        check("copy: the copy is remembered (look.json copies has scene:1:image)", "scene:1:image" in L.read_video(S.dir)["data"]["copies"])
        pg.locator("#scn-r2").click(); time.sleep(0.3); pg.locator("#scn-r2").focus(); pg.keyboard.press("c"); time.sleep(1.0)
        check("keys: C copies the prompt of the focused beat (beat 2)", PARAS[1][:30] in clip(pg) and HID in clip(pg))
        shot(pg, "22_prompt", 1440)
        pg.locator("[data-value=video]").click(); ok = waitf(pg, "Studio.scenesStep._state().tool === 'video'", 8000); time.sleep(0.8); pg.locator("#scn-copy").click(); time.sleep(1.0); cv = clip(pg)
        lv = L.build(L.snapshot(S)["look"], "video", PARAS[1], "16:9", S.shared, 2)
        check("tools: Video AI copies exactly the video prompt (its own hidden instructions, not the image ones) and the tab is remembered", ok and cv == lv["clipboard"] and HIDV in cv and HID not in cv and prefs().get("tool") == "video" and "scene:2:video" in L.read_video(S.dir)["data"]["copies"], cv[:80])
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=20000); time.sleep(1); goto(pg, first=False)
        check("tools: after a reload the Video AI tab is still selected", pg.evaluate("Studio.scenesStep._state().tool") == "video" and pg.locator("#scn-tabs [data-value=video][aria-checked=true]").count() == 1)
        pg.locator("[data-value=image]").click(); time.sleep(1.0)
        # stale: copied beats 1 + 2 (image) -> look changes -> chip on those rows only, bulk "Copy again" copies exactly them
        pg.locator("#scn-r1").click(); time.sleep(0.3); pg.locator("#scn-copy").click(); time.sleep(0.8); pg.locator("#scn-r2").click(); time.sleep(0.3); pg.locator("#scn-copy").click(); time.sleep(0.8)
        check("stale: nothing is out of date right after copying", pg.locator(".scn-sc").count() == 0 and pg.locator("#scn-bagain").count() == 0)
        set_look_field("dramatic"); ok = waitf(pg, "Studio.scenesStep._state().look.stale_beats.length === 2", 15000); time.sleep(0.8)
        check("stale: the rows of beats 1 and 2 get the out-of-date chip, beat 3 does not", ok and pg.locator("#scn-r1 .scn-sc").count() == 1 and pg.locator("#scn-r2 .scn-sc").count() == 1 and pg.locator("#scn-r3 .scn-sc").count() == 0)
        check("stale: the focused beat's panel says so and the bulk row offers 'Copy again: 2 out of date'", "look changed" in txt(pg, "#scn-side") and "2 out of date" in txt(pg, "#scn-bagain")); shot(pg, "23_stale", 1440)
        g3 = pg.evaluate("[...document.querySelectorAll('#scn-bulk .scn-bgrid .vs-btn')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.height)]; })")
        check("v3-24 S7: with 'Copy again' there are three buttons in the 2-column All beats grid, none taller than two lines, none outside the column", len(g3) == 3 and all(x[2] <= 44 for x in g3) and len({x[0] for x in g3}) == 2, str(g3))
        pg.locator("#scn-bagain").click(); time.sleep(1.2); c = clip(pg)
        check("stale: Copy again copies exactly beats 1 and 2, numbered, then every chip is gone", c.startswith("Make one image") and "1. Beat 1" in c and "2. Beat 2" in c and "3. Beat" not in c and pg.locator(".scn-sc").count() == 0 and pg.locator("#scn-bagain").count() == 0)
        set_look_field("soft")
        # bulk copy of the missing beats
        reset_media(); set_ready(2); goto(pg); sync(pg)
        check("bulk: the button names the count (6 missing)", "6 missing" in txt(pg, "#scn-bcopy"))
        pg.locator("#scn-bcopy").click(); time.sleep(1.2); c = clip(pg); lines = [l for l in c.splitlines() if l[:3] in ("1. ", "2. ", "3. ", "4. ", "5. ", "6. ")]
        check("bulk: ONE clipboard text, numbered, in beat order (1. Beat 3 ... 6. Beat 8), hidden preamble inside, header first", c.startswith("Make one image for each numbered prompt") and lines == [f"{k}. Beat {k + 2}" for k in range(1, 7)] and c.count(HID) == 6, lines)
        # own prompt
        goto(pg); pg.locator("#scn-r3").click(); time.sleep(0.3)
        pg.locator("#scn-ovt").fill("too short"); pg.locator("#scn-ovr").click(); time.sleep(0.6)
        check("override: a too-short text shows the reason under the box (role=alert) and saves nothing", "too short" in txt(pg, "#scn-ove") and pg.locator("#scn-ove").is_visible() and not prefs().get("overrides"))
        mine = "A weathered Roman aqueduct arch at dawn, soft mist, painted in oils, 16:9."
        pg.locator("#scn-ovt").fill(mine); pg.locator("#scn-ovr").click(); time.sleep(1.0)
        check("override: accepted -> the box shows 'Your own prompt' with the text, the button says so", pg.locator(".scn-ovbox").count() == 1 and mine in txt(pg, "#scn-prb") and "Copy your prompt" in txt(pg, "#scn-copy"))
        pg.locator("#scn-copy").click(); time.sleep(1.0); check("override: Copy copies exactly the user's text, nothing hidden added", clip(pg) == mine)
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=20000); time.sleep(1); goto(pg, first=False); pg.locator("#scn-r3").click(); time.sleep(0.8)
        check("override: it is still there after a reload (saved with the video)", pg.locator(".scn-ovbox").count() == 1); shot(pg, "24_override", 1440)
        pg.locator("#scn-ovc").click(); time.sleep(1.0); check("override: 'Back to the built prompt' restores [look]/[beat]", pg.locator(".scn-ovbox").count() == 0 and "[beat 3]" in txt(pg, "#scn-prb"))
        # no look chosen (deleted look)
        keep = L.snapshot(S); L.txn(S, lambda d: d.__setitem__("chosen", None)); ok = waitf(pg, "!Studio.scenesStep._state().look.chosen", 15000); time.sleep(0.8)
        check("deleted look: Copy prompt and the bulk copy are disabled with the reason, the box says to choose a look", ok and pg.locator("#scn-copy").is_disabled() and "look" in (pg.locator("#scn-copy").get_attribute("data-vs-tip") or "").lower() and pg.locator("#scn-bcopy").is_disabled() and "Choose a look" in txt(pg, "#scn-prb"))
        check("v3-24 S7: the disabled bulk copy says why in a visible line under the row (not only in a tooltip)", "choose a look" in txt(pg, "#scn-bwhy").lower(), txt(pg, "#scn-bwhy"))
        pg.keyboard.press("c"); time.sleep(0.5); check("deleted look: key C explains instead of doing nothing", "Choose a look first" in toast_text(pg))
        look_api.act(S, root, {"op": "choose", "id": "marble-daylight"}); waitf(pg, "Studio.scenesStep._state().look.chosen", 15000)
    # ================================================================ upload many
    if want("many"):
        reset_media(); goto(pg); sync(pg)
        P = lambda n, w=640, h=360: img(n, w, h)
        f3, fa, fb, f1 = P("03_arches.png"), P("x_a.png", 700, 400), P("x_b.png", 720, 400), P("01_first.png", 800, 450); broken = os.path.join(TMP, "broken.png"); open(broken, "w").write("not a picture " * 30)
        n0 = len(S.media().items())
        with pg.expect_file_chooser() as fc: pg.locator("#scn-bmany").click()
        check("many: 'Upload many' opens a chooser that accepts several files", fc.value.is_multiple()); fc.value.set_files([f3, fa, fb, f1, broken])
        ok = waitf(pg, "!!document.querySelector('.scn-many')", 20000); time.sleep(0.6); rows = rows_of(pg)
        by = {r[0]: r for r in rows}; shot(pg, "25_many_preview", 1440)
        check("many: preview rows = drop order, number in the name picks the beat (03_ -> 3, 01_ -> 1), the rest fill free beats in order (2, 4)", ok and [r[0] for r in rows] == ["03_arches.png", "x_a.png", "x_b.png", "01_first.png", "broken.png"] and by["03_arches.png"][1] == "Beat 3" and by["01_first.png"][1] == "Beat 1" and by["x_a.png"][1] == "Beat 2" and by["x_b.png"][1] == "Beat 4", rows)
        check("many: the broken file is listed as Skipped with the reason", by["broken.png"][1] == "Skipped" and len(by["broken.png"][2]) > 8, by.get("broken.png"))
        check("many: NOTHING is applied while the preview is open", len(S.media().items()) == n0 and not any(x["media"] for x in beats()))
        pg.keyboard.press("Escape"); time.sleep(0.6); check("many: Escape cancels, still nothing added, an honest message", len(S.media().items()) == n0 and "Nothing was added" in toast_text(pg) and pg.locator(".scn-over").count() == 0)
        pg.locator("#scn-files").set_input_files([f3, fa, fb, f1, broken]); waitf(pg, "!!document.querySelector('.scn-many')", 20000); time.sleep(0.5)
        pg.locator("#scn-mo [data-value=own]").click(); pg.locator("#scn-mp [data-value=none]").click(); time.sleep(0.3); pg.locator(".scn-many [data-k=add]").click()
        ok = until(lambda: len([x for x in beats() if x["media"]]) == 4, 25); time.sleep(1.0); bs = beats()
        check("many: Add puts each file on its beat (1: 01_first, 2: x_a, 3: 03_arches, 4: x_b)", ok and [bs[i]["media"]["orig_name"] for i in range(4)] == ["01_first.png", "x_a.png", "03_arches.png", "x_b.png"], [x["media"] and x["media"]["orig_name"] for x in bs[:4]])
        check("many: source and picture type chosen in the preview are applied (all four READY at once, counter 4 / 8)", all(x["state"] in ("ready", "check") for x in bs[:4]) and until(lambda: ui_counts(pg) == "4/8", 12) and waitf(pg, "[...document.querySelectorAll('.vs-toast')].some(e => /Added 4 files/.test(e.textContent))", 6000))
        pg.locator(".vs-toast button:has-text('Undo')").first.click(); time.sleep(1.5)
        check("many: Undo takes the whole batch back (beats need media again, the files are deleted)", len(S.media().items()) == n0 and not any(x["media"] for x in beats()) and ui_counts(pg) == "0/8")
        # never overwrites
        S.attach_media(ids()[1], P("have2.png"), origin="own", ai_class="none"); pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=20000); time.sleep(1); goto(pg)
        keep_id = beats()[1]["media_id"]; pg.locator("#scn-files").set_input_files([P("02_z.png", 650, 380), P("y.png", 660, 380)]); waitf(pg, "!!document.querySelector('.scn-many')", 20000); time.sleep(0.5); rows = rows_of(pg)
        check("many: a numbered file for a beat that already has media is skipped ('never replaced'); the other goes to the first free beat (1)", rows[0][1] == "Skipped" and "already has" in rows[0][2] and rows[1][1] == "Beat 1", rows)
        pg.locator(".scn-many [data-k=add]").click(); until(lambda: beats()[0]["media"], 20); time.sleep(0.8); check("many: beat 2 keeps its media (same id)", beats()[1]["media_id"] == keep_id)
        # too big: the page refuses before uploading (limit lowered in the page only)
        pg.evaluate("Studio.scenesStep._state().limits.mb = 0.0001"); n1 = len(S.media().items()); pg.locator("#scn-files").set_input_files([P("big1.png", 900, 500)]); waitf(pg, "!!document.querySelector('.scn-many')", 15000); time.sleep(0.4); rows = rows_of(pg)
        check("many: a file over the size limit is listed with the limit as the reason and skipped, Add disabled", rows[0][1] == "Skipped" and "limit" in rows[0][2] and pg.locator(".scn-many [data-k=add]").is_disabled(), rows); pg.keyboard.press("Escape"); time.sleep(0.4); pg.evaluate("Studio.scenesStep._state().limits.mb = 500")
        # drop of several files on the drop zone uses the same flow
        pg.locator("#scn-r5").click(); time.sleep(0.3)
        pg.evaluate("""() => { const dt = new DataTransfer(); dt.items.add(new File([new Uint8Array(40)], '05_a.png', {type: 'image/png'})); dt.items.add(new File([new Uint8Array(40)], '06_b.png', {type: 'image/png'})); document.querySelector('#scn-drop').dispatchEvent(new DragEvent('drop', {dataTransfer: dt, bubbles: true, cancelable: true})); }""")
        ok = waitf(pg, "!!document.querySelector('.scn-many')", 15000); check("many: dropping several files on the drop zone opens the same preview (no longer refused)", ok); pg.keyboard.press("Escape"); time.sleep(0.4)
        # offline: the button is disabled with the reason
    # ================================================================ makers
    if want("make"):
        reset_media(); goto(pg); sync(pg); pg.locator("#scn-r1").click(); time.sleep(0.3)
        check("makers: no bulk-cards placeholder; the Make a GIF button is the real one (session 12); the Prompt builder button is enabled (session 9)", pg.locator("#scn-gif").count() == 1 and pg.locator("#scn-bmake").count() == 0 and pg.locator("#scn-builder").is_enabled())
        pg.locator("#scn-card").click(); pg.wait_for_selector(".scn-drw.scn-drw, .scn-drw", timeout=5000); time.sleep(0.5); shot(pg, "26_card_drawer", 1440)
        check("card drawer: opens as a dialog, focus is in the Title box, Esc/close/Cancel are available", pg.evaluate("document.activeElement.id") == "scn-ct" and pg.locator(".scn-drw[role=dialog][aria-modal=true]").count() == 1)
        pg.locator(".scn-drw [data-k=save]").click(); time.sleep(0.8); check("card drawer: an empty title is refused with the reason inside the drawer; nothing changed", "title" in txt(pg, ".scn-drw .scn-err").lower() and beats()[0]["kind"] != "card")
        pg.locator("#scn-ct").fill("Rome, 312 BC"); pg.locator("#scn-cx").fill("The first aqueduct"); pg.locator(".scn-drw [data-k=save]").click(); ok = until(lambda: beats()[0]["kind"] == "card", 10); time.sleep(1.0)
        check("card drawer: Make the card -> beat 1 shows a card, READY, counter 1 / 8, drawer closed, focus back on the button", ok and beats()[0]["state"] == "ready" and pg.locator(".scn-drw").count() == 0 and ui_counts(pg) == "1/8" and pg.evaluate("document.activeElement.id") in ("scn-card", ""))
        check("card drawer: the centre shows the drawn card and the Cards filter counts it", pg.locator(".scn-drop.is-made").count() == 1 and "Cards1" in txt(pg, "[data-f=cards]").replace(" ", "").replace("\n", ""))
        pg.locator("#scn-card").click(); pg.wait_for_selector(".scn-drw"); check("card drawer: editing shows the saved title and text", pg.locator("#scn-ct").input_value() == "Rome, 312 BC" and pg.locator("#scn-cx").input_value() == "The first aqueduct"); pg.keyboard.press("Escape"); time.sleep(0.5)
        check("card drawer: Escape closes it without changes and returns focus", pg.locator(".scn-drw").count() == 0 and pg.evaluate("document.activeElement.id") == "scn-card")
        pg.locator("#scn-r2").click(); time.sleep(0.3); pg.locator("#scn-diag").click(); pg.wait_for_selector(".scn-drw"); time.sleep(0.4)
        pg.locator("#scn-dx").fill("{not json"); pg.locator(".scn-drw [data-k=save]").click(); time.sleep(0.8); check("diagram drawer: invalid JSON is refused with the reason in the drawer", "JSON" in txt(pg, ".scn-drw .scn-err") and beats()[1]["kind"] != "diagram")
        pg.locator("[data-x=ex]").click(); time.sleep(0.8)
        check("diagram drawer: Insert an example (the box held text, so it asks first) -> replace", pg.locator(".scn-over [data-k=replace]").count() == 1); pg.locator(".scn-over [data-k=replace]").click(); time.sleep(0.8)
        ok = False
        try: ok = json.loads(pg.locator("#scn-dx").input_value()).get("elements") is not None
        except Exception: pass
        check("diagram drawer: the example is valid JSON", ok); shot(pg, "27_diagram_drawer", 1440)
        pg.locator("[data-x=ai]").click(); time.sleep(1.0); ci = clip(pg); check("diagram drawer: 'Copy instructions for an AI' copies the schema instructions", len(ci) > 1000 and "elements" in ci)
        pg.locator(".scn-drw [data-k=save]").click(); ok = until(lambda: beats()[1]["kind"] == "diagram", 15); time.sleep(1.0); check("diagram drawer: Make the diagram -> beat 2 shows a diagram, READY, drawer closed", ok and beats()[1]["state"] == "ready" and pg.locator(".scn-drw").count() == 0)
        # card over media -> asks, undo restores the media
        S.attach_media(ids()[2], img("cm.png", 900, 500), origin="own", ai_class="none"); pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=20000); time.sleep(1); goto(pg, first=False); pg.locator("#scn-r3").click(); time.sleep(0.4)
        mid = beats()[2]["media_id"]; pg.locator("#scn-card").click(); pg.wait_for_selector(".scn-drw"); pg.locator("#scn-ct").fill("Replace me"); pg.locator(".scn-drw [data-k=save]").click(); ok = waitf(pg, "!!document.querySelector('.scn-over [data-k=replace]')", 8000)
        check("card over media: asks 'already has media' first and changes nothing yet", ok and beats()[2]["kind"] == "media" and S.media().get(mid) is not None)
        pg.locator(".scn-over [data-k=replace]").click(); until(lambda: beats()[2]["kind"] == "card", 10); time.sleep(1.0)
        check("card over media: replaced, the old media is kept for Undo, then Undo brings it back", S.media().get(mid) is not None and "Undo" in toast_text(pg)); pg.locator(".vs-toast button:has-text('Undo')").first.click(); time.sleep(1.2)
        check("card over media: Undo restored the media on beat 3", beats()[2]["media_id"] == mid and beats()[2]["kind"] == "media")
    # ================================================================ inspector, palette, keys, docs
    if want("keys"):
        reset_media(); goto(pg); sync(pg); pg.locator("#scn-r3").click(); time.sleep(0.4)
        pg.locator("#scn-bset").click(); ok = waitf(pg, "Studio.inspector.open && Studio.inspector.section === 'beat' && Studio.inspector.ctx && Studio.inspector.ctx.beat === 3", 12000); time.sleep(0.8)
        check("inspector: 'Beat settings' opens the beat section on the focused beat (3)", ok); shot(pg, "28_inspector", 1440); pg.locator("#insp-x").click(); waitf(pg, "!Studio.inspector.open", 8000); time.sleep(0.6)
        pg.locator("#scn-r4").click(); time.sleep(0.4); pg.keyboard.press("Alt+."); ok = waitf(pg, "Studio.inspector.open && Studio.inspector.section === 'beat' && Studio.inspector.ctx && Studio.inspector.ctx.beat === 4", 12000)
        check("inspector: Alt . opens it on the focused beat (4)", ok); pg.locator("#insp-x").click(); waitf(pg, "!Studio.inspector.open", 8000); time.sleep(0.6)
        pg.keyboard.press("Control+k"); time.sleep(0.5); pg.keyboard.type("copy the prompt"); time.sleep(0.5); lst = txt(pg, "#st-pal-list")
        check("palette: 'Copy the prompt of beat N' and the other Scenes commands are listed", "Copy the prompt of beat 4" in lst); pg.keyboard.press("Escape"); time.sleep(0.4)
        pg.keyboard.press("Control+k"); time.sleep(0.5); pg.keyboard.type("go to beat 6"); time.sleep(0.5); pg.keyboard.press("Enter"); time.sleep(0.8)
        check("palette: 'Go to beat 6' moves the page to beat 6", pg.evaluate("Studio.scenesStep._cur()") == 6)
        pg.locator("#scn-r2").click(timeout=4000); waitf(pg, "Studio.scenesStep._cur() === 2 && Studio.conn.state === 'connected'", 6000); time.sleep(0.8); pg.locator("#scn-r2").focus()      # let the redraw after the click finish, or it eats the key
        with pg.expect_file_chooser(timeout=5000) as fc: pg.keyboard.press("u")
        check("keys: U opens the file chooser for the focused beat", fc.value is not None)
        pg.locator("#scn-r2").focus(); pg.keyboard.press("s"); time.sleep(0.4); check("keys: S does nothing now that search is not offered", "Search comes later" not in toast_text(pg))
        pg.keyboard.press("?"); time.sleep(0.5); h = pg.evaluate("document.querySelector('#help-dlg') ? document.querySelector('#help-dlg').innerText : ''")
        check("keys: the ? overlay lists C and U (S is gone with search)", "Copy the prompt of this beat" in h and "Choose a file for this beat" in h and "Search: comes later" not in h); pg.keyboard.press("Escape"); time.sleep(0.4)
        pg.locator("#scn-side [data-vs-info]").first.click(); time.sleep(0.5); rd = pg.evaluate("(() => { const b = [...document.querySelectorAll('#vs-info-pop button')].find(x => /Read docs/.test(x.textContent)); return b ? !b.disabled : null; })()")
        check("docs: the (i) of the prompt panel offers 'Read docs' ENABLED", rd is True, rd); pg.keyboard.press("Escape"); time.sleep(0.3)
        ok = True
        for sel_, did in (("#scn-side .vs-info", None),):
            pass
    # ================================================================ rules at 1100 / 1440 / 1920
    if want("rules"):
        open(os.path.join(TMP, "broken.png"), "w").write("not a picture " * 30)
        reset_media(); set_ready(3); goto(pg); sync(pg); pg.locator("#scn-r4").click(); time.sleep(0.4)
        check("R18: every disabled control has a reason (tooltip or aria-describedby)", pg.evaluate("[...document.querySelectorAll('#scn [disabled], .scn-over [disabled], .scn-drw [disabled]')].every(e => e.getAttribute('data-vs-tip') || e.getAttribute('aria-describedby') || e.closest('[data-vs-tip]'))"))
        check("R12: targets >= 24 px (buttons, rows, chips, links)", pg.evaluate("[...document.querySelectorAll('#scn button:not([disabled]), #scn .scn-row')].filter(e => e.offsetParent).every(e => e.getBoundingClientRect().height >= 24)"))
        check("R10: at most one primary button in the page content when nothing is blocked", pg.locator("#scn .vs-btn--primary:not([disabled])").count() <= 1)
        pg.locator("#scn-r5").click(); time.sleep(0.4); pg.locator("#scn-ovt").fill("x" * 12); pg.locator("#scn-ovr").click(); time.sleep(0.8)
        for w in (1100, 1440, 1920):
            pg.set_viewport_size({"width": w, "height": 900 if w < 1920 else 1080}); time.sleep(0.8)
            m = pg.evaluate("""() => { const c = e => e.getBoundingClientRect(); const mn = document.querySelector('#scn-main'), l = document.querySelector('.scn-rail'), s = document.querySelector('#scn-side');
              const bad = [...document.querySelectorAll('.scn *')].filter(e => { const o = getComputedStyle(e).overflow + getComputedStyle(e).overflowY; return /auto|scroll/.test(o) && !e.matches('.col, .col *, textarea'); }).length;
              return {page: document.scrollingElement.scrollHeight - innerHeight, hx: document.scrollingElement.scrollWidth - innerWidth, centre: c(mn).width, bad, lw: c(l).left, rr: innerWidth - c(s).right}; }""")
            cl = pg.evaluate("""() => { const out = []; for (const root of ['#scn-side', '#scn-main', '.scn-rail']) { const r = document.querySelector(root).getBoundingClientRect(); [...document.querySelectorAll(root + ' *')].forEach(e => { const b = e.getBoundingClientRect(); if (b.width && b.right > r.right + 1 && !e.closest('.vs-list, .vs-sr, [hidden]') && getComputedStyle(e).position !== 'fixed') out.push(root + ' ' + e.tagName + '#' + e.id + '.' + String(e.className).slice(0, 30) + ' +' + Math.round(b.right - r.right)); }); } return out.slice(0, 6); }""")
            check(f"R1 @{w}: nothing inside the left rail, centre or prompt column pokes out past its column edge (clipped text / buttons)", not cl, cl)
            check(f"R1/R6 @{w}: page does not scroll, centre >= 480 px, equal outer margins, no stray scroll areas", m["page"] <= 0 and m["hx"] <= 0 and m["centre"] >= 480 and abs(m["lw"] - m["rr"]) <= 1.5 and not m["bad"], m)
            shot(pg, "30_prompt_panel", w)
            pg.locator("#scn-card").click(); waitf(pg, "!!document.querySelector('.scn-drw-wrap.is-open')", 6000) or print("DBG", pg.evaluate("[(document.querySelector('.scn-drw-wrap') || {}).className, document.activeElement.id, document.getElementById('scn-card') && document.getElementById('scn-card').disabled, document.body.innerText.slice(0, 80)]"), pg.evaluate("Studio.conn.state")); time.sleep(0.5); r = pg.evaluate("(() => { const d = document.querySelector('.scn-drw').getBoundingClientRect(); return [d.left >= 0, d.right <= innerWidth + 1, d.top >= 0, d.bottom <= innerHeight + 1]; })()")
            check(f"R1 @{w}: the card drawer fits inside the window", all(r), r); shot(pg, "31_card_drawer", w); pg.keyboard.press("Escape"); time.sleep(0.5)
            pg.locator("#scn-diag").click(); pg.wait_for_selector(".scn-drw-wrap.is-open"); time.sleep(0.5); r = pg.evaluate("(() => { const d = document.querySelector('.scn-drw').getBoundingClientRect(), t = document.querySelector('#scn-dx').getBoundingClientRect(); return [d.right <= innerWidth + 1, d.bottom <= innerHeight + 1, t.bottom <= d.bottom + 1]; })()")
            check(f"R1 @{w}: the diagram drawer and its text box fit", all(r), r); shot(pg, "32_diagram_drawer", w); pg.keyboard.press("Escape"); time.sleep(0.5)
            pg.locator("#scn-files").set_input_files([img("03_a.png", 640, 360), img("b.png", 640, 360), os.path.join(TMP, "broken.png")]); waitf(pg, "!!document.querySelector('.scn-many')", 20000); time.sleep(0.6)
            r = pg.evaluate("(() => { const d = document.querySelector('.scn-many').getBoundingClientRect(), segs = [...document.querySelectorAll('.scn-many .vs-seg')].map(x => x.scrollWidth <= x.clientWidth + 1 && x.getBoundingClientRect().right <= d.right + 1); const tn = [...document.querySelectorAll('.scn-many .scn-tn')].every(x => x.getBoundingClientRect().right <= d.right); return [d.left >= 0, d.right <= innerWidth + 1, d.top >= 0, d.bottom <= innerHeight + 1, ...segs, tn]; })()")
            check(f"R1 @{w}: the Upload many preview fits, its selectors are not clipped", all(r), r); shot(pg, "33_many_preview", w); pg.keyboard.press("Escape"); time.sleep(0.5)
        pg.set_viewport_size({"width": 1440, "height": 900})
        # offline: every server-bound new control is really disabled with the reason, key C explains
        pg.route("**/gradio_api/**", lambda r: r.abort()); waitf(pg, "Studio.conn.state !== 'connected'", 60000); time.sleep(1)
        off = pg.evaluate("['scn-copy','scn-bcopy','scn-bmany','scn-card','scn-diag','scn-bset','scn-ovr'].map(i => { const e = document.getElementById(i); return !e || e.disabled; })")
        check("R11 offline: copy / bulk copy / upload many / card / diagram / beat settings / own prompt are really disabled", all(off), off); shot(pg, "34_offline", 1440)
        pg.unroute("**/gradio_api/**"); waitf(pg, "Studio.conn.state === 'connected'", 60000); time.sleep(1.5)
        check("R11: back online they work again", pg.evaluate("!document.getElementById('scn-copy').disabled && !document.getElementById('scn-card').disabled"))
        ctx3, pg3 = open_page(b, reduced=True, permissions=["clipboard-read", "clipboard-write"]); goto(pg3); pg3.locator("#scn-card").click(); time.sleep(0.5)
        anim = pg3.evaluate("document.getAnimations().filter(a => a.playState === 'running' && a.effect && a.effect.getTiming().duration > 100).length")
        check("R7: reduced motion: the drawer opens with no running animation over 100 ms", anim == 0, anim); shot(pg3, "35_reduced_drawer", 1440); ctx3.close()
    b.close()
bad = [n for n, ok in checks if not ok]
real = [e for e in errors if not any(k in e for k in ("Failed to load resource", "net::ERR", "ERR_FAILED", "Could not reach", "stopped", "offline"))]
print(f"\n{len(checks) - len(bad)}/{len(checks)} checks passed; console/page errors: {len(real)}"); [print("  ERR", e) for e in real[:8]]
print("FAILED:", bad) if bad else None
sys.exit(1 if bad or real else 0)
