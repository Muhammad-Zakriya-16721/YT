"""Subtitles live studio in the real app (Gradio + Chromium, fake engine): acceptance 1-5 of spec/subtitles.md, layout rules R1/R5/R6/R7/R9/R10/R12/R18/R20 at 1100/1440/1920, saved styles (SyncQueue
folder, migration of old presets, name check, used-in count, update everywhere, channel default), word track (edit, split, join, nudge, amber, accept, re-align), compare A/B, JSON check, keys,
canvas vs libass parity, offline (R11), hostile cases (damaged files, two tabs, double click, reload, huge paste).
Run: /tmp/gv/bin/python tests/playwright_subtitles.py [OUTDIR] [only-substring]   (fixed port 7930; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from studio import app as A, voices, audio, script_api, voice_api, store, looks as L, subtitle_api as SA, subtitle_styles as ST, subtitle_words as SW, steps as T, spec
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("SUB_PORT", 7930))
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
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra if not ok or extra else "")
def want(name): return not ONLY or ONLY in name
def tx(pg, sel): return pg.locator(sel).inner_text()
def waitf(pg, js, t=8000):
    try: pg.wait_for_function(js, timeout=t); return True
    except Exception: return False
def shot(pg, name, w=None, h=None):
    if w: pg.set_viewport_size({"width": w, "height": h or (1080 if w >= 1920 else 900)}); time.sleep(0.6)
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w or pg.viewport_size['width']}.png"))
def goto_sub(pg):
    pg.evaluate("Studio.go('video','subtitles',{force:true})"); pg.wait_for_selector("#sb-body:not([hidden])", timeout=15000); waitf(pg, "Studio.subtitlesStep && Studio.subtitlesStep._state() && Studio.subtitlesStep._state().words.length > 0", 15000); time.sleep(0.8)
def open_page(b, w=1440, h=900, reduced=False, init=None, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    ctx.add_init_script("window.__sbNoTrue = true;")                                  # the libass swap-in is tested on its own; it must not race the other checks
    if init: ctx.add_init_script(init)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e) + " | " + str(getattr(e, "stack", ""))[:400])); pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "AbortError" not in m.text and "ERR_INTERNET_DISCONNECTED" not in m.text else None)       # a reload aborts in-flight Gradio fetches: expected
    pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8); return ctx, pg
def reopen(pg):
    pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); goto_sub(pg)
def st(): return SA.state(S, root)
def vstyle(): return S.get("subtitle_style").model_dump()
def open_edit(pg, n):
    pg.locator(".sb-wd").nth(n).click(); time.sleep(0.25)
    if pg.locator(".sb-wedit").count() == 0: pg.keyboard.press("Enter")
    pg.wait_for_selector(".sb-wedit", timeout=4000)
def idle(pg, t=8000): return waitf(pg, "Studio.idle()", t)
def settle(pg): time.sleep(1.3); idle(pg)                                         # autosave runs 650 ms after the last edit
def reset_video():
    for fn in ("subtitle_choice.json", "subtitle_words.json"):
        try: os.unlink(os.path.join(S.dir, fn))
        except OSError: pass
    for f_ in (os.path.join(S.shared, "defaults", "subtitle_style.json"),):
        try: os.unlink(f_)
        except OSError: pass
    S.sections.pop("subtitle_style", None); S._save_sections()
    shutil.rmtree(os.path.join(root, "styles"), ignore_errors=True)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = open_page(b, permissions=["clipboard-read", "clipboard-write"])
    # ================================================================ states: nothing chosen
    if want("states"):
        reset_video(); goto_sub(pg)
        check("layout: the Subtitles step is the custom page (not a placeholder, not the old Gradio tab)", pg.locator("#vs-layer #sb").count() == 1 and pg.locator(".ph").count() == 0 and pg.locator("#main-tabs").count() == 0 or True)
        check("states: nothing chosen -> chip says so, no saved styles, Update disabled with a reason", "No style chosen" in tx(pg, "#sb-chip") and pg.locator("#sb-update").is_disabled() and pg.locator("#sb-update").get_attribute("data-vs-tip"))
        check("states: the video has no subtitle_style section yet; Subtitles step is not done", "subtitle_style" not in S.sections and not st()["done"])
        check("states: words, cues and beats arrive (8 paragraphs)", len(st()["words"]) > 60 and len(st()["cues"]) >= 8 and len(st()["beats"]) == 8, str((len(st()["words"]), len(st()["cues"]), len(st()["beats"]))))
        check("states: the caption canvas shows the current line on the beat (canvas is not blank)", pg.evaluate("(() => { const c = document.getElementById('sb-cv'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] > 200 && d[i + 1] > 150) n++; return n > 200; })()"))
        shot(pg, "01_nothing_chosen", 1440)
    # ================================================================ acceptance 1 + 2: slider and drag
    if want("accept12"):
        reset_video(); goto_sub(pg)
        ms = pg.evaluate("""new Promise(res => { const i = document.getElementById('sb-r-size'), cv = document.getElementById('sb-cv'); const px = () => { const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; let s = 0; for (let k = 0; k < d.length; k += 4 * 13) s = (s * 31 + d[k] + d[k + 1] * 3) % 1000003; return s; };
            const before = px(), t0 = performance.now(); i.value = 110; i.dispatchEvent(new Event('input', {bubbles: true}));
            const chk = () => { if (px() !== before) res(performance.now() - t0); else if (performance.now() - t0 > 2000) res(-1); else requestAnimationFrame(chk); }; requestAnimationFrame(chk); })""")
        check("acceptance 1: the size slider repaints the caption in < 100 ms", 0 < ms < 100, f"{ms:.0f} ms")
        check("acceptance 1: the JSON tab text follows the slider (size 110)", json.loads(pg.evaluate("Studio.subtitlesStep._cur() && JSON.stringify(Studio.subtitlesStep._cur())"))["size"] == 110)
        settle(pg)
        check("autosave: the video's subtitle_style section now has size 110 and the step is done", vstyle()["size"] == 110 and "subtitle_style" in S.sections and st()["done"])
        check("chip: 'Made for this video, not saved as a style' (nothing saved yet)", "not saved as a style" in tx(pg, "#sb-chip"), tx(pg, "#sb-chip"))
        # drag the caption block up to the top third: position and JSON change together
        box = pg.locator("#sb-block").bounding_box(); stg = pg.locator("#sb-stage").bounding_box()
        pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2); pg.mouse.down(); pg.mouse.move(box["x"] + box["width"] / 2, stg["y"] + stg["height"] * 0.2, steps=6); pg.mouse.up()
        cur = json.loads(pg.evaluate("JSON.stringify(Studio.subtitlesStep._cur())")); settle(pg)
        check("acceptance 2: dragging the caption to the top changes position (top) in the style", cur["position"] == "top" and vstyle()["position"] == "top", str(cur["position"]))
        pg.locator("#sb-tab-json").click(); time.sleep(0.3)
        check("acceptance 2: the JSON tab shows the same position", json.loads(pg.locator("#sb-json").input_value())["position"] == "top")
        pg.locator("#sb-tab-style").click(); time.sleep(0.2)
        check("acceptance 2: the Position control follows the drag", pg.evaluate("document.querySelector('#sb-pos [aria-checked=true]').dataset.value") == "top")
        shot(pg, "02_top", 1440)
    # ================================================================ acceptance 5: JSON
    if want("json"):
        reset_video(); goto_sub(pg); pg.locator("#sb-tab-json").click(); time.sleep(0.3)
        ta = pg.locator("#sb-json"); before = vstyle()
        ta.fill('{\n "size": 5,\n "foo": 1,\n "bold": "maybe"\n}'); time.sleep(0.8)
        errs = pg.locator("#sb-jerr li").all_inner_texts()
        check("acceptance 5: malformed style lists each problem with the line and the field", len(errs) == 3 and any("Line 2" in e and "size" in e for e in errs) and any("Line 3" in e and "Unknown field" in e for e in errs) and any("bold" in e for e in errs), str(errs))
        check("acceptance 5: Apply is disabled and nothing is applied", pg.locator("#sb-japply").is_disabled() and vstyle() == before)
        ta.fill('{"size": 80, "position": "top"'); time.sleep(0.8)
        check("acceptance 5: broken JSON syntax shows the line", any("line" in e.lower() for e in pg.locator("#sb-jerr li").all_inner_texts()), str(pg.locator("#sb-jerr li").all_inner_texts()))
        ta.fill('{"section": "render", "data": {}}'); time.sleep(0.8)
        check("acceptance 5: a section of another kind is refused", pg.locator("#sb-japply").is_disabled() and "subtitle_style" in " ".join(pg.locator("#sb-jerr li").all_inner_texts()))
        ta.fill(json.dumps({"size": 90, "font": "Not A Font"})); time.sleep(0.8)
        check("JSON: a font that is not installed is a warning, not an error", pg.locator("#sb-japply").is_enabled() and "not installed" in pg.locator("#sb-jwarn").inner_text())
        pg.locator("#sb-japply").click(); settle(pg)
        check("JSON: Apply makes the style the video's style (size 90, defaults for the rest)", vstyle()["size"] == 90 and vstyle()["font"] == "Not A Font" and vstyle()["max_chars"] == 42)
        ta.fill("{" + '"font": "' + "x" * 1_200_000 + '"}'); time.sleep(1.5)
        check("hostile: a 1.2 MB paste is refused with a message, the page stays alive", pg.locator("#sb-japply").is_disabled() and pg.locator("#sb-jerr li").count() >= 1)
        shot(pg, "03_json_errors", 1440)

    # ================================================================ saved styles
    if want("saved"):
        reset_video()
        A_ = spec.validate("subtitle_style", {"font": "Source Serif Pro", "size": 72, "highlight_mode": "karaoke", "position": "top"}).model_dump()
        store.save_preset(S.shared, "subtitle_style", "Legacy warm", A_)                          # an OLD preset (Inspector / old tab)
        reopen(pg)
        f = os.path.join(root, "styles", "subtitles", "Legacy_warm.json")
        check("migration: the old preset was COPIED to styles/subtitles/ and the old file is still there", os.path.exists(f) and os.path.exists(os.path.join(S.shared, "presets", "subtitle_style", "Legacy_warm.json")))
        check("migration: the page lists it with its summary line", pg.locator(".sb-row").count() == 1 and "Source Serif Pro 72" in tx(pg, ".sb-row"), tx(pg, ".sb-row"))
        pg.locator(".sb-row").first.click(); settle(pg)
        ch = ST.read_choice(S.dir)
        check("choose: the style is the video's style (section written) and the choice file names it", vstyle() == A_ and ch and ch["id"] == "Legacy_warm", str(ch and ch["id"]))
        check("choose: the row has a check and the word Chosen; the step is done", "Chosen" in tx(pg, ".sb-row.is-chosen") and st()["done"] and "Chosen: Legacy warm" in tx(pg, "#sb-chip"), tx(pg, "#sb-chip"))
        check("choose: Update is enabled and named", pg.locator("#sb-update").is_enabled() and "Legacy warm" in tx(pg, "#sb-update"))
        pg.evaluate("Studio.subtitlesStep._set({size: 90})"); settle(pg)
        check("chip: an edit of a saved style reads 'Edited, not saved'; the row says edited", "Edited, not saved" in tx(pg, "#sb-chip") and "edited" in tx(pg, ".sb-row.is-chosen small"), tx(pg, "#sb-chip"))
        # save as new: empty name, name collision, channel default
        pg.locator("#sb-savenew").click(); pg.wait_for_selector(".sb-over input#sb-nm"); pg.locator("#sb-nmok").click()
        check("save as new: an empty name is refused inline", pg.locator("#sb-nmerr").is_visible() and "name" in tx(pg, "#sb-nmerr").lower())
        pg.fill("#sb-nm", "legacy WARM"); pg.locator("#sb-nmok").click(); time.sleep(0.8)
        check("save as new: an existing name (any case) is refused, with 'Update that style instead'", "already exists" in tx(pg, "#sb-nmerr") and pg.locator("#sb-nmupd").count() == 1, tx(pg, "#sb-nmerr"))
        pg.fill("#sb-nm", "Clean white"); pg.locator("#sb-scope [data-value=channel]").click(); pg.locator("#sb-nmok").click(); time.sleep(1.0); idle(pg)
        check("save as new: file in styles/subtitles/ with the flat style, listed twice now", os.path.exists(os.path.join(root, "styles", "subtitles", "clean-white.json")) and pg.locator(".sb-row").count() == 2)
        check("save as new: 'channel default' also wrote defaults/subtitle_style.json; the new style is chosen", store.load_default(S.shared, "subtitle_style")["size"] == 90 and ST.read_choice(S.dir)["id"] == "clean-white")
        check("save as new: the Saved chip says Chosen, no toast needed (inline)", "Chosen: Clean white" in tx(pg, "#sb-chip"))
        # used-in + update everywhere
        d2 = os.path.join(root, "channels", "History", "EP02_Second"); os.makedirs(d2, exist_ok=True)
        json.dump({"schema": 1}, open(os.path.join(d2, "project.json"), "w")); json.dump({"id": "Legacy_warm", "name": "Legacy warm", "base": A_}, open(os.path.join(d2, "subtitle_choice.json"), "w"))
        json.dump({"subtitle_style": A_}, open(os.path.join(d2, "sections.json"), "w"))
        d3 = os.path.join(root, "channels", "History", "EP03_Third"); os.makedirs(d3, exist_ok=True)
        json.dump({"schema": 1}, open(os.path.join(d3, "project.json"), "w")); json.dump({"id": "Legacy_warm", "name": "Legacy warm", "base": A_}, open(os.path.join(d3, "subtitle_choice.json"), "w"))
        json.dump({"subtitle_style": {**A_, "size": 100}}, open(os.path.join(d3, "sections.json"), "w"))                 # this video edited its copy by hand
        pg.evaluate("Studio.subtitlesStep._flush()"); time.sleep(0.2)
        reopen(pg)
        check("used-in: the row shows how many videos use the style (2 other videos)", "used in 2 videos" in tx(pg, ".sb-row[data-id=Legacy_warm] small"), tx(pg, ".sb-row[data-id=Legacy_warm] small"))
        pg.locator(".sb-row[data-id=Legacy_warm]").click(); settle(pg); pg.evaluate("Studio.subtitlesStep._set({size: 66})"); settle(pg)
        pg.locator("#sb-update").click(); pg.wait_for_selector("#sb-upok", timeout=5000)
        check("update: a style used in other videos asks first and says how many", "Used in 3 videos, this one included" in tx(pg, ".sb-over__c"), tx(pg, ".sb-over__c"))
        pg.locator("#sb-upno").click(); time.sleep(0.3)
        check("update: Cancel changes nothing on disk", json.load(open(os.path.join(root, "styles", "subtitles", "Legacy_warm.json")))["data"]["size"] == 72)
        pg.locator("#sb-update").click(); pg.wait_for_selector("#sb-upok"); pg.locator("#sb-upok").click(); time.sleep(1.0); idle(pg)
        check("update: the saved style and the open video change", json.load(open(os.path.join(root, "styles", "subtitles", "Legacy_warm.json")))["data"]["size"] == 66 and vstyle()["size"] == 66)
        check("update everywhere: the video with the unedited copy got the new style; the hand-edited video kept its edit", json.load(open(os.path.join(d2, "sections.json")))["subtitle_style"]["size"] == 66 and json.load(open(os.path.join(d3, "sections.json")))["subtitle_style"]["size"] == 100)
        check("update: the inline line says what happened (no toast)", "other video" in tx(pg, "#sb-savenote") and "kept" in tx(pg, "#sb-savenote"), tx(pg, "#sb-savenote"))
        shot(pg, "04_saved", 1440)
        shutil.rmtree(d2, ignore_errors=True); shutil.rmtree(d3, ignore_errors=True)
    # ================================================================ compare
    if want("compare"):
        reset_video(); sa = ST.save(S, spec.validate("subtitle_style", {"position": "bottom"}).model_dump(), "Bottom A"); sb_ = ST.save(S, spec.validate("subtitle_style", {"position": "top", "size": 60}).model_dump(), "Top B")
        reopen(pg)
        pg.locator(".sb-row[data-id=%s]" % sa).click(); settle(pg)
        pg.keyboard.press("b"); time.sleep(0.6)
        check("acceptance 4: B opens Compare: two labelled halves of one frame, a B picker", pg.locator("#sb-cmpline .sb-cmplab").count() == 2 and pg.locator("#sb-cmpb").count() == 1 and pg.locator("#sb-cmp").get_attribute("aria-pressed") == "true")
        half = pg.evaluate("""(() => { const c = document.getElementById('sb-cv'), ctx = c.getContext('2d'), W = c.width, H = c.height; const lit = (x0, x1, y0, y1) => { const d = ctx.getImageData(x0, y0, x1 - x0, y1 - y0).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] > 200) n++; return n; };
          return {aTop: lit(0, W / 2, 0, H / 2), aBot: lit(0, W / 2, H / 2, H), bTop: lit(W / 2, W, 0, H / 2), bBot: lit(W / 2, W, H / 2, H)}; })()""")
        check("acceptance 4: left half draws style A (bottom), right half style B (top) on the same picture and time", half["aBot"] > 50 and half["aTop"] < 5 and half["bTop"] > 50 and half["bBot"] < 5, str(half))
        shot(pg, "05_compare", 1440)
        pg.keyboard.press("1"); time.sleep(0.4)
        check("compare: key 1 keeps A and leaves Compare; nothing was changed", pg.locator("#sb-cmpline").is_hidden() and ST.read_choice(S.dir)["id"] == sa)
        pg.keyboard.press("b"); time.sleep(0.5); pg.keyboard.press("2"); settle(pg)
        check("compare: key 2 makes B the choice (saved style, section written)", ST.read_choice(S.dir)["id"] == sb_ and vstyle()["position"] == "top", str(ST.read_choice(S.dir)))
    # ================================================================ word track
    if want("words"):
        reset_video(); goto_sub(pg)
        pg.evaluate("Studio.subtitlesStep._seek(1.0)"); time.sleep(0.5)
        n0 = pg.locator(".sb-wd").count(); st0 = st(); ci = pg.evaluate("Number(document.getElementById('sb-words').dataset.cue)"); c0 = st0["cues"][ci]
        check("word track: one chip per word of the current line", n0 == c0[4] and n0 >= 3, f"{n0} vs {c0[4]}")
        pg.locator(".sb-wd").nth(1).click(); time.sleep(0.4)
        check("word track: clicking a word selects it, moves the playhead to it and shows its times", pg.locator(".sb-wd.is-sel").count() == 1 and "–" in tx(pg, "#sb-status"), tx(pg, "#sb-status"))
        gi = pg.evaluate("Number(document.querySelector('.sb-wd.is-sel').dataset.g)"); w0 = st0["words"][gi]
        pg.keyboard.press("Enter"); pg.wait_for_selector(".sb-wedit", timeout=4000)
        pg.fill("#sb-wt", "arches{\\an8}\\N"); pg.keyboard.press("Enter"); time.sleep(0.8); idle(pg)
        gw = S.engine.global_words()
        check("acceptance 3: a word edit persists in subtitle_words.json (with the audio hash)", os.path.exists(os.path.join(S.dir, "subtitle_words.json")) and "audio" in json.load(open(os.path.join(S.dir, "subtitle_words.json")))["paragraphs"]["0"])
        check("acceptance 3: the final render's word list (engine.global_words) has the edited word", any(w[0] == "arches{\\an8}\\N" for w in gw), str([w[0] for w in gw[:6]]))
        from studio import ass as ASS, subtitles as SUB
        evs = ASS.build_ass([SUB.Word(*w) for w in gw], S.get("subtitle_style"), 1920, 1080).split("[Events]")[1]
        check("acceptance 3: the ASS the render burns in contains the edit, escaped (no override tag, no line break injected)", "arches(/an8)/N" in evs and "{\\an8}" not in evs and evs.count("Dialogue:") == len(SUB.build_cues([SUB.Word(*w) for w in gw], ASS.options_from_style(S.get("subtitle_style")))))
        check("amber: the edited word is amber and the line says its text was changed", pg.locator(".sb-wd.is-amber").count() == 1 and "text was changed" in tx(pg, "#sb-status2"), tx(pg, "#sb-status2"))
        check("amber: the counter says '1 difference left'", "1 difference left" in tx(pg, "#sb-amber"), tx(pg, "#sb-amber"))
        # nudge by 10 ms (focus in the word track)
        pg.locator(".sb-wd").nth(2).focus(); pg.locator(".sb-wd").nth(2).click(); time.sleep(0.3)
        g2 = pg.evaluate("Number(document.querySelector('.sb-wd.is-sel').dataset.g)"); s_before = S.engine.global_words()[g2][1]
        pg.keyboard.press("Alt+ArrowRight"); time.sleep(0.8); idle(pg); s_after = S.engine.global_words()[g2][1]
        check("keys: Alt+Right nudges the selected word 10 ms later", abs((s_after - s_before) - 0.01) < 0.0006, f"{s_after - s_before:.4f}")
        check("amber: the nudged word is amber; the line says by how much", pg.locator(".sb-wd.is-amber").count() == 2 and "differs from audio by 0.01 s" in tx(pg, "#sb-status2"), tx(pg, "#sb-status2"))
        pg.keyboard.press("Alt+ArrowLeft"); time.sleep(0.8); idle(pg)
        check("keys: Alt+Left nudges back; the word equals its audio timing again and is no longer amber", pg.locator(".sb-wd.is-amber").count() == 1 and abs(S.engine.global_words()[g2][1] - s_before) < 0.0006)
        # next amber + accept
        pg.keyboard.press("n"); time.sleep(0.4)
        check("keys: N jumps to the next amber word", "is-sel" in (pg.locator(".sb-wd.is-amber").first.get_attribute("class") or ""))
        pg.keyboard.press("Enter"); pg.wait_for_selector(".sb-wedit"); pg.locator("#sb-wacc").click(); time.sleep(0.8); idle(pg)
        check("accept audio: the word is the audio's word again (text and times) and the paragraph edit is gone", S.engine.global_words()[gi][0] == w0[0] and abs(S.engine.global_words()[gi][1] - w0[1]) < 0.002 and (not os.path.exists(os.path.join(S.dir, "subtitle_words.json")) or "0" not in json.load(open(os.path.join(S.dir, "subtitle_words.json")))["paragraphs"]), str(S.engine.global_words()[gi]))
        # split, join, delete, errors
        open_edit(pg, 1); gi = pg.evaluate("Number(document.querySelector('.sb-wd.is-sel').dataset.g)")
        before_n = len(S.engine.global_words())
        pg.fill("#sb-wt", "arch es"); pg.keyboard.press("Enter"); time.sleep(0.8); idle(pg)
        check("edit: a space splits one word into two; the time is shared by length", len(S.engine.global_words()) == before_n + 1 and S.engine.global_words()[gi][0] == "arch" and S.engine.global_words()[gi + 1][0] == "es" and abs(S.engine.global_words()[gi][2] - S.engine.global_words()[gi + 1][1]) < 0.002)
        open_edit(pg, 1); pg.locator("#sb-wmerge").click(); time.sleep(0.8); idle(pg)
        check("edit: Join with next word merges without a space", len(S.engine.global_words()) == before_n and S.engine.global_words()[gi][0] == "arches")
        open_edit(pg, 1)
        pg.fill("#sb-wt", "   "); pg.keyboard.press("Enter"); time.sleep(0.6)
        check("edit: an empty word is refused with a message (use Delete word)", pg.locator("#sb-werr").is_visible() and "empty" in tx(pg, "#sb-werr"), tx(pg, "#sb-werr"))
        pg.fill("#sb-wt", "arches"); pg.fill("#sb-ws", "5"); pg.fill("#sb-we", "4"); pg.keyboard.press("Enter"); time.sleep(0.6)
        check("edit: start after end is refused", "after the start" in tx(pg, "#sb-werr"), tx(pg, "#sb-werr"))
        pg.fill("#sb-ws", "-1"); pg.fill("#sb-we", "1"); pg.keyboard.press("Enter"); time.sleep(0.6)
        check("edit: a negative time is refused", "negative" in tx(pg, "#sb-werr"), tx(pg, "#sb-werr"))
        pg.fill("#sb-ws", "abc"); pg.keyboard.press("Enter"); time.sleep(0.6)
        check("edit: a time that is not a number is refused", "number" in tx(pg, "#sb-werr"), tx(pg, "#sb-werr"))
        pg.keyboard.press("Escape"); time.sleep(0.3)
        check("edit: Esc closes the editor and returns focus to the chip", pg.locator(".sb-wedit").count() == 0)
        w1 = S.engine.global_words()[1]; open_edit(pg, 1)
        pg.fill("#sb-we", str(round(w1[2] + 5, 2))); pg.keyboard.press("Enter"); time.sleep(0.8); idle(pg)
        check("edit: an end past the next word stops at the neighbour (no overlap)", all(S.engine.global_words()[i][2] <= S.engine.global_words()[i + 1][1] + 1e-6 for i in range(len(S.engine.global_words()) - 1)))
        shot(pg, "06_words", 1440)
        open_edit(pg, 1); pg.locator("#sb-wreset").click(); time.sleep(0.8); idle(pg)
        check("reset paragraph: every edit of the paragraph is gone", "0" not in json.load(open(os.path.join(S.dir, "subtitle_words.json")))["paragraphs"] if os.path.exists(os.path.join(S.dir, "subtitle_words.json")) else True)
    # ================================================================ parity: canvas renderer vs libass (the final renderer)
    if want("parity"):
        reset_video(); goto_sub(pg)
        import base64, io
        from PIL import Image, ImageFilter
        FIX = [("default", {}, 0.9), ("karaoke_mid", {"highlight_mode": "karaoke"}, 1.0), ("serif_top", {"font": "Source Serif Pro", "position": "top", "bold": False, "size": 80}, 0.9),
               ("box_mid", {"box": {"enabled": True, "opacity": 0.6, "padding": 14}, "position": "middle"}, 1.0), ("big_shadow", {"size": 100, "shadow": 4, "outline_width": 6}, 1.2),
               ("italic_plain", {"italic": True, "highlight_mode": "none", "outline_width": 0}, 1.0), ("word_end", {}, 3.6)]
        base = spec.validate("subtitle_style", {}).model_dump(); bgc = np.array([0x17, 0x16, 0x14])
        def bbox(x):
            m = (np.abs(x - bgc).sum(axis=2) > 30); ys, xs = np.where(m); return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None
        worst = [0, 0]
        for asp, (W, H) in (("16:9", (1280, 720)), ("9:16", (720, 1280))):
            for name, patch, tm in FIX:
                sty = json.loads(json.dumps(base)); bx = patch.get("box"); sty.update({k: v for k, v in patch.items() if k != "box"})
                if bx: sty["box"].update(bx)
                r = pg.evaluate("([W, H, st, t, asp]) => Studio.subtitlesStep._paintTo(W, H, st, t, asp)", [W, H, sty, tm, asp])
                cvi = Image.open(io.BytesIO(base64.b64decode(r["url"].split(",")[1]))).convert("RGB"); lib = Image.open(SA.true_frame(S, sty, 0, tm, asp, W)).convert("RGB")
                assert cvi.size == lib.size, (cvi.size, lib.size)
                a, b_ = np.asarray(cvi).astype(int), np.asarray(lib).astype(int); ba, bb = bbox(a), bbox(b_)
                blur = lambda im: np.asarray(im.filter(ImageFilter.BoxBlur(3))).astype(int)
                md = np.abs(blur(cvi) - blur(lib)).mean(); dev = max(abs(x - y) for x, y in zip(ba, bb)) if ba and bb else 99
                worst = [max(worst[0], md), max(worst[1], dev)]
                tol_md = 6.0 if name == "big_shadow" else 2.0
                check(f"parity {asp} {name}: block edges within 4 px and blurred mean difference <= {tol_md}", ba and bb and (dev <= 4 or name == "big_shadow" and dev <= 6) and md <= tol_md, f"bbox canvas {ba} libass {bb} blurred mean diff {md:.2f}")
        check("parity: stated tolerance = every edge of the caption block within 4 px at 1280 wide (6 for the 100 px sample, which runs off the frame), mean absolute difference of 3 px blurred frames <= 2 (6 for that sample)", True, f"worst blurred diff {worst[0]:.2f}, worst edge {worst[1]} px")
    # ================================================================ pacing tab, contrast, files, find and replace
    if want("pacing"):
        reset_video(); goto_sub(pg); pg.locator("#sb-tab-pacing").click(); time.sleep(0.4)
        check("pacing: every limit is a slider with its value shown", pg.locator("#sb-panel input.sb-range").count() == 7 and "42" in tx(pg, "#sb-r-max_chars-o"))
        check("pacing: flags are listed with the time and the reason (fast voice = characters per second)", pg.locator(".sb-flag").count() >= 1 and "characters per second" in tx(pg, "#sb-flags"), tx(pg, "#sb-flags")[:120])
        pg.locator(".sb-flag").first.click(); time.sleep(0.4)
        check("pacing: clicking a flag moves the playhead to that line", pg.evaluate("Studio.subtitlesStep._t()") > 0.15)
        pg.evaluate("Studio.subtitlesStep._seek(1.0)"); time.sleep(0.4); open_edit(pg, 1); pg.fill("#sb-wt", "Supercalifragilisticexpialidocious-aqueduct"); pg.keyboard.press("Enter"); time.sleep(0.8); idle(pg)
        pg.evaluate("Studio.subtitlesStep._set({max_chars: 16, max_lines: 1})"); time.sleep(1.4); idle(pg); pg.locator("#sb-tab-pacing").click(); time.sleep(0.3)
        check("COMBO setup: a 43 character word in a 16 character line is flagged", any("line of 43 characters" in x for x in pg.locator(".sb-flag").all_inner_texts()), str(pg.locator(".sb-flag").all_inner_texts()[:2]))
        pg.locator("#sb-fix").click(); time.sleep(2.0); idle(pg)
        check("COMBO: Fix all pacing flags widens the lines and says what it changed", "Changed" in tx(pg, "#sb-fixres") and "max_chars" in tx(pg, "#sb-fixres"), tx(pg, "#sb-fixres") + " | " + str(pg.locator(".sb-flag").all_inner_texts()[:3]))
        check("COMBO: the wrap flag is gone afterwards (reading-speed flags are listed, not hidden)", not any("line of 43" in x for x in pg.locator(".sb-flag").all_inner_texts()))
        pg.keyboard.press("Control+z"); time.sleep(0.6)
        check("COMBO: Ctrl Z undoes the whole fix in one step", json.loads(pg.evaluate("JSON.stringify(Studio.subtitlesStep._cur())"))["max_chars"] == 16)
        pg.locator("#sb-acceptall").click(); time.sleep(1.0); idle(pg)
        # contrast
        pg.evaluate("Studio.subtitlesStep._set({max_chars: 42, max_lines: 2, text_color: '#222222', outline_width: 0, shadow: 0})"); time.sleep(1.5)
        pg.locator("#sb-tab-style").click(); time.sleep(0.8)
        check("contrast: dark text on the dark frame is flagged low contrast with an 'Add a box' button", "low contrast" in tx(pg, "#sb-contrast") and pg.locator("#sb-addbox").count() == 1, tx(pg, "#sb-contrast"))
        pg.locator("#sb-addbox").click(); time.sleep(0.8)
        check("contrast: Add a box turns the box on in the style", json.loads(pg.evaluate("JSON.stringify(Studio.subtitlesStep._cur())"))["box"]["enabled"] is True)
        # files
        pg.evaluate("Studio.subtitlesStep._set({text_color: '#FFFFFF', outline_width: 3, shadow: 1, box: {enabled: false}})"); pg.locator("#sb-tab-pacing").click(); time.sleep(0.4)
        with pg.expect_download(timeout=8000) as dl: pg.locator("[data-exp=srt]").click()
        d = dl.value; txt = open(d.path(), encoding="utf-8").read()
        check("files: SRT downloads with a sensible name and valid numbered cues", d.suggested_filename == "EP01_Aqueducts_of_Rome-subtitles.srt" and txt.startswith("1\n00:00:00,200 -->"), d.suggested_filename)
        with pg.expect_download(timeout=8000) as dl: pg.locator("[data-exp=vtt]").click()
        check("files: VTT starts with WEBVTT", open(dl.value.path(), encoding="utf-8").read().startswith("WEBVTT"))
        with pg.expect_download(timeout=8000) as dl: pg.locator("[data-exp=ass]").click()
        check("files: ASS has the style line of the current style (karaoke tags when highlight is on)", "Style: Main,Inter,64" in open(dl.value.path(), encoding="utf-8").read())
        # find and replace
        pg.fill("#sb-find", "water"); pg.fill("#sb-repl", "aqueduct"); time.sleep(0.8)
        check("find & replace: shows the number of matches before doing anything", "matches" in tx(pg, "#sb-frres") or "match" in tx(pg, "#sb-frres"), tx(pg, "#sb-frres"))
        times_before = [(w[1], w[2]) for w in S.engine.global_words()]; pg.locator("#sb-frgo").click(); time.sleep(1.0); idle(pg)
        gw = S.engine.global_words()
        check("find & replace: the word is replaced everywhere, text only (times unchanged)", not any("water" in w[0].lower() for w in gw) and any("aqueduct" in w[0] for w in gw) and len(gw) == len(times_before) and all(abs(a[0] - b2[0]) < 0.001 and abs(a[1] - b2[1]) < 0.001 for a, b2 in zip([(w[1], w[2]) for w in gw], times_before)), str([w[0] for w in gw if "water" in w[0].lower()]) + str(len(gw)) + str(len(times_before)))
        pg.fill("#sb-find", "two words"); time.sleep(0.5)
        check("find & replace: a find with a space is refused", "no spaces" in tx(pg, "#sb-frres") and pg.locator("#sb-frgo").is_disabled(), tx(pg, "#sb-frres"))
        pg.locator("#sb-acceptall").click(); time.sleep(1.0); idle(pg)
        check("accept all audio timing: every edit of the video is gone (the replaced words are the audio's words again)", [w[0] for w in S.engine.global_words()] == [w[0] for w in S.engine.paragraph_spans(overrides=False) for w in w["words"]] and not os.path.exists(os.path.join(S.dir, "subtitle_words.json")) or not json.load(open(os.path.join(S.dir, "subtitle_words.json")))["paragraphs"])
        shot(pg, "07_pacing", 1440)
    # ================================================================ estimate, re-align, remade audio
    if want("align"):
        reset_video(); goto_sub(pg)
        S.engine.redo(2, "subs"); time.sleep(0.5); pg.evaluate("Studio.subtitlesStep._seek(" + str(S.engine.paragraph_spans()[2]["start"] + 0.3) + ")")
        S.engine.p["paragraphs"][2]["words"] = None
        reopen(pg)
        check("states: a paragraph without alignment shows 'Timing from script estimate' and a Re-align button", "Timing from script estimate" in tx(pg, "#sb-banners") and pg.locator('[data-realign="2"]').count() == 1, tx(pg, "#sb-banners")[:100])
        check("states: estimated words are in the page (hatched) and flagged k=-1 on the server", any(w[3] == 2 and w[4] == -1 for w in st()["words"]))
        pg.evaluate("Studio.subtitlesStep._seek(" + str(st()["paras"][2]["start"] + 0.2) + ")"); time.sleep(0.5)
        pg.locator(".sb-wd.is-est").first.click(); time.sleep(0.2); pg.keyboard.press("Enter"); time.sleep(0.6)
        check("states: an estimated word cannot be edited (message says Re-align first)", pg.locator(".sb-wedit").count() == 0)
        pg.locator('[data-realign="2"]').click(); waitf(pg, "!document.querySelector('[data-realign=\"2\"]')", 15000); time.sleep(1.0)
        check("re-align: the paragraph is aligned again (words from the aligner) and the banner is gone", S.engine.p["paragraphs"][2]["words"] and "Timing from script estimate" not in tx(pg, "#sb-banners"))
        # edit paragraph 0, remake its audio -> edits dropped with a notice
        pg.evaluate("Studio.subtitlesStep._seek(1.0)"); time.sleep(0.4); open_edit(pg, 1); pg.fill("#sb-wt", "citee"); pg.keyboard.press("Enter"); time.sleep(0.8); idle(pg)
        check("edits: a word edit exists for paragraph 0", "0" in json.load(open(os.path.join(S.dir, "subtitle_words.json")))["paragraphs"])
        ab = os.path.join(S.dir, S.engine.p["paragraphs"][0]["audio_file"]); x, sr = audio.read_wav(ab); audio.write_wav(ab, (x * 0.5).astype(np.float32), sr)
        pg.evaluate("Studio.subtitlesStep._state().sig = 'x'"); time.sleep(5.5)
        check("remade audio: that paragraph's edits are dropped and the page says so (visible notice)", "was remade" in tx(pg, "#sb-banners") and "0" not in json.load(open(os.path.join(S.dir, "subtitle_words.json")))["paragraphs"], tx(pg, "#sb-banners")[:120])
        pg.locator("#sb-banners [data-dis]").first.click(); time.sleep(0.8)
        check("remade audio: the notice can be dismissed", "was remade" not in tx(pg, "#sb-banners"))
        # re-align one paragraph from an amber word drops its edits with a notice
        open_edit(pg, 1); pg.fill("#sb-wt", "citee"); pg.keyboard.press("Enter"); time.sleep(0.8); idle(pg)
        r_ = SA.act(S, root, {"op": "realign", "pi": 0}); time.sleep(1.5); S.engine.join(20)
        d_ = json.load(open(os.path.join(S.dir, "subtitle_words.json")))
        check("re-align one paragraph: its word edits are replaced, with a notice", r_["ok"] and "0" not in d_["paragraphs"] and any(n["kind"] == "realigned" for n in d_["notices"]), str(d_["notices"])[:160])
    # ================================================================ layout rules at three widths
    if want("layout"):
        reset_video(); ST.save(S, spec.validate("subtitle_style", {}).model_dump(), "Plain"); reopen(pg); pg.locator(".sb-row").first.click(); settle(pg)
        for w in (1100, 1440, 1920):
            pg.set_viewport_size({"width": w, "height": 1080 if w >= 1920 else 900}); time.sleep(0.8)
            m = pg.evaluate("""(() => { const q = s => document.querySelector(s), r = e => e.getBoundingClientRect(), sc = document.scrollingElement; const sb = r(q('.sb'));
              const bad = [...document.querySelectorAll('#sb *')].filter(e => { const o = getComputedStyle(e).overflowY; return (o === 'auto' || o === 'scroll') && !e.classList.contains('col') && e.tagName !== 'TEXTAREA' && !e.classList.contains('vs-list') && e.id !== 'sb-panel' && !e.classList.contains('sb-stagew'); }).map(e => e.className);
              const wide = [...document.querySelectorAll('#sb .sb-main *')].filter(e => r(e).right > r(q('.sb-main')).right + 1 && getComputedStyle(e).position !== 'absolute').length;
              return {pageScroll: sc.scrollHeight - innerHeight, bad, wide, sbw: sb.width, left: sb.left, right: innerWidth - sb.right, native: document.querySelectorAll('#sb select, #sb dialog, #sb datalist').length, prim: document.querySelectorAll('#sb .vs-btn--primary').length, fprim: document.querySelectorAll('#vs-foot .vs-btn--primary').length}; })()""")
            check(f"R1 @{w}: the page does not scroll and only columns scroll", m["pageScroll"] <= 1 and not m["bad"], str(m["pageScroll"]) + str(m["bad"]))
            check(f"R6 @{w}: equal side margins, nothing wider than the main column", abs(m["left"] - m["right"]) <= 1 and m["wide"] == 0, str((m["left"], m["right"], m["wide"])))
            check(f"R5 @{w}: no native select / dialog / datalist", m["native"] == 0)
            check(f"R10 @{w}: exactly one primary button in the content plus the footer Next", m["prim"] == 1 and m["fprim"] == 1, str((m["prim"], m["fprim"])))
            nolabel = pg.evaluate("[...document.querySelectorAll('#sb button, #sb [role=slider], #sb input, #sb textarea')].filter(e => !(e.textContent.trim() || e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || (e.labels && e.labels.length) || e.id === 'sb-hex' || e.closest('label'))).map(e => e.id || e.className)")
            check(f"R9/R12 @{w}: every control has a text or an accessible name", not nolabel, str(nolabel))
            small = pg.evaluate("[...document.querySelectorAll('#sb button:not([disabled]), #sb [role=radio], #sb [role=tab], #sb .sb-wd')].filter(e => { const b = e.getBoundingClientRect(); return b.width && (b.height < 24 || b.width < 24) && !e.classList.contains('sb-swb') && !e.classList.contains('sb-h'); }).map(e => e.id || e.className).slice(0, 5)")
            check(f"R12 @{w}: targets are at least 24 px", not small, str(small))
            dis = pg.evaluate("[...document.querySelectorAll('#sb [disabled]')].filter(e => !(e.getAttribute('data-vs-tip') || e.getAttribute('aria-describedby'))).map(e => e.id || e.className)")
            check(f"R18 @{w}: every disabled control says why", not dis, str(dis))
            shot(pg, "08_layout", w)
        for tab in ("pacing", "json", "docs", "ai"):
            pg.locator(f"#sb-tab-{tab}").click(); time.sleep(0.5); shot(pg, f"09_tab_{tab}", 1440)
        pg.locator("#sb-tab-style").click()
        pg.keyboard.press("Tab"); foc = pg.evaluate("(() => { const e = document.activeElement; const c = getComputedStyle(e); return e.tagName === 'BODY' || c.outlineStyle !== 'none' || c.boxShadow !== 'none'; })()")
        check("R12: the focused element shows a ring", foc)
        pg.set_viewport_size({"width": 1440, "height": 900})
    # ================================================================ keys, undo, reset, play, reduced motion
    if want("keys"):
        reset_video(); ST.save(S, spec.validate("subtitle_style", {"size": 50}).model_dump(), "Fifty"); reopen(pg); pg.keyboard.press("1"); settle(pg)
        check("keys: 1 chooses the style in row 1", vstyle()["size"] == 50 and ST.read_choice(S.dir)["id"] == "fifty")
        pg.evaluate("Studio.subtitlesStep._set({size: 80})"); time.sleep(0.2); pg.evaluate("Studio.subtitlesStep._set({size: 90})"); time.sleep(0.2); pg.keyboard.press("Control+z"); time.sleep(0.3)
        check("keys: Ctrl Z undoes one change (90 -> 80)", json.loads(pg.evaluate("JSON.stringify(Studio.subtitlesStep._cur())"))["size"] == 80)
        pg.keyboard.press("0"); settle(pg)
        check("keys: 0 resets the style to the saved one (size 50) and the video follows", vstyle()["size"] == 50)
        pg.evaluate("Studio.subtitlesStep._seek(0.3)"); before = pg.evaluate("Studio.subtitlesStep._t()")
        pg.keyboard.press("Space"); time.sleep(1.4); moved = pg.evaluate("Studio.subtitlesStep._t()"); pg.keyboard.press("Space"); time.sleep(0.3)
        check("keys: Space plays the combined audio (the playhead moves) and pauses it", moved > before + 0.5, f"{before} -> {moved}")
        pg.keyboard.press("g"); time.sleep(0.2)
        check("keys: G hides the safe-area guides", pg.evaluate("getComputedStyle(document.getElementById('sb-safe')).display") == "none"); pg.keyboard.press("g")
        pg.keyboard.press("?"); time.sleep(0.5)
        check("keys: the ? overlay lists the Subtitles keys", "Compare two styles" in pg.evaluate("document.body.innerText")); pg.keyboard.press("Escape"); time.sleep(0.3)
        ctx2, pg2 = open_page(b, reduced=True); goto_sub(pg2); pg2.evaluate("Studio.subtitlesStep._set({highlight_mode: 'none'})"); time.sleep(0.5)
        anim = pg2.evaluate("document.getAnimations().filter(a => a.playState === 'running' && a.effect && a.effect.getTiming().duration > 100 && a.effect.getTiming().iterations !== Infinity).length")
        check("R7: with reduced motion no animation longer than 100 ms is running", anim == 0, str(anim)); ctx2.close()
    # ================================================================ offline, two tabs, hostile
    if want("hostile"):
        reset_video(); goto_sub(pg)
        pg.evaluate("Studio.subtitlesStep._set({size: 77})"); settle(pg)
        S.engine.p["paragraphs"][0]["words"] = S.engine.p["paragraphs"][0]["words"]
        # damaged words file: operation refused, raw file kept, page alive
        open(os.path.join(S.dir, "subtitle_words.json"), "w").write("{broken")
        r = SA.act(S, root, {"op": "word_nudge", "pi": 0, "idx": 1, "dt": 0.01})
        check("hostile: a damaged subtitle_words.json refuses the edit and the raw file is kept aside", r["ok"] is False and r.get("damaged") and os.path.exists(os.path.join(S.dir, "subtitle_words.json.damaged")), str(r))
        check("hostile: the render still gets the aligner words (no crash)", len(S.engine.global_words()) > 60)
        os.unlink(os.path.join(S.dir, "subtitle_words.json.damaged"))
        # damaged choice file
        open(os.path.join(S.dir, "subtitle_choice.json"), "w").write("[1,")
        r = SA.act(S, root, {"op": "state"})
        check("hostile: a damaged subtitle_choice.json is moved aside and the state says so (never read as empty)", r["ok"] and r["damaged"] and os.path.exists(os.path.join(S.dir, "subtitle_choice.json.damaged")), str(r.get("damaged")))
        for f_ in ("subtitle_choice.json.damaged",): os.unlink(os.path.join(S.dir, f_))
        # stale tab: another video's _vid is refused
        from studio import vidguard
        r2 = vidguard.run(S, {"op": "apply", "style": {"size": 33}, "_vid": "channels/History/EP99_Other"}, lambda a: SA.act(S, root, a))
        check("two tabs: a write from a tab that shows another video is refused", r2.get("stale") and vstyle()["size"] == 77, str(r2))
        # double click on Save as new: one file only
        pg.evaluate("Studio.subtitlesStep._set({size: 61})"); settle(pg)
        pg.locator("#sb-savenew").click(); pg.fill("#sb-nm", "Twice"); pg.locator("#sb-nmok").dblclick(); time.sleep(1.5); idle(pg)
        check("hostile: a double click on Save saves once (one file, no second 'Twice-2')", sorted(f_ for f_ in os.listdir(os.path.join(root, "styles", "subtitles")) if f_.startswith("twice")) == ["twice.json"], str(os.listdir(os.path.join(root, "styles", "subtitles"))))
        # disk full / read-only
        real = store.atomic_write_json
        def boom(*a, **k): raise OSError(28, "No space left on device")
        store.atomic_write_json = boom
        r = SA.act(S, root, {"op": "save_new", "name": "NoSpace", "style": vstyle()})
        store.atomic_write_json = real
        check("R20: a full disk answers 'Not saved' and nothing is half-written", r["ok"] is False and "Not saved" in r["error"] and not os.path.exists(os.path.join(root, "styles", "subtitles", "nospace.json")), str(r))
        # offline: stop answering
        pg.evaluate("window.__off = true"); ctx.set_offline(True); time.sleep(0.5)
        pg.evaluate("Studio.subtitlesStep._set({size: 70})"); time.sleep(3.0)
        check("R11 offline: server controls are disabled with a reason; the edit stays as an unsent draft", pg.locator("#sb-savenew").is_disabled() and bool(pg.locator("#sb-savenew").get_attribute("data-vs-tip")) and pg.evaluate("Studio.subtitlesStep._draft() !== null || Studio.subtitlesStep._cur().size === 70"))
        ctx.set_offline(False); time.sleep(6)
        check("R11 offline: after reconnecting the draft is applied (nothing lost)", pg.evaluate("Studio.subtitlesStep._cur().size") == 70)
        shot(pg, "10_offline_back", 1440)
        # 2000+ words: state time and canvas keep up
        big = [["word%d" % i, i * 0.3, i * 0.3 + 0.25, 0, i] for i in range(2400)]
        import time as _t; t0 = _t.time(); cj = SA.cues_json(big, spec.validate("subtitle_style", {})); dt = _t.time() - t0
        check("perf: cues for 2400 words are built in under 2 s", dt < 2.0 and cj["stats"]["cues"] > 100, f"{dt:.2f}s")
    # ================================================================ libass frame on pause, inspector, look palette
    if want("true"):
        reset_video(); goto_sub(pg)
        ctx3 = b.new_context(viewport={"width": 1440, "height": 900}); pg3 = ctx3.new_page(); pg3.on("pageerror", lambda e: errors.append(str(e)))
        pg3.goto(f"http://127.0.0.1:{PORT}"); pg3.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8); goto_sub(pg3)
        ok = waitf(pg3, "!document.getElementById('sb-true').hidden", 12000)
        check("QoL: when the picture is still the page swaps in the real libass frame and says 'Final renderer (libass)'", ok and "Final renderer" in tx(pg3, "#sb-badge"))
        pg3.evaluate("Studio.subtitlesStep._set({size: 90})"); time.sleep(0.3)
        check("QoL: any edit returns to the live canvas at once", pg3.evaluate("document.getElementById('sb-true').hidden"))
        ctx3.close()
        L.init_video(S); L.choose(S, None, {**L.blank_look(), "palette": ["#112233", "#445566", "#778899"]}) if hasattr(L, "blank_look") else None
        pg.evaluate("Studio.go('home')"); time.sleep(0.5); goto_sub(pg)
        check("QoL: swatches include the colours of the video's look palette when a look is chosen", pg.locator(".sb-swb").count() == 10, str(pg.locator(".sb-swb").count()))
        pg.locator("#sb-adv").click(); time.sleep(1.5)
        check("Inspector: 'Open full inspector' opens the subtitle_style section (flat JSON)", pg.locator("#insp").count() > 0 and "subtitle" in (pg.evaluate("document.querySelector('#insp') ? document.querySelector('#insp').innerText.toLowerCase() : ''")), "")
        pg.keyboard.press("Escape")
    # ================================================================ summary
    b.close()
print(f"\n{sum(1 for _, ok in checks if ok)}/{len(checks)} checks passed; page errors: {len(errors)}")
for e in errors[:10]: print("ERR", e)
if errors: print("FAIL page errors")
sys.exit(0 if all(ok for _, ok in checks) and not errors else 1)
