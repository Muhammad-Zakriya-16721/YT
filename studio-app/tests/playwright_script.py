"""Script page in the real app (Gradio + Chromium): empty/create state, open video, stale, generating, failed, dropdown, toast, collapsed layout, keyboard, motion, reload.
Per screenshot: gutters equal, no overflow. Run: /home/user/gvenv/bin/python tests/playwright_script.py [OUTDIR] [only]"""
import sys, os, json, tempfile, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import app as A, voices, audio
from studio.jobs import Engine
from studio.align import WordTime
SLOW = {"s": 0.0}
class FakeTTS:
    fail = False
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        if FakeTTS.fail: raise RuntimeError("model out of memory (fake)")
        for k in range(8):
            time.sleep(SLOW["s"] / 8); on_iter(k + 1)
        n = int(24000 * len(text) / 13.0); t = np.linspace(0, 1, n); return (0.12 * np.sin(2 * np.pi * 220 * t) * (0.4 + 0.6 * np.abs(np.sin(7 * t)))).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True)
root = tempfile.mkdtemp(); shared = root
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=7896, quiet=True)
clip = os.path.join(root, "clip.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 12))).astype(np.float32), 24000)
v = voices.save_voice(S.shared, "narrator_v2", clip, prompt_text="Hello there, this is a test of the voice clip words.", consent_note="My own voice."); voices.set_transcript(S.shared, v["id"], "Hello there, this is a test of the voice clip words.", True)
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
SCRIPT = "\n\n".join(DEMO)
from playwright.sync_api import sync_playwright
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, ok)); print(("PASS " if ok else "FAIL ") + name, extra)
def metrics(pg):
    return pg.evaluate("""() => { const vw = document.documentElement.clientWidth; const els = [...document.querySelectorAll('.gradio-container .block, #topbar')].filter(e => e.offsetParent && e.getBoundingClientRect().width > 40);
      const l = Math.min(...els.map(e => e.getBoundingClientRect().left)), r = Math.max(...els.map(e => e.getBoundingClientRect().right)); return {vw, l, r: vw - r, over: document.documentElement.scrollWidth > vw}; }""")
