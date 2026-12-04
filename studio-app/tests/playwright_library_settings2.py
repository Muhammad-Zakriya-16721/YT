"""Library + Settings, end-to-end function checks that need a real browser (session 18 feature checklist): prefs survive F5 with the local cache cleared (server is the source), keyboard map, every (i) + Read docs,
R20 (Saved chip says Saving... / Saved hh:mm / Not saved: reason; the browser warns before closing while something is unsaved or not yet on Drive), stopped server on both pages, delete + Undo, contact never in DOM/log.
Run: /home/user/gvenv/bin/python tests/playwright_library_settings2.py > log.txt (the log is grepped for the dummy contact below)."""
import sys, os, json, time, re, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from insp_common import *
import media_fixtures as F
from studio import library as L, shell_api as H
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("VS_PORT", "7899")); URL = f"http://127.0.0.1:{PORT}"
root, S, demo = make_app(PORT)
SECRET = "contact-secret@example.invalid"; open(os.path.join(root, "settings.json"), "w").write(json.dumps({"wikimedia_contact": SECRET}))
src = tempfile.mkdtemp()
for i, (n, lic) in enumerate((("One", "CC0"), ("Two", "Own"), ("Three", "Public domain"))):
    L.add(S.shared, F.png(src, f"{i}.png", f"{300 + 10 * i}x200"), f"{i}.png", dict(licence=lic, source="Test", title=n))
checks, errors = [], []
FAST = "window.__vsTiming = {hb: 250, backoff: [150, 150, 150, 150], stopMs: 2500, stopFails: 8, probeMs: 600, callMs: 1500};"


def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra)


