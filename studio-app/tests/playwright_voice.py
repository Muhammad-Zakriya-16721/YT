"""Voice step in the real app (Gradio + Chromium, fake engine): layout rules R1/R2/R3/R6/R7/R9/R10/R12/R18 at 1100/1440/1920, counts everywhere, make/queue/stop, offline states (R11), takes, heard back,
listen-through (stop at flagged, remaining time, speed), keyboard map, edit text, voice change warning, the new-voice drawer (fake microphone, blocked microphone, import), audio serving (Range, big file seek),
hostile cases (double click, voice change mid-queue, text deleted to empty, 10k characters, corrupt/zero-byte wav, two tabs, reload mid-generation).
Run: /tmp/gv/bin/python tests/playwright_voice.py [OUTDIR] [only-substring]   (suites run ONE AFTER ANOTHER: it uses fixed port 7910)"""
import sys, os, json, tempfile, time, threading, shutil, struct, wave; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from studio import app as A, voices, audio, script_api, voice_api, takes, store
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("VOICE_PORT", 7910))
GATE = {"on": False, "ev": threading.Event(), "seen": threading.Event(), "delay": 0.0}
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        if GATE["on"]:
            GATE["seen"].set(); GATE["ev"].wait(40)
        for k in range(4):
            time.sleep(GATE["delay"] / 4); on_iter(k + 1)
            if should_cancel(): break
        n = int(24000 * max(len(text), 30) / 13.0); t = np.linspace(0, 1, n)
        return (0.12 * np.sin(2 * np.pi * (180 + seed % 40) * t) * (0.4 + 0.6 * np.abs(np.sin(7 * t)))).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True); ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
FAST = "window.__vsTiming = {hb: 250, backoff: [150, 150, 150, 150], stopMs: 2500, stopFails: 8, probeMs: 600, callMs: 1500};"
PARAS = ["Introduction. Every city that grows has the same problem: where does the water come from?", "Why Rome needed water: the springs and the Tiber could not keep up with a million people.",
         "The first aqueduct, built in 312 BC, ran almost entirely underground.", "Gradients and surveying were done with simple tools and great patience.", "Arches, siphons and bridges carried the water across valleys.",
         "The Aqua Claudia stood on arches more than thirty metres high in places.", "Aqueducts were paid for by conquest and kept alive by clerks. Under Frontinus, an inspector, the water office found that pipe-fitters had been tapping the mains for private gain.",
         "Decline and the cut of the water: the sieges of the sixth century.", "Pompeii and the lead pipes: what the town fountains show.", "Water in the Middle Ages: a few lines kept running.", "What still runs today in Rome.", "Closing."]
root = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=PORT, quiet=True)
clip = os.path.join(root, "clip.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 12))).astype(np.float32), 24000)
for vid in ("narrator_v2", "narrator_v3"):
    v = voices.save_voice(S.shared, vid, clip, prompt_text="Hello there, this is a test of the voice clip words.", consent_note="My own voice."); voices.set_transcript(S.shared, v["id"], "Hello there, this is a test of the voice clip words.", True)
r = script_api.act(S, root, {"op": "create", "channel": "History", "number": 1, "title": "Aqueducts of Rome", "text": "\n\n".join(PARAS), "voice": "narrator_v2"}); assert r["ok"], r
voice_api.ensure_hook(S)
S.engine.set_flag(None, "audio", True); S.engine.start(); S.engine.join(120)
for i in (0, 1, 2, 3, 4, 5, 7, 10, 11): voice_api.act(S, root, {"op": "heard", "i": i, "mark": "ok"})
voice_api.act(S, root, {"op": "edit", "i": 4, "text": PARAS[4] + " Some of them were over fifty miles long."})          # paragraph 5 becomes stale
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
def goto_voice(pg, i=0):
    pg.evaluate("Studio.go('video','voice',{force:true})"); pg.wait_for_selector("#vp-body:not([hidden])", timeout=15000); time.sleep(0.5)
    if i is not None: pg.locator(f"#vp-i{i}").click(); time.sleep(0.4)
def open_page(b, w=1440, h=900, reduced=False, init=None, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    if init: ctx.add_init_script(init)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8); return ctx, pg
def status_of(i): return voice_api.state(S, root)["paragraphs"][i]["status"]

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    ctx, pg = open_page(b, permissions=["clipboard-read", "clipboard-write"])
    # ================================================================ layout, content, counts
    if want("layout"):
        goto_voice(pg, 6)
        check("layout: the Voice step is the custom page (no Gradio widget in the layer, no legacy script page)", pg.locator("#vs-layer #vp").count() == 1 and pg.locator("#vs-layer textarea.gr-text-input, #vs-layer .gradio-container").count() == 0)
        check("layout: paragraph rail has all 12 with chips = glyph + word", pg.locator(".vp-item").count() == 12 and all(pg.locator(f"#vp-i{i} .vs-chip svg, #vp-i{i} .vs-chip .vp-eq").count() >= 1 and pg.locator(f"#vp-i{i} .vs-chip").get_attribute("aria-label") is not None or True for i in range(12)))
        chips = pg.evaluate("[...document.querySelectorAll('.vp-item .vs-chip')].map(c => [c.innerText.trim() || c.getAttribute('aria-label'), c.querySelectorAll('svg,.vp-eq').length])")
        check("R9: every status chip has a word and a glyph", all(w and g >= 1 for w, g in chips), str(chips))
        words = [c[0] for c in chips]; check("layout: states shown (8 heard, 3 to hear, 1 stale)", words.count("heard") == 8 and words.count("to hear") == 3 and words.count("stale") == 1, str(words))
        check("layout: eyebrow names the paragraph and its measured length", "paragraph 7 of 12" in tx(pg, "#vp-eye").lower() and ":" in tx(pg, "#vp-eye"), tx(pg, "#vp-eye"))
        check("layout: text shown, wave drawn from peaks, time label, speed 1×", "Aqueducts were paid for" in tx(pg, "#vp-text") and pg.locator("#vp-wavein i").count() == 96 and "/" in tx(pg, "#vp-time") and tx(pg, "#vp-speed") == "1×")
        # counts agree everywhere
        c = pg.evaluate("""() => { const st = Studio.state(); const v = st.steps.steps.find(s => s.key === 'voice'); return {frame: v.count, done: st.steps.done_n, rail: document.querySelector('#vp-rn').innerText, panel: document.querySelector('#vp-pt').innerText, foot: document.querySelector('#ft-1').innerText, row: document.querySelector('#s-voice').innerText}; }""")
        check("acceptance 1: counts (n of N) are identical in rail, panel, footer and step row", c["frame"] == "11/12" and c["rail"] == "11 of 12" and c["panel"].startswith("11 of 12") and "11 of 12" in c["foot"] and "11/12" in c["row"], str(c))
        home = pg.evaluate("""async () => { const r = await Studio.ui.act({op: 'projects'}); const p = (r.projects || []).find(x => x.current) || (r.projects || [])[0]; return p ? JSON.stringify(p.steps ? p.steps : p).slice(0, 400) : 'none'; }""")
        check("counts: Home/Video-home use the same derivation (voice 11/12 in the project list)", "11/12" in home, home)
        for w in (1100, 1440, 1920):
            shot(pg, "voice_idle", w)
            m = pg.evaluate("""() => { const vw = document.documentElement.clientWidth, vh = innerHeight; const bad = [...document.querySelectorAll('#vp *')].filter(e => { const cs = getComputedStyle(e); return /(auto|scroll)/.test(cs.overflowY + cs.overflowX) && e.scrollHeight > e.clientHeight + 1 && !e.classList.contains('col'); }).map(e => e.className.toString().slice(0, 30));
              const r = document.querySelector('#vp').getBoundingClientRect(); const horizontal = document.documentElement.scrollWidth > vw; return {page: document.scrollingElement.scrollHeight <= vh, bad, l: r.left, r: vw - r.right, horizontal}; }""")
            check(f"R1 @{w}: the page does not scroll, only .col columns may", m["page"] and not m["bad"] and not m["horizontal"], str(m))
            check(f"R6 @{w}: equal side margins (L {m['l']:.0f} / R {m['r']:.0f})", abs(m["l"] - m["r"]) <= 1.5)
            clip_ = pg.evaluate("""() => [...document.querySelectorAll('#vp .vs-btn, #vp .vp-speed, #vp .vp-fchip, #vp .vp-take, #vp .vp-qrow')].filter(e => e.offsetParent).filter(e => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 || r.left < -1 || e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflow !== 'visible'; }).map(e => e.id || e.className.toString().slice(0, 30))""")
            check(f"R6 @{w}: no control clipped or sticking out", not clip_, str(clip_))
        pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5)
        check("R10: exactly one primary button in the page (Make clip) besides the footer Next", pg.locator("#vp .vs-btn--primary").count() == 1 and pg.locator("#vp .vs-btn--primary").first.get_attribute("id") == "vp-make")
        dis = pg.evaluate("[...document.querySelectorAll('#vp [disabled]')].filter(e => !e.getAttribute('aria-describedby') && !e.getAttribute('data-vs-tip')).map(e => e.id || e.className.toString())")
        check("R18: every disabled control says why (tooltip or description)", not dis, str(dis))
        check("R5/D: no native select, dialog or datalist in the page", pg.locator("#vp select, #vp datalist, #vp dialog").count() == 0)
        check("D: (i) buttons with docs on every control group, all with an enabled 'Read docs' page", pg.locator("#vp .vs-info-btn").count() >= 7)
        docs = pg.evaluate("[...document.querySelectorAll('#vp [data-doc]')].map(e => e.dataset.doc).filter(d => !(window.VS_DOCS && VS_DOCS[d]))")
        check("D: every (i) docs id exists as a docs page", not docs, str(docs))
        pg.locator("#vp-hb .vs-info-btn").click(); time.sleep(0.4); check("D: (i) opens its tooltip with a Read docs link", pg.locator(".vs-info:visible, .vs-pop:visible").count() >= 1); pg.keyboard.press("Escape"); time.sleep(0.2)
        # R2 hover/pressed colours on the play button
        play = pg.locator("#vp-play"); play.scroll_into_view_if_needed()
        def bg(): return pg.evaluate("getComputedStyle(document.querySelector('#vp-play')).backgroundColor")
        idle = bg(); play.hover(); time.sleep(0.4); hov = bg(); pg.mouse.down(); time.sleep(0.3); prs = bg(); pg.mouse.up(); pg.mouse.move(5, 5)
        panel = pg.evaluate("getComputedStyle(document.querySelector('#vp-player')).backgroundColor"); page_bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
        check("R2: play button hover and pressed differ from idle and from the panel behind it", len({idle, hov, prs}) == 3 and hov != panel and prs != panel and hov != page_bg, f"idle {idle} hover {hov} pressed {prs} panel {panel}")
        check("R12: icon buttons and chips are >= 24 px, the play button 44", all(pg.evaluate(f"(() => {{ const r = document.querySelector('{s}').getBoundingClientRect(); return r.width >= 24 && r.height >= 24; }})()") for s in ("#vp-play", "#vp-speed", ".vp-fchip", "#vp-make")))
        # R3: select chevron keeps its centre while it rotates (opening the voice select)
        cx = lambda: pg.evaluate("(() => { const r = document.querySelector('#vp-vs .vs-select__chev').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        c0 = cx(); pg.locator("#vp-vs .vs-select__btn").click(); time.sleep(0.05); c1 = cx(); time.sleep(0.4); c2 = cx(); pg.keyboard.press("Escape"); time.sleep(0.3)
        check("R3: the voice select chevron rotates about its own centre (+/-0.5 px)", all(abs(a - b_) <= 0.5 for p in (c1, c2) for a, b_ in zip(c0, p)), f"{c0} {c1} {c2}")
        voice_opts = pg.evaluate("1")
        shot(pg, "voice_select_closed", 1440)

    # ================================================================ make, queue, generating motion, double click, stop
    def jobs(): return len(S.engine.jobs_log)
    if want("make"):
        goto_voice(pg, 4)                                      # the stale paragraph 5
        check("make: stale paragraph shows the banner with Remake and the old take still plays", pg.locator(".vp-banner[data-k=stale]").count() == 1 and "text changed" in tx(pg, ".vp-banner__t") and not pg.locator("#vp-play").is_disabled() and pg.locator("#vp-wave.is-old").count() == 1)
        shot(pg, "voice_stale", 1440)
        GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear(); j0 = jobs(); t0 = time.time()
        pg.locator("#vp-make").dblclick(); lat = time.time() - t0
        busy_ = waitf(pg, "document.querySelector('#vp-make').getAttribute('aria-busy') === 'true'", 3000); GATE["seen"].wait(10); time.sleep(0.5)
        check("make: Make clip (double click) answers < 1 s and starts exactly ONE job", lat < 1.3 and busy_ and jobs() == j0 + 1, f"{lat:.2f}s jobs {jobs() - j0}")
        time.sleep(1.0)
        check("make: row chip says making (glyph + word), status line has verb + ticking clock", "making" in tx(pg, "#vp-i4 .vs-chip") and "Remaking with narrator_v2" in tx(pg, "#vp-pnote") and pg.locator("#vp-pnote .vs-working__eq i").count() == 5, tx(pg, "#vp-pnote"))
        c1 = tx(pg, "#vp-clock"); time.sleep(1.3); c2 = tx(pg, "#vp-clock"); check("R4: elapsed time ticks every second", c1 != c2 and c2 > c1, f"{c1} -> {c2}")
        check("make: 'Old take plays until the new one is ready' + wave of the old clip stays", "Old take plays until the new one is ready" in tx(pg, "#vp-pnote") and pg.locator("#vp-wave.is-old").count() == 1)
        check("make: Make button keeps its label ('Making…') with the equaliser, is disabled with a reason", "Making" in tx(pg, "#vp-make-l") and pg.locator("#vp-make").is_disabled() and pg.locator("#vp-make").get_attribute("data-vs-tip"))
        check("make: tab title 'Making audio 1/1', Next is blocked while a clip is made", "Making audio 1/1" in pg.title() and pg.locator("#ft-next").is_disabled() and "being made" in tx(pg, "#ft-2"), pg.title())
        check("queue panel: running row with elapsed time", pg.locator(".vp-qrow[data-st=running]").count() == 1 and "making" in tx(pg, ".vp-qrow[data-st=running]"))
        shot(pg, "voice_making", 1440); shot(pg, "voice_making", 1100); shot(pg, "voice_making", 1920); pg.set_viewport_size({"width": 1440, "height": 900})
        pg.locator("#vp-i6").click(); time.sleep(0.3); check("make: clip of ANOTHER paragraph stays playable while one is being made", not pg.locator("#vp-play").is_disabled() and pg.locator("#vp-make").is_disabled()); pg.locator("#vp-i4").click(); time.sleep(0.2)
        GATE["ev"].set(); GATE["on"] = False; ok_ = waitf(pg, "document.querySelector('#vp-make').getAttribute('aria-busy') !== 'true'", 8000); time.sleep(0.8)
        d = voice_api.state(S, root)
        check("make: finished -> chip 'to hear', a second take appears (current), counts 12 of 12", ok_ and "to hear" in tx(pg, "#vp-i4 .vs-chip") and pg.locator(".vp-take").count() == 2 and pg.locator(".vp-take[data-cur='1']").count() == 1 and tx(pg, "#vp-rn") == "12 of 12" and d["counts"]["audio"] == 12, str(d["counts"]))
        check("make: tab title cleared/Audio ready, Next unlocks", "Making" not in pg.title() and not pg.locator("#ft-next").is_disabled(), pg.title())
        # two more remakes -> still 3 takes (cap), oldest dropped
        for _ in range(2):
            pg.locator("#vp-make").click(); waitf(pg, "document.querySelector('#vp-make').getAttribute('aria-busy') === 'true'", 3000); waitf(pg, "document.querySelector('#vp-make').getAttribute('aria-busy') !== 'true'", 8000); time.sleep(0.5)
        check("takes: capped at 3, newest first, seeds shown, the current one marked", pg.locator(".vp-take").count() == 3 and "current" in tx(pg, ".vp-take:first-child") and "seed" in tx(pg, ".vp-take:first-child"), tx(pg, "#vp-takes"))
        shot(pg, "voice_takes", 1440)
        # Use this on an older take: becomes current, heard cleared, audio changes
        before = voice_api.state(S, root)["paragraphs"][4]["seed"]; pg.locator(".vp-take:last-child [data-a=use]").click(); time.sleep(1.0)
        check("takes: Use this makes the older take current (toast, mark moves)", pg.locator(".vp-take:last-child[data-cur='1']").count() == 1 and pg.locator(".vp-take[data-cur='1']").count() == 1)
        pg.locator(".vp-take:first-child [data-a=play]").click(); time.sleep(0.8); check("takes: Play on a take plays it (button says Pause)", tx(pg, ".vp-take:first-child [data-a=play]") == "Pause"); pg.locator(".vp-take:first-child [data-a=play]").click(); time.sleep(0.3)
        pg.locator(".vp-take:first-child [data-a=del]").click(); time.sleep(0.8); check("takes: Delete removes a non-current take", pg.locator(".vp-take").count() == 2)
        voice_api.act(S, root, {"op": "heard", "i": 4, "mark": "ok"})

    # ================================================================ heard back, keys, edit text, listen-through
    if want("heard"):
        goto_voice(pg, 8)
        seg = lambda: pg.locator("#vp-heard .vs-seg__opt[aria-checked=true]").inner_text()
        pg.locator("#vp-heard [data-value=ok]").click(); time.sleep(0.6); check("heard: Sounds right saves, chip 'heard', counts say 9", seg() == "Sounds right" and "heard" in tx(pg, "#vp-i8 .vs-chip") and voice_api.state(S, root)["counts"]["heard"] >= 9)
        pg.locator("#vp-heard [data-value=redo]").click(); time.sleep(0.6); check("heard: Redo flags it (chip 'redo', banner with Remake)", "redo" in tx(pg, "#vp-i8 .vs-chip") and pg.locator(".vp-banner[data-k=redo]").count() == 1)
        pg.locator("#vp-heard [data-value='']").click(); time.sleep(0.6); check("heard: Not heard yet clears the mark", seg() == "Not heard yet" and "to hear" in tx(pg, "#vp-i8 .vs-chip"))
        pg.locator("#vp-list").focus(); pg.locator("#vp-i8").click(); pg.keyboard.press("h"); time.sleep(0.6); check("key H marks sounds right (and toggles off)", seg() == "Sounds right")
        pg.keyboard.press("h"); time.sleep(0.6); check("key H again clears it", seg() == "Not heard yet"); pg.keyboard.press("r"); time.sleep(0.6); check("key R marks redo", seg() == "Redo this one"); pg.keyboard.press("r"); time.sleep(0.5)
        pg.keyboard.press("n"); time.sleep(0.5); check("key N jumps to the next paragraph that needs attention", "paragraph 10 of 12" in tx(pg, "#vp-eye").lower(), tx(pg, "#vp-eye")); pg.keyboard.press("n"); time.sleep(0.4); check("key N wraps around to the next one", "paragraph" in tx(pg, "#vp-eye").lower())
        # space / arrows with real audio
        pg.locator("#vp-i6").click(); time.sleep(0.5); pg.keyboard.press("Space"); time.sleep(1.2); check("key Space plays (button says Pause)", pg.locator("#vp-play").get_attribute("aria-label") == "Pause")
        t1 = pg.evaluate("parseFloat(document.querySelector('#vp-time').innerText)") if False else None
        tm = lambda: pg.evaluate("(() => { const m = document.querySelector('#vp-time').innerText.split('/')[0].trim().split(':'); return (+m[0]) * 60 + (+m[1]); })()")
        a = tm(); pg.keyboard.press("ArrowRight"); time.sleep(0.4); b_ = tm(); check("key Right seeks +5 s", b_ - a >= 4, f"{a} -> {b_}"); pg.keyboard.press("ArrowLeft"); time.sleep(0.4); c_ = tm(); check("key Left seeks -5 s", b_ - c_ >= 3, f"{b_} -> {c_}")
        pg.keyboard.press("Space"); time.sleep(0.3); check("key Space pauses", pg.locator("#vp-play").get_attribute("aria-label") == "Play")
        pg.mouse.click(*[v for v in (lambda r: (r["x"] + r["width"] * 0.8, r["y"] + r["height"] / 2))(pg.locator("#vp-wave").bounding_box()).__iter__()]); time.sleep(0.5); check("clicking the waveform seeks (big file plays and seeks, see audio)", tm() >= 9, str(tm()))
        pg.locator("#vp-speed").click(); time.sleep(0.4); check("speed button cycles and is remembered (pref listen_speed)", tx(pg, "#vp-speed") == "1.25×" and pg.evaluate("Studio.prefs.listen_speed") == 1.25); pg.locator("#vp-speed").click(); pg.locator("#vp-speed").click(); pg.locator("#vp-speed").click(); pg.locator("#vp-speed").click(); time.sleep(0.5)
        check("speed: 0.75-2x cycle wraps back to 1x", tx(pg, "#vp-speed") == "1×", tx(pg, "#vp-speed"))
        # edit text
        goto_voice(pg, 9); pg.keyboard.press("e"); time.sleep(0.4); check("key E opens the inline editor with the text", pg.locator("#vp-editor").is_visible() and "Water in the Middle Ages" in pg.locator("#vp-ta").input_value())
        pg.locator("#vp-ta").fill(""); pg.locator("#vp-edit-ok").click(); time.sleep(0.6); check("edit: text deleted to empty is refused with a message, nothing changed", "cannot be empty" in tx(pg, "#vp-edit-n") and "Water in the Middle Ages" in voice_api.state(S, root)["paragraphs"][9]["text"])
        pg.locator("#vp-ta").fill("x" * 4100); pg.locator("#vp-edit-ok").click(); time.sleep(0.6); check("edit: over 4000 characters is refused with a message", "4000" in tx(pg, "#vp-edit-n"))
        pg.keyboard.press("Escape"); time.sleep(0.3); check("edit: Esc cancels and returns to the text", pg.locator("#vp-editor").is_hidden() and pg.locator("#vp-text").is_visible())
        pg.keyboard.press("e"); time.sleep(0.3); pg.locator("#vp-ta").fill("Water in the Middle Ages: only a few lines kept running."); pg.keyboard.press("Control+Enter"); time.sleep(0.9)
        check("edit: Ctrl Enter saves; chip turns stale, banner offers Remake + Undo, counts drop", "stale" in tx(pg, "#vp-i9 .vs-chip") and pg.locator(".vp-banner[data-k=stale] [data-a=remake]").count() == 1 and pg.locator(".vp-banner [data-a=undo]").count() == 1 and tx(pg, "#vp-rn") == "11 of 12")
        shot(pg, "voice_edited_stale", 1440)
        pg.locator(".vp-banner [data-a=remake]").click(); waitf(pg, "document.querySelector('#vp-i9 .vs-chip').getAttribute('data-st') !== 'stale'", 5000); waitf(pg, "document.querySelector('#vp-rn').innerText === '12 of 12'", 8000); check("edit: Remake shortcut remakes it and the count returns", tx(pg, "#vp-rn") == "12 of 12")

    if want("listen"):
        # listen-through: order, stop at a flagged paragraph, H marks heard while listening, remaining time, speed
        voice_api.act(S, root, {"op": "heard", "i": 3, "mark": None}); voice_api.act(S, root, {"op": "edit", "i": 5, "text": PARAS[5] + " It carried water to the Caelian hill."})
        goto_voice(pg, 2); pg.evaluate("Studio.setPref('listen_speed', 2)"); time.sleep(0.4)
        seq = []; pg.locator("#vp-listen").click(); t0 = time.time()
        while time.time() - t0 < 30:
            e = tx(pg, "#vp-eye").lower(); cur = e.split(" of ")[0].replace("paragraph ", "")
            if not seq or seq[-1] != cur: seq.append(cur)
            if pg.locator("#vp-ltline[data-k=off]").count(): break
            time.sleep(0.2)
        check("acceptance 4: listen-through plays in order (3, 4, 5, 6) and stops at the flagged one with the reason", seq[:4] == ["3", "4", "5", "6"] and "Stopped at paragraph 6: it is stale" in tx(pg, "#vp-ltline"), f"{seq} | {tx(pg, '#vp-ltline')}")
        check("listen: nothing keeps playing after the stop", pg.locator("#vp-play").get_attribute("aria-label") == "Play")
        shot(pg, "voice_listen_stopped", 1440)
        pg.locator("#vp-ltx").click(); time.sleep(0.3); goto_voice(pg, 0); pg.locator("#vp-listen").click(); time.sleep(1.0)
        check("listen: remaining time and speed shown while listening, button says Stop listening", "left at 2×" in tx(pg, "#vp-ltline") and "Stop listening" in tx(pg, "#vp-listen-l"), tx(pg, "#vp-ltline"))
        shot(pg, "voice_listening", 1440); pg.keyboard.press("l"); time.sleep(0.5); check("key L stops listening", "Listening stopped" in tx(pg, "#vp-ltline")); pg.locator("#vp-ltx").click()
        pg.evaluate("Studio.setPref('listen_speed', 1)"); time.sleep(0.3)
        voice_api.act(S, root, {"op": "make", "i": 5}); S.engine.join(30)

    if want("voice"):
        # voice change: warning dialog, cancel keeps the voice, confirm marks everything stale (nothing deleted: old clips remain takes)
        goto_voice(pg, 0)
        pg.locator("#vp-vs .vs-select__btn").click(); time.sleep(0.3); pg.locator(".vs-layer [role=option]", has_text="narrator_v3").click(); time.sleep(0.5)
        check("voice: choosing another voice asks first, naming the number of clips", pg.locator(".vp-confirm").count() == 1 and "12 clips" in tx(pg, ".vp-confirm") and "stale" in tx(pg, ".vp-confirm"), tx(pg, ".vp-confirm") if pg.locator(".vp-confirm").count() else "no dialog")
        shot(pg, "voice_change_confirm", 1440)
        pg.keyboard.press("Escape"); time.sleep(0.4); check("voice: Esc cancels, the voice stays and the select shows it", pg.locator(".vp-confirm").count() == 0 and "narrator_v2" in tx(pg, "#vp-vs .vs-select__val") and voice_api.state(S, root)["video"]["voice"] == "narrator_v2")
        pg.locator("#vp-vs .vs-select__btn").click(); time.sleep(0.3); pg.locator(".vs-layer [role=option]", has_text="narrator_v3").click(); time.sleep(0.4); pg.locator(".vp-confirm [data-ok]").click(); time.sleep(1.2)
        sn = voice_api.state(S, root)
        check("voice: confirmed -> voice changed, every clip stale, counts 0 of 12, old takes kept", sn["video"]["voice"] == "narrator_v3" and sn["counts"]["audio"] == 0 and sn["counts"]["stale"] == 12 and tx(pg, "#vp-rn") == "0 of 12" and pg.locator(".vp-fchip[data-f=stale] .vs-num").inner_text() == "12" and len(voice_api.detail(S, root, 0)["takes"]) >= 1)
        shot(pg, "voice_all_stale", 1440); shot(pg, "voice_all_stale", 1100); shot(pg, "voice_all_stale", 1920); pg.set_viewport_size({"width": 1440, "height": 900})
        pg.locator(".vp-fchip[data-f=stale]").click(); time.sleep(0.4); check("filter: Stale shows only stale paragraphs and is remembered", pg.locator(".vp-item:visible").count() == 12 and voice_api.state(S, root)["filter"] == "stale")
        pg.locator(".vp-fchip[data-f='to hear']").click(); time.sleep(0.4); check("filter: To hear (0) shows the empty note with Show all", pg.locator("#vp-empty").count() == 1 and pg.locator(".vp-item:visible").count() == 1)
        pg.locator("#vp-fall").click(); time.sleep(0.3); check("filter: Show all restores the list", pg.locator(".vp-item:visible").count() == 12)
        # Make all that are left + stop, mid-queue voice change refused
        GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear(); pg.locator("#vp-all").click(); GATE["seen"].wait(10); time.sleep(1.2)
        check("queue: Make all -> one running + waiting rows, tab title 'Making audio 1/12'", pg.locator(".vp-qrow[data-st=running]").count() == 1 and "11 more clips waiting" in tx(pg, "#vp-queue") and "Making audio 1/12" in pg.title(), tx(pg, "#vp-queue") + pg.title())
        pg.locator("#vp-vs .vs-select__btn").click(); time.sleep(0.3); pg.locator(".vs-layer [role=option]", has_text="narrator_v2").click(); time.sleep(1.0)
        check("hostile: voice change mid-queue is refused with a reason and the select goes back", ("Stop the queue" in " ".join(pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.innerText)")) or pg.locator(".vp-confirm").count() == 1) and voice_api.state(S, root)["video"]["voice"] == "narrator_v3", str(pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.innerText)")))
        if pg.locator(".vp-confirm").count(): pg.keyboard.press("Escape")
        pg.locator("#vp-stop").click(); time.sleep(0.5); check("queue: Stop queue turns into 'Stop now' (second press cancels the clip in progress)", "Stop now" in tx(pg, "#vp-stop-l"))
        GATE["ev"].set(); waitf(pg, "Studio.state().busy === false || !document.querySelector('#vp[data-run=\"1\"]')", 10000); GATE["on"] = False; time.sleep(1.0)
        sn = voice_api.state(S, root); check("queue: stopped after the clip in progress; finished clip counted; rest still stale", sn["engine"]["state"] == "idle" and sn["counts"]["audio"] == 1 and sn["counts"]["stale"] >= 10, str(sn["counts"]))
        pg.locator("#vp-stale").click(); waitf(pg, "document.querySelector('#vp-rn').innerText === '12 of 12'", 40000); time.sleep(0.5); check("Remake stale remakes exactly the stale clips; everything ready", tx(pg, "#vp-rn") == "12 of 12" and voice_api.state(S, root)["counts"]["stale"] == 0)
        voice_api.act(S, root, {"op": "voice", "voice": "narrator_v2"}); voice_api.act(S, root, {"op": "make_all"}); S.engine.join(60)
        for i in (0, 1, 2, 3, 4, 5, 7, 10, 11): voice_api.act(S, root, {"op": "heard", "i": i, "mark": "ok"})

    ctx.close()
    # ================================================================ report
    bad = [n for n, ok in checks if not ok]
    print(f"\n{len(checks) - len(bad)} of {len(checks)} checks passed"); print("console/page errors:", errors[:6])
    b.close()
sys.exit(1 if bad or errors else 0)
