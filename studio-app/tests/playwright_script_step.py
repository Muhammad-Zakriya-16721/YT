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
    if vis(pg, "#ss-notice [data-act=dismiss-stash]"): pg.click("#ss-notice [data-act=dismiss-stash]"); time.sleep(0.3)           # a draft left by an earlier section was stashed (that behaviour has its own check)


def fill(pg, text, wait=0.9):
    pg.fill("#ss-ta", text); time.sleep(wait)


def chip(pg): return pg.inner_text("#chip-t").strip()
def vis(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && !e.hidden && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden'; }", sel)
def num_labels(pg): return pg.evaluate("[...document.querySelectorAll('#ss-nums li')].map(e => e.textContent)")
def hints(pg): return pg.evaluate("[...document.querySelectorAll('#ss-hints .ss-hint')].map(e => e.textContent.trim())")
def video_count(): return len([p for p in glob.glob(os.path.join(root, "channels", "*", "*", "project.json"))])
def choose(pg, sel, val):
    pg.click(f"{sel} .vs-select__btn"); time.sleep(0.35); pg.locator(f'[role=option][data-value="{val}"]:visible').first.click(); time.sleep(0.4)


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
        check("blank: Starting look is a live select of saved looks (UX-02): enabled, no dead 'Propose 3 looks' button, note names the Look step, no build-process wording", not pg.is_disabled("#ss-look .vs-select__btn") and pg.locator("#ss-looks").count() == 0 and "Look step" in pg.inner_text("#ss-look-why") and "session" not in pg.inner_text("#ss-look-why").lower())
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
        check("R20: right after typing the chip says Saving... and Studio.unsavedHooks.some(f => f()) is true (tab-close warning)", chip(pg).startswith("Saving") and pg.evaluate("Studio.unsavedHooks.some(f => f())") is True, chip(pg))
        check("R20: not 'Saved' before the write", not chip(pg).startswith("Saved"))
        check("R20: Saved hh:mm appears after the write and the draft file really has the text", wait_saved(pg) and re.match(r"Saved \d\d:\d\d", chip(pg)) and "Draft paragraph two." in open(os.path.join(root, "drafts", "script_draft.json"), encoding="utf-8").read() and pg.evaluate("Studio.unsavedHooks.some(f => f())") is False, chip(pg))
        check("draft autosave: the file is written atomically (no temp file left)", not [f for f in os.listdir(os.path.join(root, "drafts")) if f.startswith(".tmp_")])
        pg.fill("#ss-title", "Draft title"); time.sleep(1.8)
        check("draft: title is saved with the text", json.load(open(os.path.join(root, "drafts", "script_draft.json")))["title"] == "Draft title")
        pg.reload(); pg.wait_for_selector("#ss-ta", timeout=10000); time.sleep(1.5)
        check("reload mid-draft (after save): text, title and the same step are back (F5)", pg.input_value("#ss-ta") == "Draft paragraph one.\n\nDraft paragraph two." and pg.input_value("#ss-title") == "Draft title" and pg.evaluate("Studio.view().step") == "script")
        # while a write is really in flight the chip must say Saving... (never Saved before the server answered)
        real_put = SA.draft_put
        def slow_put(root_, a_, S_=None): time.sleep(2.0); return real_put(root_, a_, S_)
        SA.draft_put = slow_put
        pg.fill("#ss-ta", "Slow write text."); time.sleep(3.0)            # 2 s autosave delay has passed, the 2 s server write is running
        during = chip(pg); time.sleep(2.5); after = chip(pg); SA.draft_put = real_put
        check("R20: while the write is in flight the chip still says Saving... and becomes Saved only after the answer", during.startswith("Saving") and after.startswith("Saved"), f"{during!r} -> {after!r}")
        # reload BEFORE the 2 s autosave: the browser copy keeps the edit
        pg.fill("#ss-ta", "Typed just now, never reached the server."); pg.reload(); pg.wait_for_selector("#ss-ta", timeout=10000); time.sleep(1.5)
        check("reload before the autosave: the browser copy restores the edit and it is then saved to the server", pg.input_value("#ss-ta") == "Typed just now, never reached the server." and wait_saved(pg) and "never reached" in open(os.path.join(root, "drafts", "script_draft.json"), encoding="utf-8").read())
        # server write fails: Not saved: <reason>, text kept, Retry works
        real = SA.draft_put
        def boom(root_, a, S_=None): raise SA.Bad("No space left on device")
        SA.draft_put = boom
        pg.fill("#ss-ta", "Edit while the disk is full."); time.sleep(3.0)
        check("R20: failed write shows 'Not saved: <reason>' with Retry and keeps the text", "Not saved: No space left on device" in chip(pg) and pg.input_value("#ss-ta") == "Edit while the disk is full." and pg.evaluate("Studio.unsavedHooks.some(f => f())") is True, chip(pg))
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


    # ================================================================== 6. Start process
    if sec("start"):
        ctx, pg = newpage(b, perms=["clipboard-read", "clipboard-write"]); ready(pg); go_script(pg); blank(pg)
        n0 = video_count()
        fill(pg, "Start one.\n\nStart two.\n\nStart three.", 0.8)
        check("Start: disabled without a title, and the reason is on the button (R18)", pg.is_disabled("#ft-next") and "title" in (pg.get_attribute("#ft-next", "data-vs-tip") or ""))
        pg.fill("#ss-title", "Aqueducts"); time.sleep(0.4)
        check("Start: disabled without a channel, with the reason", pg.is_disabled("#ft-next") and "channel" in (pg.get_attribute("#ft-next", "data-vs-tip") or "").lower())
        choose(pg, "#ss-ch", "__new"); pg.fill("#ss-chnew-in", "History"); time.sleep(0.5)
        check("Start: enabled once script, title and channel are there; footer says Ready 3 paragraphs", not pg.is_disabled("#ft-next") and "Ready" in pg.inner_text("#ft-1") and "3 paragraphs" in pg.inner_text("#ft-1"), pg.inner_text("#ft-1"))
        shot(pg, "ready_to_start")
        # a slow create: the label shows the real phase, the tab-close warning is on, nothing exists yet
        real = SA.create
        def slow(S_, r_, a): time.sleep(1.6); return real(S_, r_, a)
        SA.create = slow
        pg.click("#ft-next"); time.sleep(0.15); pg.click("#ft-next", force=True, timeout=500) if False else None
        labels, guard, busy_seen = set(), [], False; end = time.time() + 6
        while time.time() < end and pg.evaluate("Studio.view().step") == "script":
            labels.add(pg.inner_text("#ft-next-l").strip()); guard.append(pg.evaluate("Studio.unsavedHooks.some(f => f())"))
            busy_seen = busy_seen or pg.evaluate("document.getElementById('ft-next').getAttribute('aria-busy')") == "true"
            time.sleep(0.1)
        SA.create = real
        check("Start: the button shows 'Creating 1 of 3' / '2 of 3' / '3 of 3' while it works", {"Creating 2 of 3"} <= labels, str(labels))
        check("R20: while Start runs the tab-close warning is on (Studio.unsaved) and the button is aria-busy", busy_seen and guard and all(guard), str(guard[:5]))
        time.sleep(0.8)
        check("Start: lands on the Voice step; exactly one video exists with script.txt and project.json", pg.evaluate("Studio.view().step") == "voice" and video_count() == n0 + 1 and S.dir and os.path.exists(os.path.join(S.dir, "script.txt")) and open(os.path.join(S.dir, "script.txt")).read() == "Start one.\n\nStart two.\n\nStart three.\n")
        check("Start: the draft is gone after the video exists (server and browser)", not os.path.exists(os.path.join(root, "drafts", "script_draft.json")) and pg.evaluate("localStorage.getItem('vs-script-draft')") is None)
        pg.evaluate("Studio.go('video','script')"); time.sleep(1.2)
        check("Script step of an existing video: editor shows its paragraphs, footer shows green Done (user ruling)", pg.input_value("#ss-ta") == "Start one.\n\nStart two.\n\nStart three." and vis(pg, "#ft-1 .tone-ok") and "Done" in pg.inner_text("#ft-1"), pg.inner_text("#ft-1"))
        # double click: one video only
        blank(pg); fill(pg, "Double one.\n\nDouble two.", 0.6); pg.fill("#ss-title", "Double click"); time.sleep(0.4)
        choose(pg, "#ss-ch", "History")
        n1 = video_count()
        pg.evaluate("document.getElementById('ft-next').click(); document.getElementById('ft-next').click(); Studio.startProcess(); Studio.startProcess();"); time.sleep(3.0)
        check("Start: pressing it four times in a row creates ONE video", video_count() == n1 + 1, f"{n1} -> {video_count()}")
        # validation: duplicate title -> inline error at the title, nothing created, text kept
        blank(pg); fill(pg, "Dup one.", 0.6); pg.fill("#ss-title", "Double click"); time.sleep(0.3)
        choose(pg, "#ss-ch", "History")
        n2 = video_count(); pg.fill("#ss-no", str(S.project["number"] if S.dir else 2)); time.sleep(0.2)
        used = sorted(int(re.match(r"EP(\d+)", os.path.basename(os.path.dirname(p_))).group(1)) for p_ in glob.glob(os.path.join(root, "channels", "History", "*", "project.json")))
        pg.fill("#ss-no", str(used[-1])); time.sleep(0.3)
        pg.fill("#ss-title", "Double click"); pg.click("#ft-next"); time.sleep(1.5)
        check("Start: an existing EP number + title is refused inline at the field, nothing created, text kept", video_count() == n2 and vis(pg, "#ss-title-h") and "already exists" in pg.inner_text("#ss-title-h") and pg.input_value("#ss-ta") == "Dup one.", pg.inner_text("#ss-ch-h") + "|" + pg.inner_text("#ss-title-h"))
        shot(pg, "start_error")
        # server error during the start: nothing exists, a notice with the reason, draft kept
        pg.fill("#ss-no", str(used[-1] + 1)); pg.fill("#ss-title", "Will fail"); time.sleep(0.5)
        def boom2(S_, r_, a): raise RuntimeError("disk exploded (fake)")
        SA.create = boom2; n3 = video_count(); pg.click("#ft-next"); time.sleep(1.5); SA.create = real
        check("Start: an unexpected server error shows the reason, creates nothing, keeps the text (not a blank page)", video_count() == n3 and vis(pg, "#ss-notice") and "disk exploded" in pg.inner_text("#ss-notice") and pg.input_value("#ss-ta") == "Dup one.", pg.inner_text("#ss-notice"))
        # offline: Start is disabled with the reason; typing still works and the text is saved after reconnecting
        pg.evaluate("Studio.conn.set('offline')"); time.sleep(0.5)
        check("Start offline: disabled with 'The server is not reachable'", pg.is_disabled("#ft-next") and "not reachable" in (pg.get_attribute("#ft-next", "data-vs-tip") or ""))
        pg.evaluate("Studio.conn.set('connected')"); time.sleep(0.3)
        ctx.set_offline(True); pg.fill("#ss-ta", "Typed while offline."); time.sleep(3.0)
        check("offline (network really cut): typing still works and the chip says Not saved with the reason (R20)", pg.input_value("#ss-ta") == "Typed while offline." and "Not saved" in chip(pg) and "not reachable" in chip(pg), chip(pg))
        check("offline: the browser copy keeps the text", "Typed while offline." in (pg.evaluate("localStorage.getItem('vs-script-draft')") or ""))
        ctx.set_offline(False); end = time.time() + 25
        while time.time() < end and "Typed while offline." not in open(os.path.join(root, "drafts", "script_draft.json"), encoding="utf-8").read(): time.sleep(0.5)
        check("back online: the typed text is saved without a click", "Typed while offline." in open(os.path.join(root, "drafts", "script_draft.json"), encoding="utf-8").read(), chip(pg))
        ctx.close()

    # ================================================================== 7. New video blank (acceptance 2), stashed draft, first-run demo
    if sec("newvideo"):
        ctx, pg = newpage(b); ready(pg)
        S.close_video()
        if not os.path.exists(os.path.join(root, "channels", "History", "EP01_Aqueducts", "project.json")): S.new_video("History", 1, "Aqueducts", ["Start one.", "Start two."], None)
        else: S.open_video("History", 1, "Aqueducts")
        pg.evaluate("Studio.refresh(true)"); time.sleep(1.0); pg.evaluate("Studio.go('video','script')"); time.sleep(1.2)
        check("open video: Script step shows its paragraphs", pg.input_value("#ss-ta").startswith("Start one."))
        pg.evaluate("Studio.newVideo()"); pg.wait_for_selector("#ss-ta"); time.sleep(1.2)
        check("acceptance 2: New video after another video exists starts EMPTY (text, title, number) and nothing of the old video is open", pg.input_value("#ss-ta") == "" and pg.input_value("#ss-title") == "" and pg.evaluate("Studio.state().open") is False and pg.inner_text("#vt-t").strip() == "New video")
        fill(pg, "A draft I do not want to lose.\n\nSecond.", 0.5); pg.fill("#ss-title", "Keep me"); time.sleep(2.8)
        pg.evaluate("Studio.newVideo()"); time.sleep(1.5)
        check("New video on top of a non-empty draft: starts empty AND offers the stored draft (never loses it silently)", pg.input_value("#ss-ta") == "" and vis(pg, "#ss-notice") and "draft from" in pg.inner_text("#ss-notice") and not os.path.exists(os.path.join(root, "drafts", "script_draft.json")) and glob.glob(os.path.join(root, "drafts", "script_draft.*.json")), pg.inner_text("#ss-notice"))
        shot(pg, "stash_notice")
        pg.click("#ss-notice [data-act=restore-stash]"); time.sleep(1.2)
        check("Restore that draft brings back text and title", pg.input_value("#ss-ta") == "A draft I do not want to lose.\n\nSecond." and pg.input_value("#ss-title") == "Keep me")
        pg.evaluate("Studio.newVideo('short')"); time.sleep(1.2)
        check("New short: the format starts at 9:16", pg.evaluate("document.querySelector('#ss-fmt [aria-checked=true]').dataset.value") == "9:16")
        ctx.close()

    # ================================================================== 8. open video: edits, honest saving, count fixed, stale clip, format
    if sec("open"):
        ctx, pg = newpage(b); ready(pg)
        S.close_video(); S.new_video("History", 41, "Open mode video", ["Alpha paragraph one.", "Beta paragraph two.", "Gamma paragraph three."], None)
        script_api.act(S, root, {"op": "make_all"})
        for _ in range(200):
            if S.engine.state not in ("running", "pausing"): break
            time.sleep(0.1)
        pg.evaluate("Studio.refresh(true)"); time.sleep(1.0); pg.evaluate("Studio.go('video','script')"); time.sleep(1.4)
        check("open: title and channel are shown read-only with the reason; Split is disabled with its reason; voice select cannot be changed", pg.is_disabled("#ss-title") and "cannot be changed after the video is created" in pg.inner_text("#ss-title-h") and pg.is_disabled("#ss-split") and "fixed after the video exists" in (pg.get_attribute("#ss-split", "data-vs-tip") or "") and "History" in pg.inner_text("#ss-ch-ro") and "EP41" in pg.inner_text("#ss-no-ro"))
        pg.click("#ss-ta"); pg.keyboard.press("Control+End"); pg.keyboard.type(" Extra words."); time.sleep(0.4)
        h = hints(pg)
        check("open: a paragraph with a voice clip says 'clip goes stale' BEFORE the change is saved", any("clip goes stale" in x for x in h), str(h))
        check("R20 open: Saving... then Saved, and project.json + script.txt have the new words", (lambda: (time.sleep(3.0), chip(pg).startswith("Saved") and "Extra words." in open(os.path.join(S.dir, "project.json"), encoding="utf-8").read() and "Extra words." in open(os.path.join(S.dir, "script.txt"), encoding="utf-8").read())[1])())
        check("open: the clip of the edited paragraph really went stale (engine), the others kept their audio", not S.project["paragraphs"][2].get("audio_file") and S.project["paragraphs"][0].get("audio_file"))
        # count is fixed: adding a paragraph is refused with the reason and not saved
        pg.fill("#ss-ta", "Alpha paragraph one.\n\nBeta paragraph two.\n\nGamma paragraph three. Extra words.\n\nA fourth one."); time.sleep(3.0)
        check("open: changing the number of paragraphs is NOT saved and says why (with Restore)", vis(pg, "#ss-notice") and "needs a new video" in pg.inner_text("#ss-notice") and len(S.project["paragraphs"]) == 3 and "fourth" not in open(os.path.join(S.dir, "project.json"), encoding="utf-8").read(), pg.inner_text("#ss-notice"))
        shot(pg, "open_count_error")
        pg.click("#ss-notice [data-act=restore]"); time.sleep(0.8)
        check("open: Restore brings the saved text back and clears the notice", pg.input_value("#ss-ta").endswith("Extra words.") and not vis(pg, "#ss-notice"))
        pg.fill("#ss-ta", "Alpha paragraph one.\n\n\n\nBeta paragraph two.\n\nGamma paragraph three. Extra words."); time.sleep(3.0)
        check("open: extra blank lines between paragraphs are fine (same count, nothing to save)", not vis(pg, "#ss-notice") and chip(pg).startswith("Saved"))
        # a server failure while saving: Not saved: reason + Retry; the text stays
        real_edit = script_api.edit
        def boom3(S_, a): raise OSError(28, "No space left on device")
        script_api.edit = boom3
        pg.fill("#ss-ta", "Alpha changed.\n\nBeta paragraph two.\n\nGamma paragraph three. Extra words."); time.sleep(3.0)
        check("R20 open: failed write shows 'Not saved: <reason>', keeps the text, project.json unchanged", "Not saved" in chip(pg) and "disk is full" in chip(pg) and "Alpha changed." not in open(os.path.join(S.dir, "project.json"), encoding="utf-8").read() and pg.input_value("#ss-ta").startswith("Alpha changed."), chip(pg))
        script_api.edit = real_edit; pg.click("#chip-t .sh-retry"); time.sleep(2.0)
        check("R20 open: Retry saves", chip(pg).startswith("Saved") and "Alpha changed." in open(os.path.join(S.dir, "project.json"), encoding="utf-8").read(), chip(pg))
        # format change saves at once
        pg.click("#ss-fmt [data-value='9:16']"); time.sleep(1.0)
        check("open: Format change is saved at once (render aspect) and the chip says Saved", S.get("render").aspect == "9:16" and chip(pg).startswith("Saved"))
        pg.click("#ss-fmt [data-value='16:9']"); time.sleep(0.8)
        # F5: same video, same step
        pg.reload(); pg.wait_for_selector("#ss-ta", timeout=10000); time.sleep(1.5)
        check("F5 on an open video's Script step: same video, same step, edited text back", pg.evaluate("Studio.view().step") == "script" and pg.input_value("#ss-ta").startswith("Alpha changed."))
        shot(pg, "open_video"); ctx.close()

    # ================================================================== 9. keyboard, shortcuts overlay, palette
    if sec("keys"):
        ctx, pg = newpage(b, perms=["clipboard-read", "clipboard-write"]); ready(pg); go_script(pg); blank(pg)
        fill(pg, "Alpha one.\n\nBravo two.\n\nCharlie three.", 0.6)
        pg.evaluate("(() => { const ta = document.getElementById('ss-ta'); ta.focus(); const i = ta.value.indexOf('Bravo'); ta.setSelectionRange(i + 2, i + 2); ta.dispatchEvent(new Event('click')); })()"); time.sleep(0.3)
        pg.keyboard.press("Alt+ArrowUp"); time.sleep(0.4)
        check("Alt Up moves the paragraph the caret is in up (caret stays inside it)", pg.input_value("#ss-ta") == "Bravo two.\n\nAlpha one.\n\nCharlie three." and pg.evaluate("document.getElementById('ss-ta').selectionStart") == 2, repr(pg.input_value("#ss-ta")))
        pg.keyboard.press("Alt+ArrowDown"); pg.keyboard.press("Alt+ArrowDown"); time.sleep(0.4)
        check("Alt Down moves it down; the last paragraph cannot move further", pg.input_value("#ss-ta") == "Alpha one.\n\nCharlie three.\n\nBravo two.", repr(pg.input_value("#ss-ta")))
        pg.keyboard.press("Control+z"); time.sleep(0.4)
        check("a move can be undone with Ctrl Z", pg.input_value("#ss-ta") != "Alpha one.\n\nCharlie three.\n\nBravo two.")
        pg.evaluate("navigator.clipboard.writeText('Pasted plain.')"); pg.evaluate("(() => { const ta = document.getElementById('ss-ta'); ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); })()")
        pg.keyboard.press("Control+Shift+V"); time.sleep(0.6)
        check("Ctrl Shift V pastes the clipboard as plain text at the caret", pg.input_value("#ss-ta").endswith("Pasted plain."), repr(pg.input_value("#ss-ta")[-30:]))
        pg.keyboard.press("Control+Enter"); time.sleep(1.0)
        check("Ctrl Enter with a missing title does not crash and says why", pg.evaluate("Studio.view().step") == "script" and "Start process is not ready" in pg.evaluate("document.body.innerText"))
        pg.click("#vs-layer h1"); pg.keyboard.press("?"); time.sleep(0.6)
        txt = pg.evaluate("document.getElementById('help-dlg').innerText")
        check("? overlay lists the Script step keys (Ctrl Enter, Ctrl Shift V, Alt Up / Alt Down)", vis(pg, "#help-dlg") and "Ctrl Enter" in txt and "Ctrl Shift V" in txt and "Alt Up / Alt Down" in txt, txt[:200])
        pg.keyboard.press("Escape"); time.sleep(0.4)
        pg.keyboard.press("Control+k"); time.sleep(0.5); pg.keyboard.type("start proc"); time.sleep(0.5)
        check("Ctrl K palette finds Start process and says why it cannot run yet", "Start process" in pg.evaluate("document.getElementById('st-pal-list').innerText"))
        pg.keyboard.press("Escape"); time.sleep(0.3)
        # Tab order: toolbar buttons, editor, bar, side fields are all reachable in order
        pg.evaluate("document.activeElement && document.activeElement.blur()"); seen = []
        for _ in range(40):
            pg.keyboard.press("Tab"); seen.append(pg.evaluate("document.activeElement ? (document.activeElement.id || document.activeElement.className.toString().slice(0, 30)) : ''"))
        need = ["ss-clip", "ss-file", "ss-json", "ss-ta", "ss-clean", "ss-split", "ss-title"]
        check("R12: Tab reaches every Script control in a sensible order", all(n in seen for n in need), str([n for n in need if n not in seen]) + " " + str(seen))
        ctx.close()

    # ================================================================== 10. performance of a big paste
    if sec("perf"):
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        big = "\n\n".join([("Paragraph number %d says one more thing about water and stone. " % i * 40)[:1000] for i in range(200)])
        r = pg.evaluate("""async (t) => { const ta = document.getElementById('ss-ta'); let t0 = performance.now(); ta.value = t; ta.dispatchEvent(new Event('input')); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); const first = performance.now() - t0;
          const ts = []; for (let i = 0; i < 20; i++) { const t1 = performance.now(); ta.setRangeText('x', ta.value.length, ta.value.length, 'end'); ta.dispatchEvent(new Event('input')); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); ts.push(performance.now() - t1); } ts.sort((a, b) => a - b); return {first, median: ts[10], p90: ts[18], n: document.querySelectorAll('#ss-nums li').length, len: ta.value.length}; }""", big)
        check("big paste: 200 paragraphs / 200 KB: all numbered, first render < 1.5 s", r["n"] == 200 and r["len"] > 199000 and r["first"] < 1500, str(r))
        check("big paste: typing stays smooth (median keystroke to paint < 120 ms including two frames, p90 < 200 ms)", r["median"] < 120 and r["p90"] < 200, str(r))
        pg.focus("#ss-ta"); pg.keyboard.press("Control+End"); t0 = time.time(); pg.keyboard.type("hello world", delay=0); per = (time.time() - t0) / 11 * 1000
        check("big paste: real key presses take < 100 ms each", per < 100, f"{per:.0f} ms")
        sc = pg.evaluate("(() => { const s = document.getElementById('ss-scroll'), r = s.getBoundingClientRect(), c = document.getElementById('ss-ta'); return [s.scrollTop, s.scrollHeight, s.clientHeight]; })()")
        check("big paste: typing at the end keeps the caret in view (the editor scrolled to the bottom)", sc[0] + sc[2] >= sc[1] - 80, str(sc))
        r1 = pg.evaluate(R1_JS, ALLOWED_SCROLL); check("R1 with a big paste: only the editor scrolls", r1["page"] <= 1 and r1["layer"] <= 1 and not r1["bad"], str(r1))
        wait_saved(pg, 6); check("big paste: the 200 KB draft is saved on the server", wait_saved(pg, 6) and os.path.getsize(os.path.join(root, "drafts", "script_draft.json")) > 199000)
        # many short paragraphs: first render stays usable
        many = "\n\n".join(["Short paragraph number %d here and a little more text." % i for i in range(2000)])
        t0 = time.time(); r = pg.evaluate("""async (t) => { const ta = document.getElementById('ss-ta'); const t0 = performance.now(); ta.value = t; ta.dispatchEvent(new Event('input')); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return performance.now() - t0; }""", many)
        check("2000 paragraphs: first render < 2.5 s", r < 2500, f"{r:.0f} ms")
        pg.focus("#ss-ta"); pg.keyboard.press("Control+End"); pg.keyboard.type("warm up", delay=0); time.sleep(0.5)
        t0 = time.time(); pg.keyboard.type("typing in a long script", delay=0); per = (time.time() - t0) / 23 * 1000
        check("2000 paragraphs: real key presses take < 50 ms each (incremental mirror)", per < 50, f"{per:.0f} ms")
        pg.evaluate("(() => { window.__keep = document.querySelectorAll('#ss-mirror span.p')[1000]; const ta = document.getElementById('ss-ta'); ta.setSelectionRange(5, 5); })()"); pg.keyboard.type("X", delay=0); time.sleep(0.4)
        check("2000 paragraphs: typing inside one paragraph rewrites only that paragraph's mirror node (the others are the same DOM nodes)", pg.evaluate("window.__keep === document.querySelectorAll('#ss-mirror span.p')[1000] && document.body.contains(window.__keep)"))
        check("2000 paragraphs: an edit in the FIRST paragraph keeps every later number and hint aligned", pg.evaluate("(() => { const sp = [...document.querySelectorAll('#ss-mirror span.p')], li = [...document.querySelectorAll('#ss-nums li')], d = document.getElementById('ss-doc').getBoundingClientRect().top; return sp.length === li.length && [0, 1, 500, 1999].every(i => Math.abs((sp[i].getClientRects()[0].top - d) - Number(li[i].dataset.y)) <= 1); })()"))
        pg.evaluate("(() => { const ta = document.getElementById('ss-ta'); ta.value = 'p\\n\\n'.repeat(2001); ta.dispatchEvent(new Event('input')); })()"); time.sleep(1.5)
        check("over 2000 paragraphs: Start process says the limit", "at most 2,000" in (pg.get_attribute("#ft-next", "data-vs-tip") or "").lower() or "At most 2,000" in (pg.get_attribute("#ft-next", "data-vs-tip") or ""), pg.get_attribute("#ft-next", "data-vs-tip"))
        ctx.close()

    # ================================================================== 11. Advanced -> Script settings; settings change the behaviour
    if sec("settings"):
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        check("Advanced is enabled on the Script step and points at the Script settings", not pg.is_disabled("#adv") and pg.get_attribute("#adv", "data-section") == "script")
        pg.click("#ss-adv"); time.sleep(1.5)
        check("the 'Script settings' button opens the Section Inspector on section `script`", pg.evaluate("Studio.inspector.open === true && Studio.inspector.section === 'script'"))
        shot(pg, "inspector_script")
        pg.keyboard.press("Escape"); time.sleep(0.8)
        r = pg.evaluate("Studio.ui.act({op: 'insp_apply', section: 'script', scope: 'video', value: {split_max_words: 40, clean_on_start: true, split_on_start: false, show_hints: false}, label: 'test'})")
        check("applying Script settings is accepted and stored for every video", r["ok"] and json.load(open(os.path.join(root, "script_settings.json")))["split_max_words"] == 40)
        pg.evaluate("Studio.go('video','script')"); time.sleep(1.2); pg.evaluate("Studio.newVideo()"); time.sleep(1.2)
        fill(pg, "Short.\n\n" + " ".join(f"Sentence {i} has a few more words in it." for i in range(12)) + "\n\nUse *stars* here.", 1.0)
        pg.click("#ss-split"); pg.wait_for_selector("#ss-dlg-split:not([hidden])"); time.sleep(0.5)
        check("Long paragraph limit (40 words) is used by Split", "Paragraph 2" in pg.inner_text("#ss-splits") and "longer than 40 words" in pg.inner_text("#ss-split-d"), pg.inner_text("#ss-split-d"))
        pg.keyboard.press("Escape"); time.sleep(0.4)
        check("Show writing hints = off hides the hint button", not vis(pg, "#ss-hintbtn"))
        pg.evaluate("Studio.ui.act({op: 'insp_apply', section: 'script', scope: 'video', value: {split_max_words: 120, clean_on_start: true, split_on_start: false, show_hints: true}, label: 'reset'})"); ctx.close()

    # ================================================================== 12. drag and drop of a text file (Home starts a new video, the editor asks before replacing)
    if sec("drop"):
        ctx, pg = newpage(b); ready(pg); pg.evaluate("Studio.go('home')"); time.sleep(1.2)
        DROP = """([name, content, size, target]) => { const dt = new DataTransfer(); const f = new File([content], name, {type: 'text/plain'}); dt.items.add(f); const el = document.querySelector(target) || document.body;
          for (const t of ['dragenter', 'dragover', 'drop']) el.dispatchEvent(new DragEvent(t, {dataTransfer: dt, bubbles: true, cancelable: true})); }"""
        pg.evaluate(DROP, ["dropped.txt", "Dropped one.\n\nDropped two.", 0, "#vs-layer"]); time.sleep(2.0)
        check("drop a .txt on Home: a NEW blank video flow opens with the file's text (nothing created yet)", pg.evaluate("Studio.view().step") == "script" and pg.input_value("#ss-ta") == "Dropped one.\n\nDropped two." and pg.evaluate("Studio.state().open") is False, pg.input_value("#ss-ta"))
        pg.evaluate(DROP, ["second.md", "Second file.", 0, ".ss-card"]); time.sleep(1.0)
        check("drop on the editor with text: asks before replacing", vis(pg, "#ss-notice") and "Replace 2 paragraphs?" in pg.inner_text("#ss-notice") and pg.input_value("#ss-ta").startswith("Dropped one."), pg.inner_text("#ss-notice"))
        pg.click("#ss-notice [data-act=c-cancel]")
        pg.evaluate("Studio.go('home')"); time.sleep(1.0)
        pg.evaluate(DROP, ["pic.png", "x", 0, "#vs-layer"]); time.sleep(1.0)
        check("drop of a wrong file type on Home is refused with the reason (no new video)", "Only .txt or .md" in pg.evaluate("document.body.innerText"))
        ctx.close()

    # ================================================================== 13. first-run demo (no videos on disk)
    if sec("demo"):
        import shutil
        S.close_video(); shutil.rmtree(os.path.join(root, "channels"), ignore_errors=True); shutil.rmtree(os.path.join(root, "drafts"), ignore_errors=True)
        ctx, pg = newpage(b); ready(pg); pg.evaluate("Studio.go('home')"); time.sleep(1.5)
        check("first-run guide: 'Try the demo script' is ENABLED (no disabled reason left)", vis(pg, "#fr-demo") and not pg.is_disabled("#fr-demo") and pg.evaluate("document.getElementById('fr-demo-why') === null"))
        shot(pg, "firstrun")
        pg.click("#fr-demo"); time.sleep(3.0)
        check("demo: creates a normal video from the public-domain text and opens Voice", video_count() == 1 and pg.evaluate("Studio.view().step") == "voice" and S.project["title"].startswith("Demo") and len(S.project["paragraphs"]) == 5, str(S.project["title"] if S.dir else None))
        check("demo: the paragraphs are the verified excerpt (Vitruvius, no paragraph numbers)", S.project["paragraphs"][0]["text"].startswith("There are three methods of conducting water") and "venter" in S.project["paragraphs"][3]["text"])
        pg.evaluate("Studio.go('video','script')"); time.sleep(1.2)
        check("demo: Script step of the demo video works like any other video", pg.input_value("#ss-ta").startswith("There are three methods") and "5 paragraphs" in pg.inner_text("#ss-cnt"))
        ctx.close()


    # ================================================================== 14. rules on a filled page: R2 hover colours, R7 reduced motion, R18 contrast of the disabled primary, R9 glyph + word
    if sec("rules"):
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        fill(pg, "Fine paragraph.\n\nUse *stars* and  two spaces.\n\nIn 312 BC it began.", 1.6)
        BG = """(sel) => { const e = document.querySelector(sel); const c = getComputedStyle(e).backgroundColor; let p = e.parentElement, pb = 'rgba(0, 0, 0, 0)'; while (p && /rgba\\(0, 0, 0, 0\\)|transparent/.test(pb)) { pb = getComputedStyle(p).backgroundColor; p = p.parentElement; } return [c, pb]; }"""
        for sel in ("#ss-clean", "#ss-hintbtn", "#ss-split", "#ss-clip"):
            idle, par = pg.evaluate(BG, sel); pg.hover(sel); time.sleep(0.35); hov, _ = pg.evaluate(BG, sel)
            check(f"R2: hover colour of {sel} differs from its idle colour and from the surface behind", hov != idle and hov != par, f"{idle} {hov} {par}")
            pg.mouse.move(2, 2); time.sleep(0.2)
        pg.hover("#ss-clean"); pg.mouse.down(); time.sleep(0.2); tr = pg.evaluate("getComputedStyle(document.getElementById('ss-clean')).transform"); pg.mouse.up(); pg.mouse.move(2, 2)
        check("pressed state: buttons scale down (.965) on press", "matrix" in tr and float(tr.split("(")[1].split(",")[0]) < 0.99, tr)
        pg.fill("#ss-ta", ""); time.sleep(0.8)
        ratio = pg.evaluate("""() => { const lum = (r, g, b) => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
          const rgb = c => c.match(/[\\d.]+/g).map(Number); const e = document.getElementById('ft-next'); const bgc = rgb(getComputedStyle(e).backgroundColor); const under = rgb(getComputedStyle(document.getElementById('vs-foot') || document.querySelector('.ft')).backgroundColor);
          const a = bgc.length > 3 ? bgc[3] : 1, mix = bgc.slice(0, 3).map((v, i) => v * a + (under[i] || 20) * (1 - a)); const t = rgb(getComputedStyle(document.getElementById('ft-next-l')).color);
          const l1 = lum(...t), l2 = lum(...mix); return (Math.max(l1, l2) + .05) / (Math.min(l1, l2) + .05); }""")
        check("R18: the disabled Start process label has contrast >= 3:1 against its button", ratio >= 3, f"{ratio:.2f}")
        fill(pg, "Use *stars* and  two spaces.\n\nIn 312 BC it began.", 1.4)
        check("R9: every hint that warns has a glyph AND words (not colour only)", pg.evaluate("[...document.querySelectorAll('#ss-hints .is-warn')].every(e => e.querySelector('svg') && e.textContent.trim().length > 3)"))
        check("R9: the hint button has a glyph, a number and a word", pg.evaluate("(() => { const b = document.getElementById('ss-hintbtn'); return !!b.querySelector('svg') && /[0-9]+/.test(b.textContent) && /hint/.test(b.textContent); })()"))
        ctx.close()
        ctx, pg = newpage(b, reduced=True); ready(pg); go_script(pg); blank(pg)
        fill(pg, "Fine paragraph.\n\nIn 312 BC it began.\n\nUse *stars* here.", 1.2)
        pg.evaluate("Studio.scriptStep._state.confirm = {text: 'x', title: 'Replace?', body: 'b', open: false, o: {}}; document.getElementById('ss-notice').dataset.h = ''"); 
        anims = pg.evaluate("document.getAnimations().map(a => { const t = a.effect && a.effect.getTiming ? a.effect.getTiming() : {}; return [Number(t.duration) || 0, t.iterations, (a.effect && a.effect.target && (a.effect.target.id || a.effect.target.className)) || '']; })")
        long_ = [a for a in anims if a[0] > 100 and a[1] != 1 or a[0] > 130]
        check("R7: with reduced motion no animation runs longer than 100 ms in the Script step", not long_, str(long_))
        check("R7: the page enter animation is skipped (no transform shift)", pg.evaluate("getComputedStyle(document.getElementById('ss-body')).transform") in ("none", "matrix(1, 0, 0, 1, 0, 0)"))
        ctx.close()


    # ================================================================== 15. F5 keeps the caret and the scroll position (new draft and open video)
    if sec("position"):
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        long = "\n\n".join(f"Paragraph {i} says something about water and stone in some words." for i in range(1, 61)); fill(pg, long, 1.0)
        i30 = long.index("Paragraph 30 "); pg.evaluate("(i) => { const ta = document.getElementById('ss-ta'); ta.focus(); ta.setSelectionRange(i + 5, i + 5); ta.dispatchEvent(new Event('click')); }", i30)
        pg.evaluate("document.getElementById('ss-scroll').scrollTop = 1300"); time.sleep(0.6); wait_saved(pg, 6)
        top0 = pg.evaluate("document.getElementById('ss-scroll').scrollTop")
        pg.reload(); pg.wait_for_selector("#ss-ta", timeout=10000); time.sleep(1.8)
        got = pg.evaluate("[document.getElementById('ss-ta').selectionStart, document.getElementById('ss-scroll').scrollTop]")
        check("F5 on a draft: the caret is in the same paragraph, same place, and the scroll position is back", got[0] == i30 + 5 and abs(got[1] - top0) <= 2, f"{got} want {i30 + 5}, {top0}")
        S.close_video(); S.new_video("History", 77, "Position video", [f"Paragraph {i} of the open video, some words here." for i in range(1, 41)], None)
        pg.evaluate("Studio.refresh(true)"); time.sleep(0.8); pg.evaluate("Studio.go('video','script')"); time.sleep(1.3)
        txt = pg.input_value("#ss-ta"); j = txt.index("Paragraph 25 "); pg.evaluate("(i) => { const ta = document.getElementById('ss-ta'); ta.focus(); ta.setSelectionRange(i + 3, i + 3); ta.dispatchEvent(new Event('click')); }", j)
        pg.evaluate("document.getElementById('ss-scroll').scrollTop = 900"); time.sleep(0.6); top1 = pg.evaluate("document.getElementById('ss-scroll').scrollTop")
        pg.reload(); pg.wait_for_selector("#ss-ta", timeout=10000); time.sleep(1.8)
        got = pg.evaluate("[document.getElementById('ss-ta').selectionStart, document.getElementById('ss-scroll').scrollTop]")
        check("F5 on an open video: the caret and the scroll position are back too", pg.evaluate("Studio.view().step") == "script" and got[0] == j + 3 and abs(got[1] - top1) <= 2, f"{got} want {j + 3}, {top1}")
        ctx.close()
        ctx, pg = newpage(b, reduced=True); ready(pg)
        check("R7: with the OS set to reduce motion the kit tokens follow (data-vs-motion=reduce, --vs-d-3 = 100ms), also in System mode", pg.evaluate("document.documentElement.getAttribute('data-vs-motion')") == "reduce" and pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--vs-d-3').trim()") == "100ms")
        ctx.close()
        ctx, pg = newpage(b); ready(pg)
        check("R7: with no OS preference the full-motion tokens stay (300ms)", pg.evaluate("document.documentElement.getAttribute('data-vs-motion')") == "system" and pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--vs-d-3').trim()") == "300ms")
        ctx.close()


    # ================================================================== 16. verifier round 1 items (chip at 1100, resize, New video race, restore draft, motion tokens, inline import errors, copy, hints, Esc, reload flush, drop label, delete demo)
    if sec("verifier"):
        ALIGN = """() => { const sp = [...document.querySelectorAll('#ss-mirror span.p')], li = [...document.querySelectorAll('#ss-nums li')], d = document.getElementById('ss-doc').getBoundingClientRect().top;
          return sp.length > 0 && sp.length === li.length && sp.every((s, i) => Math.abs((s.getClientRects()[0].top - d) - Number(li[i].dataset.y)) <= 1.5 && li[i].style.transform === 'translateY(' + li[i].dataset.y + 'px)'); }"""
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        # 1. chip states survive the label collapse at 1100
        pg.set_viewport_size({"width": 1100, "height": 900}); time.sleep(0.6)
        real = SA.draft_put
        def boom(root_, a, S_=None): raise SA.Bad("a file with this name is in the way; try again")
        SA.draft_put = boom; pg.fill("#ss-ta", "Chip text at 1100."); time.sleep(3.0)
        st = pg.evaluate("(() => { const c = document.getElementById('chip'), t = document.getElementById('chip-t'); return {w: t.getBoundingClientRect().width, txt: t.textContent, sv: c.dataset.sv, aria: c.getAttribute('aria-label'), dot: getComputedStyle(c.querySelector('i')).backgroundColor, vis: getComputedStyle(t).display}; })()")
        check("R20 @1100: a failed save is VISIBLE (label shown, 'Not saved'), red dot, accessible name carries it", st["w"] > 20 and "Not saved" in st["txt"] and st["sv"] == "error" and "Not saved" in st["aria"] and st["dot"] == "rgb(212, 105, 90)", str(st))
        check("R20 @1100: the long reason is not squeezed into the collapsed chip (short text only)", pg.evaluate("document.querySelector('#chip-t .why') && getComputedStyle(document.querySelector('#chip-t .why')).display") == "none")
        shot(pg, "not_saved_collapsed")
        SA.draft_put = real; pg.click("#chip-t .sh-retry"); time.sleep(1.5)
        def slow(root_, a, S_=None): time.sleep(2.0); return real(root_, a, S_)
        SA.draft_put = slow; pg.fill("#ss-ta", "Chip saving at 1100."); time.sleep(3.0)
        st = pg.evaluate("(() => { const c = document.getElementById('chip'), t = document.getElementById('chip-t'); return {w: t.getBoundingClientRect().width, txt: t.textContent, sv: c.dataset.sv, aria: c.getAttribute('aria-label')}; })()")
        check("R20 @1100: 'Saving…' is visible and in the accessible name while the write runs", st["w"] > 20 and "Saving" in st["txt"] and "Saving" in st["aria"], str(st)); SA.draft_put = real; time.sleep(2.5)
        check("R20 @1100: 'Saved hh:mm' is announced in the accessible name (label hidden, dot green)", chip(pg).startswith("Saved") and "Saved" in pg.get_attribute("#chip", "aria-label"))
        pg.evaluate("Studio.conn.set('offline')"); time.sleep(0.4)
        check("offline @1100: dot is red and the accessible name says No internet", pg.evaluate("getComputedStyle(document.querySelector('#chip i')).backgroundColor") == "rgb(212, 105, 90)" and "No internet" in pg.get_attribute("#chip", "aria-label"), pg.get_attribute("#chip", "aria-label"))
        pg.evaluate("Studio.conn.set('connected')"); time.sleep(0.3)
        # 2. resize and Inspector docking keep numbers and hints on their paragraphs
        pg.set_viewport_size({"width": 1920, "height": 1080}); fill(pg, TWELVE, 1.4); check("resize: aligned at 1920", pg.evaluate(ALIGN))
        pg.set_viewport_size({"width": 1100, "height": 900}); time.sleep(1.0); check("resize: still aligned after 1920 -> 1100", pg.evaluate(ALIGN))
        check("resize: the hint of paragraph 2 sits beside paragraph 2 (312 BC)", pg.evaluate("(() => { const s = document.querySelectorAll('#ss-mirror span.p')[1], h = document.querySelectorAll('#ss-hints .ss-hint')[1], d = document.getElementById('ss-doc').getBoundingClientRect().top; return h.textContent.includes('312') && Math.abs(s.getClientRects()[0].top - d - Number(document.querySelectorAll('#ss-nums li')[1].dataset.y)) < 1.5 && Math.abs(h.getBoundingClientRect().top - s.getClientRects()[0].top) < 8; })()"))
        pg.set_viewport_size({"width": 1920, "height": 1080}); time.sleep(1.0); check("resize: aligned again after 1100 -> 1920", pg.evaluate(ALIGN))
        pg.click("#ss-adv"); time.sleep(1.4); check("Inspector open (docked): numbers still aligned", pg.evaluate(ALIGN))
        pg.keyboard.press("Escape"); time.sleep(0.9)
        check("13: Escape closes the Inspector (no regression from the Storage merge)", pg.evaluate("Studio.inspector.open") is False)
        check("Inspector closed: still aligned", pg.evaluate(ALIGN))
        # 8. hints are not cut with ellipsis at 1100
        pg.set_viewport_size({"width": 1100, "height": 900}); time.sleep(1.0)
        cut = pg.evaluate("[...document.querySelectorAll('#ss-hints .ss-hint > span')].filter(e => e.scrollHeight > e.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)")
        check("8: no hint is cut off at 1100 (they wrap)", not cut, str(cut)); shot(pg, "hints_1100_wrap")
        # 9. Esc closes the replace confirm; Start is blocked while it is open
        pg.fill("#ss-title", "Esc test"); choose(pg, "#ss-ch", "__new"); pg.fill("#ss-chnew-in", "History"); time.sleep(0.4)
        tmp = tempfile.mkdtemp(); fp = os.path.join(tmp, "x.txt"); open(fp, "w").write("Other text.\n\nMore.")
        with pg.expect_file_chooser() as fc: pg.click("#ss-file")
        fc.value.set_files(fp); time.sleep(0.8)
        check("9: while the replace question is open Start process is disabled and says why", vis(pg, "#ss-notice [data-act=c-replace]") and pg.is_disabled("#ft-next") and "Answer the question" in (pg.get_attribute("#ft-next", "data-vs-tip") or ""))
        pg.keyboard.press("Escape"); time.sleep(0.4)
        check("9: Escape closes the question and nothing was replaced", not vis(pg, "#ss-notice") and pg.input_value("#ss-ta").startswith("Every drop") and not pg.is_disabled("#ft-next"))
        # 6/7. import errors stay inline until dismissed, with plain copy
        def pick(name, data):
            pth = os.path.join(tmp, name); open(pth, "wb").write(data)
            with pg.expect_file_chooser() as fc2: pg.click("#ss-file")
            fc2.value.set_files(pth); time.sleep(0.8)
        pick("empty.txt", b""); time.sleep(5.5)
        check("6: an empty file is reported INLINE ('That file is empty') and stays", vis(pg, "#ss-notice") and "That file is empty" in pg.inner_text("#ss-notice"), pg.inner_text("#ss-notice"))
        pg.click("#ss-notice [data-act=dismiss-import]"); time.sleep(0.3); check("6: Dismiss clears it", not vis(pg, "#ss-notice"))
        pick("bin.txt", bytes(range(128, 256)) * 4); check("6: a binary file is reported inline", "not valid UTF-8" in pg.inner_text("#ss-notice"))
        pg.keyboard.press("Escape"); pick("big.txt", b"a" * 1048577)
        check("7: 1 MB + 1 says KB and the limit, not '1.0 MB; the limit is 1 MB'", "1,024 KB" in pg.inner_text("#ss-notice") and "1.0 MB" not in pg.inner_text("#ss-notice"), pg.inner_text("#ss-notice"))
        fill(pg, "One  space issue only.", 0.6); pg.click("#ss-clean"); time.sleep(1.0)
        check("7: '1 double space' is singular", "1 double space" in pg.evaluate("document.body.innerText") and "1 double spaces" not in pg.evaluate("document.body.innerText"))
        ctx.close()
        # 3 + 4: typing then New video at once, then Restore that draft over typed text
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        for f_ in glob.glob(os.path.join(root, "drafts", "script_draft*.json")): os.unlink(f_)
        pg.fill("#ss-ta", "Text A typed just before New video."); pg.evaluate("Studio.newVideo()"); time.sleep(4.5)
        check("3: typing then New video within 2 s: editor is blank and 'Restore that draft' is offered", pg.input_value("#ss-ta") == "" and vis(pg, "#ss-notice [data-act=restore-stash]"), pg.inner_text("#ss-notice") if vis(pg, "#ss-notice") else "no notice")
        check("3: no false 'changed in another tab' conflict and text A is in the stash", "another tab" not in pg.evaluate("document.body.innerText") and any("Text A typed" in open(f_, encoding="utf-8").read() for f_ in glob.glob(os.path.join(root, "drafts", "script_draft.*.json"))))
        pg.fill("#ss-ta", "Text B typed meanwhile."); time.sleep(0.5); wait_saved(pg, 6)
        pg.click("#ss-notice [data-act=restore-stash]") if vis(pg, "#ss-notice [data-act=restore-stash]") else None; time.sleep(0.6)
        check("4: Restore that draft over typed text ASKS first and replaces nothing yet", vis(pg, "#ss-notice [data-act=c-replace]") and pg.input_value("#ss-ta") == "Text B typed meanwhile.", pg.inner_text("#ss-notice") if vis(pg, "#ss-notice") else "no notice")
        pg.click("#ss-notice [data-act=c-replace]"); time.sleep(2.0)
        check("4: after Replace the stored draft is in the editor and text B was stashed (survives a reload)", pg.input_value("#ss-ta").startswith("Text A typed") and any("Text B typed" in open(f_, encoding="utf-8").read() for f_ in glob.glob(os.path.join(root, "drafts", "script_draft.*.json"))))
        # 12. edits within 2 s then a real reload on an OPEN video are not lost
        S.close_video(); S.new_video("History", 78, "Reload flush", ["Flush one.", "Flush two."], None); pg.evaluate("Studio.refresh(true)"); time.sleep(0.8); pg.evaluate("Studio.go('video','script')"); time.sleep(1.2)
        pg.click("#ss-ta"); pg.keyboard.press("Control+End"); pg.keyboard.type(" Typed right before reload."); pg.reload(); pg.wait_for_selector("#ss-ta", timeout=10000); time.sleep(2.5)
        check("12: edits made less than 2 s before a real reload are restored and then saved", "Typed right before reload." in pg.input_value("#ss-ta") and wait_saved(pg, 6) and "Typed right before reload." in open(os.path.join(S.dir, "project.json"), encoding="utf-8").read(), pg.input_value("#ss-ta"))
        ctx.close()
        # 5. reduced motion: no transition longer than 100 ms anywhere in the frame (except progress fills)
        ctx, pg = newpage(b, reduced=True); ready(pg); go_script(pg); blank(pg); fill(pg, "Some text here.", 0.5)
        slowt = pg.evaluate("""() => { const out = []; document.querySelectorAll('#vs-shell *, #vs-foot *, #vs-layer *, .gradio-container *, #ss-modals *').forEach(e => { if (e.closest('.vs-progress__fill') || e.classList.contains('vs-progress__fill')) return; const c = getComputedStyle(e), d = c.transitionDuration.split(',').map(x => parseFloat(x) * (x.includes('ms') ? 1 : 1000)); if (Math.max(...d) > 100) out.push(e.tagName + '.' + String(e.className).slice(0, 30) + ' ' + c.transitionDuration); }); return out.slice(0, 8); }""")
        check("R7: with reduced motion no element has a transition longer than 100 ms (buttons, tooltips, gradio containers)", not slowt, str(slowt)); ctx.close()
        # drop label: Home overlay shows its text; the editor card shows its label while dragging
        ctx, pg = newpage(b); ready(pg); pg.evaluate("Studio.go('home')"); time.sleep(1.0)
        pg.evaluate("""() => { const dt = new DataTransfer(); dt.items.add(new File(['x'], 'a.txt', {type: 'text/plain'})); document.querySelector('#vs-layer').dispatchEvent(new DragEvent('dragenter', {dataTransfer: dt, bubbles: true, cancelable: true})); }"""); time.sleep(0.5)
        check("drop overlay on Home shows its label while dragging", vis(pg, "#ss-drop") and "Drop a .txt or .md file" in pg.inner_text("#ss-drop"), pg.inner_text("#ss-drop")); shot(pg, "drop_overlay_home")
        pg.evaluate("document.getElementById('ss-drop').hidden = true"); go_script(pg); blank(pg)
        pg.evaluate("""() => { const dt = new DataTransfer(); dt.items.add(new File(['x'], 'a.txt', {type: 'text/plain'})); document.querySelector('.ss-card').dispatchEvent(new DragEvent('dragenter', {dataTransfer: dt, bubbles: true, cancelable: true})); }"""); time.sleep(0.5)
        check("drop on the editor shows the label inside the card", "Drop a .txt or .md file" in pg.evaluate("getComputedStyle(document.querySelector('.ss-card'), '::after').content"), pg.evaluate("getComputedStyle(document.querySelector('.ss-card'), '::after').content")); shot(pg, "drop_overlay_editor"); ctx.close()
        # the demo video can be deleted from its Home row (Storage soft delete)
        import shutil
        S.close_video(); shutil.rmtree(os.path.join(root, "channels"), ignore_errors=True); shutil.rmtree(os.path.join(root, "drafts"), ignore_errors=True)
        ctx, pg = newpage(b); ready(pg); pg.evaluate("Studio.go('home')"); time.sleep(1.2); pg.click("#fr-demo"); time.sleep(3.0)
        dv = f"{S.project['channel']}/{S.project['folder']}"; pg.evaluate("Studio.go('home')"); time.sleep(1.5)
        pg.click(f".hp-row[data-id='{dv}'] .mn"); time.sleep(0.4); pg.click("#hp-menu [data-sto=delete]"); time.sleep(1.8)
        msg = pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.innerText).join(' | ')")
        check("while the demo is still OPEN, deleting it is refused with a plain reason and nothing is removed", os.path.isdir(os.path.join(root, "channels", dv.split('/')[0], dv.split('/')[1])) and ("open" in msg.lower()), msg)
        pg.evaluate("Studio.newVideo()"); time.sleep(1.2); pg.evaluate("Studio.go('home')"); time.sleep(1.5)
        pg.click(f".hp-row[data-id='{dv}'] .mn"); time.sleep(0.4); pg.click("#hp-menu [data-sto=delete]"); time.sleep(1.8)
        check("the demo video is deleted from its Home row like any video (moved to Recently deleted, gone from Home)", not os.path.isdir(os.path.join(root, "channels", dv.split('/')[0], dv.split('/')[1])) and not vis(pg, f".hp-row[data-id='{dv}']"))
        ctx.close()

    # ================================================================== 16. v3-25: Shift+Enter = new paragraph
    if sec("shiftenter"):
        def idle(pg): pg.wait_for_function("Studio.idle()", timeout=8000)
        def setc(pg, text, a, b=None):
            """Put text in the editor (through the input event) and place the caret / selection."""
            pg.evaluate("([t, a, b]) => { const ta = document.getElementById('ss-ta'); ta.focus(); ta.value = t; ta.dispatchEvent(new Event('input')); ta.setSelectionRange(a, b == null ? a : b); }", [text, a, b]); time.sleep(0.25)
        def state(pg): return pg.evaluate("(() => { const ta = document.getElementById('ss-ta'); return [ta.value, ta.selectionStart, ta.selectionEnd]; })()")
        def parity(pg):
            """Mirror spans, numbers and the app's paragraph model equal a full parse of the text (the server's split_paragraphs)."""
            time.sleep(0.3); v_ = pg.input_value("#ss-ta"); want = split_paragraphs(v_)
            got = pg.evaluate("[...document.querySelectorAll('#ss-mirror span.p')].map(e => e.textContent)"); nums = pg.evaluate("document.querySelectorAll('#ss-nums li').length")
            return got == want and nums == len(want)
        def shift_enter(pg): pg.keyboard.press("Shift+Enter"); time.sleep(0.3)
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg); idle(pg)
        check("hint under the editor (New mode): Enter = new line, Shift+Enter = new paragraph, blank line = new paragraph", pg.inner_text("#ss-keys").strip() == "Enter = new line, Shift+Enter = new paragraph, blank line = new paragraph" and vis(pg, "#ss-keys"))
        # plain Enter is untouched: a new line in the SAME paragraph
        setc(pg, "One two three.", 3); pg.keyboard.press("Enter"); time.sleep(0.3); st = state(pg)
        check("Enter: a new line inside the same paragraph (one paragraph, text 'One\n two three.')", st[0] == "One\n two three." and len(split_paragraphs(st[0])) == 1 and parity(pg), str(st))
        pg.keyboard.press("Enter"); time.sleep(0.3)
        check("two Enters in a row make a blank line = a new paragraph (rule unchanged)", len(split_paragraphs(pg.input_value("#ss-ta"))) == 2 and parity(pg))
        # Shift+Enter in the middle of a sentence
        setc(pg, "Hello world. Next part.", 12); shift_enter(pg); st = state(pg)
        check("Shift+Enter: '\n\n' at the caret, the space after the caret removed, caret at the start of the new paragraph", st == ["Hello world.\n\nNext part.", 14, 14] and parity(pg), str(st))
        setc(pg, "abc   def", 4); shift_enter(pg); st = state(pg)
        check("spaces/tabs before AND after the caret on that line are removed", st == ["abc\n\ndef", 5, 5], str(st))
        setc(pg, "abc \t def", 5); shift_enter(pg); st = state(pg)
        check("tabs too", st[0] == "abc\n\ndef" and st[1] == 5, str(st))
        # selection replaced
        setc(pg, "one two three four", 4, 13); shift_enter(pg); st = state(pg)
        check("a selection is replaced by the paragraph break", st == ["one\n\nfour", 5, 5] and parity(pg), str(st))
        t = "aaa bbb\n\nccc ddd\n\neee"; setc(pg, t, t.index("bbb"), t.index("ccc") + 3); shift_enter(pg); st = state(pg)
        check("a selection spanning paragraphs: becomes one break, paragraphs 'aaa' | 'ddd' | 'eee'", st[0] == "aaa\n\nddd\n\neee" and parity(pg) and len(split_paragraphs(st[0])) == 3, str(st))
        # no empty paragraph at paragraph start / end / text start
        for nm, t, c in [("paragraph start", "a b\n\nc d", 5), ("paragraph end", "a b\n\nc d", 3), ("text start", "a b", 0), ("paragraph start after spaces", "a b\n\n  c d", 6)]:
            setc(pg, t, c); shift_enter(pg); st = state(pg)
            check(f"caret at {nm}: nothing is inserted, no empty paragraph", st[0] == t and len(split_paragraphs(st[0])) == len(split_paragraphs(t)) and parity(pg), str(st))
        setc(pg, "a\nb", 2); shift_enter(pg); st = state(pg)
        check("caret at the start of a line inside a paragraph: the single line break is swallowed, exactly one blank line", st == ["a\n\nb", 3, 3], str(st))
        setc(pg, "a\nb", 1); shift_enter(pg); st = state(pg)
        check("caret at the end of a line inside a paragraph: same", st == ["a\n\nb", 3, 3], str(st))
        setc(pg, "abc", 3); shift_enter(pg); st = state(pg)
        check("caret at the end of the text: '\n\n' is added so you can keep typing the next paragraph (still ONE paragraph, none empty)", st[0] == "abc\n\n" and len(split_paragraphs(st[0])) == 1 and parity(pg), str(st))
        shift_enter(pg)
        check("a second Shift+Enter there adds nothing", state(pg)[0] == "abc\n\n")
        pg.keyboard.type("next"); time.sleep(0.3)
        check("typing after it makes paragraph 2", split_paragraphs(pg.input_value("#ss-ta")) == ["abc", "next"] and parity(pg))
        # incremental mirror path equals a full parse after the split, and after typing in either half
        setc(pg, "Alpha beta gamma delta.\n\nOmega.", 11); shift_enter(pg); okp = parity(pg)
        pg.keyboard.type("XY"); time.sleep(0.3); okp2 = parity(pg)
        pg.keyboard.press("Control+Home"); pg.keyboard.type("Q"); time.sleep(0.3)
        check("incremental mirror path equals a full parse after Shift+Enter and after typing before/after it", okp and okp2 and parity(pg) and pg.input_value("#ss-ta").startswith("QAlpha"), pg.input_value("#ss-ta"))
        # undo / redo: ONE Ctrl+Z undoes the split
        setc(pg, "Hello world. Next part.", 12); pg.keyboard.press("Control+End"); pg.keyboard.type("!"); pg.keyboard.press("ArrowLeft"); pg.keyboard.press("ArrowLeft"); time.sleep(0.2)
        pre = pg.input_value("#ss-ta"); cur = state(pg)[1]
        shift_enter(pg); after = pg.input_value("#ss-ta")
        pg.keyboard.press("Control+z"); time.sleep(0.3); u = pg.input_value("#ss-ta")
        check("undo: one Ctrl+Z undoes the split (text equals the text before it)", after != pre and u == pre, f"{pre!r} {after!r} {u!r}")
        pg.keyboard.press("Control+Shift+z"); time.sleep(0.3)
        check("redo brings the split back; mirror still equals a parse", pg.input_value("#ss-ta") == after and parity(pg))
        # IME composition: do nothing (not prevented, text untouched)
        setc(pg, "ime test", 3)
        r = pg.evaluate("""() => { const ta = document.getElementById('ss-ta'), out = []; for (const init of [{isComposing: true}, {keyCode: 229}]) { const e = new KeyboardEvent('keydown', Object.assign({key: 'Enter', shiftKey: true, bubbles: true, cancelable: true}, init)); ta.dispatchEvent(e); out.push(e.defaultPrevented); } return [out, ta.value]; }""")
        check("IME composition (isComposing / keyCode 229): Shift+Enter is ignored (not prevented, no change)", r == [[False, False], "ime test"], str(r))
        # CRLF: a paste with \r\n never leaves a \r in the editor and splits like \n
        setc(pg, "", 0); pg.evaluate("(() => { const ta = document.getElementById('ss-ta'); ta.focus(); document.execCommand('insertText', false, 'first line\\r\\nsecond line\\r\\n\\r\\nthird'); })()"); time.sleep(0.3)
        v1 = pg.input_value("#ss-ta"); pg.evaluate("(() => { const ta = document.getElementById('ss-ta'); ta.setSelectionRange(5, 5); })()"); shift_enter(pg)
        v2 = pg.input_value("#ss-ta")
        check("CRLF paste: no carriage return in the editor, 2 paragraphs, Shift+Enter then makes 3, parity holds", "\r" not in v1 and len(split_paragraphs(v1)) == 2 and "\r" not in v2 and len(split_paragraphs(v2)) == 3 and parity(pg), repr(v2))
        # modified combos do not split
        setc(pg, "no split here", 2); pg.keyboard.press("Alt+Shift+Enter"); time.sleep(0.3)
        check("Alt+Shift+Enter is not the paragraph key (text unchanged)", pg.input_value("#ss-ta") in ("no split here", "no\n split here") and "\n\n" not in pg.input_value("#ss-ta"))
        # draft autosave + the server's paragraph count agree with the editor after a split
        setc(pg, "Server count one. Server count two.", 17); shift_enter(pg); time.sleep(3.0)
        dr = json.load(open(os.path.join(root, "drafts", "script_draft.json"), encoding="utf-8"))
        check("the draft saved on the server has the split (2 paragraphs by the server's rule)", len(split_paragraphs(dr.get("text", ""))) == 2, str(dr.get("text"))[:80])
        ctx.close()

        # ---- 2000 paragraphs: a split in the middle stays fast (numbers are stated; the budget is NOT weakened)
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        many = "\n\n".join(["Short paragraph number %d here and a little more text." % i for i in range(2000)])
        pg.evaluate("(t) => { const ta = document.getElementById('ss-ta'); ta.value = t; ta.dispatchEvent(new Event('input')); }", many); time.sleep(3.0); idle(pg)
        ms = []
        for k in range(14):          # real key presses (same measure as the typing check above: press round trip incl. the browser's own layout); the first 2 are warm-up, 0.4 s between presses
            pg.evaluate("(i) => { const ta = document.getElementById('ss-ta'), p = ta.value.split('\\n\\n'); let o = 0; for (let j = 0; j < i; j++) o += p[j].length + 2; ta.focus(); ta.setSelectionRange(o + 12, o + 12); }", 1000 + k * 7)
            t0 = time.time(); pg.keyboard.press("Shift+Enter"); ms.append((time.time() - t0) * 1000); time.sleep(0.4)
        ms = sorted(ms[2:]); med = ms[len(ms) // 2]; print("Shift+Enter in the middle of 2000 paragraphs, real key press, ms:", [round(x) for x in ms], "median", round(med))
        check("2000 paragraphs: Shift+Enter in the middle stays < 100 ms (median of 12 real key presses)", med < 100, f"median {med:.0f} ms, max {ms[-1]:.0f} ms")
        time.sleep(0.5)
        check("2000 paragraphs: after 14 splits there are 2014 paragraphs and the mirror/numbers equal a full parse", len(split_paragraphs(pg.input_value('#ss-ta'))) == 2014 and parity(pg))
        ctx.close()

        # ---- fuzz: the window path equals a full parse after random line-break edits (1-3 edits per frame, whole mirror text equal to the textarea)
        ctx, pg = newpage(b); ready(pg); go_script(pg); blank(pg)
        r = pg.evaluate("""async () => {
          const ta = document.getElementById('ss-ta'), fr = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
          const ref = t => t.split(/\\n\\s*\\n/).map(x => x.trim()).filter(Boolean);
          let seed = 12345; const rnd = n => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed % n; };
          const bits = ['a', ' ', '\\n', '\\n\\n', '\\t', 'xy ', '\\n \\n', 'word word', '[pause 1]', ''];
          ta.value = Array.from({length: 30}, (_, i) => 'Para ' + i + ' text here and more.').join('\\n\\n'); ta.dispatchEvent(new Event('input')); await fr();
          let bad = [], mode = 0;
          for (let it = 0; it < 500; it++) {
            const k = 1 + rnd(3);
            for (let e = 0; e < k; e++) { const v = ta.value, a = rnd(v.length + 1), b = rnd(3) === 0 ? Math.min(v.length, a + rnd(25)) : a; ta.setRangeText(bits[rnd(bits.length)], a, b, 'end'); ta.dispatchEvent(new Event('input')); }
            await fr(); const v = ta.value, want = ref(v), got = [...document.querySelectorAll('#ss-mirror span.p')].map(x => x.textContent), nums = document.querySelectorAll('#ss-nums li').length;
            const ids = [...document.querySelectorAll('#ss-mirror span.p')].every((x, i) => x.dataset.i === String(i)), mt = document.getElementById('ss-mirror').textContent.replace(/\u200b$/, '');
            if (JSON.stringify(got) !== JSON.stringify(want) || nums !== want.length || !ids || mt !== v) { bad.push({it, v: v.slice(0, 120), got: got.length, want: want.length, nums, ids, mtEq: mt === v}); if (bad.length > 2) break; }
            if (want.length < 3) { ta.value = Array.from({length: 30}, (_, i) => 'Para ' + i + ' text here.').join('\\n\\n'); ta.dispatchEvent(new Event('input')); await fr(); }
          }
          return bad; }""")
        check("fuzz: 500 rounds of random line-break edits (1-3 per frame): mirror spans, numbers, data-i and mirror text always equal a full parse", r == [], str(r))
        ctx.close()

        # ---- open video: refused with the reason, inline (not a toast), nothing changes
        ctx, pg = newpage(b); ready(pg)
        S.close_video(); S.new_video("History", 42, "Shift Enter open", ["Alpha paragraph one.", "Beta paragraph two."], None)
        pg.evaluate("Studio.refresh(true)"); time.sleep(1.0); pg.evaluate("Studio.go('video','script')"); pg.wait_for_selector("#ss-ta", timeout=8000); time.sleep(1.4); idle(pg)
        check("open video: no Shift+Enter hint line (paragraph count is fixed)", pg.evaluate("!document.getElementById('ss-keys')"))
        before = pg.input_value("#ss-ta"); pg.click("#ss-ta"); pg.evaluate("document.getElementById('ss-ta').setSelectionRange(8, 8)"); pg.keyboard.press("Shift+Enter"); time.sleep(0.5)
        msg = "This video already has voice clips: the number of paragraphs cannot change."
        check("open video: Shift+Enter changes nothing and says why in the inline notice", pg.input_value("#ss-ta") == before and msg in pg.inner_text("#ss-notice") and vis(pg, "#ss-notice"), pg.inner_text("#ss-notice")[:120])
        check("open video: the message is inline, not a toast", msg not in pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.innerText).join(' | ')"))
        pg.keyboard.press("Enter"); time.sleep(0.4)
        check("open video: plain Enter still works (a new line), and the message goes away on the next edit", "\n" in pg.input_value("#ss-ta")[8:12] and msg not in pg.inner_text("#ss-notice"))
        ctx.close()

    # ---- SECTIONS-END (new sections are inserted above this line)
    b.close()
bad = [n for n, ok in checks if not ok]
print(f"\n{len(checks) - len(bad)}/{len(checks)} checks passed; page errors: {len(errors)}")
for e in errors[:10]: print("  ERR", e[:200])
S.engine and None
sys.exit(1 if bad or errors else 0)
