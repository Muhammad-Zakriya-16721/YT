"""Voices page (v3-06) in the real app (Gradio + Chromium, fake engine): layout R1/R2/R3/R6/R7/R9 at 1100/1440/1920, list/detail, play sample (offline too), set default, rename, notes, duplicate, delete + undo,
same-name guard, rights required, words confirm, test sentence + compare (fake engine), offline states, keyboard map, drop zone, Inspector voice defaults, hostile cases, screenshots of every state.
Run: /tmp/gv/bin/python tests/playwright_voices.py [OUTDIR] [only-substring]   (fixed port 7930; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, threading, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from studio import app as A, voices, audio, script_api, voices_api, store
from studio.jobs import Engine
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("VOICES_PORT", 7930))
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        time.sleep(0.4); n = int(24000 * max(len(text), 30) / 13.0); t = np.linspace(0, 1, n)
        return (0.12 * np.sin(2 * np.pi * (180 + seed % 40) * t)).astype(np.float32), 24000
OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True); ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
FAST = "window.__vsTiming = {hb: 250, backoff: [150, 150, 150, 150], stopMs: 2500, stopFails: 8, probeMs: 600, callMs: 1500};"
root = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, lambda p, w: []), prevent_thread_lock=True, server_port=PORT, quiet=True)
S.voice_test_tts = FakeTTS()
clip = os.path.join(root, "clip.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 24))).astype(np.float32), 24000)
short = os.path.join(root, "short.wav"); audio.write_wav(short, (0.1 * np.sin(np.linspace(0, 300, 24000 * 3))).astype(np.float32), 24000)
for nm, words in (("Narrator v2", "Hello there, this is a test of the voice clip words."), ("Narrator v1", "Older words for the first take of the narrator."), ("Soft documentary", "")):
    v = voices.save_voice(S.shared, nm, clip, prompt_text=words, consent_note="My own voice.")
    if words: voices.set_transcript(S.shared, v["id"], words, True)
voices.set_default_voice(S.shared, "Narrator_v2")
script_api.act(S, root, {"op": "create", "channel": "History", "number": 1, "title": "Aqueducts", "text": "One.\n\nTwo.", "voice": "Narrator_v2"})
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra if not ok or extra else "")
def want(name): return not ONLY or any(o in name for o in ONLY.split(","))
def tx(pg, sel): return pg.locator(sel).inner_text()
def waitf(pg, js, t=8000):
    try: pg.wait_for_function(js, timeout=t); return True
    except Exception: return False
def shot(pg, name, w=None, h=None):
    if w: pg.set_viewport_size({"width": w, "height": h or (1080 if w >= 1920 else 900)}); time.sleep(0.6)
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w or pg.viewport_size['width']}.png"))
def shots(pg, name):
    for w in (1100, 1440, 1920): shot(pg, name, w)
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(0.4)
def open_page(b, w=1440, h=900, reduced=False, init=None, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    if init: ctx.add_init_script(init)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)[:300])); pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
    pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state()", timeout=25000); time.sleep(0.8); return ctx, pg
def go_voices(pg):
    pg.evaluate("Studio.go('voices')"); pg.wait_for_selector("#vsp-body .vsp-row:not(.vsp-sk), #vsp-body .vsp-choose", timeout=15000); time.sleep(0.5)
def geometry(pg):
    return pg.evaluate("""() => { const q = s => document.querySelector(s), r = e => e && e.getBoundingClientRect(); const layer = q('#vs-layer'), m = q('.vsp-main'), d = q('.vsp-d'), col = q('#vsp-col');
      return {pageScroll: document.documentElement.scrollWidth > innerWidth + 1, docH: document.documentElement.scrollHeight > innerHeight + 1, rightClip: r(d) ? r(d).right > innerWidth + 1 : false, mainL: r(m) ? r(m).left : 0, colOverflow: col ? col.scrollHeight > col.clientHeight + 1 : false,
              rows: [...document.querySelectorAll('.vsp-row')].map(x => { const b = x.getBoundingClientRect(), n = x.querySelector('.vsp-nm').getBoundingClientRect(); return [Math.round(b.height), x.scrollWidth > x.clientWidth + 1]; })}; }""")

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])
    ctx, pg = open_page(b, permissions=["clipboard-read", "clipboard-write"], init=FAST)
    if want("layout"):
        go_voices(pg)
        check("page: Voices tab shows the v3 page, not the old Gradio tab", pg.locator("#vs-layer #vsp").count() == 1 and pg.locator("#vs-layer .gradio-container, #vs-layer #component-0 textarea").count() == 0)
        check("list: 3 voices, name + subline with real data (sample 0:24, used in 1 video, Default)", pg.locator(".vsp-row").count() == 3 and "Default" in tx(pg, ".vsp-row:nth-child(1) .vsp-nm small") and "Sample 0:24" in tx(pg, ".vsp-row:nth-child(1) .vsp-nm small") and "used in 1 video" in tx(pg, ".vsp-row:nth-child(1) .vsp-nm small"), tx(pg, ".vsp-row:nth-child(1) .vsp-nm small"))
        check("list: exactly one 'Default' badge, others offer 'Use for new videos'", pg.locator(".vsp-def").count() == 1 and pg.locator(".vsp-use").count() == 2)
        check("chips: unconfirmed words flagged on the voice without words", "Words not confirmed" in tx(pg, ".vsp-row:nth-child(3) .vsp-chips") and "Rights confirmed" in tx(pg, ".vsp-row:nth-child(1) .vsp-chips"), tx(pg, ".vsp-row:nth-child(3) .vsp-chips"))
        check("detail: sample facts are the real data (1 clip, 0:24) and the mockup's 'wav, mp3, m4a' text is gone", "1 clip, 0:24" in tx(pg, ".vsp-facts") and "mp3" not in tx(pg, "#vsp").lower() and "WAV only" in tx(pg, "#vsp-drop"), tx(pg, ".vsp-facts"))
        for w in (1100, 1440, 1920):
            shot(pg, "voices_list", w); g = geometry(pg)
            check(f"R1/R6 {w}: no page scroll, detail not clipped, rows not overflowing", not g["pageScroll"] and not g["rightClip"] and not any(o for _, o in g["rows"]), str(g))
        pg.locator(".vsp-ht .ihelp, .vsp-ht [data-vs-info]").first.click(); time.sleep(0.5)
        rd = pg.locator("[data-doc-read], .vs-pop[data-open] button", has_text="Read docs").first
        check("(i): the info popover has an ENABLED 'Read docs' that opens the voices-page docs", rd.count() == 1 and rd.is_enabled())
        rd.click(); time.sleep(0.6); check("(i): docs reader shows the page's docs", "Voice library" in tx(pg, "#doc-reader") and "voices/_trash" in tx(pg, "#doc-reader")); pg.keyboard.press("Escape"); time.sleep(0.4)
        check("R9: every status chip has a glyph and a word", pg.evaluate("[...document.querySelectorAll('.vsp-chip')].every(c => c.querySelector('svg') && c.innerText.trim().length > 2)"))

    def menu(pg, vid, act):
        pg.locator(f'.vsp-row[data-id="{vid}"] .vsp-mn').click(); pg.wait_for_selector("#vsp-menu[data-open]", timeout=4000); pg.locator(f'#vsp-menu [data-act="{act}"]').click(); time.sleep(0.4)
    def rows(): return pg.evaluate("[...document.querySelectorAll('.vsp-row')].map(r => r.dataset.id)")
    # ================================================================ play (original sample)
    if want("play"):
        go_voices(pg)
        reqs = []; pg.on("request", lambda r: reqs.append(r.post_data or "") if r.method == "POST" else None)
        pg.locator('.vsp-row:nth-child(1) .vsp-play').click(); time.sleep(0.7)
        check("play: the row button plays the original sample (pressed, equaliser/pause state, no waveform drawn when idle)", pg.locator('.vsp-row:nth-child(1) .vsp-play.is-on').count() == 1 and pg.locator('.vsp-row:nth-child(1) .vsp-play').get_attribute("aria-pressed") == "true" and pg.evaluate("!document.querySelector('canvas, .vp-wave')"), pg.evaluate("[(() => { const a = Studio.pages.voices._au(); return a && [a.paused, a.src.slice(-30), a.error && a.error.code, a.readyState]; })(), document.querySelector('.vs-toast') && document.querySelector('.vs-toast').innerText, document.querySelector('.vsp-row .vsp-play').className, document.querySelector('.vsp-row .vsp-play').getAttribute('aria-pressed')]"))
        check("play: position moves in the detail player", float(pg.evaluate("getComputedStyle(document.querySelector('#vsp-pfill')).getPropertyValue('--p')") or 0) > 0 or tx(pg, "#vsp-pt").startswith("0:0") and tx(pg, "#vsp-pt") != "0:00 / 0:24", tx(pg, "#vsp-pt"))
        shots(pg, "voices_playing")
        pg.locator('.vsp-row:nth-child(1) .vsp-play').click(); time.sleep(0.3)
        check("play: second click pauses", pg.locator('.vsp-play.is-on').count() == 0)
        pg.locator('.vsp-row:nth-child(2) .vsp-play').click(); time.sleep(0.6)
        check("play: another voice's button starts that sample and selects it; only one plays", pg.locator('.vsp-play.is-on').count() >= 1 and pg.locator('.vsp-row.is-sel').get_attribute("data-id") == "Narrator_v1" and pg.evaluate("[...document.querySelectorAll('.vsp-row .vsp-play.is-on')].length") == 1)
        pg.locator('.vsp-row:nth-child(2) .vsp-play').click(); time.sleep(0.2)
        check("play: playing a sample makes no engine or write call (instant, no GPU)", not any(w in r for r in reqs for w in ('\\"test\\"', 'compare', '\\"default\\"', 'confirm_words')), str(len(reqs)))
    # ================================================================ default, rename, notes, duplicate
    if want("manage"):
        go_voices(pg)
        pg.locator('.vsp-row[data-id="Narrator_v1"] .vsp-use').click(); time.sleep(0.8)
        check("default: Use for new videos moves the single Default badge", pg.locator(".vsp-def").count() == 1 and pg.locator('.vsp-row[data-id="Narrator_v1"] .vsp-def').count() == 1 and voices.default_voice(root) == "Narrator_v1")
        from studio import script_step_api as SSA
        check("default: the Script step's start data names it (new videos start with it)", SSA.init(S, root)["default_voice"] == "Narrator_v1")
        check("default: the default row is listed first", rows()[0] == "Narrator_v1", str(rows()))
        menu(pg, "Narrator_v2", "def"); time.sleep(0.6); check("default: menu entry sets it too", voices.default_voice(root) == "Narrator_v2")
        menu(pg, "Narrator_v1", "rename"); pg.wait_for_selector("#vsp-di"); pg.fill("#vsp-di", "Old take"); pg.keyboard.press("Enter"); time.sleep(0.8)
        check("rename: display name changes, id and folder stay, the video still finds the voice", "Old take" in tx(pg, '.vsp-row[data-id="Narrator_v1"] .vsp-nm') and os.path.exists(os.path.join(root, "voices", "Narrator_v1", "ref.wav")) and voices.load_voice(root, "Narrator_v1")["name"] == "Old take")
        menu(pg, "Narrator_v1", "rename"); pg.wait_for_selector("#vsp-di"); pg.fill("#vsp-di", "   "); pg.keyboard.press("Enter"); time.sleep(0.5)
        check("rename: an empty name is refused inline and the dialog stays", pg.locator("#vsp-de").is_visible() and pg.locator("#vsp-di").count() == 1); pg.keyboard.press("Escape"); time.sleep(0.3)
        pg.locator('.vsp-row[data-id="Narrator_v2"]').click(); time.sleep(0.5); pg.fill("#vsp-notes", "Warm, a little slow."); pg.locator("#vsp-sent").focus(); time.sleep(0.8)
        check("notes: saved on leaving the field, honest chip says Saved, file has it", tx(pg, "#vsp-ns") == "Saved" and voices.load_voice(root, "Narrator_v2")["notes"] == "Warm, a little slow.", tx(pg, "#vsp-ns"))
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state()", timeout=25000); time.sleep(0.8); go_voices(pg)
        check("reload: the same voice stays selected and the note is still there", pg.locator(".vsp-row.is-sel").get_attribute("data-id") == "Narrator_v2" and pg.input_value("#vsp-notes") == "Warm, a little slow.")
        menu(pg, "Narrator_v2", "dup"); time.sleep(0.8)
        check("duplicate: a copy with its own id, 'Copy of' name, selected", "Narrator_v2_copy" in rows() and "Copy of" in tx(pg, ".vsp-row.is-sel .vsp-nm") and os.path.exists(os.path.join(root, "voices", "Narrator_v2_copy", "ref.wav")))
    # ================================================================ delete, undo
    if want("delete"):
        go_voices(pg)
        pg.locator('.vsp-row[data-id="Narrator_v2_copy"]').click(); pg.keyboard.press("Delete"); pg.wait_for_selector(".vsp-dlg"); shots(pg, "voices_delete_dialog")
        check("delete: dialog says it moves to voices/_trash and can be undone", "voices/_trash" in tx(pg, ".vsp-dlg") and "undo" in tx(pg, ".vsp-dlg").lower())
        pg.locator(".vsp-dlg [data-ok]").dblclick(); time.sleep(1.0)
        check("delete: double click deletes once, folder moved to voices/_trash, not in the list", "Narrator_v2_copy" not in rows() and os.path.exists(os.path.join(root, "voices", "_trash", "Narrator_v2_copy", "ref.wav")) and len(os.listdir(os.path.join(root, "voices", "_trash"))) == 1)
        check("delete: a toast with Undo appears", pg.locator(".vs-toast .st-act", has_text="Undo").count() >= 1)
        pg.locator(".vs-toast .st-act", has_text="Undo").first.click(); time.sleep(0.9)
        check("undo: the voice is back, nothing left in _trash", "Narrator_v2_copy" in rows() and not os.listdir(os.path.join(root, "voices", "_trash")))
        pg.locator('.vsp-row[data-id="Narrator_v2"]').click(); pg.keyboard.press("Delete"); pg.wait_for_selector(".vsp-dlg")
        check("delete: a voice used by a video warns with the count and the title", "1 video" in tx(pg, ".vsp-dlg") and "Aqueducts" in tx(pg, ".vsp-dlg"), tx(pg, ".vsp-dlg")); pg.locator(".vsp-dlg [data-ok]").click(); time.sleep(0.6)
        check("delete default: asks which voice becomes the default (choices are the other voices)", pg.locator(".vsp-dlg input[type=radio]").count() == 3 and "default" in tx(pg, ".vsp-dlg").lower()); shots(pg, "voices_choose_default")
        pg.locator(".vsp-dlg input[type=radio]").nth(1).check(); pg.locator(".vsp-dlg [data-ok]").click(); time.sleep(1.0)
        check("delete default: voice moved, another is the default (exactly one)", "Narrator_v2" not in rows() and voices.default_voice(root) is not None and pg.locator(".vsp-def").count() == 1)
        pg.locator("#vsp-trash").click(); pg.wait_for_selector(".vsp-dlg"); shots(pg, "voices_trash")
        check("recently deleted: lists the folder and Restore brings it back", "Narrator v2" in tx(pg, ".vsp-dlg")); pg.locator(".vsp-dlg [data-ok]").click(); time.sleep(0.9)
        check("recently deleted: restored voice listed again", "Narrator_v2" in rows() and pg.locator("#vsp-trash").is_hidden())
    # ================================================================ words, check, test, compare
    if want("words"):
        go_voices(pg); pg.locator('.vsp-row[data-id="Soft_documentary"]').click(); time.sleep(0.6)
        check("words: voice without words shows the flag and a primary Confirm words", pg.locator("#vsp-wedit").inner_text().strip() == "Confirm words" and "Words not confirmed" in tx(pg, "#vsp-words"))
        check("words: test sentence disabled with the reason", pg.locator("#vsp-test").is_disabled() and "Confirm the words" in tx(pg, "#vsp-why"))
        pg.locator("#vsp-wedit").click(); pg.locator("#vsp-wguess").click(); time.sleep(1.2)
        check("words: Whisper suggestion not available here says why (no fake)", "Whisper" in tx(pg, "#vsp-werr") or pg.locator("#vsp-wguess").is_disabled(), tx(pg, "#vsp-werr"))
        S.voice_test_checker = lambda p: "soft documentary words as guessed"
        pg.locator("#vsp-wguess").click(); time.sleep(1.2)
        check("words: a guess is labelled as a guess and is not saved", "guess" in tx(pg, ".vsp-guess").lower() and voices.load_voice(root, "Soft_documentary")["needs_transcript"] and pg.input_value("#vsp-wt").startswith("soft documentary")); shots(pg, "voices_words_guess")
        pg.fill("#vsp-wt", ""); pg.locator("#vsp-wok").click(); time.sleep(0.4); check("words: empty text cannot be confirmed", pg.locator("#vsp-werr").is_visible())
        pg.fill("#vsp-wt", "Soft documentary words as spoken."); pg.locator("#vsp-wok").click(); time.sleep(0.8)
        check("words (V8): 5 words for a 24 s sample are refused with the numbers, nothing stored as confirmed", "too few" in tx(pg, "#vsp-werr") and "words a second" in tx(pg, "#vsp-werr") and voices.load_voice(root, "Soft_documentary")["needs_transcript"], tx(pg, "#vsp-werr"))
        pg.fill("#vsp-wt", " ".join(["soft documentary words as spoken in the sample"] * 5)); pg.locator("#vsp-wok").click(); time.sleep(1.0)
        check("words: confirmed: chip flag gone, stored", not voices.load_voice(root, "Soft_documentary")["needs_transcript"] and "Words not confirmed" not in tx(pg, '.vsp-row[data-id="Soft_documentary"] .vsp-chips'))
        pg.locator("#vsp-chk").click(); time.sleep(1.2)
        check("clip check: four chips from the saved sample, cached", pg.locator("#vsp-checks .vsp-cks .vs-chip").count() == 4 and os.path.exists(os.path.join(root, "voices", "Soft_documentary", "check.json"))); shots(pg, "voices_detail_checks")
        pg.locator("#vsp-test").click(); waitf(pg, "document.querySelector('#vsp-out audio')", 15000); time.sleep(0.3)
        check("test sentence: makes a clip with the voice (fake engine) and shows a player", pg.locator("#vsp-out audio").count() == 1 and pg.input_value("#vsp-sent").startswith("The water"), tx(pg, "#vsp-out")); shots(pg, "voices_test_done")
        pg.locator("#vsp-cmpsel .vs-select__btn").click(); pg.locator('[data-vsp-list] [role=option]').first.click(); waitf(pg, "document.querySelectorAll('#vsp-out audio').length === 2", 15000); time.sleep(0.3)
        check("compare: A and B clips and a Play A then B button", pg.locator("#vsp-out audio").count() == 2 and pg.locator("#vsp-ab").count() == 1); shots(pg, "voices_compare")
        pg.fill("#vsp-sent", "x" * 100); S.voice_test_tts = None
        S_models = getattr(S, "models", None); time.sleep(2.2)
        check("engine offline: the next refresh disables the test with the reason (no fake result)", waitf(pg, "document.querySelector('#vsp-test') && document.querySelector('#vsp-test').disabled", 9000) and "not available" in tx(pg, "#vsp-why"), tx(pg, "#vsp-why"))
        S.voice_test_tts = FakeTTS()
    # ================================================================ new voice chooser + drawer reuse + same-name guard + rights
    if want("new"):
        go_voices(pg); pg.keyboard.press("n"); pg.wait_for_selector(".vsp-dlg .vsp-card"); shots(pg, "voices_chooser")
        check("new voice: N opens the chooser with Record and Import", pg.locator(".vsp-dlg .vsp-card").count() == 2)
        pg.locator('.vsp-dlg [data-choose="imp"]').click(); pg.wait_for_selector(".vp-drawer"); time.sleep(0.5)
        check("new voice: the drawer is the Voice step's (reused), import panel shown, no 'Save and use here'", pg.locator("#vp-saveuse").count() == 0 and pg.locator("#vp-imp").is_visible() and "WAV" in tx(pg, "#vp-imp"))
        pg.set_input_files("#vp-file", short); waitf(pg, "document.querySelector('#vp-checks .vp-chk[data-ok]')", 15000); time.sleep(0.4)
        check("drawer: a 3 s sample is flagged (length check, 5 to 30 s)", "Length 3 s" in tx(pg, "#vp-checks") and pg.locator('#vp-checks .vp-chk[data-ok="0"]').count() >= 1)
        pg.fill("#vp-vname", "Narrator v3"); pg.fill("#vp-iwords", "Some words said."); pg.locator("#vp-save").click(); time.sleep(0.6)
        check("rights: saving without the rights box is refused in the drawer", "Tick the box" in tx(pg, "#vp-serr") and "Narrator_v3" not in [v["id"] for v in voices.list_voices(root)])
        pg.fill("#vp-vname", "Narrator v1"); pg.locator("#vp-own").check(); pg.locator("#vp-save").click(); pg.wait_for_selector("#vp-repl", timeout=8000); shots(pg, "voices_replace_guard")
        check("same name: 'Replace this voice?' appears, nothing was overwritten yet", "Replace this voice?" in tx(pg, "#vp-repl") and voices.load_voice(root, "Narrator_v1")["prompt_text"].startswith("Older words"), tx(pg, "#vp-repl"))
        pg.locator("#vp-rep-n").click(); time.sleep(0.3); check("same name: Pick another name focuses the name field", pg.evaluate("document.activeElement && document.activeElement.id") == "vp-vname")
        pg.fill("#vp-vname", "Narrator v3"); pg.locator("#vp-save").click(); time.sleep(1.5)
        check("new voice: saved, drawer closed, listed and selected on the Voices page", "Narrator_v3" in rows() and pg.locator(".vp-drawer").count() == 0 and pg.locator(".vsp-row.is-sel").get_attribute("data-id") == "Narrator_v3")
        pg.evaluate("Studio.voiceStep.openDrawer({source:'imp',hideUse:true})"); pg.wait_for_selector(".vp-drawer"); pg.set_input_files("#vp-file", short); waitf(pg, "document.querySelector('#vp-checks .vp-chk[data-ok]')", 15000)
        pg.fill("#vp-vname", "Narrator v3"); pg.fill("#vp-iwords", "Replaced words for the new sample."); pg.locator("#vp-own").check(); pg.locator("#vp-save").click(); pg.wait_for_selector("#vp-repl"); pg.locator("#vp-rep-y").click(); time.sleep(1.5)
        check("same name: Replace it replaces (new words stored)", voices.load_voice(root, "Narrator_v3")["prompt_text"] == "Replaced words for the new sample." and pg.locator(".vp-drawer").count() == 0)
        pg.evaluate("Studio.voiceStep.openDrawer({source:'imp',hideUse:true})"); pg.wait_for_selector(".vp-drawer")
        pg.set_input_files("#vp-file", {"name": "bad.wav", "mimeType": "audio/wav", "buffer": b"RIFFnotreallyawavefile" * 3}); time.sleep(2.5)
        check("hostile: a corrupt WAV is refused with a message, Save stays disabled", pg.locator("#vp-save").is_disabled() and pg.locator("#vp-checks .vp-merr").count() == 1, tx(pg, "#vp-checks"))
        pg.set_input_files("#vp-file", {"name": "notes.txt", "mimeType": "text/plain", "buffer": b"hello"}); time.sleep(0.5)
        check("hostile: a non-WAV file is refused", "Only WAV" in tx(pg, "#vp-ierr")); pg.keyboard.press("Escape"); time.sleep(0.4)
        drop = "(name, type) => { const dt = new DataTransfer(); dt.items.add(new File([new Uint8Array(2000)], name, {type})); const l = document.querySelector('#vs-layer'); l.dispatchEvent(new DragEvent('dragenter', {dataTransfer: dt, bubbles: true})); l.dispatchEvent(new DragEvent('drop', {dataTransfer: dt, bubbles: true, cancelable: true})); }"
        pg.evaluate(f"({drop})('x.mp3', 'audio/mpeg')"); time.sleep(0.6)
        check("drop anywhere: a non-WAV file gives a clear toast and no drawer", pg.locator(".vp-drawer").count() == 0 and pg.locator(".vs-toast", has_text="Only WAV").count() >= 1)
        pg.evaluate(f"({drop})('x.wav', 'audio/wav')"); pg.wait_for_selector(".vp-drawer", timeout=5000); time.sleep(0.5)
        check("drop anywhere: a WAV file opens the New-voice drawer on Import", pg.locator("#vp-imp").is_visible()); pg.keyboard.press("Escape"); time.sleep(0.4)
        menu(pg, "Narrator_v3", "copy"); time.sleep(0.5); check("menu: Copy voice id puts the id on the clipboard", pg.evaluate("navigator.clipboard.readText()") == "Narrator_v3")
    # ================================================================ keyboard, search, drop, inspector
    if want("keys"):
        go_voices(pg)
        for k in range(5): voices.save_voice(S.shared, f"Extra {k}", clip, prompt_text="extra words", consent_note="own"); voices.set_transcript(S.shared, f"Extra_{k}", "extra words", True)
        pg.evaluate("Studio.go('home')"); time.sleep(0.4); go_voices(pg); pg.wait_for_selector("#vsp-bar:not([hidden])", timeout=8000)
        check("search: appears once there are more than 6 voices", pg.locator("#vsp-bar").is_visible())
        pg.keyboard.press("/"); check("keys: / focuses the search", pg.evaluate("document.activeElement.id") == "vsp-q"); pg.fill("#vsp-q", "extra 3"); time.sleep(0.3)
        check("search: filters the list", rows() == ["Extra_3"], str(rows())); pg.fill("#vsp-q", "zzz"); time.sleep(0.3); check("search: no match says so", "No voice matches" in tx(pg, ".vsp-none")); pg.keyboard.press("Escape"); pg.locator("#vsp-col").focus(); time.sleep(0.3)
        first = rows()[0]; pg.locator(f'.vsp-row[data-id="{first}"]').click(); pg.keyboard.press("ArrowDown"); time.sleep(0.4)
        check("keys: Down selects the next voice", pg.locator(".vsp-row.is-sel").get_attribute("data-id") == rows()[1]); pg.keyboard.press("ArrowUp"); time.sleep(0.3); check("keys: Up goes back", pg.locator(".vsp-row.is-sel").get_attribute("data-id") == first)
        pg.keyboard.press("Space"); time.sleep(0.5); check("keys: Space plays the selected sample", pg.locator(".vsp-play.is-on").count() >= 1); pg.keyboard.press("Space"); time.sleep(0.3); check("keys: Space pauses", pg.locator(".vsp-play.is-on").count() == 0)
        pg.keyboard.press("ArrowDown"); pg.keyboard.press("d"); time.sleep(0.8); check("keys: D sets the selected voice as default", voices.default_voice(root) == pg.locator(".vsp-row.is-sel").get_attribute("data-id"))
        pg.keyboard.press("?"); time.sleep(0.5); check("keys: ? overlay lists the page keys", pg.locator("#help-dlg [data-vsp-key]").count() == 7); pg.keyboard.press("Escape"); time.sleep(0.3)
        pg.evaluate("Studio.go('home')"); time.sleep(0.5); check("keys: leaving the page removes its help rows and key handling", pg.evaluate("document.querySelectorAll('#help-dlg [data-vsp-key]').length") == 0)
        go_voices(pg); shots(pg, "voices_many")
        pg.locator("#vsp-defs").click(); pg.wait_for_selector("#insp[data-open]", timeout=8000); time.sleep(0.8); shots(pg, "voices_defaults_inspector")
        check("inspector: opens as 'Voice defaults', scope strip hidden, form has Quality passes", tx(pg, "#insp-title") == "Voice defaults" and not pg.locator("#isc").is_visible() and "Quality passes" in tx(pg, "#ip-form"), tx(pg, "#insp-title"))
        check("inspector: Read docs / (i) present", pg.locator("#insp .ihelp, #insp [data-vs-info]").count() >= 1)
        inp = pg.locator("#ip-form input[type=text], #ip-form input[type=number], #ip-form input:not([type])").first; inp.fill("12"); inp.press("Tab"); time.sleep(0.4); pg.locator("#if-apply").click(); time.sleep(1.2)
        check("inspector: Apply saves the channel DEFAULT (defaults/voice.json steps=12), no video touched", (store.load_default(root, "voice") or {}).get("steps") == 12, str(store.load_default(root, "voice")))
        pg.keyboard.press("Escape"); time.sleep(0.6)
        check("inspector: Esc closes it after Apply", pg.locator("#insp[data-open]").count() == 0, pg.evaluate("[document.activeElement.tagName + '#' + document.activeElement.id, !!document.querySelector('.vs-modal:not([hidden])'), [...document.querySelectorAll('.vs-pop[data-open]')].map(x => x.id)]"))
        if pg.locator("#insp[data-open]").count(): pg.locator("#insp-x").click(); time.sleep(0.5)
    # ================================================================ offline, corrupt, empty
    if want("states"):
        go_voices(pg)
        ctx.set_offline(True); waitf(pg, "Studio.conn && Studio.conn.state !== 'connected'", 15000); time.sleep(0.8)
        check("offline: New voice and Use for new videos are really disabled with a reason; playing a sample stays available", pg.locator("#vsp-new").is_disabled() and pg.locator(".vsp-use").first.is_disabled() and not pg.locator(".vsp-row .vsp-play").first.is_disabled() and bool(pg.locator("#vsp-new").get_attribute("data-vs-tip")), str(pg.locator("#vsp-new").get_attribute("data-vs-tip"))); pg.keyboard.press("n"); time.sleep(0.3); check("offline: N does nothing silently wrong (no chooser opens)", pg.locator(".vsp-dlg").count() == 0)
        shots(pg, "voices_offline"); ctx.set_offline(False); waitf(pg, "Studio.conn.state === 'connected'", 20000); time.sleep(1.0)
        n_now = len(voices.list_voices(S.shared)); pg.evaluate("Studio.go('home')"); time.sleep(0.8);
        check("counts: Home sidebar, readiness popover, Voices list and Voice-step list agree on the voice count", tx(pg, "#hp-voices").startswith(f"{n_now} voices") and pg.evaluate("Studio.ui.act({op: 'voices'}).then(r => r.n)") == n_now and len(__import__("studio.voice_api", fromlist=["x"])._voice_list(S)) == n_now, tx(pg, "#hp-voices") + " | " + tx(pg, "#cp")[:200])
        go_voices(pg)
        open(os.path.join(root, "voices", "Extra_4", "voice.json"), "w").write("{broken")
        pg.evaluate("Studio.go('home')"); time.sleep(0.3); go_voices(pg)
        check("corrupt voice.json: other voices listed, the damaged one is named, no crash", pg.locator(".vsp-broken").count() == 1 and "Extra_4" in tx(pg, ".vsp-broken") and pg.locator(".vsp-row").count() >= 5); shots(pg, "voices_broken")
        shutil.rmtree(os.path.join(root, "voices", "Extra_4"))
        moved = []
        for v in voices.list_voices(S.shared): moved.append(voices.trash_voice(S.shared, v["id"]))
        pg.evaluate("Studio.go('home')"); time.sleep(0.3); go_voices(pg)
        check("empty: the chooser is shown inline, no list, drop zone hidden", pg.locator(".vsp-choose.is-inline").count() == 1 and pg.locator("#vsp-drop").is_hidden() and pg.locator("#vsp-trash").is_visible()); shots(pg, "voices_empty"); shot(pg, "voices_empty", 1100); shot(pg, "voices_empty", 1920)
        for m in moved: voices.restore_voice(S.shared, m)
    if want("reduced"):
        ctx2, pg2 = open_page(b, reduced=True); go_voices(pg2); pg2.locator(".vsp-row:nth-child(1) .vsp-play").click(); time.sleep(0.8)
        check("reduced motion: the playing equaliser does not animate", pg2.evaluate("getComputedStyle(document.querySelector('.vsp-eq i')).animationName") == "none")
        pg2.locator(".vsp-row:nth-child(1) .vsp-play").click(); ctx2.close()
    if want("twotabs"):
        ctx3, pgb = open_page(b); go_voices(pgb); pgc = ctx.new_page(); pgc.goto(f"http://127.0.0.1:{PORT}"); pgc.wait_for_function("window.Studio && Studio.state && Studio.state()", timeout=25000); time.sleep(0.8); go_voices(pgc)
        vid = pgb.locator(".vsp-row").nth(1).get_attribute("data-id"); menu(pgb, vid, "del"); pgb.wait_for_selector(".vsp-dlg"); pgb.locator(".vsp-dlg [data-ok]").click(); time.sleep(1.0)
        menu(pgc, vid, "rename") if False else None
        pgc.locator(f'.vsp-row[data-id="{vid}"] .vsp-play').click(); time.sleep(0.8); pgc.evaluate("Studio.go('home')"); time.sleep(0.3); go_voices(pgc)
        check("two tabs: a voice deleted in tab B is gone in tab A after its next refresh, no error", vid not in pgc.evaluate("[...document.querySelectorAll('.vsp-row')].map(r => r.dataset.id)") and pgc.locator(".vsp-row").count() >= 1)
        for m in voices.list_trash(S.shared): voices.restore_voice(S.shared, m["folder"])
        pgc.close(); ctx3.close()
    ctx.close()
    bad = [n for n, ok in checks if not ok]
    print(f"\n{len(checks) - len(bad)} of {len(checks)} checks passed"); print("console/page errors:", errors[:6])
    b.close()
sys.exit(1 if bad or errors else 0)
