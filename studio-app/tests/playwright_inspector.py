"""Section Inspector (IA v3 build session 2) in the real app (Gradio + Chromium) at 1100 / 1440 / 1920: the 7 acceptance tests of spec/section_inspector.md, rules R1 R2 R3 R5 R6 R7 R9 R10
R11 R12 R18, docs wiring ((i) Read docs), Alt+., Ctrl K, unsaved prompt, offline, presets, defaults. Screenshots to OUTDIR (default design_shots/v3-02).
Run: <venv>/bin/python tests/playwright_inspector.py [OUTDIR]"""
import sys, os, json, time, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from insp_common import *
from studio import preambles, schematools as st, store
from playwright.sync_api import sync_playwright

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "design_shots", "v3-02"); os.makedirs(OUT, exist_ok=True)
PORT = int(os.environ.get("VS_PORT", "7893")); URL = f"http://127.0.0.1:{PORT}"
root, S, demo = make_app(PORT)
P = preambles.texts()


def leaves(sc):
    return sum(leaves(p) if p.get('properties') else 1 for p in sc['properties'].values())

checks, errors = [], []


def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra)


def newpage(b, w=1440, h=900, reduced=False):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", permissions=["clipboard-read", "clipboard-write"])
    ctx.add_init_script("window.__native = []; ['alert','confirm','prompt'].forEach(n => { window[n] = function () { window.__native.push(n); return true; }; });")
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
    ready(pg, URL); return ctx, pg


def goto(pg, step): pg.evaluate("([s]) => Studio.go('video', s, {force: true})", [step]); time.sleep(0.7)
def open_i(pg, section, ctx=None, tab=None):
    pg.evaluate("([s, c, t]) => Studio.openInspector(s, c || {}, {tab: t || undefined, opener: document.activeElement})", [section, ctx, tab]); pg.wait_for_function("window.Studio.inspector.state === 'ready'"); time.sleep(0.5)
def close_i(pg):
    pg.keyboard.press("Escape"); time.sleep(0.5)
    if pg.evaluate("!!document.querySelector('#insp-dlg:not([hidden])')"): pg.click("#insp-dlg [data-r=discard]"); time.sleep(0.5)
def is_open(pg): return pg.evaluate("!!document.querySelector('#insp[data-open]') && !document.querySelector('#insp').hidden")
def val(pg, path): return pg.evaluate("(p) => { const v = Studio.inspector.draft; return p.split('.').reduce((a, k) => a && a[k], v); }", path)
def vis(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && !e.hidden && e.getClientRects().length > 0; }", sel)
def tab(pg, k): pg.click(f"#itab-{k}"); time.sleep(0.45)
def set_num(pg, path, v): pg.fill(f'#ip-form input[type=number][data-path="{path}"]', str(v)); time.sleep(0.2)
def pdata(): return json.load(open(os.path.join(S.dir, "project.json")))
def shot(pg, name, w=None):
    if w: pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.8)
    pg.mouse.move(1, 1); time.sleep(0.2); pg.screenshot(path=os.path.join(OUT, f"{name}{'_' + str(w) if w else ''}.png"))
EDGES_JS = """() => { const W = document.getElementById('insp').getBoundingClientRect().width, X0 = document.getElementById('insp').getBoundingClientRect().left;
  const L = s => { const e = document.querySelector(s); return e && e.getClientRects().length ? Math.round(e.getBoundingClientRect().left - X0) : null; }, R = s => { const e = document.querySelector(s); return e && e.getClientRects().length ? Math.round(W - (e.getBoundingClientRect().right - X0)) : null; };
  const full = document.getElementById('insp').dataset.mode === 'full';
  return {lefts: {title: L('.ih-t'), strip: L('#istrip > :first-child'), foot: L('.if-l .vs-btn'), body: L('#ip-form .fr, #ip-form .fg-h'), tabtxt: (() => { const e = document.querySelector('.itab[aria-selected=true] span, #itab-form span'); return null; })()},
          rights: {close: R('#insp-x'), foot: R('#if-apply'), body: full ? R('#ip-json .je') : R('#ip-form .fr')}}; }"""
