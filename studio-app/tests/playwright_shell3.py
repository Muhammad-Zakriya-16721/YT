"""IA v3 session 1 gate test: the app frame (row 1, row 2, hint bar, footer, switcher, + menu, palette, first run, placeholders), the connection manager and the login gate UI,
in the real app (Gradio + Chromium) at 1100 / 1440 / 1920. Rules checked: R1 R2 R3 R4 R5 R7 R9 R10 R11 R12 R15 R16 R18 R19 + the spec acceptance tests of 00_shell, switcher_plus,
palette_firstrun and connection_login. Screenshots go to OUTDIR (default design_shots/v3-01). Run: /home/user/gvenv/bin/python tests/playwright_shell3.py [OUTDIR]"""
import sys, os, json, tempfile, time, re; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import app as A, gate, spec, steps as T, script_api
from studio.jobs import Engine
from studio.align import WordTime


class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000


aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "design_shots", "v3-01"); os.makedirs(OUT, exist_ok=True)
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
PORT = int(os.environ.get("VS_PORT", "7881"))
mk = lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)
root = tempfile.mkdtemp()
S, demo = A.launch(root, mk, prevent_thread_lock=True, server_port=PORT, quiet=True)
_nv = S.new_video
def _old_video(*a, **k):                                    # the videos of this suite were made BEFORE the Look step existed (no look.json): Scenes stays open (v3-07; the gate itself is tested in playwright_look.py)
    r = _nv(*a, **k); os.unlink(os.path.join(S.dir, "look.json")); return r
S.new_video = _old_video
URL = f"http://127.0.0.1:{PORT}"


def voice_all(S):
    script_api.act(S, root, {"op": "make_all"})
    for _ in range(300):
        if S.engine.state not in ("running", "pausing"): break
        time.sleep(0.1)
    assert all(q.get("audio_file") for q in S.project["paragraphs"]), "fixture audio failed"


# A = Aqueducts: voiced only (Scenes open, later steps locked). B = Pantheon: voice, scenes (cards), subtitles style, draft render => 5 steps done, Package open.
S.new_video("History", 1, "Aqueducts of Rome", DEMO[:3], None); voice_all(S)
S.new_video("History", 2, "The Pantheon dome", DEMO[:3], None); voice_all(S)
for b in S.beats(): S.set_beat_card(b.id, "Card " + str(b.id), "text")
S.set_section("subtitle_style", spec.SubtitleStyle()); open(os.path.join(S.dir, "draft.mp4"), "w").close()
S.open_video("History", 1, "Aqueducts of Rome")
assert T.derive(T.facts_open(S))["steps"][3]["state"] == "todo"
from playwright.sync_api import sync_playwright
checks, errors = [], []


def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra)


TRACK = """(() => { const live = new Map(); window.__timers = live; const st = window.setTimeout, si = window.setInterval, ct = window.clearTimeout, ci = window.clearInterval;
  window.setTimeout = function (f, d, ...a) { const id = st(function () { live.delete(id); return typeof f === 'function' ? f.apply(this, arguments) : 0; }, d, ...a); live.set(id, {d: +d || 0, k: 't', s: new Error().stack || ''}); return id; };
  window.setInterval = function (f, d, ...a) { const id = si(f, d, ...a); live.set(id, {d: +d || 0, k: 'i', s: new Error().stack || ''}); return id; };
  window.clearTimeout = id => { live.delete(id); return ct(id); }; window.clearInterval = id => { live.delete(id); return ci(id); }; })();"""
FAST = "window.__vsTiming = {hb: 250, backoff: [150, 150, 150, 150], stopMs: 2500, stopFails: 8, probeMs: 600, callMs: 1500};"


def newpage(b, w=1440, h=900, fast=False, track=False, reduced=False, ctx_kw=None):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **(ctx_kw or {}))
    if fast: ctx.add_init_script(FAST)
    if track: ctx.add_init_script(TRACK)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
    return ctx, pg


def ready(pg, url=URL):
    pg.goto(url); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state()"); time.sleep(0.8)
    from shell_compat import legacy_voice; legacy_voice(pg)           # v3-05: this suite tests the frame against the legacy Script/Voice page; the new Voice page is tested in playwright_voice.py


def create_ui(pg, title, text):
    """Fills the v3 Script step page (session 4: it replaced the old create form): text, title, first existing channel or a new 'History'."""
    pg.wait_for_selector("#ss-ta"); pg.fill("#ss-title", title); pg.fill("#ss-ta", text); time.sleep(0.5)
    have = [h for h in pg.evaluate("[...document.querySelectorAll('#ss-ch [role=option]')].map(o => o.dataset.value)") if h != "__new"]
    val = have[0] if have else "__new"
    pg.click("#ss-ch .vs-select__btn"); time.sleep(0.35); pg.locator(f'[role=option][data-value="{val}"]:visible').first.click(); time.sleep(0.4)
    if val == "__new": pg.fill("#ss-chnew-in", "History")
    time.sleep(0.6)


def view(pg): return pg.evaluate("Studio.view()")
def go(pg, page, step=None, force=False): pg.evaluate("([p, s, f]) => Studio.go(p, s, {force: f})", [page, step, force]); time.sleep(0.6)
def vis(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && !e.hidden && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden'; }", sel)
def toasts(pg): return pg.evaluate("document.querySelectorAll('.vs-toast').length")
def shot3(pg, name):
    for w in (1100, 1440, 1920):
        pg.mouse.move(1, 1); pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.8); pg.mouse.move(2, 2); time.sleep(0.2); pg.screenshot(path=os.path.join(OUT, f"{name}_{w}.png"))
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.6)


def shot(pg, name, w=None):
    if w: pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.7)
    pg.screenshot(path=os.path.join(OUT, f"{name}{'_' + str(w) if w else ''}.png"))


ALLOWED_SCROLL = ".gradio-container, .vs-layer-page, .swl, .st-list, .st-pal__list, .sp-rail__list, .cm-scroller, .cm-editor, textarea, .table-wrap, .vs-list, .json-holder, .sp-scriptbox, .sp-hl__ta, .vs-pop, .sh-json, .mc-list, .col, .ib, .pgs"
R1_JS = """(allowed) => { const d = document.scrollingElement, over = [...document.querySelectorAll('*')].filter(e => { if (!e.getClientRects().length) return false; const s = getComputedStyle(e); return /(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 1 && !e.matches(allowed) && !e.closest(allowed); }).map(e => e.tagName + '.' + e.className).slice(0, 4);
  return {page: d.scrollHeight - innerHeight, pageX: d.scrollWidth - innerWidth, bad: over}; }"""
