"""Library + Settings pages (IA v3 build session 18) in the real app (Gradio + Chromium) at 1100 / 1440 / 1920: spec/library.md and spec/settings.md acceptance tests, rules R1 R2 R3 R4 R5 R6 R7 R9 R10
R11 R12 R18, Add files / duplicate / Use in a beat / delete confirmation, Settings prefs (server side, offline queue), connection panel, backup zip, reserved Storage card, the Inspector section app_prefs.
Screenshots to OUTDIR (default design_shots/v3-18). Run: /home/user/gvenv/bin/python tests/playwright_library_settings.py [OUTDIR]"""
import sys, os, json, time, re, zipfile, shutil, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from insp_common import *
import media_fixtures as F
from studio import library as L, shell_api as H, backup as B
from playwright.sync_api import sync_playwright

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "design_shots", "v3-18"); os.makedirs(OUT, exist_ok=True)
PORT = int(os.environ.get("VS_PORT", "7897")); URL = f"http://127.0.0.1:{PORT}"
root, S, demo = make_app(PORT)
SECRET = "contact-secret@example.invalid"; open(os.path.join(root, "settings.json"), "w").write(json.dumps({"wikimedia_contact": SECRET}))
src = tempfile.mkdtemp()
seed = [("Pont du Gard, three tiers", F.png(src, "a.png", "640x360"), dict(licence="CC0", source="Wikimedia Commons")),
        ("Aqua Claudia arches", F.png(src, "b.png", "600x340"), dict(licence="Public domain", source="Wikimedia Commons")),
        ("Aqueduct at dusk", F.jpg(src, "c.jpg", "500x300"), dict(licence="CC BY", source="Flickr", author="Ann Lee", title="Aqueduct at dusk", source_url="https://example.org/p/1")),
        ("Byzantine harbour", F.png(src, "d.png", "400x300"), dict(licence="AI-made", source="My own prompt", ai_tool="ai_flow")),
        ("Chorobates sketch", F.png(src, "e.png", "300x300"), dict(licence="Own", source="Own work")),
        ("Old book scan", F.webp(src, "f.webp", "320x180"), dict(licence="Other", source="A 1890 book", licence_note="Printed 1890, author died 1920")),
        ("Legion march", F.mp4(src, "k.mp4"), dict(licence="Own", source="Own work")), ("Water loop", F.gif(src, "g.gif"), dict(licence="Own", source="Own work"))]
for name, p, f in seed:
    L.add(S.shared, p, os.path.basename(p), dict(f, title=f.get("title") or name))
LONG = "L" * 80
checks, errors = [], []


def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra)


def newpage(b, w=1440, h=900, reduced=False, ctx_kw=None):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", permissions=["clipboard-read", "clipboard-write"], accept_downloads=True, **(ctx_kw or {}))
    ctx.add_init_script("window.__native = []; ['alert','confirm','prompt'].forEach(n => { window[n] = function () { window.__native.push(n); return true; }; });")
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
    ready(pg, URL); return ctx, pg


def go(pg, page, step=None): pg.evaluate("([p, s]) => Studio.go(p, s, {force: true})", [page, step]); time.sleep(0.9)
def vis(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && !e.hidden && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden'; }", sel)
def txt(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return e ? e.innerText : ''; }", sel)
def rows(pg): return pg.evaluate("[...document.querySelectorAll('.lbr')].map(r => r.querySelector('.nm').textContent)")
def settle(pg, t=0.5): time.sleep(t)
def why(pg): return pg.evaluate("[...document.querySelectorAll('#lb-modal .fwhy')].filter(e => !e.hidden && e.getClientRects().length).map(e => e.innerText).join(' | ')")
def choose(pg, sel_id, value):
    pg.click(f"#{sel_id} .vs-select__btn"); time.sleep(0.35); pg.click(f".vs-list:visible [role=option][data-value='{value}']"); time.sleep(0.35)
def no_toast(pg):
    for _ in range(40):
        if not pg.evaluate("document.querySelectorAll('.vs-toast').length"): return
        time.sleep(0.4)


def shot3(pg, name):
    no_toast(pg)
    for w in (1100, 1440, 1920):
        pg.mouse.move(1, 1); pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.8); pg.mouse.move(2, 2); time.sleep(0.2); pg.screenshot(path=os.path.join(OUT, f"{name}_{w}.png"))
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.6)
CONTRAST_JS = """(sel) => { const parse = c => { const m = c.match(/[\\d.]+/g).map(Number); return m; }, lum = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  return [...document.querySelectorAll(sel)].filter(e => e.disabled && e.getClientRects().length).map(e => { const cs = getComputedStyle(e), fg = parse(cs.color), bg = parse(cs.backgroundColor), o = parseFloat(cs.opacity); const a = lum(fg), b2 = lum(bg), hi = Math.max(a, b2), lo = Math.min(a, b2); return [e.id || e.textContent.trim(), +(((hi + 0.05) / (lo + 0.05))).toFixed(2), o]; }); }"""
ALLOWED = ".gradio-container, .vs-layer-page, .col, .ib, .pgs, .vs-list, .vs-pop, .lbdlg .bl, textarea, .sh-json"
R1_JS = """(allowed) => { const d = document.scrollingElement, over = [...document.querySelectorAll('*')].filter(e => { if (!e.getClientRects().length) return false; const s = getComputedStyle(e); return /(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 1 && !e.matches(allowed) && !e.closest(allowed); }).map(e => e.tagName + '.' + e.className).slice(0, 4);
  return {page: d.scrollHeight - innerHeight, pageX: d.scrollWidth - innerWidth, bad: over, layerOver: (() => { const l = document.getElementById('vs-layer'); return l.scrollHeight - l.clientHeight; })()}; }"""