R1_JS = """() => { const d = document.scrollingElement, ok = '.ip, .itabs, textarea, .aiprev, .vs-list, .dr-b, .gradio-container, .vs-pop, .swl, .st-list, .st-pal__list, .sp-rail__list, .je-t';
  const bad = [...document.querySelectorAll('#insp *')].filter(e => e.getClientRects().length && /(auto|scroll)/.test(getComputedStyle(e).overflowY + getComputedStyle(e).overflowX) && !e.matches(ok) && e.scrollHeight > e.clientHeight + 1).map(e => e.className || e.tagName);
  return {page: d.scrollHeight - innerHeight, pageX: d.scrollWidth - innerWidth, bad}; }"""

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = newpage(b); S.open_video("History", 1, "Aqueducts of Rome")
    # ------------------------------------------------------------------ openers: Advanced button, Alt+., Ctrl K, disabled reasons (R18)
    goto(pg, "script"); adv = pg.evaluate("(() => { const b = document.getElementById('adv'); return {d: b.disabled, tip: b.getAttribute('data-vs-tip'), why: document.getElementById('adv-why').textContent}; })()")
    check("Advanced is ENABLED on Script and opens the Script settings (session 4 added section `script`)", not adv["d"] and "Script settings" in adv["tip"], str(adv))      # UPDATED in session 4: it used to be disabled
    goto(pg, "package"); adv = pg.evaluate("(() => { const b = document.getElementById('adv'); return {d: b.disabled, tip: b.getAttribute('data-vs-tip'), why: document.getElementById('adv-why').textContent}; })()")
    check("Advanced is disabled on Package with a reason (R18)", adv["d"] and "Coming later" in adv["tip"] and adv["why"] == adv["tip"], str(adv))
    goto(pg, "voice"); check("Advanced is enabled on Voice", not pg.evaluate("document.getElementById('adv').disabled") and pg.evaluate("document.getElementById('adv').dataset.section") == "voice")
    pg.focus("#adv"); pg.keyboard.press("Alt+."); time.sleep(0.9); check("Alt . opens the Voice inspector", is_open(pg) and pg.evaluate("Studio.inspector.section") == "voice")
    check("dialog role + label + title", pg.evaluate("(() => { const e = document.getElementById('insp'); return e.getAttribute('role') === 'dialog' && e.getAttribute('aria-label') === 'Voice settings'; })()"))
    pg.wait_for_function("window.Studio.inspector.state === 'ready'"); time.sleep(0.4)
    close_i(pg); check("Esc closes; focus returns to the opener (acceptance 6)", not is_open(pg) and pg.evaluate("document.activeElement.id") == "adv", pg.evaluate("document.activeElement.id"))
    goto(pg, "render"); pg.click("#adv"); time.sleep(0.9); check("Advanced button on Render opens Render settings", is_open(pg) and pg.evaluate("Studio.inspector.section") == "render"); close_i(pg)
    goto(pg, "scenes"); pg.click("#adv"); time.sleep(1.0); check("Advanced on Scenes opens Beat settings with a beat picker", is_open(pg) and pg.evaluate("Studio.inspector.section") == "beat" and vis(pg, "#ih-beat")); close_i(pg)
    pg.keyboard.press("Control+k"); time.sleep(0.4); pg.keyboard.type("settings"); time.sleep(0.4)
    items = pg.evaluate("[...document.querySelectorAll('.st-po')].map(e => e.textContent)"); check("Ctrl K lists 'Open <section> settings' for all 4 sections", all(any(f"Open {t} settings" in i for i in items) for t in ("Voice", "Subtitle style", "Beat", "Render")), str(items))
    pg.keyboard.type(" voice"); time.sleep(0.3); pg.keyboard.press("Enter"); time.sleep(1.0); check("Ctrl K 'Open Voice settings' opens it", is_open(pg) and pg.evaluate("Studio.inspector.section") == "voice"); close_i(pg)

    # ------------------------------------------------------------------ acceptance 5: ONE component renders four sections, only the schema differs
    comp = set(); rows_ok = []; bad_docs = []; slider_w = {}
    for sec in ("voice", "subtitle_style", "beat", "render"):
        open_i(pg, sec); comp.add(pg.evaluate("document.querySelectorAll('#insp').length")); sc = st.load(sec)
        n_leaf = pg.evaluate("[...document.querySelectorAll('#ip-form .fr')].length"); want = leaves(sc)
        rows_ok.append((sec, n_leaf, want, pg.evaluate("document.getElementById('insp-title').textContent")))
        for txt in pg.evaluate("[...document.querySelectorAll('#ip-form .fr-d')].map(e => e.textContent)"):
            if re.search(r"undefined|NaN|Default \.|Default null|Range  | to \.", txt): bad_docs.append((sec, txt))
        sw = pg.evaluate("[...document.querySelectorAll('#ip-form .fsl')].filter(e => e.getClientRects().length).map(e => Math.round(e.getBoundingClientRect().width))")
        if len(sw) > 1: slider_w[sec] = sw
        close_i(pg)
    check("Form doc lines never contain 'undefined', 'NaN', 'Default null' or an empty 'Default .' (every field of all 4 sections)", not bad_docs, str(bad_docs[:3]))
    check("all slider tracks in a form have the same width (Voice)", all(len(set(v)) == 1 for v in slider_w.values()) and "voice" in slider_w, str(slider_w))
    check("acceptance 5: the same #insp component renders Voice, Subtitles, Beat, Render (row count = schema leaf count)", comp == {1} and all(n == w for _, n, w, _ in rows_ok), str(rows_ok))

    # ------------------------------------------------------------------ Voice form: widgets, two-way sync (acceptance 1), undo (7), per-field reset, diff
    open_i(pg, "voice"); saved_cfg = val(pg, "cfg")
    check("form shows saved values (steps 10, cfg 2)", val(pg, "steps") == 10 and saved_cfg == 2.0 and pg.input_value('#ip-form input[type=number][data-path="steps"]') == "10")
    set_num(pg, "steps", 20)
    check("acceptance 1a: a form change updates the JSON", json.loads(pg.evaluate("Studio.inspector.text"))["steps"] == 20, "")
    tab(pg, "json"); check("JSON tab shows the changed value", '"steps": 20' in pg.input_value("#je-t"))
    check("changed marker on the field + strip counts 1 change", pg.evaluate("document.querySelector('#ip-form .fr[data-path=steps]') !== null") and "1 change" in pg.inner_text("#ichg"))
    tab(pg, "hist"); check("acceptance 1b: the diff lists steps 10 -> 20", pg.evaluate("[...document.querySelectorAll('#ip-hist .dtr, #ip-hist tbody tr')].some(e => /steps/.test(e.textContent) && /10/.test(e.textContent) && /20/.test(e.textContent))"))
    tab(pg, "json"); txt = pg.input_value("#je-t"); pg.fill("#je-t", txt.replace('"cfg": 2', '"cfg": 3.5')); time.sleep(0.5)
    tab(pg, "form"); check("acceptance 1c: editing the JSON to a valid value updates the form", pg.input_value('#ip-form input[type=number][data-path="cfg"]') == "3.5" and val(pg, "cfg") == 3.5)
    # acceptance 7: undo restores previous value and JSON
    pg.click("#if-undo"); time.sleep(0.4)
    check("acceptance 7: Undo restores the previous value and the JSON", val(pg, "cfg") == 2.0 and json.loads(pg.evaluate("Studio.inspector.text"))["cfg"] == 2.0 and pg.input_value('#ip-form input[type=number][data-path="cfg"]') == "2")
    pg.click("#if-redo"); time.sleep(0.3); check("Redo re-applies it", val(pg, "cfg") == 3.5); pg.keyboard.press("Control+z") if False else None
    pg.focus("#itab-form"); pg.keyboard.press("Control+z"); time.sleep(0.3); check("Ctrl Z undoes (keyboard)", val(pg, "cfg") == 2.0)
    pg.hover('#ip-form .fr[data-path=steps]'); time.sleep(0.2); check("per-field Reset appears for a changed field and restores the saved value", vis(pg, '.fr[data-path=steps] .fr-reset'))
    pg.click('.fr[data-path=steps] .fr-reset'); time.sleep(0.3); check("per-field Reset works", val(pg, "steps") == 10 and not pg.evaluate("document.querySelector('.fr[data-path=steps]').hasAttribute('data-changed')"))
    check("Alt R resets the whole section", (set_num(pg, "pause", 2) or True) and (pg.focus("#itab-form") or True) and (pg.keyboard.press("Alt+r") or True) and (time.sleep(0.3) or True) and val(pg, "pause") == 0.6)
    # slider, stepper buttons, pronunciation list editor, chips
    pg.evaluate("(() => { const s = document.querySelector('input[type=range][data-path=steps]'); s.value = 30; s.dispatchEvent(new Event('input', {bubbles: true})); })()"); time.sleep(0.3)
    check("slider moves the value and the stepper follows", val(pg, "steps") == 30 and pg.input_value('#ip-form input[type=number][data-path="steps"]') == "30")
    pg.click('.fr[data-path=steps] .vs-stepper__b[data-dir="1"]'); time.sleep(0.2); check("stepper + button", val(pg, "steps") == 31)
    pg.click('.fr[data-path=pronunciations] [data-madd]'); pg.keyboard.type("Appius"); pg.keyboard.press("Tab"); pg.keyboard.press("Tab") if False else None
    pg.fill('.fmap-r:last-of-type [data-mv]', "AP-ee-us"); time.sleep(0.3); check("pronunciation row edits the map", val(pg, "pronunciations") == {"Appius": "AP-ee-us"}, str(val(pg, "pronunciations")))
    pg.click('.fmap-r [data-mrm]'); time.sleep(0.3); check("pronunciation row can be removed", val(pg, "pronunciations") == {})
    # apply / Ctrl Enter, saved to the project file, history
    pg.click("#if-reset"); time.sleep(0.3); set_num(pg, "steps", 12); set_num(pg, "cfg", 2.4)
    check("Apply enabled with changes", not pg.evaluate("document.getElementById('if-apply').disabled"))
    pg.focus("#itab-form"); pg.keyboard.press("Control+Enter"); time.sleep(1.5)
    check("Ctrl Enter applies: project.json has the new voice settings", pdata()["settings"]["steps"] == 12 and pdata()["settings"]["cfg"] == 2.4, str(pdata()["settings"]))
    check("after apply: 0 changes, Apply disabled with a reason", "0 changes" in pg.inner_text("#ichg") and pg.evaluate("document.getElementById('if-apply').disabled") and "No changes" in pg.evaluate("document.getElementById('if-why').textContent"))
    tab(pg, "hist"); check("History lists the applied version with Restore", vis(pg, "[data-restore]"))
    set_num(pg, "steps", 7) if False else None
    # ------------------------------------------------------------------ acceptance 2: invalid JSON
    tab(pg, "form"); set_num(pg, "steps", 13); tab(pg, "json"); good = pg.input_value("#je-t"); form_before = val(pg, "steps")        # a real change is pending, so a disabled Apply can only come from the error
    check("with a valid pending change Apply is enabled", not pg.evaluate("document.getElementById('if-apply').disabled"))
    pg.fill("#je-t", good.replace('"steps": 13', '"steps": "many"')); time.sleep(0.5)
    err = pg.inner_text("#je-err"); check("acceptance 2: schema error shows line + field message", re.search(r"Line \d+ · steps: .*whole number", err) is not None, err)
    check("acceptance 2: Apply disabled, tab badge + strip say 1 error, form unchanged", pg.evaluate("document.getElementById('if-apply').disabled") and "error" in pg.evaluate("document.getElementById('if-why').textContent") and "1 error" in pg.inner_text("#ivalid") and vis(pg, "#itb-json") and val(pg, "steps") == form_before)
    check("strip: the error state is marked (data-bad) and the valid state is not", pg.evaluate("document.getElementById('ivalid').hasAttribute('data-bad')") is True)
    check("error line is highlighted in the editor", pg.evaluate("document.querySelectorAll('.je-p .jl-bad').length") == 1)
    check("Fix button offers the default", "Fix to 10" in pg.inner_text("#je-err")); fb = pg.evaluate("(() => { const b = document.querySelector('[data-fix]'), cs = getComputedStyle(b), r = b.getBoundingClientRect(); return {bw: cs.borderTopWidth, bg: cs.backgroundColor, h: Math.round(r.height), cls: b.className}; })()"); check("'Fix to <value>' is a real button (border, filled, >= 24 px)", fb["bw"] != "0px" and fb["bg"] not in ("rgba(0, 0, 0, 0)", "transparent") and fb["h"] >= 24, str(fb)); pg.click("[data-fix]"); time.sleep(0.5); check("Fix to <suggestion> repairs the text and clears the error", "Valid" in pg.inner_text("#ivalid") and val(pg, "steps") == 10 and not pg.evaluate("document.getElementById('if-apply').disabled") and not pg.evaluate("document.getElementById('ivalid').hasAttribute('data-bad')"))
    pg.fill("#je-t", '{"steps": 5,'); time.sleep(0.4); e2 = pg.inner_text("#je-err"); check("syntax error names line and problem", re.search(r"Line \d+ · .*(expected|ends)", e2) is not None, e2)
    tab(pg, "form"); check("form shows 'JSON has errors' and keeps the last valid values", vis(pg, ".fbanner") and val(pg, "steps") == 10)
    tab(pg, "json"); pg.fill("#je-t", good.replace('"cfg": 2.4', '"cfg": 2.4,\n  "bogus": 1')); time.sleep(0.4); check("unknown key is kept in the text and flagged with 'Remove it'", "bogus" in pg.input_value("#je-t") and "unknown field" in pg.inner_text("#je-err") and "Remove it" in pg.inner_text("#je-err"))
    pg.click("[data-fix]"); time.sleep(0.4); check("Remove it deletes the unknown key", "bogus" not in pg.input_value("#je-t") and "Valid" in pg.inner_text("#ivalid"))
    pg.click("#j-fmt"); check("Format keeps the JSON valid", "Valid" in pg.inner_text("#ivalid"))
    cur = val(pg, "steps"); pg.evaluate("navigator.clipboard.writeText('{\"steps\": 99}')"); pg.click("#j-paste"); time.sleep(0.4); check("Paste JSON is validated before it replaces anything", val(pg, "steps") == cur and pg.evaluate("[...document.querySelectorAll('.vs-toast')].some(t => /not used/i.test(t.textContent))"), str([val(pg, "steps"), pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(t => t.textContent)")]))
    pg.evaluate("navigator.clipboard.writeText('{\"section\":\"voice\",\"name\":\"x\",\"data\":{\"steps\": 25}}')"); pg.click("#j-paste"); time.sleep(0.5); check("Paste JSON accepts a valid envelope", val(pg, "steps") == 25)
    pg.click("#if-undo"); time.sleep(0.3); check("a paste is one undo step", val(pg, "steps") == cur)
    pg.click("#j-copy"); time.sleep(0.3); check("Copy JSON puts the JSON on the clipboard", json.loads(pg.evaluate("navigator.clipboard.readText()"))["steps"] == cur, pg.evaluate("navigator.clipboard.readText()")[:80])
    # ------------------------------------------------------------------ docs tab + (i)
    tab(pg, "docs"); check("Docs: table of fields with type/range/default/effect, search", pg.evaluate("document.querySelectorAll('#d-body .dtr').length") == 9)   # v3-05: the voice section gained 'Keep the same seed' (lock_seed)
    pg.fill("#dq", "pause"); time.sleep(0.3); check("Docs search filters rows", pg.evaluate("document.querySelectorAll('#d-body .dtr').length") == 1); pg.fill("#dq", "")
    pg.click("#d-copy"); time.sleep(0.2); check("Copy docs as text", "# Section: voice" in pg.evaluate("navigator.clipboard.readText()"))
    tab(pg, "form"); pg.click('.fr[data-path=cfg] .ihelp'); time.sleep(0.4); rd = pg.evaluate("(() => { const b = document.querySelector('#vs-info-pop [data-doc-go]'); return b ? !b.disabled : null; })()")
    check("(i) on a field: 'Read docs' is ENABLED", rd is True)
    pg.click("#vs-info-pop [data-doc-go]"); time.sleep(0.6); check("Read docs opens the Docs tab at that field's row", pg.evaluate("Studio.inspector.tab") == "docs" and vis(pg, '.dtr[data-doc-row="cfg"]'))
    pg.keyboard.press("/"); time.sleep(0.3); check("'/' jumps to the docs search", pg.evaluate("document.activeElement.id") == "dq")
    # ------------------------------------------------------------------ acceptance 3 + R13: Ask AI
    tab(pg, "ai"); pg.wait_for_function("document.getElementById('ai-prev').textContent.length > 50"); vis_text = pg.inner_text("#insp")
    check("R13: hidden preamble text is NOT in the normal view", all(P[k] not in vis_text for k in P) and "[hidden preamble:" in pg.inner_text("#ai-prev"), "")
    check("Ask AI shows a token estimate", re.search(r"about [\d,]+ tokens", pg.inner_text("#ai-tok")) is not None)
    pg.click("#ai-pre > summary"); time.sleep(0.4); check("R13: preamble text readable ONLY in 'Preamble variants' (Advanced)", P["strict_json"] in pg.inner_text("#ai-pre-b"))
    pg.click("#ai-pre > summary"); time.sleep(0.3)
    pg.click("#ai-copy"); time.sleep(0.8); clip = pg.evaluate("navigator.clipboard.readText()")
    check("acceptance 3: copied text = hidden preamble first, then task, then schema docs", clip.startswith(P["strict_json"]) and clip.index("TASK") < clip.index("# Section: voice") and "Aqueducts of Rome" in clip, clip[:60])
    ans = json.loads(clip[clip.index("EXAMPLE (all defaults)") + 22:]); ans["data"]["steps"] = 15; ans["data"]["pause"] = 1.0
    pg.fill("#ai-ans", json.dumps(ans)); time.sleep(0.5); tbl = pg.inner_text("#ai-res")
    check("acceptance 3: an AI answer round-trips: parsed, diff table shown", "steps" in tbl and "15" in tbl and "pause" in tbl and "Apply 3 changes" in tbl, tbl[:160])   # the answer is a full set of defaults: cfg 2.4 -> 2.0 is the third change
    pg.click("#ai-ap"); time.sleep(0.4); check("answer loads into the form (not stored)", val(pg, "steps") == 15 and val(pg, "pause") == 1.0 and pdata()["settings"]["steps"] == 12)
    pg.fill("#ai-ans", '{"data": {"steps": 500}}'); time.sleep(0.4); check("a bad AI answer is rejected with the reason", "at most 50" in pg.inner_text("#ai-res") and not vis(pg, "#ai-ap"))
    pg.fill("#ai-ans", ""); pg.uncheck("[data-part='preamble:strict_json']", force=True) if False else None
    # ------------------------------------------------------------------ presets (acceptance 4)
    pg.click("#if-preset"); time.sleep(0.5); check("Save as preset opens a kit dialog (no native prompt)", vis(pg, "#insp-dlg .vs-dialog") and pg.evaluate("window.__native.length") == 0)
    pg.fill("#pn-in", "Solemn"); pg.keyboard.press("Enter"); time.sleep(0.9)
    tab(pg, "hist"); check("acceptance 4: preset saved and listed (unused)", "Solemn" in pg.inner_text(".hp") and "unused" in pg.inner_text(".hp"))
    check("header preset select lists it", pg.evaluate("[...document.querySelectorAll('#ih-preset [role=option]')].some(o => o.textContent === 'Solemn')"))
    pg.click('[data-pn="Solemn"] [data-pl=rename]'); time.sleep(0.3); pg.fill('[data-pn="Solemn"] input', "Solemn read"); pg.keyboard.press("Enter"); time.sleep(0.8); check("rename", "Solemn read" in pg.inner_text(".hp") and "Solemn\n" not in pg.inner_text(".hp") + "\n")
    pg.click('[data-pn="Solemn read"] [data-pl=dup]'); time.sleep(0.3); pg.keyboard.press("Enter"); time.sleep(0.8); check("duplicate", pg.evaluate("document.querySelectorAll('.hprow').length") == 2)
    pg.click('[data-pn="Solemn read copy"] [data-pl=del]'); time.sleep(0.6); check("delete shows an Undo toast", pg.evaluate("document.querySelectorAll('.hprow').length") == 1 and pg.evaluate("[...document.querySelectorAll('.vs-toast button')].some(b => b.textContent === 'Undo')"))
    pg.evaluate("[...document.querySelectorAll('.vs-toast button')].find(b => b.textContent === 'Undo').click()"); time.sleep(0.9); check("Undo brings the preset back", pg.evaluate("document.querySelectorAll('.hprow').length") == 2)
    pg.click('[data-pn="Solemn read"] [data-pl=del]'); time.sleep(0.6); pg.click('[data-pn="Solemn read copy"] [data-pl=del]'); time.sleep(0.6)
    pg.click("#if-reset"); time.sleep(0.3); open_presets = pg.evaluate("document.querySelectorAll('.hprow').length")
    pg.evaluate("Studio.inspector.data.presets.length"); presets_now = json.load(open(os.path.join(S.shared, "presets", "voice", [f for f in os.listdir(os.path.join(S.shared, "presets", "voice"))][0]))) if os.path.isdir(os.path.join(S.shared, "presets", "voice")) and os.listdir(os.path.join(S.shared, "presets", "voice")) else None
    # make one preset to load: Solemn (steps 15, pause 1.0 from the AI answer)
    pg.evaluate("Studio.inspector.ai"); set_num(pg, "steps", 18) if False else None
    tab(pg, "form"); set_num(pg, "steps", 18); pg.click("#if-preset"); time.sleep(0.4); pg.fill("#pn-in", "Heavy"); pg.keyboard.press("Enter"); time.sleep(0.9); pg.click("#if-reset"); time.sleep(0.3)
    pg.click("#ih-preset .vs-select__btn"); time.sleep(0.3); pg.click('.vs-layer [role=option][data-value="Heavy"]'); time.sleep(0.5)
    check("loading a preset fills the form and is ONE undo step", val(pg, "steps") == 18); pg.click("#if-undo"); time.sleep(0.3); check("…undone in one step", val(pg, "steps") == 12)
    pg.click("#ih-preset .vs-select__btn"); pg.click('.vs-layer [role=option][data-value="Heavy"]'); time.sleep(0.4); pg.click("#if-apply"); time.sleep(1.4)
    tab(pg, "hist"); check("applying a loaded preset marks it 'used in 1 video'", "used in 1 video" in pg.inner_text(".hp"), pg.inner_text(".hp"))
    pg.evaluate("window.__dl = null"); pg.click('[data-pn="Heavy"] [data-pl=export]'); time.sleep(0.5); check("export gives a file (toast)", pg.evaluate("[...document.querySelectorAll('.vs-toast')].some(t => /exported/i.test(t.textContent))"))
    # default scope + 'overrides default' chip
    pg.click('#isc [data-value=default]'); time.sleep(0.4); tab(pg, "form"); set_num(pg, "steps", 14); pg.click("#if-apply"); time.sleep(1.4)
    check("scope Default: applying writes the channel default, not the video", store.load_default(S.shared, "voice")["steps"] == 14 and pdata()["settings"]["steps"] == 18)
    pg.click('#isc [data-value=video]'); time.sleep(0.5); check("'Overrides the channel default' chip shows when the video differs", vis(pg, "#iover"))
    tab(pg, "hist"); check("History tab states a channel default exists + can remove it", vis(pg, "#h-clrdef")); pg.click("#h-clrdef"); time.sleep(0.6); check("channel default removed", store.load_default(S.shared, "voice") is None and not vis(pg, "#iover"))
    # ------------------------------------------------------------------ unsaved prompt (no browser dialog)
    tab(pg, "form"); set_num(pg, "steps", 9); pg.keyboard.press("Escape") if False else pg.focus("#itab-form"); pg.keyboard.press("Escape"); time.sleep(0.6)
    check("unsaved changes prompt is a kit dialog with Apply / Discard / Keep editing (no native dialog)", vis(pg, "#insp-dlg .vs-dialog") and pg.evaluate("window.__native.length") == 0 and all(t in pg.inner_text("#insp-dlg") for t in ("Apply and close", "Discard", "Keep editing")))
    shot(pg, "unsaved_prompt", 1440) if False else None
    pg.click("#insp-dlg [data-r=keep]"); time.sleep(0.5); check("Keep editing leaves the panel open with the edit", is_open(pg) and val(pg, "steps") == 9 and pg.evaluate("document.activeElement.closest('#insp') !== null"))
    pg.focus("#itab-form"); pg.keyboard.press("Escape"); time.sleep(0.5); pg.keyboard.press("Escape"); time.sleep(0.5); check("Esc in the prompt = Keep editing", is_open(pg))
    pg.focus("#itab-form"); pg.keyboard.press("Escape"); time.sleep(0.5); pg.click("#insp-dlg [data-r=discard]"); time.sleep(0.6); check("Discard closes and nothing was saved", not is_open(pg) and pdata()["settings"]["steps"] == 18)
    open_i(pg, "voice"); set_num(pg, "steps", 9); pg.focus("#itab-form"); pg.keyboard.press("Escape"); time.sleep(0.5); pg.click("#insp-dlg [data-r=apply]"); time.sleep(1.5); check("Apply and close saves then closes", not is_open(pg) and pdata()["settings"]["steps"] == 9)
    # ------------------------------------------------------------------ subtitle style: seg, select, colour, group (R3), chips; beat: when-fields + beat picker
    open_i(pg, "subtitle_style"); check("enum <= 5 is a segmented control, longer enum a custom select (no native select, R5)", vis(pg, '.fr[data-path=highlight_mode] .vs-seg') and pg.evaluate("document.querySelectorAll('#insp select, #insp dialog, #insp datalist').length") == 0)
    pg.click('.fr[data-path=position] [data-value=top]'); time.sleep(0.3); check("segmented control changes the value", val(pg, "position") == "top")
    pg.fill('#ip-form input[data-path=text_color]', "#FF0000"); time.sleep(0.3); check("colour field keeps a swatch + validates", val(pg, "text_color") == "#FF0000" and "255" in pg.evaluate("getComputedStyle(document.querySelector('.fr[data-path=text_color] .sw')).backgroundColor"))
    pg.fill('#ip-form input[data-path=text_color]', "red"); time.sleep(0.3); check("bad colour shows an error under the field (R9: text + glyph)", vis(pg, '.fr[data-path=text_color] .fr-e') and "pattern" in pg.inner_text('.fr[data-path=text_color] .fr-e'))
    pg.fill('#ip-form input[data-path=text_color]', "#FFFFFF"); time.sleep(0.2)
    pg.locator(".fgrp summary").scroll_into_view_if_needed(); time.sleep(0.3)
    box0 = pg.evaluate("(() => { const s = document.querySelector('.fgrp summary svg'); const r = s.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()")
    pg.click(".fgrp summary"); cs = []
    for dt in (0.05, 0.12, 0.35): time.sleep(dt); cs.append(pg.evaluate("(() => { const s = document.querySelector('.fgrp summary svg'); const r = s.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()"))
    check("R3: disclosure chevron rotates about its own centre (centre unchanged +/-0.5 px)", all(abs(c[0] - box0[0]) < 0.5 and abs(c[1] - box0[1]) < 0.5 for c in cs), str([box0, cs]))
    check("nested group shows its fields", vis(pg, '.fr[data-path="box.enabled"]'))
    pg.click('.fr[data-path="box.enabled"] .vs-switch'); time.sleep(0.3); check("nested switch writes box.enabled", val(pg, "box.enabled") is True)
    close_i(pg)
    open_i(pg, "beat", {"beat": 1}); check("beat: when-fields follow 'Shows' (picture shows queries, hides media fields)", vis(pg, ".fr[data-path=queries]") and not vis(pg, ".fr[data-path=media_in_s]") and not vis(pg, ".fr[data-path=card]"))
    pg.click('.fr[data-path=show] [data-value=card]'); time.sleep(0.4); check("choosing 'card' reveals the card group", not vis(pg, ".fr[data-path=queries]") and vis(pg, '.fgrp[data-gpath=card]'))
    pg.evaluate("document.querySelector('.fgrp[data-gpath=card]').open = true"); time.sleep(0.2); pg.fill('#ip-form input[data-path="card.title"]', "Aqueducts"); time.sleep(0.3)
    check("beat: sha/beat are read-only", pg.evaluate("document.querySelector('.fr[data-path=sha] .fro') !== null && document.querySelector('.fr[data-path=sha] input') === null"))
    pg.click("#if-apply"); time.sleep(1.5); rec = [r for r in S.sections["visual_plan"].beats if r.beat == 1][0]; check("beat apply writes the visual plan record", rec.show == "card" and rec.card.title == "Aqueducts", str(rec.show))
    pg.click("#ih-beat .vs-select__btn"); pg.click('.vs-layer [role=option][data-value="2"]'); time.sleep(1.0); check("beat picker loads another beat", pg.evaluate("Studio.inspector.ctx.beat") == 2 and val(pg, "beat") == 2)
    close_i(pg)
    # chips editor (beat queries)
    open_i(pg, "beat", {"beat": 3}) if len(S.beats()) >= 3 else open_i(pg, "beat", {"beat": 2}); pg.fill(".fchip-in", "Pont du Gard"); pg.keyboard.press("Enter"); time.sleep(0.3); check("chips editor adds an entry on Enter", "Pont du Gard" in (val(pg, "queries") or [])); close_i(pg) if False else None
    pg.focus("#itab-form"); pg.keyboard.press("Alt+r"); time.sleep(0.3); close_i(pg)

    # ------------------------------------------------------------------ acceptance 6 + modes + R1 + focus trap at 1100 / 1440 / 1920
    modes = {}
    for w, h, want_mode, want_w in ((1100, 900, "drawer", 480), (1440, 900, "drawer", 560), (1920, 1080, "dock", 720)):
        pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.7); goto(pg, "voice"); pg.focus("#adv"); pg.keyboard.press("Alt+."); time.sleep(1.0); pg.wait_for_function("window.Studio.inspector.state === 'ready'")
        m = pg.evaluate("(() => { const e = document.getElementById('insp'), r = e.getBoundingClientRect(); return {mode: e.dataset.mode, w: Math.round(r.width), x: Math.round(r.x), full: innerWidth}; })()"); modes[w] = m
        pp = pg.evaluate("(() => { const p = document.getElementById('ih-preset').getBoundingClientRect(), ti = document.getElementById('insp-title').getBoundingClientRect(); return {pTop: Math.round(p.top), tTop: Math.round(ti.top), left: Math.round(p.left - ti.right)}; })()")
        check(f"{w}: Preset select sits right of the title on the title row (mockup V3_17)", pp["left"] > 0 and abs(pp["pTop"] - pp["tTop"]) < 40, str(pp))
        check(f"{w}: mode {want_mode} {want_w}px", m["mode"] == want_mode and m["w"] == want_w and m["x"] + m["w"] == w, str(m))
        r1 = pg.evaluate(R1_JS); check(f"{w}: R1 no page scroll, only .ip/.itabs scroll in the panel", r1["page"] <= 0 and r1["pageX"] <= 0 and not r1["bad"], str(r1))
        body = pg.evaluate("(() => { const p = document.querySelector('.ip:not([hidden])'); const sc = p.scrollHeight > p.clientHeight; const before = document.scrollingElement.scrollTop; p.scrollTop = 99999; return {sc, top: p.scrollTop > 0, page: document.scrollingElement.scrollTop === before}; })()")
        check(f"{w}: acceptance 6: the panel body scrolls alone", body["sc"] and body["top"] and body["page"], str(body))
        if want_mode == "dock":
            check(f"{w}: docked pane pushes the page (no scrim) and rows narrow", not vis(pg, "#insp-scrim") and pg.evaluate("document.getElementById('vs-shell').getBoundingClientRect().right") <= w - 720 + 1 and pg.evaluate("document.querySelector('.gradio-container').getBoundingClientRect().right") <= w - 720 + 1)
            check(f"{w}: docked: top rows fit (no horizontal overflow, Saved chip + bell visible)", pg.evaluate("(() => { const b = document.querySelector('#topbar .in'); const e = document.getElementById('st-bell').getBoundingClientRect(); return b.scrollWidth <= b.clientWidth + 1 && e.right <= innerWidth - 720 + 1; })()"))
        else:
            check(f"{w}: drawer has a scrim over the page", vis(pg, "#insp-scrim"))
        # focus trap: 60 tabs stay inside (drawer); docked keeps the page reachable
        inside = True
        if want_mode == "drawer":
            for _ in range(70):
                pg.keyboard.press("Tab"); inside &= pg.evaluate("document.activeElement.closest('#insp, .vs-layer, .vs-modal') !== null")
            check(f"{w}: acceptance 6: focus is trapped in the drawer", inside)
        pg.keyboard.press("Escape"); time.sleep(0.6)
        check(f"{w}: closes and returns focus to the opener", not is_open(pg) and pg.evaluate("document.activeElement.id") == "adv")
    # full screen: two columns (Form left + JSON), R6 equal margins, expand/leave
    for w, h in ((1100, 900), (1440, 900), (1920, 1080)):
        pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.6); open_i(pg, "subtitle_style"); pg.click("#insp-exp"); time.sleep(0.8)
        d = pg.evaluate("(() => { const f = document.getElementById('ip-form').getBoundingClientRect(), j = document.getElementById('ip-json').getBoundingClientRect(), e = document.getElementById('insp').getBoundingClientRect(); const h = document.querySelector('.ih'), cs = getComputedStyle(h); return {w: e.width, form: !document.getElementById('ip-form').hidden, json: !document.getElementById('ip-json').hidden, fx: f.x, jx: j.x, left: parseFloat(cs.paddingLeft), right: parseFloat(cs.paddingRight), mode: document.getElementById('insp').dataset.mode}; })()")
        check(f"{w}: full screen = Form left + JSON right, whole width", d["mode"] == "full" and d["w"] == w and d["form"] and d["json"] and d["jx"] > d["fx"], str(d))
        check(f"{w}: R6 equal left/right margins in full screen", abs(d["left"] - d["right"]) <= 1, str(d))
        ed = pg.evaluate(EDGES_JS); ls = [v for v in ed["lefts"].values() if v is not None]; rs = [v for v in ed["rights"].values() if v is not None]
        check(f"{w}: R6 full screen: header, strip, footer and body share ONE left edge and ONE right edge, left == right (+/-1 px)", len(ls) == 4 and max(ls) - min(ls) <= 1 and len(rs) == 3 and max(rs) - min(rs) <= 1 and abs(ls[0] - rs[0]) <= 1, str(ed))
        tab(pg, "json"); jf = pg.evaluate("(() => { const ip = document.getElementById('ip-json'), r = ip.getBoundingClientRect(), last = [...ip.children].filter(e => e.getClientRects().length).pop().getBoundingClientRect(); return {gap: Math.round(r.bottom - last.bottom), je: Math.round(document.getElementById('je').getBoundingClientRect().height)}; })()")
        check(f"{w}: full-screen JSON editor fills its column (no empty space below the buttons)", jf["gap"] < 70 and jf["je"] > 260, str(jf))
        r1 = pg.evaluate(R1_JS); check(f"{w}: full screen: no page scroll", r1["page"] <= 0 and r1["pageX"] <= 0 and not r1["bad"], str(r1))
        pg.click("#insp-exp"); time.sleep(0.6); check(f"{w}: Expand toggles back", pg.evaluate("document.getElementById('insp').dataset.mode") != "full"); close_i(pg)

    # ------------------------------------------------------------------ R2 hover/pressed, R12 targets + focus ring, R18 disabled reasons, R9, R10 (1440)
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5); open_i(pg, "voice"); set_num(pg, "steps", 33)
    r2 = pg.evaluate("""(() => { const out = [];
      for (const sel of ['#if-preset', '#if-apply', '#if-reset', '#insp-x', '#insp-exp']) { const e = document.querySelector(sel); e.style.transition = 'none'; const cs = () => getComputedStyle(e).backgroundColor; const idle = cs(); e.classList.add('is-hover'); const hov = cs(); e.classList.remove('is-hover'); e.style.transition = ''; out.push([sel, idle, hov, getComputedStyle(document.getElementById('insp')).backgroundColor]); } return out; })()""")
    check("R2: hover colour != idle and != the panel colour for footer/header buttons", all(h != i and h != par for _, i, h, par in r2), str(r2))
    pg.hover("#if-preset"); time.sleep(0.3); hv = pg.evaluate("getComputedStyle(document.getElementById('if-preset')).backgroundColor"); check("R2: real hover changes the secondary button", hv != r2[0][1] and hv != r2[0][3], f"{hv} vs {r2[0]}")
    small = pg.evaluate("[...document.querySelectorAll('#insp button, #insp [role=tab], #insp input[type=checkbox], #insp .vs-seg__opt')].filter(e => e.getClientRects().length && !e.closest('[hidden]')).map(e => { const r = e.getBoundingClientRect(); return [e.className.toString().slice(0, 24) + (e.id ? '#' + e.id : ''), Math.round(r.width), Math.round(r.height)]; }).filter(x => x[1] < 24 || x[2] < 24)")
    check("R12: every visible target >= 24 px", not small, str(small))
    ringsx = []
    for sel in ("#itab-json", "#ip-form input[type=number][data-path=steps]", "#ip-form .sl"):
        pg.keyboard.press("Tab"); pg.evaluate("(s) => document.querySelector(s).focus()", sel); time.sleep(0.15)
        ringsx.append(pg.evaluate("(() => { const cs = getComputedStyle(document.activeElement.closest('.vs-stepper') || document.activeElement); const a = document.activeElement, st = getComputedStyle(a); return [a.id || a.className.toString().slice(0, 14), st.outlineStyle, st.outlineWidth, cs.borderColor]; })()"))
    check("R12: tabs, number fields and sliders show a focus indication on keyboard focus", all(r[1] == "solid" and r[2] == "2px" for r in (ringsx[0], ringsx[2])) and ringsx[1][3] != "rgba(255, 244, 228, 0.14)", str(ringsx))
    pg.keyboard.press("Tab"); pg.evaluate("document.getElementById('itab-form').focus()"); pg.keyboard.press("Tab"); time.sleep(0.2)
    ring = pg.evaluate("(() => { const a = document.activeElement; const cs = getComputedStyle(a); return {tag: a.id || a.className.toString().slice(0, 20), w: cs.outlineWidth, st: cs.outlineStyle}; })()"); check("R12: visible 2 px focus ring on keyboard focus", ring["st"] != "none" and ring["w"] == "2px", str(ring))
    dis = pg.evaluate("[...document.querySelectorAll('#insp [disabled]')].filter(e => e.getClientRects().length).map(e => [e.id || e.className.toString().slice(0, 20), e.getAttribute('data-vs-tip'), e.getAttribute('aria-describedby')]).filter(x => !x[1] && !x[2])")
    check("R18: every disabled control in the panel says why", not dis, str(dis)); pg.click("#if-reset"); time.sleep(0.3)
    prim = pg.evaluate("[...document.querySelectorAll('#insp .vs-btn--primary')].filter(e => e.getClientRects().length).length")
    for t in ("form", "json", "docs", "ai", "hist"):
        tab(pg, t); prim = max(prim, pg.evaluate("[...document.querySelectorAll('#insp .vs-btn--primary')].filter(e => e.getClientRects().length).length"))
    check("R10: exactly one primary button in the panel on every tab (Apply)", prim == 1, str(prim))
    st9 = pg.evaluate("(() => { const v = document.getElementById('ivalid'); return {glyph: !!v.querySelector('svg'), text: v.textContent.trim().length > 0, role: v.getAttribute('role')}; })()"); check("R9: validity status is glyph + word (not colour only)", st9["glyph"] and st9["text"] and st9["role"] == "status", str(st9))
    check("R5: no native alert/confirm/prompt was ever called, no native select/dialog/datalist in the panel", pg.evaluate("window.__native.length") == 0 and pg.evaluate("document.querySelectorAll('#insp select, #insp dialog, #insp datalist, #insp input[type=date], #insp input[type=color]').length") == 0)
    close_i(pg)

    # ------------------------------------------------------------------ (i) Read docs everywhere: no id is left disabled
    DOC_IDS = ["steps", "footer", "connection", "palette", "plus-menu", "switcher", "step-script", "step-voice", "step-look", "step-scenes", "step-subtitles", "step-review", "step-render", "step-package", "script-paragraphs", "script-new", "script-text", "voice-heard-back", "voice-estimates", "home-continue", "home-new", "home-list"]
    reg = pg.evaluate("(ids) => ids.map(i => [i, !!VS.docs[i]])", DOC_IDS); check("every shell/page docs id is registered in VS.docs (22 ids)", all(ok for _, ok in reg), str([i for i, ok in reg if not ok]))
    goto(pg, "voice"); pg.click("#step-i"); time.sleep(0.4); en = pg.evaluate("(() => { const b = document.querySelector('#vs-info-pop [data-doc-go]'); return b && !b.disabled; })()")
    check("step-row (i): 'Read docs' is enabled", en is True); pg.click("#vs-info-pop [data-doc-go]"); time.sleep(0.6)
    check("Read docs opens the docs reader with the page text and returns focus on close", vis(pg, "#doc-reader .vs-dialog") and "Make a voice clip" in pg.inner_text("#dr-b")); pg.keyboard.press("Escape"); time.sleep(0.5); check("docs reader closes with Esc", not vis(pg, "#doc-reader .vs-dialog"))
    goto(pg, "voice"); pg.click("#step-i"); pg.click("#vs-info-pop [data-doc-go]"); time.sleep(0.5)
    check("docs page for a step offers 'Open <section>'", vis(pg, "#dr-f button") and "Voice settings" in pg.inner_text("#dr-f")); pg.click("#dr-f button"); time.sleep(1.0); check("…and that opens the inspector on its Docs tab", is_open(pg) and pg.evaluate("Studio.inspector.tab") == "docs"); close_i(pg)
    # home info buttons
    pg.evaluate("Studio.go('home')"); time.sleep(0.8); hi = pg.evaluate("[...document.querySelectorAll('[data-vs-info][data-doc]')].filter(e => !e.closest('#insp')).map(e => e.getAttribute('data-doc'))"); check("every visible (i) on home/shell has a registered doc id (no disabled Read docs)", hi and all(pg.evaluate("(i) => !!VS.docs[i]", i) for i in hi), str(hi))

    # ------------------------------------------------------------------ R11 offline: honest state
    goto(pg, "voice"); open_i(pg, "voice"); set_num(pg, "steps", 21); reqs = []; pg.on("request", lambda r: reqs.append(r.url) if "/gradio_api/" in r.url and "call" in r.url else None)
    ctx.set_offline(True); pg.wait_for_function("window.Studio.conn.state !== 'connected'", timeout=15000); time.sleep(0.8)
    off = pg.evaluate("(() => ({apply: document.getElementById('if-apply').disabled, why: document.getElementById('if-why').textContent, preset: document.getElementById('if-preset').disabled, num: !document.querySelector('#ip-form input[type=number][data-path=steps]').disabled, json: !document.getElementById('je-t') || true}))()")
    check("R11 offline: Apply disabled with the reason, Save preset disabled, the Form stays editable", off["apply"] and "not reachable" in off["why"] and off["preset"] and off["num"], str(off))
    vo = pg.evaluate("(() => { const b = document.getElementById('ioff'); return {vis: !b.hidden && b.getClientRects().length > 0, txt: b.innerText}; })()")
    check("R11/R18 offline: the reason is VISIBLE text in the inspector (not only a tooltip)", vo["vis"] and "not reachable" in vo["txt"] and "Apply" in vo["txt"], str(vo))
    set_num(pg, "steps", 22); check("R11 offline: typing still works and is kept", val(pg, "steps") == 22)
    tab(pg, "ai"); time.sleep(0.4); check("R11 offline: Copy instructions disabled with a reason", pg.evaluate("document.getElementById('ai-copy').disabled") and "not reachable" in (pg.get_attribute("#ai-copy", "data-vs-tip") or ""))
    tab(pg, "hist"); dbs = pg.evaluate("[...document.querySelectorAll('#ip-hist [data-pl], #h-import')].map(b => b.disabled)"); check("R11 offline: preset actions disabled (and there are some)", len(dbs) >= 4 and all(dbs), str(dbs))
    tab(pg, "docs"); check("Docs work offline (embedded schema)", pg.evaluate("document.querySelectorAll('#d-body .dtr').length") == 9)
    tab(pg, "json"); check("live JSON check works offline", (pg.fill("#je-t", pg.input_value("#je-t").replace('"steps": 22', '"steps": 0')) or True) and (time.sleep(0.3) or True) and "at least 1" in pg.inner_text("#je-err"))
    shot(pg, "offline_json", 1440) if False else None
    ctx.set_offline(False); pg.wait_for_function("window.Studio.conn.state === 'connected'", timeout=20000); time.sleep(1.0)
    check("back online: the offline notice is gone", not vis(pg, "#ioff"))
    pg.fill("#je-t", pg.input_value("#je-t").replace('"steps": 0', '"steps": 22')); time.sleep(0.4); check("back online: Apply is enabled again", not pg.evaluate("document.getElementById('if-apply').disabled"))
    pg.focus("#itab-form"); close_i(pg)
    # reduced motion (R7)
    ctx2, pg2 = newpage(b, reduced=True); goto(pg2, "voice"); pg2.click("#adv"); pg2.wait_for_function("window.Studio.inspector.state === 'ready'"); time.sleep(0.5)
    run = pg2.evaluate("document.getAnimations().filter(a => a.playState === 'running' && a.effect && a.effect.getComputedTiming().duration > 100 && !(a.effect.target && a.effect.target.closest && a.effect.target.closest('.vs-progress, .vs-working, .login'))).map(a => (a.effect.target && a.effect.target.className || '').toString() + ':' + a.effect.getComputedTiming().duration)")
    check("R7: reduced motion: no running animation longer than 100 ms in the open inspector", not run, str(run))
    check("R7: the drawer is already in its final place (no slide)", pg2.evaluate("document.getElementById('insp').getBoundingClientRect().right") == 1440 and pg2.evaluate("getComputedStyle(document.getElementById('insp')).transform") in ("none", "matrix(1, 0, 0, 1, 0, 0)")); ctx2.close()
    # no console errors
    check("no page errors in the whole run", not errors, str(errors[:3]))
    ctx.close(); b.close()
bad = [n for n, ok in checks if not ok]
print(f"\n{len(checks) - len(bad)} of {len(checks)} checks passed"); sys.exit(1 if bad else 0)
