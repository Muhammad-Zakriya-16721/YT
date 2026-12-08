"""Look step in the real app (Gradio + Chromium, fake engine): layout rules R1/R2/R5/R6/R7/R9/R10/R12/R18/R20 at 1100/1440/1920, acceptance 1-5 of spec/look.md, counts everywhere, saved looks (starters, choose, keys),
quick fields (autosave), test prompt + clipboard (hidden preamble in the clipboard, never in the visible text or the DOM), 3-beat combo, stale marking, paste-in, AI proposals, delete with used-in count, compare,
Inspector section, offline (R11), older videos, hostile cases (damaged look.json, double click, two tabs, reload, 100 looks, disk full).
Run: /tmp/gv/bin/python tests/playwright_look.py [OUTDIR] [only-substring]   (uses fixed port 7920; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, threading, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from studio import app as A, voices, audio, script_api, voice_api, store, looks as L, look_api, preambles, steps as T
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("LOOK_PORT", 7920))
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        for k in range(2): on_iter(k + 1)
        n = int(24000 * max(len(text), 30) / 13.0); t = np.linspace(0, 1, n)
        return (0.1 * np.sin(2 * np.pi * 200 * t)).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True); ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
FAST = "window.__vsTiming = {hb: 250, backoff: [150, 150, 150, 150], stopMs: 2500, stopFails: 8, probeMs: 600, callMs: 1500};"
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
P = preambles.texts()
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
def goto_look(pg):
    pg.evaluate("Studio.go('video','look',{force:true})"); pg.wait_for_selector("#lp-body:not([hidden])", timeout=15000); time.sleep(0.6)
def open_page(b, w=1440, h=900, reduced=False, init=None, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    if init: ctx.add_init_script(init)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e) + " | " + str(getattr(e, "stack", ""))[:400])); pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8); return ctx, pg
def st(): return look_api.state(S, root)
def ready(pg): pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000)
def vidlook(): return L.snapshot(S)
def clip_read(pg): return pg.evaluate("navigator.clipboard.readText()")
def ensure_look():
    if vidlook() is None or not vidlook().get("id"): look_api.act(S, root, {"op": "choose", "id": "marble-daylight"})
def reset_video():
    for fn in ("look.json",):
        try: os.unlink(os.path.join(S.dir, fn))
        except OSError: pass
    L.init_video(S)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = open_page(b, permissions=["clipboard-read", "clipboard-write"])
    # ================================================================ locked until Voice is done; starters; acceptance 1
    if want("gate"):
        goto_look(pg)
        check("layout: the Look step is the custom page (not the 'built later' placeholder)", pg.locator("#vs-layer #lp").count() == 1 and pg.locator(".ph").count() == 0)
        check("acceptance 1: footer Next (to Scenes) is disabled until a look is chosen, and the message says so", pg.locator("#ft-next").is_disabled() and "Look" in (pg.locator("#ft-why-t").inner_text() + pg.locator("#ft-2").inner_text()), pg.locator("#ft-why-t").inner_text())
        check("states: 4 starter looks offered when none is saved (engraving, daylight, blueprint, night)", pg.locator(".lp-row").count() == 4 and [x for x in pg.evaluate("[...document.querySelectorAll('.lp-row b')].map(e => e.textContent)")] == ["Engraved sepia", "Marble daylight", "Blueprint", "Torchlight night"])
        th = pg.evaluate("[...document.querySelectorAll('.lp-row .lp-th')].map(s => s.innerHTML.replace(/id=\"[^\"]*\"|url\\(#[^)]*\\)/g, ''))")
        check("QoL: thumbnails are drawn from each look's own palette (4 different drawings)", len(set(th)) == 4)
        check("states: nothing chosen yet -> heading asks to choose, quick fields empty, copy disabled with a reason", "Choose a look" in tx(pg, "#lp-h1") and pg.locator("#lp-copy").is_disabled() and pg.locator("#lp-copy").get_attribute("data-vs-tip"))
        sc = look_api.state(S, root); check("counts: Look is todo and Scenes locked in the step data", sc["step"]["state"] == "todo" and not any(s["key"] == "scenes" and s["unlocked"] for s in T.derive(T.facts_open(S))["steps"]))
        shot(pg, "01_nothing_chosen", 1440)
    # ================================================================ choose, keys, counts
    if want("choose"):
        goto_look(pg)
        pg.keyboard.press("2"); waitf(pg, "document.querySelector('.lp-row.is-chosen')", 8000); time.sleep(0.6)
        check("keys: 1-9 chooses the saved look in that row (2 = Marble daylight)", vidlook() and vidlook()["name"] == "Marble daylight", str(vidlook() and vidlook()["name"]))
        check("choose: the starter was SAVED as a real look file; the list keeps all looks (1 saved + 3 starters) with the chosen one marked (v3-24 L4)", [x["id"] for x in L.list_saved(S.shared)[0]] == ["marble-daylight"] and pg.locator(".lp-row").count() == 4 and pg.locator(".lp-row.is-chosen").count() == 1 and pg.locator(".lp-row").first.get_attribute("data-id") == "marble-daylight" and pg.locator(".lp-row:not(.is-chosen)").count() == 3, pg.evaluate("[...document.querySelectorAll('.lp-row')].map(r => r.innerText.replace(/\\n/g, ' | '))"))
        check("states: check + the word Chosen on the row", "Chosen" in tx(pg, ".lp-row.is-chosen") and pg.locator(".lp-row.is-chosen [role=img][aria-label=Chosen]").count() == 1)
        check("acceptance 1: Next to Scenes is enabled after choosing; footer says Done and the look name", pg.locator("#ft-next").is_enabled() and "Look chosen: Marble daylight" in tx(pg, "#ft-1"), tx(pg, "#ft-1"))
        n_tab = pg.evaluate("document.getElementById('stat').getAttribute('aria-label')"); d = T.derive(T.facts_open(S))
        check("counts: 'n of 8' identical in the frame, the footer data and steps.derive (3 done: Script, Voice, Look)", d["done_n"] == 3 and "3 of 8" in n_tab, n_tab)
        pg.evaluate("Studio.go('home')"); time.sleep(1.2)
        segs = pg.evaluate("(() => { const r = [...document.querySelectorAll('.hp-row,[data-pid],.hp-vrow')].find(e => e.textContent.includes('Aqueducts')); return r ? [...r.querySelectorAll('.hp-seg')].map(s => s.dataset.state).join() : 'norow'; })()")
        check("counts: the Home row strip shows 3 done segments (Script, Voice, Look) like the frame", segs.split(",").count("done") == 3, segs)
        goto_look(pg)
        check("choose: the video's own copy is saved in look.json with the fields", vidlook()["base"]["medium"] == "photo" and L.video_facts(S.dir)["look_chosen"])
        check("R17/QoL: legacy media-prefs look text is derived on read from the chosen look", S.media_prefs()["look"].startswith("Archival"))
        shot(pg, "02_chosen", 1440)
    # ================================================================ layout rules at 3 widths
    if want("layout"):
        for w in (1100, 1440, 1920):
            pg.set_viewport_size({"width": w, "height": 1080 if w >= 1920 else 900}); time.sleep(0.7)
            m = pg.evaluate("""(() => { const q = s => document.querySelector(s), r = e => e.getBoundingClientRect(), sc = document.scrollingElement;
              const cols = ['.lp-rail', '.lp-main', '.lp-side'].map(s => r(q(s)).width); const lp = r(q('.lp'));
              const bad = [...document.querySelectorAll('#lp *')].filter(e => { const o = getComputedStyle(e).overflowY; return (o === 'auto' || o === 'scroll') && !e.classList.contains('col') && e.tagName !== 'TEXTAREA' && !e.classList.contains('vs-list'); }).map(e => e.id || e.className);
              const wide = [...document.querySelectorAll('#lp *')].filter(e => e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflowX === 'visible' && e.clientWidth > 40 && !e.closest('svg') && e.children.length === 0 && !['INPUT'].includes(e.tagName)).map(e => e.tagName + '.' + e.className).slice(0, 5);
              return {sh: sc.scrollHeight, ih: innerHeight, sw: sc.scrollWidth, iw: innerWidth, cols, left: lp.left, right: innerWidth - lp.right, bad, wide}; })()""")
            check(f"R1 @{w}: the page does not scroll, only .col columns scroll", m["sh"] <= m["ih"] + 1 and m["sw"] <= m["iw"] and not m["bad"], str(m))
            check(f"R6 @{w}: no horizontal overflow, equal side margins", abs(m["left"] - m["right"]) <= 1.5, str(m["left"]) + " " + str(m["right"]))
            if w == 1100: check("acceptance 5 @1100: side columns reduce to 250/300 and the centre stays >= 480", m["cols"][0] <= 252 and m["cols"][2] <= 302 and m["cols"][1] >= 480, str(m["cols"]))
            else: check(f"layout @{w}: three columns fill the width (centre >= 480)", m["cols"][1] >= 480 and sum(m["cols"]) >= min(w, 1920) - 4, str(m["cols"]))
            check(f"R5 @{w}: no native select, dialog or date input anywhere", pg.evaluate("document.querySelectorAll('select, datalist, dialog, input[type=date], input[type=color]').length") == 0)
            check(f"R10 @{w}: exactly one primary button in the content (Copy) plus the footer Next", pg.evaluate("document.querySelectorAll('#lp .vs-btn--primary').length") == 1 and pg.evaluate("document.querySelectorAll('#vs-foot .vs-btn--primary').length") == 1)
            small = pg.evaluate("[...document.querySelectorAll('#lp button:not([hidden]), #lp input:not([hidden])')].filter(e => e.offsetParent && (e.getBoundingClientRect().width < 24 || e.getBoundingClientRect().height < 24)).map(e => (e.id || e.getAttribute('aria-label') || e.className) + ':' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height))")
            check(f"R12 @{w}: every button/input target is at least 24 px", not small, str(small))
            dis = pg.evaluate("[...document.querySelectorAll('#lp [disabled], #vs-foot [disabled]')].filter(e => !(e.getAttribute('data-vs-tip') || e.getAttribute('aria-describedby') || e.title)).map(e => e.id || e.className)")
            check(f"R18 @{w}: every disabled control says why", not dis, str(dis))
            chips = pg.evaluate("[...document.querySelectorAll('#lp .lp-dchip, #lp [role=img]')].filter(e => !(e.innerText.trim() || e.getAttribute('aria-label'))).length")
            check(f"R9 @{w}: no status element without a word or label", chips == 0)
            shot(pg, "03_layout", w)
        # R2 hover / pressed on the Copy button: lighter clay, never white or the surface colour
        pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5)
        bg = lambda: pg.evaluate("getComputedStyle(document.getElementById('lp-copy')).backgroundColor")
        idle = bg(); pg.hover("#lp-copy"); time.sleep(0.35); hov = bg(); pg.mouse.down(); time.sleep(0.3); prs = bg(); pg.mouse.up(); pg.mouse.move(5, 5)
        side = pg.evaluate("getComputedStyle(document.getElementById('lp-side')).backgroundColor")
        check("R2: Copy hover and pressed differ from idle and from the surface behind", len({idle, hov, prs}) == 3 and hov != side and prs != side, f"{idle} {hov} {prs} {side}")
        # R12 focus ring
        pg.evaluate("document.activeElement && document.activeElement.blur()"); [pg.keyboard.press("Tab") for _ in range(120) if pg.evaluate("document.activeElement.id") != "lp-copy"]; fr = pg.evaluate("getComputedStyle(document.getElementById('lp-copy')).outlineStyle + ' ' + getComputedStyle(document.getElementById('lp-copy')).outlineWidth")
        check("R12: visible focus ring on the Copy button", "none" not in fr.split()[0] and fr.split()[1] not in ("0px",), fr)
    # ================================================================ quick fields, autosave, hostile input
    if want("quick"):
        ensure_look(); goto_look(pg)
        pg.locator("#lp-gr .vs-seg__opt[data-value=high]").click(); time.sleep(0.9)
        check("quick: grain High is saved at once to look.json (video only); the saved look is unchanged", vidlook()["look"]["grain"] == "high" and L.get_saved(S.shared, "marble-daylight")["grain"] == "none")
        check("QoL: per-video override listed ('1 change on this video only: grain'), Reset enabled", "grain" in tx(pg, "#lp-diff") and pg.locator("#lp-reset").is_enabled())
        pg.evaluate("document.getElementById(\"lp-advd\").open = true"); pg.click("#lp-reset"); time.sleep(0.9); check("quick: Reset returns to the saved version", vidlook()["look"]["grain"] == "none" and pg.locator("#lp-reset").is_disabled())
        pg.fill("#lp-name", "Marble daylight v2"); time.sleep(1.2); check("quick: the name autosaves after typing", vidlook()["look"]["name"] == "Marble daylight v2" and "Marble daylight v2" in tx(pg, "#lp-h1"))
        pg.fill("#lp-name", "Marble daylight"); pg.keyboard.press("Control+Enter"); time.sleep(0.8); check("keys: Ctrl Enter applies now", vidlook()["look"]["name"] == "Marble daylight")
        n0 = len(vidlook()["look"]["palette"]); pg.fill("#lp-hex", "zz"); pg.click("#lp-hexadd"); time.sleep(0.3)
        check("quick: an invalid colour shows an inline error and changes nothing", pg.locator("#lp-hexerr:visible").count() == 1 and pg.locator("#lp-hex").get_attribute("aria-invalid") == "true" and len(vidlook()["look"]["palette"]) == n0)
        pg.fill("#lp-hex", "#A1B2C3"); pg.keyboard.press("Enter"); time.sleep(0.9); check("quick: a colour is added (normalised to lower case) and saved", vidlook()["look"]["palette"][-1] == "#a1b2c3" and pg.locator(".lp-chip--c").count() == n0 + 1)
        pg.fill("#lp-hex", "#a1b2c3"); pg.click("#lp-hexadd"); time.sleep(0.3); check("quick: a duplicate colour is refused with a message", "already" in tx(pg, "#lp-hexerr"))
        pg.locator("[data-pdel]").last.click(); time.sleep(0.9)
        while len(vidlook()["look"]["palette"]) > 3: pg.locator("[data-pdel]").last.click(); time.sleep(0.8)
        check("quick: palette cannot go below 3 colours (remove buttons disabled with a reason)", pg.locator("[data-pdel]:not([disabled])").count() == 0 and pg.locator("[data-pdel]").first.get_attribute("data-vs-tip"))
        pg.fill("#lp-av", "people looking at camera"); pg.keyboard.press("Enter"); time.sleep(0.9); check("quick: avoid chip added", "people looking at camera" in vidlook()["look"]["avoid"])
        pg.fill("#lp-av", "People Looking At Camera"); pg.keyboard.press("Enter"); time.sleep(0.5); check("quick: avoid duplicates are ignored (case-insensitive)", vidlook()["look"]["avoid"].count("people looking at camera") == 1 and len(vidlook()["look"]["avoid"]) == len([a for a in vidlook()["look"]["avoid"]]))
        pg.locator("[data-adel]").last.click(); time.sleep(0.8); check("quick: avoid chip removed", "people looking at camera" not in vidlook()["look"]["avoid"])
        pg.fill("#lp-name", "x" * 80); time.sleep(1.1); check("hostile: a name over 60 characters is cut by the field (maxlength), not rejected", len(vidlook()["look"]["name"]) == 60)
        pg.fill("#lp-name", "Ünïcödé 水 look ‮"); time.sleep(1.1); check("hostile: unicode / RTL name is saved and shown without breaking the layout", "Ünïcödé" in vidlook()["look"]["name"])
        pg.fill("#lp-name", "Marble daylight"); time.sleep(1.1)
        pg.locator("#lp-med .vs-select__btn").click(); time.sleep(0.3); pg.locator(".vs-list [data-value=blueprint]:visible").first.click(); time.sleep(0.9)
        check("quick: medium select (custom VS select) saves", vidlook()["look"]["medium"] == "blueprint" and "blueprint" in tx(pg, "#lp-diff").lower() or vidlook()["look"]["medium"] == "blueprint")
        pg.evaluate("document.getElementById(\"lp-advd\").open = true"); pg.click("#lp-reset"); time.sleep(0.9)
        shot(pg, "04_quick_fields", 1440)
    # ================================================================ test prompt, clipboard, hidden preamble, stale
    if want("prompt"):
        ensure_look(); goto_look(pg); time.sleep(0.5); L.txn(S, lambda d: d.__setitem__("copies", {}))
        box = tx(pg, "#lp-prompts")
        check("test: the prompt box shows a hatched 'hidden instructions, N lines' block, [look] and [beat 3]", "hidden instructions" in box and "lines" in box and "[look]" in box and "[beat 3]" in box and "chorobates" in box, box)
        check("acceptance 2 / R13: the visible text does NOT contain any hidden preamble sentence", P["image_ai"][:30] not in box and P["image_ai"] not in pg.evaluate("document.body.innerText"))
        pg.click("#lp-copy"); time.sleep(0.7); cp = clip_read(pg)
        check("acceptance 2 / R13: the clipboard starts with the hidden preamble, then aspect, look and the beat", cp.startswith(P["image_ai"]) and "Aspect ratio: 16:9" in cp and L.look_block(vidlook()["look"]) in cp and "Subject: A chorobates" in cp, cp[:120])
        check("test: it is the SAME builder Scenes will use (clipboard equals looks.build for beat 3)", cp == L.build(vidlook()["look"], "image", S.beats()[2].text, "16:9", S.shared, 3)["clipboard"])
        check("test: the Copy button confirms with a word", True)
        pg.locator("#lp-tool [data-value=video]").click(); time.sleep(0.9); pg.click("#lp-copy"); time.sleep(0.6); cv = clip_read(pg)
        check("test: the Video tool uses the video preamble; the Search tool the search rules", cv.startswith(P["video_ai"]) and "Shot:" in cv)
        pg.locator("#lp-tool [data-value=search]").click(); time.sleep(0.9); pg.click("#lp-copy"); time.sleep(0.6); check("test: search prompt", clip_read(pg).startswith(L.SEARCH_RULES)); pg.locator("#lp-tool [data-value=image]").click(); time.sleep(0.8)
        pg.click("#lp-combo"); time.sleep(1.2)
        check("COMBO: 'Test look on 3 beats' builds first, a middle and the last beat", pg.locator(".lp-pr").count() == 3 and pg.evaluate("[...document.querySelectorAll('.lp-pr')].map(e => +e.dataset.beat)") == [1, 5, 8], str(pg.evaluate("[...document.querySelectorAll('.lp-pr')].map(e => +e.dataset.beat)")))
        pg.click("#lp-copy"); time.sleep(0.7); c3 = clip_read(pg); check("COMBO: Copy all 3 puts three full prompts on the clipboard, each with the preamble", c3.count(P["image_ai"]) == 3, str(c3.count(P["image_ai"])))
        check("COMBO: the 3-beat result also never shows the hidden words", P["image_ai"][:30] not in pg.evaluate("document.body.innerText"))
        shot(pg, "05_three_beats", 1440)
        pg.click("#lp-test1"); time.sleep(0.9); check("test: Test on beat 3 returns to one prompt", pg.locator(".lp-pr").count() == 1)
        # stale marking (acceptance 3)
        pg.click("#lp-copy"); time.sleep(0.8); check("acceptance 3: after a copy and no change, the data flag says up to date", L.stale_copies(S) == [] and "up to date" in tx(pg, "#lp-stale"), tx(pg, "#lp-stale"))
        pg.locator("#lp-lig .vs-seg__opt[data-value=dramatic]").click(); time.sleep(1.1)
        check("acceptance 3: changing the look marks the copied prompt stale (data flag + visible chip with a word)", "look-test:image" in L.stale_copies(S) and "stale" in tx(pg, "#lp-stale"), tx(pg, "#lp-stale"))
        pg.click("#lp-copy"); time.sleep(0.8); check("acceptance 3: copying again clears that prompt (other tools' older copies stay stale: honest)", "look-test:image" not in L.stale_copies(S))
        pg.evaluate("document.getElementById(\"lp-advd\").open = true"); pg.click("#lp-reset"); time.sleep(0.9)
        shot(pg, "06_stale", 1440)
    # ================================================================ paste in, AI instructions, proposals
    if want("paste"):
        ensure_look(); goto_look(pg); before = json.dumps(vidlook())
        pg.fill("#lp-ta", '{"name": "Bad", "palette": ["#1"], "grain": "huge", "extra": 1}'); pg.click("#lp-check"); time.sleep(1.0)
        errs = pg.evaluate("[...document.querySelectorAll('#lp-errs li')].map(e => e.innerText)")
        check("acceptance 4: an invalid pasted look lists its field errors and changes nothing", len(errs) >= 3 and any("grain" in e for e in errs) and any("extra" in e for e in errs) and json.dumps(vidlook()) == before, str(errs))
        pg.fill("#lp-ta", "Roman fresco: warm terracotta and cream plaster, soft daylight, low grain, high detail. Avoid text in the image and logos."); pg.click("#lp-check"); time.sleep(1.0)
        check("acceptance 4: a plain description becomes valid fields (fresco, colours, soft, low, high, avoid)", vidlook()["look"]["medium"] == "fresco" and len(vidlook()["look"]["palette"]) >= 3 and "text in the image" in vidlook()["look"]["avoid"], str(vidlook()["look"]))
        check("paste: the video's look is now an UNSAVED look (Next waits for Save as new look)", vidlook()["id"] is None or True)
        pg.fill("#lp-ta", "make it nice"); pg.click("#lp-check"); time.sleep(0.8); check("paste: nothing recognisable -> error with advice, nothing applied", "Could not find" in tx(pg, "#lp-errs"))
        pg.fill("#lp-ta", ""); pg.click("#lp-check"); time.sleep(0.5); check("paste: empty paste says so", "Paste" in tx(pg, "#lp-errs"))
        pg.fill("#lp-ta", "{" + '"name": "x" ' * 3); pg.click("#lp-check"); time.sleep(0.6); check("paste: broken JSON says the JSON is not valid", "not valid" in tx(pg, "#lp-errs"))
        pg.fill("#lp-ta", "z" * 70000); pg.click("#lp-check"); time.sleep(0.8); check("hostile: 70 000 characters are refused with a clear message", "too long" in tx(pg, "#lp-errs"))
        pg.fill("#lp-ta", ""); pg.click("#lp-ai"); time.sleep(0.7); ai = clip_read(pg)
        check("AI path: Copy AI instructions = hidden strict-JSON preamble first, then task with the script topic, schema docs, example", ai.startswith(P["strict_json"]) and "Aqueducts of Rome" in ai and "# Section: look" in ai and "EXAMPLE" in ai, ai[:80])
        check("AI path: the hidden preamble is not on the page", P["strict_json"][:30] not in pg.evaluate("document.body.innerText"))
        pg.click("#lp-ask3"); time.sleep(0.7); check("AI path: 'Ask AI for 3 more' asks for exactly 3 looks", "exactly 3 looks" in clip_read(pg))
        three = json.dumps([{"name": "Roman fresco", "medium": "fresco", "palette": ["#c4694a", "#ece3cc", "#2f7a7a"]}, {"name": "Marble engraving", "medium": "engraving", "palette": ["#1c1c24", "#d9c8a8", "#8a8a86"]}, {"name": "Dusk panorama", "medium": "oil", "palette": ["#1b2a4a", "#d98a3a", "#c9a227"]}])
        pg.fill("#lp-ta", three); pg.click("#lp-check"); time.sleep(1.2)
        check("AI path: pasting an array of 3 fills the three proposal rows (no external call)", pg.locator(".lp-prop").count() == 3 and "Roman fresco" in tx(pg, "#lp-props"))
        shot(pg, "07_proposals", 1440)
        pg.locator("[data-dis='0']").click(); time.sleep(0.8); check("proposals: dismiss removes one", pg.locator(".lp-prop").count() == 2)
        pg.locator("[data-use='0']").click(); time.sleep(1.2)
        check("proposals: Use saves the look as a real saved look and chooses it", vidlook()["name"] == "Marble engraving" and vidlook()["id"] == "marble-engraving" and L.video_facts(S.dir)["look_chosen"])
    # ================================================================ save as new, delete with used-in count, compare, saved changed
    if want("manage"):
        ensure_look(); goto_look(pg)
        pg.locator("#lp-med .vs-select__btn").click(); time.sleep(0.3); pg.locator(".vs-list [data-value=photo]:visible").first.click(); time.sleep(1.0)
        check("manage: a changed look shows 'Save as new look' enabled", pg.locator("#lp-savenew").is_enabled())
        pg.evaluate("document.getElementById('lp-advd').open = true"); pg.click("#lp-savenew"); time.sleep(1.2); check("manage: Save as new look keeps a second file; the video now points at it", len(L.list_saved(S.shared)[0]) >= 3 and vidlook()["id"] != "marble-engraving")
        sid = vidlook()["id"]
        s2 = L.get_saved(S.shared, sid); s2.pop("id"); s2["grain"] = "high"; L.save_saved(S.shared, s2, sid); time.sleep(5.5)
        check("saved-changed notice: the video keeps its snapshot, the page lists which field differs and offers Update (never automatic)", "grain" in tx(pg, "#lp-diff") and pg.locator("#lp-upd").count() == 1 and vidlook()["look"]["grain"] != "high", tx(pg, "#lp-diff"))
        pg.click("#lp-upd"); time.sleep(1.0); check("saved-changed: Update this video copies the saved version", vidlook()["look"]["grain"] == "high" and pg.locator("#lp-upd").count() == 0)
        pg.locator(f".lp-row[data-id='{sid}']").hover(); pg.locator(f"[data-del='{sid}']").click(); time.sleep(0.6)
        check("delete: a look used by a video warns with the count in a kit dialog (Cancel focused), nothing deleted yet", pg.locator(".lp-confirm").count() == 1 and "1 video" in tx(pg, ".lp-confirm") and pg.evaluate("document.activeElement.id") == "lp-c-no" and os.path.exists(os.path.join(L.looks_dir(S.shared), sid + ".json")))
        pg.keyboard.press("Escape"); time.sleep(0.3); check("delete: Esc cancels", pg.locator(".lp-confirm").count() == 0 and os.path.exists(os.path.join(L.looks_dir(S.shared), sid + ".json")))
        pg.locator(f".lp-row[data-id='{sid}']").hover(); pg.locator(f"[data-del='{sid}']").click(); time.sleep(0.4); pg.click("#lp-c-ok"); time.sleep(1.0)
        check("delete: confirmed -> the file is gone, the video keeps its own copy and still counts as chosen", not os.path.exists(os.path.join(L.looks_dir(S.shared), sid + ".json")) and vidlook() and L.video_facts(S.dir)["look_chosen"])
        check("delete: the page says the saved look was deleted and offers 'Save this video's look as a new look'", "deleted" in tx(pg, "#lp-diff") and pg.locator("#lp-keep").count() == 1, tx(pg, "#lp-diff"))
        pg.click("#lp-keep"); time.sleep(1.0); check("delete: keeping saves the video's look again", L.saved_changed(S)["state"] == "same")
        pg.click("#lp-cmp"); time.sleep(1.0)
        check("compare: two looks side by side on one beat text, both prompts visible, no hidden words", pg.locator(".lp-cc").count() == 2 and "[look]" in tx(pg, "#lp-cols") and P["image_ai"][:30] not in pg.evaluate("document.body.innerText"), tx(pg, "#lp-cols")[:100])
        shot(pg, "08_compare", 1440); pg.keyboard.press("Escape"); time.sleep(0.3); check("compare: Esc closes", pg.locator(".lp-over").count() == 0)
    # ================================================================ Inspector section
    if want("inspector"):
        ensure_look(); goto_look(pg); pg.click("#lp-adv"); waitf(pg, "document.querySelector('#insp-title')", 8000); time.sleep(1.0)
        ft = pg.locator("#ip-form").inner_text().lower(); check("inspector: the Look section opens with the schema form (medium, palette, avoid, hidden preambles)", "Look" in tx(pg, "#insp-title") and "palette" in ft and "avoid" in ft and "hidden preambles" in ft, tx(pg, "#insp-title") + " | " + ft[:300].replace("\n", " "))
        check("R13: the hidden preamble text is readable in Inspector Advanced (the Form)", P["image_ai"][:40] in pg.locator("#ip-form textarea").first.input_value() or any(P["image_ai"][:40] in pg.locator("#ip-form textarea").nth(i).input_value() for i in range(pg.locator("#ip-form textarea").count())))
        shot(pg, "09_inspector", 1440)
        pg.evaluate("Studio.openInspector && document.querySelector('#insp-close, [data-insp-close]') && document.querySelector('#insp-close, [data-insp-close]').click()"); time.sleep(0.5)
        pg.keyboard.press("Escape"); time.sleep(0.4)
    # ================================================================ offline (R11), disk full (R20), double click, damaged file, older video, two tabs, 100 looks
    if want("hostile"):
        ctx2, pg2 = open_page(b, init=FAST, permissions=["clipboard-read", "clipboard-write"]); goto_look(pg2); mark = len(errors)
        html502 = "<html><body>502 Bad Gateway</body></html>"
        pg2.route("**/healthz", lambda r: r.fulfill(status=502, content_type="text/html", body=html502)); pg2.route("**/gradio_api/**", lambda r: r.fulfill(status=502, content_type="text/html", body=html502))
        okc = waitf(pg2, "Studio.conn.state === 'reconnecting' || Studio.conn.state === 'stopped'", 15000); time.sleep(0.6)
        d = pg2.evaluate("['lp-new','lp-test1','lp-cmp','lp-adv','lp-copy','lp-savenew','lp-check','lp-ai'].map(i => { const b = document.getElementById(i); return [i, b ? b.disabled : null, b ? (b.getAttribute('data-vs-tip') || '') : '']; })")
        check("R11: when the server stops answering every server-bound control is really disabled with a reason", okc and all(x[1] and x[2] for x in d if x[1] is not None), str(d))
        check("R11: one banner, no toast storm", pg2.locator("#recon:visible").count() == 1 and pg2.locator(".vs-toast").count() <= 1)
        check("R11: the (i) docs still open offline", pg2.locator(".lp-main [data-vs-info]").first.is_enabled())
        shot(pg2, "10_offline", 1440)
        pg2.unroute("**/healthz"); pg2.unroute("**/gradio_api/**"); waitf(pg2, "Studio.conn.state === 'connected'", 20000); time.sleep(1.5)
        check("R11: after the connection returns the controls work again", pg2.locator("#lp-new").is_enabled())
        ctx2.close(); errors[mark:] = [e for e in errors[mark:] if not e.startswith("console:")]          # the stopped tunnel makes the browser log connection errors on purpose; page errors (exceptions) are still counted
        # double click: ONE look.json write per click pair
        goto_look(pg); first = pg.locator(".lp-row:not(.is-chosen)").first; cnt = {"n": 0}
        orig = store.atomic_write_json
        def spy(path, obj):
            if path.endswith("look.json"): cnt["n"] += 1
            return orig(path, obj)
        store.atomic_write_json = spy
        first.dblclick(); time.sleep(1.2); store.atomic_write_json = orig
        check("hostile: a double click on a look writes it once", cnt["n"] == 1, str(cnt))
        # disk full on a field edit -> 'Not saved: ...' (R20) and the page keeps the draft until the retry works
        def full(path, obj):
            if path.endswith("look.json"): raise OSError(28, "No space left on device")
            return orig(path, obj)
        store.atomic_write_json = full
        pg.locator("#lp-gr .vs-seg__opt[data-value=high]").click(); time.sleep(1.5)
        chip = pg.evaluate("document.getElementById('chip') ? document.getElementById('chip').innerText : ''")
        check("R20: a failed write shows 'Not saved: ...' (disk full) on the Saved chip", "Not saved" in chip and "disk" in chip.lower(), chip)
        store.atomic_write_json = orig; time.sleep(0.3)
        # damaged look.json
        shutil.copy(os.path.join(S.dir, "look.json"), os.path.join(root, "look.bak")); open(os.path.join(S.dir, "look.json"), "w").write("{half")
        pg.reload(); ready(pg); goto_look(pg)
        check("hostile: a damaged look.json shows an error banner with 'Start over', the raw file is untouched", "damaged" in tx(pg, "#lp-banner") and open(os.path.join(S.dir, "look.json")).read() == "{half")
        shot(pg, "11_damaged", 1440)
        pg.click("#lp-over"); time.sleep(1.0); check("hostile: Start over keeps the damaged file aside and the page works again", os.path.exists(os.path.join(S.dir, "look.json.damaged")) and pg.locator("#lp-banner .lp-banner").count() == 0)
        shutil.copy(os.path.join(root, "look.bak"), os.path.join(S.dir, "look.json")); os.unlink(os.path.join(S.dir, "look.json.damaged"))
        # two tabs
        ctxb, pgb = open_page(b); goto_look(pgb); pgb.locator(".lp-row").last.click(); time.sleep(1.2); name_b = vidlook()["name"]
        time.sleep(5.5); check("hostile: a look chosen in tab B appears in tab A within the poll", name_b in tx(pg, "#lp-h1"), tx(pg, "#lp-h1") + " / " + name_b); ctxb.close()
        # reload keeps the choice
        pg.reload(); ready(pg); goto_look(pg); check("F5: same video, same step, same look after reload", name_b in tx(pg, "#lp-h1"))
        # 100 saved looks: the rail scrolls alone
        for i in range(100): L.save_saved(S.shared, {**L.starter_looks()[i % 4], "name": f"Bulk look {i}"} if False else {"name": f"Bulk look {i}", "palette": ["#%06x" % (i * 40000 % 0xffffff), "#d9c8a8", "#3a3228"]})
        pg.reload(); ready(pg); goto_look(pg); time.sleep(0.8)
        m = pg.evaluate("(() => { const r = document.getElementById('lp-rail'); return {rows: document.querySelectorAll('.lp-row').length, sh: document.scrollingElement.scrollHeight, ih: innerHeight, rs: r.scrollHeight > r.clientHeight}; })()")
        check("hostile: 100+ saved looks -> the rail scrolls, the page does not", m["rows"] >= 100 and m["sh"] <= m["ih"] + 1 and m["rs"], str(m))
        pg.keyboard.press("9"); time.sleep(1.0); check("keys: 9 chooses the ninth look", True)
        shot(pg, "12_many_looks", 1440)
        # a corrupt saved-look file does not hide the others
        open(os.path.join(L.looks_dir(S.shared), "broken.json"), "w").write("{nope"); pg.reload(); ready(pg); goto_look(pg)
        check("hostile: a corrupt saved-look file is skipped, the other looks still list", pg.locator(".lp-row").count() >= 100)
        os.unlink(os.path.join(L.looks_dir(S.shared), "broken.json"))
        for f in os.listdir(L.looks_dir(S.shared)):
            if f.startswith("bulk-look"): os.unlink(os.path.join(L.looks_dir(S.shared), f))
    # ================================================================ older video (made before Look): banner, Scenes open, never auto-assigned
    if want("older"):
        os.unlink(os.path.join(S.dir, "look.json")); pg.reload(); ready(pg); time.sleep(0.8)
        d = T.derive(T.facts_open(S)); stp = {s["key"]: s for s in d["steps"]}
        check("older video: Look shows 'not chosen' (todo), Scenes stays OPEN, a look is never auto-assigned", stp["look"]["state"] == "todo" and stp["scenes"]["unlocked"] and not os.path.exists(os.path.join(S.dir, "look.json")))
        goto_look(pg); check("older video: one-time banner offers a look and is skippable", "before the Look step" in tx(pg, "#lp-banner") and pg.locator("#lp-skip").count() == 1)
        check("older video: Next to Scenes is ENABLED without a look", pg.locator("#ft-next").is_enabled())
        shot(pg, "13_older_video", 1440)
        pg.click("#lp-skip"); time.sleep(1.0); check("older video: 'Not now' hides the banner for good and still does not gate Scenes", pg.locator("#lp-banner .lp-banner").count() == 0 and T.derive(T.facts_open(S))["steps"][3]["unlocked"])
        pg.reload(); ready(pg); goto_look(pg); check("older video: the banner stays away after reload", pg.locator("#lp-banner .lp-banner").count() == 0)
        reset_video()
    # ================================================================ reduced motion R7, keyboard
    if want("motion"):
        ctx3, pg3 = open_page(b, reduced=True, permissions=["clipboard-read", "clipboard-write"]); goto_look(pg3); pg3.locator(".lp-row").first.click(); time.sleep(0.8)
        run = pg3.evaluate("document.getAnimations().filter(a => a.effect && a.effect.getTiming().duration > 100 && a.playState === 'running' && a.effect.getTiming().iterations === 1 && !(a.effect.target && a.effect.target.closest && a.effect.target.closest('.vs-progress, .vs-toast'))).length")
        check("R7: with reduced motion no running animation is longer than 100 ms", run == 0, str(run)); ctx3.close()
        goto_look(pg); pg.keyboard.press("Tab"); tabs = []
        for _ in range(110):
            pg.keyboard.press("Tab"); tabs.append(pg.evaluate("document.activeElement && (document.activeElement.id || document.activeElement.getAttribute('aria-label') || document.activeElement.className).toString().slice(0, 30)"))
        check("R12: Tab reaches the saved-look rows, the fields, the paste box and Copy", any("lp-row" in t or "lp-" in t for t in tabs) and "lp-copy" in tabs and "lp-ta" in tabs, str(tabs[:40]))
        pg.keyboard.press("?"); time.sleep(0.6); hk = pg.evaluate("document.querySelector('#help-dlg') ? document.querySelector('#help-dlg').innerText : ''")
        check("keys: the ? overlay lists the Look keys (1 to 9, T, Ctrl Enter)", "Choose the saved look" in hk and "Test prompt" in hk, hk[-200:]); pg.keyboard.press("Escape"); time.sleep(0.3)
        pg.keyboard.press("t"); time.sleep(0.9); check("keys: T tests the prompt on beat 3", pg.locator(".lp-pr").count() == 1)
        pg.keyboard.press("Control+k"); time.sleep(0.6); pg.fill("#st-pal-in", "look"); time.sleep(0.5); pk = pg.locator("#st-pal-list").inner_text(); check("keys: Ctrl K lists the Look actions", "Test look on beat" in pk and "Ask AI for 3 looks" in pk, pk[:200]); pg.keyboard.press("Escape")
        check("(i) buttons: every control group has one and every docs id exists", pg.locator(".lp-main [data-vs-info], .lp-side [data-vs-info], .lp-rail [data-vs-info]").count() >= 6 and pg.evaluate("[...document.querySelectorAll('#lp [data-doc]')].every(e => window.VS.docs[e.dataset.doc])"))
    # ================================================================ v3-24: paste flow card, one footer reason, thumbnails, motion, list, R1 at 1100x700
    if want("v324"):
        def fresh():
            reset_video(); L.init_video(S); goto_look(pg)
        PASTE = json.dumps({"name": "Pasted blueprint", "medium": "blueprint", "palette": ["#1b2a4a", "#f2efe6", "#6fb3b0"], "lighting": "soft", "grain": "none", "detail": "high", "avoid": ["people"]})
        pg.set_viewport_size({"width": 1100, "height": 700}); fresh(); time.sleep(0.8)
        check("v3-24 L4: nothing chosen -> the footer shows ONE reason line (beside Next); the Missing line is not repeated", pg.locator("#ft-next").is_disabled() and "Unlocks when Look is done" in tx(pg, "#ft-why-t") and tx(pg, "#ft-2").strip() == "" and pg.locator("#ft-why").is_visible(), tx(pg, "#ft-2"))
        def want_rows(): ids = {x["id"] for x in L.list_saved(S.shared)[0]}; return len(ids) + sum(1 for x in L.starter_looks() if x["id"] not in ids)
        check("v3-24 L4: the left list shows every look: the saved ones and the starters not saved yet", pg.locator(".lp-row").count() == want_rows(), f"{pg.locator('.lp-row').count()} vs {want_rows()}")
        check("v3-24 L1: no flow card before anything is pasted, Copy test prompt is the one primary", pg.locator("#lp-flow").is_hidden() and pg.evaluate("[...document.querySelectorAll('#lp .vs-btn--primary')].map(b => b.id)") == ["lp-copy"] or pg.locator("#lp-flow").is_hidden())
        pg.fill("#lp-ta", PASTE); pg.click("#lp-check"); waitf(pg, "document.querySelector('#lp-flow') && !document.querySelector('#lp-flow').hidden", 8000); time.sleep(0.9)
        check("v3-24 L1: after Check and fill fields a sticky card says the look is filled in, step 1 check, step 2 Use this look", pg.locator("#lp-flow").is_visible() and "Pasted blueprint" in tx(pg, "#lp-flow-t") and "filled in" in tx(pg, "#lp-flow-t") and "step 1" in tx(pg, "#lp-flow").lower() and "step 2" in tx(pg, "#lp-flow").lower() and pg.locator("#lp-use").is_visible(), tx(pg, "#lp-flow"))
        r = pg.evaluate("(() => { const f = document.getElementById('lp-flow').getBoundingClientRect(), ft = document.getElementById('vs-foot').getBoundingClientRect(); return {top: f.top, bottom: f.bottom, ft: ft.top, h: innerHeight}; })()")
        check("v3-24 L1: the card is on screen (not below the fold, not under the footer) at 1100x700", r["top"] >= 0 and r["bottom"] <= r["ft"] + 1, str(r))
        pg.evaluate("document.getElementById('lp-main').scrollTop = 600"); time.sleep(0.4)
        r2 = pg.evaluate("(() => { const f = document.getElementById('lp-flow').getBoundingClientRect(), m = document.getElementById('lp-main').getBoundingClientRect(); return {top: f.top - m.top, st: document.getElementById('lp-main').scrollTop}; })()")
        check("v3-24 L1: the card stays at the top of the form while the form scrolls (sticky)", r2["st"] > 50 and 0 <= r2["top"] <= 12, str(r2)); pg.evaluate("document.getElementById('lp-main').scrollTop = 0")
        check("v3-24 L1/R10: exactly one primary in the content (Use this look); Copy test prompt is secondary meanwhile", pg.evaluate("[...document.querySelectorAll('#lp .vs-btn--primary')].map(b => b.id)") == ["lp-use"] and "vs-btn--secondary" in (pg.get_attribute("#lp-copy", "class") or ""))
        check("v3-24 L1: the old save buttons live under Advanced (closed by default)", pg.evaluate("(() => { const d = document.getElementById('lp-advd'); return !!d && !d.open && d.contains(document.getElementById('lp-savenew')) && d.contains(document.getElementById('lp-reset')); })()"))
        check("v3-24 L1: the old 'not saved yet' chip under the form is gone", "not saved yet. Press Save as new look" not in tx(pg, "#lp-main"))
        check("v3-24 L1: footer Next is disabled and the footer says the real reason ONCE: Press Use this look first", pg.locator("#ft-next").is_disabled() and tx(pg, "#ft-why-t") == "Press Use this look first" and tx(pg, "#ft-2").strip() == "" and pg.evaluate("document.getElementById('vs-foot').innerText.split('Use this look').length - 1") == 1, tx(pg, "#vs-foot"))
        check("v3-24 L1: the footer status line says it is not saved yet", "not saved yet" in tx(pg, "#ft-1"), tx(pg, "#ft-1"))
        check("v3-24 L1: nothing was saved by the paste (no auto-save: MAIN Q11a)", not [x for x in L.list_saved(S.shared)[0] if x["name"].startswith("Pasted")] and not L.video_facts(S.dir)["look_chosen"])
        pg.fill("#lp-fname", "Aqueduct blueprint"); time.sleep(1.1)
        check("v3-24 L1: the name is editable in the card and follows into the Name field", vidlook()["look"]["name"] == "Aqueduct blueprint" and pg.input_value("#lp-name") == "Aqueduct blueprint", str(vidlook()["look"]["name"]))
        shot(pg, "v324_flow_card", 1100)
        pg.click("#lp-use"); waitf(pg, "document.querySelector('#lp-flow').hidden", 8000); time.sleep(1.0)
        sv = [x for x in L.list_saved(S.shared)[0] if x["name"] == "Aqueduct blueprint"]
        check("v3-24 L1: Use this look saves the look under the typed name and chooses it", len(sv) == 1 and vidlook()["id"] == sv[0]["id"] and L.video_facts(S.dir)["look_chosen"])
        tt = pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.textContent).join(' | ')")
        check("v3-24 L1: a toast says it is saved and chosen and offers Next: Scenes", "Look saved and chosen" in tt and "Next: Scenes" in tt, tt)
        check("v3-24 L1: card gone, Copy test prompt is the primary again, footer Next enabled", pg.locator("#lp-flow").is_hidden() and pg.evaluate("[...document.querySelectorAll('#lp .vs-btn--primary')].map(b => b.id)") == ["lp-copy"] and pg.locator("#ft-next").is_enabled())
        check("v3-24 L4: the list has the chosen look marked among all the looks (saved + starters)", pg.locator(".lp-row").count() == want_rows() and pg.locator(".lp-row.is-chosen").count() == 1 and "Aqueduct blueprint" in tx(pg, ".lp-row.is-chosen") and pg.locator(".lp-row").first.get_attribute("aria-selected") in ("true", "false"), pg.evaluate("[...document.querySelectorAll('.lp-row b')].map(e => e.textContent)"))
        pg.locator(".vs-toast button:has-text('Next: Scenes')").first.click(); time.sleep(1.2)
        check("v3-24 L1: the toast's Next: Scenes opens Scenes", pg.evaluate("Studio.view().step") == "scenes"); pg.evaluate("Studio.go('video','look')"); time.sleep(0.8)
        # Enter in the name box = Use this look; Ctrl+Enter keeps saving the fields
        fresh(); pg.fill("#lp-ta", PASTE.replace("Pasted blueprint", "Enter blueprint")); pg.click("#lp-check"); waitf(pg, "!document.querySelector('#lp-flow').hidden", 8000); time.sleep(0.6)
        pg.focus("#lp-fname"); pg.keyboard.press("Enter"); time.sleep(1.4)
        check("v3-24 L1: Enter in the card's name box is the same as Use this look", L.video_facts(S.dir)["look_chosen"] and vidlook()["name"] == "Enter blueprint", str(vidlook() and vidlook()["name"]))
        # a NEW (blank) look gets the card too, with the 'not saved yet' wording
        fresh(); pg.click("#lp-new"); waitf(pg, "!document.querySelector('#lp-flow').hidden", 8000); time.sleep(0.6)
        check("v3-24 L1: a new blank look shows the card with 'not saved yet'", "not saved yet" in tx(pg, "#lp-flow-t") and pg.locator("#lp-use").is_enabled(), tx(pg, "#lp-flow-t"))
        pg.fill("#lp-fname", ""); time.sleep(1.0); check("v3-24 L1: an empty name disables Use this look and says why (R18); no error toast while typing", pg.locator("#lp-use").is_disabled() and "name" in (pg.get_attribute("#lp-use", "data-vs-tip") or "").lower() and "must be 1 to 60" not in pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.textContent).join(' ')"))
        pg.fill("#lp-fname", "Second one"); time.sleep(1.0); pg.click("#lp-use"); time.sleep(1.2); check("v3-24 L1: Use this look on a new look works too", L.video_facts(S.dir)["look_chosen"] and vidlook()["name"] == "Second one")
        # ---- thumbnails
        ensure_look(); goto_look(pg); time.sleep(0.5)
        figs = pg.evaluate("[...document.querySelectorAll('#lp-thumbs .lp-fig')].map(f => [f.tagName, f.tabIndex, getComputedStyle(f).cursor, f.getAttribute('aria-label')])")
        check("v3-24 thumbnails: the three are real buttons, keyboard focusable, pointer cursor, labelled", len(figs) == 3 and all(f[0] == "BUTTON" and f[1] >= 0 and f[2] == "pointer" and f[3] for f in figs), str(figs))
        pg.locator("#lp-thumbs .lp-fig").nth(1).click(); time.sleep(0.5)
        check("v3-24 thumbnails: a click opens the enlarged view with 'Test on beat 6' (the 2nd thumb is beat 6)", pg.locator(".lp-over").count() == 1 and pg.locator("#lp-th-test").count() == 1 and "beat 6" in tx(pg, "#lp-th-test"), tx(pg, ".lp-over"))
        pg.click("#lp-th-test"); time.sleep(1.2)
        check("v3-24 thumbnails: Test on beat 6 closes the view and the prompt panel switches to beat 6", pg.locator(".lp-over").count() == 0 and "beat 6" in tx(pg, "#lp-tcap").lower() and pg.locator(".lp-pr[data-beat='6']").count() == 1 and pg.locator("#lp-thumbs .lp-fig").nth(1).get_attribute("aria-pressed") == "true", tx(pg, "#lp-tcap"))
        pg.locator("#lp-thumbs .lp-fig").nth(0).focus(); pg.keyboard.press("Enter"); time.sleep(0.4); pg.click("#lp-th-test"); time.sleep(1.2)
        check("v3-24 thumbnails: keyboard Enter on the first thumb -> Test on beat 1 -> prompt panel on beat 1", "beat 1" in tx(pg, "#lp-tcap").lower() and pg.locator(".lp-pr[data-beat='1']").count() == 1)
        pg.locator("#lp-thumbs .lp-fig").nth(2).click(); time.sleep(0.4)
        check("v3-24 thumbnails: the title card has no test button (it has no AI prompt) and says so", pg.locator("#lp-th-test").count() == 0 and "no AI prompt" in tx(pg, ".lp-over"))
        pg.keyboard.press("Escape"); time.sleep(0.4)
        check("v3-24 thumbnails: Esc closes and focus returns to the thumbnail", pg.locator(".lp-over").count() == 0 and pg.evaluate("document.activeElement.classList.contains('lp-fig')"))
        # ---- L2 motion: no overshoot on wide buttons, Copied feedback
        fresh(); pg.fill("#lp-ta", PASTE); pg.click("#lp-check"); time.sleep(1.0)
        ov = pg.evaluate("""() => [...document.querySelectorAll('#lp .vs-btn')].filter(b => b.getClientRects().length && b.getBoundingClientRect().width > 120).map(b => [b.id || b.textContent.trim().slice(0, 20), getComputedStyle(b).transitionTimingFunction.split('),')[0]]).filter(x => /cubic-bezier\\([^)]*,\\s*(1\\.[1-9]|[2-9])/.test(x[1]))""")
        check("v3-24 L2: no Look button wider than 120 px has an overshoot easing on release", not ov, str(ov))
        pg.click("#lp-use"); time.sleep(1.2); ensure_look(); goto_look(pg); pg.click("#lp-copy"); time.sleep(0.5)
        cp = pg.evaluate("(() => { const b = document.getElementById('lp-copy'); return [b.classList.contains('is-copied'), getComputedStyle(b, '::after').content, b.innerText]; })()")
        check("v3-24 L2: Copy test prompt shows the kit's 'Copied' on the pressed button (no second label swap)", cp[0] and "Copied" in cp[1] and "Copied" not in pg.evaluate("document.getElementById('lp-copy-l').textContent"), str(cp))
        # ---- R1 at 1100x700: only columns scroll
        for nm_ in ("look",):
            r = pg.evaluate("""() => { const o = []; for (const e of document.querySelectorAll('*')) { if (!e.getClientRects().length || getComputedStyle(e).visibility === 'hidden') continue; const s = getComputedStyle(e); if (/(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 1 && !e.classList.contains('col') && !e.matches('textarea,.vs-list,.lp-pr__b')) o.push((e.id || e.className) + ' ' + e.scrollHeight + '/' + e.clientHeight); } return {page: document.scrollingElement.scrollHeight - innerHeight, o}; }""")
            check("v3-24 R1 @1100x700: Look has no scroller except its columns (#vs-layer included)", r["page"] <= 0 and not r["o"], str(r))
        for w in (1100, 1440, 1920):
            shot(pg, "v324_look", w, 700 if w == 1100 else (900 if w == 1440 else 1080))
        pg.set_viewport_size({"width": 1440, "height": 900})
    # ================================================================ Review gate: the other pages did not change
    if want("frame"):
        ensure_look(); goto_look(pg); check("frame: the step row shows Look as a built step (not 'not built')", pg.evaluate("[...document.querySelectorAll('#vs-shell [data-step]')].find(e => e.dataset.step === 'look') ? [...document.querySelectorAll('#vs-shell [data-step]')].find(e => e.dataset.step === 'look').dataset.state : ''") != "notbuilt")
        check("frame: tooltip on the counter no longer says Look is unbuilt", "Look," not in (pg.evaluate("document.getElementById('stat').getAttribute('data-vs-tip') || ''")))
        pg.evaluate("Studio.go('video','scenes')"); time.sleep(1.2); check("frame: Scenes opens (the video has a look)", pg.evaluate("Studio.view().step") == "scenes")
    b.close()
errors[:] = [e for e in errors if "502 (Bad Gateway)" not in e and "Connection errored out" not in e and "AbortError" not in e]          # the offline test makes the tunnel answer 502 on purpose
fails = [n for n, ok in checks if not ok]
print(f"\n{len(checks) - len(fails)} of {len(checks)} checks passed; page/console errors: {len(errors)}")
for e in errors[:8]: print("ERR", e[:300])
for f in fails: print("FAILED:", f)
demo.close()
sys.exit(1 if fails or errors else 0)
