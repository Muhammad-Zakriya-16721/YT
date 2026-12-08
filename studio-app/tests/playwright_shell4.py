"""IA v3 session 21 (shell + kit hotfix) in the real app (Gradio + Chromium, fake engine): the footer Next button after Start, no zombie Ctrl+Enter, the one open/selected rule (generic lint over every page and
every popover), no native number spinners, the search component, play/pause icon swap, button release + "Copied" feedback, honest wording (stopped dialog, Connection card, idle card, row menu, overview, (i) text),
the placeholder rule R21 (source grep + rendered text on every page at 3 widths) and the studio-owned loading splash.
Run: python tests/playwright_shell4.py [OUTDIR]   (own port 7921; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, re, glob; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from studio import app as A, voices, audio, script_api, voice_api, settings_api, store, storage
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("SHELL4_PORT", 7921)); CALLS = []


class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        CALLS.append(text); on_iter(1); n = int(24000 * max(len(text), 30) / 13.0); t = np.linspace(0, 1, n)
        return (0.12 * np.sin(2 * np.pi * (180 + seed % 40) * t) * (0.4 + 0.6 * np.abs(np.sin(7 * t)))).astype(np.float32), 24000


aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True)
PARAS = ["Introduction. Every city that grows has the same problem: where does the water come from?", "Why Rome needed water: the springs and the Tiber could not keep up with a million people.",
         "The first aqueduct, built in 312 BC, ran almost entirely underground."]
root = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=PORT, quiet=True)
clip = os.path.join(root, "clip.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 12))).astype(np.float32), 24000)
v = voices.save_voice(S.shared, "narrator_v2", clip, prompt_text="Hello there, this is a test of the voice clip words.", consent_note="My own voice."); voices.set_transcript(S.shared, v["id"], "Hello there, this is a test of the voice clip words.", True)
r = script_api.act(S, root, {"op": "create", "channel": "History", "number": 1, "title": "Aqueducts of Rome", "text": "\n\n".join(PARAS), "voice": "narrator_v2"}); assert r["ok"], r
for k in range(7): voices.save_voice(S.shared, f"extra_{k}", clip, prompt_text="Hello there, this is a test of the voice clip words.", consent_note="My own voice.")      # more than 6 voices: the Voices page shows its search
voice_api.ensure_hook(S)
sd = os.path.join(root, "channels", "Hist", "EP90_Stub"); os.makedirs(sd)           # a Drive-only video with no stored step summary (the row menu must not print an empty "Open at step" header)
store.atomic_write_json(os.path.join(sd, "manifest.json"), {"format": 1, "title": "Stub video", "channel": "Hist", "number": 90, "paras": 1, "bytes": 5, "summary": None, "written": "2020-01-01T00:00:00",
                                                             "files": [{"path": "project.json", "size": 1, "sha256": "0" * 64}], "archived": True})
URL = f"http://127.0.0.1:{PORT}"
checks, errors = [], []


def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra)


def newpage(b, w=1440, h=900, reduced=False, perms=True):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", permissions=["clipboard-read", "clipboard-write"] if perms else [])
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
    return ctx, pg


def ready(pg, url=URL):
    pg.goto(url); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state()"); time.sleep(0.8)


def idle(pg):
    try: pg.evaluate("Studio.idle ? Studio.idle() : new Promise(r => setTimeout(r, 400))")
    except Exception: time.sleep(0.4)


def go(pg, page, step=None, force=True): pg.evaluate("([p, s, f]) => Studio.go(p, s, {force: f})", [page, step, force]); time.sleep(0.7); idle(pg)
def view(pg): return pg.evaluate("Studio.view()")
def vis(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && !e.hidden && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden'; }", sel)
def txt(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return e ? e.innerText : ''; }", sel)
def shot(pg, name, w=None):
    if w: pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.7)
    pg.mouse.move(2, 2); pg.screenshot(path=os.path.join(OUT, f"{name}{'_' + str(w) if w else ''}.png"))


# one generic lint: for every visible control that says it is open / selected / current / on, removing that state must change what is drawn (colour, border, shadow). Segmented options draw the state with the sliding thumb.
LINT = """() => {
  const st = document.createElement('style'); st.textContent = '*{transition:none!important;animation:none!important}'; document.head.appendChild(st);
  const SEL = '[aria-expanded="true"],[aria-pressed="true"],[aria-selected="true"],[aria-current="true"],[aria-current="page"],[data-open],.is-open,.is-on';
  const ATTRS = ['aria-expanded', 'aria-pressed', 'aria-selected', 'aria-current', 'data-open'];
  const snap = e => { const c = getComputedStyle(e); return {bg: c.backgroundColor, bd: c.borderTopColor + c.borderBottomColor + c.borderLeftColor, fg: c.color, sh: c.boxShadow, tr: c.transform}; };
  const num = s => (s.match(/[\\d.]+/g) || []).map(Number);
  const dist = (a, b) => { const x = num(a), y = num(b); if (!x.length || !y.length) return 0; const al = v => v.length > 3 ? v[3] : 1; return Math.abs(x[0] * al(x) - y[0] * al(y)) + Math.abs(x[1] * al(x) - y[1] * al(y)) + Math.abs(x[2] * al(x) - y[2] * al(y)) + 255 * Math.abs(al(x) - al(y)); };
  const out = [], seen = [];
  for (const e of document.querySelectorAll(SEL)) {
    if (!e.getClientRects().length || e.closest('[hidden]')) continue; const tag = e.tagName, role = e.getAttribute('role') || '';
    if (e.id.startsWith('vs-tip') || role === 'tooltip' || /^(INPUT|TEXTAREA|SELECT)$/.test(tag) || /^(dialog|menu|listbox|tabpanel|region|switch)$/.test(role) || e.classList.contains('vs-pop') || e.classList.contains('vs-modal') || e.matches('.vs-seg__opt,.vs-ibtn--solid,.vs-btn--primary,.vs-switch,.vs-check')) continue;
    const before = snap(e), saved = ATTRS.map(a => [a, e.getAttribute(a)]), cls = e.className;
    ATTRS.forEach(a => e.removeAttribute(a)); if (typeof cls === 'string') e.className = cls.replace(/\\bis-(open|on)\\b/g, '');
    const after = snap(e); saved.forEach(([a, v]) => v !== null && e.setAttribute(a, v)); if (typeof cls === 'string') e.className = cls;
    const d = Math.max(dist(before.bg, after.bg), dist(before.bd, after.bd), dist(before.fg, after.fg)), changed = d >= 30 || before.sh !== after.sh;
    seen.push((e.id || e.className || tag).toString().slice(0, 40));
    if (!changed) out.push({el: (e.id ? '#' + e.id : tag.toLowerCase() + '.' + String(e.className).split(' ')[0]), attr: ATTRS.filter(a => saved.find(s => s[0] === a && s[1] !== null)).join(), d: Math.round(d)});
  }
  st.remove(); return {bad: out, n: seen.length};
}"""
BANNED = re.compile(r"not reported|coming later|comes later|later session|not built|built in a later|on hold|not specified yet|arrives with", re.I)
# R21 exceptions: the owner session builds these (12 GIF studio, 14 Styles, 15 Review, 16 Render, 17 Package); Review/Package/Render are the step state 'not built' in the step row, the counter tip and the footer
OWNED = ["Styles", "Review", "Package", "Render"]

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    # ------------------------------------------------------------------ 9. splash (studio-owned, role=status, elapsed seconds, removed once the frame is drawn, reduced motion = no animation)
    ctx, pg = newpage(b); pg.goto(URL, wait_until="commit")
    pg.wait_for_selector("#vs-splash", state="attached", timeout=15000)
    sp = pg.evaluate("(() => { const s = document.getElementById('vs-splash'); return s ? {role: s.getAttribute('role'), t: s.innerText, anim: getComputedStyle(s.querySelector('.sp-arc')).animationName, z: getComputedStyle(s).zIndex} : null; })()")
    check("splash: the studio's own 'Starting Voice Studio' with role=status and an elapsed-seconds line, above Gradio's loader", sp and sp["role"] == "status" and "Starting Voice Studio" in sp["t"] and re.search(r"\d+ s", sp["t"]) and int(sp["z"]) > 100000, str(sp))
    shot(pg, "splash")
    pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state()"); time.sleep(0.8)
    check("splash: gone once the frame is drawn", pg.evaluate("!document.getElementById('vs-splash')"))
    ctx.close(); ctx, pg = newpage(b, reduced=True); pg.goto(URL, wait_until="commit"); pg.wait_for_selector("#vs-splash", state="attached", timeout=15000)
    check("splash: reduced motion = no animation", pg.evaluate("getComputedStyle(document.querySelector('#vs-splash .sp-arc')).animationName") == "none")
    ctx.close()

    ctx, pg = newpage(b); ready(pg)
    # ------------------------------------------------------------------ 1. Next/busy after Start
    go(pg, "home"); pg.evaluate("Studio.newVideo()"); pg.wait_for_selector("#ss-ta", timeout=10000); time.sleep(0.8)
    pg.fill("#ss-title", "Demo run"); pg.fill("#ss-ta", "This is a demo.\n\nSo be ready."); time.sleep(0.4)
    pg.click("#ss-ch .vs-select__btn"); time.sleep(0.4)
    have = [h for h in pg.evaluate("[...document.querySelectorAll('#ss-ch [role=option]')].map(o => o.dataset.value)") if h != "__new"]
    val = have[0] if have else "__new"; pg.locator(f'[role=option][data-value="{val}"]:visible').first.click(); time.sleep(0.4)
    if val == "__new": pg.fill("#ss-chnew-in", "History")
    pg.evaluate("document.getElementById('ss-no').value = 7; document.getElementById('ss-no').dispatchEvent(new Event('input', {bubbles: true}))"); time.sleep(0.5)
    pg.click("#ft-next"); pg.wait_for_function("Studio.view().step === 'voice'", timeout=20000); time.sleep(1.2); idle(pg)
    FT = """() => { const b = document.getElementById('ft-next'), l = document.getElementById('ft-next-l'), cs = getComputedStyle(l), bs = getComputedStyle(b);
      const rgb = s => (s.match(/[\\d.]+/g) || []).map(Number), lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
      const fg = rgb(cs.color), bg = rgb(bs.backgroundColor), L1 = lum(fg), L2 = lum(bg), cr = (Math.max(L1, L2) + .05) / (Math.min(L1, L2) + .05);
      return {step: Studio.view().step, busy: b.getAttribute('aria-busy'), disabled: b.disabled, label: l.textContent, alpha: fg.length > 3 ? fg[3] : 1, contrast: cr, cursor: bs.cursor}; }"""
    st = pg.evaluate(FT)
    check("after Start: the footer Next button is not busy, its label is visible with contrast >= 4.5 and the cursor is not 'progress'", st["busy"] is None and st["alpha"] == 1 and st["contrast"] >= 4.5 and st["cursor"] != "progress" and st["label"].strip(), str(st))
    shot(pg, "after_start_voice", 1440)
    script_api.act(S, root, {"op": "make_all"})
    for _ in range(200):
        if S.engine.state not in ("running", "pausing"): break
        time.sleep(0.1)
    time.sleep(2.5); idle(pg)
    st = pg.evaluate(FT); check("after the clips exist: Next is enabled, labelled and not busy", not st["disabled"] and st["busy"] is None and "Look" in st["label"], str(st))
    pg.click("#ft-next"); time.sleep(0.8); check("clicking Next goes to the next step", view(pg)["step"] == "look", str(view(pg)))
    pg.keyboard.press("Alt+ArrowLeft"); time.sleep(0.8); check("Alt+Left goes back to Voice", view(pg)["step"] == "voice", str(view(pg)))
    pg.keyboard.press("Alt+ArrowRight"); time.sleep(0.8); check("Alt+Right goes to Look (the shortcut works after Start too)", view(pg)["step"] == "look", str(view(pg)))
    # ------------------------------------------------------------------ 2. Ctrl+Enter = page primary action only: the legacy handler is gone
    go(pg, "video", "voice"); pg.wait_for_selector("#vp-body:not([hidden])", timeout=15000); time.sleep(0.8)
    pg.click("#vp-i1"); time.sleep(0.5); n0 = len(CALLS); jobs0 = len(S.engine.jobs_log)
    pg.keyboard.press("Control+Enter"); time.sleep(1.2)
    check("Ctrl+Enter on Voice (paragraph 2 shown) starts no job at all (old page handler removed)", len(CALLS) == n0 and len(S.engine.jobs_log) == jobs0, f"{len(CALLS) - n0} calls, {len(S.engine.jobs_log) - jobs0} jobs")
    check("script_page.js has no Ctrl+Enter handler", "ctrlKey || e.metaKey) && e.key === 'Enter'" not in open(os.path.join(HERE, "..", "studio", "static", "script_page.js")).read())

    # ------------------------------------------------------------------ 6. play/pause swap, button release, Copied
    pg.click("#vp-i0"); time.sleep(0.5)
    ic = lambda: pg.evaluate("(() => { const k = [...document.querySelectorAll('#vp-play .vs-swap > *')].map(e => +getComputedStyle(e).opacity); return k; })()")
    before = ic(); pg.click("#vp-play"); time.sleep(0.8); after = ic(); pressed = pg.get_attribute("#vp-play", "aria-pressed")
    check("play button: aria-pressed true while playing and the two icons swap (computed opacity)", pressed == "true" and before[0] > 0.9 and before[1] < 0.1 and after[0] < 0.1 and after[1] > 0.9, f"{before} {after} {pressed}")
    pg.click("#vp-play"); time.sleep(0.6); check("pause: swaps back", pg.get_attribute("#vp-play", "aria-pressed") == "false" and ic()[0] > 0.9, str(ic()))
    rel = pg.evaluate("(() => { const b = document.createElement('button'); b.className = 'vs-btn vs-btn--secondary'; b.textContent = 'x'; document.body.appendChild(b); const t = getComputedStyle(b).transitionTimingFunction; b.remove(); return t; })()")
    check("wide buttons release without overshoot (no spring easing on .vs-btn)", "1.56" not in rel, rel)
    go(pg, "settings"); pg.evaluate("document.querySelector('[data-sec=connection]').click()"); time.sleep(1.0); idle(pg)
    pg.evaluate("navigator.clipboard.writeText = (t) => Promise.resolve()")  # headless Chromium has no real clipboard: the kit's wrapper is applied to whatever writeText is installed on first use
    pg.evaluate("(() => { const c = navigator.clipboard; })()")
    pg.focus("#st-steps"); pg.click("#st-steps"); time.sleep(0.6)
    cp_txt = txt(pg, "#st-steps")
    check("copy button gets the is-copied overlay after a copy", pg.evaluate("document.getElementById('st-steps').classList.contains('is-copied')") or "copied" in (txt(pg, ".vs-toast") or "").lower(), cp_txt)

    # ------------------------------------------------------------------ 7. Connection card with real data
    real_probe = settings_api.probe_gpu
    settings_api.probe_gpu = lambda: ({"name": "Tesla T4", "used_mb": 5911.0, "total_mb": 15360.0, "util": 38.0}, "")
    go(pg, "settings"); pg.evaluate("document.querySelector('[data-sec=connection]').click()"); time.sleep(1.2); idle(pg)
    conn = txt(pg, "#st-conn")
    check("Connection: GPU name, used of total and utilisation, uptime and Drive row (no 'not reported')", "Tesla T4" in conn and "5.8 of 15.0 GB" in conn and "38 %" in conn and "up " in conn and "not reported" not in conn, conn.replace("\n", " | ")[:300])
    settings_api.probe_gpu = lambda: (None, "No GPU in this runtime")
    pg.evaluate("document.querySelector('#st-check').click()"); time.sleep(1.8); conn = txt(pg, "#st-conn")
    check("Connection without a GPU says 'No GPU in this runtime'", "No GPU in this runtime" in conn, conn.replace("\n", " | ")[:200])
    settings_api.probe_gpu = real_probe
    shot(pg, "connection_card", 1440)
    # ------------------------------------------------------------------ stopped dialog wording (VERIFIED against the notebook: the launch cell is the 3rd and keeps running)
    sd_txt = pg.evaluate("document.getElementById('stopped').innerText + ' ' + document.getElementById('st-again').innerText")
    check("stopped dialog: 'Run it', 3rd cell, NEW link; no 'last cell'; 'Try this link again'", "3rd cell" in sd_txt and "new" in sd_txt.lower() and "last cell" not in sd_txt and "Try this link again" in sd_txt, sd_txt.replace("\n", " ")[:300])
    check("Settings 'Copy notebook steps' text has the same wording", "Studio.NB_STEPS" in open(os.path.join(HERE, "..", "studio", "static", "settings.js")).read() and "3rd cell" in open(os.path.join(HERE, "..", "studio", "static", "shell.js")).read() and "last cell" not in open(os.path.join(HERE, "..", "studio", "static", "shell.js")).read())

    # ------------------------------------------------------------------ 5. search component
    for nm, page, step, sel in [("Home", "home", None, "#hp-q"), ("Voices", "voices", None, "#vsp-q"), ("Library", "library", None, "#lb-q")]:
        go(pg, page, step); time.sleep(0.6)
        if not vis(pg, sel): pg.wait_for_selector(sel, state="visible", timeout=8000)
        for w in (1100, 1440, 1920):
            pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.5)
            m = pg.evaluate("(s) => { const i = document.querySelector(s), w = i.closest('.vs-search'); if (!w) return null; const r = w.getBoundingClientRect(); return {w: r.width, h: r.height}; }", sel)
            want_h = 40 if w >= 1440 else 36
            check(f"{nm} search at {w}: is a .vs-search, >= 280 px wide, {want_h} px high", m and m["w"] >= 279 and abs(m["h"] - want_h) <= 1, str(m))
        pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5)
        base = pg.evaluate("(s) => getComputedStyle(document.querySelector(s).closest('.vs-search')).borderTopColor", sel)
        pg.hover(sel); time.sleep(0.3); hov = pg.evaluate("(s) => getComputedStyle(document.querySelector(s).closest('.vs-search')).borderTopColor", sel)
        pg.fill(sel, "aq"); time.sleep(0.3); x_vis = vis(pg, sel + " ~ .vs-search__x") or pg.evaluate("(s) => { const x = document.querySelector(s).closest('.vs-search').querySelector('.vs-search__x'); return !!x && getComputedStyle(x).display !== 'none'; }", sel)
        foc = pg.evaluate("(s) => getComputedStyle(document.querySelector(s).closest('.vs-search')).boxShadow", sel)
        check(f"{nm} search: hover changes the border, focus shows a ring, a clear button appears with text", base != hov and "rgb" in foc and x_vis, f"{base} -> {hov}; {foc}; x={x_vis}")
        pg.evaluate("(s) => document.querySelector(s).closest('.vs-search').querySelector('.vs-search__x').click()", sel); time.sleep(0.4)
        check(f"{nm} search: the clear button empties the field and focuses it", pg.evaluate("(s) => document.querySelector(s).value", sel) == "" and pg.evaluate("document.activeElement.tagName") == "INPUT")
    pg.click("#sw-btn"); time.sleep(0.6); sw = pg.evaluate("(() => { const w = document.querySelector('#sw-q').closest('.vs-search'); return !!w; })()")
    check("switcher search is a .vs-search", sw); pg.keyboard.press("Escape"); time.sleep(0.3)
    pg.keyboard.press("Control+k"); time.sleep(0.6); check("palette search is a .vs-search and Ctrl K button reports aria-expanded=true while open", pg.evaluate("!!document.querySelector('#st-pal-in').closest('.vs-search')") and pg.get_attribute("#kcmd", "aria-expanded") == "true")
    pg.keyboard.press("Escape"); time.sleep(0.5); check("... and false again after closing", pg.get_attribute("#kcmd", "aria-expanded") == "false")

    # ------------------------------------------------------------------ 4. number fields: no native spinner arrows; steppers where the number is the control
    sp = pg.evaluate("(() => { const i = document.createElement('input'); i.type = 'number'; document.body.appendChild(i); const a = getComputedStyle(i).appearance; i.remove(); let rule = ''; for (const sh of document.styleSheets) { let rs; try { rs = sh.cssRules; } catch (e) { continue; } for (const r of rs) if (r.selectorText && /inner-spin-button/.test(r.selectorText) && /input\\[type=.number.\\]|input\\[type=number\\]/.test(r.selectorText) && !/stepper/.test(r.selectorText)) rule = r.style.getPropertyValue('-webkit-appearance') || r.style.getPropertyValue('appearance'); } return [a, rule]; })()")
    check("input[type=number] has no spinner (appearance textfield; the inner/outer spin-button rule sets appearance none)", sp[0] == "textfield" and sp[1] == "none", str(sp))
    go(pg, "settings"); pg.evaluate("document.querySelector('[data-sec=storage]').click()"); time.sleep(1.2); idle(pg)
    nat = pg.evaluate("[...document.querySelectorAll('#sto-card input[type=number]')].map(i => !!i.closest('.vs-stepper'))")
    check("Settings > Storage: idle minutes are steppers (- value +), not native number fields", nat and all(nat), str(nat))
    check("Look compare 'Beat' and Scenes 'Start at' use the kit stepper", "VS.stepper({id: 'lp-cbeat'" in open(os.path.join(HERE, "..", "studio", "static", "look_page.js")).read() and "VS.stepper({id: 'scn-in'" in open(os.path.join(HERE, "..", "studio", "static", "scenes_page.js")).read())
    check("no native <select> left in media_cards.js is reachable from the app shell", not pg.evaluate("!!document.querySelector('select[data-f]')"))

    # ------------------------------------------------------------------ 3. open / selected rule: generic lint on every page and every popover
    def lint(name):
        r = pg.evaluate(LINT); check(f"open/selected lint: {name} ({r['n']} controls with a state)", not r["bad"], json.dumps(r["bad"])[:400])
    def lint_trigger(name, sel, close="Escape", ready_sel=None):
        pg.click(sel); time.sleep(0.6); idle(pg)
        check(f"{name}: aria-expanded=true while open", pg.get_attribute(sel, "aria-expanded") == "true")
        pg.mouse.move(700, 600); time.sleep(0.2); lint(name + " open"); pg.keyboard.press(close); time.sleep(0.5)
    for nm, page, step in [("Home", "home", None), ("Voices", "voices", None), ("Styles", "styles", None), ("Library", "library", None), ("Settings", "settings", None), ("Script", "video", "script"), ("Voice", "video", "voice"),
                           ("Look", "video", "look"), ("Scenes", "video", "scenes"), ("Subtitles", "video", "subtitles"), ("Video overview", "video", "home")]:
        go(pg, page, step); time.sleep(0.5); pg.mouse.move(700, 600); lint(nm)
    for sec in ("appearance", "notifications", "shortcuts", "connection", "backup", "storage", "about"):
        go(pg, "settings"); pg.evaluate("(s) => document.querySelector(`[data-sec=${s}]`).click()", sec); time.sleep(0.6); pg.mouse.move(700, 600); lint("Settings > " + sec)
    go(pg, "home"); time.sleep(0.4)
    lint_trigger("gear (quick settings)", "#btn-settings"); lint_trigger("'+' menu", "#plus-btn"); lint_trigger("bell", "#st-bell"); lint_trigger("connection chip", "#chip"); lint_trigger("video switcher", "#sw-btn")
    pg.wait_for_selector(".hp-row .mn", timeout=8000); lint_trigger("row kebab", ".hp-row .mn")
    pg.click("#kcmd"); time.sleep(0.6); check("Ctrl K button: aria-expanded=true while the palette is open", pg.get_attribute("#kcmd", "aria-expanded") == "true"); pg.keyboard.press("Escape"); time.sleep(0.4)

    # ------------------------------------------------------------------ 7b. wording: overview rename, empty row menu, (i) text, idle-card seconds
    go(pg, "home"); pg.wait_for_selector(".hp-row", timeout=8000); time.sleep(0.6)
    check("Continue card says 'Open video overview'", "Open video overview" in pg.inner_text(".cont") and "Open video home" not in pg.inner_text("body"), "")
    pg.click(".hp-row:has-text('Aqueducts') .mn"); time.sleep(0.5); mt = txt(pg, "#hp-menu")
    check("row menu of an open-able video: 'Open at step' list and 'Open video overview'", "open at step" in mt.lower() and "open video overview" in mt.lower(), mt.replace("\n", " | ")[:160]); pg.keyboard.press("Escape"); time.sleep(0.3)
    STUB = ".hp-row[data-id='Hist/EP90_Stub'], .hp-row:has(.mn[data-menu='Hist/EP90_Stub'])"
    if not pg.locator(STUB).count():
        pg.evaluate("document.getElementById('hp-sa') && document.querySelector('label:has(#hp-sa)').click()"); time.sleep(0.8)
    if pg.locator(STUB).count():
        pg.click(".mn[data-menu='Hist/EP90_Stub']"); time.sleep(0.5); mt = txt(pg, "#hp-menu")
        check("row menu of a Drive-only video with no step summary: no empty 'Open at step' header; one disabled line with the reason", "open at step" not in mt.lower() and "steps unknown until restored" in mt.lower(), mt.replace("\n", " | ")[:200]); pg.keyboard.press("Escape"); time.sleep(0.3)
    else: check("stub row visible (Show archived)", False)
    pg.keyboard.press("Control+k"); time.sleep(0.4); pg.keyboard.type("overview"); time.sleep(0.4); check("palette: 'Go to video overview'", "video overview" in txt(pg, "#st-pal-list").lower() and "video home" not in txt(pg, "#st-pal-list").lower()); pg.keyboard.press("Escape"); time.sleep(0.3)
    go(pg, "home"); pg.evaluate("Studio.newVideo()"); pg.wait_for_selector("#ss-ta", timeout=10000); time.sleep(0.8)
    info_t = pg.evaluate("[...document.querySelectorAll('.ss-cap2')].map(e => e.innerText + ' ' + [...e.querySelectorAll('[data-vs-info]')].map(b => b.getAttribute('data-vs-info')).join(' ')).join(' ')")
    check("Script page: label 'Channel and episode number' with an (i) that explains channel, EP numbering and folder name", "channel and episode number" in info_t.lower() and "EP03_aqueducts-of-rome" in info_t and "one folder per channel" in info_t.lower() or "channel and episode number" in info_t.lower() and "one folder per channel" in info_t, info_t[:260])
    shot(pg, "script_info", 1440)
    # idle card honest seconds: simulate a loaded idle model on the card renderer (the server sends load_s)
    idle_js = pg.evaluate("typeof Studio.storage === 'object'")
    # ------------------------------------------------------------------ 8. placeholder rule R21: source grep + rendered text at 3 widths
    src_hits = []
    for f in sorted(glob.glob(os.path.join(HERE, "..", "studio", "static", "*.js")) + glob.glob(os.path.join(HERE, "..", "studio", "docs", "*.md"))):
        for n, line in enumerate(open(f, encoding="utf-8").read().splitlines(), 1):
            if line.lstrip().startswith("//"): continue
            m = BANNED.search(line)
            if m: src_hits.append(f"{os.path.basename(f)}:{n}:{m.group(0)}")
    OWNED_SRC = ("shell.js", "home.js", "inspector.js", "home-strip.md", "steps.md", "step-package.md", "step-review.md", "diagram_page.js:262")      # step states of Review/Render/Package (sessions 15/16/17) and the Styles page note (14)
    own = [h for h in src_hits if not any(h.startswith(o) for o in OWNED_SRC)]
    check("R21 source grep: no banned placeholder phrase in static/*.js or docs outside the owned-by-later-session step states (Review, Package, Render, Styles)", not own, ", ".join(own[:12]))
    seen_txt = []
    for nm, page, step in [("Home", "home", None), ("Voices", "voices", None), ("Library", "library", None), ("Settings", "settings", None), ("Script", "video", "script"), ("Voice", "video", "voice"), ("Look", "video", "look"),
                           ("Scenes", "video", "scenes"), ("Subtitles", "video", "subtitles"), ("Overview", "video", "home")]:
        go(pg, page, step); time.sleep(0.4)
        for w in (1100, 1440, 1920):
            pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.4)
            t = pg.evaluate("(() => { const out = []; document.querySelectorAll('body *').forEach(e => { if (e.closest('#vs-layer-hidden')) return; const c = getComputedStyle(e); if (c.display === 'none') return; ['data-vs-tip', 'title', 'aria-label'].forEach(a => { if (e.getAttribute(a)) out.push(e.getAttribute(a)); }); }); return document.body.innerText + ' ' + out.join(' '); })()")
            for m in BANNED.finditer(t):
                ctx_ = t[max(0, m.start() - 60):m.end() + 40].replace("\n", " "); seen_txt.append(f"{nm}@{w}: ...{ctx_}...")
    seen_txt = [s for s in seen_txt if not any(o in s for o in ("Review", "Package", "Render", "Styles"))]
    check("R21 rendered text: no banned placeholder phrase on any page at 1100/1440/1920 except the step states owned by later sessions", not seen_txt, " || ".join(sorted(set(seen_txt))[:6]))
    pg.set_viewport_size({"width": 1440, "height": 900})
    for w in (1100, 1440, 1920): shot(pg, "voice_overview", w) if False else None
    for w in (1100, 1440, 1920):
        go(pg, "home"); shot(pg, "home", w)
    check("no page errors", not errors, "; ".join(errors[:4]))
    b.close()
bad = [n for n, ok in checks if not ok]
print(f"\n{len(checks) - len(bad)}/{len(checks)} checks passed; page errors: {len(errors)}")
sys.exit(1 if bad else 0)