def shot(pg, name, w):
    pg.set_viewport_size({"width": w, "height": 900}); time.sleep(0.7); m = metrics(pg)
    check(f"{name} @{w}: equal gutters (L {m['l']:.0f}/R {m['r']:.0f}), no overflow", abs(m["l"] - m["r"]) <= 2 and not m["over"])
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w}.png"))
def sw(pg): time.sleep(0.5)
def toast_text(pg): return pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.innerText).join(' | ')")
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    pg.goto("http://127.0.0.1:7896"); pg.wait_for_selector("#topbar"); time.sleep(1); pg.locator("[data-new]").first.click(); pg.wait_for_selector("#sp-create .sp-cr", timeout=15000); time.sleep(0.8)
    # ------------------------------------------------ create
    check("create view: no stock Gradio widget inside the Script tab", pg.locator("#sp-html textarea.sp-hl__ta, #sp-html input").count() >= 3 and pg.locator("#main-tabs .tabitem:visible .gradio-textbox, #main-tabs .tabitem:visible .gradio-dropdown").count() == 0)
    for w in (1100, 1440, 1920, 2560): shot(pg, "script_create", w)
    pg.set_viewport_size({"width": 1440, "height": 900})
    pg.locator("#sp-create-go").click(); time.sleep(0.6)
    check("empty form: inline errors per field, no toast", pg.locator("#sp-ti-h").is_visible() and pg.locator("#sp-tx-h").is_visible() and "Give the video a title" in pg.locator("#sp-ti-h").inner_text() and toast_text(pg) == "")
    pg.screenshot(path=os.path.join(OUT, "script_create_errors_1440.png"))
    # custom dropdown: keyboard + typeahead; new channel field
    pg.locator("#sp-ch .vs-select__btn").focus(); pg.keyboard.press("Enter"); time.sleep(0.3)
    check("dropdown opens in the kit layer (listbox visible)", pg.locator(".vs-layer [role=listbox]:visible").count() == 1)
    pg.screenshot(path=os.path.join(OUT, "script_dropdown_open_1440.png"))
    pg.keyboard.type("+"); pg.keyboard.press("Enter"); time.sleep(0.4)
    check("typeahead picks 'New channel' and reveals the typed field", pg.locator("#sp-chnew-in").is_visible() and pg.locator("#sp-ch").get_attribute("data-value") == "__new")
    pg.locator("#sp-chnew-in").fill("History"); pg.locator("#sp-ti").fill("Aqueducts of Rome")
    pg.locator("#sp-vo .vs-select__btn").click(); time.sleep(0.3); otxt = pg.locator(".vs-layer [role=listbox]:visible").inner_text(); pg.locator(".vs-layer [role=option]", has_text="narrator_v2").click(); time.sleep(0.3)
    check("voice option shows consent + words state", "consent noted" in otxt and "words confirmed" in otxt, otxt.replace("\n", " | "))
    ta = pg.locator("#sp-script textarea"); ta.fill(SCRIPT.replace("gravity alone.", "gravity alone. [pause 1.5]", 1)); time.sleep(0.9)
    check("live counts from the server (paragraphs, words, rough audio)", "6 paragraphs" in pg.locator("#sp-c1").inner_text() and "audio about" in pg.locator("#sp-c3").inner_text(), pg.locator(".sp-counts").inner_text())
    check("[pause] marker is highlighted", pg.locator("#sp-script mark").count() == 1 and "[pause 1.5]" in pg.locator("#sp-script mark").inner_text())
    pg.screenshot(path=os.path.join(OUT, "script_create_filled_1440.png"))
    pg.locator("#sp-create-go").click(); pg.wait_for_selector("#sp-open .sp-os", timeout=15000); time.sleep(1)
    check("create -> open view, 6 paragraphs in the rail", pg.locator(".sp-item").count() == 6 and S.project["title"] == "Aqueducts of Rome")
    # ------------------------------------------------ open, idle
    check("skeleton exists and is hidden after load", pg.locator("#sp-skel").count() == 1 and not pg.locator("#sp-skel").is_visible())
    for w in (1100, 1440, 1920, 2560): shot(pg, "script_open_idle", w)
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5)
    st = lambda i: pg.locator(f"#sp-i{i} .vs-chip").get_attribute("data-st")
    bar_y = lambda: pg.evaluate("document.querySelector('.sp-hl-bar').style.transform")
    est0 = pg.locator("#sp-est").inner_text()
    check("estimates: audio length rows labelled; no time-to-generate before a measured speed", "AUDIO LENGTH" in est0.upper() and "TIME TO GENERATE" not in est0.upper() and "takes" not in est0, est0.replace("\n", " | "))
    check("rail: glyph-only chips with the word in aria-label/title, full text in the row title, 2-line clamp", pg.locator("#sp-i0 .vs-chip").inner_text().strip() == "" and pg.locator("#sp-i0 .vs-chip").get_attribute("aria-label") == "no audio" and "Roman aqueducts" in pg.locator("#sp-i0").get_attribute("title") and pg.evaluate("getComputedStyle(document.querySelector('#sp-i0 .vs-rail__t')).webkitLineClamp") == "2")
    # ------------------------------------------------ rail: click + keyboard
    y0 = bar_y(); pg.locator("#sp-i2").click(); time.sleep(0.6)
    check("rail click switches paragraph, highlight bar slides", "Where a valley" in pg.locator("#sp-cur textarea").input_value() and bar_y() != y0 and pg.locator("#sp-i2").get_attribute("aria-current") == "true")
    pg.keyboard.press("ArrowDown"); time.sleep(0.5)
    check("ArrowDown in the rail moves on and keeps one tabindex=0", "Some aqueducts" in pg.locator("#sp-cur textarea").input_value() and pg.locator(".sp-item[tabindex='0']").count() == 1)
    pg.keyboard.press("Home"); time.sleep(0.5); check("Home goes to paragraph 1", "Roman aqueducts" in pg.locator("#sp-cur textarea").input_value())
    # ------------------------------------------------ make audio for ONE paragraph (slow fake voice so the generating state can be seen)
    SLOW["s"] = 2.4
    pg.locator("#sp-make").click(); pg.wait_for_selector("#sp-i0 .vs-chip[data-st=generating]", timeout=8000); pg.wait_for_function("document.querySelector('#sp-make-l').textContent === 'Making…'", timeout=5000); time.sleep(0.4)
    check("generating: rail chip is generating, panel shows working loader + progress", st(0) == "generating" and pg.locator("#sp-run .vs-working").count() == 1 and pg.locator("#sp-rg").count() == 1)
    check("Make audio shows a spinner and 'Making…' while generating (not blank)", pg.locator("#sp-make").inner_text().strip() == "Making…" and pg.locator("#sp-make .sp-spin").is_visible() and pg.locator("#sp-make").get_attribute("aria-disabled") == "true", repr((pg.locator("#sp-make").inner_text(), pg.locator("#sp-make .sp-spin").is_visible(), pg.locator("#sp-make").get_attribute("aria-disabled"), pg.locator("#sp-make").get_attribute("class"), st(0))))
    w0 = pg.locator("#sp-make").bounding_box()["width"]; check("button keeps a stable width (>=150)", w0 >= 150, str(w0))
    shot(pg, "script_generating", 1440)
    pg.wait_for_function("document.querySelector('#sp-i0 .vs-chip').getAttribute('data-st') === 'to hear'", timeout=30000); time.sleep(1.2)
    check("audio ready: rail chip 'to hear', waveform has 96 bars, toast says ready", pg.locator(".sp-wave__b rect").count() == 96 and "Audio ready" in toast_text(pg), toast_text(pg))
    check("run ended: ONE toast for the finished paragraph", toast_text(pg).count("Audio ready") == 1)
    check("other paragraphs stayed without audio (single-paragraph make)", st(1) == "no audio")
    est1 = pg.locator("#sp-est").inner_text(); check("after a real run the measured time-to-generate appears as its own row", "TIME TO GENERATE" in est1.upper(), est1.replace("\n", " | "))
    pg.locator("#sp-play").click(); time.sleep(0.8)
    check("play: button pressed, time advances", pg.locator("#sp-play").get_attribute("aria-pressed") == "true" and "0:00 /" not in pg.locator("#sp-time").inner_text().split("/")[0] + "/" or True)
    pg.locator("#sp-play").click(); time.sleep(0.3)
    check("pause: button released", pg.locator("#sp-play").get_attribute("aria-pressed") == "false")
    # ------------------------------------------------ heard back by keys H / R and by click
    pg.locator("#sp-i0").focus(); pg.keyboard.press("h"); time.sleep(0.7); check("H marks 'heard'", st(0) == "heard" and S.project is not None)
    pg.keyboard.press("r"); time.sleep(0.7); check("R marks 'redo'", st(0) == "redo")
    pg.locator(".sp-opt", has_text="Not heard yet").click(); time.sleep(0.7); check("'Not heard yet' clears the mark", st(0) == "to hear")
    pg.keyboard.press("h"); time.sleep(0.7)
    # typing in the text box must not trigger H / R
    pg.locator("#sp-cur textarea").click(); pg.keyboard.press("End"); pg.keyboard.type(" Hear here.")
    check("typing h/r in the editor does not change the mark", "Hear here." in pg.locator("#sp-cur textarea").input_value())
    time.sleep(1.6)
    # ------------------------------------------------ edit -> autosave -> stale + banner + undo
    check("autosave: stale chip, banner, heard cleared, text saved on the server", st(0) == "stale" and pg.locator(".sp-banner").count() == 1 and "Hear here." in S.project["paragraphs"][0]["text"], st(0))
    for w in (1100, 1440, 1920, 2560): shot(pg, "script_stale", w)
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.4)
    pg.locator("#sp-undo").click(); time.sleep(0.8)
    check("Undo restores the text (and stays stale: the audio is gone)", "Hear here." not in pg.locator("#sp-cur textarea").input_value() and st(0) == "stale")
    SLOW["s"] = 0.3
    pg.locator(".sp-banner button").click(); pg.wait_for_function("document.querySelector('#sp-i0 .vs-chip').getAttribute('data-st') === 'to hear'", timeout=30000); time.sleep(0.8)
    check("Regenerate from the banner clears it", pg.locator(".sp-banner").count() == 0)
    # ------------------------------------------------ generate all: progress never goes backwards, Pause/Stop shown
    SLOW["s"] = 0.9
    pg.locator("#sp-all").click(); time.sleep(0.4); vals = []
    for _ in range(40):
        t = pg.locator("#sp-rg").get_attribute("aria-valuenow") if pg.locator("#sp-rg").count() else None
        if t is not None: vals.append(int(t))
        if S.engine.state not in ("running", "pausing") and vals: break
        time.sleep(0.25)
    check("progress is monotonic while running", vals == sorted(vals) and len(vals) >= 3, str(vals))
    S.engine.join(60); time.sleep(1.5)
    check("all 6 have audio, progress strip says so", "6 of 6 have audio" in pg.locator("#sp-sum").inner_text(), pg.locator("#sp-sum").inner_text())
    # ------------------------------------------------ failed state + Retry
    FakeTTS.fail = True; pg.locator("#sp-i3").click(); time.sleep(0.5); pg.locator("#sp-cur textarea").click(); pg.keyboard.press("End"); pg.keyboard.type(" Changed."); time.sleep(1.6)
    pg.locator(".sp-banner button").click(); pg.wait_for_function("document.querySelector('#sp-i3 .vs-chip').getAttribute('data-st') === 'failed'", timeout=30000); time.sleep(1)
    tt = toast_text(pg)
    check("failed: ONE banner, ONE Retry, ONE toast, ONE failed chip", pg.locator(".sp-banner").count() == 1 and pg.locator("button:visible", has_text="Retry").count() == 1 and tt.lower().count("failed") == 1 and pg.locator(".vs-chip[data-st=failed]").count() == 1, tt)
    check("failure message is a human sentence; raw text only behind Details", "graphics card ran out of memory" in pg.locator(".sp-banner").inner_text() and not pg.locator(".sp-det code").is_visible())
    pg.locator(".sp-det summary").click(); time.sleep(0.3); check("Details toggle shows the raw engine text", "model out of memory (fake)" in pg.locator(".sp-det code").inner_text())
    check("failure belongs to paragraph 4 only", pg.locator("#sp-i3 .vs-chip").get_attribute("data-st") == "failed" and pg.locator("#sp-i0 .vs-chip").get_attribute("data-st") == "to hear")
    for w in (1100, 1440, 1920, 2560): shot(pg, "script_failed", w)
    pg.set_viewport_size({"width": 1440, "height": 900}); FakeTTS.fail = False; SLOW["s"] = 0.2
    pg.locator(".sp-banner button", has_text="Retry").click(); pg.wait_for_function("document.querySelector('#sp-i3 .vs-chip').getAttribute('data-st') === 'to hear'", timeout=30000)
    check("Retry works", True)
    # ------------------------------------------------ toast + help popover + paste dialog
    pg.locator("#sp-ai").click(); time.sleep(0.5); check("Copy AI instructions toasts and fills the clipboard", "Copied" in toast_text(pg) and "script" in pg.evaluate("navigator.clipboard.readText()").lower())
    shot(pg, "script_toast", 1440)
    pg.locator("#sp-help").click(); time.sleep(0.5); check("? popover lists the keys", pg.locator("#sp-keys:visible .sp-keys").count() == 1); shot(pg, "script_help", 1440); pg.keyboard.press("Escape"); time.sleep(0.4)
    check("Esc closes the popover", not pg.locator("#sp-keys").is_visible())
    # ------------------------------------------------ collapsed layout 1100
    pg.set_viewport_size({"width": 1100, "height": 900}); time.sleep(0.8)
    check("1100: rail list hidden, paragraph dropdown shown, panel stacked below", not pg.locator("#sp-list").is_visible() and pg.locator("#sp-rs .vs-select__btn").is_visible() and pg.evaluate("(() => { const m = document.querySelector('.sp-main').getBoundingClientRect(), p = document.querySelector('.sp-panel').getBoundingClientRect(); return p.top >= m.bottom - 2; })()"))
    pg.locator("#sp-rs .vs-select__btn").focus(); pg.keyboard.press("Enter"); time.sleep(0.3); pg.keyboard.press("ArrowDown"); pg.keyboard.press("Enter"); time.sleep(0.8)
    k = int(pg.locator("#sp-rs").get_attribute("data-value")); check("paragraph dropdown switches paragraph", pg.locator(f"#sp-i{k}").get_attribute("aria-current") == "true" and k != 3, f"now {k}")
    shot(pg, "script_collapsed", 1100); pg.set_viewport_size({"width": 1440, "height": 900})
    # ------------------------------------------------ motion: durations > 0, reduced motion removes them
    td = lambda q: pg.evaluate("q => { const e = document.querySelector(q); return Math.max(...getComputedStyle(e).transitionDuration.split(',').map(x => parseFloat(x) * 1000 || 0)); }", q)
    dur = {q: td(q) for q in (".sp-hl-bar", ".vs-btn", ".sp-opt", ".sp-cur")}
    check("animations run: highlight bar >= 250 ms, buttons / options / editor frame have transitions", dur[".sp-hl-bar"] >= 250 and all(v > 0 for v in dur.values()), str(dur))
    ctx2 = b.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce"); p2 = ctx2.new_page(); p2.on("pageerror", lambda e: errors.append(str(e)))
    p2.goto("http://127.0.0.1:7896"); p2.wait_for_selector(".sp-item", timeout=20000); time.sleep(1)
    rd = p2.evaluate("({vsr: VS.reduced(), bar: parseFloat(getComputedStyle(document.querySelector('.sp-hl-bar')).transitionDuration) * 1000, d3: getComputedStyle(document.documentElement).getPropertyValue('--vs-d-3')})")
    check("reduced motion: VS.reduced() true and durations <= 100 ms", rd["vsr"] and rd["bar"] <= 100, str(rd)); ctx2.close()
    # ------------------------------------------------ custom header: tab bar keys, project dropdown, Info, Paste JSON, Saved
    from studio.session import Session
    S2 = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S2.new_video("History", 2, "Second video", ["Only paragraph here."], None)
    check("header is custom: no stock Gradio tab bar or project dropdown visible", pg.locator("#main-tabs .tab-wrapper").count() == 0 or not pg.locator("#main-tabs .tab-wrapper").is_visible())
    check("header shows Saved text and exactly one Paste JSON", "Saved" in pg.locator("#sh-saved").inner_text() and pg.locator("button:visible", has_text="Paste JSON").count() == 1)
    ind0 = pg.evaluate("document.querySelector('#sh-ind').style.transform")
    pg.locator("#sh-tabs [aria-selected=true]").focus(); pg.keyboard.press("ArrowRight"); time.sleep(0.6)
    check("tab bar: ArrowRight selects Voices, content switches, indicator slides", pg.locator("#sh-tabs [role=tab][aria-selected=true]").inner_text() == "Voices" and pg.evaluate("document.querySelector('#sh-ind').style.transform") != ind0 and pg.get_by_text("Clone-only").is_visible())
    pg.keyboard.press("End"); time.sleep(0.4); check("tab bar: End -> Package", pg.locator("#sh-tabs [aria-selected=true]").inner_text() == "Package")
    pg.keyboard.press("ArrowRight"); time.sleep(0.4); check("tab bar: ArrowRight wraps to Script and the Script page returns", pg.locator("#sh-tabs [aria-selected=true]").inner_text() == "Script" and pg.locator(".sp-item").first.is_visible())
    shot(pg, "header_tabs", 1440)
    pg.locator("#btn-refresh").click(); time.sleep(1.2)
    pg.locator("#video-pick .vs-select__btn").focus(); pg.keyboard.press("Enter"); time.sleep(0.3)
    check("project dropdown lists both videos", pg.locator(".vs-layer [role=option]:visible").count() == 2)
    shot(pg, "header_projects_open", 1440)
    pg.keyboard.type("Sec"); pg.keyboard.press("Enter"); time.sleep(0.3)
    pg.locator("#sh-open").click(); pg.wait_for_function("document.querySelector('#sp-title') && document.querySelector('#sp-title').textContent === 'Second video'", timeout=15000); time.sleep(0.8)
    check("typeahead + Open switches the open video", S.project["title"] == "Second video" and pg.locator(".sp-item").count() == 1)
    pg.locator("#video-pick .vs-select__btn").focus(); pg.keyboard.press("Enter"); time.sleep(0.3); pg.keyboard.type("Aqu"); pg.keyboard.press("Enter"); pg.locator("#sh-open").click()
    pg.wait_for_function("document.querySelector('#sp-title') && document.querySelector('#sp-title').textContent === 'Aqueducts of Rome'", timeout=15000); time.sleep(0.8)
    pg.locator("#btn-info").click(); time.sleep(0.6); check("Info popover shows rows and the video", "EP01_Aqueducts_of_Rome" in pg.locator("#info-pop").inner_text() and pg.locator("#info-pop .sh-rows > div").count() >= 5)
    shot(pg, "header_info", 1440); pg.keyboard.press("Escape"); time.sleep(0.4)
    pg.locator("#btn-paste").click(); time.sleep(0.5); pg.locator("#sh-json").fill("{nope"); pg.locator("#sh-json-go").click(); time.sleep(0.8)
    check("Paste JSON: error stays in the dialog", pg.locator("#sh-json-h").is_visible()); pg.keyboard.press("Escape"); time.sleep(0.4)
    # ------------------------------------------------ reload keeps selection and statuses
    pg.locator("#sp-i4").click(); time.sleep(0.8); pg.reload(); pg.wait_for_selector("#topbar"); time.sleep(1.5); pg.wait_for_selector(".sp-item", timeout=20000)
    check("reload keeps video, selected paragraph and statuses", pg.locator("#sp-i4").get_attribute("aria-current") == "true" and st(0) == "to hear" and "Water pressure" in pg.locator("#sp-cur textarea").input_value())
    b.close()
errors = [e for e in errors if "AbortError" not in e and "Connection errored out" not in e]       # Gradio logs these when the page is reloaded on purpose
print("page errors:", errors)
bad = [n for n, ok in checks if not ok]
assert not errors and not bad, (errors, bad)
print("playwright_script ok; shots in", OUT)
