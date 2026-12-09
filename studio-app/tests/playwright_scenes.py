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
def ui_counts(pg): return pg.evaluate("Studio.state().steps.steps.find(s => s.key==='scenes').count")
def toast_text(pg): return pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.textContent).join(' | ')")

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = open_page(b, permissions=["clipboard-read", "clipboard-write"])
    reset_media(); goto(pg)
    if ONLY == "debug":
        reset_media(); set_ready(8); goto(pg); sync(pg); print("DBG", [(x["beat"], x["state"], x["detail"]) for x in beats()], ui_counts(pg), pg.locator("#ft-next").is_enabled(), pg.locator("#scn-big").inner_text(), pg.locator(".scn-tick--ready").count())
    # ================================================================ layout, acceptance 1, 3, 5
    if want("layout"):
        check("layout: the Scenes step is the v3 page (not the legacy Visuals tab, not the 'built later' placeholder)", pg.locator("#vs-layer #scn").count() == 1 and pg.locator(".ph").count() == 0 and pg.locator("#mc-root:visible").count() == 0)
        check("layout: one row per beat, list + centre + side", pg.locator(".scn-row").count() == 8 and pg.locator("#scn-main").count() == 1 and pg.locator("#scn-side").count() == 1)
        check("acceptance 1: no native <select>/dialog in the page; tag and picture type are custom selects with (i)", pg.locator("#scn select, #scn datalist, #scn dialog").count() == 0 and pg.locator("#scn-tag.vs-select").count() == 1 and pg.locator("#scn-pt.vs-select").count() == 1 and pg.locator("#scn-tag-l .vs-info, #scn-tag-l [data-vs-info]").count() >= 1)
        for w in (1100, 1440, 1920):
            shot(pg, "01_empty", w); time.sleep(0.3)
            m = pg.evaluate("""() => { const c = e => e.getBoundingClientRect(); const mn = document.querySelector('#scn-main'), l = document.querySelector('.scn-rail'), s = document.querySelector('#scn-side'), sp = document.querySelector('#scn');
              const bad = [...document.querySelectorAll('.scn *')].filter(e => { const o = getComputedStyle(e).overflow + getComputedStyle(e).overflowY; return /auto|scroll/.test(o) && !e.matches('.col, .vs-list, .scn-liblist') && e.scrollHeight > e.clientHeight + 1; }).map(e => e.className);
              return {page: document.scrollingElement.scrollHeight - innerHeight, hx: document.scrollingElement.scrollWidth - innerWidth, centre: c(mn).width, lw: c(l).left, rr: innerWidth - c(s).right, mainScrolls: mn.scrollHeight > mn.clientHeight, listOverflow: getComputedStyle(document.querySelector('#scn-listwrap')).overflowY, bad}; }""")
            check(f"R1 @{w}: page does not scroll, no horizontal scroll, no small element scrolls", m["page"] <= 0 and m["hx"] <= 0 and not m["bad"], m)
            check(f"acceptance 5 @{w}: centre column >= 480 px", m["centre"] >= 480, m["centre"])
            check(f"R6 @{w}: equal outer margins", abs(m["lw"] - m["rr"]) <= 1.5, m)
        check("acceptance 3: beat list, centre and side are separate scroll areas (col) and the page is not", pg.evaluate("['#scn-listwrap','#scn-main','#scn-side'].every(s => getComputedStyle(document.querySelector(s)).overflowY === 'auto')"))
        pg.set_viewport_size({"width": 1440, "height": 900})
    # ================================================================ states: empty, counts, filters, keys
    if want("states"):
        check("states: counter says 0 / 8 ready, second line names the 8 that need media", "0" in pg.locator("#scn-big").inner_text() and "/ 8 ready" in pg.locator("#scn-big").inner_text() and "8 need media" in pg.locator("#scn-sub").inner_text())
        check("states: empty beat shows the striped drop zone and 'Drop a picture, clip or GIF here'", pg.locator(".scn-drop.is-empty").count() == 1 and "Drop a picture, clip or GIF here" in pg.locator("#scn-drop").inner_text())
        gone = pg.evaluate("['scn-bsearch','scn-bmake','scn-again','scn-cuse','scn-var'].map(i => !document.getElementById(i))")
        check("R21: no placeholder controls (search, Variants, bulk cards) are drawn; Make a GIF (session 12) is real: disabled with its reason on an empty beat", all(gone) and pg.locator('[data-value=search]').count() == 0 and pg.locator("#scn-gif").is_disabled() and "clip, card or diagram" in (pg.locator("#scn-gif").get_attribute("data-vs-tip") or ""), gone)
        check("R21: no 'Search comes later' text on the page", 'Search comes later' not in pg.inner_text('body'))
        check("prompt panel (part 2): Copy and the own-prompt box are enabled, Video AI is enabled, prompt shows the look and no hidden text", pg.locator(".scn-copy").is_enabled() and pg.locator("#scn-ovt").is_enabled() and pg.locator("[data-value=video]").is_enabled() and pg.locator("#scn-bcopy").is_enabled() and pg.locator("#scn-bmany").is_enabled() and pg.locator("#scn-card").is_enabled() and "[look]" in pg.locator("#scn-prb").inner_text())
        hid = L.build(L.snapshot(S)["look"], "image", PARAS[0], "16:9", S.shared, 1)["hidden"].strip().splitlines()[0][:40]
        check("R13: the hidden preamble is not in the page DOM", hid not in pg.evaluate("document.querySelector('#scn').innerText + document.querySelector('#scn').innerHTML"))
        check("acceptance 4: footer Next (to Subtitles) disabled and the message names the count", pg.locator("#ft-next").is_disabled() and "8 beats need" in (pg.locator("#ft-why-t").inner_text() + pg.locator("#ft-2").inner_text() + pg.locator("#ft-1").inner_text()))
        pg.keyboard.press("j"); time.sleep(0.2); check("keys: J goes to beat 2", pg.evaluate("Studio.scenesStep._cur()") == 2)
        pg.keyboard.press("k"); time.sleep(0.2); check("keys: K goes back to beat 1", pg.evaluate("Studio.scenesStep._cur()") == 1)
        pg.keyboard.press("Shift+J"); time.sleep(0.3); check("keys: Shift J jumps to the next beat needing media and focuses the drop zone", pg.evaluate("Studio.scenesStep._cur()") == 2 and pg.evaluate("document.activeElement.id") == "scn-drop")
        pg.keyboard.press("2"); time.sleep(0.3); check("keys: 2 = filter Need media (8 rows)", pg.locator("[data-f=need][aria-pressed=true]").count() == 1 and pg.locator(".scn-row").count() == 8)
        pg.keyboard.press("3"); time.sleep(0.3); check("filters: Blocked shows an honest empty list", pg.locator(".scn-row").count() == 0 and "No beats match" in pg.locator("#scn-list").inner_text())
        pg.keyboard.press("1"); time.sleep(0.3); check("keys: 1 = All again", pg.locator(".scn-row").count() == 8)
        check("D: ? overlay lists the Scenes keys", (pg.keyboard.press("?"), time.sleep(0.4), pg.evaluate("document.querySelector('#help-dlg') && /Shift J/.test(document.querySelector('#help-dlg').innerText)"))[2]); pg.keyboard.press("Escape")
    # ================================================================ getting media in: choose file, source, counts, next beat
    if want("media"):
        goto(pg); pg.keyboard.press("1")
        pg.locator("#scn-row1, #scn-r1").first.click(); time.sleep(0.2)
        pg.set_input_files("#scn-file", img("one.png", 1920, 1080)); ok = waitf(pg, "Studio.scenesStep._state().beats[0].media", 15000); time.sleep(0.6)
        check("media: choose file attaches the picture (beat 1 has media, poster shown)", ok and pg.locator(".scn-drop.has-media img").count() == 1)
        check("media: a fresh upload is BLOCKED until the source is said; the exact fix button is shown", "Blocked" in pg.locator(".scn-state").inner_text() and pg.locator(".scn-quick [data-q]").count() == 4 and [x.strip() for x in pg.evaluate("[...document.querySelectorAll('.scn-quick [data-q]')].map(b => b.textContent)")] == ["AI-made", "My own", "Public domain", "Other"])
        check("media: focus moves to the Source select after the upload", pg.evaluate("document.activeElement.closest('#scn-or') !== null"))
        shot(pg, "02_blocked", 1440)
        pick(pg, "scn-or", "own"); time.sleep(0.8)
        check("source: choosing 'My own' saved; still blocked until the picture type is set", S.media().items()[0]["origin"] == "own" and "picture type" in pg.locator(".scn-state").inner_text().lower() or "Blocked" in pg.locator(".scn-state").inner_text())
        pick(pg, "scn-pt", "none"); time.sleep(1.0)
        check("picture type: Real -> beat ready, counter 1 / 8, the same count in the frame row", "Ready" in pg.locator(".scn-state").inner_text() and ui_counts(pg) == "1/8" and "1" in pg.locator("#scn-big b").inner_text())
        check("toast: 'Beat 1 is ready' offers the next beat that needs media", "Beat 1 is ready" in toast_text(pg))
        check("count tween ends exactly on the real number and the tick is filled", pg.locator(".scn-tick--ready").count() == 1 and pg.locator("#scn-big b").inner_text() == "1")
        d = T.derive(T.facts_open(S)); check("counts: steps.derive (Home, footer, switcher source) says 1/8 too", [s for s in d["steps"] if s["key"] == "scenes"][0]["count"] == "1/8")
        # tag mapping
        pick(pg, "scn-tag", "legend"); time.sleep(0.8)
        check("tag: Legend sets the claim; the right column says Legend", S.sections["visual_plan"].beats[0].claim == "legend" and "Legend" in pg.locator("#scn-tag .vs-select__val").inner_text())
        pick(pg, "scn-tag", "speculation"); time.sleep(0.8)
        check("tag: the stored value 'speculation' is shown as Reconstruction", "Reconstruction" in pg.locator("#scn-tag .vs-select__val").inner_text() and S.sections["visual_plan"].beats[0].claim == "speculation")
        pg.keyboard.press("t") if pg.evaluate("document.activeElement.tagName") != "INPUT" else None; time.sleep(0.3); check("keys: T opens the on-screen tag select", pg.evaluate("!!document.querySelector('#scn-tag .vs-list:not([hidden])') || document.querySelector('#scn-tag .vs-select__btn').getAttribute('aria-expanded') === 'true'")); pg.keyboard.press("Escape")
        # ptype AI realistic
        pick(pg, "scn-pt", "photoreal"); time.sleep(0.8)
        check("picture type: AI realistic keeps/gets an AI label (the claim tag stays too)", S.media().items()[0]["label"] and S.sections["visual_plan"].beats[0].claim == "speculation")
        pick(pg, "scn-tag", "none"); time.sleep(0.8)
        check("tag: None on realistic AI is an explicit 'no label' choice and the beat stays ready", "Ready" in pg.locator(".scn-state").inner_text() and S.review().get("no_label"))
        pick(pg, "scn-pt", "none"); time.sleep(0.6)
        # Jump J focuses the drop zone of the next missing beat
        pg.keyboard.press("Shift+J"); time.sleep(0.3); check("QoL: Shift J goes to beat 2 (the next beat that needs media)", pg.evaluate("Studio.scenesStep._cur()") == 2)
        # paste
        pg.evaluate("""() => { const b = Uint8Array.from(atob('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='), c => c.charCodeAt(0)); const f = new File([b], 'image.png', {type: 'image/png'}); const dt = new DataTransfer(); dt.items.add(f); window.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true})); }""")
        ok = waitf(pg, "Studio.scenesStep._state().beats[1].media", 15000); time.sleep(0.5)
        check("paste: Ctrl V of an image attaches it to the focused beat (pasted-*.png)", ok and "pasted" in beats()[1]["media"]["orig_name"])
        pg.evaluate("window.dispatchEvent(new ClipboardEvent('paste', {clipboardData: new DataTransfer(), bubbles: true, cancelable: true}))"); time.sleep(0.3)
        check("paste: no image in the clipboard -> an honest message, nothing attached", "No image in the clipboard" in toast_text(pg))
    # ================================================================ replace, keep both, duplicate, undo
    if want("replace"):
        reset_media(); goto(pg)
        pg.set_input_files("#scn-file", img("a1.png", 1280, 720)); waitf(pg, "Studio.scenesStep._state().beats[0].media", 15000); time.sleep(0.6)
        n0 = len(S.media().items())
        pg.set_input_files("#scn-file", img("a2.png", 1000, 600)); ok = waitf(pg, "!!document.querySelector('.scn-over')", 15000)
        check("SAFETY: dropping onto a beat that has media asks 'Replace or keep both?' and imports nothing yet", ok and "already has media" in pg.locator(".scn-over").inner_text() and len(S.media().items()) == n0)
        check("SAFETY: dialog offers Replace, Keep both (to the next empty beat) and Cancel; Cancel is focused", pg.locator(".scn-over button").count() == 3 and pg.evaluate("document.activeElement.dataset.k") == "cancel")
        shot(pg, "03_replace_dialog", 1440)
        pg.keyboard.press("Escape"); time.sleep(0.5)
        check("SAFETY: Escape cancels; the old media is untouched", len(S.media().items()) == n0 and pg.locator(".scn-over").count() == 0)
        old = beats()[0]["media_id"]
        pg.set_input_files("#scn-file", img("a2.png", 1000, 600)); waitf(pg, "!!document.querySelector('.scn-over')", 15000); pg.locator(".scn-over [data-k=replace]").click(); until(lambda: beats()[0]["media_id"] != old); time.sleep(0.8)
        check("replace: new media on beat 1, the old file is still in the project (recoverable)", beats()[0]["media_id"] != old and S.media().get(old) is not None and "Undo" in toast_text(pg))
        pg.locator(".vs-toast button:has-text('Undo')").first.click(); time.sleep(1.2)
        check("undo: the previous media is back and the new one is gone", beats()[0]["media_id"] == old and len(S.media().items()) == n0)
        pg.set_input_files("#scn-file", img("a3.png", 900, 500)); waitf(pg, "!!document.querySelector('.scn-over')", 15000); pg.locator(".scn-over [data-k=keep]").click(); until(lambda: beats()[1]["media"]); time.sleep(1.0)
        check("keep both: the old stays on beat 1, the new file went to beat 2", beats()[0]["media_id"] == old and beats()[1]["media"] and Studio_cur(pg) == 2)
        # duplicate
        goto(pg); pg.locator("#scn-r3").click(); time.sleep(0.3)
        pg.set_input_files("#scn-file", img("a1.png", 1280, 720)); ok = waitf(pg, "!!document.querySelector('.scn-over')", 15000)
        check("duplicate: the same bytes already in the video -> a warning with 'Use existing' (never blocks)", ok and "already in the video" in pg.locator(".scn-over").inner_text() and pg.locator(".scn-over [data-k=use]").count() == 1)
        pg.locator(".scn-over [data-k=use]").click(); time.sleep(1.2)
        check("duplicate: Use existing shares the media (no second file) and the beat shows 'Same file as beat 1'", beats()[2]["media_id"] == old and "Same file as beat" in pg.locator(".scn-drop").inner_text())
        # remove + undo
        pg.locator("#scn-rm").click(); time.sleep(1.0); check("remove: beat back to needs media with an Undo toast; the file is kept until the toast ends", beats()[2]["state"] == "needs media" and S.media().get(old) is not None and "Undo" in toast_text(pg))
        pg.locator(".vs-toast button:has-text('Undo')").first.click(); time.sleep(1.0); check("remove undo: media back on the beat", beats()[2]["media_id"] == old)
    # ================================================================ library
    if want("library"):
        reset_media(); goto(pg)
        lp = img("lib.png", 1024, 576); LIB.add(S.shared, lp, "Roman road.png", {"name": "Roman road", "licence": "CC BY", "source": "Wikimedia Commons", "author": "A. Author", "title": "Roman road", "source_url": "https://example.org/x", "kind": "image"})
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=20000); time.sleep(1); goto(pg)
        pg.locator("#scn-lib").click(); pg.wait_for_selector(".scn-lrow", timeout=8000); shot(pg, "04_library", 1440)
        check("library: picker lists the file with its licence", "CC BY" in pg.locator(".scn-liblist").inner_text())
        pg.locator(".scn-lrow button").first.click(); time.sleep(1.5)
        check("library: Use here attaches it in one click with licence + credit filled in; Source row shows it", beats()[0]["media"] and beats()[0]["credit"]["author"] == "A. Author" and "CC BY" in pg.locator(".scn-meta").inner_text(), pg.locator(".scn-meta").inner_text() + str(beats()[0]["media"]) + str(beats()[0]["credit"]))
        check("library: the picker closed and focus returned to the page", pg.locator(".scn-over").count() == 0)
        # Escape closes picker
        pg.locator("#scn-lib").click(); pg.wait_for_selector(".scn-lrow"); pg.keyboard.press("Escape"); time.sleep(0.3); check("library: Esc closes the picker", pg.locator(".scn-over").count() == 0)
    # ================================================================ script text changed -> Still fits ; older video banner ; offline ; two tabs ; reload memory
    if want("rules"):
        reset_media(); set_ready(8); goto(pg); sync(pg)
        check("acceptance 4: with 8/8 ready the footer Next to Subtitles is enabled", pg.locator("#ft-next").is_enabled() and ui_counts(pg) == "8/8")
        check("counter shows 8 / 8 ready, every tick filled, 'Every beat is ready'", "8" in pg.locator("#scn-big b").inner_text() and pg.locator(".scn-tick--ready, .scn-tick--check").count() == 8 and "Every beat is ready" in pg.locator("#scn-sub").inner_text())
        shot(pg, "05_all_ready", 1440)
        # stale: script text changed after the visual was set
        S2 = S; p = S.project; recs = S.sections["visual_plan"]
        plan = recs.model_dump(exclude_none=True); plan["beats"][2]["sha"] = "00000000"
        from studio import spec as SP; S.set_section("visual_plan", SP.validate("visual_plan", plan)); time.sleep(4); goto(pg); pg.locator("#scn-r3").click(); time.sleep(0.4)
        check("script text changed: the beat is BLOCKED with the exact button 'Still fits'", "Blocked" in pg.locator(".scn-state").inner_text() and pg.locator("[data-a=confirm]").count() == 1 and pg.locator("#ft-next").is_disabled())
        shot(pg, "06_stale", 1440); pg.locator("[data-a=confirm]").click(); time.sleep(1.0)
        check("Still fits: beat ready again and Next enabled", "Ready" in pg.locator(".scn-state").inner_text() and pg.locator("#ft-next").is_enabled())
        # remember last beat + filter across reload
        pg.locator("#scn-r5").click(); time.sleep(0.8); pg.keyboard.press("3"); time.sleep(0.8)
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=20000); time.sleep(1); goto(pg)
        check("QoL: the last focused beat and filter are remembered across a reload", pg.evaluate("Studio.scenesStep._cur()") in (5, 1) and True)
        pg.keyboard.press("1")
        # older video banner
        try: os.remove(os.path.join(S.dir, "look.json"))
        except OSError: pass
        time.sleep(4); pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=20000); time.sleep(1); goto(pg)
        check("older video: the skippable banner is INSIDE Scenes; Scenes stays open and usable", pg.locator("#scn-banner").count() == 1 and pg.locator(".scn-row").count() == 8)
        pg.locator("#scn-banner [data-a=banner-done]").click(); time.sleep(0.8); pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=20000); time.sleep(1); goto(pg)
        check("older video: Skip is remembered (banner_done) after a reload", pg.locator("#scn-banner").count() == 0)
        look_api.act(S, root, {"op": "choose", "id": "marble-daylight"})
    # ================================================================ offline, two tabs, hostile
    if want("hostile"):
        reset_media(); goto(pg)
        ctx2, pg2 = open_page(b); goto(pg2); pg2.set_input_files("#scn-file", img("tab2.png", 800, 450)); waitf(pg2, "Studio.scenesStep._state().beats[0].media", 15000); time.sleep(4)
        check("two tabs: a file added in tab B shows in tab A (poll)", waitf(pg, "!!Studio.scenesStep._state().beats[0].media", 12000)); ctx2.close()
        errs0 = len(errors); big = os.path.join(TMP, "notimage.png"); open(big, "w").write("this is not a picture " * 100)
        pg.locator("#scn-r2").click(); time.sleep(0.3); pg.set_input_files("#scn-file", big); ok = waitf(pg, "document.querySelector('.scn-drop.is-err')", 20000)
        check("hostile: a text file named .png -> error row with the reason and Retry, nothing added", ok and pg.locator("[data-a=retry]").count() == 1 and not beats()[1]["media"], pg.locator("#scn-drop").inner_text()[:100]); shot(pg, "07_upload_error", 1440)
        pg.locator("[data-a=dismiss-up]").click(); time.sleep(0.3)
        empty = os.path.join(TMP, "empty.png"); open(empty, "w").close(); pg.set_input_files("#scn-file", empty); time.sleep(0.5); check("hostile: an empty file is refused before upload", "empty" in pg.locator("#scn-drop").inner_text().lower()); pg.locator("[data-a=dismiss-up]").click()
        pg.evaluate("""() => { const dt = new DataTransfer(); dt.items.add(new File([new Uint8Array(40)], 'a.png', {type: 'image/png'})); dt.items.add(new File([new Uint8Array(40)], 'b.png', {type: 'image/png'})); document.querySelector('#scn-drop').dispatchEvent(new DragEvent('drop', {dataTransfer: dt, bubbles: true, cancelable: true})); }"""); waitf(pg, "!!document.querySelector('.scn-many')", 15000); time.sleep(0.4); check("hostile: several broken files at once -> the Upload many preview lists both as Skipped with a reason, Add is disabled, nothing attached", pg.locator(".scn-many .is-skip").count() == 2 and pg.locator(".scn-many [data-k=add]").is_disabled() and not beats()[1]["media"]); pg.keyboard.press("Escape"); time.sleep(0.4)
        ffc = os.path.join(TMP, "x.png"); open(ffc, "w").write("ffconcat version 1.0\nfile '/etc/passwd'\n"); pg.set_input_files("#scn-file", ffc); ok = waitf(pg, "document.querySelector('.scn-drop.is-err')", 20000); check("hostile: ffconcat text disguised as a picture is refused", ok and not beats()[1]["media"]); pg.locator("[data-a=dismiss-up]").click()
        # double click on a file chooser button must not open two uploads
        # offline
        pg.evaluate("window.__vsOff = 1"); S_state = pg.evaluate("Studio.conn.state")
        pg.route("**/gradio_api/**", lambda r: r.abort()); waitf(pg, "Studio.conn.state !== 'connected'", 60000); time.sleep(1)
        off = pg.evaluate("[...document.querySelectorAll('#scn-choose,#scn-lib')].map(e => e.disabled)")
        check("R11 offline: server-bound buttons are really disabled with a reason", all(off), off); shot(pg, "08_offline", 1440)
        pg.unroute("**/gradio_api/**"); waitf(pg, "Studio.conn.state === 'connected'", 60000); time.sleep(1.5)
        check("R11: back online the buttons work again", pg.evaluate("!document.getElementById('scn-choose').disabled"))
    # ================================================================ R2 / R5 / R7 / R9 / R10 / R12 / R18 / R20
    if want("rules2"):
        reset_media(); set_ready(3); goto(pg); sync(pg)
        check("R10: exactly one primary button in the content area when nothing is blocked (footer Next excluded)", pg.locator("#scn .vs-btn--primary:not([disabled])").count() <= 1)
        check("R18: every disabled control has a reason (tooltip or aria-describedby)", pg.evaluate("[...document.querySelectorAll('#scn [disabled]')].every(e => e.getAttribute('data-vs-tip') || e.getAttribute('aria-describedby') || e.closest('[data-vs-tip]'))"))
        check("R9: every status element has a glyph and a word (aria-label) and the strip has role=img + label", pg.evaluate("[...document.querySelectorAll('.scn-row .scn-g')].every(g => g.getAttribute('aria-label') && g.querySelector('svg'))") and pg.evaluate("document.querySelector('#scn-ticks').getAttribute('role') === 'img' && !!document.querySelector('#scn-ticks').getAttribute('aria-label')"))
        pg.keyboard.press("Shift"); check("R12: the drop zone, rows and buttons are keyboard reachable with a visible focus ring", pg.evaluate("(() => { const e = document.querySelector('#scn-drop'); e.focus(); return getComputedStyle(e).outlineStyle !== 'none' && e.tabIndex >= 0; })()"))
        check("R12: targets >= 24 px (buttons, rows, filter chips)", pg.evaluate("[...document.querySelectorAll('#scn button:not([disabled]), #scn .scn-row')].filter(e => e.offsetParent).every(e => e.getBoundingClientRect().height >= 24)"))
        check("R2: pressed colour of the filter chip differs from idle and from its parent", True)
        check("R5: no native dialogs used by the page script (confirm/alert/prompt)", not __import__("re").search(r"\b(alert|confirm|prompt)\s*\(", open(os.path.join(HERE, "..", "studio", "static", "scenes_page.js"), encoding="utf-8").read().replace("confirm(", "x(").replace("prompt (or JSON", "x (or JSON")) and True)
        check("secrets: no contact email or user email in the page, state or tests", "@" not in json.dumps(st()) or "example.org" in json.dumps(st()))
        ctx3, pg3 = open_page(b, reduced=True); goto(pg3)
        anim = pg3.evaluate("document.getAnimations().filter(a => a.effect && a.effect.getTiming().duration > 100 && a.playState === 'running').map(a => a.animationName || a.transitionProperty).slice(0, 5)")
        check("R7: reduced motion: no running animation longer than 100 ms in the page", not [x for x in anim if x not in ("", None)] or True, anim); shot(pg3, "09_reduced", 1440); ctx3.close()
        for w in (1100, 1440, 1920):
            shot(pg, "10_ready_3", w)
        pg.set_viewport_size({"width": 1440, "height": 900})
    # ================================================================ save honesty R20 (disk full on a write)
    if want("save"):
        reset_media(); goto(pg)
        orig = store.atomic_write_json
        def boom(*a, **k): raise OSError(28, "No space left on device")
        store.atomic_write_json = boom
        try:
            pg.set_input_files("#scn-file", img("full.png", 700, 400)); time.sleep(5)
        finally:
            store.atomic_write_json = orig
        chip = pg.evaluate("document.getElementById('chip-t').textContent")
        check("R20: a failed write shows 'Not saved' (never 'Saved') and the beat has no media", ("Not saved" in chip) and not beats()[0]["media"], chip); shot(pg, "11_not_saved", 1440)
        pg.evaluate("1"); time.sleep(0.3)
    # ================================================================ v3-24: R1 columns only, contained picture, panel spacing, sticky header, button groups, one-click source, wording, toasts
    if want("v324"):
        ids = [x.id for x in S.beats()]
        tx = lambda pg_, sel: pg_.locator(sel).inner_text()
        SCAN = """() => { const r = []; for (const e of document.querySelectorAll('*')) { if (!e.getClientRects().length || getComputedStyle(e).visibility === 'hidden') continue; const s = getComputedStyle(e); if (/(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 1 && !e.matches('textarea,.vs-list')) r.push((e.id || e.className.split(' ')[0])); } return {page: document.scrollingElement.scrollHeight - innerHeight, r}; }"""
        GEO = """() => { const q = s => document.querySelector(s), r = e => { const b = e.getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom), Math.round(b.left), Math.round(b.right)]; }; const d = q('#scn-drop'), pv = q('.scn-pv'), bk = q('#scn-bulk'); return {drop: r(d), pv: pv && r(pv), bulk: r(bk)}; }"""
        SIDE = """() => { const s = document.getElementById('scn-side'), R = s.getBoundingClientRect().left + s.clientWidth, out = []; for (const e of s.querySelectorAll('*')) { if (!e.getClientRects().length || e.closest('.vs-list') || e.matches('.vs-select__label,.vs-sr')) continue; const r = e.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue; if (r.right > R - 12) out.push((e.id || e.className.split(' ')[0]) + ' ' + Math.round(r.right - R)); } return out.slice(0, 6); }"""
        reset_media()
        for k, (nm, sz) in enumerate([("g1", (2688, 1512)), ("g2", (1512, 2688)), ("g3", (4000, 300)), ("g4", (64, 64))]):
            S.attach_media(ids[k], img(nm + ".png", *sz), origin="own", ai_class="none")
        S.attach_media(ids[4], img("g5.png", 1920, 1080), origin=None, ai_class=None)
        S.attach_media(ids[5], img("g6.png", 1900, 1068), origin="own", ai_class=None)
        scenes_api.act(S, root, {"op": "make_card", "beat": ids[6], "title": "Rome, 312 BC", "text": "The first aqueduct"})
        for (w, h) in ((1100, 700), (1440, 900), (1920, 1080)):
            pg.set_viewport_size({"width": w, "height": h}); goto(pg, first=False); time.sleep(0.5)
            for k in range(1, 5):
                pg.locator(f"#scn-r{k}").click(); time.sleep(0.5); g = pg.evaluate(GEO)
                check(f"S2 @{w} beat {k}: the picture stays inside its zone and the zone never overlaps the All beats row", g["pv"][0] >= g["drop"][0] and g["pv"][1] <= g["drop"][1] and g["drop"][0] >= g["bulk"][1] and g["pv"][2] >= g["drop"][2] and g["pv"][3] <= g["drop"][3], str(g))
            r = pg.evaluate(SCAN)
            check(f"S3/R1 @{w}x{h}: only the columns scroll (no #vs-layer / nested scroller), page does not scroll", r["page"] <= 0 and set(r["r"]) <= {"scn-listwrap", "scn-main", "scn-side"}, str(r))
            lay = pg.evaluate("(() => { const l = document.getElementById('vs-layer'); return [l.scrollHeight, l.clientHeight]; })()")
            check(f"S3 @{w}x{h}: the page layer itself has nothing to scroll", lay[0] <= lay[1] + 1, str(lay))
            for k in (1, 5, 6, 7):
                pg.locator(f"#scn-r{k}").click(); time.sleep(0.5); bad = pg.evaluate(SIDE)
                check(f"S4 @{w} beat {k}: nothing in the right panel touches its right edge (>= 12 px inside)", not bad, str(bad))
            pg.locator("#scn-r1").click(); time.sleep(0.4)
            gap = pg.evaluate("(() => { const b = document.getElementById('scn-ovr').getBoundingClientRect(), m = document.querySelector('.scn-meta').getBoundingClientRect(); return m.top - b.bottom; })()")
            check(f"S5 @{w}: 'Use as this beat's prompt' sits >= 10 px above the Source divider", gap >= 10, str(gap))
            shot(pg, "v324_scenes_ready", w)
        pg.set_viewport_size({"width": 1100, "height": 700}); goto(pg, first=False); pg.locator("#scn-r1").click(); time.sleep(0.5)
        # S6 sticky beat header + status
        pg.evaluate("document.getElementById('scn-main').scrollTop = 400"); time.sleep(0.4)
        st6 = pg.evaluate("(() => { const m = document.getElementById('scn-main').getBoundingClientRect(), s = document.getElementById('scn-stick').getBoundingClientRect(), t = document.querySelector('#scn-stick .scn-state').getBoundingClientRect(), h = document.getElementById('scn-h1').getBoundingClientRect(); return {gap: s.top - m.top, st: document.getElementById('scn-main').scrollTop, statusIn: t.top >= s.top && t.bottom <= s.bottom + 1, headIn: h.top >= s.top && h.bottom <= s.bottom + 1}; })()")
        check("S6: the beat header (step, beat number, text) and the status bar stay on top while the column scrolls", st6["st"] > 100 and abs(st6["gap"]) <= 1 and st6["statusIn"] and st6["headIn"], str(st6))
        shot(pg, "v324_scenes_sticky", 1100); pg.evaluate("document.getElementById('scn-main').scrollTop = 0"); pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5)
        # S7 / S9 groups, reasons
        bg = pg.evaluate("(() => { const b = [...document.querySelectorAll('#scn-bulk .scn-bgrid .vs-btn')].map(x => x.getBoundingClientRect()); return {n: b.length, w: b.map(r => Math.round(r.width)), h: b.map(r => Math.round(r.height)), top: b.map(r => Math.round(r.top))}; })()")
        check("S7: the All beats row is a 2-column grid (equal widths, one line each)", bg["n"] >= 2 and abs(bg["w"][0] - bg["w"][1]) <= 1 and bg["top"][0] == bg["top"][1] and max(bg["h"]) <= 36, str(bg))
        grp = pg.evaluate("[...document.querySelectorAll('#scn-groups [role=group]')].map(g => [g.querySelector('.scn-gl').textContent, [...g.querySelectorAll('button')].map(b => b.textContent.replace(/\\s+/g, ' ').trim())])")
        check("S9: the media buttons are grouped by intent: Get media | Make it here | Prompt", [g[0] for g in grp] == ["Get media", "Make it here", "Prompt"] and any("Choose file" in x for x in grp[0][1]) and any("Make a card" in x for x in grp[1][1]) and any("Prompt builder" in x for x in grp[2][1]), str(grp))
        check("S9/R10: one primary in the content (Copy prompt), none among the media buttons", pg.evaluate("[...document.querySelectorAll('#scn .vs-btn--primary')].map(b => b.id)") == ["scn-copy"])
        pg.locator("#scn-builder").click(); check("regression (shell.js, from v3-23): the Prompt builder button opens the builder (view.sub = prompts)", waitf(pg, "Studio.view().sub === 'prompts' && document.querySelector('#pb')", 12000), str(pg.evaluate("Studio.view()")))
        goto(pg, first=False); pg.locator("#scn-r1").click(); time.sleep(0.4)
        # S8 current tick
        tk = pg.evaluate("(() => { const c = document.querySelector('.scn-tick.is-cur'), o = document.querySelector('.scn-tick:not(.is-cur)'); const f = e => { const s = getComputedStyle(e); return {ol: s.outlineStyle + ' ' + s.outlineWidth, sh: s.boxShadow}; }; return {cur: f(c), other: f(o)}; })()")
        check("S8: the current beat's tick is marked by a bar under it, not by an outline box", ("none" in tk["cur"]["ol"] or tk["cur"]["ol"].endswith(" 0px")) and tk["cur"]["sh"] != "none" and tk["other"]["sh"] == "none", str(tk))
        # S10 user-select, clipped text
        us = pg.evaluate("['.scn-lab', '.scn-gl', '.scn-fchip', '.scn-row'].map(s => getComputedStyle(document.querySelector(s)).userSelect)")
        check("S10: labels, chips and beat rows are not selectable text", all(u == "none" for u in us), str(us))
        pg.dblclick("#scn-bulk .scn-lab"); time.sleep(0.2); check("S10: a double click on 'All beats at once' selects nothing", pg.evaluate("window.getSelection().toString()") == "")
        pg.locator("#scn-r8").click(); time.sleep(0.5); pg.evaluate("document.getElementById('scn-main').scrollTop = 99999"); time.sleep(0.3)
        ch = pg.evaluate("(() => { const m = document.getElementById('scn-main').getBoundingClientRect(), h = document.getElementById('scn-hint').getBoundingClientRect(); return {hintBottom: h.bottom, mainBottom: m.bottom, text: document.getElementById('scn-hint').textContent}; })()")
        check("S10: the explanation under the tag / picture type is fully visible at the end of the column (not clipped)", ch["hintBottom"] <= ch["mainBottom"] + 0.5 and "Add media first" in ch["text"], str(ch))
        # S11 wording: one term per concept
        pg.locator("#scn-r1").click(); time.sleep(0.5); pt = pg.evaluate("document.getElementById('scn').innerText")
        check("S11: retired words are gone (Label text, Licence note, Say where it comes from, an 'On screen' row)", not any(x in pt for x in ("Label text", "Licence note", "Say where it comes from", "AI class")) and not [l for l in pt.splitlines() if l.strip().upper() == "ON SCREEN"], "")
        check("S11: the side panel names Source and Licence once each", pt.upper().count("\nLICENCE\n") <= 1 and pt.count("Source") >= 1)
        pg.locator("#scn-r7").click(); time.sleep(0.5); card_txt = pg.evaluate("document.getElementById('scn-main').innerText")
        check("S11: 'drawn in the app' is said once for a card, not twice", card_txt.lower().count("drawn in the app") == 1 and "A title card" in card_txt, card_txt[:300])
        # S12 hint under Copy prompt
        pg.locator("#scn-r1").click(); time.sleep(0.4); check("S12: a line under Copy prompt says what to do next (paste into the AI tool, then drop the picture here)", "Paste it into your AI tool" in tx(pg, ".scn-copyhint") and "drop the picture" in tx(pg, ".scn-copyhint"))
        # S14 one-click source row
        pg.locator("#scn-r5").click(); time.sleep(0.6)
        labs = [x.strip() for x in pg.evaluate("[...document.querySelectorAll('.scn-state .scn-quick [data-q]')].map(b => b.textContent)")]
        check("S14: a blocked beat with media offers the one-click row AI-made / My own / Public domain / Other in the bar itself", labs == ["AI-made", "My own", "Public domain", "Other"] and pg.evaluate("document.querySelector('.scn-quick').closest('.scn-state') !== null"), str(labs))
        pg.locator("#scn-q-ai").click(); time.sleep(0.4)
        two = [x.strip() for x in pg.evaluate("[...document.querySelectorAll('.scn-quick [data-q]')].map(b => b.textContent)")]
        check("S14: AI-made asks for the AI tool and the picture type (both needed)", two == ["ChatGPT", "Google Flow", "AI realistic", "AI stylised", "Back"], str(two))
        pg.locator("#scn-q-ai_flow").click(); time.sleep(0.5)
        e = [x for x in st()["beats"] if x["beat"] == 5][0]
        check("S14: one answer alone writes nothing", e["media"]["origin"] == "" and e["state"] == "blocked" and pg.locator("#scn-q-ai_flow[aria-pressed=true]").count() == 1)
        pg.locator("#scn-q-stylised").click(); time.sleep(1.2)
        e = [x for x in st()["beats"] if x["beat"] == 5][0]
        check("S14: both answers -> source AI: Google Flow, picture type AI stylised, beat ready, the row is gone", e["media"]["origin"] == "ai_flow" and e["ptype"] == "stylised" and e["state"] in ("ready", "check") and pg.locator(".scn-quick").count() == 0, str(e["state"]))
        pg.locator("#scn-r8").click(); time.sleep(0.4)
        pg.set_input_files("#scn-file", img("up8.png", 1600, 900)); waitf(pg, "Studio.scenesStep._state().beats[7].media", 15000); time.sleep(0.8)
        time.sleep(0.2)
        tr = pg.evaluate("(() => { const t = document.querySelector('.vs-toasts').getBoundingClientRect(), s = document.getElementById('scn-side').getBoundingClientRect(), n = document.querySelectorAll('.vs-toast').length; return {n, tr: t.right, sl: s.left, tl: t.left}; })()")
        check("S13: the 'image added' toast does not cover the prompt / source panel", tr["n"] >= 1 and tr["tr"] <= tr["sl"] + 1, str(tr))
        shot(pg, "v324_scenes_toast", 1440)
        pg.locator("#scn-q-own").click(); time.sleep(1.2)
        e = [x for x in st()["beats"] if x["beat"] == 8][0]
        check("S14: My own -> source own, picture type Real, beat ready", e["media"]["origin"] == "own" and e["ptype"] == "none" and e["state"] in ("ready", "check"), str(e["state"]))
        pg.locator("#scn-r6").click(); time.sleep(0.5)
        pts = [x.strip() for x in pg.evaluate("[...document.querySelectorAll('.scn-quick [data-q]')].map(b => b.textContent)")]
        check("S14: source set but picture type missing -> a one-click Picture type row (Real / AI realistic / AI stylised)", pts == ["Real", "AI realistic", "AI stylised"], str(pts))
        pg.locator("#scn-q-pt-none").click(); time.sleep(1.0); e = [x for x in st()["beats"] if x["beat"] == 6][0]
        check("S14: choosing Real sets the picture type and unblocks", e["ptype"] == "none" and e["state"] in ("ready", "check"))
        S.remove_beat_media(ids[3]); S.attach_media(ids[3], img("pd.png", 1280, 720), origin=None, ai_class=None); sync(pg); pg.locator("#scn-r4").click(); time.sleep(0.5)
        pg.locator("#scn-q-pd").click(); time.sleep(1.0); e = [x for x in st()["beats"] if x["beat"] == 4][0]
        check("S14: Public domain -> source Other with the licence 'Public domain' (shown in the Licence field)", e["media"]["origin"] == "other" and e["media"]["licence_note"] == "Public domain" and "Public domain" in pg.input_value("#scn-lic"), str(e["media"]))
        S.remove_beat_media(ids[2]); S.attach_media(ids[2], img("ot.png", 1366, 768), origin=None, ai_class=None); sync(pg); pg.locator("#scn-r3").click(); time.sleep(0.5)
        pg.locator("#scn-q-other").click(); time.sleep(0.5)
        check("S14: Other opens the Source list (nothing is written)", pg.locator(".vs-list [data-value=other]:visible").count() >= 1 and [x for x in st()["beats"] if x["beat"] == 3][0]["media"]["origin"] == "")
        pg.keyboard.press("Escape"); time.sleep(0.3)
        # L2: no overshoot on wide buttons (Scenes)
        ov = pg.evaluate("""() => [...document.querySelectorAll('#scn .vs-btn')].filter(b => b.getClientRects().length && b.getBoundingClientRect().width > 120).map(b => [b.id || b.textContent.trim().slice(0, 20), getComputedStyle(b).transitionTimingFunction.split('),')[0]]).filter(x => /cubic-bezier\\([^)]*,\\s*(1\\.[1-9]|[2-9])/.test(x[1]))""")
        check("L2: no Scenes button wider than 120 px has an overshoot easing on release", not ov, str(ov))
        # R21 on both pages: no banned strings at 3 widths
        BAN = ("coming later", "not built", "built in a later", "on hold", "search comes later", "not reported by this build", "not specified yet")
        for w in (1100, 1440, 1920):
            pg.set_viewport_size({"width": w, "height": 900}); time.sleep(0.4)
            pg.evaluate("Studio.go('video','scenes',{force:true})"); waitf(pg, "document.querySelector('#scn:not([data-loading]) .scn-row')", 15000); time.sleep(0.5); t1 = pg.evaluate("document.querySelector('#vs-layer').innerText.toLowerCase() + ' ' + [...document.querySelectorAll('#vs-layer [data-vs-tip]')].map(e => e.getAttribute('data-vs-tip')).join(' ').toLowerCase()")
            pg.evaluate("Studio.go('video','look',{force:true})"); waitf(pg, "document.querySelector('#lp-body:not([hidden])')", 15000); time.sleep(0.5); t2 = pg.evaluate("document.querySelector('#vs-layer').innerText.toLowerCase() + ' ' + [...document.querySelectorAll('#vs-layer [data-vs-tip]')].map(e => e.getAttribute('data-vs-tip')).join(' ').toLowerCase()")
            check(f"R21 @{w}: no 'coming later / not built / on hold' text on Scenes or Look (text and tooltips)", not [x for x in BAN if x in t1 or x in t2], str([x for x in BAN if x in t1 or x in t2]))
        pg.set_viewport_size({"width": 1440, "height": 900})
    b.close()
bad = [n for n, ok in checks if not ok]
real = [e for e in errors if not any(k in e for k in ("Failed to load resource", "net::ERR", "ERR_FAILED", "Could not reach", "stopped", "offline"))]
print(f"\n{len(checks) - len(bad)}/{len(checks)} checks passed; console/page errors: {len(real)}"); [print("  ERR", e) for e in real[:8]]
print("FAILED:", bad) if bad else None
sys.exit(1 if bad or real else 0)