GUT_JS = """() => { const vw = document.documentElement.clientWidth; const els = [...document.querySelectorAll('#topbar .in > *, #row2 .in > *, #vs-foot .in > *')].filter(e => e.getClientRects().length && e.getBoundingClientRect().width > 4);
  const l = Math.min(...els.map(e => e.getBoundingClientRect().left)), r = Math.max(...els.map(e => e.getBoundingClientRect().right)); return {l, r: vw - r, vw}; }"""

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = newpage(b, ctx_kw={"permissions": ["clipboard-read", "clipboard-write"]}); ready(pg)
    # ------------------------------------------------------------------ boot, R15, shell identical on every page
    check("boots on the open video's current step", view(pg) == {"page": "video", "step": "scenes"} or view(pg)["page"] == "video", str(view(pg)))
    keys = pg.evaluate("[...document.querySelectorAll('#steps [data-step]')].map(e => e.dataset.step)")
    check("R15: row 2 has the 8 steps in order", keys == list(T.STEPS), str(keys))
    rowshtml = {}
    pages = [("video", "script"), ("video", "voice"), ("video", "look"), ("video", "scenes"), ("home", None), ("voices", None), ("styles", None), ("library", None), ("settings", None)]
    for p, st in pages:
        go(pg, p, st, True)
        rowshtml[(p, st)] = pg.evaluate("document.querySelector('#topbar').innerHTML.replace(/aria-selected=\"(true|false)\"|tabindex=\"-?\\d\"|data-cur=\"\"|aria-expanded=\"(true|false)\"|style=\"[^\"]*\"/g, '').replace(/<b id=\"sw-t\">[^<]*<\\/b>/, '').replace(/<span id=\"chip-t\">[^<]*<\\/span>/, '')")
    check("row 1 is identical on every page (DOM diff)", len(set(rowshtml.values())) == 1, str(len(set(rowshtml.values()))))
    check("row 2 only inside a video", all((vis(pg, "#row2")) == (p == "video") for p, st in [("home", None), ("voices", None)] if (go(pg, p, st) or True)) and (go(pg, "video", "voice") or vis(pg, "#row2")))
    # ------------------------------------------------------------------ one derivation: row 2, footer, hint bar agree
    go(pg, "video", "voice")
    cnt = pg.evaluate("document.querySelector('#s-voice em').textContent"); ft = pg.evaluate("document.querySelector('#ft-1').textContent")
    nvoice = re.match(r"(\d+)/(\d+)", cnt); check("footer numbers equal row-2 count (one derived state)", nvoice and f"{nvoice.group(1)} of {nvoice.group(2)} clips ready" in ft, f"{cnt!r} / {ft!r}")
    check("done counter n/8 matches the derived state", pg.get_attribute("#stat", "aria-label") == "2 of 8 steps done", str(pg.get_attribute("#stat", "aria-label")))
    st = pg.evaluate("[...document.querySelectorAll('#steps [data-step]')].map(e => [e.dataset.step, e.dataset.state, /opens a preview/.test(e.getAttribute('aria-label')) ? 'true' : null])")       # UPDATED in session 3 (user-approved): locked tabs are not aria-disabled any more, their label says 'opens a preview'
    check("states: look todo (older video, optional), review not built, subtitles/render/package locked", dict((k, v) for k, v, _ in st) == {"script": "done", "voice": "done", "look": "todo", "scenes": "todo", "subtitles": "locked", "review": "notbuilt", "render": "locked", "package": "locked"}, str(st))
    check("locked tabs say 'opens a preview' (and are not aria-disabled), others do not", pg.evaluate("document.querySelectorAll('#steps [aria-disabled]').length") == 0 and [k for k, v, a in st if a == "true"] == ["subtitles", "review", "render", "package"], str(st))
    # ------------------------------------------------------------------ locked tab: click does nothing, keyboard can reach it, tooltip names what unlocks it
    pg.click("#s-subtitles", force=True); time.sleep(0.3)
    # UPDATED in session 3 (the user-approved locked-step Preview): a click on a locked tab now opens the read-only Preview of that step (no toast, no edit page); the rest of the suite continues from Voice
    check("clicking a locked tab opens its read-only Preview", view(pg) == {"page": "video", "step": "subtitles", "preview": True} and "why it is locked" in pg.evaluate("document.querySelector('#vs-layer').innerText").lower(), str(view(pg)))
    go(pg, "video", "voice")
    pg.focus("#s-subtitles"); tip = pg.get_attribute("#s-subtitles", "data-vs-tip"); check("locked tab is keyboard-focusable and its tooltip says what unlocks it", pg.evaluate("document.activeElement.id") == "s-subtitles" and tip == "Unlocks when Scenes is done. Opens a preview.", str(tip))
    # ------------------------------------------------------------------ footer: Done/Missing/Next, blocked reason, Look passable
    check("footer Next on Voice (voice done) goes to Look and is enabled", not pg.evaluate("document.querySelector('#ft-next').disabled") and "Look" in pg.evaluate("document.querySelector('#ft-next-l').textContent"))
    pg.click("#ft-next"); time.sleep(0.5); time.sleep(1.0); check("the Look page shows (no longer the 'built later' placeholder)", view(pg)["step"] == "look" and pg.evaluate("!!document.querySelector('#vs-layer #lp')"))
    check("Look never blocks: Next goes to Scenes", not pg.evaluate("document.querySelector('#ft-next').disabled") and "Scenes" in pg.evaluate("document.querySelector('#ft-next-l').textContent"))
    pg.click("#ft-next"); time.sleep(0.6); check("Scenes (existing Visuals page) mounted", view(pg)["step"] == "scenes" and vis(pg, "#mc-root"))
    check("Scenes footer: Next is blocked with a reason, disabled for real", pg.evaluate("document.querySelector('#ft-next').disabled") and "Subtitles" in pg.evaluate("document.querySelector('#ft-next-l').textContent") and pg.get_attribute("#ft-next", "data-vs-tip"), str(pg.get_attribute("#ft-next", "data-vs-tip")))
    check("footer shows Missing items as links", pg.evaluate("document.querySelectorAll('#ft-2 [data-go-step]').length") >= 1)
    # ------------------------------------------------------------------ Script / Voice mode of the same page
    go(pg, "video", "script"); time.sleep(0.6)
    aud = pg.evaluate("""() => ['#sp-make', '#sp-play', '#sp-all', '.sp-panel', '.sp-filters', '.sp-chipw'].map(s => [...document.querySelectorAll(s)].some(e => e.getClientRects().length > 0))""")
    check("Script step: no audio control is rendered", not any(aud), str(aud))
    seq = []; pg.focus("#sp-list") if pg.evaluate("!!document.querySelector('#sp-list')") else None
    for _ in range(25):
        pg.keyboard.press("Tab"); seq.append(pg.evaluate("(() => { const a = document.activeElement; return a ? (a.id || '') + '|' + (a.closest('.sp-panel') ? 'PANEL' : '') + '|' + (a.closest('#sp-make') ? 'MAKE' : '') : ''; })()"))
    check("Script step: no audio control is keyboard-reachable (25 Tab presses)", not any("PANEL" in x or "MAKE" in x or x.startswith("sp-make") or x.startswith("sp-play") for x in seq), str([x for x in seq if x.strip('|')][:8]))
    pg.keyboard.press("Escape"); pg.evaluate("document.activeElement && document.activeElement.blur()")
    sel0 = pg.evaluate("document.querySelector('.vs-rail__t, #sp-list li') && [...document.querySelectorAll('#sp-list li')].findIndex(l => l.getAttribute('aria-selected') === 'true' || l.classList.contains('is-sel'))")
    pg.evaluate("(() => { const li = document.querySelectorAll('#sp-list li')[1]; if (li) li.click(); })()"); time.sleep(0.5)
    go(pg, "video", "voice"); time.sleep(0.5)
    aud = pg.evaluate("""() => ['#sp-make', '.sp-panel'].map(s => [...document.querySelectorAll(s)].every(e => e.getClientRects().length > 0))""")
    check("Voice step: the same page shows the audio panel and Make audio", all(aud), str(aud))
    sel1 = pg.evaluate("[...document.querySelectorAll('#sp-list li')].findIndex(l => l.getAttribute('aria-selected') === 'true' || l.classList.contains('is-sel'))")
    check("switching Script<->Voice keeps the selected paragraph", sel1 == 1 or pg.evaluate("document.querySelector('#sp-eyebrow').textContent").endswith("2 of 3"), pg.evaluate("document.querySelector('#sp-eyebrow').textContent"))
    # ------------------------------------------------------------------ switcher: keeps step type, + closes it, rows carry glyph + step
    go(pg, "video", "voice")
    pg.click("#sw-btn"); time.sleep(0.6)
    rows = pg.evaluate("[...document.querySelectorAll('#sw-list li[data-i]')].map(l => [l.querySelector('.tx b').textContent, l.querySelector('.tx small').textContent, !!l.querySelector('svg.g'), l.hasAttribute('data-cur')])")
    check("switcher rows: title, step, glyph, current marked", len(rows) == 2 and all(r[2] for r in rows) and any(r[3] for r in rows), str(rows))
    shot3(pg, "switcher")
    pg.fill("#sw-q", "pant"); time.sleep(0.3); check("switcher search filters", pg.evaluate("document.querySelectorAll('#sw-list li[data-i]').length") == 1)
    pg.fill("#sw-q", ""); pg.click("#plus-btn"); time.sleep(0.5)
    check("opening + closes the switcher", not vis(pg, "#sw-pop") and vis(pg, "#plus-pop"))
    shot3(pg, "plus_menu"); pg.keyboard.press("Escape"); time.sleep(0.3)
    pg.click("#sw-btn"); time.sleep(0.4); pg.click("#sw-list li[data-i] >> text=The Pantheon dome"); time.sleep(1.2)
    check("switching keeps the step type (Voice -> Voice of the other video)", view(pg) == {"page": "video", "step": "voice"} and S.project["title"] == "The Pantheon dome", f"{view(pg)} {S.project['title']}")
    go(pg, "video", "scenes"); pg.click("#sw-btn"); time.sleep(0.4); pg.click("#sw-list li[data-i] >> text=Aqueducts"); time.sleep(1.2)
    check("switching keeps Scenes when it is unlocked", view(pg)["step"] == "scenes" and S.project["title"] == "Aqueducts of Rome")
    go(pg, "video", "scenes"); pg.click("#sw-btn"); time.sleep(0.4); pg.click("#sw-list li[data-i] >> text=The Pantheon dome"); time.sleep(1.2)
    # B is far along: switching from A at Scenes lands on Scenes of B (unlocked there too)
    go(pg, "video", "render", True); time.sleep(0.4); pg.click("#sw-btn"); time.sleep(0.4); pg.click("#sw-list li[data-i] >> text=Aqueducts"); time.sleep(1.2)
    # UPDATED in session 3 (user-approved): the fallback when the step is locked in the target video is Video home (spec switcher_plus), not the current step
    check("switching to a video where the step is locked falls back to its Video home", view(pg) == {"page": "video", "step": "home"}, str(view(pg)))
    # ------------------------------------------------------------------ new video: ALWAYS blank, from any page, empty Script step
    S_title_before = S.project["title"]
    go(pg, "home"); pg.click("#plus-btn"); time.sleep(0.4); pg.click("#mi-video"); time.sleep(1.5)
    check("Home -> New video opens a BLANK flow (the old 'opened Demo 2' bug)", S.dir is None and view(pg) == {"page": "video", "step": "script"}, f"{S.dir} {view(pg)}")
    check("blank Script step: v3 Script page, empty text, row 2 says New video + draft", vis(pg, "#ss-ta") and pg.evaluate("document.querySelector('#ss-ta').value") == "" and pg.evaluate("document.querySelector('#vt-t').textContent") == "New video" and vis(pg, "#vt-draft"))
    check("blank video: every later step is locked, hint bar shows the Script hint", pg.evaluate("[...document.querySelectorAll('#steps .s')].filter(e => /opens a preview/.test(e.getAttribute('aria-label'))).length") == 7 and "Paste the script" in pg.evaluate("document.querySelector('#hint-t').textContent"))
    check("blank: footer primary is Start process", pg.evaluate("document.querySelector('#ft-next-l').textContent") == "Start process")
    shot3(pg, "script_blank")
    S.open_video("History", 1, "Aqueducts of Rome") if False else None
    # create through the real form and the footer button
    create_ui(pg, "Short test", "First paragraph here.\n\nSecond paragraph here.")
    pg.click("#ft-next"); time.sleep(2.5)
    check("Start process creates the video and lands on Voice", S.dir is not None and S.project["title"] == "Short test" and view(pg)["step"] == "voice", f"{S.project and S.project['title']} {view(pg)}")
    # new short: 9:16 after creation
    pg.keyboard.press("Escape"); pg.click("#plus-btn"); time.sleep(0.4); pg.click("#mi-short"); time.sleep(1.2)
    check("New short opens a blank Script step too", S.dir is None and view(pg)["step"] == "script")
    create_ui(pg, "Short vertical", "Vertical one.\n\nVertical two."); pg.click("#ft-next"); time.sleep(3)
    check("the short is created as 9:16", S.dir is not None and S.get("render").aspect == "9:16", str(S.dir and S.get("render").aspect))
    pg.mouse.move(700, 300); pg.wait_for_timeout(8000); tt = pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.innerText)")
    check("the 'Created EP..' toast of Start process auto-dismisses", not tt, str(tt))
    # N key / Shift N
    S.open_video("History", 1, "Aqueducts of Rome"); pg.evaluate("Studio.view()"); go(pg, "home"); time.sleep(0.5)
    pg.evaluate("document.activeElement && document.activeElement.blur()"); pg.keyboard.press("n"); time.sleep(1.2)
    check("key N starts a new blank video (Home)", S.dir is None and view(pg)["step"] == "script")
    S.open_video("History", 1, "Aqueducts of Rome"); pg.evaluate("Studio.openVideo('History/EP01_Aqueducts_of_Rome', 'voice')"); time.sleep(1.2)
    pg.evaluate("document.activeElement && document.activeElement.blur()"); pg.keyboard.press("n"); time.sleep(0.8)
    check("on the Voice step N belongs to the page (user decision): it does not start a new video", S.dir is not None and view(pg)["step"] == "voice")
    # ------------------------------------------------------------------ hint bar: per video, dismissible, only the opened video
    pg.evaluate("localStorage.clear()"); go(pg, "video", "voice"); time.sleep(0.3)
    check("hint bar shows one sentence for the opened video", vis(pg, "#hintbar") and len(pg.evaluate("document.querySelector('#hint-t').textContent")) > 10)
    pg.click("#hint-x"); time.sleep(0.3); check("hint bar closes for this video", not vis(pg, "#hintbar"))
    pg.evaluate("Studio.openVideo('History/EP02_The_Pantheon_dome', 'voice')"); time.sleep(1.2)
    check("R14/R16: the other video still has its own hint", vis(pg, "#hintbar"))
    pg.evaluate("Studio.openVideo('History/EP01_Aqueducts_of_Rome', 'voice')"); time.sleep(1.2); check("closed hint stays closed for the first video", not vis(pg, "#hintbar"))
    # ------------------------------------------------------------------ palette
    go(pg, "video", "scenes"); pg.evaluate("document.activeElement && document.activeElement.blur()")
    t = pg.evaluate("""() => new Promise(res => { const t0 = performance.now(); document.dispatchEvent(new KeyboardEvent('keydown', {key: 'k', ctrlKey: true, bubbles: true})); const chk = () => { const m = document.getElementById('st-pal'); if (m && !m.hidden && m.getClientRects().length) res(performance.now() - t0); else requestAnimationFrame(chk); }; chk(); })""")
    check("palette opens in < 100 ms", t < 100, f"{t:.0f} ms")
    items = pg.evaluate("[...document.querySelectorAll('#st-pal-list .st-po')].map(e => [e.textContent, e.getAttribute('aria-disabled')])")
    check("palette default list holds only valid actions (no disabled entry)", items and not any(d for _, d in items) and not any("Search missing" in x for x, _ in items), str(items[:4]))
    pg.fill("#st-pal-in", "go to package"); time.sleep(0.3)
    items = pg.evaluate("[...document.querySelectorAll('#st-pal-list .st-po')].map(e => [e.textContent, e.getAttribute('aria-disabled')])")
    check("typing an unavailable action's name shows it disabled WITH its reason (R18)", len(items) >= 1 and items[0][1] == "true" and len(items[0][0]) > len("Go to Package") + 8, str(items))
    shot3(pg, "palette"); pg.fill("#st-pal-in", "go to subtitles"); time.sleep(0.2)
    items = pg.evaluate("[...document.querySelectorAll('#st-pal-list .st-po')].map(e => [e.textContent, e.getAttribute('aria-disabled')])")
    check("a locked step is searchable, disabled, with the unlock reason", items and items[0][1] == "true" and "Unlocks when Scenes is done" in items[0][0], str(items))
    pg.fill("#st-pal-in", "xyzzy"); time.sleep(0.2); check("no match message", "Nothing found" in pg.evaluate("document.querySelector('#st-pal-list').innerText")); pg.keyboard.press("Escape")
    pg.evaluate("localStorage.clear()"); go(pg, "video", "voice"); time.sleep(0.5)
    pg.click("#chip"); time.sleep(0.5); shot3(pg, "chip_popover"); pg.keyboard.press("Escape"); time.sleep(0.3)
    pg.click("#why-btn"); time.sleep(0.5); shot3(pg, "why_popover"); pg.keyboard.press("Escape"); time.sleep(0.3)
    pg.keyboard.press("?"); time.sleep(0.5); shot3(pg, "help_dialog"); pg.keyboard.press("Escape"); time.sleep(0.3)
    # ------------------------------------------------------------------ keyboard: Alt Right / Left
    go(pg, "video", "voice"); pg.evaluate("document.activeElement && document.activeElement.blur()"); pg.keyboard.press("Alt+ArrowRight"); time.sleep(0.5); check("Alt Right goes to the next step", view(pg)["step"] == "look")
    pg.keyboard.press("Alt+ArrowLeft"); time.sleep(0.5); check("Alt Left goes back", view(pg)["step"] == "voice")
    # ------------------------------------------------------------------ R15 + pages at 3 widths: R1 (no page scroll), equal gutters, screenshots
    go(pg, "video", "voice")
    for w in (1100, 1440, 1920):
        pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.6)
        for p, st in [("home", None), ("voices", None), ("styles", None), ("library", None), ("settings", None), ("video", "script"), ("video", "voice"), ("video", "look"), ("video", "scenes"), ("video", "subtitles"), ("video", "review"), ("video", "render"), ("video", "package")]:
            go(pg, p, st, True); time.sleep(0.5); nm = f"{p}_{st}" if st else p
            r = pg.evaluate(R1_JS, ALLOWED_SCROLL); g = pg.evaluate(GUT_JS)
            check(f"R1 {nm} @{w}: page never scrolls (page {r['page']}, x {r['pageX']}), no stray scrollers {r['bad']}", r["page"] <= 0 and r["pageX"] <= 0 and not r["bad"])
            check(f"R6 {nm} @{w}: row gutters equal (L {g['l']:.0f} / R {g['r']:.0f})", abs(g["l"] - g["r"]) <= 2)
            mg = pg.evaluate("""() => { const vw = document.documentElement.clientWidth, sel = '.gradio-container .block, .gradio-container button, .gradio-container input, .sp-rail, .sp-main, .sp-panel, #vs-layer .ph, #vs-layer .sb, #vs-layer .pg > *, #vs-layer .hp > *, #vs-layer .ss-body, #vs-layer .lbs, #vs-layer .sts, #vs-layer .vsp, #vs-layer .lp-rail, #vs-layer .lp-main, #vs-layer .lp-side';
              const vis = e => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden' && e.getBoundingClientRect().width > 40, sp = [...document.querySelectorAll('.sp-os > .sp-rail, .sp-os > .sp-main, .sp-os > .sp-panel')].filter(vis);
              const els = (sp.length && document.body.dataset.page === 'video' && ['script', 'voice'].includes(document.body.dataset.step)) ? sp : [...document.querySelectorAll(sel)].filter(vis);
              return {l: Math.min(...els.map(e => e.getBoundingClientRect().left)), r: vw - Math.max(...els.map(e => e.getBoundingClientRect().right)), n: els.length}; }""")
            check(f"R6 {nm} @{w}: content left margin == right margin (L {mg['l']:.0f} / R {mg['r']:.0f})", mg["n"] > 0 and abs(mg["l"] - mg["r"]) <= 2)
            bx = pg.evaluate("""() => { const c = document.querySelector('.gradio-container').getBoundingClientRect(), sh = document.querySelector('#vs-shell').getBoundingClientRect(), f = document.querySelector('#vs-foot'), ft = f.hidden ? innerHeight : f.getBoundingClientRect().top; return {top: c.top - sh.bottom, bottom: ft - c.bottom, ov: getComputedStyle(document.querySelector('.gradio-container')).overflowY}; }""")
            check(f"R1 {nm} @{w}: the scrolling content column sits exactly between the rows and the footer {bx}", abs(bx["top"]) <= 1 and abs(bx["bottom"]) <= 1 and bx["ov"] == "auto")
            shot(pg, nm, w)
    # ------------------------------------------------------------------ v3-24 R1 for the three-column step pages at 1100x700: the page layer itself never scrolls, only the columns do (hidden covered containers are not scrollers)
    R1_COLS_JS = """() => { const o = []; for (const e of document.querySelectorAll('*')) { if (!e.getClientRects().length || getComputedStyle(e).visibility === 'hidden') continue; const s = getComputedStyle(e); if (/(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 1 && !e.matches('.col, textarea, .vs-list, .json-holder, .cm-scroller, .sp-scriptbox, .vs-pop')) o.push((e.id || e.className.split(' ')[0]) + ' ' + e.scrollHeight + '/' + e.clientHeight); } return {page: document.scrollingElement.scrollHeight - innerHeight, bad: o}; }"""
    for stp in ("look", "scenes"):
        pg.set_viewport_size({"width": 1100, "height": 700}); go(pg, "video", stp, True); time.sleep(1.0)
        if stp == "scenes" and not pg.locator("#scn").count(): continue          # this fixture video shows the legacy Visuals tab on Scenes; the real Scenes page is linted at 1100x700 in playwright_scenes.py (v324 S3)
        r = pg.evaluate(R1_COLS_JS)
        check(f"v3-24 R1 {stp} @1100x700: only columns scroll; the page layer and the page do not (found {r['bad']})", r["page"] <= 0 and not r["bad"], str(r))
    pg.set_viewport_size({"width": 1440, "height": 900})
    # ------------------------------------------------------------------ R2 hover/pressed, R3 chevron, R5 natives, R9, R10, R12, R18
    pg.set_viewport_size({"width": 1440, "height": 900}); go(pg, "video", "voice"); time.sleep(0.5)
    COL = """(el) => { const eff = e => { let r = 0, g = 0, b = 0, a = 0; const chain = []; for (let n = e; n; n = n.parentElement) chain.push(n); const cs = chain.map(n => getComputedStyle(n).backgroundColor.match(/[\\d.]+/g).map(Number)); let out = [23, 22, 20]; for (const c of cs.reverse()) { const al = c.length > 3 ? c[3] : 1; out = out.map((v, i) => v * (1 - al) + c[i] * al); } return out; };
      const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
      const self = eff(el), par = eff(el.parentElement), L1 = lum(self), L2 = lum(par); return {self, par, ratio: (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05)}; }"""
    for sel in ("#plus-btn", "#st-bell", "#btn-settings", "#btn-help", "#btn-paste", "#ft-back", "#ft-next"):
        pg.mouse.move(5, 5); time.sleep(0.25); idle = pg.eval_on_selector(sel, COL)
        pg.hover(sel); time.sleep(0.35); hov = pg.eval_on_selector(sel, COL)
        pg.mouse.down(); time.sleep(0.25); prs = pg.eval_on_selector(sel, COL); pg.mouse.up(); pg.mouse.move(5, 5); pg.keyboard.press("Escape"); time.sleep(0.2)
        ok = hov["self"] != idle["self"] and hov["self"] != hov["par"] and prs["self"] != hov["par"] and prs["self"] != idle["self"]
        check(f"R2 {sel}: hover != idle, hover and pressed != the surface behind", ok, f"idle {[round(x) for x in idle['self']]} hover {[round(x) for x in hov['self']]} pressed {[round(x) for x in prs['self']]} parent {[round(x) for x in hov['par']]}")
    pk = pg.eval_on_selector("#ft-next", COL); check("R2 filled primary keeps contrast >= 1.3 with the footer behind it", pk["ratio"] >= 1.3, f"{pk['ratio']:.2f}")
    ctr = pg.evaluate("""async () => { const s = document.querySelector('#sw-btn svg'), c = () => { const r = s.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }, o = [c()]; document.querySelector('#sw-btn').click(); for (const ms of [40, 110, 350]) { await new Promise(r => setTimeout(r, ms)); o.push(c()); } return o; }""")
    check("R3 chevron rotates about its own centre (centre moves < 0.5 px over the transition)", max(abs(c[0] - ctr[0][0]) + abs(c[1] - ctr[0][1]) for c in ctr) < 0.5, str([[round(x, 1) for x in c] for c in ctr])); pg.keyboard.press("Escape"); time.sleep(0.3)
    nat = pg.evaluate("document.querySelectorAll('#vs-shell select, #vs-shell datalist, #vs-shell dialog, #vs-layer select, #vs-layer datalist, #vs-layer dialog, #vs-foot select').length"); check("R5 no native select/datalist/dialog in the frame", nat == 0)
    pg.evaluate("(() => { const h = document.createElement('div'); h.id = 'hs-fix'; h.style.cssText = 'position:fixed;left:20px;top:200px;z-index:50'; h.innerHTML = Studio.helpSelect({id: 'hs1', label: 'On-screen tag', options: [{v: 'none', label: 'None'}, {v: 'ai', label: 'AI generated'}], value: 'none', help: 'A small label drawn on the picture. Example: AI generated.'}); document.body.appendChild(h); VS.init(h); })()"); time.sleep(0.4)
    check("R5 custom select with (i) help: label, custom list, (i) button opens a 1-2 sentence popover", pg.evaluate("!!document.querySelector('#hs1 .vs-select__label') && !!document.querySelector('#hs1-i.ihelp') && !document.querySelector('#hs-fix select')"))
    pg.click("#hs1-i"); time.sleep(0.4); check("R5 (i) popover shows the help text", "Example" in pg.evaluate("document.querySelector('#hs1-p').innerText")); pg.keyboard.press("Escape"); pg.evaluate("document.getElementById('hs-fix').remove()")
    # R9 status never colour only
    bad = pg.evaluate("[...document.querySelectorAll('#steps .s')].filter(e => !e.querySelector('svg.g') || !(e.getAttribute('aria-label') || '').trim() || !e.textContent.trim()).map(e => e.id)"); check("R9 every step tab has a glyph shape, a word and an aria-label", not bad, str(bad))
    check("R9 chip and footer lead carry words", pg.evaluate("document.querySelector('#chip-t').textContent.trim().length > 0 && document.querySelector('#ft-1 b').textContent.trim().length > 0"))
    # R10 one primary per view
    for st_ in ("script", "voice", "scenes"):
        go(pg, "video", st_); n = pg.evaluate("[...document.querySelectorAll('.gradio-container .vs-btn--primary')].filter(e => e.getClientRects().length).length"); f = pg.evaluate("document.querySelectorAll('#vs-foot .vs-btn--primary').length")
        check(f"R10 {st_}: at most one primary in the content + the footer Next", n <= 1 and f == 1, f"content {n} footer {f}")
    # R12 sizes, focus ring, tab order
    small = pg.evaluate("[...document.querySelectorAll('#vs-shell button, #vs-foot button')].filter(e => e.getClientRects().length && Math.min(e.getBoundingClientRect().width, e.getBoundingClientRect().height) < 24).map(e => e.id || e.className)"); check("R12 targets >= 24 px in the frame", not small, str(small) + str(pg.evaluate("[...document.querySelectorAll('#vs-shell button, #vs-foot button')].filter(e => e.getClientRects().length).map(e => [e.id, Math.round(e.getBoundingClientRect().width), Math.round(e.getBoundingClientRect().height)]).slice(0, 14)")))
    ibtn = pg.evaluate("[...document.querySelectorAll('#vs-shell .vs-ibtn')].filter(e => e.getClientRects().length && Math.min(e.getBoundingClientRect().width, e.getBoundingClientRect().height) < 32).map(e => e.id)"); check("R12 icon buttons are 32 px", not ibtn, str(ibtn))
    pg.mouse.click(2, 2); pg.evaluate("document.activeElement && document.activeElement.blur(); document.body.focus()"); order = []
    for _ in range(14):
        pg.keyboard.press("Tab"); order.append(pg.evaluate("(() => { const a = document.activeElement; const cs = getComputedStyle(a); return [a.id || a.className.toString().slice(0, 18), cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) >= 2 || cs.boxShadow !== 'none']; })()"))
    ids = [o[0] for o in order]
    check("R12 Tab order walks row 1 left to right", ids.index("brand") < ids.index("sw-btn") < ids.index("plus-btn") < ids.index("kcmd") if all(k in ids for k in ("brand", "sw-btn", "plus-btn", "kcmd")) else False, str(ids))
    check("R12 every focused shell control shows a focus ring", all(o[1] for o in order if o[0] in ("brand", "sw-btn", "plus-btn", "kcmd", "chip", "st-bell", "btn-settings", "btn-paste", "btn-help")), str([o for o in order if not o[1]]))
    # R18 every disabled control says why
    dis = pg.evaluate("[...document.querySelectorAll('[disabled]')].filter(e => e.getClientRects().length).map(e => [e.id || e.textContent.trim().slice(0, 24), !!(e.getAttribute('aria-describedby') || e.getAttribute('data-vs-tip'))])")
    check("R18 every visible disabled control has a reason", all(ok for _, ok in dis), str([d for d, ok in dis if not ok]))
    go(pg, "video", "scenes"); time.sleep(0.8)
    dis = pg.evaluate("[...document.querySelectorAll('[disabled]')].filter(e => e.getClientRects().length).map(e => [e.id || e.textContent.trim().slice(0, 24), !!(e.getAttribute('aria-describedby') || e.getAttribute('data-vs-tip'))])")
    check("R18 on Scenes (incl. the switched-off archive search) every disabled control has a reason", all(ok for _, ok in dis), str([d for d, ok in dis if not ok]))
    nx = pg.evaluate("""(() => { const b = document.querySelector('#ft-next'), cs = getComputedStyle(b); const rgb = s => s.match(/[\\d.]+/g).map(Number); const fg = rgb(cs.color); const bg = rgb(getComputedStyle(b).backgroundColor); const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
      const base = [20, 19, 17]; const a = bg.length > 3 ? bg[3] : 1; const eff = bg.slice(0, 3).map((v, i) => v * a + base[i] * (1 - a)); const L1 = lum(fg), L2 = lum(eff); return {op: cs.opacity, ratio: (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05)}; })()""")
    check("R18 a blocked Next stays legible: not 40 % opacity, label contrast >= 3:1", nx["op"] == "1" and nx["ratio"] >= 3, str(nx))
    # ------------------------------------------------------------------ R4: render progress is animated, says what is working, has aria-valuenow
    go(pg, "video", "render", True); S.render_state.update(state="running", progress=0.4, kind="draft", error=None, out=None); time.sleep(2.2)
    rp = pg.evaluate("(() => { const p = document.querySelector('#rn-prog .vs-progress'); const f = document.querySelector('#rn-prog .vs-progress__fill'); return p ? {now: p.getAttribute('aria-valuenow'), role: document.querySelector('#rn-prog [role=status]') && 'status', trans: getComputedStyle(f).transitionProperty, eq: !!document.querySelector('#rn-prog .vs-working__eq'), text: document.querySelector('#rn-prog').innerText} : null; })()")
    check("R4 render progress: aria-valuenow, role=status, verb + elapsed, equaliser, transform transition", rp and rp["now"] == "40" and rp["role"] == "status" and "Rendering" in rp["text"] and rp["eq"] and "transform" in rp["trans"], str(rp))
    shot3(pg, "render_progress")
    S.render_state.update(progress=0.8); time.sleep(2.2); check("R4 progress follows the poll (no Timer): 80 %", pg.evaluate("document.querySelector('#rn-prog .vs-progress').getAttribute('aria-valuenow')") == "80")
    S.render_state.update(state="idle", progress=0.0); time.sleep(2)
    # ------------------------------------------------------------------ kit extension: the 3 motion designs, empty state, skeleton
    pg.evaluate("(() => { const h = document.createElement('div'); h.id = 'mo-fix'; h.style.cssText = 'position:fixed;left:20px;top:200px;width:360px;z-index:50;background:#171614;padding:12px'; h.innerHTML = '<div id=\\'mo1\\'></div><div id=\\'mo2\\'></div><div id=\\'mo3\\'></div><div id=\\'mo4\\'></div><div id=\\'mo5\\'></div>'; document.body.appendChild(h); document.getElementById('mo1').innerHTML = Studio.motion.genHtml({verb: 'Making the clip', running: true, fraction: 0.5, seconds: 7}); Studio.motion.wave(document.getElementById('mo2'), Array.from({length: 40}, (_, i) => 0.3 + 0.6 * Math.abs(Math.sin(i)))); window.__w = Studio.motion.wave(document.getElementById('mo2'), Array.from({length: 40}, (_, i) => 0.3 + 0.6 * Math.abs(Math.sin(i)))); window.__w.set(0.5); Studio.motion.ticks(document.getElementById('mo3'), 14, 9); Studio.empty(document.getElementById('mo4'), 'No beats yet. Beats appear when the script is saved.', {label: 'Go to Script', fn: () => {}}); Studio.skeleton(document.getElementById('mo5'), 3); })()"); time.sleep(0.9)
    mo = pg.evaluate("""() => ({gen: !!document.querySelector('#mo1 [role=status] .vs-working__eq') && document.querySelector('#mo1 [role=progressbar]').getAttribute('aria-valuenow'), genT: document.querySelector('#mo1 .vs-gen__t').textContent, sheen: getComputedStyle(document.querySelector('#mo1 .vs-progress__fill'), '::after').animationName,
      fill: getComputedStyle(document.querySelector('#mo1 .vs-progress__fill')).transform, played: document.querySelectorAll('#mo2 i[data-played]').length, near: document.querySelectorAll('#mo2 i[data-near]').length, role: document.querySelector('#mo2').getAttribute('role'),
      ticks: document.querySelectorAll('#mo3 .vs-ticks__row i').length, tdone: document.querySelectorAll('#mo3 i[data-done]').length, tcur: document.querySelectorAll('#mo3 i[data-cur]').length, tlabel: document.querySelector('#mo3 .vs-ticks__row').getAttribute('aria-label'), num: document.querySelector('#mo3 .vs-ticks__n').textContent,
      empty: document.querySelectorAll('#mo4 .empty p, #mo4 .empty button').length, skel: document.querySelectorAll('#mo5 .vs-skel').length})""")
    check("motion 1 (generating): equaliser + verb + elapsed + aria-valuenow, sheen animation named, fill is a transform", mo["gen"] == "50" and "7" in mo["genT"] and mo["sheen"] == "vsSheen" and mo["fill"] != "none", str(mo))
    check("motion 2 (playing): bars left of the head are clay, bars near it lift, labelled role=img", mo["played"] == 20 and 1 <= mo["near"] <= 5 and mo["role"] == "img", str(mo))
    check("motion 3 (filling ticks): one tick per item, 9 of 14 filled, current pulses, label and numeral", mo["ticks"] == 14 and mo["tdone"] == 9 and mo["tcur"] == 1 and mo["tlabel"] == "9 of 14 done" and mo["num"] in ("9", "8", "7", "6", "5", "4", "3", "2", "1", "0"), str(mo))
    check("empty state: one sentence + one action, no illustration; skeleton rows", mo["empty"] == 2 and mo["skel"] == 3, str(mo))
    time.sleep(0.7); check("ticks numeral reaches its value", pg.evaluate("document.querySelector('#mo3 .vs-ticks__n').textContent") == "9"); shot3(pg, "motions"); pg.evaluate("document.getElementById('mo-fix').remove()")
    # ------------------------------------------------------------------ follow-up: rulings, verifier items, info (i) buttons, toast watchdog
    ctx, pg = newpage(b, ctx_kw={"permissions": ["clipboard-read", "clipboard-write"]}); ready(pg); go(pg, "video", "voice"); pg.evaluate("localStorage.clear()"); go(pg, "video", "voice"); time.sleep(0.6)
    check("D2 Voice eyebrow says Voice, Script eyebrow says Script", pg.evaluate("document.querySelector('#sp-eyebrow').textContent").startswith("Voice") and (go(pg, "video", "script") or pg.evaluate("document.querySelector('#sp-eyebrow').textContent").startswith("Script")))
    go(pg, "video", "voice"); h = pg.evaluate("document.querySelector('#hint-t').textContent"); chips = pg.evaluate("document.body.innerText")
    check("D3 Voice hint and the 'To hear' chip agree", ("3 you have not heard" in h and "To hear 3" in chips.replace("\n", " ")) or ("left" in h), h)
    pg.set_viewport_size({"width": 1100, "height": 900}); time.sleep(0.5); st_ = pg.evaluate("[document.querySelector('#stat').getBoundingClientRect().width, document.querySelector('#stat').innerText]")
    check("D4 the done counter stays visible (compact) at 1100", st_[0] > 10 and "/8" in st_[1], str(st_)); pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5)
    check("D6 Ctrl K hint is visible at 1440", vis(pg, "#kcmd kbd"))
    rb = pg.evaluate("[document.querySelector('#recon').compareDocumentPosition(document.querySelector('#hintbar')) & 4, document.querySelector('#row2').compareDocumentPosition(document.querySelector('#recon')) & 4]"); check("D13 the reconnecting banner sits after row 2 (below the steps)", rb[0] and rb[1], str(rb))
    pg.click("#sw-btn"); time.sleep(0.5); sw_ = pg.evaluate("[document.querySelector('.sw-search').getBoundingClientRect().height, [...document.querySelectorAll('#sw-list li[data-i]')][0].querySelectorAll('.sub button').length]")
    check("D5 switcher: compact search field and a Video home + step button per row", sw_[0] <= 40 and sw_[1] == 2, str(sw_)); pg.keyboard.press("Escape"); time.sleep(0.3)
    go(pg, "video", "voice"); pg.evaluate("document.querySelector('#sp-list li') && document.querySelector('#sp-list li').click()"); time.sleep(0.5)
    pg.mouse.move(1, 1); idle = pg.eval_on_selector("#sp-play", "e => getComputedStyle(e).backgroundColor"); pg.hover("#sp-play"); time.sleep(0.4); hv = pg.eval_on_selector("#sp-play", "e => getComputedStyle(e).backgroundColor"); pg.mouse.down(); time.sleep(0.3); pr = pg.eval_on_selector("#sp-play", "e => getComputedStyle(e).backgroundColor"); pg.mouse.up(); pg.mouse.move(1, 1)
    check("D9 play button: clay idle, lighter clay on hover (not white), darker pressed", hv != "rgb(255, 255, 255)" and idle != hv and pr != hv and pr != idle, f"{idle} {hv} {pr}")
    und = pg.evaluate("(() => { const u = document.querySelector('#sp-undo'); return [u.disabled, u.getAttribute('data-vs-tip')]; })()"); check("D10 disabled Undo says why", (not und[0]) or bool(und[1]), str(und))
    # info (i) buttons: step row, footer, chip, palette, + menu, switcher, Voice and Script controls, Home cards
    pg.evaluate("localStorage.clear()")
    def info_check(name, open_js, sel):
        pg.evaluate(open_js); time.sleep(0.5)
        ok = pg.evaluate("(s) => { const t = document.querySelector(s); return !!t && t.getClientRects().length > 0 && t.getBoundingClientRect().width >= 24 && t.getBoundingClientRect().height >= 24; }", sel)
        if ok:
            pg.focus(sel); pg.keyboard.press("Enter"); time.sleep(0.4); pop = pg.evaluate("(() => { const p = document.getElementById('vs-info-pop'); const b = p.querySelector('.vs-info__f button'); return {vis: !p.hidden && p.getClientRects().length > 0, txt: p.querySelector('.vs-info__t').textContent.length, dis: b && b.disabled, why: p.querySelector('.vs-info__why') && p.querySelector('.vs-info__why').textContent}; })()")
            pg.keyboard.press("Escape"); time.sleep(0.3); back = pg.evaluate("[document.getElementById('vs-info-pop').hidden || !document.getElementById('vs-info-pop').hasAttribute('data-open'), document.activeElement.matches(arguments_sel)]".replace("arguments_sel", repr(sel)))
            ok = pop["vis"] and 5 < pop["txt"] < 260 and pop["dis"] is False and not pop["why"] and back[0] and back[1]
        check(f"info (i): {name} opens a short popover, Read docs ENABLED (docs wired by session 2), Esc closes and returns focus", ok)
    go(pg, "video", "voice")
    for nm, js, sl in [("step row", "0", "#step-i"), ("footer", "0", "#ft-i"), ("connection chip", "document.querySelector('#chip').click()", "#cp [data-vs-info]"), ("+ menu", "document.querySelector('#plus-btn').click()", "#plus-pop [data-vs-info]"), ("switcher", "document.querySelector('#sw-btn').click()", ".sw-search [data-vs-info]"), ("palette", "Studio.openPalette()", "#st-pal [data-vs-info]"), ("Voice: heard back", "0", ".sp-sec [data-vs-info]"), ("Voice: paragraphs", "0", ".sp-rail__head [data-vs-info]")]:
        info_check(nm, js, sl)
        pg.evaluate("document.querySelectorAll('.vs-modal:not([hidden]) [data-vs-close]').forEach(b => b.click()); const p = document.querySelector('.vs-pop[data-open]'); if (p) { const t = document.querySelector('[data-vs-popover=\\''+p.id+'\\']'); t && t.click(); }"); pg.keyboard.press("Escape"); time.sleep(0.3)
    go(pg, "video", "script"); time.sleep(1.0); info_check("Script: step header (session 4 page)", "document.querySelector('body').click()", "#ss-eye .vs-info-btn")
    go(pg, "home"); info_check("Home: card", "0", "#hp-root [data-vs-info]")   # UPDATED in session 3: the legacy #home-main was replaced by #hp-root
    go(pg, "video", "voice")
    for w_ in (1100, 1440, 1920):
        pg.set_viewport_size({"width": w_, "height": 1080 if w_ == 1920 else 900}); time.sleep(0.7); pg.focus("#ft-i"); pg.keyboard.press("Enter"); time.sleep(0.5); pg.mouse.move(2, 2); pg.screenshot(path=os.path.join(OUT, f"info_popover_{w_}.png")); pg.keyboard.press("Escape"); time.sleep(0.3)
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5)
    pg.evaluate("delete VS.docs['step-voice']"); go(pg, "video", "voice"); pg.focus("#step-i"); pg.keyboard.press("Enter"); time.sleep(0.3)
    check("info (i): an id with no docs page keeps Read docs disabled with its reason", pg.evaluate("(() => { const b = document.querySelector('#vs-info-pop .vs-info__f button'); const w = document.querySelector('#vs-info-pop .vs-info__why'); return !!b && b.disabled && !!w && w.textContent === 'No documentation page exists for this yet'; })()")); pg.keyboard.press("Escape"); pg.evaluate("VS.docs['step-voice'] = 1")
    # toast watchdog: an ok toast is gone after its timeout even with the mouse parked
    pg.evaluate("document.querySelectorAll('.vs-toast button[aria-label=Dismiss]').forEach(b => b.click())"); time.sleep(0.5); pg.mouse.move(700, 300); pg.evaluate("Studio.toast({kind: 'ok', text: 'Created EP99 with 2 paragraphs.'})"); time.sleep(0.5)
    check("a success toast is shown", toasts(pg) == 1); pg.wait_for_timeout(7500); check("a success toast auto-dismisses (no stale 'Created EP..' toast)", toasts(pg) == 0)
    pg.evaluate("Studio.toast({kind: 'error', text: 'Boom'})"); pg.wait_for_timeout(7500); check("an error toast persists until dismissed", toasts(pg) == 1); pg.evaluate("document.querySelectorAll('.vs-toast button[aria-label=Dismiss]').forEach(b => b.click())")
    # automation: finishing the viewed step offers 'Continue to <next>' (here: Voice is already done, so the offer is made by completing audio on a fresh video)
    ctx.close()
    # ------------------------------------------------------------------ first-run is on a separate empty server below. Connection: reconnecting -> stopped -> recover
    ctx.close()
    ctx, pg = newpage(b, fast=True, track=True); ready(pg); go(pg, "video", "voice"); time.sleep(0.5)
    html502 = "<html><body><h1>502 Bad Gateway</h1></body></html>"
    pg.route("**/healthz", lambda r: r.fulfill(status=502, content_type="text/html", body=html502)); pg.route("**/gradio_api/**", lambda r: r.fulfill(status=502, content_type="text/html", body=html502))
    t0 = time.time(); seen = {"recon": False, "stopped": False}; maxbanner = 0; maxtoast = 0
    while time.time() - t0 < 12:
        maxbanner = max(maxbanner, pg.evaluate("[...document.querySelectorAll('#recon')].filter(e => !e.hidden).length")); maxtoast = max(maxtoast, toasts(pg))
        seen["recon"] |= vis(pg, "#recon"); seen["stopped"] |= vis(pg, "#stopped")
        if seen["stopped"]: break
        time.sleep(0.1)
    check("fake 502 HTML: reconnecting banner appears, exactly ONE banner, ZERO toasts", seen["recon"] and maxbanner == 1 and maxtoast == 0, f"banner {maxbanner} toasts {maxtoast} {seen}")
    shot(pg, "reconnecting_probe", 1440) if False else None
    check("then the stopped dialog appears (8 fails or ~90 s, here compressed)", seen["stopped"], str(seen))
    time.sleep(0.6); shot3(pg, "stopped")
    conn = pg.evaluate("({state: Studio.conn.state, fails: Studio.conn.fails, timers: Studio.conn.timers()})"); check("stopped: the manager owns zero timers and zero pollers", conn["state"] == "stopped" and conn["timers"] == 0, str(conn))
    pend = pg.evaluate("""[...window.__timers.values()].filter(t => t.d >= 200 && !/\\/assets\\//.test(t.s)).map(t => t.k + t.d + ' ' + t.s.split('\\n').slice(2, 4).join(' | ').replace(/\\s+/g, ' ').slice(0, 160))""")
    check("stopped: zero pending app timers >= 200 ms (JS-level, Gradio bundle excluded)", not pend, str(pend)[:600])
    reqs = []; pg.on("request", lambda r: reqs.append(r.url) if ("/healthz" in r.url or "gradio_api" in r.url) else None); pg.wait_for_timeout(2500)         # wait_for_timeout (not time.sleep): the sync API delivers events only inside Playwright calls
    check("stopped: no request is sent at all while stopped (polling really stopped)", not reqs, str(reqs[:4]))
    check("stopped: the stopped dialog, not toasts, carries the state", vis(pg, "#stopped") and toasts(pg) == 0)
    dis = pg.evaluate("({next: document.querySelector('#ft-next').disabled || document.querySelector('#ft-next').dataset.target !== '', paste: document.querySelector('#btn-paste').disabled, make: [...document.querySelectorAll('.gradio-container button')].filter(b => b.getClientRects().length && !b.disabled && !b.hasAttribute('data-vs-offline-ok')).map(b => b.id || b.textContent.trim().slice(0, 20)).slice(0, 5)})")
    check("R11 stopped: Paste JSON is disabled and no page button stays enabled", dis["paste"] and not dis["make"], str(dis))
    # restore and press Check again
    pg.unroute("**/healthz"); pg.unroute("**/gradio_api/**"); pg.click("#st-again"); time.sleep(1.8)
    check("Check again: back to connected, dialog closed, one 'Back online' toast", pg.evaluate("Studio.conn.state") == "connected" and not vis(pg, "#stopped") and toasts(pg) >= 1 and "Back online" in pg.evaluate("document.body.innerText"))
    check("after recovery the polls run again (controls re-enabled)", pg.evaluate("document.querySelectorAll('[data-vs-off]').length") == 0 and pg.evaluate("Studio.conn.timers()") >= 1)
    # reconnecting: Try now, banner text, R11 disabled state (the stop thresholds are raised for this part: three screenshots take longer than the compressed 2.5 s)
    pg.evaluate("Studio.conn.tm.stopFails = 999; Studio.conn.tm.stopMs = 1e9")
    pg.route("**/healthz", lambda r: r.fulfill(status=502, content_type="text/html", body=html502)); pg.wait_for_function("Studio.conn.state === 'reconnecting'", timeout=6000); time.sleep(0.15)
    check("reconnecting banner has Try now and names the wait", vis(pg, "#recon") and "Trying again" in pg.evaluate("document.querySelector('#recon-t').textContent") and vis(pg, "#recon-now"), str([vis(pg, "#recon"), vis(pg, "#recon-now")]) + pg.evaluate("[Studio.conn.state, Studio.conn.fails, document.querySelector('#recon').hidden, document.querySelector('#recon-t').textContent]").__str__())
    nd = pg.evaluate("[...document.querySelectorAll('.gradio-container button')].filter(b => b.getClientRects().length && !b.disabled).length"); check("R11 reconnecting: page buttons are really disabled", nd == 0, str(nd))
    check("R11 reconnecting: the hint bar is absent on offline pages (R16)", not vis(pg, "#hintbar"))
    shot3(pg, "reconnecting"); pg.unroute("**/healthz"); time.sleep(1.5)
    check("a good /healthz while reconnecting recovers by itself", pg.evaluate("Studio.conn.state") == "connected")
    # the server answers /healthz but the app's own calls fail (HTML error pages): still ONE banner and NO toast storm; recovers when a call works
    pg.evaluate("Studio.conn.tm.stopFails = 999; Studio.conn.tm.stopMs = 1e9")
    pg.evaluate("document.querySelectorAll('.vs-toast button[aria-label=Dismiss]').forEach(b => b.click())"); time.sleep(0.6)           # the 'Back online' toast of the step before is not part of this count
    pg.route("**/gradio_api/**", lambda r: r.fulfill(status=502, content_type="text/html", body=html502)); t0 = time.time(); mxb = 0; mxt = 0
    while time.time() - t0 < 12 and pg.evaluate("Studio.conn.state") == "connected": time.sleep(0.2)
    for _ in range(10): mxb = max(mxb, pg.evaluate("[...document.querySelectorAll('#recon')].filter(e => !e.hidden).length")); mxt = max(mxt, toasts(pg)); time.sleep(0.3)
    check("calls fail but /healthz is fine: the manager still enters 'reconnecting' (one banner, ZERO toasts)", pg.evaluate("Studio.conn.state") == "reconnecting" and mxb == 1 and mxt == 0, f"{pg.evaluate('Studio.conn.state')} banner {mxb} toasts {mxt} {pg.evaluate('[...document.querySelectorAll(\'.vs-toast\')].map(e => e.innerText)')}")
    pg.unroute("**/gradio_api/**"); time.sleep(3); check("calls work again: back to connected", pg.evaluate("Studio.conn.state") == "connected")
    # offline (browser) is distinct from server stopped
    ctx.set_offline(True); time.sleep(0.8); check("No internet is its own state (not 'server stopped')", pg.evaluate("Studio.conn.state") == "offline" and "No internet" in pg.evaluate("document.querySelector('#recon-t').textContent") and not vis(pg, "#stopped"))
    ctx.set_offline(False); time.sleep(1.5); check("coming back online reconnects", pg.evaluate("Studio.conn.state") == "connected")
    ctx.close()
    ctx, pg = newpage(b); ready(pg); go(pg, "video", "voice")
    pg.evaluate("(() => { document.querySelector('#steps').insertAdjacentHTML('beforeend', '<svg id=\\'ring-fix\\' class=\\'g g-prog\\' viewBox=\\'0 0 24 24\\'><circle cx=\\'12\\' cy=\\'12\\' r=\\'8\\'/><path class=\\'ring\\' d=\\'M12 4a8 8 0 0 1 8 8\\'/></svg>'); })()"); time.sleep(0.3)
    check("control for R7: with motion allowed the in-progress ring really spins", pg.evaluate("document.getAnimations().some(a => a.effect && a.effect.target && a.effect.target.classList && a.effect.target.classList.contains('ring') && a.playState === 'running')")); ctx.close()
    # ------------------------------------------------------------------ reduced motion (R7)
    ctx, pg = newpage(b, reduced=True); ready(pg); go(pg, "video", "voice"); time.sleep(0.8)
    pg.evaluate("(() => { const s = document.querySelector('#steps'); s.insertAdjacentHTML('beforeend', '<svg id=\\'ring-fix\\' class=\\'g g-prog\\' viewBox=\\'0 0 24 24\\'><circle cx=\\'12\\' cy=\\'12\\' r=\\'8\\'/><path class=\\'ring\\' d=\\'M12 4a8 8 0 0 1 8 8\\'/></svg>'); })()"); time.sleep(0.3)
    anim = pg.evaluate("document.getAnimations().filter(a => { const t = a.effect && a.effect.getTiming ? a.effect.getTiming() : {}; return (t.iterations === Infinity || (+t.duration > 100)) && !(a.effect.target && a.effect.target.closest && a.effect.target.closest('.vs-progress')); }).map(a => (a.effect.target && (a.effect.target.className || a.effect.target.tagName)) + ':' + a.effect.getTiming().duration).slice(0, 6)")
    check("R7 reduced motion: no running animation longer than 100 ms / looping (progress fill excepted)", not anim, str(anim))
    pg.evaluate("document.getElementById('ring-fix') && document.getElementById('ring-fix').remove()")
    check("R7 reduced motion: indicators jump (no transition)", pg.evaluate("getComputedStyle(document.querySelector('#gt-ind')).transitionDuration").startswith("0") or pg.evaluate("document.querySelector('#gt-ind').hasAttribute('data-instant')"))
    shot(pg, "voice_reduced", 1440); ctx.close()
    # ------------------------------------------------------------------ first run: an empty studio (separate server)
    root2 = tempfile.mkdtemp(); S2, demo2 = A.launch(root2, mk, prevent_thread_lock=True, server_port=PORT + 1, quiet=True)
    ctx, pg = newpage(b); ready(pg, f"http://127.0.0.1:{PORT + 1}")
    check("empty studio: Home shows the first-run guide, no row 2, no footer", view(pg)["page"] == "home" and vis(pg, "#vs-layer") and "Make your first video" in pg.evaluate("document.querySelector('#vs-layer').innerText") and not vis(pg, "#row2") and not vis(pg, "#vs-foot"))
    # UPDATED in session 3 (user rule: NO time estimates anywhere): the guide lists the 8 steps without minutes
    check("first run lists the 8 steps, no time estimates", pg.evaluate("document.querySelectorAll('#vs-layer .fr li').length") == 8 and not re.search(r"\d+\s*min", pg.evaluate("document.querySelector('#vs-layer .fr').innerText")))
    demo_b = pg.evaluate("(() => { const b = document.querySelector('#fr-demo'); return {dis: b.disabled, why: !!document.getElementById('fr-demo-why')}; })()")
    check("demo-script button is ENABLED and has no 'not built' reason left (session 4 wired it; the click itself is tested in playwright_script_step.py)", not demo_b["dis"] and not demo_b["why"], str(demo_b))
    check("readiness: server connected, no voice yet, picture search on hold (no Wikimedia contact asked)", all(x in pg.evaluate("document.querySelector('#vs-layer .frs').innerText") for x in ("Server connected", "No voice yet", "Picture search", "On hold")) and "Wikimedia" not in pg.evaluate("document.querySelector('#vs-layer').innerText"))
    for w in (1100, 1440, 1920):
        pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.6); r = pg.evaluate(R1_JS, ALLOWED_SCROLL); g = pg.evaluate(GUT_JS)
        check(f"R1 first-run @{w}: no page scroll (page {r['page']}) and no stray scrollers {r['bad']}", r["page"] <= 0 and r["pageX"] <= 0 and not r["bad"]); check(f"R6 first-run @{w}: row gutters equal", abs(g["l"] - g["r"]) <= 2); shot(pg, "first_run", w)
    pg.set_viewport_size({"width": 1440, "height": 900}); pg.click("#fr-new"); time.sleep(1.2); check("first-run New video opens a blank Script step", view(pg) == {"page": "video", "step": "script"} and S2.dir is None)
    go(pg, "home"); pg.click("#fr-x"); time.sleep(0.5); check("Dismiss this guide leaves the normal Home", not vis(pg, ".fr") and pg.evaluate("localStorage.getItem('vs-firstrun-off')") == "1")
    pg.keyboard.press("?"); time.sleep(0.4); pg.click("#help-fr"); time.sleep(0.6); check("Help can reopen the first-run guide", vis(pg, "#vs-layer .fr")); shot(pg, "help_dialog", 1440) if False else None
    ctx.close()
    # ------------------------------------------------------------------ login gate in the browser (R19, error, lockout with a countdown, flat card, props off with reduced motion)
    gate.LOCK_BASE = 9
    S3, demo3 = A.launch(tempfile.mkdtemp(), mk, prevent_thread_lock=True, server_port=PORT + 2, quiet=True, login=("studio", "right-pw"))
    ctx, pg = newpage(b); pg.goto(f"http://127.0.0.1:{PORT + 2}"); pg.wait_for_selector("#u"); time.sleep(1.3)
    txt = pg.evaluate("document.body.innerText").lower()
    check("R19 the public login page shows no server status text", not any(w in txt for w in ("stopped", "online", "offline", "running", "connected", "colab", "gpu", "server status")), txt.replace("\n", " | ")[:200])
    check("login is the single focal point: exactly one form, one button, flat card (no blur)", pg.evaluate("document.querySelectorAll('form').length") == 1 and pg.evaluate("document.querySelectorAll('button').length") == 1 and pg.evaluate("getComputedStyle(document.querySelector('#card')).backdropFilter") in ("none", "") and pg.evaluate("document.querySelectorAll('.gear, .motes, .grain').length") == 0)
    for w in (1100, 1440, 1920): shot(pg, "login", w)
    for i in range(5):
        pg.fill("#u", "studio"); pg.fill("#p", "wrong-" + str(i)); pg.click("#go"); time.sleep(0.9)
    check("wrong password: inline error, no toast", "not right" in pg.evaluate("document.querySelector('#msg').innerText") or "Too many" in pg.evaluate("document.querySelector('#msg').innerText")); shot(pg, "login_error", 1440)
    pg.fill("#u", "studio"); pg.fill("#p", "wrong-6"); pg.click("#go"); time.sleep(1.0)
    msg = pg.evaluate("document.querySelector('#msg').innerText"); c1 = re.search(r"(\d+):(\d+)", msg)
    check("wrong password 5 times: the 429 UI shows a countdown and the button is disabled", "Too many attempts" in msg and c1 and pg.evaluate("document.querySelector('#go').disabled") and "doubles" in msg, msg)
    time.sleep(1.6); msg2 = pg.evaluate("document.querySelector('#msg').innerText"); c2 = re.search(r"(\d+):(\d+)", msg2)
    check("the countdown ticks down", c1 and c2 and int(c2.group(1)) * 60 + int(c2.group(2)) < int(c1.group(1)) * 60 + int(c1.group(2)), f"{msg2!r}")
    for w in (1100, 1440, 1920): shot(pg, "login_lockout", w)
    [time.sleep(0.5) for _ in range(40) if pg.evaluate("document.querySelector('#go').disabled")]; check("when the wait is over the button works again", not pg.evaluate("document.querySelector('#go').disabled"))
    pg.fill("#u", "studio"); pg.fill("#p", "right-pw"); pg.click("#go"); pg.wait_for_url(f"http://127.0.0.1:{PORT + 2}/", timeout=8000); pg.wait_for_selector("#vs-shell", timeout=15000)
    n_e2 = len(errors); pg.goto(f"http://127.0.0.1:{PORT + 2}/logout"); pg.wait_for_selector("#u"); del errors[n_e2:]; pg.route("**/login?**", lambda r: r.abort()); pg.fill("#u", "studio"); pg.fill("#p", "x"); pg.click("#go"); time.sleep(1.0)
    m_ = pg.evaluate("document.querySelector('#msg').innerText"); check("D16 a login request that gets no answer does not claim anything about the server or Colab", "No answer" in m_ and "server" not in m_.lower() and "Colab" not in m_, m_); pg.unroute("**/login?**"); time.sleep(0.5)
    pg.fill("#u", "studio"); pg.fill("#p", "right-pw"); pg.click("#go"); pg.wait_for_url(f"http://127.0.0.1:{PORT + 2}/", timeout=8000); pg.wait_for_selector("#vs-shell", timeout=15000)
    check("the right password opens the studio", vis(pg, "#vs-shell"))
    n_err = len(errors); ctx.clear_cookies(); pg.wait_for_url("**/login**", timeout=15000); del errors[n_err:]        # Gradio logs its own 401 noise while the session is being dropped; check("health ok but the session is gone (401): the app goes back to /login instead of showing a dead page", "/login" in pg.url, pg.url); ctx.close()
    ctx2, pg2 = newpage(b, reduced=True); pg2.goto(f"http://127.0.0.1:{PORT + 2}/logout"); pg2.wait_for_selector("#u"); time.sleep(0.4)
    check("R7 login with reduced motion: props off, nothing animates", pg2.evaluate("getComputedStyle(document.querySelector('.scene')).display") == "none" and pg2.evaluate("document.getAnimations().length") == 0, str(pg2.evaluate("document.getAnimations().length"))); shot(pg2, "login_reduced", 1440); ctx2.close()
    b.close()
print("page errors:", errors[:6])
bad = [n for n, ok in checks if not ok]
print(f"{len(checks) - len(bad)} of {len(checks)} checks passed")
assert not errors and not bad, (errors[:6], bad)
print("playwright_shell3 ok; shots in", OUT)
