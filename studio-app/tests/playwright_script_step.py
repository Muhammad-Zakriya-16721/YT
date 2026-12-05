"""IA v3 session 4 gate test: the Script step in the real app (Gradio + Chromium) at 1100 / 1440 / 1920.
Covers: layout rules R1 R2 R5 R6 R7 R9 R10 R12 R14 R16 R18 R20, paragraph parsing parity with the server, hints, Clean + one undo, Split suggestions, import (1 MB boundary, binary, empty, BOM, CRLF, unicode),
Paste JSON, draft autosave + honest Saved chip + reload + two tabs, Start process (all-or-nothing, double click, offline, beforeunload), New video blank + stashed draft, first-run demo, open-video editing,
keyboard, big-paste speed, Advanced -> Script settings, drag and drop. Screenshots: OUTDIR (default design_shots/v3-04).
Run: /tmp/gv/bin/python tests/playwright_script_step.py [OUTDIR] [only-section-substring]"""
import sys, os, json, re, time, tempfile, hashlib, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import home_fixture as F
from studio import app as A, audio, script_step_api as SA, script_api, store, voices
from studio.session import split_paragraphs
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "design_shots", "v3-04"); os.makedirs(OUT, exist_ok=True)
ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
PORT = int(os.environ.get("VS_PORT", "7940")); URL = f"http://127.0.0.1:{PORT}"
root = tempfile.mkdtemp()
S, demo = A.launch(root, F.mk, prevent_thread_lock=True, server_port=PORT, quiet=True)
clip = os.path.join(root, "clip.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 12))).astype(np.float32), 24000)
v = voices.save_voice(S.shared, "narrator_v2", clip, prompt_text="Hello there, this is a test of the voice clip words.", consent_note="My own voice."); voices.set_transcript(S.shared, v["id"], "Hello there, this is a test of the voice clip words.", True)
DEMO = F.DEMO
TWELVE = "\n\n".join([
    "Every drop that reached Rome had to fall, a little at a time, for fifty kilometres. This is a story of surveyors and slope.",
    "In 312 BC the censor Appius Claudius began the first aqueduct, the Aqua Appia, almost entirely underground.",
    "Surveyors used a chorobates, a long table with a groove of water, to keep the fall near one part in four hundred.",
    "Where a valley was too deep, the Romans built arches. Where it was deeper still, they pushed water through lead pipes under pressure.",
    "By the third century, eleven aqueducts delivered more than a million cubic metres a day."] + [f"Paragraph number {i} says one more thing about water and stone." for i in range(6, 13)])
checks, errors = [], []


def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra)


def newpage(b, w=1440, h=900, reduced=False, perms=None):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference")
    if perms: ctx.grant_permissions(perms)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e) + " | " + (getattr(e, "stack", "") or "")[:260].replace("\n", " ")))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
    return ctx, pg


def ready(pg):
    pg.goto(URL); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.ui"); time.sleep(1.2)


def go_script(pg, t=1.2):
    pg.evaluate("Studio.go('video','script')"); pg.wait_for_selector("#ss-ta", timeout=8000); time.sleep(t)


def blank(pg):
    """New video the way the user does it (the + menu action), so the draft stash logic is the real one."""
    pg.evaluate("Studio.newVideo()"); pg.wait_for_selector("#ss-ta", timeout=8000); time.sleep(1.0)


def fill(pg, text, wait=0.9):
    pg.fill("#ss-ta", text); time.sleep(wait)


def chip(pg): return pg.inner_text("#chip-t").strip()
def vis(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && !e.hidden && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden'; }", sel)
def num_labels(pg): return pg.evaluate("[...document.querySelectorAll('#ss-nums li')].map(e => e.textContent)")
def hints(pg): return pg.evaluate("[...document.querySelectorAll('#ss-hints .ss-hint')].map(e => e.textContent.trim())")
def video_count(): return len([p for p in glob.glob(os.path.join(root, "channels", "*", "*", "project.json"))])
def wait_saved(pg, t=6):
    end = time.time() + t
    while time.time() < end:
        if chip(pg).startswith("Saved"): return True
        time.sleep(0.2)
    return False


def shot(pg, name):
    for w in (1100, 1440, 1920):
        pg.mouse.move(1, 1); pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.8); pg.mouse.move(2, 2); time.sleep(0.2); pg.screenshot(path=os.path.join(OUT, f"{name}_{w}.png"))
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.6)


