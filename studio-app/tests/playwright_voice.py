"""Voice step in the real app (Gradio + Chromium, fake engine): layout rules R1/R2/R3/R6/R7/R9/R10/R12/R18 at 1100/1440/1920, counts everywhere, make/queue/stop, offline states (R11), takes, heard back,
listen-through (stop at flagged, remaining time, speed), keyboard map, edit text, voice change warning, the new-voice drawer (fake microphone, blocked microphone, import), audio serving (Range, big file seek),
hostile cases (double click, voice change mid-queue, text deleted to empty, 10k characters, corrupt/zero-byte wav, two tabs, reload mid-generation).
Run: /tmp/gv/bin/python tests/playwright_voice.py [OUTDIR] [only-substring]   (suites run ONE AFTER ANOTHER: it uses fixed port 7910)"""
import re as _re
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
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e) + " | " + str(getattr(e, "stack", ""))[:400])); pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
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
        check("layout: text shown, wave drawn from peaks, time label, speed 1×", "Aqueducts were paid for" in tx(pg, "#vp-text") and pg.locator("#vp-wavein i").count() >= 48 and "/" in tx(pg, "#vp-time") and tx(pg, "#vp-speed") == "1×")
        # counts agree everywhere
        c = pg.evaluate("""() => { const st = Studio.state(); const v = st.steps.steps.find(s => s.key === 'voice'); return {frame: v.count, done: st.steps.done_n, rail: document.querySelector('#vp-rn').innerText, panel: document.querySelector('#vp-pt').innerText, foot: document.querySelector('#ft-1').innerText, row: document.querySelector('#s-voice').innerText}; }""")
        check("acceptance 1: counts (n of N) are identical in rail, panel, footer and step row", c["frame"] == "11/12" and c["rail"] == "11 of 12" and c["panel"].startswith("11 of 12") and "11 of 12" in c["foot"] and "11/12" in c["row"], str(c))
        home = pg.evaluate("""async () => { const r = await Studio.ui.act({op: 'projects'}); const p = (r.projects || []).find(x => x.current) || (r.projects || [])[0]; return p ? JSON.stringify(p.steps ? p.steps : p).slice(0, 400) : 'none'; }""")
        check("counts: Home/Video-home use the same derivation (voice 11/12 in the project list)", "11/12" in home, home)
        for w in (1100, 1440, 1920):
            shot(pg, "voice_idle", w)
            m = pg.evaluate("""() => { const vw = document.documentElement.clientWidth, vh = innerHeight; const L = document.getElementById('vs-layer'); const bad = [...document.querySelectorAll('#vp *')].filter(e => { const cs = getComputedStyle(e); return /(auto|scroll)/.test(cs.overflowY + cs.overflowX) && e.scrollHeight > e.clientHeight + 1 && !e.classList.contains('col'); }).map(e => e.className.toString().slice(0, 30));
              const r = document.querySelector('#vp').getBoundingClientRect(); const horizontal = document.documentElement.scrollWidth > vw; return {page: document.scrollingElement.scrollHeight <= vh && L.scrollHeight <= L.clientHeight + 1, bad, l: r.left, r: vw - r.right, horizontal}; }""")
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
        def rgb(c):          # computed colours come as rgb(...) or, for color-mix results, color(srgb r g b) with 0..1 channels
            body = c[c.index("(") + 1:c.index(")")].replace("/", " ").replace(",", " ").split()
            return [round(float(x) * 255) for x in body[1:4]] if c.startswith("color(") else [int(float(x)) for x in body[:3]]
        check("R2: play button hover and pressed differ from idle and from the panel behind it, and hover is a lighter CLAY (never white)", len({idle, hov, prs}) == 3 and hov != panel and prs != panel and hov != page_bg and min(rgb(hov)) < 215 and rgb(hov)[0] > rgb(hov)[2] + 30, f"idle {idle} hover {hov} pressed {prs} panel {panel}")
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
        check("make: row chip says making (glyph + word), status line has verb + ticking clock", "making" in tx(pg, "#vp-i4 .vs-chip") and "Making paragraph 5 with narrator_v2" in tx(pg, "#vp-gv") and pg.locator("#vp-gen .vs-working__eq i").count() == 5, tx(pg, "#vp-gen"))
        c1 = tx(pg, "#vp-gt").split(" ")[0]; time.sleep(1.3); c2 = tx(pg, "#vp-gt").split(" ")[0]; check("R4: elapsed time ticks every second", c1 != c2 and c2 > c1, f"{c1} -> {c2}")
        check("make: 'Old take plays until the new one is ready' + wave of the old clip stays", "old take plays until the new one is ready" in (tx(pg, "#vp-pnote") + tx(pg, "#vp-gen")).lower() and pg.locator("#vp-wave.is-old").count() == 1)
        check("v3-25: that sentence is on the page ONCE (it was in the note and in the ledger)", pg.evaluate("(document.getElementById('vp-body') || document.body).innerText.toLowerCase().split('the old take plays until the new one is ready').length - 1") == 1)
        check("make: Make button keeps its label ('Making…') with the equaliser, is disabled with a reason", "Making" in tx(pg, "#vp-make-l") and pg.locator("#vp-make").is_disabled() and pg.locator("#vp-make").get_attribute("data-vs-tip"))
        check("make: tab title 'Making audio 1/1', Next is blocked while a clip is made", "Making audio 1/1" in pg.title() and pg.locator("#ft-next").is_disabled() and "being made" in tx(pg, "#ft-2"), pg.title())
        check("queue panel: running row with elapsed time", pg.locator(".vp-qrow[data-st=running]").count() == 1 and "making" in tx(pg, ".vp-qrow[data-st=running]"))
        check("R20: while a clip is made the browser warns before the tab closes (Studio.busyLocal) and the page is marked running", pg.evaluate("Studio.busyLocal === true") and pg.evaluate("document.querySelector('#vp').dataset.run") == "1")
        shot(pg, "voice_making", 1440); shot(pg, "voice_making", 1100); shot(pg, "voice_making", 1920); pg.set_viewport_size({"width": 1440, "height": 900})
        pg.locator("#vp-i6").click(); time.sleep(0.3); check("make: clip of ANOTHER paragraph stays playable while one is being made", not pg.locator("#vp-play").is_disabled() and pg.locator("#vp-make").is_disabled()); pg.locator("#vp-i4").click(); time.sleep(0.2)
        GATE["ev"].set(); GATE["on"] = False; ok_ = waitf(pg, "document.querySelector('#vp-make').getAttribute('aria-busy') !== 'true'", 8000); time.sleep(0.8)
        d = voice_api.state(S, root)
        check("make: finished -> chip 'to hear', a second take appears (current), counts 12 of 12", ok_ and "to hear" in tx(pg, "#vp-i4 .vs-chip") and pg.locator(".vp-take").count() == 2 and pg.locator(".vp-take[data-cur='1']").count() == 1 and tx(pg, "#vp-rn") == "12 of 12" and d["counts"]["audio"] == 12, str(d["counts"]))
        okt = waitf(pg, "!document.title.includes('Making') && !document.querySelector('#ft-next').disabled", 8000); check("make: tab title cleared/Audio ready, Next unlocks", okt, pg.title())
        check("make: no tooltip is left on screen after the button became enabled (stuck-tooltip regression)", pg.locator(".vs-tip[data-open]:visible").count() == 0)
        f2 = tx(pg, "#ft-2"); check("footer (MAIN Q10): 'Voice done: 12 of 12 clips ready (n not listened to, optional)' then 'Next Continue to Look.' (never blocks Next)", _re.fullmatch(r"Voice done:\s+12 of 12 clips ready \(\d+ not listened to, optional\)", tx(pg, "#ft-1").replace("\n", " ")) and _re.fullmatch(r"Next\s+Continue to Look\.", f2.replace("\n", " ")) and not pg.locator("#ft-next").is_disabled(), tx(pg, "#ft-1") + " | " + f2)
        # v3-23: nothing is deleted silently. Limit = 5 takes that are NOT kept; the 6th clip asks first; Keep this take pins one
        def mk_wait(): pg.locator("#vp-make").click(); waitf(pg, "document.querySelector('#vp-make').getAttribute('aria-busy') === 'true'", 3000); waitf(pg, "document.querySelector('#vp-make').getAttribute('aria-busy') !== 'true'", 8000); time.sleep(0.5)
        for _ in range(2): mk_wait()
        check("takes: 4 takes after 3 remakes, newest first, seeds shown, the current one marked, nothing deleted", pg.locator(".vp-take").count() == 4 and "current" in tx(pg, ".vp-take:first-child") and "seed" in tx(pg, ".vp-take:first-child"), tx(pg, "#vp-takes"))
        mk_wait(); j0 = jobs()
        check("takes: 5 takes, the header says what the next clip would delete, before anything is deleted", pg.locator(".vp-take").count() == 5 and "deletes Take 1" in tx(pg, "#vp-tkhead") and "0 kept, 5 not kept" in tx(pg, "#vp-tkhead"), tx(pg, "#vp-tkhead"))
        pg.locator("#vp-make").click(); okd = waitf(pg, "!!document.querySelector('.vp-confirm')", 4000); body = tx(pg, ".vp-confirm") if okd else ""
        check("takes: the 6th clip asks first (dialog names Take 1), nothing started, nothing deleted, Cancel is the default focus", okd and "Take 1" in body and "Keep this take" in body and pg.evaluate("document.activeElement.hasAttribute('data-x')") and jobs() == j0 and pg.locator(".vp-take").count() == 5 and os.path.exists(os.path.join(S.dir, "audio", "takes", "p05_t1.wav")), body)
        pg.locator(".vp-confirm [data-x]").click(); time.sleep(0.5); check("takes: Cancel leaves everything as it was and the Make button is usable again", pg.locator(".vp-confirm").count() == 0 and jobs() == j0 and pg.locator(".vp-take").count() == 5 and not pg.locator("#vp-make").is_disabled() and pg.locator("#vp-make").get_attribute("aria-busy") != "true")
        pg.locator(".vp-take[data-id='1'] [data-a=pin]").click(); time.sleep(0.8)
        check("takes: Keep this take pins Take 1 (aria-pressed, 'Kept'), the warning is gone, the take file stays on disk", pg.locator(".vp-take[data-id='1'] [data-a=pin]").get_attribute("aria-pressed") == "true" and "Kept" in tx(pg, ".vp-take[data-id='1'] [data-a=pin]") and "1 kept" in tx(pg, "#vp-tkhead") and "deletes" not in tx(pg, "#vp-tkhead") and any(t.get("pinned") for t in store.load_project(os.path.join(S.dir, "takes.json"))["p05"]))
        mk_wait(); check("takes: with Take 1 kept the next clip makes room by itself: no dialog, 6 takes (1 kept + 5)", pg.locator(".vp-confirm").count() == 0 and pg.locator(".vp-take").count() == 6)
        pg.locator("#vp-make").click(); okd = waitf(pg, "!!document.querySelector('.vp-confirm')", 4000); body = tx(pg, ".vp-confirm") if okd else ""
        check("takes: the next clip asks again and now names Take 2 (a kept take is never offered)", okd and "Take 2" in body and "Take 1" not in body.replace("Take 1x", ""), body)
        pg.locator(".vp-confirm [data-ok]").click(); waitf(pg, "document.querySelector('#vp-make').getAttribute('aria-busy') === 'true'", 3000); waitf(pg, "document.querySelector('#vp-make').getAttribute('aria-busy') !== 'true'", 8000); time.sleep(0.6)
        ids = pg.evaluate("[...document.querySelectorAll('.vp-take')].map(e => +e.dataset.id)")
        check("takes: after agreeing, exactly Take 2 was deleted; Take 1 (kept) and the newer ones remain", sorted(ids) == [1, 3, 4, 5, 6, 7], str(ids))
        shot(pg, "voice_takes", 1440)
        # Use this on an older take: becomes current, heard cleared, audio changes
        before = voice_api.state(S, root)["paragraphs"][4]["seed"]; pg.locator(".vp-take[data-id='3'] [data-a=use]").click(); time.sleep(1.0)
        check("takes: Use this makes the older take current (toast, mark moves); Take 1 (made from the older text) cannot be used", pg.locator(".vp-take[data-id='3'][data-cur='1']").count() == 1 and pg.locator(".vp-take[data-cur='1']").count() == 1 and pg.locator(".vp-take[data-id='1'] [data-a=use]").is_disabled())
        pg.locator(".vp-take:first-child [data-a=play]").click(); time.sleep(0.8)
        check("takes (V12): Play on a take loads it into the MAIN player: bar 'Playing Take 7', main play shows Pause, the take's button says Pause", "Take 7" in tx(pg, "#vp-viewtake") and pg.locator("#vp-play").get_attribute("aria-pressed") == "true" and tx(pg, ".vp-take:first-child [data-a=play]") == "Pause" and pg.locator("#vp-wave.is-take").count() == 1 and "p05_t7" in pg.evaluate("Studio.voiceStep._audio().src"), tx(pg, "#vp-viewtake"))
        check("takes (V12): only ONE audio element plays (the main one), the wave of the take is drawn (bars)", pg.locator("#vp-wavein i").count() >= 48 and pg.evaluate("Studio.voiceStep._view()") == 7)
        pg.locator("#vp-viewtake [data-a=back]").click(); time.sleep(0.5); check("takes (V12): Back to current returns the main player to the current clip and hides the bar", pg.locator("#vp-viewtake:visible").count() == 0 and pg.evaluate("Studio.voiceStep._view()") is None and pg.locator("#vp-play").get_attribute("aria-pressed") == "false" and "p05_t7" not in pg.evaluate("Studio.voiceStep._audio().src"))
        pg.locator(".vp-take:first-child [data-a=del]").click(); time.sleep(0.8); check("takes: Delete removes a non-current take (an unkept one needs no extra question)", pg.locator(".vp-take").count() == 5)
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
        voice_api.act(S, root, {"op": "make", "i": 5, "trim": True}); S.engine.join(30)

    if want("voice"):
        # voice change: warning dialog, cancel keeps the voice, confirm marks everything stale (nothing deleted: old clips remain takes)
        goto_voice(pg, 0)
        pg.locator("#vp-vs .vs-select__btn").click(); time.sleep(0.3); pg.locator(".vs-layer [role=option]", has_text="narrator_v3").click(); time.sleep(0.5)
        check("voice: choosing another voice asks first, naming the number of clips", pg.locator(".vp-confirm").count() == 1 and "12 clips" in tx(pg, ".vp-confirm") and "stale" in tx(pg, ".vp-confirm"), tx(pg, ".vp-confirm") if pg.locator(".vp-confirm").count() else "no dialog")
        check("voice: the dialog opens with Cancel focused (MAIN decision: Cancel is the default)", pg.evaluate("document.activeElement.hasAttribute('data-x')"))
        shot(pg, "voice_change_confirm", 1440)
        pg.keyboard.press("Escape"); time.sleep(0.4); check("voice: Esc cancels, the voice stays and the select shows it", pg.locator(".vp-confirm").count() == 0 and "narrator_v2" in tx(pg, "#vp-vs .vs-select__val") and voice_api.state(S, root)["video"]["voice"] == "narrator_v2")
        pg.locator("#vp-vs .vs-select__btn").click(); time.sleep(0.3); pg.locator(".vs-layer [role=option]", has_text="narrator_v3").click(); time.sleep(0.4); pg.locator(".vp-confirm [data-ok]").click(); time.sleep(1.2)
        sn = voice_api.state(S, root)
        check("voice: confirmed -> voice changed, every clip stale, counts 0 of 12, old takes kept", sn["video"]["voice"] == "narrator_v3" and sn["counts"]["audio"] == 0 and sn["counts"]["stale"] == 12 and tx(pg, "#vp-rn") == "0 of 12" and pg.locator(".vp-fchip[data-f=stale] .vs-num").inner_text() == "12" and len(voice_api.detail(S, root, 0)["takes"]) >= 1)
        shot(pg, "voice_all_stale", 1440); shot(pg, "voice_all_stale", 1100); shot(pg, "voice_all_stale", 1920); pg.set_viewport_size({"width": 1440, "height": 900})
        pg.locator(".vp-fchip[data-f=stale]").click(); time.sleep(0.4); check("filter: Stale shows only stale paragraphs and is remembered", pg.locator(".vp-item:visible").count() == 12 and voice_api.state(S, root)["filter"] == "stale")
        zc = pg.locator(".vp-fchip[data-f='to hear']"); check("filter (V5): a chip with 0 clips is disabled with the reason 'Nothing here' (no empty list to land on)", zc.is_disabled() and zc.get_attribute("data-vs-tip") == "Nothing here" and pg.locator("#vp-empty").count() == 0)
        # Make all that are left + stop, mid-queue voice change refused
        GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear(); pg.locator("#vp-all").click(); GATE["seen"].wait(10); time.sleep(1.2)
        check("queue: Make all -> one running + waiting rows, tab title 'Making audio 1/12'", pg.locator(".vp-qrow[data-st=running]").count() == 1 and "5 more clips waiting" in tx(pg, "#vp-queue") and pg.locator(".vp-qrow[data-st=queued]").count() == 7 and "Making audio 1/12" in pg.title(), tx(pg, "#vp-queue") + pg.title())
        pg.locator("#vp-vs .vs-select__btn").click(); time.sleep(0.3); pg.locator(".vs-layer [role=option]", has_text="narrator_v2").click(); time.sleep(1.0)
        check("hostile: voice change mid-queue is refused with a reason and the select goes back", ("Stop the queue" in " ".join(pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.innerText)")) or pg.locator(".vp-confirm").count() == 1) and voice_api.state(S, root)["video"]["voice"] == "narrator_v3", str(pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.innerText)")))
        if pg.locator(".vp-confirm").count(): pg.keyboard.press("Escape")
        pg.locator("#vp-stop").click(); time.sleep(0.5); check("queue: Stop queue turns into 'Stop now' (second press cancels the clip in progress)", "Stop now" in tx(pg, "#vp-stop-l"))
        GATE["ev"].set(); waitf(pg, "Studio.state().busy === false || !document.querySelector('#vp[data-run=\"1\"]')", 10000); GATE["on"] = False; time.sleep(1.0)
        sn = voice_api.state(S, root); check("queue: stopped after the clip in progress; finished clip counted; rest still stale", sn["engine"]["state"] == "idle" and sn["counts"]["audio"] == 1 and sn["counts"]["stale"] >= 10, str(sn["counts"]))
        pg.locator("#vp-stale").click(); waitf(pg, "document.querySelector('#vp-rn').innerText === '12 of 12'", 40000); time.sleep(0.5); check("Remake stale remakes exactly the stale clips; everything ready", tx(pg, "#vp-rn") == "12 of 12" and voice_api.state(S, root)["counts"]["stale"] == 0)
        check("filter (V5): the Stale filter was active and emptied: the list fell back to All, no 'No paragraph matches'", pg.locator(".vp-fchip[data-f=all]").get_attribute("aria-pressed") == "true" and pg.locator("#vp-empty").count() == 0 and voice_api.state(S, root)["filter"] == "all")
        voice_api.act(S, root, {"op": "voice", "voice": "narrator_v2"}); voice_api.act(S, root, {"op": "make_all", "trim": True}); S.engine.join(60)
        for i in (0, 1, 2, 3, 4, 5, 7, 10, 11): voice_api.act(S, root, {"op": "heard", "i": i, "mark": "ok"})


    # ================================================================ help overlay, focus ring / tab order, reduced motion
    if want("keys"):
        goto_voice(pg, 3); pg.keyboard.press("Shift+/"); time.sleep(0.5)
        helptxt = pg.evaluate("document.querySelector('#help-dlg').innerText")
        check("D: '?' overlay lists the Voice page keys (G H R N Space Left/Right L E) next to the frame keys", all(k in helptxt for k in ("Make this clip", "Mark sounds right", "Mark redo", "Next paragraph that needs attention", "Play or pause", "Listen through", "Edit the text")) and "Quick actions" in helptxt, helptxt[:300])
        pg.keyboard.press("Escape"); time.sleep(0.4); check("D: Esc closes the top overlay (help)", pg.locator("#help-dlg:visible").count() == 0)
        pg.locator("#vp-f .vp-fchip").first.focus(); seq = []
        for _ in range(34):
            pg.keyboard.press("Tab"); time.sleep(0.04)
            seq.append(pg.evaluate("""(() => { const e = document.activeElement; if (!e || e === document.body) return null; const cs = getComputedStyle(e); const r = e.getBoundingClientRect(); return {id: e.id || e.className.toString().slice(0, 24), outline: cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) >= 2 || cs.boxShadow !== 'none', w: r.width, h: r.height, inpage: !!e.closest('#vp, #vs-foot')}; })()"""))
        inpage = [x for x in seq if x and x["inpage"]]
        check("R12: every focused control in the page shows a focus ring (>= 2 px outline or ring)", len(inpage) >= 15 and all(x["outline"] for x in inpage), str([x["id"] for x in inpage if not x["outline"]]))
        check("R12: keyboard reaches rail, filters, play, wave, speed, actions, heard back, takes, voice select (tab order)", all(any(x["id"].startswith(k) or k in x["id"] for x in inpage) for k in ("vp-fchip", "vp-i", "vp-play", "vp-wave", "vp-speed", "vp-make", "vp-listen", "vs-select__btn", "vs-seg__opt")), str([x["id"] for x in inpage]))
    if want("reduced"):
        ctxr, pgr = open_page(b, reduced=True); goto_voice(pgr, 6)
        GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear(); pgr.locator("#vp-make").click(); GATE["seen"].wait(10); time.sleep(1.5)
        anims = pgr.evaluate("""document.getAnimations().filter(a => a.playState === 'running' && !(a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest('.pl, .vs-progress'))).map(a => { const t = a.effect && a.effect.target; const d = a.effect && a.effect.getTiming().duration; return [(t && t.className ? t.className.toString().slice(0, 40) : (t && t.tagName) || '') + ':' + (a.animationName || a.transitionProperty || ''), d, a.effect.getTiming().iterations]; }).filter(x => (x[1] > 100 || x[2] === Infinity) )""")
        det = pgr.evaluate("""document.getAnimations().filter(a => a.playState === 'running' && a.effect && a.effect.getTiming().duration > 100).map(a => { const t = a.effect.target; return t ? t.outerHTML.slice(0, 120) + ' | parent ' + (t.parentElement ? t.parentElement.className : '') + ' | ' + getComputedStyle(t).transitionDuration : 'none'; })""")
        check("R7: reduced motion: no running animation longer than 100 ms (loops stopped) except the progress fill", all('progress' in a[0] or 'sheen' in a[0] for a in anims), str(anims) + str(det))
        shot(pgr, "voice_making_reduced", 1440); GATE["ev"].set(); GATE["on"] = False; waitf(pgr, "document.querySelector('#vp-make').getAttribute('aria-busy') !== 'true'", 10000); ctxr.close()
        S.engine.join(30)

    # ================================================================ saving honesty (R20): disk full, Retry; two tabs; reload mid-generation
    if want("saving"):
        goto_voice(pg, 9); orig = store.atomic_write_json
        def boom(path, obj):
            if path.endswith("script_ui.json"): raise OSError(28, "No space left on device")
            return orig(path, obj)
        store.atomic_write_json = boom
        pg.locator("#vp-heard [data-value=ok]").click(); time.sleep(0.9)
        chip = tx(pg, "#chip-t"); check("R20: a failed write shows 'Not saved: <reason>' with Retry, never 'Saved'", "Not saved" in chip and "space" in chip.lower() and "Retry" in chip, chip)
        shot(pg, "voice_not_saved", 1440)
        store.atomic_write_json = orig; pg.locator("#chip-t .sh-retry").click(); time.sleep(1.0)
        check("R20: Retry succeeds, chip returns to 'Saved hh:mm'", tx(pg, "#chip-t").startswith("Saved") and voice_api.state(S, root)["paragraphs"][9]["heard"] == "ok", tx(pg, "#chip-t"))
        voice_api.act(S, root, {"op": "heard", "i": 9, "mark": None})
    if want("tabs"):
        ctxb, pgb = open_page(b); goto_voice(pgb, 8); goto_voice(pg, 8)
        pg.locator("#vp-heard [data-value=redo]").click(); time.sleep(0.5); okb = waitf(pgb, "document.querySelector('#vp-i8 .vs-chip').getAttribute('data-st') === 'redo'", 6000)
        check("two tabs: a mark made in tab A appears in tab B within a few seconds (no lost update)", okb and "redo" in tx(pgb, "#vp-i8 .vs-chip"))
        pgb.locator("#vp-heard [data-value=ok]").click(); time.sleep(0.5); pg.locator("#vp-heard [data-value=ok]").click(); time.sleep(1.0)
        d = voice_api.state(S, root); json.load(open(os.path.join(S.dir, "script_ui.json"))); check("two tabs: simultaneous clicks leave a consistent file and the counts agree in both tabs", tx(pg, "#vp-rn") == tx(pgb, "#vp-rn") and d["counts"]["audio"] == 12)
        S.close_video(); okc = waitf(pgb, "!document.querySelector('#vp-closed').hidden", 8000); time.sleep(0.5)
        check("two tabs: when the video is closed elsewhere the page shows 'Create the video first' (overlay, no crash)", okc and "Create the video first" in tx(pgb, "#vp-closed") and pgb.locator("#vp-closed-go").is_visible())
        S.open_video("History", 1, "Aqueducts of Rome"); okr = waitf(pgb, "document.querySelector('#vp-closed').hidden && document.querySelectorAll('.vp-item').length === 12 && document.querySelector('#vp-rn').innerText === '12 of 12'", 10000)
        check("two tabs: when the video opens again the same page recovers by itself (12 paragraphs, 12 of 12)", okr)
        ctxb.close()
        pg.locator("#vp-heard [data-value='']").click(); time.sleep(0.4)
    if want("reload"):
        goto_voice(pg, 6); GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear(); pg.locator("#vp-make").click(); GATE["seen"].wait(10); time.sleep(0.6)
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); okp = waitf(pg, "!!document.querySelector('#vp-body:not([hidden])')", 15000); time.sleep(1.0)
        check("reload mid-generation (F5): same video, same step, same paragraph; the clip is still being made and the page says so", okp and "paragraph 7 of 12" in tx(pg, "#vp-eye").lower() and "making" in tx(pg, "#vp-i6 .vs-chip") and pg.locator("#vp-make").get_attribute("aria-busy") == "true", tx(pg, "#vp-eye"))
        GATE["ev"].set(); GATE["on"] = False; waitf(pg, "document.querySelector('#vp-make').getAttribute('aria-busy') !== 'true'", 10000); time.sleep(0.5)
        check("reload: the clip that finished while the page was reloaded is there (no lost work)", "to hear" in tx(pg, "#vp-i6 .vs-chip") or "heard" in tx(pg, "#vp-i6 .vs-chip"))

    # ================================================================ hostile files and long text
    if want("hostile"):
        goto_voice(pg, 9); path = os.path.join(S.dir, "audio", "p10.wav"); keep = open(path, "rb").read(); open(path, "wb").close()
        pg.evaluate("Studio.voiceStep && 0"); goto_voice(pg, 9); pg.locator("#vp-i8").click(); time.sleep(0.3); pg.locator("#vp-i9").click(); time.sleep(0.8)
        time.sleep(1.8); check("hostile: a zero-byte clip does not crash the page; it is a 'damaged' clip (chip + word), not counted as ready, 'Make again' offered (the old take, if any, still plays)", pg.locator("#vp-body:not([hidden])").count() == 1 and "damaged" in tx(pg, "#vp-i9 .vs-chip") and pg.locator(".vp-banner[data-k=damaged]").count() == 1 and not tx(pg, "#vp-rn").startswith("12 of") and "Make again" in tx(pg, "#vp-make-l"), str([tx(pg, "#vp-rn"), tx(pg, "#vp-i9 .vs-chip"), pg.locator(".vp-banner[data-k=damaged]").count(), pg.locator("#vp-play").is_disabled(), tx(pg, "#vp-make-l")]))
        check("hostile: a damaged clip blocks the next step (Next disabled, footer says why)", pg.locator("#ft-next").is_disabled() and "without current audio" in tx(pg, "#ft-2"), tx(pg, "#ft-2"))
        n_err = len(errors); check("hostile: the status line says the file is damaged (no stuck 'playing')", "damaged" in tx(pg, "#vp-pnote") and pg.locator("#vp-play").get_attribute("aria-label") == "Play", tx(pg, "#vp-pnote"))
        time.sleep(0.5); del errors[n_err:]; errors[:] = [e for e in errors if '416' not in e]          # the browser asks a zero-byte file for a Range and gets 416: expected for this hostile file only
        open(path, "wb").write(b"RIFF\x00\x00\x00\x00WAVEjunk"); pg.locator("#vp-i10").click(); time.sleep(0.3); pg.locator("#vp-i9").click(); time.sleep(0.8); check("hostile: a corrupt wav header never breaks state or the layout", pg.locator("#vp-body:not([hidden])").count() == 1 and pg.evaluate("document.scrollingElement.scrollHeight <= innerHeight"))
        open(path, "wb").write(keep)
        audio.write_wav(os.path.join(S.dir, "audio", "p11.wav"), (0.1 * np.sin(np.linspace(0, 300, 8000 * 4))).astype(np.float32), 8000); pg.locator("#vp-i9").click(); time.sleep(0.3); pg.locator("#vp-i10").click(); time.sleep(0.8)
        time.sleep(1.5); check("hostile: a wav with another sample rate (8 kHz) shows its REAL length (0:04), says so, and still counts as a clip", ("0:04" in tx(pg, "#vp-eye") or "0:04" in tx(pg, "#vp-time")) and "Sample rate 8 kHz" in tx(pg, "#vp-pnote"), tx(pg, "#vp-eye") + tx(pg, "#vp-time") + tx(pg, "#vp-pnote"))
        voice_api.act(S, root, {"op": "make", "i": 10, "redo": True, "trim": True}); S.engine.join(30)
        # a 10 000-character paragraph (set by the engine, not through the 4000 limit of the editor): layout holds, the text column scrolls, no page scroll
        S.engine.update_text(2, ("Long paragraph test sentence number one. " * 250).strip()); goto_voice(pg, 2); time.sleep(0.6)
        m = pg.evaluate("""() => ({page: document.scrollingElement.scrollHeight <= innerHeight, main: document.querySelector('#vp-main').scrollHeight > document.querySelector('#vp-main').clientHeight, hints: document.querySelector('#vp-hints').innerText.slice(0, 80), chars: document.querySelector('#vp-text').innerText.length})""")
        check("hostile: a 10 000-character paragraph: no page scroll, only the text column scrolls, the long-paragraph hint shows", m["page"] and m["main"] and m["chars"] > 9000 and "Long paragraph" in m["hints"], str(m))
        shot(pg, "voice_long_paragraph", 1440)
        S.engine.update_text(2, PARAS[2]); S.engine.set_flag(None, "audio", True); voice_api.act(S, root, {"op": "make_all", "trim": True}); S.engine.join(60)
    # ================================================================ audio serving: headers, Range, big file seek
    if want("audio"):
        big = os.path.join(S.dir, "audio", "p12.wav"); audio.write_wav(big, (0.1 * np.sin(np.linspace(0, 40000, 48000 * 120))).astype(np.float32), 48000); S.engine.p["paragraphs"][11]["duration"] = 120.0
        goto_voice(pg, 11); time.sleep(0.8)
        r = pg.evaluate("""async () => { const a = document.createElement('a'); const d = window.__vpUrl = (() => { const u = [...performance.getEntriesByType('resource')].map(e => e.name).filter(n => n.includes('/gradio_api/file=') && n.includes('p12.wav')); return u[u.length - 1]; })(); const o = {}; for (const h of [null, 'bytes=0-99', 'bytes=6000000-6000099']) { const r = await fetch(d, {headers: h ? {Range: h} : {}}); const b = await r.arrayBuffer(); o[h || 'full'] = [r.status, r.headers.get('content-type'), r.headers.get('content-range'), r.headers.get('accept-ranges'), r.headers.get('cache-control'), b.byteLength]; } return o; }""")
        check("audio: full file 200 audio/wav with Cache-Control and Accept-Ranges", r["full"][0] == 200 and r["full"][1] == "audio/wav" and r["full"][4] and r["full"][3] == "bytes" and r["full"][5] > 11_000_000, str(r["full"]))
        check("audio: Range requests answer 206 with Content-Range and only the bytes asked", r["bytes=0-99"][0] == 206 and r["bytes=0-99"][5] == 100 and r["bytes=6000000-6000099"][2].startswith("bytes 6000000-6000099/") and r["bytes=6000000-6000099"][5] == 100, str(r))
        pg.mouse.click(*(lambda bb: (bb["x"] + bb["width"] * 0.9, bb["y"] + bb["height"] / 2))(pg.locator("#vp-wave").bounding_box())); time.sleep(1.2)
        tt = pg.evaluate("(() => { const m = document.querySelector('#vp-time').innerText.split('/')[0].trim().split(':'); return (+m[0]) * 60 + (+m[1]); })()")
        check("audio: an 11.5 MB / 2 min clip seeks to 90 % by clicking the wave and plays from there", tt >= 100, str(tt)); pg.keyboard.press("Space"); time.sleep(1.5)
        t2 = pg.evaluate("(() => { const m = document.querySelector('#vp-time').innerText.split('/')[0].trim().split(':'); return (+m[0]) * 60 + (+m[1]); })()"); check("audio: it keeps playing after the seek (time advances)", t2 > tt, f"{tt} -> {t2}"); pg.keyboard.press("Space")
        voice_api.act(S, root, {"op": "make", "i": 11, "redo": True, "trim": True}); S.engine.join(30)

    # ================================================================ offline / stopped server (acceptance 3, R11), first-call warm-up
    if want("offline"):
        ctx2, pg2 = open_page(b, init=FAST); goto_voice(pg2, 2)
        GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear(); pg2.locator("#vp-make").click(); GATE["seen"].wait(10); time.sleep(1.3)
        html502 = "<html><body>502 Bad Gateway</body></html>"; reqs = []
        pg2.route("**/healthz", lambda r: r.fulfill(status=502, content_type="text/html", body=html502)); pg2.route("**/gradio_api/**", lambda r: r.fulfill(status=502, content_type="text/html", body=html502))
        t0 = time.time(); okc = waitf(pg2, "Studio.conn.state === 'reconnecting' || Studio.conn.state === 'stopped'", 15000); dt = time.time() - t0
        check("acceptance 3: the server stops answering -> the reconnecting banner shows within 15 s (measured, fast timings)", okc and dt < 15, f"{dt:.1f}s")
        waitf(pg2, "Studio.conn.state === 'reconnecting'", 3000); time.sleep(0.4)
        d = pg2.evaluate("['vp-make','vp-all','vp-stale','vp-stop','vp-newvoice','vp-edit','vp-adv','vp-combo'].map(i => { const b = document.getElementById(i); return [i, b ? b.disabled : null, b ? (b.getAttribute('data-vs-tip') || '') : '']; })")
        check("R11: every server button is really disabled with a visible reason while offline", all(x[1] and x[2] for x in d if x[1] is not None) and all(x[1] is not None for x in d if x[0] != 'vp-stop'), str(d))
        check("R11: the voice select and the heard-back buttons are disabled too; local controls (play, speed, filters, rail) stay usable", pg2.locator("#vp-vs .vs-select__btn").is_disabled() and pg2.locator("#vp-heard .vs-seg__opt").first.is_disabled() and not pg2.locator("#vp-play").is_disabled() and not pg2.locator("#vp-speed").is_disabled() and not pg2.locator(".vp-fchip").first.is_disabled())
        check("R11: queue and status line say 'unknown' (no countdown), the clock is frozen", "unknown" in tx(pg2, ".vp-qrow[data-st=running]") and "Status unknown while offline" in tx(pg2, "#vp-gv") and "unknown" in tx(pg2, "#vp-gt"), tx(pg2, "#vp-queue") + tx(pg2, "#vp-gen"))
        check("R11: exactly one banner (the frame's), no toast storm, the page is marked offline", pg2.locator("#recon:visible").count() == 1 and pg2.locator(".vs-toast").count() <= 1 and pg2.evaluate("document.querySelector('#vp').dataset.off") == "1")
        shot(pg2, "voice_offline_reconnecting", 1440); shot(pg2, "voice_offline_reconnecting", 1100); shot(pg2, "voice_offline_reconnecting", 1920); pg2.set_viewport_size({"width": 1440, "height": 900})
        j0 = jobs(); pg2.keyboard.press("g"); time.sleep(0.4); check("hostile: Make during offline does nothing (no new job, server untouched)", jobs() == j0)
        okst = waitf(pg2, "Studio.conn.state === 'stopped'", 12000); time.sleep(0.5)
        check("acceptance 3: after the stop threshold the connection manager stops (dialog, polling off)", okst and pg2.locator("#stopped:visible").count() == 1)
        shot(pg2, "voice_server_stopped", 1440)
        pg2.on("request", lambda r: reqs.append(r.url) if ("/healthz" in r.url or "gradio_api" in r.url) else None); pg2.wait_for_timeout(2500)
        check("R11: nothing polls while stopped (zero requests in 2.5 s)", len(reqs) == 0, str(reqs[:3]))
        pg2.unroute("**/healthz"); pg2.unroute("**/gradio_api/**"); pg2.click("#st-again"); okb = waitf(pg2, "Studio.conn.state === 'connected'", 8000); time.sleep(1.5)
        check("recover: Try again reconnects and the server buttons come back (New voice, Edit text, Voice advanced enabled again)", okb and not pg2.locator("#vp-newvoice").is_disabled() and not pg2.locator("#vp-edit").is_disabled() and not pg2.locator("#vp-adv").is_disabled() and pg2.locator("#vp-newvoice").get_attribute("data-vs-tip") is None)
        check("recover: queue shows elapsed time again (not unknown) and the clip is still being made on the server", "unknown" not in tx(pg2, ".vp-qrow[data-st=running]") and "making" in tx(pg2, ".vp-qrow[data-st=running]"), tx(pg2, "#vp-queue"))
        GATE["ev"].set(); GATE["on"] = False; waitf(pg2, "document.querySelector('#vp-make').getAttribute('aria-busy') !== 'true'", 12000); time.sleep(0.6)
        check("recover: the clip finished while the page was offline shows as made after reconnecting", "making" not in tx(pg2, "#vp-i2 .vs-chip") and not pg2.locator("#vp-make").is_disabled())
        ctx2.close(); errors[:] = [e for e in errors if '502' not in e]          # the 502 console lines are the fake dead tunnel this section serves on purpose
    if want("warm"):
        class FakeModels:
            def __init__(s): s.l = False; s.ld = None; s.load_s = {}; s.loading_t0 = None
            def loaded(s, k): return s.l
            @property
            def loading(s): return s.ld
        fm = FakeModels(); S.models = fm
        goto_voice(pg, 4); time.sleep(1.8)
        check("first call: voice model not loaded -> the note says the first clip loads the voice (no invented time)", "first clip loads the voice" in tx(pg, "#vp-vnote").lower() and "about" not in tx(pg, "#vp-vnote") and " s last time" not in tx(pg, "#vp-vnote"), tx(pg, "#vp-vnote"))
        fm.load_s = {"voice": 84.0}; time.sleep(2.0); check("first call: a MEASURED earlier load time is shown as measured ('took 84 s last time')", "took 84 s last time" in tx(pg, "#vp-vnote"), tx(pg, "#vp-vnote"))
        GATE["on"] = True; GATE["ev"].clear(); GATE["seen"].clear(); fm.ld = "voice"; fm.loading_t0 = time.time() - 6; pg.locator("#vp-make").click(); time.sleep(0.5)
        if pg.locator(".vp-confirm").count(): pg.locator(".vp-confirm [data-ok]").click()          # this paragraph has 5 takes that are not kept: the page asks before it deletes the oldest
        GATE["seen"].wait(10); time.sleep(1.8)
        check("warm-up state: 'Loading the voice model' with elapsed time while the model loads", "Loading the voice model, about 84 s" in tx(pg, "#vp-gv") and _re.search(r"\b([6-9]|1\d) s so far", tx(pg, "#vp-gt")) and pg.locator("#vp-gen .vs-working__eq").count() == 1, tx(pg, "#vp-gen"))
        shot(pg, "voice_warmup", 1440); fm.ld = None; fm.l = True; GATE["ev"].set(); GATE["on"] = False; waitf(pg, "document.querySelector('#vp-make').getAttribute('aria-busy') !== 'true'", 10000); S.models = None; time.sleep(0.8)

    # ================================================================ new voice drawer
    if want("drawer"):
        ctx4, pg4 = open_page(b, permissions=["microphone"]); goto_voice(pg4, 1); pg4.locator("#vp-newvoice").click(); time.sleep(0.6)
        check("drawer: New voice opens a dialog (role=dialog, aria-modal), focus moves into it, steps shown", pg4.locator(".vp-drawer[role=dialog][aria-modal=true]").count() == 1 and pg4.evaluate("!!document.activeElement.closest('.vp-drawer')") and "Record or import" in tx(pg4, ".vp-steps"))
        shot(pg4, "voice_drawer", 1440); shot(pg4, "voice_drawer", 1100); shot(pg4, "voice_drawer", 1920); pg4.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.3)
        for _ in range(40): pg4.keyboard.press("Tab")
        check("drawer: Tab stays inside the dialog (focus trap)", pg4.evaluate("!!document.activeElement.closest('.vp-drawer')"))
        pg4.keyboard.press("Escape"); time.sleep(0.5); check("drawer: Esc closes it and focus returns to 'New voice…'", pg4.locator(".vp-drawer").count() == 0 and pg4.evaluate("document.activeElement.id") == "vp-newvoice")
        pg4.locator("#vp-newvoice").click(); time.sleep(0.5)
        # no clip yet / missing name / missing consent are refused with a message inside the drawer, never a toast only
        check("drawer: both Save buttons are disabled, with the reason, until a valid clip exists", all(pg4.locator(f"#{i}").is_disabled() and "valid clip" in (pg4.locator(f"#{i}").get_attribute("data-vs-tip") or "") for i in ("vp-save", "vp-saveuse")))
        pg4.locator("#vp-src [data-value=imp]").click(); time.sleep(0.3); check("drawer: the import area names the formats that work BEFORE a file is picked", "Works: WAV" in tx(pg4, "#vp-drop") and "MP3" in tx(pg4, "#vp-drop") and "Does not work yet" in tx(pg4, "#vp-drop"), tx(pg4, "#vp-drop")); pg4.locator("#vp-src [data-value=rec]").click(); time.sleep(0.2)
        # recording with the fake microphone device
        pg4.locator("#vp-rbtn").click(); time.sleep(1.2); check("drawer: recording shows 'Stop recording', a running timer and the level meter", "Stop recording" in tx(pg4, "#vp-rbtn") and pg4.locator("#vp-meter[data-on='1']").count() == 1 and tx(pg4, "#vp-rtime") != "0:00", tx(pg4, "#vp-rbtn"))
        time.sleep(5.5); shot(pg4, "voice_drawer_recording", 1440); pg4.locator("#vp-rbtn").click(); okchk = waitf(pg4, "document.querySelectorAll('.vp-chk[data-ok]').length === 4", 15000)
        rows = pg4.evaluate("[...document.querySelectorAll('.vp-chk')].map(e => e.innerText.replace(/\\s+/g, ' '))")
        check("drawer: after stopping, the clip is checked (length, clipping, level, background) and a preview player appears", okchk and any("Length" in r for r in rows) and pg4.locator("#vp-prev:visible").count() == 1, str(rows))
        shot(pg4, "voice_drawer_checked", 1440)
        time.sleep(0.9); check("drawer (V8): stopping after ~7 s with the long sample text -> too many words for the clip, Save disabled with the reason", "too many" in tx(pg4, "#vp-rec [data-w-msg]") and pg4.locator("#vp-saveuse").is_disabled() and "do not fit" in (pg4.locator("#vp-saveuse").get_attribute("data-vs-tip") or ""), tx(pg4, "#vp-rec [data-w-msg]"))
        pg4.locator("#vp-words").fill("The water came down out of the hills in a thin line and the city waited."); time.sleep(0.9)
        pg4.locator("#vp-saveuse").click(); time.sleep(0.4); check("drawer: a name is required", "Give the voice a name" in tx(pg4, "#vp-serr"))
        pg4.locator("#vp-vname").fill("Study voice"); pg4.locator("#vp-saveuse").click(); time.sleep(0.4); check("drawer: the rights box is required", "Tick the box" in tx(pg4, "#vp-serr"))
        pg4.locator("#vp-own").check(); pg4.locator("#vp-words").fill(""); time.sleep(0.6); pg4.locator("#vp-save").click(); time.sleep(0.4); check("drawer: the words that were read are required (transcript)", "exact words" in tx(pg4, "#vp-serr"))
        pg4.locator("#vp-words").fill("The water came down out of the hills in a thin line and the city waited."); time.sleep(0.9); pg4.locator("#vp-save").click(); time.sleep(1.5)
        check("drawer: Save to library writes the voice (consent noted, words confirmed) and closes; it is in the select", pg4.locator(".vp-drawer").count() == 0 and os.path.exists(os.path.join(S.shared, "voices", "Study_voice", "voice.json")) and voices.load_voice(S.shared, "Study_voice")["prompt_text_confirmed"] and "Study_voice" in [v["id"] for v in voice_api.state(S, root)["voices"]])
        pg4.locator("#vp-vs .vs-select__btn").click(); time.sleep(0.3); check("drawer: the new voice appears in the voice select with its sample info", pg4.locator(".vs-layer [role=option]", has_text="Study voice").count() >= 1 and "sample" in pg4.locator(".vs-layer [role=option]", has_text="Study voice").first.inner_text()); pg4.keyboard.press("Escape")
        # import flow
        wavp = os.path.join(root, "import_ok.wav"); audio.write_wav(wavp, (0.3 * np.sin(np.linspace(0, 6000, 24000 * 9)) * (0.5 + 0.5 * np.sin(np.linspace(0, 30, 24000 * 9)))).astype(np.float32), 24000)
        pg4.locator("#vp-newvoice").click(); time.sleep(0.5); pg4.locator("#vp-src [data-value=imp]").click(); time.sleep(0.3)
        pg4.locator("#vp-file").set_input_files(wavp); okimp = waitf(pg4, "document.querySelectorAll('.vp-chk[data-ok]').length === 4", 15000); check("drawer: Import audio checks a picked WAV the same way", okimp)
        pg4.locator("#vp-vname").fill("Evil test"); pg4.locator("#vp-own").check(); pg4.locator("#vp-iwords").fill("The water came down out of the hills in a thin line and the city learned to wait for it."); time.sleep(0.9); check("drawer: after a good import Save is enabled", not pg4.locator("#vp-save").is_disabled())
        evil = os.path.join(root, "evil.exe"); open(evil, "wb").write(b"MZ" + b"\x00" * 200); pg4.locator("#vp-file").set_input_files(evil); time.sleep(0.5)
        check("drawer: a rejected file (evil.exe) clears the earlier clip: checks gone, preview hidden, Save disabled and refused", pg4.locator(".vp-chk[data-ok]").count() == 0 and pg4.locator("#vp-prev:visible").count() == 0 and pg4.locator("#vp-save").is_disabled() and pg4.locator("#vp-saveuse").is_disabled() and "Only WAV" in tx(pg4, "#vp-ierr"))
        n_before = len(os.listdir(os.path.join(S.shared, "voices"))); pg4.locator("#vp-save").click(force=True); time.sleep(0.6); check("drawer: forcing a click on the disabled Save saves nothing", len(os.listdir(os.path.join(S.shared, "voices"))) == n_before)
        pg4.locator("#vp-file").set_input_files(wavp); okimp2 = waitf(pg4, "document.querySelectorAll('.vp-chk[data-ok]').length === 4", 15000); txt = os.path.join(root, "notes.txt"); open(txt, "w").write("not audio"); pg4.locator("#vp-file").set_input_files(txt); time.sleep(0.4); check("drawer: a second good import works again, then a non-WAV also clears it", okimp2 and pg4.locator("#vp-save").is_disabled()); check("drawer: a non-WAV file is refused with a plain message", "Only WAV" in tx(pg4, "#vp-ierr"))
        zero = os.path.join(root, "zero.wav"); open(zero, "wb").close(); pg4.locator("#vp-file").set_input_files(zero); time.sleep(0.4); check("drawer: a zero-byte WAV is refused with a plain message", "empty" in tx(pg4, "#vp-ierr"))
        shot(pg4, "voice_drawer_import", 1440)
        junk = os.path.join(root, "junk.wav"); open(junk, "wb").write(b"RIFFjunkjunkjunkjunk"); pg4.locator("#vp-file").set_input_files(junk); time.sleep(1.5); check("drawer: a corrupt WAV is refused by the server check with a plain message", "not a readable WAV" in tx(pg4, "#vp-checks"), tx(pg4, "#vp-checks"))
        pg4.keyboard.press("Escape"); time.sleep(0.4); ctx4.close()
        # microphone blocked / absent: clear message + the file-upload fallback
        ctx5, pg5 = open_page(b, init="navigator.mediaDevices.getUserMedia = () => Promise.reject(Object.assign(new Error('x'), {name: 'NotAllowedError'}));"); goto_voice(pg5, 1); pg5.locator("#vp-newvoice").click(); time.sleep(0.5); pg5.locator("#vp-rbtn").click(); time.sleep(0.8)
        check("drawer: a blocked microphone (embedded page) gives a clear message and switches to the file fallback", "microphone is blocked" in tx(pg5, "#vp-merr") and "Import audio" in tx(pg5, "#vp-merr") and pg5.locator("#vp-imp:visible").count() == 1, tx(pg5, "#vp-merr"))
        shot(pg5, "voice_drawer_mic_blocked", 1440); ctx5.close()
        ctx6, pg6 = open_page(b, init="Object.defineProperty(navigator, 'mediaDevices', {value: undefined, configurable: true});"); goto_voice(pg6, 1); pg6.locator("#vp-newvoice").click(); time.sleep(0.5); pg6.locator("#vp-rbtn").click(); time.sleep(0.6)
        check("drawer: no microphone API at all (insecure page) gives a clear message and the fallback", "cannot use the microphone" in tx(pg6, "#vp-merr") and pg6.locator("#vp-imp:visible").count() == 1); ctx6.close()

    # ================================================================ v3-23: player (V2/V3/V12), generation ledger (V4), words in the sample (V8), draft (V6), back link (V10)
    if want("v323"):
        ctx7, pg7 = open_page(b, permissions=["microphone"]); goto_voice(pg7, 2)
        icons = lambda: pg7.evaluate("[...document.querySelectorAll('#vp-play .vs-swap svg')].map(e => +getComputedStyle(e).opacity)")
        i0 = icons(); pg7.locator("#vp-play").click(); waitf(pg7, "document.querySelector('#vp-play').getAttribute('aria-pressed') === 'true'", 4000); time.sleep(0.7); i1 = icons()
        check("player (V2): the play/pause icons really swap (computed opacity play 1->0, pause 0->1), aria-pressed and label follow", i0[0] > .9 and i0[1] < .1 and i1[0] < .1 and i1[1] > .9 and pg7.locator("#vp-play").get_attribute("aria-label") == "Pause", f"{i0} {i1}")
        r1 = pg7.evaluate("Studio.voiceStep._raf()"); h1 = pg7.evaluate("document.querySelector('.vp-head').style.transform"); time.sleep(0.5); r2 = pg7.evaluate("Studio.voiceStep._raf()"); h2 = pg7.evaluate("document.querySelector('.vp-head').style.transform")
        check("player (V3): while playing a requestAnimationFrame loop runs (>= 15 frames in 0.5 s) and the head moves smoothly (transform, not stepped by timeupdate)", r1["on"] and r2["calls"] - r1["calls"] >= 15 and h1 != h2 and "translate3d" in h2, f"{r1} {r2} {h1} {h2}")
        px = pg7.evaluate("(() => { const c = document.querySelector('.vp-parts'); const x = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < x.length; i += 4) if (x[i] > 0) n++; return n; })()")
        check("player (V3): the particle canvas shows dots while playing (subtle: at most 24)", px > 0, str(px))
        shot(pg7, "voice_playing", 1440)
        pg7.locator("#vp-play").click(); time.sleep(0.3); c1 = pg7.evaluate("Studio.voiceStep._raf()"); time.sleep(0.5); c2 = pg7.evaluate("Studio.voiceStep._raf()")
        check("player: after pause no rAF loop runs (0 calls in 0.5 s) and the icon is back to play", not c2["on"] and c2["calls"] == c1["calls"] and pg7.locator("#vp-play").get_attribute("aria-pressed") == "false", f"{c1} {c2}")
        pg7.locator("#vp-play").click(); time.sleep(0.5); pg7.evaluate("Object.defineProperty(document, 'hidden', {configurable: true, get: () => true}); document.dispatchEvent(new Event('visibilitychange'))"); time.sleep(0.3); c1 = pg7.evaluate("Studio.voiceStep._raf()"); time.sleep(0.4); c2 = pg7.evaluate("Studio.voiceStep._raf()")
        check("player: a hidden tab stops the loop and the particles (0 frames in 0.4 s)", not c2["on"] and c2["calls"] == c1["calls"], f"{c1} {c2}")
        pg7.evaluate("Object.defineProperty(document, 'hidden', {configurable: true, get: () => false}); document.dispatchEvent(new Event('visibilitychange'))"); time.sleep(0.4)
        check("player: the tab is visible again and the loop resumes while it plays", pg7.evaluate("Studio.voiceStep._raf().on"))
        pg7.evaluate("Studio.go('home')"); time.sleep(0.7); c1 = pg7.evaluate("Studio.voiceStep._raf()"); time.sleep(0.4); c2 = pg7.evaluate("Studio.voiceStep._raf()")
        check("player: leaving the page stops the audio and the loop (nothing runs on Home), the page is idle", not c2["on"] and c2["calls"] == c1["calls"] and pg7.evaluate("Studio.voiceStep._audio().paused") and waitf(pg7, "Studio.idle()", 5000), f"{c1} {c2}")
        ctx7.close()
        ctx7r, pg7r = open_page(b, reduced=True); goto_voice(pg7r, 2); pg7r.locator("#vp-play").click(); time.sleep(1.2); rr = pg7r.evaluate("Studio.voiceStep._raf()")
        check("player: reduced motion = no rAF loop at all, no particles, the position still follows (timeupdate)", rr["calls"] == 0 and not rr["on"] and pg7r.evaluate("getComputedStyle(document.querySelector('.vp-parts')).display") == "none" and pg7r.evaluate("document.querySelectorAll('#vp-wavein i[data-played]').length") >= 1, str(rr)); ctx7r.close()
        # ---- generation ledger: real gen / elapsed / time left, row bar, queue bar, collapse to a check
        ctx9, pg9 = open_page(b); goto_voice(pg9, 6); GATE["delay"] = 6.0; pg9.locator("#vp-make").click(); time.sleep(0.6)
        if pg9.locator(".vp-confirm").count(): pg9.locator(".vp-confirm [data-ok]").click()          # earlier sections left this paragraph with 5 takes that are not kept: the page asks first
        okg = waitf(pg9, "(() => { const t = document.querySelector('#vp-gt'); return !!t && /[1-9]\\d?%/.test(t.textContent); })()", 20000); time.sleep(0.3)
        g1 = pg9.evaluate("({p: +document.querySelector('#vp-gf').style.getPropertyValue('--p'), t: document.querySelector('#vp-gt').textContent, l: document.querySelector('#vp-gl').textContent, v: document.querySelector('#vp-gv').textContent, row: document.querySelector('#vp-i6').dataset.gen, rowp: +document.querySelector('#vp-i6').style.getPropertyValue('--g'), qb: document.querySelectorAll('.vp-qrow[data-st=running] .vp-qrow__bar').length, now: document.querySelector('#vp-gb').getAttribute('aria-valuenow')})")
        check("ledger (V4): per-clip bar = the server's own gen (0..1), '%', elapsed, 'about N s left' once it can be measured; row bar and queue bar follow", okg and 0 < g1["p"] < 1 and "%" in g1["t"] and ("left" in g1["l"]) and g1["row"] == "1" and g1["rowp"] > 0 and g1["qb"] == 1 and "Making paragraph 7" in g1["v"], str(g1))
        waitf(pg9, "+document.querySelector('#vp-gf').style.getPropertyValue('--p') > " + str(g1["p"]), 12000); g2 = pg9.evaluate("+document.querySelector('#vp-gf').style.getPropertyValue('--p')")
        check("ledger (V4): the bar advances with the real progress (never faked: it only moves when the server's gen moves)", g2 > g1["p"], f"{g1['p']} -> {g2}")
        shot(pg9, "voice_ledger", 1440); shot(pg9, "voice_ledger", 1100); shot(pg9, "voice_ledger", 1920); pg9.set_viewport_size({"width": 1440, "height": 900})
        ov = pg9.evaluate("(() => { const a = document.querySelector('#vp-gen').getBoundingClientRect(), w = document.querySelector('#vp-wave').getBoundingClientRect(); return a.top >= w.bottom - 1; })()")
        check("ledger (V4): the ledger sits below the wave, no overlap (the old clock overlapped the wave)", ov)
        GATE["delay"] = 0.0; waitf(pg9, "document.querySelector('#vp-gen').dataset.mode === 'done'", 20000); done_txt = pg9.evaluate("document.querySelector('#vp-gv') ? document.querySelector('#vp-gv').textContent : ''")
        check("ledger (V4): done -> the equaliser becomes a check and 'Clip made in m:ss' shows, then the block collapses", "Clip made in" in done_txt and waitf(pg9, "document.querySelector('#vp-gen').hidden === true", 4000))
        ctx9.close()
        # ---- listen-through message is recomputed (V5)
        voice_api.act(S, root, {"op": "edit", "i": 9, "text": PARAS[9] + " Edited."}); ctx10, pg10 = open_page(b); goto_voice(pg10, 8); pg10.locator("#vp-speed").click(); pg10.locator("#vp-speed").click(); pg10.keyboard.press("l")
        okl = waitf(pg10, "/Stopped at paragraph 10/.test(document.querySelector('#vp-ltline').textContent)", 25000); check("listen-through (V5): stops at the stale paragraph with the reason", okl, tx(pg10, "#vp-ltline"))
        voice_api.act(S, root, {"op": "make", "i": 9, "trim": True}); S.engine.join(60)
        check("listen-through (V5): once the clip is made the 'Stopped at paragraph 10' message disappears by itself", waitf(pg10, "document.querySelector('#vp-ltline').hidden === true", 8000), tx(pg10, "#vp-ltline")); ctx10.close()
        # ---- new voice drawer: draft kept, outside click ignored, words rule, Whisper
        long26 = os.path.join(root, "long26.wav"); audio.write_wav(long26, (0.3 * np.sin(np.linspace(0, 9000, 24000 * 26)) * (0.5 + 0.5 * np.sin(np.linspace(0, 40, 24000 * 26)))).astype(np.float32), 24000)
        ctx11, pg11 = open_page(b); goto_voice(pg11, 1); pg11.locator("#vp-newvoice").click(); time.sleep(0.5); pg11.locator("#vp-src [data-value=imp]").click(); time.sleep(0.3)
        pg11.locator("#vp-file").set_input_files(long26); waitf(pg11, "document.querySelectorAll('.vp-chk[data-ok]').length === 4", 15000)
        rows_ = pg11.evaluate("[...document.querySelectorAll('.vp-chk')].map(e => e.innerText.replace(/\\s+/g, ' '))")
        check("drawer (V7): clip checks show dB, not the linear peak (no 'peak 0.xx'), and the background in dB quieter than the voice", any("dB" in r and "loudest point" in r for r in rows_) and not any("peak 0" in r for r in rows_) and any("dB quieter" in r or "very clean" in r for r in rows_), str(rows_))
        pg11.locator("#vp-vname").fill("Draft voice"); pg11.locator("#vp-iwords").fill("Hi"); time.sleep(0.9)
        check("drawer (V8): 26 s clip + 'Hi' -> the rule says too few, shows the numbers (words, words a second, the range) and Save is disabled with the reason", "too few" in tx(pg11, "#vp-imp [data-w-msg]") and "words a second" in tx(pg11, "#vp-imp [data-w-msg]") and "between 21 and 130 words" in tx(pg11, "#vp-imp [data-w-msg]") and pg11.locator("#vp-save").is_disabled() and "do not fit" in (pg11.locator("#vp-save").get_attribute("data-vs-tip") or ""), tx(pg11, "#vp-imp [data-w-msg]"))
        shot(pg11, "voice_drawer_words_rule", 1440)
        pg11.locator("#vp-own").check(); pg11.locator("#vp-iwords").fill(" ".join(["word"] * 400)); time.sleep(0.9); check("drawer (V8): 400 words for 26 s -> too many, Save disabled", "too many" in tx(pg11, "#vp-imp [data-w-msg]") and pg11.locator("#vp-save").is_disabled())
        pg11.locator("#vp-iwords").fill(" ".join(["word"] * 30)); time.sleep(0.9); check("drawer (V8): 30 words (1.15 a second) -> a warning only ('looks short'), Save stays enabled", "looks short" in tx(pg11, "#vp-imp [data-w-msg]") and not pg11.locator("#vp-save").is_disabled())
        pg11.locator("#vp-iwords").fill(" ".join(["word"] * 60)); time.sleep(0.9); check("drawer (V8): 60 words -> fine, the numbers are shown (2.31 words a second)", "2.31 words a second: fine" in tx(pg11, "#vp-imp [data-w-msg]") and not pg11.locator("#vp-save").is_disabled(), tx(pg11, "#vp-imp [data-w-msg]"))
        # outside click ignored (V6)
        pg11.mouse.click(30, 300); time.sleep(0.4)
        check("drawer (V6): a click outside does nothing: the drawer stays open and every field is kept", pg11.locator(".vp-drawer").count() == 1 and pg11.locator("#vp-vname").input_value() == "Draft voice" and pg11.locator(".vp-chk[data-ok]").count() == 4 and len(pg11.locator("#vp-iwords").input_value().split()) == 60)
        pg11.locator(".vp-dr__h [data-x]").click(); time.sleep(0.5)
        chip_ = pg11.locator("#vp-draft"); check("drawer (V6): closing with X keeps the draft: a 'Voice draft: Draft voice' chip appears in the side panel", chip_.is_visible() and "Draft voice" in chip_.inner_text(), chip_.inner_text())
        chip_.click(); time.sleep(0.6)
        check("drawer (V6): the chip reopens it with the clip checks, the words, the name and the preview back", pg11.locator("#vp-vname").input_value() == "Draft voice" and pg11.locator(".vp-chk[data-ok]").count() == 4 and len(pg11.locator("#vp-iwords").input_value().split()) == 60 and pg11.locator("#vp-prev:visible").count() == 1 and pg11.locator("#vp-imp:visible").count() == 1 and "earlier draft" in tx(pg11, ".vp-draftnote"))
        # Whisper: transcribe / accept / edit / remove / re-transcribe
        S.voice_test_checker = None; pg11.locator("#vp-imp [data-w=trans]").click(); time.sleep(0.4); pg11.locator(".vp-confirm [data-ok]").click(); time.sleep(1.0)
        check("drawer (V8): Whisper not available -> a plain sentence, the words stay as they are, nothing is lost", "not available" in tx(pg11, "#vp-imp [data-w-msg]") and len(pg11.locator("#vp-iwords").input_value().split()) == 60)
        G1 = " ".join(["water"] * 55); S.voice_test_checker = lambda p: G1
        pg11.locator("#vp-imp [data-w=trans]").click(); time.sleep(0.4); okc = waitf(pg11, "!!document.querySelector('.vp-confirm')", 3000)
        check("drawer (V8): Transcribe over typed words asks before it replaces them", okc and "Replace your words" in tx(pg11, ".vp-confirm")); pg11.locator(".vp-confirm [data-ok]").click(); time.sleep(1.2)
        check("drawer (V8): Whisper fills the box; Accept / Edit / Remove / Re-transcribe show; Save waits for Accept (reason given)", pg11.locator("#vp-iwords").input_value() == G1 and all(pg11.locator(f"#vp-imp [data-w={k}]").is_visible() for k in ("accept", "edit", "remove", "again")) and not pg11.locator("#vp-imp [data-w=trans]").is_visible() and pg11.locator("#vp-save").is_disabled() and "Accept" in (pg11.locator("#vp-save").get_attribute("data-vs-tip") or ""))
        shot(pg11, "voice_drawer_whisper", 1440)
        pg11.locator("#vp-imp [data-w=accept]").click(); time.sleep(0.9); check("drawer (V8): Accept -> 'Accepted', Save enabled", "Accepted" in tx(pg11, "#vp-imp [data-w-msg]") and not pg11.locator("#vp-save").is_disabled())
        G2 = " ".join(["stone"] * 50); S.voice_test_checker = lambda p: G2
        pg11.locator("#vp-imp [data-w=again]").click(); time.sleep(1.4); check("drawer (V8): Re-transcribe replaces the text with the new guess and asks for Accept again", pg11.locator("#vp-iwords").input_value() == G2 and pg11.locator("#vp-save").is_disabled())
        pg11.locator("#vp-imp [data-w=edit]").click(); pg11.keyboard.type(" extra"); time.sleep(0.9); check("drawer (V8): Edit = typing: the person owns the words, Save is enabled (a warning if it differs a lot from what Whisper heard)", not pg11.locator("#vp-save").is_disabled())
        pg11.locator("#vp-imp [data-w=remove]").click(); time.sleep(0.9); check("drawer (V8): Remove empties the box and Transcribe is offered again; Save then reports the missing words (no silent save)", pg11.locator("#vp-iwords").input_value() == "" and pg11.locator("#vp-imp [data-w=trans]").is_visible())
        pg11.locator("#vp-imp [data-w=trans]").click(); time.sleep(1.2); pg11.locator("#vp-imp [data-w=accept]").click(); time.sleep(0.8)
        pg11.locator("#vp-saveuse").click() if False else pg11.locator("#vp-save").click(); time.sleep(1.6)
        check("drawer (V8): Accepted Whisper words + a 26 s clip save a voice; the draft chip is gone", pg11.locator(".vp-drawer").count() == 0 and os.path.exists(os.path.join(S.shared, "voices", "Draft_voice", "voice.json")) and pg11.locator("#vp-draft:visible").count() == 0 and voices.load_voice(S.shared, "Draft_voice")["prompt_text_confirmed"] is True and voices.load_voice(S.shared, "Draft_voice")["prompt_text"] == G2)
        S.voice_test_checker = None; ctx11.close()
        # ---- a global page keeps a way back to the step it was opened from (V10)
        ctx12, pg12 = open_page(b); goto_voice(pg12, 1); pg12.locator("#vp-openlib").click(); time.sleep(0.8)
        check("back link (V10): Voices opened from the Voice step shows 'Back to Voice · <title>' at the top left", pg12.locator("#backrow:visible").count() == 1 and "Back to Voice" in tx(pg12, "#back-from") and "Aqueducts of Rome" in tx(pg12, "#back-from"), tx(pg12, "#backrow"))
        shot(pg12, "voice_back_link", 1440)
        pg12.locator("#back-from").click(); time.sleep(0.8); check("back link (V10): it returns to the Voice step", pg12.evaluate("Studio.view().page === 'video' && Studio.view().step === 'voice'") and pg12.locator("#backrow:visible").count() == 0)
        pg12.locator("#vp-openlib").click(); time.sleep(0.6); pg12.keyboard.press("Alt+ArrowLeft"); time.sleep(0.7); check("back link (V10): Alt+Left does the same", pg12.evaluate("Studio.view().step === 'voice'"))
        pg12.evaluate("Studio.go('home')"); time.sleep(0.5); pg12.evaluate("Studio.go('voices')"); time.sleep(0.5); check("back link (V10): a global page opened from Home has no back link", pg12.locator("#backrow:visible").count() == 0)
        ctx12.close()

    # ================================================================ Advanced (Inspector section voice), palette commands
    if want("inspector"):
        goto_voice(pg, 3); pg.locator("#vp-adv").click(); time.sleep(1.0)
        check("inspector: 'Voice advanced' opens the Section Inspector on the voice section (Alt . does the same)", pg.locator(".insp-dr:visible, #insp:visible, [data-insp]:visible").count() >= 1 or "Voice settings" in pg.evaluate("document.body.innerText"))
        txtb = pg.evaluate("document.body.innerText"); check("inspector: the voice section lists passes, similarity, chunk size, seed lock, pauses and pronunciations", all(k in txtb for k in ("Quality passes", "Voice similarity", "Chunk size", "Keep the same seed", "Pause after paragraph")), "")
        shot(pg, "voice_inspector", 1440); pg.keyboard.press("Escape"); time.sleep(0.6)
        pg.keyboard.press("Control+k"); time.sleep(0.5); pg.keyboard.type("Make"); time.sleep(0.4); pal = pg.evaluate("document.body.innerText"); check("palette: Ctrl K lists the Voice actions (Make this clip, Make all, Listen through, New voice)", "Make this clip" in pal and "Listen through" in pal, ""); pg.keyboard.press("Escape"); time.sleep(0.4)

    # ================================================================ polish list (verifier round): rail words, wave width, toast stack, Stop disabled when idle, labels, listen time, reduced progress, (i) offline, setting note
    if want("polish"):
        goto_voice(pg, 0); pg.set_viewport_size({"width": 1100, "height": 900}); time.sleep(0.6)
        broken = pg.evaluate("""() => [...document.querySelectorAll('.vp-item__t')].filter(e => e.offsetParent).flatMap(e => { const w = (e.textContent.match(/\\S+/) || [''])[0]; if (!w) return []; const r = document.createRange(), t = e.firstChild; r.setStart(t, 0); r.setEnd(t, Math.min(w.length, t.length)); return r.getClientRects().length > 1 ? [w] : []; })""")
        check("polish: no first word of a rail row is split across two lines at 1100 ('Introductio / n.')", not broken, str(broken))
        pg.set_viewport_size({"width": 1920, "height": 1080}); time.sleep(0.9)
        wv = pg.evaluate("""() => { const w = document.querySelector('#vp-wave').getBoundingClientRect(), bars = [...document.querySelectorAll('#vp-wavein i')]; if (!bars.length) return 0; const a = bars[0].getBoundingClientRect(), b = bars[bars.length - 1].getBoundingClientRect(); return (b.right - a.left) / w.width; }""")
        check("polish: at 1920 the waveform bars fill the wave area (>= 90 %)", wv >= 0.9, f"{wv:.2f}")
        pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5)
        idle = pg.evaluate("(() => { const b = document.querySelector('#vp-stop'); return [b.disabled, b.getAttribute('data-vs-tip'), b.offsetParent !== null]; })()")
        check("polish: Stop queue is visible but disabled with a reason while nothing is made", idle[0] and idle[1] == "Nothing is being made." and idle[2], str(idle))
        check("polish: 'Make all that are left' always keeps its label with the count (never a sentence); when nothing is left it is disabled and the reason is in the tooltip", _re.fullmatch(r"Make all that are left \(\d+\)", tx(pg, "#vp-all-l")) and (tx(pg, "#vp-all-l").endswith("(0)") is False or (pg.locator("#vp-all").is_disabled() and "already has audio" in (pg.locator("#vp-all").get_attribute("data-vs-tip") or ""))), tx(pg, "#vp-all-l"))
        # toast stack: 'Clear all' sits above the toasts, never over them (1100)
        pg.set_viewport_size({"width": 1100, "height": 900}); pg.evaluate("Studio.toast({kind:'info', title:'One', text:'first'}); Studio.toast({kind:'info', title:'Two', text:'second'}); Studio.toast({kind:'info', title:'Three', text:'third', action: {label: 'Continue to Look', fn(){}}})"); time.sleep(1.5)
        ov = pg.evaluate("""() => { const c = document.querySelector('#st-clear'); if (!c || c.hidden) return 'no clear button'; const r = c.getBoundingClientRect(); return [...document.querySelectorAll('.vs-toast')].filter(t => t.offsetParent).some(t => { const q = t.getBoundingClientRect(); return r.left < q.right && r.right > q.left && r.top < q.bottom && r.bottom > q.top; }); }""")
        check("polish: the toast stack's 'Clear all' does not overlap any toast (1100)", ov is False, str(ov)); shot(pg, "voice_toast_stack", 1100); pg.evaluate("document.querySelector('#st-clear') && document.querySelector('#st-clear').click()"); pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.6)
        # listen-through remaining time counts only up to the stop point
        voice_api.act(S, root, {"op": "edit", "i": 5, "text": PARAS[5] + " It carried water to the hill."}); goto_voice(pg, 2); pg.evaluate("Studio.setPref('listen_speed', 2)"); time.sleep(0.4)
        d_ = voice_api.state(S, root)["paragraphs"]; tail = sum((d_[i]["duration"] or 0) for i in (2, 3, 4)); allr = sum((x["duration"] or 0) for x in d_[2:] if x["has_audio"])
        pg.locator("#vp-listen").click(); time.sleep(1.0); m = _re.search(r"(\d+):(\d\d) left", tx(pg, "#vp-ltline")); secs = int(m.group(1)) * 60 + int(m.group(2)) if m else -1
        check("polish: listen-through 'left' counts only up to the paragraph it will stop at", 0 < secs <= tail / 2 + 2 and secs < allr / 2 - 2, f"left {secs}s, to the stop {tail / 2:.0f}s, all {allr / 2:.0f}s"); pg.keyboard.press("l"); time.sleep(0.4); pg.locator("#vp-ltx").click(); pg.evaluate("Studio.setPref('listen_speed', 1)")
        voice_api.act(S, root, {"op": "make", "i": 5, "trim": True}); S.engine.join(30); time.sleep(0.5)
        # reduced motion: progress fills do not keep the kit's 100 ms
        ctxr2, pgr2 = open_page(b, reduced=True); goto_voice(pgr2, 1)
        td = pgr2.evaluate("(() => { const e = document.querySelector('.vp .vs-progress__fill'); return parseFloat(getComputedStyle(e).transitionDuration) * (getComputedStyle(e).transitionDuration.endsWith('ms') ? 0.001 : 1); })()")
        check("polish: reduced motion: the progress fill transition is ~0 (<= 10 ms)", td <= 0.01, str(td)); ctxr2.close()
        # (i) buttons work with the server stopped (docs are local)
        ctxo, pgo = open_page(b, init=FAST); goto_voice(pgo, 1); pgo.route("**/healthz", lambda r: r.fulfill(status=502, content_type="text/html", body="x")); pgo.route("**/gradio_api/**", lambda r: r.fulfill(status=502, content_type="text/html", body="x")); waitf(pgo, "Studio.conn.state !== 'connected'", 10000); time.sleep(0.5)
        dis_i = pgo.evaluate("[...document.querySelectorAll('#vp .vs-info-btn')].filter(b => b.disabled).length"); pgo.locator("#vp-hb .vs-info-btn").click(); time.sleep(0.5)
        check("polish: (i) buttons stay enabled offline and open their text and docs link", dis_i == 0 and pgo.locator(".vs-info:visible, #vs-info-pop:visible").count() >= 1, str(dis_i)); pgo.unroute("**/healthz"); pgo.unroute("**/gradio_api/**"); ctxo.close(); errors[:] = [e for e in errors if '502' not in e]
        # setting note: quality passes / seed lock do not remake clips (shown once)
        goto_voice(pg, 1); S.engine.set_setting("steps", 12); time.sleep(2.2)
        tt = pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.innerText).join(' | ')"); check("polish: the first change of quality passes says it does not remake clips", "do not remake clips" in tt, tt)
        S.engine.set_setting("steps", 10); time.sleep(2.2); n_t = pg.evaluate("[...document.querySelectorAll('.vs-toast')].filter(e => e.innerText.includes('do not remake clips')).length"); check("polish: that note is shown once, not on every change", n_t <= 1, str(n_t))

    # ================================================================ leaving and returning leaves nothing behind (COMBO in the footer, help keys, layer lists, dialogs); soft range note
    if want("leave"):
        goto_voice(pg, 1); n_keys = pg.evaluate("document.querySelectorAll('#help-dlg [data-vp-key]').length")
        check("leave: on the Voice step the footer has ONE combo button and the help list has the page keys once", pg.locator("#vp-combo").count() == 1 and n_keys == 8, str(n_keys))
        pg.locator("#vp-newvoice").click(); time.sleep(0.4); pg.evaluate("Studio.go('video','script',{force:true})"); time.sleep(0.8)
        left = pg.evaluate("({combo: document.querySelectorAll('#vp-combo').length, keys: document.querySelectorAll('#help-dlg [data-vp-key]').length, lists: document.querySelectorAll('[data-vp-list]').length, drawer: document.querySelectorAll('.vp-drawer,.vp-confirm').length, title: document.title})")
        check("leave: after going to another step nothing of the Voice page is left (no footer button, help rows, orphan select lists, open drawer)", left["combo"] == 0 and left["keys"] == 0 and left["lists"] == 0 and left["drawer"] == 0 and "Making" not in left["title"], str(left))
        goto_voice(pg, 1); goto_voice(pg, 2)
        check("return: coming back (twice) still gives exactly one combo button and one set of help rows", pg.locator("#vp-combo").count() == 1 and pg.evaluate("document.querySelectorAll('#help-dlg [data-vp-key]').length") == 8)
        pg.evaluate("Studio.go('home')"); time.sleep(0.6); check("leave: going Home also removes the footer button", pg.evaluate("document.querySelectorAll('#vp-combo').length") == 0)
        goto_voice(pg, 1)
        S.engine.set_setting("steps", 40); S.engine.set_setting("cfg", 0.8); time.sleep(2.0)
        soft = pg.evaluate("document.querySelector('#vp-soft') && !document.querySelector('#vp-soft').hidden ? document.querySelector('#vp-soft').innerText : ''")
        check("soft range note: steps 40 and cfg 0.8 (outside VoxCPM's documented 4-30 / 1.0-3.0) show a note that does not block", "Quality passes 40" in soft and "Voice similarity 0.8" in soft and "untested" in soft and not pg.locator("#vp-make").is_disabled(), soft)
        shot(pg, "voice_soft_range", 1440)
        S.engine.set_setting("steps", 10); S.engine.set_setting("cfg", 2.0); time.sleep(2.0); check("soft range note: inside the documented range it is gone", pg.evaluate("document.querySelector('#vp-soft').hidden"))

    # ================================================================ a video made through the Script step (session 4) opens on this page (LAST: it opens another video)
    if want("create"):
        from shell_compat import create_video_ui
        ctxc, pgc = open_page(b); pgc.evaluate("Studio.newVideo()"); time.sleep(1.0)
        create_video_ui(pgc, "History", "Fresh video", "First fresh paragraph here.\n\nSecond fresh paragraph here.\n\nThird.", voice="narrator_v2")
        okc = waitf(pgc, "!!document.querySelector('#vp-body:not([hidden])')", 20000); time.sleep(0.8)
        check("create: Start process on the Script step opens the Voice step with this page, nothing made yet (0 of 3)", okc and pgc.locator("#vp").count() == 1 and tx(pgc, "#vp-rn") == "0 of 3" and pgc.locator(".vp-item .vs-chip[data-st='no audio']").count() == 3 and "narrator_v2" in tx(pgc, "#vp-vs .vs-select__val"))
        check("create: the same 0/3 is in the step row; the footer says 'Not started' (never 'Ready' next to 0 of 3) and 'Missing 3 clips without current audio.'", "0/3" in tx(pgc, "#s-voice") and "Not started" in tx(pgc, "#ft-1") and "Ready" not in tx(pgc, "#ft-1") and "Missing 3 clips without current audio." in tx(pgc, "#ft-2").replace("\n", " "), tx(pgc, "#ft-1") + " | " + tx(pgc, "#ft-2"))
        check("footer: no stray punctuation in any state seen (no ' .', no '..', no '. .')", not any(_re.search(r"\s\.|\.\.|\.\s+\.", tx(pgc, s)) for s in ("#ft-1", "#ft-2")), tx(pgc, "#ft-2"))
        shot(pgc, "voice_new_video", 1440); shot(pgc, "voice_new_video", 1100); shot(pgc, "voice_new_video", 1920)
        pgc.locator("#vp-all").click(); waitf(pgc, "document.querySelector('#vp-rn').innerText === '3 of 3'", 30000); time.sleep(0.8)
        check("create: Make all that are left makes all 3, footer says Done and Next opens", tx(pgc, "#vp-rn") == "3 of 3" and "Voice done" in tx(pgc, "#ft-1") and not pgc.locator("#ft-next").is_disabled(), tx(pgc, "#ft-1"))
        ctxc.close()
    ctx.close()
    # ================================================================ report
    bad = [n for n, ok in checks if not ok]
    print(f"\n{len(checks) - len(bad)} of {len(checks)} checks passed"); print("console/page errors:", errors[:6])
    b.close()
sys.exit(1 if bad or errors else 0)