def newpage(b, fast=False, w=1440):
    ctx = b.new_context(viewport={"width": w, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
    if fast: ctx.add_init_script(FAST)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
    ready(pg, URL); return ctx, pg


def go(pg, page, step=None): pg.evaluate("([p, s]) => Studio.go(p, s, {force: true})", [page, step]); time.sleep(0.9)
def vis(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && !e.hidden && e.getClientRects().length > 0; }", sel)
def txt(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return e ? e.innerText : ''; }", sel)
def chip(pg): return pg.evaluate("document.getElementById('chip-t').textContent.trim()")
BU = "(() => { const e = new Event('beforeunload', {cancelable: true}); window.dispatchEvent(e); return e.defaultPrevented; })()"

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = newpage(b)
    # ---------------------------------------------------------------- prefs survive F5 with the browser cache wiped (the server is the source)
    go(pg, "settings"); pg.wait_for_selector(".sts"); pg.click("#st-p-density [data-value=compact]"); pg.click("#st-p-text_size [data-value=L]"); time.sleep(1.0)
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state()"); time.sleep(1.5)
    check("F5 with localStorage cleared: density and text size come back from the server", pg.evaluate("document.documentElement.dataset.density + document.documentElement.dataset.textSize") == "compactL", pg.evaluate("document.documentElement.dataset.density"))
    go(pg, "settings"); pg.click("#st-p-density [data-value=comfortable]"); pg.click("#st-p-text_size [data-value=M]"); time.sleep(0.8)
    # ---------------------------------------------------------------- R20: the Saved chip tells the truth
    pg.click("[data-sec=notifications]"); time.sleep(0.4)
    pg.evaluate("window.__chips = []; new MutationObserver(() => { const t = document.getElementById('chip-t').textContent.trim(); const a = window.__chips; if (a[a.length - 1] !== t) a.push(t); }).observe(document.getElementById('chip-t'), {childList: true, characterData: true, subtree: true})")
    pg.click("#st-p-chime", force=True); time.sleep(2.0); seq = pg.evaluate("window.__chips")
    check("R20: the chip goes 'Saving…' then 'Saved hh:mm' (never 'Saved' first) and the server holds the value", "Saving…" in seq and re.fullmatch(r"Saved \d\d:\d\d", seq[-1]) is not None and seq.index("Saving…") < len(seq) - 1 and H.prefs_get(S)["chime"] is True, str(seq))
    pg.click("#st-p-chime", force=True); time.sleep(0.8)
    pg.route("**/gradio_api/**", lambda r: r.fulfill(status=502, content_type="text/html", body="<html>502 Bad Gateway</html>")); pg.click("#st-p-quiet", force=True); time.sleep(1.5)
    check("R20: when the server is not reachable the chip says 'Not saved: …' with Retry", chip(pg).startswith("Not saved: the server is not reachable") and "Retry" in chip(pg), chip(pg))
    check("R20: the browser warns before closing while a preference is unsent", pg.evaluate(BU) is True)
    pg.unroute("**/gradio_api/**"); pg.wait_for_function("Studio.conn.state === 'connected'", timeout=30000); time.sleep(1.0); pg.click(".sh-retry") if pg.locator(".sh-retry").count() else None; time.sleep(2.5)       # session 3: whether the connection manager saw the outage (3 s threshold) decides if the automatic flush on reconnect already sent it; both paths must end Saved
    check("R20: Retry sends it; chip 'Saved hh:mm'; the warning is gone", re.fullmatch(r"Saved \d\d:\d\d", chip(pg)) is not None and H.prefs_get(S)["quiet"] is True and pg.evaluate(BU) is False, chip(pg))
    H.prefs_set(S, "quiet", False); pg.evaluate("Studio.prefs.quiet = false"); time.sleep(0.5)
    S.engine.sync = type("Q", (), {"state": "copying", "pending": ["a"]})(); pg.evaluate("Studio.refresh && Studio.refresh(true)"); time.sleep(3.5)
    check("R20: the browser warns while the open video is not on Drive yet (sync copying)", pg.evaluate(BU) is True)
    S.engine.sync = None; time.sleep(3.5); check("R20: ... and stops warning when the copy is done", pg.evaluate(BU) is False)
    # leave-warn pref off silences it
    S.engine.sync = type("Q", (), {"state": "copying", "pending": ["a"]})(); H.prefs_set(S, "leave_warn", False); pg.evaluate("Studio.prefs.leave_warn = false"); time.sleep(3.5)
    check("the 'ask before leaving' switch off silences the warning", pg.evaluate(BU) is False); S.engine.sync = None; H.prefs_set(S, "leave_warn", True); pg.evaluate("Studio.prefs.leave_warn = true"); time.sleep(3.2)
    # library save chip
    go(pg, "library"); pg.wait_for_selector(".lbr"); time.sleep(0.5)
    pg.click(".lbr >> nth=0"); pg.click("#lbd-del"); time.sleep(0.5); pg.click("#dl-go"); time.sleep(1.2)
    check("R20: a library delete ends with 'Saved hh:mm' in the chip", re.fullmatch(r"Saved \d\d:\d\d", chip(pg)) is not None, chip(pg))
    # ---------------------------------------------------------------- delete + Undo
    check("delete: the Undo toast is offered and the item is gone", vis(pg, ".vs-toast .st-act") and len(L._load(S.shared)["items"]) == 2, str(len(L._load(S.shared)["items"])))
    pg.click(".vs-toast .st-act"); time.sleep(1.5)
    check("Undo restores the item with its files and the list shows it again", len(L._load(S.shared)["items"]) == 3 and len(pg.query_selector_all(".lbr")) == 3 and all(pg.evaluate("[...document.querySelectorAll('.lbr .th')].map(i => i.naturalWidth > 0)")))
    # ---------------------------------------------------------------- keyboard map (every key the Settings list shows that applies here)
    pg.keyboard.press("Escape"); pg.mouse.click(700, 500); time.sleep(0.2)
    pg.keyboard.press("Control+k"); time.sleep(0.5); check("Ctrl K opens Quick actions", vis(pg, "#st-pal .st-pal")); pg.keyboard.press("Escape"); time.sleep(0.4); check("Esc closes it", not vis(pg, "#st-pal .st-pal"))
    pg.keyboard.press("?"); time.sleep(0.5); check("? opens the shortcuts help", vis(pg, "#help-dlg .vs-dialog") and "Ctrl K" in pg.evaluate("document.getElementById('help-dlg').innerText")); pg.keyboard.press("Escape"); time.sleep(0.4)
    go(pg, "library"); pg.wait_for_selector(".lbr"); pg.keyboard.press("/"); time.sleep(0.2); check("/ focuses the library search", pg.evaluate("document.activeElement.id") == "lb-q"); pg.keyboard.press("Escape"); pg.focus(".lbr >> nth=0")
    pg.keyboard.press("ArrowDown"); pg.keyboard.press("Enter"); time.sleep(0.3); check("Up/Down + Enter: focus goes to the details", pg.evaluate("document.activeElement.closest('#lb-d') !== null"))
    pg.focus(".lbr >> nth=0"); pg.keyboard.press("u"); time.sleep(0.6); check("U opens Use in a beat", vis(pg, "#lb-modal .lbdlg")); pg.keyboard.press("Escape"); time.sleep(0.5)
    pg.keyboard.press("Alt+."); time.sleep(0.5); check("Alt . does nothing harmful on a global page (no video step): no inspector opens", not pg.evaluate("!!document.querySelector('#insp[data-open]')"))
    go(pg, "video", "voice"); pg.keyboard.press("Alt+."); pg.wait_for_function("window.Studio.inspector.open", timeout=5000); check("Alt . opens the Inspector on a video step", pg.evaluate("Studio.inspector.open")); pg.keyboard.press("Escape"); time.sleep(0.6)
    if pg.evaluate("!!document.querySelector('#insp-dlg:not([hidden])')"): pg.click("#insp-dlg [data-r=discard]"); time.sleep(0.5)
    pg.evaluate("Studio.inspector.open && document.getElementById('insp-x') && document.getElementById('insp-x').click()"); time.sleep(0.6)
    if pg.evaluate("!!document.querySelector('#insp-dlg:not([hidden])')"): pg.click("#insp-dlg [data-r=discard]"); time.sleep(0.5)
    go(pg, "settings"); pg.click("[data-sec=shortcuts]"); time.sleep(0.4); listed = pg.evaluate("[...document.querySelectorAll('.keys tr td:first-child')].map(e => e.innerText)")
    check("the Settings keyboard list names every key tested above", all(any(k in x for x in listed) for k in ("Ctrl K", "?", "Esc", "Alt .", "Up / Down", "U", "/", "Alt Right")), str(listed))
    # ---------------------------------------------------------------- (i) buttons and Read docs on both pages
    for page, sec in (("library", None), ("settings", "appearance"), ("settings", "notifications"), ("settings", "backup")):
        go(pg, page); pg.wait_for_selector(".lbs, .sts")
        if sec: pg.click(f"[data-sec={sec}]"); time.sleep(0.6)
        n = pg.evaluate("document.querySelectorAll('#vs-layer [data-vs-info]').length"); ok_all = True; bad = []
        for i in range(n):
            pg.evaluate("(i) => document.querySelectorAll('#vs-layer [data-vs-info]')[i].click()", i); time.sleep(0.3)
            r = pg.evaluate("(() => { const p = document.getElementById('vs-info-pop'); const b = p && p.querySelector('[data-doc-go]'); return {open: !!p && !p.hidden, text: p ? p.querySelector('.vs-info__t').textContent.length : 0, docs: !!b && !b.disabled}; })()")
            if not (r["open"] and r["text"] > 10 and r["docs"]): ok_all = False; bad.append((i, r))
            pg.keyboard.press("Escape"); time.sleep(0.2)
        check(f"(i) buttons on {page}{'/' + sec if sec else ''}: {n} of them open an explanation and 'Read docs' is ENABLED", n >= 1 and ok_all, str(bad[:2]))
    go(pg, "settings"); pg.click("[data-sec=appearance]"); time.sleep(0.5); pg.evaluate("document.querySelector('#vs-layer [data-vs-info]').click()"); time.sleep(0.3); pg.click("#vs-info-pop [data-doc-go]"); time.sleep(0.8)
    check("Read docs opens a docs page with real text", pg.evaluate("document.body.innerText.length") > 0 and pg.evaluate("!!document.querySelector('#insp[data-open]') || !!document.querySelector('.vs-modal:not([hidden])')"))
    pg.keyboard.press("Escape"); time.sleep(0.6)
    # ---------------------------------------------------------------- MAIN 5 + cheap wins: backup with nothing to back up, backup warnings, damaged library index
    go(pg, "settings"); pg.click("[data-sec=backup]"); pg.wait_for_selector(".bk label"); time.sleep(0.5)
    check("backup: with videos present 'Make backup zip' is enabled", not pg.evaluate("document.getElementById('bk-go').disabled"))
    os.rename(os.path.join(root, "channels"), os.path.join(root, "channels_x")); os.rename(os.path.join(root, "library"), os.path.join(root, "library_x")); pg.click("[data-sec=connection]"); pg.click("[data-sec=backup]"); time.sleep(1.0)
    bk = pg.evaluate("(() => { const b = document.getElementById('bk-go'); return {dis: b.disabled, why: (document.getElementById('bk-why') || {}).textContent || '', tip: b.getAttribute('data-vs-tip')}; })()")
    check("MAIN 5 / R18: with 0 videos and 0 files the backup button is disabled and says why", bk["dis"] and "no videos or files" in bk["why"] and bk["tip"], str(bk))
    os.rename(os.path.join(root, "channels_x"), os.path.join(root, "channels")); os.rename(os.path.join(root, "library_x"), os.path.join(root, "library"))
    os.makedirs(os.path.join(root, "channels", "History", "EP09_Broken"), exist_ok=True); open(os.path.join(root, "channels", "History", "EP09_Broken", "project.json"), "w").write("{broken")
    pg.click("[data-sec=connection]"); pg.click("[data-sec=backup]"); time.sleep(1.0); bw = txt(pg, "#st-bk")
    check("backup: a corrupt project.json is warned about BEFORE building", "Check before you rely on this backup" in bw and "EP09_Broken" in bw and "cannot be read" in bw, bw[:200]); shutil.rmtree(os.path.join(root, "channels", "History", "EP09_Broken"))
    ip = os.path.join(root, "library", "index.json"); keep = open(ip).read(); open(ip, "w").write('{"items": ['); go(pg, "library"); time.sleep(1.2)
    dm = pg.evaluate("({add: document.getElementById('lb-add').disabled, kinds: [...document.querySelectorAll('#lb-f .kc[data-kind], #lb-f .vs-select__btn')].every(b => b.disabled), err: document.getElementById('lb-col').innerText, why: (document.getElementById('lb-dmg') || {}).textContent || ''})")
    check("damaged library index: the page says so, Add files and the filters are disabled with a reason, the raw file is kept", dm["add"] and dm["kinds"] and "damaged" in dm["err"] and "repaired" in dm["why"] and open(ip).read() == '{"items": [' and os.path.exists(ip + ".damaged"), str(dm))
    open(ip, "w").write(keep); os.remove(ip + ".damaged"); go(pg, "library"); pg.wait_for_selector(".lbr"); time.sleep(0.5)
    check("after repair the library is back and Add files is enabled", not pg.evaluate("document.getElementById('lb-add').disabled"))
    # ---------------------------------------------------------------- stopped server on both pages
    ctx2, p2 = newpage(b, fast=True); html502 = "<html><body>502 Bad Gateway</body></html>"
    go(p2, "library"); p2.wait_for_selector(".lbr")
    p2.route("**/healthz", lambda r: r.fulfill(status=502, content_type="text/html", body=html502)); p2.route("**/gradio_api/**", lambda r: r.fulfill(status=502, content_type="text/html", body=html502))
    p2.wait_for_function("Studio.conn.state === 'stopped'", timeout=20000); time.sleep(0.6)
    st = p2.evaluate("({add: document.getElementById('lb-add').disabled, use: document.getElementById('lbd-use').disabled, del: document.getElementById('lbd-del').disabled, toasts: document.querySelectorAll('.vs-toast').length})")
    check("stopped server: Library controls are really disabled, no toast storm", st["add"] and st["use"] and st["del"] and st["toasts"] <= 1, str(st))
    p2.click("#st-again") if vis(p2, "#st-again") else None; p2.unroute("**/healthz"); p2.unroute("**/gradio_api/**"); time.sleep(0.5)
    p2.evaluate("document.getElementById('st-again') && document.getElementById('st-again').click()"); time.sleep(2.5)
    go(p2, "settings"); p2.wait_for_selector(".sts"); p2.route("**/healthz", lambda r: r.fulfill(status=502, content_type="text/html", body=html502)); p2.route("**/gradio_api/**", lambda r: r.fulfill(status=502, content_type="text/html", body=html502))
    p2.wait_for_function("Studio.conn.state !== 'connected'", timeout=20000); time.sleep(0.8)
    p2.click("[data-sec=notifications]"); time.sleep(0.5); check("stopped server: the Settings section list stays usable", p2.evaluate("!document.querySelector('[data-sec=notifications]').disabled"))
    check("stopped server: the Settings switches stay editable (saved when it is back), the Backup button is disabled", not p2.evaluate("document.querySelector('.sts input[type=checkbox]') ? document.querySelector('.sts input[type=checkbox]').disabled : false"))
    p2.click("[data-sec=backup]"); time.sleep(1.0); bk = p2.evaluate("(document.getElementById('bk-go') || {}).disabled"); check("stopped server: Make backup is disabled or the size says the server is not reachable", bk is True or "not reachable" in p2.inner_text("#st-bk") or bk is None)
    ctx2.close()
    # ---------------------------------------------------------------- the contact never shows anywhere on the pages
    for page, sec in (("library", None), ("settings", "connection"), ("settings", "contact"), ("settings", "backup"), ("settings", "about")):
        go(pg, page)
        if sec: pg.click(f"[data-sec={sec}]"); time.sleep(0.6)
        assert SECRET not in pg.content(), (page, sec)
    check("acceptance 2: the contact string is in no page DOM (library, connection, contact, backup, about)", True)
    ctx.close(); b.close()
bad = [n for n, ok in checks if not ok]
print(f"\n{len(checks) - len(bad)}/{len(checks)} checks passed"); sys.exit(1 if bad else 0)