EDGE_JS = """(sel) => { const e = document.querySelector(sel), r = e.getBoundingClientRect(), vw = document.documentElement.clientWidth; return {l: Math.round(r.left), r: Math.round(vw - r.right)}; }"""
CONTENT_JS = """(sel) => { const els = [...document.querySelectorAll(sel)].filter(e => e.getClientRects().length), l = Math.min(...els.map(e => e.getBoundingClientRect().left)), r = Math.max(...els.map(e => e.getBoundingClientRect().right)); return {l, r: document.documentElement.clientWidth - r}; }"""

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = newpage(b); S.open_video("History", 1, "Aqueducts of Rome"); pg.evaluate("Studio.refresh && Studio.refresh(true)"); time.sleep(0.6)
    # ================================================================== LIBRARY
    go(pg, "library"); pg.wait_for_selector(".lbr"); settle(pg)
    check("Library page replaces the placeholder (no 'Coming later')", vis(pg, ".lbs") and "Coming later" not in txt(pg, "#vs-layer") and "Library" in txt(pg, ".lbh h1"))
    chips = pg.evaluate("[...document.querySelectorAll('.kc')].map(e => [e.textContent.trim(), e.disabled, e.getAttribute('data-vs-tip') || '', e.getAttribute('aria-pressed')])")
    check("kind chips with counts: Pictures 6, Clips 1, GIFs 1", chips[0][0].startswith("Pictures") and chips[0][0].endswith("6") and chips[1][0].endswith("1") and chips[2][0].endswith("1") and chips[0][3] == "true", str(chips))
    check("Cards and Diagrams chips are disabled and say why (R11/R18: no fake data)", chips[3][1] and chips[4][1] and chips[3][2] == "Coming later" and chips[4][2] == "Coming later", str(chips[3:]))
    check("rows: newest first, six pictures", rows(pg) == ["Old book scan", "Chorobates sketch", "Byzantine harbour", "Aqueduct at dusk", "Aqua Claudia arches", "Pont du Gard, three tiers"], str(rows(pg)))
    ok_img = pg.evaluate("Promise.all([...document.querySelectorAll('.lbr .th')].map(i => i.complete ? i.naturalWidth > 0 : new Promise(r => { i.onload = () => r(true); i.onerror = () => r(false); })))"); check("every row thumbnail really loads (served from the library folder)", all(ok_img), str(ok_img))
    r9 = pg.evaluate("[...document.querySelectorAll('.lbr .chp')].map(e => [e.textContent.trim().length > 0, !!e.querySelector('svg') || e.classList.contains('use')])"); used = pg.evaluate("[...document.querySelectorAll('.lbr .use-t')].map(e => e.textContent.trim())"); check("R9: every licence chip has a word and a glyph; used-in text (plain, UX-13) has a word", len(r9) >= 6 and all(t and g for t, g in r9) and len(used) >= 6 and all(u.startswith("Used in") for u in used), str((r9[:3], used[:3])))
    other = pg.evaluate("document.querySelector('.lbr .chp.warn').textContent"); check("Other licence shows the visible 'unverified licence' marker", "unverified licence" in other, other)
    # detail panel
    pg.click(".lbr >> nth=3"); settle(pg, 0.3); d = txt(pg, "#lb-d")
    check("detail shows source, licence, credit line (CC BY), used-in, size", "Flickr" in d and "CC BY" in d and '"Aqueduct at dusk" by Ann Lee, https://example.org/p/1 (CC BY)' in d and "No video yet" in d and "500 x 300" in d, d[:300])
    pg.click(".lbr >> nth=5"); settle(pg, 0.3); check("a CC0 file says credit 'none required'", "none required" in txt(pg, "#lb-d") and "Wikimedia Commons" in txt(pg, "#lb-d"))
    check("GIF button is disabled with a reason; Library settings (inspector) button exists", pg.evaluate("[...document.querySelectorAll('#lb-d .btns button')].some(b => b.textContent.trim() === 'GIF' && b.disabled && (b.getAttribute('data-vs-tip') || '').includes('Coming later'))") and vis(pg, "#lbd-set"))
    shot3(pg, "library")
    # filters, search, sort
    choose(pg, 'lb-lic', 'CC BY'); settle(pg, 0.7)
    check("Licence filter: only CC BY", rows(pg) == ["Aqueduct at dusk"] and "Showing 1 of 1" in txt(pg, "#lb-ft"), str(rows(pg)))
    choose(pg, 'lb-lic', ''); settle(pg, 0.6)
    pg.fill("#lb-q", "harbour"); settle(pg, 0.8); check("Search finds by name", rows(pg) == ["Byzantine harbour"], str(rows(pg)))
    pg.fill("#lb-q", "zzzz"); settle(pg, 0.8); check("No match: explains and offers Clear filters", "Nothing matches" in txt(pg, "#lb-col") and vis(pg, "#lb-clr")); pg.click("#lb-clr"); settle(pg, 0.8); check("Clear filters restores the list", len(rows(pg)) == 6)
    pg.click(".kc[data-kind=video]"); settle(pg, 0.7); check("Clips chip shows the clip", rows(pg) == ["Legion march"], str(rows(pg))); pg.click(".kc[data-kind=gif]"); settle(pg, 0.7); check("GIFs chip shows the GIF", rows(pg) == ["Water loop"]); pg.click(".kc[data-kind=image]"); settle(pg, 0.7)
    # keyboard
    pg.focus(".lbr >> nth=0"); pg.keyboard.press("ArrowDown"); settle(pg, 0.3); check("keyboard: Down moves the selection and focus", pg.evaluate("document.activeElement.classList.contains('lbr') && document.activeElement.getAttribute('aria-current') === 'true'") and "chorobates" in txt(pg, "#lb-d").lower(), pg.evaluate("[document.activeElement.className, document.activeElement.getAttribute('aria-current'), document.querySelector('#lb-d .vs-cap').textContent, [...document.querySelectorAll('.vs-modal:not([hidden])')].map(e => e.id)]").__repr__())
    pg.keyboard.press("/"); settle(pg, 0.2); check("keyboard: / focuses the search", pg.evaluate("document.activeElement.id") == "lb-q"); pg.keyboard.press("Escape"); pg.focus(".lbr >> nth=0")
    # ------------------------------------------------------------------ Add files: licence rules, duplicate, progress, success
    pg.click("#lb-add"); time.sleep(0.5); check("Add files opens a dialog (primary button disabled with a reason, R18)", vis(pg, "#lb-modal .lbdlg") and pg.evaluate("document.getElementById('ad-go').disabled") and "Choose a file" in why(pg), why(pg))
    shot3(pg, "library_add_files_empty")
    check("MAIN 7: the Name/Licence/Source form is hidden until a file is chosen", not vis(pg, "#ad-form") and not pg.evaluate("[...document.querySelectorAll('#lb-modal .vs-field, #lb-modal .vs-select')].some(e => e.getClientRects().length > 0)"))
    empty = os.path.join(src, "empty.png"); open(empty, "w").close(); pg.set_input_files("#ad-file", empty); time.sleep(0.8)
    check("MAIN 3: a 0-byte file is refused early with a clear message and the drop zone stays (no Retry of the same file)", "empty (0 bytes)" in txt(pg, "#ad-e") and vis(pg, "#ad-pick") and not vis(pg, "#ad-retry") and not vis(pg, "#ad-form"), txt(pg, "#ad-e"))
    bad_t = os.path.join(src, "notimg.png"); open(bad_t, "w").write("hello, this is not an image"); pg.set_input_files("#ad-file", bad_t); time.sleep(1.2)
    check("MAIN 3: a text file named .png: real error text from the server, drop zone back, no Retry of the same file", len(txt(pg, "#ad-e").strip()) > 20 and "notimg.png" in txt(pg, "#ad-e") and vis(pg, "#ad-pick") and not vis(pg, "#ad-retry") and not vis(pg, "#ad-form") and pg.evaluate("!!document.getElementById('ad-file')"), txt(pg, "#ad-e"))
    up = F.png(src, "new.png", "700x400"); pg.set_input_files("#ad-file", up); pg.wait_for_selector("#ad-form:not([hidden])"); time.sleep(0.5)
    opts = pg.evaluate("[...document.querySelectorAll('#ad-lic [role=option]')].map(o => o.dataset.value)"); check("licence list: CC0, Public domain, CC BY, Own, AI-made, Other; CC BY-SA is not offered", opts[1:] == ["CC0", "Public domain", "CC BY", "Own", "AI-made", "Other"] and "CC BY-SA" not in opts, str(opts))
    cd_ = pg.evaluate(CONTRAST_JS, "#lb-modal .vs-btn--primary"); check("R18: the disabled primary in the dialog keeps a readable label (contrast >= 3:1, not just 42 % opacity)", cd_ and all(c >= 3 and o == 1 for _, c, o in cd_), str(cd_))
    check("Add is disabled until a licence is chosen, and says so", pg.evaluate("document.getElementById('ad-go').disabled") and "licence" in why(pg).lower())
    def pick_lic(v):
        choose(pg, 'ad-lic', v)
    pg.fill("#lb-modal [data-f=source]", "Flickr"); pick_lic("CC BY"); check("CC BY shows author, title, link fields and a reason while any is empty", vis(pg, "#ad-cc") and "needs" in why(pg) and pg.evaluate("document.getElementById('ad-go').disabled"))
    pg.fill("#lb-modal [data-f=source]", "Flickr"); pg.fill("#lb-modal [data-f=author]", "Bo"); pg.fill("#lb-modal [data-f=title]", "Dome"); pg.fill("#lb-modal [data-f=source_url]", "example.org"); time.sleep(0.3)
    check("CC BY link must be http(s)", "http" in why(pg) and pg.evaluate("document.getElementById('ad-go').disabled"), why(pg))
    pick_lic("Other"); check("Other needs a licence note", vis(pg, "#ad-ot") and "licence note" in why(pg)); pick_lic("AI-made"); check("AI-made needs the tool", vis(pg, "#ad-ai") and "tool" in why(pg))
    pl = pg.evaluate("(() => { const w = document.getElementById('ad-w-ai'), sel = document.getElementById('ad-tool'), go = document.getElementById('ad-go'), r = e => e.getBoundingClientRect(); return {inside: !!w.closest('#ad-ai'), underField: r(w).top >= r(sel).bottom - 6 && r(w).top - r(sel).bottom < 24, aboveButtons: r(w).bottom <= r(go).top, desc: go.getAttribute('aria-describedby')}; })()")
    check("MAIN (b): the reason 'Say which tool made it.' sits under its own field, above the buttons, and the button points at it", pl["inside"] and pl["underField"] and pl["aboveButtons"] and pl["desc"] == "ad-w-ai", str(pl))
    shot3(pg, "library_add_files")
    pick_lic("Own"); pg.fill("#lb-modal [data-f=source]", "Own work"); pg.fill("#lb-modal [data-f=name]", "Dome of the Pantheon"); time.sleep(0.3); check("with source and licence the primary becomes enabled", not pg.evaluate("document.getElementById('ad-go').disabled"))
    pg.click("#ad-go"); time.sleep(1.0); no_toast(pg) if False else None; settle(pg, 0.8)
    check("Add: dialog closes, new file selected, count 7", not vis(pg, "#lb-modal .lbdlg") and rows(pg)[0] == "Dome of the Pantheon" and txt(pg, ".kc[data-kind=image]").strip().endswith("7"), str(rows(pg)[:2]))
    check("server stored it with licence Own", [i["name"] for i in L._load(S.shared)["items"]][-1] == "Dome of the Pantheon" and L._load(S.shared)["items"][-1]["licence"] == "Own")
    # duplicate warns, never blocks
    pg.click("#lb-add"); time.sleep(0.4); pg.set_input_files("#ad-file", up); pg.wait_for_selector(".dup"); time.sleep(0.3)
    check("duplicate (same bytes): warning names the existing file, Use existing button, Add still possible", "Dome of the Pantheon" in txt(pg, ".dup") and vis(pg, "#ad-useex"))
    pick_lic("Own"); pg.fill("#lb-modal [data-f=source]", "Own work"); time.sleep(0.3); check("a duplicate never blocks: with licence and source Add is enabled", not pg.evaluate("document.getElementById('ad-go').disabled"))
    shot3(pg, "library_duplicate")
    pg.click("#ad-useex"); settle(pg, 0.9); check("Use existing: dialog closes and the existing file is selected", not vis(pg, "#lb-modal .lbdlg") and "dome of the pantheon" in txt(pg, "#lb-d").lower() and len(rows(pg)) == 7, f"{vis(pg, '#lb-modal .lbdlg')} {txt(pg, '#lb-d')[:60]!r} {len(rows(pg))}")
    # ------------------------------------------------------------------ Use in a beat + real used-in
    pg.click(".lbr >> nth=6"); settle(pg, 0.3); check("'Use in a beat' is enabled when a video is open", not pg.evaluate("document.getElementById('lbd-use').disabled"))
    pg.click("#lbd-use"); time.sleep(0.8); check("beat dialog lists the open video's beats and Use is disabled until one is chosen", vis(pg, "#ub-l input") and pg.evaluate("document.getElementById('ub-go').disabled") and "Choose a beat" in txt(pg, "#ub-why"))
    shot3(pg, "library_use_in_beat")
    pg.click("#ub-l label >> nth=0"); pg.click("#ub-go"); time.sleep(1.5); settle(pg, 0.8)
    check("Use in a beat: copied into the video, set on the beat, used-in shows the video", "Aqueducts of Rome" in txt(pg, "#lb-d") and "beat 1" in txt(pg, "#lb-d") and S.media().items()[-1]["origin"] == "other" and any(r.media_id for r in S.sections["visual_plan"].beats if r.beat == 1))
    check("the row says 'Used in 1' and Used-in filter 'Used in a video' finds it", "Used in 1" in txt(pg, ".lbr[aria-current=true]"))
    choose(pg, 'lb-used', 'yes'); settle(pg, 0.7); check("Used-in filter works", rows(pg) == ["Pont du Gard, three tiers"], str(rows(pg)))
    choose(pg, 'lb-used', ''); settle(pg, 0.7)
    # ------------------------------------------------------------------ delete confirmation (acceptance 2)
    pg.click(".lbr[aria-current=true]"); pg.click("#lbd-del"); time.sleep(0.6); dd = txt(pg, "#lb-modal")
    check("acceptance 2: deleting a used file asks first and names the video", "Aqueducts of Rome" in dd and "keep their own copy" in dd and vis(pg, "#dl-go") and "Delete anyway" in dd, dd[:200]); shot3(pg, "library_delete_used")
    pg.click("#lb-modal [data-x]"); time.sleep(0.5); check("'Keep it' leaves the file", len(L._load(S.shared)["items"]) == 9)
    pg.click("#lbd-del"); time.sleep(0.5); pg.click("#dl-go"); time.sleep(1.2); settle(pg, 0.8)
    check("'Delete anyway' removes the library entry but the video keeps its copy", len(L._load(S.shared)["items"]) == 8 and S.media().items()[-1]["id"] and os.path.exists(os.path.join(S.dir, S.media().items()[-1]["file"])))
    # empty state: delete every picture -> explains reuse, Add files secondary
    saved = L._load(S.shared)
    for it in [i for i in saved["items"] if i["kind"] == "image"]: L.delete(S.shared, root, it["id"], True)
    pg.click(".kc[data-kind=video]"); pg.click(".kc[data-kind=image]"); settle(pg, 0.9)
    check("empty state explains reuse and offers Add files", "No pictures yet" in txt(pg, "#lb-col") and "reuse" in txt(pg, "#lb-col") and vis(pg, "#lb-add2")); shot3(pg, "library_empty")
    # restore fixtures for the rest
    for name, p, f in seed[:6]: L.add(S.shared, p, os.path.basename(p), dict(f, title=f.get("title") or name))
    # ------------------------------------------------------------------ rules on the Library page, three widths
    L.add(S.shared, F.png(src, "long.png", "280x280"), "long.png", dict(licence="Other", source="A very long source " + "s" * 60, licence_note="note", title=LONG))
    go(pg, "library"); pg.wait_for_selector(".lbr"); settle(pg, 0.5)
    for w in (1100, 1440, 1920):
        pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.7)
        r = pg.evaluate(R1_JS, ALLOWED); check(f"{w}: R1 the page never scrolls, only allowed columns (library)", r["page"] <= 0 and r["pageX"] <= 0 and not r["bad"] and r["layerOver"] <= 1, str(r))
        c = pg.evaluate(CONTENT_JS, ".lbs"); check(f"{w}: R6 equal margins (library)", abs(c["l"] - c["r"]) <= 1, str(c))
        m = pg.evaluate("""() => { const col = document.querySelector('.lbm').getBoundingClientRect(), hs = [...document.querySelectorAll('.lbh > *, .lbf > *, .ft2 > *')].filter(e => e.getClientRects().length && e.getBoundingClientRect().width > 2); return {l: Math.min(...hs.map(e => e.getBoundingClientRect().left)) - col.left, r: col.right - Math.max(...hs.map(e => e.getBoundingClientRect().right))}; }""")
        check(f"{w}: R6 the main column's content has equal left and right padding, 24 px like the other pages (library; MAIN (c))", abs(m["l"] - m["r"]) <= 1.5 and abs(m["l"] - 24) <= 1.5, str(m))
        n = pg.evaluate("document.querySelectorAll('#vs-layer .vs-btn--primary').length"); check(f"{w}: R10 exactly one primary in the content area (library)", n == 1, str(n))
        fr = pg.evaluate("(() => { const t = [...document.querySelectorAll('#lb-f > *')].filter(e => e.getClientRects().length && e.getBoundingClientRect().width > 2).map(e => { const r = e.getBoundingClientRect(); return Math.round(r.top + r.height / 2); }); const f = document.getElementById('lb-f').getBoundingClientRect(); return {spread: Math.max(...t) - Math.min(...t), over: [...document.querySelectorAll('#lb-f > *')].some(e => e.getBoundingClientRect().right > f.right + 1)}; })()")
        check(f"{w}: MAIN 1: kind chips and the three filters sit on ONE row, nothing overflows", fr["spread"] <= 3 and not fr["over"], str(fr))
        pg.click(".lbr >> nth=0"); time.sleep(0.3); no_toast(pg); pg.mouse.move(2, 2); pg.screenshot(path=os.path.join(OUT, f"library_longname_{w}.png"))
        dp = pg.evaluate("(() => { const d = document.getElementById('lb-d'), r = d.getBoundingClientRect(), cap = d.querySelector('.vs-cap'), over = [...d.querySelectorAll('.kv dd, .kv .chp, .vs-cap, .btns button')].filter(e => e.getClientRects().length && (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow !== 'visible' || e.getBoundingClientRect().right > r.right - 10)).map(e => (e.className || e.tagName) + ':' + Math.round(e.getBoundingClientRect().right - r.right)); const i = d.querySelector('.kv .vs-info-btn'); return {over, info: i ? Math.round(i.getBoundingClientRect().right - r.right) : null, caps: cap.scrollWidth <= cap.clientWidth + 1}; })()")
        check(f"{w}: MAIN 2: detail panel (unbroken 80-char name, Other chip, (i)) stays inside the panel with a 10 px margin and the name wraps", not dp["over"] and dp["caps"] and (dp["info"] is None or dp["info"] <= -10), str(dp))
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5)
    r2 = pg.evaluate("""(() => { const out = []; for (const sel of ['#lb-add', '#lbd-use', '.lbr [data-use]', '#lbd-set']) { const e = document.querySelector(sel); if (!e) continue; e.style.transition = 'none'; const cs = () => getComputedStyle(e).backgroundColor; const idle = cs(); e.classList.add('is-hover'); const hov = cs(); e.classList.remove('is-hover'); e.style.transition = ''; out.push([sel, idle, hov, getComputedStyle(e.closest('.lbd, .lbm')).backgroundColor]); } return out; })()""")
    check("R2: hover colour differs from idle and from the surface behind (primary, secondary, ghost)", all(h != i and h != par for _, i, h, par in r2) and len(r2) >= 3, str(r2))
    pg.evaluate("Studio.setPref('density', 'comfortable')"); time.sleep(0.5); h1 = pg.evaluate("document.querySelector('.lbr').getBoundingClientRect().height"); pg.evaluate("Studio.setPref('density', 'compact')"); time.sleep(0.5); h2 = pg.evaluate("document.querySelector('.lbr').getBoundingClientRect().height")
    check("MAIN 4: Density Compact really changes the Library rows (shorter)", h2 < h1 - 8, f"{h1} -> {h2}"); pg.evaluate("Studio.setPref('density', 'comfortable')"); time.sleep(0.5)
    small = pg.evaluate("[...document.querySelectorAll('#vs-layer button, #vs-layer [role=option], #vs-layer input')].filter(e => e.getClientRects().length).map(e => { const r = e.getBoundingClientRect(); return [(e.id || e.className.toString()).slice(0, 26), Math.round(r.width), Math.round(r.height)]; }).filter(x => x[1] < 24 || x[2] < 24)")
    check("R12: every visible target >= 24 px (library)", not small, str(small[:6]))
    pg.focus("#lb-add"); pg.keyboard.press("Tab"); ring = pg.evaluate("(() => { const a = document.activeElement, cs = getComputedStyle(a); return [a.id || a.className.toString().slice(0, 20), cs.outlineStyle, cs.outlineWidth]; })()"); check("R12: visible 2 px focus ring on keyboard focus", ring[1] != "none" and ring[2] == "2px", str(ring))
    dis = pg.evaluate("[...document.querySelectorAll('#vs-layer [disabled]')].filter(e => !e.getAttribute('data-vs-tip') && !e.getAttribute('aria-describedby')).map(e => e.id || e.textContent.trim())"); check("R18: every disabled control on the page says why", not dis, str(dis))
    check("R5: no native select / dialog / datalist and no native alert/confirm/prompt", pg.evaluate("document.querySelectorAll('#vs-layer select, #vs-layer dialog, #vs-layer datalist, #lb-modal select').length") == 0 and pg.evaluate("window.__native.length") == 0)
    # R3: the select chevron rotates about its own centre
    pg.evaluate("document.querySelector('#lb-sort .vs-select__btn').scrollIntoView()"); box0 = pg.evaluate("(() => { const s = document.querySelector('#lb-sort .vs-select__chev'); const r = s.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()")
    pg.click("#lb-sort .vs-select__btn"); cs = []
    for dt in (0.05, 0.12, 0.35): time.sleep(dt); cs.append(pg.evaluate("(() => { const s = document.querySelector('#lb-sort .vs-select__chev'); const r = s.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()"))
    check("R3: the sort chevron's centre is unchanged while it turns (+/-0.5 px)", all(abs(c[0] - box0[0]) < 0.5 and abs(c[1] - box0[1]) < 0.5 for c in cs), str([box0, cs])); pg.keyboard.press("Escape"); time.sleep(0.3)
    # R4: progress of the upload is a real progressbar with a value
    pg.evaluate("(() => { const o = XMLHttpRequest.prototype.send; window.__o = o; XMLHttpRequest.prototype.send = function (b) { setTimeout(() => o.call(this, b), 1800); }; })()")
    pg.click("#lb-add"); time.sleep(0.4); big = os.path.join(src, "big.png"); F.ff("-f", "lavfi", "-i", "testsrc2=s=1900x1900", "-frames:v", "1", big); pg.set_input_files("#ad-file", big); time.sleep(0.6)
    pb = pg.evaluate("(() => { const p = document.querySelector('#lb-modal .vs-progress'); return p ? [p.getAttribute('role'), p.getAttribute('aria-valuenow'), p.getAttribute('aria-label'), (document.querySelector('#lb-modal .upl [id=up-n]') || {}).textContent] : null; })()")
    check("R4: the upload shows a labelled progressbar with a value and the file name while it runs", pb and pb[0] == "progressbar" and pb[1] is not None and pb[2] == "Upload" and "big.png" in pb[3] and pg.evaluate("document.getElementById('ad-go').disabled"), str(pb))
    pg.wait_for_selector("#ad-form:not([hidden])", timeout=20000); pg.evaluate("(() => { XMLHttpRequest.prototype.send = window.__o; })()"); pg.keyboard.press("Escape"); time.sleep(0.4)
    check("Esc closes the dialog", not vis(pg, "#lb-modal .lbdlg"))
    # ------------------------------------------------------------------ offline: R11 (server-bound controls are really disabled)
    pg.evaluate("Studio.save('ok')"); ctx.set_offline(True); time.sleep(2.5)
    off = pg.evaluate("({add: document.getElementById('lb-add').disabled, tip: document.getElementById('lb-add').getAttribute('data-vs-tip'), use: document.getElementById('lbd-use').disabled})")
    check("R11 offline: Add files and Use in a beat are really disabled with a reason", off["add"] and off["use"] and "not reachable" in (off["tip"] or ""), str(off)); shot3(pg, "library_offline"); ctx.set_offline(False); time.sleep(5)
    time.sleep(2); chip_t = pg.evaluate("document.getElementById('chip-t').textContent.trim()")
    check("R20: after offline and back the chip leaves 'No internet' (it shows Saved hh:mm again)", re.fullmatch(r"Saved \d\d:\d\d", chip_t) is not None, chip_t)
    # ------------------------------------------------------------------ no video open: Use in a beat disabled with reason, list still works
    S.close_video(); pg.evaluate("Studio.refresh && Studio.refresh(true)"); time.sleep(3.2); go(pg, "library"); pg.wait_for_selector(".lbr"); settle(pg, 0.5)
    check("no video open: Use in a beat is disabled and says to open a video", pg.evaluate("document.getElementById('lbd-use').disabled") and "Open a video first" in txt(pg, "#lbd-why"), txt(pg, "#lbd-why")); S.open_video("History", 1, "Aqueducts of Rome"); time.sleep(3.2)
    # ================================================================== SETTINGS
    go(pg, "settings"); pg.wait_for_selector(".sts"); pg.wait_for_function("Studio.conn.state === 'connected'", timeout=30000); settle(pg, 1.0)
    check("Settings page replaces the placeholder, 8 sections in the nav", vis(pg, ".sts") and "Coming later" not in txt(pg, "#vs-layer") and pg.evaluate("[...document.querySelectorAll('.sts .nv [data-sec]')].map(b => b.textContent)") == ["Appearance and motion", "Notifications", "Keyboard shortcuts", "Connection", "Wikimedia contact", "Backup and export", "Storage and memory", "About"])
    check("Appearance: motion, density, text size, listening speed controls", pg.evaluate("['st-p-motion', 'st-p-density', 'st-p-text_size', 'st-p-listen_speed'].every(i => !!document.getElementById(i))")); shot3(pg, "settings_appearance")
    pg.click("#st-p-motion [data-value=reduce]"); time.sleep(1.0)
    check("Motion=Reduce: applied at once (html data-vs-motion) and saved on the server (ui_prefs.json)", pg.evaluate("document.documentElement.getAttribute('data-vs-motion')") == "reduce" and H.prefs_get(S)["motion"] == "reduce" and "Saved on Drive" in txt(pg, "#st-note"), txt(pg, "#st-note"))
    pg.click("#st-p-density [data-value=compact]"); pg.click("#st-p-text_size [data-value=L]"); pg.click("#st-p-listen_speed [data-value='1.5']"); time.sleep(1.0); pp = H.prefs_get(S)
    check("density, text size and listening speed persist server-side", pp["density"] == "compact" and pp["text_size"] == "L" and pp["listen_speed"] == 1.5 and pg.evaluate("document.documentElement.dataset.density + document.documentElement.dataset.textSize") == "compactL", str(pp))
    pg.click("#st-p-motion [data-value=system]"); pg.click("#st-p-density [data-value=comfortable]"); pg.click("#st-p-text_size [data-value=M]"); pg.click("#st-p-listen_speed [data-value='1']"); time.sleep(0.8)
    # acceptance 1: the Settings override beats the system reduce-motion
    ctx_r, pg_r = newpage(b, reduced=True); go(pg_r, "settings"); pg_r.wait_for_selector(".sts"); time.sleep(0.5)
    sys_reduced = pg_r.evaluate("VS.reduced()"); pg_r.click("#st-p-motion [data-value=full]"); time.sleep(1.0)
    check("acceptance 1: Reduce motion override beats the system (system says reduce, Settings says Full -> animations on)", sys_reduced is True and pg_r.evaluate("VS.reduced()") is False and H.prefs_get(S)["motion"] == "full", f"{sys_reduced}")
    pg_r.click("#st-p-motion [data-value=system]"); time.sleep(0.6); check("and System follows the system again", pg_r.evaluate("VS.reduced()") is True); ctx_r.close()
    # notifications
    pg.click("[data-sec=notifications]"); time.sleep(0.5); check("Notifications: quiet mode, chime, leave-warning switches", pg.evaluate("['st-p-quiet', 'st-p-chime', 'st-p-leave_warn'].every(i => !!document.getElementById(i))") and pg.evaluate("document.getElementById('st-p-leave_warn').checked"))
    pg.click("#st-p-quiet", force=True); pg.click("#st-p-leave_warn", force=True); time.sleep(1.0); pp = H.prefs_get(S); check("switches save: quiet on, leave-warning off", pp["quiet"] is True and pp["leave_warn"] is False, str(pp)); shot3(pg, "settings_notifications")
    pg.evaluate("window.__bu = null; const e = new Event('beforeunload', {cancelable: true}); Studio.busyLocal = true; window.dispatchEvent(e); window.__bu = e.defaultPrevented; Studio.busyLocal = false")
    check("leave-warning off: the browser is not asked while a job runs; on: it is", pg.evaluate("window.__bu") is False)
    pg.click("#st-p-leave_warn", force=True); time.sleep(0.8); pg.evaluate("const e = new Event('beforeunload', {cancelable: true}); Studio.busyLocal = true; window.dispatchEvent(e); window.__bu = e.defaultPrevented; Studio.busyLocal = false"); check("leave-warning on again: it asks", pg.evaluate("window.__bu") is True)
    pg.click("#st-p-quiet", force=True); time.sleep(0.8)
    # offline: fields editable, saved when back (spec "Empty / error / loading")
    ctx.set_offline(True); time.sleep(2.5); check("R11/spec: offline the switches stay editable", not pg.evaluate("document.getElementById('st-p-quiet').disabled") and not pg.evaluate("document.querySelector('#st-p-quiet').closest('.row') === null"))
    pg.click("#st-p-quiet", force=True); time.sleep(0.6); check("offline change: applied here and the page says it will be sent later", "when the server is back" in txt(pg, "#st-note") and pg.evaluate("Studio.prefs.quiet") is True and H.prefs_get(S)["quiet"] is False, txt(pg, "#st-note"))
    ctx.set_offline(False); time.sleep(7); check("back online: the queued change is saved on the server", H.prefs_get(S)["quiet"] is True, str(H.prefs_get(S))); pg.click("#st-p-quiet", force=True); time.sleep(1.0)
    # shortcuts
    pg.click("[data-sec=shortcuts]"); time.sleep(0.5); n_all = pg.evaluate("document.querySelectorAll('.keys tr:not([hidden])').length"); pg.fill("#st-kq", "undo"); time.sleep(0.4)
    check("Shortcuts: searchable list (Ctrl Z found; others hidden; headings hide too)", pg.evaluate("[...document.querySelectorAll('.keys tr:not([hidden])')].length") == 1 and n_all > 10 and "Ctrl Z" in txt(pg, ".keys:not([hidden])"), str(n_all)); pg.fill("#st-kq", "qqqq"); time.sleep(0.3); check("no match says so", vis(pg, "#st-kn")); pg.fill("#st-kq", ""); time.sleep(0.3); shot3(pg, "settings_shortcuts")
    # connection
    pg.click("[data-sec=connection]"); pg.wait_for_selector("#st-conn .card2"); time.sleep(0.5); ct = txt(pg, "#st-conn")
    check("Connection: server since, GPU honestly 'not reported', Drive copy, link note, buttons", "Running since" in ct and "not reported by this build" in ct and "Drive copy" in ct and "private; changes each time" in ct.lower() and vis(pg, "#st-steps") and vis(pg, "#st-check"), ct[:300])
    check("Drive copy shows ok with nothing waiting and no warning", "nothing waiting" in ct and not vis(pg, ".warnbox"), ct)
    S.engine.sync = type("Q", (), {"state": "retrying", "pending": ["a", "b", "c"]})(); pg.click("#st-check"); time.sleep(3); ct = txt(pg, "#st-conn")
    check("Drive: '3 files are not on Drive yet' warning and 'retrying, 3 waiting'", "3 files are not on Drive yet" in ct and "retrying, 3 waiting" in ct and vis(pg, ".warnbox"), ct[:200]); shot3(pg, "settings_connection"); S.engine.sync = None
    pg.click("#st-steps"); time.sleep(0.5); clip = pg.evaluate("navigator.clipboard.readText()"); check("Copy notebook steps puts the steps on the clipboard", "Run the last cell" in clip, clip)
    # contact: never displayed, never read by this page
    pg.click("[data-sec=contact]"); time.sleep(0.5); ctt = txt(pg, ".sts .sec")
    check("acceptance 2: Wikimedia contact section has no input and never shows a contact", "Not needed now" in ctt and pg.evaluate("document.querySelectorAll('.sts input').length") == 0 and SECRET not in pg.content(), ctt[:200]); shot3(pg, "settings_contact")
    # backup
    pg.click("[data-sec=backup]"); pg.wait_for_selector(".bk label"); time.sleep(0.6)
    bk = pg.evaluate("[...document.querySelectorAll('.bk label')].map(l => [l.querySelector('b').textContent, l.querySelector('input').checked, l.querySelector('input').disabled, l.querySelector('.sz').textContent])")
    check("Backup (MAIN): the default of 'Generated voice audio' and 'Rendered videos' is OFF in the UI on first load (the screenshot is taken before any click)", len(bk) == 5 and bk[0][1] and bk[0][2] and bk[1][1] and bk[2][1] and not bk[3][1] and not bk[4][1] and all("file" in r[3] for r in bk), str(bk))
    shot3(pg, "settings_backup")
    t0 = txt(pg, ".total"); pg.click(".bk label >> nth=3"); time.sleep(0.8); t1 = txt(pg, ".total"); check("ticking audio raises the estimated zip size shown before building", t0 != t1 and "Estimated zip size" in t1, f"{t0} -> {t1}")
    check("the note says what never goes in (settings file, voice samples, contact)", "settings file" in txt(pg, "#st-bk") and "voice sample" in txt(pg, "#st-bk"))
    pg.click(".bk label >> nth=3"); time.sleep(0.5)
    pg.click("#bk-go"); pg.wait_for_selector("#bk-dl", timeout=60000); time.sleep(0.5); check("Make backup -> Ready line with size and a Download link", "voice-studio-backup-" in txt(pg, "#st-bk") and vis(pg, "#bk-dl"))
    with pg.expect_download() as dl: pg.click("#bk-dl")
    zp = os.path.join(src, "dl.zip"); dl.value.save_as(zp); zf = zipfile.ZipFile(zp); man = json.loads(zf.read("manifest.json"))
    names = zf.namelist(); hashes_ok = all(__import__("hashlib").sha256(zf.read(f["path"])).hexdigest() == f["sha256"] for f in man["files"]); blob = b"".join(zf.read(n) for n in names)
    check("downloaded zip: valid, manifest hashes match, covers every file", zf.testzip() is None and hashes_ok and sorted(f["path"] for f in man["files"]) == sorted(n for n in names if n != "manifest.json"), f"{zf.testzip()} {hashes_ok}")
    check("downloaded zip: only project/media/library by default, no secrets, no voice samples, no audio or renders", man["included"] == ["project", "media", "library"] and not any(n.endswith(("settings.json", ".wav")) or (n.endswith(".mp4") and not n.startswith("shared/library/")) or "voices/" in n for n in names) and SECRET.encode() not in blob, str([n for n in names if n.endswith(("settings.json", ".wav", ".mp4")) or "voices/" in n]))
    shot3(pg, "settings_backup_done")
    # storage card (reserved)
    pg.click("[data-sec=storage]"); time.sleep(0.5); st_t = txt(pg, ".soon")
    check("Storage and memory: LIVE card (UPDATED v3-19: was a disabled reserved card)", "Arrives in the Storage session" not in st_t and pg.evaluate("!!document.querySelector('#sto-card')")); shot3(pg, "settings_storage")
    pg.click("[data-sec=about]"); time.sleep(0.4); shot3(pg, "settings_about")
    # inspector section app_prefs
    pg.click("[data-sec=appearance]"); time.sleep(0.5); pg.click("#st-json"); pg.wait_for_function("window.Studio.inspector.state === 'ready'"); time.sleep(0.6)
    check("All preferences as JSON opens the Inspector section 'App preferences' (no second form system)", pg.evaluate("Studio.inspector.section") == "app_prefs" and "App preferences" in txt(pg, "#insp-title"))
    pg.click("#itab-json"); time.sleep(0.5); jt = json.loads(pg.input_value("#je-t")); check("JSON holds every pref and the storage keys (UPDATED v3-19: default ask)", jt["motion"] == "system" and jt["storage"]["video_idle_minutes"] == 20 and jt["storage"]["auto_archive"] == "ask" and set(jt["storage"]["models"]) == {"voice", "checker", "aligner"}, str(jt)[:200])
    jt["density"] = "compact"; pg.fill("#je-t", json.dumps(jt, indent=1)); time.sleep(0.5); pg.keyboard.press("Control+Enter"); time.sleep(1.5)
    check("applying JSON writes ui_prefs.json and the page follows", H.prefs_get(S)["density"] == "compact" and pg.evaluate("document.documentElement.dataset.density") == "compact", str(H.prefs_get(S)))
    jt["storage"]["video_idle_minutes"] = 5; pg.click("#itab-json"); pg.fill("#je-t", json.dumps(jt, indent=1)); time.sleep(0.5); pg.keyboard.press("Control+Enter"); time.sleep(1.2)
    check("Storage keys are live: video_idle_minutes=5 from the JSON is stored (UPDATED v3-19: was refused as reserved)", json.load(open(os.path.join(root, "ui_prefs.json")))["storage"]["video_idle_minutes"] == 5, "")
    pg.keyboard.press("Escape"); time.sleep(0.5)
    if pg.evaluate("!!document.querySelector('#insp-dlg:not([hidden])')"): pg.click("#insp-dlg [data-r=discard]"); time.sleep(0.5)
    pg.evaluate("Studio.setPref('density', 'comfortable')"); time.sleep(0.6)
    # library settings section from the Library page
    go(pg, "library"); pg.wait_for_selector(".lbr"); pg.click("#lbd-set"); pg.wait_for_function("window.Studio.inspector.state === 'ready'"); time.sleep(0.6)
    check("Library settings (inspector) opens section 'library' without needing a video", pg.evaluate("Studio.inspector.section") == "library" and "Library settings" in txt(pg, "#insp-title")); pg.keyboard.press("Escape"); time.sleep(0.5)
    # ------------------------------------------------------------------ rules on every Settings section at three widths
    for sec in ("appearance", "notifications", "shortcuts", "connection", "contact", "backup", "storage", "about"):
        go(pg, "settings"); pg.click(f"[data-sec={sec}]"); time.sleep(0.8)
        for w in (1100, 1440, 1920):
            pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.5)
            r = pg.evaluate(R1_JS, ALLOWED); c = pg.evaluate(CONTENT_JS, ".sts .sec"); e = pg.evaluate(EDGE_JS, ".sts")
            mm = pg.evaluate("() => { const b = document.querySelector('#st-body').getBoundingClientRect(), s = document.querySelector('.sts .sec').getBoundingClientRect(); return {l: s.left - b.left, r: b.right - s.right}; }")
            if w == 1920 and sec in ("appearance", "connection", "backup"): check(f"{sec} 1920: MAIN 6: the section uses the width (>= 1100 px), not a fixed 860 px column", pg.evaluate("document.querySelector('.sts .sec').getBoundingClientRect().width") >= 1100)
            check(f"{sec} {w}: R6 the section is centred in its column (left == right)", abs(mm["l"] - mm["r"]) <= 1.5, str(mm))
            check(f"{sec} {w}: R1 no page scroll, R6 equal margins", r["page"] <= 0 and r["pageX"] <= 0 and not r["bad"] and r["layerOver"] <= 1 and abs(e["l"] - e["r"]) <= 1 and c["l"] > 0, f"{r} {c} {e}")
        n = pg.evaluate("document.querySelectorAll('#vs-layer .vs-btn--primary').length"); check(f"{sec}: R10 at most one primary in the content area", n <= 1, str(n))
        dis = pg.evaluate("[...document.querySelectorAll('#vs-layer [disabled]')].filter(e => !e.getAttribute('data-vs-tip') && !e.getAttribute('aria-describedby')).map(e => e.id || e.textContent.trim())"); check(f"{sec}: R18 disabled controls say why", not dis, str(dis))
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.4)
    check("R5: no native select/dialog on Settings", pg.evaluate("document.querySelectorAll('#vs-layer select, #vs-layer dialog').length") == 0 and pg.evaluate("window.__native.length") == 0)
    pg.click("[data-sec=appearance]"); time.sleep(0.5)
    r2s = pg.evaluate("""(() => { const out = []; for (const sel of ['.sts .nv button:not([aria-current=true])', '#st-json']) { const e = document.querySelector(sel); e.style.transition = 'none'; const i = getComputedStyle(e).backgroundColor; e.classList.add('is-hover'); const h = getComputedStyle(e).backgroundColor; e.classList.remove('is-hover'); e.style.transition = ''; out.push([i, h]); } return out; })()""")
    check("R2: Settings nav and button hover differ from idle", all(i != h for i, h in r2s), str(r2s))
    ctx.close()
    # ------------------------------------------------------------------ R7 reduced motion: no running animation > 100 ms on either page
    ctx2, pg2 = newpage(b, reduced=True)
    for page, sel in (("library", ".lbr"), ("settings", ".sts")):
        go(pg2, page); pg2.wait_for_selector(sel); time.sleep(0.8)
        run = pg2.evaluate("document.getAnimations().filter(a => a.playState === 'running' && a.effect && a.effect.getComputedTiming().duration > 100 && !(a.effect.target && a.effect.target.closest && a.effect.target.closest('.vs-progress, .vs-working, .login'))).map(a => (a.effect.target && a.effect.target.className || '').toString() + ':' + a.effect.getComputedTiming().duration)")
        check(f"R7: reduced motion: no running animation longer than 100 ms ({page})", not run, str(run))
    ctx2.close()
    check("no page errors / console errors during the whole run", not errors, str(errors[:3]))
    b.close()
bad = [n for n, ok in checks if not ok]
print(f"\n{len(checks) - len(bad)}/{len(checks)} checks passed"); sys.exit(1 if bad else 0)