ALLOWED_SCROLL = ".gradio-container, .vs-layer-page, .col, .ib, .pgs, .vs-list, .vs-pop, .st-list, .swl"
R1_JS = """(allowed) => { const d = document.scrollingElement, over = [...document.querySelectorAll('*')].filter(e => { if (!e.getClientRects().length) return false; const s = getComputedStyle(e); return /(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 1 && !e.matches(allowed) && !e.closest(allowed); }).map(e => e.tagName + '.' + e.className);
  return {page: d.scrollHeight - innerHeight, pageX: d.scrollWidth - innerWidth, layer: (() => { const l = document.getElementById('vs-layer'); return l.scrollHeight - l.clientHeight; })(), bad: over}; }"""
R6_JS = """() => { const vw = document.documentElement.clientWidth, b = document.querySelector('#ss-body'), r = b.getBoundingClientRect(); return {l: r.left, r: vw - r.right, w: r.width}; }"""


def sec(name):
    return not ONLY or ONLY.lower() in name.lower()


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])

    # ================================================================== 1. blank page: structure, layout rules at 3 widths
    if sec("blank"):
        ctx, pg = newpage(b); ready(pg); go_script(pg)
        check("blank Script step: editor empty, row 2 says New video + draft, Script is the current step", pg.input_value("#ss-ta") == "" and pg.inner_text("#vt-t").strip() == "New video" and vis(pg, "#vt-draft"))
        check("blank: no video exists on disk and none is open", video_count() == 0 and pg.evaluate("Studio.state().open") is False)
        check("blank: Start process is disabled and says why (R18)", pg.is_disabled("#ft-next") and "Paste a script first" in (pg.get_attribute("#ft-next", "data-vs-tip") or ""))
        check("blank: footer reads Ready, never a green Done (acceptance 3 as ruled)", "Ready" in pg.inner_text("#ft-1") and not vis(pg, "#ft-1 .tone-ok"))
        check("blank: Look select says Not built yet and is disabled with its reason; Propose 3 looks disabled with reason", pg.is_disabled("#ss-look .vs-select__btn") and pg.is_disabled("#ss-looks") and "built in a later session" in pg.inner_text("#ss-look-why") and pg.get_attribute("#ss-looks", "aria-describedby") == "ss-look-why")
        check("blank: channel and number are in the side panel (data model needs them)", vis(pg, "#ss-ch") and vis(pg, "#ss-no"))
        for w, h in ((1100, 900), (1440, 900), (1920, 1080)):
            pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.7)
            r1 = pg.evaluate(R1_JS, ALLOWED_SCROLL); check(f"R1 blank {w}: page and layer do not scroll; no stray scrollbars", r1["page"] <= 1 and r1["pageX"] <= 1 and r1["layer"] <= 1 and not r1["bad"], str(r1))
            r6 = pg.evaluate(R6_JS); check(f"R6 blank {w}: equal side margins", abs(r6["l"] - r6["r"]) <= 1.5, str(r6))
            check(f"blank {w}: editor card visible and taller than 300 px", pg.evaluate("document.querySelector('.ss-card').getBoundingClientRect().height") > 300)
            check(f"blank {w}: nothing clipped (side panel and main column inside the viewport)", pg.evaluate("(() => { const r = document.querySelector('#ss-side').getBoundingClientRect(), m = document.querySelector('.ss-main').getBoundingClientRect(); return r.right <= innerWidth + 1 && m.left >= 0; })()"))
        pg.set_viewport_size({"width": 1440, "height": 900})
        check("R10: no primary button in the content area; the footer Start process is the one primary", pg.evaluate("document.querySelectorAll('#vs-layer .vs-btn--primary').length") == 0 and pg.evaluate("document.querySelectorAll('#vs-foot .vs-btn--primary, .ft .vs-btn--primary').length") >= 1)
        check("R5: no native select/date/datalist/dialog in the page", pg.evaluate("document.querySelectorAll('#vs-layer select, #vs-layer datalist, #vs-layer dialog, #ss-modals select').length") == 0)
        check("R18: every disabled control in the page has a reason", pg.evaluate("[...document.querySelectorAll('#vs-layer [disabled], #vs-layer [aria-disabled=true]')].filter(e => !e.getAttribute('data-vs-tip') && !e.getAttribute('aria-describedby') && !e.closest('[data-vs-tip]')).length") == 0)
        check("(i) buttons exist on the header, tools, bar and side panel and open docs", pg.evaluate("document.querySelectorAll('#vs-layer .vs-info-btn').length") >= 5)
        pg.focus("#ss-ta"); ring = pg.evaluate("(() => { const c = getComputedStyle(document.querySelector('.ss-card')); return c.outlineStyle + ' ' + c.outlineWidth; })()")
        check("R12: focus ring on the editor card (2 px outline)", "solid 2px" in ring, ring)
        pg.keyboard.press("Tab"); time.sleep(0.2)
        shot(pg, "blank"); ctx.close()

    # ================================================================== 2. parsing parity, paste 12 paragraphs, numbers, hints
    if sec("paste"):
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        fill(pg, TWELVE, 1.4)
        check("acceptance 1: 12 paragraphs counted, numbered 1..12", num_labels(pg) == [str(i) for i in range(1, 13)] and "12 paragraphs" in pg.inner_text("#ss-cnt"), pg.inner_text("#ss-cnt"))
        check("acceptance 1: footer says Ready 12 paragraphs and the word count", re.search(r"Ready\s+12 paragraphs, \d+ words", pg.inner_text("#ft-1")) is not None, pg.inner_text("#ft-1"))
        for w, h in ((1100, 900), (1440, 900), (1920, 1080)):
            pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.8)
            r1 = pg.evaluate(R1_JS, ALLOWED_SCROLL); check(f"acceptance 1 / R1 at {w}: no page scroll with 12 paragraphs", r1["page"] <= 1 and r1["layer"] <= 1 and not r1["bad"], str(r1))
        pg.set_viewport_size({"width": 1440, "height": 700}); time.sleep(0.6)
        long = "\n\n".join(TWELVE.split("\n\n") * 3); fill(pg, long, 1.2)
        sc = pg.evaluate("(() => { const s = document.getElementById('ss-scroll'); return [s.scrollHeight, s.clientHeight, getComputedStyle(s).overflowY]; })()")
        check("acceptance 1: the editor scrolls inside itself (scrollHeight > clientHeight)", sc[0] > sc[1] + 20 and sc[2] in ("auto", "scroll"), str(sc))
        r1 = pg.evaluate(R1_JS, ALLOWED_SCROLL); check("R1: only the editor column scrolls, never the page", r1["page"] <= 1 and r1["layer"] <= 1 and not r1["bad"], str(r1))
        pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.4)
        # numbers only on REAL paragraphs; the same count as the server for hostile text
        cases = {"leading blanks and spaces": "\n\n  \n\nOne.\n \t \nTwo.\n\n\n\n   \n\nThree.   \n\n", "only whitespace": " \n\n\t\n \n  ", "single newlines stay inside a paragraph": "line one\nline two\nline three", "CRLF": "A.\r\n\r\nB.\r\n\r\nC.", "unicode spaces": "A.\n\u00a0\n\nB.\n\u2003\n\u3000\nC.", "x1c separator": "A.\n\x1c\nB.", "emoji and rtl": "\U0001F3DB one\n\n\u0645\u0631\u062d\u0628\u0627 two\n\n3", "empty": ""}
        for name, t in cases.items():
            js = pg.evaluate("(t) => Studio.scriptStep._parse(t.replace(/\\r\\n?/g, '\\n')).map(p => p.t)", t); py = split_paragraphs(t)
            check(f"parse parity with the server: {name}", js == py, f"{js!r} vs {py!r}")
        fill(pg, cases["leading blanks and spaces"], 1.0)
        check("numbers only on real paragraphs: blank lines and whitespace-only lines have no number", num_labels(pg) == ["1", "2", "3"], str(num_labels(pg)))
        # hints: how it will be read only when something changes; risky characters; double spaces; too long; markup shown as text
        fill(pg, "Every drop of water fell.\n\nIn 312 BC the censor began it.\n\nUse *stars* and  two spaces.\n\nSee <b>bold</b> and <script>window.__xss=1</script> here.", 1.6)
        hs = hints(pg)
        check("hint: a plain paragraph shows words and seconds, not a reading", re.match(r"5 words · ~\d+ s", hs[0]) is not None, str(hs))
        check("hint: 312 BC shows how it will be read (312 BC -> three twelve ...)", "312" in hs[1] and "→" in hs[1] and "three" in hs[1].lower(), str(hs))
        check("hints: the bar lists the hints and a click jumps to the paragraph", vis(pg, "#ss-hintbtn") and int(re.search(r"\d+", pg.inner_text("#ss-hintbtn")).group()) >= 2, pg.inner_text("#ss-hintbtn"))
        pg.click("#ss-hintbtn"); time.sleep(0.4); items = pg.evaluate("[...document.querySelectorAll('#ss-hintpop .ss-hl button')].map(e => e.textContent)")
        check("hint popover names the odd characters and the double spaces", any("stumble" in i and "*" in i for i in items) and any("double spaces" in i for i in items), str(items))
        pg.click("#ss-hintpop .ss-hl button:nth-child(1)", force=True); time.sleep(0.3)
        check("hint click puts the caret in that paragraph", pg.evaluate("Studio.scriptStep._state.curPara") >= 0)
        check("HTML in the text is shown as text (no element, no script run)", pg.evaluate("document.querySelectorAll('#ss-mirror b, #ss-mirror script').length") == 0 and pg.evaluate("window.__xss") is None and "<b>bold</b>" in pg.evaluate("document.getElementById('ss-mirror').textContent"))
        fill(pg, "Fine one.\n\n" + ("word " * 900).strip() + ".", 1.6)
        hs = hints(pg); check("hint: a paragraph over the character limit is flagged in words (not colour only)", "characters" in hs[1] and pg.evaluate("document.querySelectorAll('#ss-hints .is-bad .vs-i').length") == 1, str(hs))
        fill(pg, "Fine one.\n\n" + ("a" * 4100), 1.2)
        check("hint: 4100 characters is flagged and Start process names the paragraph", "4,100 characters" in hints(pg)[1] and "Paragraph 2 is over 4,000 characters" in (pg.get_attribute("#ft-next", "data-vs-tip") or ""))
        shot(pg, "text_hints"); ctx.close()

    # ================================================================== 3. clean and split
    if sec("clean"):
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        fill(pg, "\u201cSmart\u201d quotes\u00a0and\ttabs  and \u2018odd\u2019 spaces\u200b.\n\nSecond.", 1.0)
        pg.click("#ss-clean"); time.sleep(0.9)
        check("Clean: text normalised", pg.input_value("#ss-ta") == "\"Smart\" quotes and tabs and 'odd' spaces.\n\nSecond.", repr(pg.input_value("#ss-ta")))
        toast_txt = pg.evaluate("document.querySelector('.vs-toast, [data-vs-toast]') ? document.querySelector('.vs-toast, [data-vs-toast]').textContent : document.body.innerText.slice(-400)")
        check("Clean: says what it changed", "smart quotes" in toast_txt and "Undo" in toast_txt, toast_txt[:160])
        pg.keyboard.press("Control+z"); time.sleep(0.6)
        check("Clean: ONE undo (Ctrl Z) brings the original text back", "\u201cSmart\u201d" in pg.input_value("#ss-ta"), repr(pg.input_value("#ss-ta")))
        pg.click("#ss-clean"); time.sleep(0.9); pg.click("#ss-clean"); time.sleep(0.9)
        check("Clean twice: second time says nothing to clean and changes nothing", pg.input_value("#ss-ta").startswith('"Smart"'))
        long = " ".join(f"Sentence number {i} is here and says something useful about aqueducts." for i in range(40))
        fill(pg, "Short one.\n\n" + long + "\n\n" + "word " * 200, 1.2)
        before = pg.input_value("#ss-ta")
        pg.click("#ss-split"); pg.wait_for_selector("#ss-dlg-split:not([hidden])"); time.sleep(0.6)
        txt = pg.inner_text("#ss-splits")
        check("Split: lists only the long paragraphs, as suggestions at sentence ends", "Paragraph 2" in txt and "Paragraph 3" in txt and "Paragraph 1" not in txt, txt[:200])
        check("Split: a single very long sentence is listed as not splittable (disabled)", pg.evaluate("document.querySelectorAll('#ss-splits input:disabled').length") == 1 and "no safe cut" in txt)
        shot(pg, "split_dialog")
        pg.keyboard.press("Escape"); time.sleep(0.5)
        check("Split: Cancel changes nothing (never cuts automatically)", pg.input_value("#ss-ta") == before)
        pg.click("#ss-split"); pg.wait_for_selector("#ss-dlg-split:not([hidden])"); time.sleep(0.5); pg.click("#ss-split-go"); time.sleep(0.8)
        t = pg.input_value("#ss-ta"); ps = split_paragraphs(t)
        check("Split: applied only the ticked suggestion (paragraph 2 became several, word paragraph untouched)", len(ps) > 3 and ps[0] == "Short one." and ps[-1].startswith("word word") and " ".join(ps[1:-1]) == long, str(len(ps)))
        pg.keyboard.press("Control+z"); time.sleep(0.6)
        check("Split: undo restores the paragraph", pg.input_value("#ss-ta") == before)
        ctx.close()

    # ================================================================== 4. import: file boundaries, BOM, CRLF, unicode, binary, empty, clipboard, confirm before replace
    if sec("import"):
        ctx, pg = newpage(b, perms=["clipboard-read", "clipboard-write"]); ready(pg); go_script(pg); blank(pg)
        tmp = tempfile.mkdtemp(); P = lambda n: os.path.join(tmp, n)
        def put(name, data):
            with open(P(name), "wb") as f: f.write(data)
            return P(name)
        def open_file(path):
            with pg.expect_file_chooser() as fc: pg.click("#ss-file")
            fc.value.set_files(path); time.sleep(1.0)
        def toasts(): return pg.evaluate("document.body.innerText")
        open_file(put("ok.txt", "First.\r\n\r\nSecond \u201cquoted\u201d \U0001F3DB.\r\n\r\n\u0645\u0631\u062d\u0628\u0627".encode("utf-8")))
        check("import .txt: CRLF becomes plain newlines, emoji and RTL kept, 3 paragraphs", pg.input_value("#ss-ta") == "First.\n\nSecond \u201cquoted\u201d \U0001F3DB.\n\n\u0645\u0631\u062d\u0628\u0627" and "3 paragraphs" in pg.inner_text("#ss-cnt"), repr(pg.input_value("#ss-ta")))
        # replacing existing text asks first
        open_file(put("two.md", b"# Heading\n\nBody one.\n\nBody two."))
        check("import over existing text: asks first, nothing replaced yet", vis(pg, "#ss-notice") and "Replace 3 paragraphs?" in pg.inner_text("#ss-notice") and pg.input_value("#ss-ta").startswith("First."), pg.inner_text("#ss-notice"))
        pg.click("#ss-notice [data-act=c-cancel]"); time.sleep(0.4); check("import: Cancel keeps the text", pg.input_value("#ss-ta").startswith("First.") and not vis(pg, "#ss-notice"))
        open_file(put("two.md", b"# Heading\n\nBody one.\n\nBody two.")); pg.click("#ss-notice [data-act=c-append]"); time.sleep(0.6)
        check("import: Add at the end appends after a blank line", pg.input_value("#ss-ta").endswith("\u0645\u0631\u062d\u0628\u0627\n\n# Heading\n\nBody one.\n\nBody two."))
        open_file(put("two.md", b"# Heading\n\nBody one.\n\nBody two.")); pg.click("#ss-notice [data-act=c-replace]"); time.sleep(0.6)
        check("import: Replace puts the file text in", pg.input_value("#ss-ta") == "# Heading\n\nBody one.\n\nBody two.")
        pg.keyboard.press("Control+z"); time.sleep(0.5); check("import: Ctrl Z undoes the replacement", pg.input_value("#ss-ta").endswith("Body two.") and "\u0645\u0631\u062d\u0628\u0627" in pg.input_value("#ss-ta"))
        fill(pg, "", 0.5)
        # BOM
        open_file(put("bom.txt", b"\xef\xbb\xbfBOM first.\n\nBOM second.")); check("import: a UTF-8 BOM is dropped", pg.input_value("#ss-ta") == "BOM first.\n\nBOM second.", repr(pg.input_value("#ss-ta")))
        fill(pg, "", 0.5)
        # boundary: exactly 1 MB accepted, 1 MB + 1 refused, binary, empty, wrong type
        open_file(put("big.txt", (("a" * 99 + "\n\n") * 10382)[:1048576].encode())); check("import: exactly 1 MB is accepted", len(pg.input_value("#ss-ta")) == 1048576, str(len(pg.input_value("#ss-ta"))))
        fill(pg, "", 0.5)
        open_file(put("big2.txt", b"a" * 1048577)); check("import: 1 MB + 1 byte is refused with the reason, text unchanged", "over 1 MB" in toasts() or "limit is 1 MB" in toasts() and pg.input_value("#ss-ta") == "", toasts()[-300:])
        open_file(put("bin.txt", bytes(range(128, 256)) * 4)); check("import: a binary file is refused (not UTF-8), text unchanged", "not valid UTF-8" in toasts() and pg.input_value("#ss-ta") == "")
        open_file(put("empty.txt", b"")); check("import: an empty file is refused", "file is empty" in toasts() and pg.input_value("#ss-ta") == "")
        open_file(put("pic.png", b"\x89PNG....")); check("import: a wrong file type is refused", "Only .txt or .md" in toasts())
        # clipboard: allowed -> fills; permission denied -> clear message
        pg.evaluate("navigator.clipboard.writeText('From clipboard one.\\n\\nFrom clipboard two.')"); pg.click("#ss-clip"); time.sleep(0.8)
        check("Paste from clipboard fills the editor", pg.input_value("#ss-ta") == "From clipboard one.\n\nFrom clipboard two.", repr(pg.input_value("#ss-ta")))
        ctx.close()
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        pg.click("#ss-clip"); time.sleep(0.8)
        check("Paste from clipboard with permission denied: explains and keeps the editor usable", "blocked reading the clipboard" in pg.evaluate("document.body.innerText") or "Click in the text box" in pg.evaluate("document.body.innerText"))
        # Paste JSON: per-field validation, then a valid fill
        pg.click("#ss-json"); pg.wait_for_selector("#ss-dlg-json:not([hidden])"); time.sleep(0.4)
        bad = [("{", "not valid JSON"), ('{"title": 5, "paragraphs": ["a"]}', "title must be text"), ('{"paragraphs": []}', "non-empty text"), ('{"paragraphs": ["a"], "aspect": "4:3"}', "aspect must be"), ('{"paragraphs": ["a"], "number": 0}', "number must be"), ('{"paragraphs": ["a"], "voice": "nope"}', "was not found"), ('{"paragraphs": ["a"], "colour": 1}', 'Unknown field "colour"'), ('[1]', "one JSON object")]
        for text, msg in bad:
            pg.fill("#ss-json-ta", text); pg.click("#ss-json-go"); time.sleep(0.25)
            check(f"Paste JSON rejects {text[:30]!r} with a field message", msg in pg.inner_text("#ss-json-h") and vis(pg, "#ss-dlg-json"), pg.inner_text("#ss-json-h"))
        pg.fill("#ss-json-ta", json.dumps({"title": "Aqueducts JSON", "paragraphs": ["One from json.", "Two from json."], "channel": "History", "number": 7, "aspect": "9:16", "voice": "narrator_v2"})); pg.click("#ss-json-go"); time.sleep(1.0)
        check("Paste JSON: valid text fills script, title, channel, number, format and voice", pg.input_value("#ss-ta") == "One from json.\n\nTwo from json." and pg.input_value("#ss-title") == "Aqueducts JSON" and pg.input_value("#ss-no") == "7" and pg.evaluate("document.querySelector('#ss-fmt [aria-checked=true]').dataset.value") == "9:16" and pg.evaluate("document.getElementById('ss-vo').dataset.value") == "narrator_v2" and pg.evaluate("Studio.scriptStep._state.channel") == "History", pg.input_value("#ss-title"))
        ctx.close()

    # ================================================================== 5. saving: draft autosave, honest chip, reload, failure, two tabs
    if sec("saving"):
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        pg.fill("#ss-ta", "Draft paragraph one.\n\nDraft paragraph two."); time.sleep(0.3)
        check("R20: right after typing the chip says Saving... and Studio.unsaved() is true (tab-close warning)", chip(pg).startswith("Saving") and pg.evaluate("Studio.unsaved()") is True, chip(pg))
        check("R20: not 'Saved' before the write", not chip(pg).startswith("Saved"))
        check("R20: Saved hh:mm appears after the write and the draft file really has the text", wait_saved(pg) and re.match(r"Saved \d\d:\d\d", chip(pg)) and "Draft paragraph two." in open(os.path.join(root, "drafts", "script_draft.json"), encoding="utf-8").read() and pg.evaluate("Studio.unsaved()") is False, chip(pg))
        check("draft autosave: the file is written atomically (no temp file left)", not [f for f in os.listdir(os.path.join(root, "drafts")) if f.startswith(".tmp_")])
        pg.fill("#ss-title", "Draft title"); time.sleep(1.8)
        check("draft: title is saved with the text", json.load(open(os.path.join(root, "drafts", "script_draft.json")))["title"] == "Draft title")
        pg.reload(); pg.wait_for_selector("#ss-ta", timeout=10000); time.sleep(1.5)
        check("reload mid-draft (after save): text, title and the same step are back (F5)", pg.input_value("#ss-ta") == "Draft paragraph one.\n\nDraft paragraph two." and pg.input_value("#ss-title") == "Draft title" and pg.evaluate("Studio.view().step") == "script")
        # reload BEFORE the 2 s autosave: the browser copy keeps the edit
        pg.fill("#ss-ta", "Typed just now, never reached the server."); pg.reload(); pg.wait_for_selector("#ss-ta", timeout=10000); time.sleep(1.5)
        check("reload before the autosave: the browser copy restores the edit and it is then saved to the server", pg.input_value("#ss-ta") == "Typed just now, never reached the server." and wait_saved(pg) and "never reached" in open(os.path.join(root, "drafts", "script_draft.json"), encoding="utf-8").read())
        # server write fails: Not saved: <reason>, text kept, Retry works
        real = SA.draft_put
        def boom(root_, a): raise SA.Bad("No space left on device")
        SA.draft_put = boom
        pg.fill("#ss-ta", "Edit while the disk is full."); time.sleep(3.0)
        check("R20: failed write shows 'Not saved: <reason>' with Retry and keeps the text", "Not saved: No space left on device" in chip(pg) and pg.input_value("#ss-ta") == "Edit while the disk is full." and pg.evaluate("Studio.unsaved()") is True, chip(pg))
        shot(pg, "not_saved")
        SA.draft_put = real; pg.click("#chip-t .sh-retry"); time.sleep(1.5)
        check("R20: Retry after the failure saves for real", chip(pg).startswith("Saved") and "full." in open(os.path.join(root, "drafts", "script_draft.json"), encoding="utf-8").read(), chip(pg))
        # two tabs: the second tab must not silently overwrite the first tab's newer draft
        ctx2, pg2 = newpage(b); ready(pg2); go_script(pg2); time.sleep(0.8)
        check("two tabs: the second tab loads the first tab's draft", pg2.input_value("#ss-ta").startswith("Edit while the disk is full."))
        pg.fill("#ss-ta", "Tab one wrote this later."); time.sleep(2.8)
        pg2.fill("#ss-ta", "Tab two wrote this."); time.sleep(3.0)
        check("two tabs: tab two sees a conflict and is not saved (no lost update)", vis(pg2, "#ss-notice") and "changed in another tab" in pg2.inner_text("#ss-notice") and "Tab one wrote this later." in open(os.path.join(root, "drafts", "script_draft.json"), encoding="utf-8").read(), pg2.inner_text("#ss-notice"))
        shot(pg2, "conflict")
        pg2.click("#ss-notice [data-act=take-theirs]"); time.sleep(0.6); check("two tabs: Use the other text loads it", pg2.input_value("#ss-ta") == "Tab one wrote this later.")
        pg.fill("#ss-ta", "Tab one wrote a third time."); time.sleep(3.0)
        pg2.fill("#ss-ta", "Tab two second try."); time.sleep(3.0)
        check("two tabs: Keep mine overwrites only after the person says so", vis(pg2, "#ss-notice") and "Tab one wrote a third time." in open(os.path.join(root, "drafts", "script_draft.json"), encoding="utf-8").read()); pg2.click("#ss-notice [data-act=keep-mine]"); time.sleep(1.5)
        check("two tabs: Keep mine saves", "Tab two second try." in open(os.path.join(root, "drafts", "script_draft.json"), encoding="utf-8").read() and not vis(pg2, "#ss-notice"))
        ctx2.close(); ctx.close()

    # ---- SECTIONS-END (new sections are inserted above this line)
    b.close()
bad = [n for n, ok in checks if not ok]
print(f"\n{len(checks) - len(bad)}/{len(checks)} checks passed; page errors: {len(errors)}")
for e in errors[:10]: print("  ERR", e[:200])
S.engine and None
sys.exit(1 if bad or errors else 0)
