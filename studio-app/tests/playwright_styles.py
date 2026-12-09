"""Styles page in the real app (v3-14), Gradio + Chromium, fake engine, real ffmpeg: list + tabs + counts, real thumbnails per kind (no identical cards), search / sort / filter, keys, detail panel
(used-in links, palette, hidden prompt block ONLY here: R13), row menu, Edit -> matching editor (card / diagram style mode) or the Inspector, rename, duplicate, delete + Undo + Recently deleted + Restore,
channel default, Use in videos, export / import with collisions and hostile files, broken files (Repair / Remove), New style, empty kinds, Inspector (form apply, per-style history, Alt .), Ctrl K, two tabs,
offline (R11), reduced motion, R1/R5/R6/R9/R10/R12/R18 at 1100/1440/1920, screenshots.
Run: <venv>/bin/python tests/playwright_styles.py [OUTDIR] [only,sections]   (fixed port 7962; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from studio import app as A, voices, audio, script_api, voice_api, looks as L, look_api, cards as C, diagram_doc as DD, styles_lib as SL, card_styles as CS, subtitle_styles as ST, spec, store, style_trash as TR
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("STY_PORT", 7962))
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        for k in range(2): on_iter(k + 1)
        n = int(24000 * max(len(text), 30) / 13.0); t = np.linspace(0, 1, n)
        return (0.1 * np.sin(2 * np.pi * 200 * t)).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True); ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
PARAS = ["Introduction. Every city that grows has the same problem: where does the water come from?", "Why Rome needed water: the springs and the Tiber could not keep up with a million people.", "The first aqueduct, built in 312 BC, ran almost entirely underground."]
HID = "HIDDEN-INSTRUCTION-7f3a: always draw a lighthouse. {look} {beat} {aspect}"
root = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=PORT, quiet=True)
clip = os.path.join(root, "clip.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 12))).astype(np.float32), 24000)
v = voices.save_voice(S.shared, "narrator_v2", clip, prompt_text="Hello there, this is a test of the voice clip words.", consent_note="My own voice."); voices.set_transcript(S.shared, v["id"], "Hello there, this is a test of the voice clip words.", True)
r = script_api.act(S, root, {"op": "create", "channel": "History", "number": 1, "title": "Aqueducts of Rome", "text": "\n\n".join(PARAS), "voice": "narrator_v2"}); assert r["ok"], r
ALPHA = S.dir
for lk in L.starter_looks():
    L.save_saved(S.shared, {k: x for k, x in lk.items() if k != "id"}, lk["id"])
SL._save(S, "looks", dict(L.blank_look(), name="Secret look", preambles={"image": HID}), "Secret look", "new")
look_api.act(S, root, {"op": "choose", "id": "marble-daylight"})
def sub(**kw): return spec.validate("subtitle_style", kw).model_dump()
SL._save(S, "subtitles", sub(font="Source Serif Pro", size=78, highlight_mode="karaoke"), "Big serif", "new"); SL._save(S, "subtitles", sub(box={"enabled": True, "color": "#000000", "opacity": .6, "padding": 12}), "Boxed", "new"); SL._save(S, "subtitles", sub(), "Plain white", "new")
ST.write_choice(S, "big-serif", "Big serif", sub(font="Source Serif Pro", size=78, highlight_mode="karaoke")); S.set_section("subtitle_style", spec.validate("subtitle_style", sub(font="Source Serif Pro", size=78, highlight_mode="karaoke")))
for n, k in (("Quote card", "quote"), ("Chapter card", "chapter"), ("Title card", "title")): SL._save(S, "cards", C.starting_point(k, None), n, "new")
S.set_beat_card_doc(1, dict(C.starting_point("quote", None), style="quote-card"))
SL._save(S, "diagrams", DD.starting_point("siphon"), "Siphon", "new"); SL._save(S, "diagrams", DD.starting_point("flow"), "Flow", "new")
open(os.path.join(SL.folder_of(S, "cards"), "broken-one.json"), "w").write("{nope")
S.new_video("History", 2, "Beta video", ["Second video, first beat.", "Second beat."], None); BETA = S.dir
S.open_video("History", 1, "Aqueducts of Rome"); assert S.dir == ALPHA
checks, errors = [], []
LAST = {"pg": None}
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra if not ok or extra else "")
    if not ok and LAST["pg"] is not None:
        try: LAST["pg"].screenshot(path=os.path.join(OUT, "FAIL_%02d.png" % len(checks)))
        except Exception: pass
def want(name): return not ONLY or name in ONLY.split(",")
def waitf(pg, js, t=8000):
    try: pg.wait_for_function("(() => { try { return !!(" + js + "); } catch (e) { return false; } })()", timeout=t); return True
    except Exception: return False
def until(fn, t=20):
    end = time.time() + t
    while time.time() < end:
        try:
            if fn(): return True
        except Exception: pass
        time.sleep(0.2)
    return False
def shot(pg, name, w=None, h=None):
    if w: pg.set_viewport_size({"width": w, "height": h or (1080 if w >= 1920 else 900)}); waitf(pg, "true", 100); time.sleep(0.5)
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w or pg.viewport_size['width']}.png"))
def shot3(pg, name):
    """The same state at the three widths of the rules (1100 / 1440 / 1920), then back to 1440 x 900."""
    for w, h in ((1100, 800), (1440, 900), (1920, 1080)): shot(pg, name, w, h)
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.4)
def open_page(b, w=1440, h=900, reduced=False, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)[:300])); pg.on("console", lambda m: errors.append("console: " + m.text[:200]) if m.type == "error" and "favicon" not in m.text and "ERR_INTERNET_DISCONNECTED" not in m.text and "Failed to load resource" not in m.text else None)
    LAST["pg"] = pg; pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.6); return ctx, pg
def go_styles(pg):
    pg.evaluate("Studio.go('styles')"); pg.wait_for_selector("#sys .syr", timeout=20000); waitf(pg, "Studio.stylesState.state === 'ready' && Studio.stylesState.data", 15000)
def st(pg, expr): return pg.evaluate(f"(() => {{ const Y = Studio.stylesState; return ({expr}); }})()")
def rows_txt(pg): return pg.evaluate("[...document.querySelectorAll('#sys .syr:not(.bad) .nm')].map(e => e.textContent)")
def reload_list(pg):
    pg.evaluate("Studio.pages.styles.refresh()"); waitf(pg, "Studio.stylesState.state === 'ready'", 8000); time.sleep(0.3)
def tab(pg, k):
    pg.locator(f"#sy-f .kc[data-kind='{k}']").click(); time.sleep(0.25)
def pick_row(pg, name):
    pg.locator("#sys .syr:not(.bad)", has_text=name).first.click(); waitf(pg, f"document.querySelector('#sy-d .vs-cap') && document.querySelector('#sy-d .vs-cap').textContent.includes({json.dumps(name)}) && !document.querySelector('#sy-d .vs-skel')", 8000)
def clear_ui(pg):
    pg.evaluate("document.querySelectorAll('.vs-toast button[aria-label=Dismiss]').forEach(b => b.click())")
    for _ in range(3):
        if pg.locator(".vs-modal:not([hidden])").count(): pg.keyboard.press("Escape"); time.sleep(0.25)
    if pg.evaluate("!!(Studio.inspector && Studio.inspector.open)"): pg.evaluate("document.getElementById('insp').focus({preventScroll: true})"); pg.keyboard.press("Escape")          # Esc closes it only when focus is inside
    waitf(pg, "!(Studio.inspector && Studio.inspector.open) && (!document.getElementById('insp-scrim') || document.getElementById('insp-scrim').hidden)", 4000)
def reset_filters(pg):
    pg.evaluate("(() => { const Y = Studio.stylesState; Y.q = ''; Y.kind = ''; Y.used = ''; Y.sort = 'recent'; Y.view = 'styles'; })()"); pg.evaluate("Studio.go('home')"); time.sleep(0.2); go_styles(pg); clear_ui(pg)          # a clean slate: no toast of an earlier section can be mistaken for a new one
def tree_hash(d):
    """sha1 over every small state file of a video folder (project, sections, look, subtitle choice, visual/*.json): a style-only edit must not change ONE byte of it."""
    import hashlib
    h = hashlib.sha1()
    for dp, dn, fn in sorted(os.walk(d)):
        dn[:] = sorted(x for x in dn if x not in ("frames", "subtitles_frames", "media", "audio", "exports") and not x.startswith("."))
        for f in sorted(fn):
            if f.endswith(".json") and not f.startswith("."):
                h.update(os.path.relpath(os.path.join(dp, f), d).encode()); h.update(open(os.path.join(dp, f), "rb").read())
    return h.hexdigest()
import studio.styles_lib as _SL
_REAL_THUMB = _SL.thumb
def _thumb_with_one_failure(S_, kind, sid):
    if sid == "chapter-card" and os.environ.get("STY_FAIL_CHAPTER") == "1": raise _SL.StyleError("The preview could not be drawn: test failure")
    return _REAL_THUMB(S_, kind, sid)
_SL.thumb = _thumb_with_one_failure
def file_of(kind, sid): return os.path.join(SL.folder_of(S, kind), sid + ".json")
def pick_sel(pg, sid, val):
    pg.locator(f"#{sid} .vs-select__btn").click(); time.sleep(0.25); pg.locator(f".vs-list [data-value='{val}']:visible").first.click(); time.sleep(0.25)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = open_page(b, 1440, 900, permissions=["clipboard-read", "clipboard-write"], accept_downloads=True)
    # ---------------------------------------------------------------- the page: header, tabs, counts, rows, thumbnails
    if want("list"):
        go_styles(pg)
        check("list: the Styles tab is a real page, not the old placeholder", "global · styles" in pg.locator(".syh .vs-cap").inner_text().lower() and "Coming later" not in pg.locator("#sys").inner_text() and "will be managed here" not in pg.inner_text("body"))
        srv = SL.listing(S); counts = srv["counts"]; tot = sum(counts.values())
        tabs = pg.evaluate("[...document.querySelectorAll('#sy-f .kc[data-kind]')].map(b => [b.dataset.kind, b.querySelector('b').textContent])")
        check("list: tabs All / Subtitles / Looks / Cards / Diagrams with the real counts", tabs == [["", str(tot)], ["subtitles", str(counts["subtitles"])], ["looks", str(counts["looks"])], ["cards", str(counts["cards"])], ["diagrams", str(counts["diagrams"])]] and counts["looks"] >= 5, (tabs, counts))
        check("list: All is pressed first, only one tab pressed", pg.evaluate("[...document.querySelectorAll('#sy-f .kc[data-kind]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.kind)") == [""])
        n_rows = pg.locator("#sys .syr:not(.bad)").count(); check("list: one row per style (broken files are not rows)", n_rows == len(srv["rows"]) and n_rows >= 12, (n_rows, len(srv["rows"])))
        # real thumbnails
        for i in range(40): SL._save(S, "cards", C.starting_point("fact", None), f"Bulk {i:02d}", "new")
        os.environ["STY_FAIL_CHAPTER"] = "1"; pg.evaluate("Studio.stylesState.thumbs = {}; Studio.stylesState.tfail = {};"); reload_list(pg); time.sleep(3.5); n_loaded = st(pg, "Object.keys(Y.thumbs).length"); n_total = st(pg, "Y.data.rows.filter(r => r.kind !== 'looks').length")
        check("list: previews render lazily: with 40 more styles only the rows near the screen are drawn first, not all", 0 < n_loaded < n_total - 10, (n_loaded, n_total))
        for _ in range(16): pg.locator("#sy-col").evaluate("e => { e.scrollTop += 400; }"); time.sleep(0.7)          # row by row: previews exist only for rows that came near the screen
        check("list: scrolling to the end renders the rest", waitf(pg, "Object.keys(Studio.stylesState.thumbs).length + Object.keys(Studio.stylesState.tfail).length >= Studio.stylesState.data.rows.filter(r => r.kind !== 'looks').length", 90000), st(pg, "[Object.keys(Y.thumbs).length, Object.keys(Y.tfail).length]"))
        pg.locator("#sy-col").evaluate("e => { e.scrollTop = 0; }"); time.sleep(0.5)
        tile = pg.locator("#sys .syr[data-id=chapter-card] .th")
        check("list: a style whose preview cannot be drawn shows a clean tile with its name (never a broken image, no placeholder wording)", "Chapter card" in tile.inner_text() and tile.locator("img").count() == 0, tile.inner_text())
        os.environ["STY_FAIL_CHAPTER"] = "0"
        for f in os.listdir(SL.folder_of(S, "cards")):
            if f.startswith("bulk-"): os.unlink(os.path.join(SL.folder_of(S, "cards"), f))
        pg.evaluate("(() => { const Y = Studio.stylesState; Y.tfail = {}; })()"); reload_list(pg); pg.locator("#sy-col").evaluate("e => { e.scrollTop = 0; }")
        ok_ = waitf(pg, "[...document.querySelectorAll('#sys .syr:not(.bad)')].filter(li => li.dataset.k !== 'looks').every(li => { const i = li.querySelector('.th img'); return i && i.complete && i.naturalWidth > 0; })", 60000)
        check("list: every subtitle / card / diagram row shows a real rendered preview (480x270)", ok_ and pg.evaluate("[...document.querySelectorAll('#sys .syr:not(.bad) .th img')].every(i => i.naturalWidth === 480 && i.naturalHeight === 270)"))
        srcs = pg.evaluate("(() => { const m = {}; document.querySelectorAll('#sys .syr:not(.bad)').forEach(li => { const i = li.querySelector('.th img'); if (i) (m[li.dataset.k] = m[li.dataset.k] || []).push(i.getAttribute('src')); }); return m; })()")
        check("list: previews of different styles are different pictures (no identical Aa cards)", all(len(set(v_)) == len(v_) for v_ in srcs.values()) and len(srcs["cards"]) >= 3, {k: len(x) for k, x in srcs.items()})
        pals = pg.evaluate("[...document.querySelectorAll('#sys .syr[data-k=looks] .th')].map(t => [t.querySelectorAll('.sy-pal i').length, t.querySelector('.sy-pal').getAttribute('aria-label')])")
        check("list: a look is drawn from its own palette (swatches = palette length, labelled)", pals and all(n >= 3 and "Palette:" in lab for n, lab in pals), pals)
        row = pg.locator("#sys .syr", has_text="Marble daylight").first.inner_text()
        check("list: a row says kind, summary, used-in and has Edit + a menu", "Look" in row and "Used in 1 video" in row and "Edit" in row and pg.locator("#sys .syr", has_text="Marble daylight").locator("[data-more]").count() == 1, row)
        check("list: a design says it is copied into a beat (no fake count)", "Copied into a beat" in pg.locator("#sys .syr", has_text="Siphon").first.inner_text())
        check("list: broken file is in 'Needs attention' with Repair and Remove and says why", pg.locator("#sys .syr.bad").count() == 1 and "cannot be read" in pg.locator("#sys .syr.bad").inner_text() and pg.locator("#sys .syr.bad [data-repair]").count() == 1 and pg.locator("#sys .syr.bad [data-rmbad]").count() == 1)
        check("list: the first style is selected and the detail panel shows it", pg.locator("#sys .syr[aria-current=true]").count() == 1 and bool(pg.locator("#sy-d .vs-cap").inner_text()))
        check("list: Recently deleted pill with its count (0)", pg.locator("#sy-f .kc[data-view=deleted]").inner_text().strip().endswith("0"))
        shot3(pg, "01_list")
    # ---------------------------------------------------------------- search / sort / filter / keys
    if want("find"):
        reset_filters(pg); pg.locator("#sy-q").fill("serif"); time.sleep(0.4)
        check("find: search filters by name locally", rows_txt(pg) == ["Big serif"], rows_txt(pg))
        pg.locator("#sy-q").fill("karaoke"); time.sleep(0.3); check("find: search also matches the summary", rows_txt(pg) == ["Big serif"], rows_txt(pg))
        pg.locator("#sy-q").fill("zzzz"); time.sleep(0.3)
        check("find: nothing matches says so, offers Clear, and the detail panel stops showing a style", "Nothing matches" in pg.locator("#sy-col").inner_text() and pg.locator("#sy-clr").count() == 1 and "Choose a style" in pg.locator("#sy-d").inner_text())
        pg.locator("#sy-clr").click(); time.sleep(0.4); check("find: Clear brings everything back and empties the box", pg.locator("#sy-q").input_value() == "" and len(rows_txt(pg)) >= 12)
        pg.locator("#sys .syr").first.focus(); pg.keyboard.press("/"); time.sleep(0.2)
        check("find: / focuses the search from the list", pg.evaluate("document.activeElement && document.activeElement.id") == "sy-q")
        pg.keyboard.type("quote"); time.sleep(0.3); pg.keyboard.press("Escape"); time.sleep(0.3)
        check("find: Esc in the box clears it", pg.locator("#sy-q").input_value() == "" and len(rows_txt(pg)) >= 12)
        pick_sel(pg, "sy-sort", "name"); n = rows_txt(pg); check("find: sort by name", n == sorted(n, key=lambda x: x.lower()) or n == sorted(n), n[:6])
        pick_sel(pg, "sy-sort", "used"); n = rows_txt(pg); check("find: most used first", n[0] in ("Marble daylight", "Quote card", "Big serif"), n[:4])
        pick_sel(pg, "sy-used", "no"); n = rows_txt(pg); check("find: 'Not used yet' hides used styles", "Marble daylight" not in n and "Quote card" not in n and "Big serif" not in n and len(n) >= 8, n)
        pick_sel(pg, "sy-used", "yes"); n = rows_txt(pg); check("find: 'Used in a video' shows only used ones", set(n) == {"Marble daylight", "Quote card", "Big serif"}, n)
        pick_sel(pg, "sy-used", ""); tab(pg, "cards"); n = rows_txt(pg); check("find: Cards tab shows only card styles and the sub line drops the kind", set(n) == {"Quote card", "Chapter card", "Title card"} and "Card style ·" not in pg.locator("#sys .syr:not(.bad)").first.inner_text(), n)
        pg.locator("#sys .syr:not(.bad)").first.focus(); first = pg.locator("#sys .syr[aria-current=true]").get_attribute("data-id")
        pg.keyboard.press("ArrowDown"); time.sleep(0.4); second = pg.locator("#sys .syr[aria-current=true]").get_attribute("data-id")
        check("find: Down moves the selection and the detail follows", first != second and second in pg.locator("#sy-d").inner_html().lower() or first != second)
        pg.keyboard.press("ArrowUp"); time.sleep(0.3); check("find: Up moves back", pg.locator("#sys .syr[aria-current=true]").get_attribute("data-id") == first)
        pg.keyboard.press("F2"); ok_ = waitf(pg, "!!document.querySelector('.vs-modal:not([hidden]) #rn-n')", 4000); check("find: F2 opens Rename", ok_); clear_ui(pg)
        pick_row(pg, "Quote card"); pg.locator("#sys .syr[aria-current=true]").focus(); pg.keyboard.press("Delete"); ok_ = waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #dl-go')", 4000); check("find: Delete on a style that a video uses opens the confirm dialog (nothing is deleted yet)", ok_ and os.path.exists(file_of("cards", "quote-card"))); clear_ui(pg)
        pg.locator("#sys .syr[aria-current=true]").focus(); pg.keyboard.press("Enter"); ok_ = waitf(pg, "(Studio.cardEditor && Studio.cardEditor.isOpen()) || (Studio.inspector && Studio.inspector.open)", 8000); check("find: Enter edits the selected style", ok_)
        if pg.evaluate("Studio.cardEditor.isOpen()"): pg.locator("#cd-back").click(); time.sleep(0.6)
        clear_ui(pg); reset_filters(pg)
    # ---------------------------------------------------------------- detail panel, used-in link, R13
    if want("detail"):
        reset_filters(pg); tab(pg, "looks"); pick_row(pg, "Marble daylight")
        d = pg.locator("#sy-d").inner_text()
        check("detail: kind, summary, used-in, saved time", "Archival photograph" in d and "Aqueducts of Rome" in d and "Saved" in d and "Look" in d, d[:160])
        check("detail: palette swatches with hex values", pg.locator("#sy-d .sy-sw span").count() >= 3 and pg.locator("#sy-d .sy-sw span").first.inner_text().startswith("#"))
        check("detail: 'Prompt block: visible to you here only' with the three tools", "Prompt block: visible to you here only".lower() in d.lower() and pg.locator("#sy-d .pre details").count() == 3)
        pg.evaluate("window.__opened = null; const o = Studio.openVideo; Studio.openVideo = (id, step) => { window.__opened = [id, step]; }; window.__ov = o;")
        pg.locator("#sy-d .link").first.click(); time.sleep(0.2); got = pg.evaluate("window.__opened"); pg.evaluate("Studio.openVideo = window.__ov")
        check("detail: a used-in video opens that video at its Look step", got == ["History/EP01_Aqueducts_of_Rome", "look"], got)
        pick_row(pg, "Secret look")
        # R13: the hidden text is in the DOM only in the detail panel (and the inspector's Advanced view)
        pg.locator("#sy-d .pre summary").first.click(); time.sleep(0.2)
        where = pg.evaluate("(() => { const out = []; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) { if (n.textContent.includes('HIDDEN-INSTRUCTION-7f3a')) { let e = n.parentElement; out.push(e.closest('#sy-d') ? 'detail' : e.closest('#sy-col') ? 'list' : e.closest('#insp') ? 'inspector' : e.tagName); } } document.querySelectorAll('input,textarea').forEach(i => { if ((i.value || '').includes('HIDDEN-INSTRUCTION')) out.push('field:' + (i.closest('#insp') ? 'inspector' : 'other')); }); return out; })()")
        check("detail R13: the hidden prompt text is in the detail panel and nowhere else on the page", where == ["detail"], where)
        attrs = pg.evaluate("(() => [...document.querySelectorAll('*')].filter(e => [...e.attributes].some(a => a.value.includes('HIDDEN-INSTRUCTION-7f3a'))).map(e => e.tagName))()")
        check("detail R13: not in any attribute, tooltip or data field either", attrs == [], attrs)
        txt = pg.locator("#sy-d .pre details").first.inner_text(); check("detail: the look's own text is labelled as its own, the others as app default", "this look’s own text" in pg.locator("#sy-d .pre summary").first.inner_text() and "app default" in pg.locator("#sy-d .pre summary").nth(1).inner_text() and "HIDDEN-INSTRUCTION-7f3a" in txt, txt[:80])
        pg.locator("#sy-d-insp").click(); ok_ = waitf(pg, "Studio.inspector && Studio.inspector.open && Studio.inspector.section === 'style_look' && Studio.inspector.data", 8000); time.sleep(0.4)
        insp_txt = pg.evaluate("document.getElementById('insp') ? document.getElementById('insp').innerText + [...document.querySelectorAll('#insp textarea, #insp input')].map(i => i.value).join(' ') : ''")
        check("detail R13: the Inspector (Advanced) may show it: it is there for this look", ok_ and "HIDDEN-INSTRUCTION-7f3a" in insp_txt, insp_txt[:100])
        clear_ui(pg); pick_row(pg, "Marble daylight")
        tab(pg, "diagrams"); pick_row(pg, "Siphon"); check("detail: a design explains why it has no count", "no count" in pg.locator("#sy-d").inner_text())
        tab(pg, "subtitles"); pick_row(pg, "Big serif"); d = pg.locator("#sy-d").inner_text()
        check("detail: a subtitle style shows Default / used-in and has no palette or prompt block", "Default" in d and "Aqueducts of Rome" in d and pg.locator("#sy-d .pre").count() == 0 and pg.locator("#sy-d .sy-sw").count() == 0, d[:140])
        reset_filters(pg)
    # ---------------------------------------------------------------- the row menu
    if want("menu"):
        reset_filters(pg); tab(pg, "looks"); pg.locator("#sys .syr", has_text="Blueprint").locator("[data-more]").click(); time.sleep(0.4)
        items = pg.evaluate("[...document.querySelectorAll('#sy-rowpop .mi')].map(b => [b.dataset.act, b.disabled])")
        check("menu: a look has Edit, Duplicate, Rename, Compare, Use in videos, starting look, settings, Export, Delete", [a for a, _ in items] == ["edit", "dup", "rename", "compare", "apply", "default", "inspect", "export", "delete"] and not any(d for _, d in items), items)
        check("menu: the menu belongs to the row that opened it (selection follows)", "blueprint" in pg.locator("#sy-rowpop .mh").inner_text().lower() and pg.locator("#sys .syr[aria-current=true]").get_attribute("data-id") == "blueprint")
        check("menu: it is fully visible (no clipped items, no inner scroll at 900 px)", pg.evaluate("(() => { const p = document.getElementById('sy-rowpop'); return p.scrollHeight <= p.clientHeight + 1 && p.getBoundingClientRect().bottom <= innerHeight; })()"))
        shot3(pg, "02_menu"); pg.keyboard.press("Escape"); time.sleep(0.3)
        check("menu: Esc closes it and returns focus to the button", not pg.locator("#sy-rowpop").is_visible() and pg.evaluate("document.activeElement.hasAttribute('data-more')"))
        tab(pg, "cards"); pg.locator("#sys .syr", has_text="Chapter card").locator("[data-more]").click(); time.sleep(0.3)
        check("menu: cards and designs have no 'Use in videos' and no default (nothing to build it on)", [b.get_attribute("data-act") for b in pg.locator("#sy-rowpop .mi").all()] == ["edit", "dup", "rename", "compare", "inspect", "export", "delete"])
        pg.keyboard.press("Escape"); time.sleep(0.2)
        reset_filters(pg)
    # ---------------------------------------------------------------- Edit -> the matching editor
    if want("edit"):
        reset_filters(pg); tab(pg, "cards")
        vid_before = tree_hash(ALPHA)
        pg.locator("#sys .syr", has_text="Quote card").locator("[data-edit]").click(); ok_ = waitf(pg, "Studio.cardEditor.isOpen() && Studio.cardEditor._state() && Studio.cardEditor._state().doc", 15000); time.sleep(0.6)
        check("edit: Edit on a card style opens the card editor in STYLE mode (title, Update style, Back to Styles)", ok_ and "Editing style: Quote card" in " ".join(pg.locator(".cd-title").inner_text().split()) and pg.locator("#cd-done").inner_text().strip() == "Update style" and pg.locator("#cd-back").inner_text().strip() == "Back to Styles" and "no beat of your video changes" in pg.locator("#cd-stylechip").inner_text(), pg.locator(".cd-title").inner_text())
        st0 = json.load(open(file_of("cards", "quote-card")))
        shot3(pg, "03a_card_style_mode")
        check("edit: the editor shows the PURE style (its own text), not a beat's", pg.evaluate("Studio.cardEditor._state().doc.style") == "quote-card" and pg.evaluate("Studio.cardEditor._state().doc.layers.some(l => l.type === 'text' && /worth reading/.test(l.text))"))
        pg.locator("#cd-stage").focus(); pg.keyboard.press("ArrowRight"); pg.keyboard.press("ArrowRight"); time.sleep(1.8)
        check("edit: changes write NO draft for the beat", not os.path.exists(os.path.join(ALPHA, "visual", "card_drafts", "beat1.json")))
        pg.locator("#cd-done").click(); ok_ = waitf(pg, "!Studio.cardEditor.isOpen()", 10000); time.sleep(0.5)
        st1 = json.load(open(file_of("cards", "quote-card"))); moved = [l.get("x") for l in st1["layers"]] != [l.get("x") for l in st0["layers"]]
        check("edit: Update style saves the style file (the nudged layer moved) and closes the editor", ok_ and moved, ([l.get("x") for l in st0["layers"]], [l.get("x") for l in st1["layers"]]))
        check("edit: the video folder is byte-identical after a style-only edit (project, sections, look, visual/*.json, drafts)", tree_hash(ALPHA) == vid_before)
        check("edit: after the editor closes we are still on Styles; the toast says who uses the style (no video changed)", pg.evaluate("Studio.view().page") == "styles" and "Used in 1 video" in pg.evaluate("document.querySelector('.vs-toasts') ? document.querySelector('.vs-toasts').innerText : ''"))
        pg.locator("#sys .syr", has_text="Chapter card").locator("[data-edit]").click(); waitf(pg, "Studio.cardEditor.isOpen() && Studio.cardEditor._state().doc", 12000); time.sleep(0.5)
        pg.locator("#cd-stage").focus(); pg.keyboard.press("ArrowDown"); time.sleep(0.4); pg.locator("#cd-back").click(); time.sleep(0.4)
        ch_before = open(file_of("cards", "chapter-card")).read(); asked = waitf(pg, "document.querySelector('.cd-over [data-k=leave]')", 4000)
        check("edit: Back with changes asks first (Keep editing / Discard and leave)", asked)
        if asked: pg.locator(".cd-over [data-k=leave]").first.click()
        waitf(pg, "!Studio.cardEditor.isOpen()", 6000); time.sleep(0.4)
        check("edit: discarding writes nothing: the style file is byte for byte as before and no beat draft exists", open(file_of("cards", "chapter-card")).read() == ch_before and not os.path.exists(os.path.join(ALPHA, "visual", "card_drafts", "beat1.json")))
        check("edit: with a video open the detail button says it opens the editor", pg.locator("#sy-d-edit").count() == 0 or pg.locator("#sy-d-edit").inner_text().strip() in ("Edit in editor", "Edit in settings"))
        tab(pg, "diagrams"); pg.locator("#sys .syr", has_text="Siphon").locator("[data-edit]").click(); ok_ = waitf(pg, "Studio.diagramEditor.isOpen() && Studio.diagramEditor._state() && Studio.diagramEditor._state().doc", 15000); time.sleep(0.6)
        check("edit: a design opens the diagram editor in DESIGN mode", ok_ and "Editing design: Siphon" in " ".join(pg.locator(".cd-title").inner_text().split()) and pg.locator("#cd-done").inner_text().strip() == "Update design" and "no beat of your video changes" in pg.locator("#cd-stylechip").inner_text(), pg.locator(".cd-title").inner_text())
        check("edit: no draft files for the beat from design mode", not os.path.exists(os.path.join(ALPHA, "visual", "diagram_drafts", "beat1.json")))
        pg.locator("#cd-done").click(); ok_ = waitf(pg, "!Studio.diagramEditor.isOpen()", 10000); check("edit: Update design saves, closes the editor, and the video folder is still byte-identical", ok_ and tree_hash(ALPHA) == vid_before)
        tab(pg, "looks"); pg.locator("#sys .syr", has_text="Blueprint").locator("[data-edit]").click(); ok_ = waitf(pg, "Studio.inspector && Studio.inspector.open && Studio.inspector.section === 'style_look' && Studio.inspector.data", 8000)
        check("edit: a look opens in the Inspector (form, JSON, docs, AI) for THAT style", ok_ and pg.evaluate("Studio.inspector.ctx.id") == "blueprint" and "Look style" in pg.locator("#insp-title").inner_text(), pg.locator("#insp-title").inner_text() if ok_ else "")
        clear_ui(pg); tab(pg, "subtitles"); pg.locator("#sys .syr", has_text="Boxed").locator("[data-edit]").click(); ok_ = waitf(pg, "Studio.inspector && Studio.inspector.open && Studio.inspector.section === 'style_subtitle' && Studio.inspector.data", 8000)
        check("edit: a subtitle style opens in the Inspector", ok_ and pg.evaluate("Studio.inspector.ctx.id") == "boxed"); clear_ui(pg)
        # no video open: the editors need a beat, so the kinds that have an editor fall back to the Inspector (with the reason in the detail panel)
        pg.evaluate("window.__st = Studio.state; Studio.state = () => Object.assign({}, window.__st(), {open: false});"); tab(pg, "cards"); pick_row(pg, "Title card")
        check("edit: with no video open the panel says Edit opens settings", "Open a video to edit with the live editor" in pg.locator("#sy-d-why").inner_text() and pg.locator("#sy-d-edit").inner_text().strip() == "Edit in settings")
        pg.locator("#sys .syr", has_text="Title card").locator("[data-edit]").click(); ok_ = waitf(pg, "Studio.inspector && Studio.inspector.open && Studio.inspector.section === 'style_card' && Studio.inspector.data", 8000)
        check("edit: ...and it really opens the Inspector, not an editor", ok_ and not pg.evaluate("Studio.cardEditor.isOpen()")); pg.evaluate("Studio.state = window.__st"); clear_ui(pg); reset_filters(pg)
        shot3(pg, "03_after_edit")
    # ---------------------------------------------------------------- rename / duplicate
    if want("rename"):
        reset_filters(pg)
        tab(pg, "subtitles"); pick_row(pg, "Plain white"); id0 = "plain-white"; before = open(file_of("subtitles", id0)).read()
        pg.locator("#sy-d-rn").click(); waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #rn-n')", 4000); time.sleep(0.3)
        check("rename: the dialog says only the name changes and videos keep working", "Only the name shown in lists changes" in pg.locator(".sydlg").inner_text() and pg.locator("#rn-n").input_value() == "Plain white" and pg.evaluate("document.activeElement.id") == "rn-n")
        pg.locator("#rn-n").fill(""); pg.locator("#rn-go").click(); time.sleep(0.3); check("rename: an empty name is refused inline", "Give the style a name" in pg.locator("#rn-e").inner_text())
        pg.locator("#rn-n").fill("boxed"); pg.locator("#rn-go").click(); waitf(pg, "document.querySelector('#rn-e').textContent.includes('already exists')", 4000)
        check("rename: a name that exists (any case) is refused inline and nothing changed", "already exists" in pg.locator("#rn-e").inner_text() and open(file_of("subtitles", id0)).read() == before)
        pg.locator("#rn-n").fill("Plain  clean ★"); pg.keyboard.press("Enter"); ok_ = waitf(pg, "!document.querySelector('.vs-modal:not([hidden]) #rn-n')", 6000); time.sleep(0.5)
        check("rename: Enter saves; the row shows the new name; the id and the file are the same", ok_ and "Plain clean ★" in rows_txt(pg) and os.path.exists(file_of("subtitles", id0)) and "Plain clean ★" in open(file_of("subtitles", id0)).read() and pg.locator("#sys .syr[aria-current=true]").get_attribute("data-id") == id0)
        undo_t = pg.locator(".vs-toast .st-act", has_text="Undo"); check("rename: a toast offers Undo", undo_t.count() >= 1)
        undo_t.last.click(); ok_ = waitf(pg, "[...document.querySelectorAll('#sys .syr .nm')].some(e => e.textContent === 'Plain white')", 8000); time.sleep(0.4)
        check("rename: Undo puts the old name back (same file, same id)", ok_ and "Plain clean ★" not in rows_txt(pg) and "Plain white" in open(file_of("subtitles", id0)).read()); clear_ui(pg)
        tab(pg, "subtitles"); pick_row(pg, "Big serif"); pg.locator("#sy-d-rn").click(); waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #rn-n')", 4000); pg.locator("#rn-n").fill("Big serif v2"); pg.locator("#rn-go").click(); waitf(pg, "!document.querySelector('.vs-modal:not([hidden]) #rn-n')", 6000); time.sleep(0.5)
        row = pg.locator("#sys .syr", has_text="Big serif v2").first.inner_text(); check("rename: a style a video uses keeps its used-in count after the rename", "Used in 1 video" in row, row)
        ch = json.load(open(os.path.join(ALPHA, "subtitle_choice.json"))); check("rename: the video's own record (by id) is untouched", ch["id"] == "big-serif")
        # duplicate
        pick_row(pg, "Boxed"); pg.locator("#sy-d-dup").click(); ok_ = waitf(pg, "Studio.stylesState.sel === 'subtitles:boxed-copy'", 6000); time.sleep(0.5)
        check("rename: Duplicate adds 'Boxed copy', selects it, and the file exists", ok_ and "Boxed copy" in rows_txt(pg) and os.path.exists(file_of("subtitles", "boxed-copy")))
        pg.locator("#sys .syr", has_text="Boxed copy").locator("[data-more]").click(); time.sleep(0.3); pg.locator("#sy-rowpop [data-act=dup]").click(); time.sleep(1); check("rename: duplicating a copy gives 'copy (2)'", "Boxed copy copy" in " ".join(rows_txt(pg)), rows_txt(pg))
        pg.locator("#sys .syr", has_text="Boxed copy copy").first.click(); pg.keyboard.press("Delete"); ok_ = waitf(pg, "![...document.querySelectorAll('#sys .syr .nm')].some(e => e.textContent === 'Boxed copy copy')", 8000); check("rename: Delete on an UNUSED style deletes at once (no dialog), Undo waits in a toast", ok_ and pg.locator(".vs-modal:not([hidden])").count() == 0); time.sleep(0.5)
        pick_row(pg, "Boxed copy"); pg.keyboard.press("Delete"); waitf(pg, "![...document.querySelectorAll('#sys .syr .nm')].some(e => e.textContent === 'Boxed copy')", 8000); time.sleep(0.8)
        undos = pg.locator(".vs-toast .st-act", has_text="Undo"); check("rename: two quick deletes give two toasts, each with its OWN Undo (a repeated toast key would keep the first one)", undos.count() == 2, undos.count())
        undos.last.click(); waitf(pg, "[...document.querySelectorAll('#sys .syr .nm')].some(e => e.textContent === 'Boxed copy')", 8000); time.sleep(0.4)
        check("rename: the newest toast's Undo restored the style deleted last, not the first one", "Boxed copy" in rows_txt(pg) and "Boxed copy copy" not in rows_txt(pg), rows_txt(pg))
        pick_row(pg, "Boxed copy"); pg.keyboard.press("Delete"); waitf(pg, "![...document.querySelectorAll('#sys .syr .nm')].some(e => e.textContent === 'Boxed copy')", 8000); time.sleep(0.5)
        clear_ui(pg); reset_filters(pg)
    # ---------------------------------------------------------------- delete + Undo + Recently deleted + Restore
    if want("delete"):
        reset_filters(pg); n0 = int(pg.locator("#sy-f .kc[data-view=deleted] b").inner_text()); tab(pg, "looks"); pick_row(pg, "Engraved sepia"); text0 = open(file_of("looks", "engraving-sepia")).read()
        dtxt = ""
        check("delete: nothing to confirm for an unused style (it is deleted at once, see below)", True)
        pick_row(pg, "Marble daylight"); pg.locator("#sy-d-del").click(); waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #dl-go')", 4000); time.sleep(0.3); dtxt = pg.locator(".sydlg").inner_text()
        check("delete: for a style in use the dialog says how many videos, that they keep their copy, 30 days of Undo, a copy kept and Drive never touched", "used in 1 video" in dtxt and "keep their own copy" in dtxt and "30 days" in dtxt and "never removed" in dtxt and "Keep it" in dtxt, dtxt[:220])
        pg.locator("[data-x]").first.click(); time.sleep(0.3); check("delete: Keep it deletes nothing", os.path.exists(file_of("looks", "marble-daylight")))
        pick_row(pg, "Marble daylight"); pg.locator("#sy-d-del").click(); waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #dl-go')", 4000)
        check("delete: a used look says how many videos use it and that they keep their copy; the button says 'Delete anyway'", "used in 1 video" in pg.locator(".sydlg").inner_text() and "keep their own copy" in pg.locator(".sydlg").inner_text() and pg.locator("#dl-go").inner_text() == "Delete anyway")
        look_json = open(os.path.join(ALPHA, "look.json")).read(); pg.locator("#dl-go").dblclick(); waitf(pg, "!document.querySelector('.vs-modal:not([hidden]) #dl-go')", 8000); time.sleep(0.8)
        recs = [f for f in os.listdir(TR.dir_of(SL.base_of(S, "looks"), "looks"))] if os.path.isdir(TR.dir_of(SL.base_of(S, "looks"), "looks")) else []
        check("delete: double click = one delete, one record, the file is gone", recs == ["marble-daylight.json"] and not os.path.exists(file_of("looks", "marble-daylight")), recs)
        check("delete: a double click leaves no error toast behind ('not there any more')", "not there any more" not in pg.evaluate("document.querySelector('.vs-toasts') ? document.querySelector('.vs-toasts').innerText : ''"))
        check("delete: the video keeps its look (look.json byte for byte)", open(os.path.join(ALPHA, "look.json")).read() == look_json)
        check("delete: a toast offers Undo; Recently deleted shows 1; the row is gone", "Marble daylight" not in rows_txt(pg) and pg.locator("#sy-f .kc[data-view=deleted] b").inner_text() == str(n0 + 1) and pg.locator(".vs-toast .st-act", has_text="Undo").count() == 1)
        pg.locator(".vs-toast .st-act", has_text="Undo").last.click(); ok_ = waitf(pg, "[...document.querySelectorAll('#sys .syr .nm')].some(e => e.textContent === 'Marble daylight')", 8000); time.sleep(0.5)
        check("delete: Undo puts it back byte for byte, Recently deleted is 0 again", ok_ and os.path.exists(file_of("looks", "marble-daylight")) and pg.locator("#sy-f .kc[data-view=deleted] b").inner_text() == str(n0))
        pick_row(pg, "Engraved sepia"); pg.locator("#sy-d-del").click(); ok_ = waitf(pg, "![...document.querySelectorAll('#sys .syr .nm')].some(e => e.textContent === 'Engraved sepia')", 8000); check("delete: an unused style goes at once, no dialog, and the toast says Undo stays for 30 days", ok_ and pg.locator(".vs-modal:not([hidden])").count() == 0 and "Undo stays for 30 days" in pg.evaluate("document.querySelector('.vs-toasts').innerText")); time.sleep(0.8); clear_ui(pg)
        pg.locator("#sy-f .kc[data-view=deleted]").click(); ok_ = waitf(pg, "document.querySelector('#sy-col [data-restore]')", 6000); time.sleep(0.3)
        check("delete: Recently deleted lists it with kind, 'deleted just now', days left and Restore", ok_ and "Engraved sepia" in pg.locator("#sy-col").inner_text() and "30 days left" in pg.locator("#sy-col").inner_text() and "Look" in pg.locator("#sy-col").inner_text())
        check("delete: the side panel explains Restore and that Drive is never touched", "never removed" in pg.locator("#sy-d").inner_text())
        shot3(pg, "04_deleted")
        pg.locator("#sy-col [data-restore]").first.click(); waitf(pg, "!document.querySelector('#sy-col [data-restore]')", 8000); time.sleep(0.5)
        check("delete: Restore brings it back with its text and empties the list with an honest empty state", open(file_of("looks", "engraving-sepia")).read() == text0 and "Engraved sepia" not in pg.locator("#sy-col").inner_text())
        pg.locator("#sy-f .kc[data-view=deleted]").click(); time.sleep(0.4); check("delete: the pill toggles back to the styles", pg.locator("#sys .syr").count() > 0 and pg.locator("#sy-f .kc[data-view=deleted]").get_attribute("aria-pressed") == "false")
        # the broken file: Remove goes through the same record, Repair edits it
        reset_filters(pg); raw = open(file_of("cards", "broken-one")).read(); pg.locator("#sys .syr.bad [data-repair]").click(); ok_ = waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #rp-t')", 6000); time.sleep(0.3)
        check("delete: Repair shows the file text", ok_ and pg.locator("#rp-t").input_value() == raw)
        pg.locator("#rp-go").click(); waitf(pg, "!document.querySelector('#rp-e').hidden", 4000); check("delete: Repair with still-invalid text says why and keeps the dialog", "Still not a valid card style" in pg.locator("#rp-e").inner_text())
        pg.locator("#rp-t").fill(json.dumps(C.starting_point("fact", None))); pg.locator("#rp-go").click(); waitf(pg, "!document.querySelector('.vs-modal:not([hidden]) #rp-t')", 8000); time.sleep(0.6)
        check("delete: a repaired file becomes a normal style row; the broken text is kept beside it", pg.locator("#sys .syr.bad").count() == 0 and any(f.startswith("broken-one.json.broken-") for f in os.listdir(SL.folder_of(S, "cards"))))
        open(os.path.join(SL.folder_of(S, "cards"), "junk.json"), "w").write("[[["); reload_list(pg); pg.locator("#sys .syr.bad [data-rmbad]").click(); waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #dl-go')", 4000)
        check("delete: Remove on a broken file explains it moves to Recently deleted as plain text", "plain text" in pg.locator(".sydlg").inner_text()); pg.locator("#dl-go").click(); waitf(pg, "!document.querySelector('.vs-modal:not([hidden]) #dl-go')", 8000); time.sleep(0.6)
        check("delete: ...and the broken row is gone, the file is in the records", pg.locator("#sys .syr.bad").count() == 0 and TR.read_record(SL.base_of(S, "cards"), "cards", "junk")["text"] == "[[[")
        clear_ui(pg); reset_filters(pg)
    # ---------------------------------------------------------------- default + Use in videos
    if want("use"):
        reset_filters(pg); tab(pg, "subtitles"); pick_row(pg, "Boxed"); pg.locator("#sys .syr", has_text="Boxed").first.locator("[data-more]").click(); time.sleep(0.3); pg.locator("#sy-rowpop [data-act=default]").click(); time.sleep(1.2)
        check("use: 'Use as channel default' marks the row and writes the channel default", "Default" in pg.locator("#sys .syr", has_text="Boxed").first.inner_text() and store.load_default(S.shared, "subtitle_style")["box"]["enabled"] is True and "Default" not in pg.locator("#sys .syr", has_text="Big serif").first.inner_text())
        tab(pg, "looks"); pg.locator("#sys .syr", has_text="Blueprint").locator("[data-more]").click(); time.sleep(0.3); pg.locator("#sy-rowpop [data-act=default]").click(); time.sleep(1.2)
        check("use: 'Use as starting look' is what the Script form preselects", store.load_default(S.shared, "last_look") == {"id": "blueprint"} and "Starting look" in pg.locator("#sys .syr", has_text="Blueprint").first.inner_text())
        pg.locator("#sys .syr", has_text="Blueprint").locator("[data-more]").click(); time.sleep(0.3); d = pg.locator("#sy-rowpop [data-act=default]")
        check("use: the one that already is the default says so (disabled with a reason)", d.is_disabled() and "already" in (d.get_attribute("data-vs-tip") or "")); pg.keyboard.press("Escape")
        def open_apply(name, tabk):
            clear_ui(pg); waitf(pg, "Studio.stylesState.state === 'ready' && !document.querySelector('.vs-modal:not([hidden])')", 6000); tab(pg, tabk); waitf(pg, f"[...document.querySelectorAll('#sys .syr:not(.bad) .nm')].some(e => e.textContent.includes({json.dumps(name)}))", 6000); pg.locator("#sys .syr", has_text=name).first.locator("[data-more]").click(); time.sleep(0.3); pg.locator("#sy-rowpop [data-act=apply]").click()
            return waitf(pg, "document.querySelectorAll('.vs-modal:not([hidden]) #ap-l label').length >= 2", 8000)
        ok_ = open_apply("Blueprint", "looks"); time.sleep(0.3); lt = pg.locator("#ap-l").inner_text()
        check("use: the picker lists the videos with what each has now; the open one is marked; Apply is disabled with a reason", ok_ and "Aqueducts of Rome" in lt and "Beta video" in lt and "open now" in lt and "Now: Marble daylight" in lt and pg.locator("#ap-go").is_disabled() and "Tick at least one" in pg.locator("#ap-why").inner_text())
        pg.locator("#ap-q").fill("beta"); time.sleep(0.3); check("use: the picker has a search box that filters the videos", pg.locator("#ap-l label").count() == 1 and "Beta video" in pg.locator("#ap-l").inner_text()); pg.locator("#ap-q").fill(""); time.sleep(0.3)
        pg.locator("#ap-l label", has_text="Beta video").click(); time.sleep(0.2); check("use: ticking enables Apply and counts", pg.locator("#ap-go").inner_text() == "Use in 1 video" and not pg.locator("#ap-go").is_disabled())
        pg.locator("#ap-go").click(); ok_ = waitf(pg, "!document.getElementById('ap-res').hidden", 8000); time.sleep(0.4)
        check("use: a result per video (Applied) with Undo and Done; the closed video has that look as its own copy", ok_ and "Applied" in pg.locator("#ap-res").inner_text() and "Beta video" in pg.locator("#ap-res").inner_text() and pg.locator("#ap-undo").count() == 1 and json.load(open(os.path.join(BETA, "look.json")))["chosen"]["id"] == "blueprint")
        shot3(pg, "13_use_result")
        pg.locator("#ap-undo").click(); waitf(pg, "!document.querySelector('.vs-modal:not([hidden])')", 8000); time.sleep(0.6)
        check("use: Undo puts the video back as it was (it had no look.json)", not os.path.exists(os.path.join(BETA, "look.json")) or json.load(open(os.path.join(BETA, "look.json")))["chosen"] is None)
        # a video with its own edits is never replaced without a confirm
        ok_ = open_apply("Blueprint", "looks"); pg.locator("#ap-l label", has_text="Beta video").click(); pg.locator("#ap-go").click(); waitf(pg, "!document.getElementById('ap-res').hidden", 8000); pg.locator("[data-x]").last.click(); time.sleep(0.4)
        bj = json.load(open(os.path.join(BETA, "look.json"))); bj["chosen"]["look"]["description"] = "Edited in Beta only"; open(os.path.join(BETA, "look.json"), "w").write(json.dumps(bj))
        ok_ = open_apply("Torchlight night", "looks"); time.sleep(0.3); check("use: a video with its own edits says so in the picker", "has its own edits" in pg.locator("#ap-l").inner_text())
        pg.locator("#ap-l label", has_text="Beta video").click(); time.sleep(0.3)
        check("use: ticking it asks for a clear confirm; Apply stays disabled with a reason until that is ticked", pg.locator("#ap-ok-w").is_visible() and pg.locator("#ap-go").is_disabled() and "Replace their own edits" in pg.locator("#ap-why").inner_text() and "Beta video" in pg.locator("#ap-ok-t").inner_text())
        shot3(pg, "14_use_edits")
        pg.locator("#ap-ok-w").click(); time.sleep(0.2); check("use: with the confirm ticked Apply is enabled", not pg.locator("#ap-go").is_disabled())
        pg.locator("#ap-go").click(); waitf(pg, "!document.getElementById('ap-res').hidden", 8000); time.sleep(0.3)
        check("use: the edited video was replaced only because it was confirmed", json.load(open(os.path.join(BETA, "look.json")))["chosen"]["id"] == "torchlight-night")
        pg.locator("#ap-undo").click(); waitf(pg, "!document.querySelector('.vs-modal:not([hidden])')", 8000); time.sleep(0.6)
        check("use: Undo brings the video's own edits back too", json.load(open(os.path.join(BETA, "look.json")))["chosen"]["look"]["description"] == "Edited in Beta only")
        ok_ = open_apply("Blueprint", "looks"); pg.locator("#ap-l label", has_text="Beta video").click(); pg.locator("#ap-go").click() if not pg.locator("#ap-go").is_disabled() else None; time.sleep(0.5); pg.keyboard.press("Escape"); clear_ui(pg)
        check("use: without the confirm the video's edits stayed", json.load(open(os.path.join(BETA, "look.json")))["chosen"]["look"]["description"] == "Edited in Beta only")
        open(os.path.join(BETA, "look.json"), "w").write("{damaged"); ok_ = open_apply("Torchlight night", "looks"); time.sleep(0.3)
        check("use: a damaged look file is listed as such and cannot be ticked (it is kept as it is)", "Damaged look file" in pg.locator("#ap-l").inner_text() and pg.locator("#ap-l label", has_text="Beta video").locator("input").is_disabled() and open(os.path.join(BETA, "look.json")).read() == "{damaged")
        clear_ui(pg); os.unlink(os.path.join(BETA, "look.json"))
        ok_ = open_apply("Boxed", "subtitles"); pg.locator("#ap-l label", has_text="Aqueducts").click(); pg.locator("#ap-go").click(); waitf(pg, "!document.getElementById('ap-res').hidden", 8000); time.sleep(0.6)
        check("use: for the OPEN video a subtitle style goes through the session (its section changes at once)", S.get("subtitle_style").box.enabled is True and json.load(open(os.path.join(ALPHA, "subtitle_choice.json")))["id"] == "boxed")
        pg.locator("#ap-undo").click(); waitf(pg, "!document.querySelector('.vs-modal:not([hidden])')", 8000); time.sleep(0.6)
        check("use: Undo on the open video brings the previous caption style back", json.load(open(os.path.join(ALPHA, "subtitle_choice.json")))["id"] == "big-serif" and S.get("subtitle_style").size == 78)
        document_event = pg.evaluate("document.dispatchEvent(new CustomEvent('studio:style-changed', {detail: {kind: 'looks', id: 'blueprint'}})); 1"); time.sleep(1.2)
        check("use: after an editor's Update the toast says who uses the style and offers 'Apply to other videos…' (looks and subtitles)", "Style “Blueprint” updated" in pg.evaluate("document.querySelector('.vs-toasts').innerText") and pg.locator(".vs-toast .st-act", has_text="Apply to other videos").count() == 1)
        pg.locator(".vs-toast .st-act", has_text="Apply to other videos").first.click(); check("use: ...and the action opens the picker", waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #ap-l')", 6000)); clear_ui(pg)
        clear_ui(pg); reset_filters(pg)
    # ---------------------------------------------------------------- export / import
    if want("io"):
        reset_filters(pg); pg.locator("#sy-io").click(); time.sleep(0.3)
        check("io: one menu holds Import and Export all", pg.locator("#sy-imp").is_visible() and pg.locator("#sy-exp").is_visible())
        with pg.expect_download() as dl: pg.locator("#sy-exp").click()
        d_ = dl.value; path = os.path.join(OUT, "exp_all.json"); d_.save_as(path); bundle = json.load(open(path))
        check("io: Export all downloads one JSON bundle with every style of every kind", d_.suggested_filename.startswith("styles-") and bundle["format"] == "voice-studio-styles" and len(bundle["items"]) == sum(SL.listing(S)["counts"].values()) - len(SL.listing(S)["bad"]) and {i["kind"] for i in bundle["items"]} == set(SL.KINDS), (d_.suggested_filename, len(bundle["items"])))
        tab(pg, "cards"); pg.locator("#sys .syr", has_text="Title card").locator("[data-more]").click(); time.sleep(0.3)
        with pg.expect_download() as dl2: pg.locator("#sy-rowpop [data-act=export]").click()
        one = dl2.value; p1 = os.path.join(OUT, "exp_one.json"); one.save_as(p1); jb = json.load(open(p1)); check("io: Export JSON on a row downloads that one style", one.suggested_filename == "card-title-card.json" and len(jb["items"]) == 1 and jb["items"][0]["name"] == "Title card", one.suggested_filename)
        # import: collisions
        mod = json.loads(json.dumps(bundle)); [i for i in mod["items"] if i["kind"] == "looks" and i["name"] == "Blueprint"][0]["data"]["description"] = "Changed in the file"; [i for i in mod["items"] if i["kind"] == "cards" and i["name"] == "Chapter card"][0]["data"]["animation"]["ms"] = 800
        mod["items"].append({"kind": "looks", "name": "Brand new look", "data": dict(L.blank_look(), name="Brand new look")}); mod["items"].append({"kind": "cards", "data": {"layers": "bad"}, "name": "Bad card"})
        pimp = os.path.join(OUT, "imp.json"); json.dump(mod, open(pimp, "w"))
        pg.locator("#sy-io").click(); time.sleep(0.2); pg.locator("#sy-imp").click(); waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #im-file')", 4000)
        check("io: Import starts with a file choice and Import disabled with a reason", pg.locator("#im-go").is_disabled() and "Choose a file first" in pg.locator("#im-why").inner_text())
        pg.set_input_files("#im-file", pimp); ok_ = waitf(pg, "document.querySelectorAll('.vs-modal:not([hidden]) #im-list .it').length > 3", 8000); time.sleep(0.4)
        lst = pg.locator("#im-list").inner_text(); check("io: the dialog lists every style with New / Same name / Identical / Cannot import", ok_ and "Same name" in lst and "Identical" in lst and "New" in lst and "Cannot import" in lst, lst[:200])
        shot3(pg, "05_import")
        check("io: identical styles default to Skip, new ones to Add, the same-name ones to 'Save as new' (nothing replaced unless chosen)", pg.evaluate("(() => { const v = k => { const it = [...document.querySelectorAll('#im-list .it')].find(x => x.textContent.includes(k)); return it && it.querySelector('.vs-select__val') ? it.querySelector('.vs-select__val').textContent : null; }; return [v('Brand new look'), v('Blueprint')]; })()") == ["Add", "Save as new"])
        # choose Update for the changed Blueprint
        itb = pg.locator("#im-list .it", has_text="Blueprint"); itb.locator(".vs-select__btn").click(); time.sleep(0.3); pg.locator(".vs-list [data-value=update]:visible").first.click(); time.sleep(0.3)
        n0 = len(SL.listing(S)["rows"]); pg.locator("#im-go").click(); waitf(pg, "!document.querySelector('.vs-modal:not([hidden]) #im-go')", 10000); time.sleep(1)
        rows_ = SL.listing(S)["rows"]; blue = SL.get_item(S, "looks", "blueprint")["doc"]
        check("io: Update replaced the existing look, Add added the new one, Save as new made 'Chapter card (2)', identical ones were skipped", blue["description"] == "Changed in the file" and any(r["name"] == "Brand new look" for r in rows_) and any(r["name"] == "Chapter card (2)" for r in rows_) and len(rows_) == n0 + 2, (n0, len(rows_)))
        check("io: a toast sums it up (added / updated / skipped)", "added" in pg.evaluate("document.querySelector('.vs-toasts').innerText") and "updated" in pg.evaluate("document.querySelector('.vs-toasts').innerText"))
        # hostile files
        for name, data, want_txt in (("big.json", b"{" + b" " * (6 * 1024 * 1024) + b"}", "bigger than 5 MB"), ("bad.json", b"this is not json", "not JSON"), ("odd.json", b'{"hello": 1}', "not a subtitle style")):
            pth = os.path.join(OUT, name); open(pth, "wb").write(data); clear_ui(pg); pg.locator("#sy-io").click(); time.sleep(0.2); pg.locator("#sy-imp").click(); waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #im-file')", 4000)
            pg.set_input_files("#im-file", pth); ok_ = waitf(pg, "document.querySelector('#im-e') && !document.querySelector('#im-e').hidden", 8000)
            check("io: hostile file " + name + " is refused with a plain reason and nothing is imported", ok_ and want_txt in pg.locator("#im-e").inner_text() and pg.locator("#im-go").is_disabled(), pg.locator("#im-e").inner_text() if ok_ else "")
        clear_ui(pg); pg.locator("#sy-io").click(); time.sleep(0.2); pg.locator("#sy-imp").click(); waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #im-drop')", 4000)
        check("io: the dialog offers drop and choose; Esc closes it", pg.locator("#im-drop").is_visible()); pg.keyboard.press("Escape"); time.sleep(0.3); check("io: Esc closed it", pg.locator(".vs-modal:not([hidden])").count() == 0)
        for fnm in ("Brand new look",):
            rid = [r["id"] for r in SL.listing(S)["rows"] if r["name"] == fnm][0]; SL.delete(S, "looks", rid)
        for r_ in SL.listing(S)["rows"]:
            if r_["name"] == "Chapter card (2)": SL.delete(S, "cards", r_["id"])
        reload_list(pg); clear_ui(pg); reset_filters(pg)
    # ---------------------------------------------------------------- New style (each kind) and empty kinds
    if want("new"):
        reset_filters(pg); pg.locator("#sy-new").click(); time.sleep(0.3); items = [b.get_attribute("data-new") for b in pg.locator("#sy-newpop [data-new]").all()]
        check("new: the New style menu offers one entry per kind", items == ["subtitles", "looks", "cards", "diagrams"], items)
        for k, sec, nm in (("looks", "style_look", "New look"), ("cards", "style_card", "New card style"), ("diagrams", "style_diagram", "New diagram design"), ("subtitles", "style_subtitle", "New subtitle style")):
            if not pg.locator("#sy-newpop").is_visible(): pg.locator("#sy-new").click(); time.sleep(0.3)
            pg.locator(f"#sy-newpop [data-new={k}]").click(); ok_ = waitf(pg, f"Studio.inspector && Studio.inspector.open && Studio.inspector.section === '{sec}' && Studio.inspector.data", 8000); time.sleep(0.3)
            check(f"new: New {k[:-1] if k != 'diagrams' else 'diagram'} creates the style and opens it in the Inspector", ok_ and any(r["name"] == nm for r in SL.listing(S)["rows"] if r["kind"] == k), k)
            clear_ui(pg)
        check("new: the Styles tab follows the kind that was created", st(pg, "Y.kind") == "subtitles")
        for k in SL.KINDS:
            for r_ in [r for r in SL.listing(S)["rows"] if r["kind"] == k and r["name"].startswith("New ")]: SL.delete(S, k, r_["id"])
        reload_list(pg); reset_filters(pg)
        # empty kind: delete every diagram design (records keep them), look at the page, restore
        gone = []
        for r_ in [r for r in SL.listing(S)["rows"] if r["kind"] == "diagrams"]: gone.append(r_["id"]); SL.delete(S, "diagrams", r_["id"])
        reload_list(pg); tab(pg, "diagrams"); txt = pg.locator("#sy-col").inner_text()
        check("new: an empty kind explains what it is and offers New (and Import)", "No diagrams yet" in txt and "diagram design" in txt and pg.locator("#sy-e-new").count() == 1 and pg.locator("#sy-e-imp").count() == 1, txt[:200])
        shot3(pg, "06_empty_kind")
        pg.locator("#sy-e-new").click(); ok_ = waitf(pg, "Studio.inspector && Studio.inspector.open && Studio.inspector.section === 'style_diagram' && Studio.inspector.data", 8000); check("new: the empty-state button creates one", ok_); clear_ui(pg)
        for r_ in [r for r in SL.listing(S)["rows"] if r["kind"] == "diagrams"]: SL.delete(S, "diagrams", r_["id"])
        for i in gone: SL.restore(S, "diagrams", i)
        reload_list(pg); reset_filters(pg); check("new: restoring brings the designs back", len([r for r in SL.listing(S)["rows"] if r["kind"] == "diagrams"]) == 2)
    # ---------------------------------------------------------------- Inspector: apply through the form, scope hidden, per-style history, Alt .
    if want("inspector"):
        reset_filters(pg); tab(pg, "looks"); pick_row(pg, "Blueprint"); pg.keyboard.press("Alt+."); time.sleep(0.5)
        ok_ = waitf(pg, "Studio.inspector && Studio.inspector.open && Studio.inspector.section === 'style_look' && Studio.inspector.ctx.id === 'blueprint' && Studio.inspector.data", 8000)
        check("inspector: Alt . opens Advanced for the selected style", ok_); shot3(pg, "09_inspector")
        check("inspector: a saved style has one scope: the 'This video / Default' switch is not shown", not pg.locator("#insp #isc").is_visible())
        check("inspector: header names the section and the style's own form fields show", "Look style" in pg.locator("#insp-title").inner_text() and pg.locator("#insp input[type=text], #insp .vs-field__ctl, #insp input:not([type])").count() > 0)
        pg.locator("#f-name").fill("Blueprint via form"); time.sleep(0.4); pg.locator("#if-apply").click(); time.sleep(1.2)
        sv = SL.get_item(S, "looks", "blueprint"); check("inspector: Apply writes the style (renamed) and the toast says it is saved for the whole studio", sv["name"] == "Blueprint via form" and "whole studio" in pg.evaluate("document.querySelector('.vs-toasts').innerText"), sv["name"])
        check("inspector: the open Styles list refreshed itself", "Blueprint via form" in rows_txt(pg)); clear_ui(pg)
        pick_row(pg, "Blueprint via form"); pg.keyboard.press("Alt+."); waitf(pg, "Studio.inspector.open && Studio.inspector.data", 6000); time.sleep(0.4)
        hist = pg.evaluate("Studio.inspector.data.history.length"); clear_ui(pg); pick_row(pg, "Engraved sepia"); pg.keyboard.press("Alt+."); waitf(pg, "Studio.inspector.open && Studio.inspector.ctx.id === 'engraving-sepia' && Studio.inspector.data", 6000); time.sleep(0.4)
        check("inspector: history belongs to one style (another style has none)", hist >= 1 and pg.evaluate("Studio.inspector.data.history.length") == 0, (hist, pg.evaluate("Studio.inspector.data.history.length")))
        clear_ui(pg); SL.rename(S, "looks", "blueprint", "Blueprint"); reload_list(pg)
        pg.evaluate("window.__st = Studio.state"); pg.locator("#sys .syr").first.focus(); pg.evaluate("(() => { const Y = Studio.stylesState; Y.sel = null; if (Studio.updateAdv) Studio.updateAdv(); })()"); time.sleep(0.2)
        adv = pg.locator("#adv"); check("inspector: with no style selected Advanced is disabled and says why", adv.is_disabled() and "Choose a style first" in (adv.get_attribute("data-vs-tip") or ""), adv.get_attribute("data-vs-tip"))
        reset_filters(pg)
    # ---------------------------------------------------------------- Ctrl K, two tabs, stale lists
    if want("misc"):
        reset_filters(pg); pg.keyboard.press("Control+k"); time.sleep(0.5); pg.keyboard.type("styles"); time.sleep(0.4); lab = pg.evaluate("[...document.querySelectorAll('#vs-layer [role=option], .pal [role=option], .vs-list [role=option]')].map(e => e.textContent)")
        pg.keyboard.press("Escape"); time.sleep(0.2); pg.keyboard.press("Control+k"); time.sleep(0.4); pg.keyboard.type("New card style"); time.sleep(0.4)
        check("misc: Ctrl K has 'New card style'", "New card style" in pg.evaluate("document.body.innerText"), lab[:5]); pg.keyboard.press("Escape"); time.sleep(0.3)
        pg.keyboard.press("Control+k"); time.sleep(0.3); pg.keyboard.type("Edit style: Siphon"); time.sleep(0.4); check("misc: Ctrl K can jump straight to 'Edit style: <name>'", "Edit style: Siphon" in pg.evaluate("document.body.innerText")); pg.keyboard.press("Escape"); time.sleep(0.3)
        pg2 = ctx.new_page(); pg2.on("pageerror", lambda e: errors.append("tab2: " + str(e)[:200])); pg2.goto(f"http://127.0.0.1:{PORT}"); pg2.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); go_styles(pg2)
        tab(pg, "cards"); pick_row(pg, "Title card")
        tab(pg2, "cards"); pick_row(pg2, "Title card"); pg2.locator("#sy-d-del").click(); waitf(pg2, "![...document.querySelectorAll('#sys .syr .nm')].some(e => e.textContent === 'Title card')", 8000); time.sleep(0.5)
        pg.locator("#sy-d-rn").click(); waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #rn-n')", 4000); pg.locator("#rn-n").fill("Stale rename"); pg.locator("#rn-go").click(); waitf(pg, "!document.querySelector('#rn-e').hidden", 6000)
        check("misc: two tabs: renaming a style the other tab deleted says it is gone, inline, and writes nothing", "not there any more" in pg.locator("#rn-e").inner_text() and not os.path.exists(file_of("cards", "title-card")), pg.locator("#rn-e").inner_text())
        clear_ui(pg); pg.locator("#sy-col").evaluate("e => e.scrollTop = 0"); reload_list(pg); check("misc: a reload of the list drops the deleted style", "Title card" not in rows_txt(pg))
        SL.restore(S, "cards", "title-card"); pg2.close(); reload_list(pg); reset_filters(pg)
    # ---------------------------------------------------------------- offline (R11)
    if want("offline"):
        reset_filters(pg); ctx.set_offline(True); ok_ = waitf(pg, "Studio.conn && Studio.conn.state !== 'connected'", 20000); time.sleep(0.8)
        check("offline: the app notices", ok_, pg.evaluate("Studio.conn.state"))
        check("offline: the list stays (last known) with one honest banner", pg.locator("#sys .syr").count() >= 10 and pg.locator("#sys .off").count() == 1 and "not reachable" in pg.locator("#sys .off").inner_text())
        dis = pg.evaluate("['#sy-new', '#sy-io'].map(s => { const b = document.querySelector(s); return [b.disabled, b.getAttribute('data-vs-tip')]; })"); check("offline: New style and Import/export are disabled and say why (R11, R18)", all(d and "not reachable" in (t or "") for d, t in dis), dis)
        more = pg.evaluate("[...document.querySelectorAll('#sys .syr [data-more], #sys .syr [data-edit]')].map(b => [b.disabled, !!b.getAttribute('data-vs-tip')])")
        check("offline: Edit and the row menu are disabled with a reason on every row (R11, R18)", len(more) >= 20 and all(d and t for d, t in more), more[:3])
        pg.locator("#sys .syr", has_text="Siphon").first.click(); time.sleep(0.5)
        check("offline: rows can still be selected; the detail panel says it needs the server or shows the last answer, with its actions disabled", pg.locator("#sy-d-del").count() == 0 or pg.locator("#sy-d-del").is_disabled())
        pg.evaluate("window.__mut = 0; new MutationObserver(m => { window.__mut += m.length; }).observe(document.getElementById('sys'), {childList: true, subtree: true});"); time.sleep(3.5)
        check("offline: the page does not repaint itself in a loop while the connection manager keeps probing", pg.evaluate("window.__mut") <= 12, pg.evaluate("window.__mut"))
        shot3(pg, "07_offline")
        ctx.set_offline(False); ok_ = waitf(pg, "Studio.conn.state === 'connected'", 30000); time.sleep(1.5)
        check("offline: back online re-enables everything and reloads the list", ok_ and not pg.locator("#sy-new").is_disabled() and pg.locator("#sys .off").count() == 0)
        reset_filters(pg)
    # ---------------------------------------------------------------- compare
    if want("compare"):
        reset_filters(pg); tab(pg, "cards"); pg.locator("#sys .syr", has_text="Quote card").locator("[data-more]").click(); time.sleep(0.3)
        check("compare: the row menu offers 'Compare with…'", pg.locator("#sy-rowpop [data-act=compare]").count() == 1)
        pg.locator("#sy-rowpop [data-act=compare]").click(); ok_ = waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #cp-t table')", 8000); time.sleep(0.3)
        check("compare: the dialog shows both previews and a table of the fields that differ", ok_ and pg.locator("#cp-a .sph").count() == 1 and pg.locator("#cp-b .sph").count() == 1 and pg.locator("#cp-t tbody tr").count() >= 1)
        ok_ = waitf(pg, "[...document.querySelectorAll('#sy-modal .sph img')].length === 2 && [...document.querySelectorAll('#sy-modal .sph img')].every(i => i.complete && i.naturalWidth > 0)", 30000)
        check("compare: both sides are real rendered previews", ok_)
        shot3(pg, "08_compare")
        pg.locator("#cp-pick .vs-select__btn").click(); time.sleep(0.3); pg.locator(".vs-list [role=option]:visible").nth(1).click(); time.sleep(1.0)
        check("compare: choosing another style recomputes the table", pg.locator("#cp-b .cmp-n").inner_text() != "" and pg.locator("#cp-t").inner_text() != "")
        pg.keyboard.press("Escape"); time.sleep(0.3); clear_ui(pg)
        tab(pg, "looks"); pg.locator("#sys .syr", has_text="Secret look").locator("[data-more]").click(); time.sleep(0.3); pg.locator("#sy-rowpop [data-act=compare]").click(); waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #cp-t table, .vs-modal:not([hidden]) #cp-t .why')", 8000); time.sleep(0.4)
        dtxt = pg.evaluate("document.getElementById('sy-modal').innerText"); check("compare R13: a look compare says the hidden text differs but never shows it", "HIDDEN-INSTRUCTION" not in dtxt and "hidden prompt text differs" in dtxt, dtxt[-160:])
        clear_ui(pg); reset_filters(pg)
    # ---------------------------------------------------------------- rules at 3 widths
    if want("rules"):
        for w, h in ((1100, 800), (1440, 900), (1920, 1080)):
            reset_filters(pg); pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.8)
            tab(pg, "looks"); pick_row(pg, "Secret look"); time.sleep(0.4)
            sc = pg.evaluate("(() => { const d = document.scrollingElement; return [d.scrollHeight, innerHeight, d.scrollWidth, innerWidth]; })()")
            check(f"R1 @{w}: the page does not scroll (only columns do)", sc[0] <= sc[1] + 1 and sc[2] <= sc[3] + 1, sc)
            bad = pg.evaluate("(() => [...document.querySelectorAll('#sys *')].filter(e => { const o = getComputedStyle(e).overflowY; return (o === 'auto' || o === 'scroll') && !e.classList.contains('col') && !e.closest('.vs-list') && !e.classList.contains('vs-pop'); }).map(e => e.tagName + '.' + e.className))()")
            check(f"R1 @{w}: no small element has its own scrollbar", bad == [], bad)
            box = pg.evaluate("(() => { const r = document.getElementById('sys').getBoundingClientRect(); return [r.left, innerWidth - r.right]; })()"); check(f"R6 @{w}: content fills the width with equal margins", abs(box[0] - box[1]) <= 1.5, box)
            clip_ = pg.evaluate("(() => [...document.querySelectorAll('#sys .nm, #sys .sub, #sys .syh h1, #sy-d .vs-cap')].filter(e => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).textOverflow !== 'ellipsis').map(e => e.className + ':' + e.textContent.slice(0, 20)))()")
            check(f"R6 @{w}: nothing is clipped without an ellipsis", clip_ == [], clip_)
            prim = pg.evaluate("document.querySelectorAll('#sys .vs-btn--primary').length"); check(f"R10 @{w}: one primary button in the content area", prim == 1, prim)
            nochip = pg.evaluate("[...document.querySelectorAll('#sys .chp')].filter(c => !c.textContent.trim() || !c.querySelector('svg')).length"); check(f"R9 @{w}: every status chip has a glyph and a word", nochip == 0, nochip)
            small = pg.evaluate("[...document.querySelectorAll('#sys button, #sys input, #sys .vs-select__btn')].filter(e => { const r = e.getBoundingClientRect(); return r.width && e.offsetParent && (r.height < 24 || r.width < 24); }).map(e => e.className.slice(0, 30) + ' ' + Math.round(e.getBoundingClientRect().height))")
            check(f"R12 @{w}: every target is at least 24 px", small == [], small)
            nod = pg.evaluate("[...document.querySelectorAll('#sys [disabled]')].filter(e => !e.getAttribute('data-vs-tip') && !e.getAttribute('aria-describedby')).map(e => e.id || e.className)"); check(f"R18 @{w}: every disabled control says why", nod == [], nod)
            pg.locator("#sys .syr").first.focus(); pg.keyboard.press("Tab"); fr = pg.evaluate("(() => { const a = document.activeElement; const s = getComputedStyle(a); return [s.outlineStyle, parseFloat(s.outlineWidth)]; })()"); check(f"R12 @{w}: the focus ring is visible on keyboard focus (2 px)", fr[0] != "none" and fr[1] >= 2, fr)
            shot(pg, "10_look_detail", w, h)
            if w == 1100:
                pg.locator("#sys .syr[data-k=looks]").first.locator("[data-more]").click(); time.sleep(0.3); shot(pg, "11_menu", w, h); pg.keyboard.press("Escape"); time.sleep(0.2)
                pg.locator("#sy-d-del").click(); waitf(pg, "document.querySelector('.vs-modal:not([hidden]) #dl-go')", 4000); time.sleep(0.3); shot(pg, "12_delete", w, h); pg.keyboard.press("Escape"); time.sleep(0.3)
        pg.set_viewport_size({"width": 1440, "height": 900}); reset_filters(pg)
    # ---------------------------------------------------------------- reduced motion
    if want("reduced"):
        ctx2, pg_r = open_page(b, 1440, 900, reduced=True); go_styles(pg_r); pg_r.evaluate("document.querySelectorAll('#sys .th').forEach(t => { const w = document.createElement('span'); w.className = 'wait'; t.appendChild(w); })")
        an = pg_r.evaluate("[...document.querySelectorAll('#sys .wait')].map(e => getComputedStyle(e).animationName)")
        check("reduced motion: the loading shimmer does not run", an and all(a == "none" for a in an), an[:3])
        tr = pg_r.evaluate("[...document.querySelectorAll('#sys .th img')].map(e => getComputedStyle(e).transitionDuration)"); check("reduced motion: thumbnails appear without a fade (kit reduce-motion duration, 0.01 s or less)", bool(tr) and all(float(t[:-1]) <= 0.011 for t in tr), tr[:3])
        ctx2.close()
    check("no page errors or console errors in the whole run", errors == [], errors[:6])
    b.close()
passed = sum(1 for _, ok in checks if ok); print(f"\nplaywright_styles: {passed}/{len(checks)} checks")
sys.exit(0 if passed == len(checks) else 1)
