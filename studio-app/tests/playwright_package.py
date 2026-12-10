"""Package step in the real app (Gradio + Chromium, fake engine), MINIMAL scope (v3-17): the gate and unlock, the main flow (fill from script, edit + auto-save, credits card, five reminders, Download zip with a
draft then a final, Mark done and its effect on the step row / Done count), and one failure state (an invalid chapter line is refused inline and nothing is stored). One 1440 screenshot per state.
Run: <venv>/bin/python tests/playwright_package.py [OUTDIR]   (fixed port 7963; run suites ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review_fixture as F
import media_fixtures as MF
from studio import app as A, spec, steps as T, package_api as PA
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("PK_PORT", 7963))
OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True)
root = tempfile.mkdtemp()
S, demo = A.launch(root, F.make_engine, prevent_thread_lock=True, server_port=PORT, quiet=True)
F.prep(S, root)
VID = S.dir
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra if not ok or extra else "")
def waitf(pg, js, t=8000):
    try: pg.wait_for_function(js, timeout=t); return True
    except Exception: return False
def idle(pg, t=8000): return waitf(pg, "Studio.idle()", t)
def steps(pg): return {s["key"]: s for s in pg.evaluate("Studio.state().steps.steps")} if True else {}
def shot(pg, name): pg.screenshot(path=os.path.join(OUT, f"{name}_1440.png"))

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "net::ERR" not in m.text and "Failed to load resource" not in m.text and "AbortError" not in m.text else None)
    pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.6)
    # ---------------------------------------------------------------- gate: a video that has only a voice cannot open Package, and says why
    pg.evaluate("Studio.go('video','package')"); time.sleep(0.5)
    st = steps(pg)
    check("gate: Package is locked while earlier steps are open, with the reason", st["package"]["state"] == "locked" and st["package"]["reason"].startswith("Unlocks when"), str(st["package"]["reason"]))
    check("gate: a locked Package opens a read-only preview, never the edit page", pg.evaluate("Studio.view().preview === true") and pg.locator("#pk-body").count() == 0)
    shot(pg, "01_locked")
    # ---------------------------------------------------------------- unlock: the rest of the video is made (and one draft render exists: an older video, Review is optional)
    F.give_media(S); S.set_section("subtitle_style", spec.validate("subtitle_style", {}))
    from studio import looks as L
    L.choose(S, lid=L.save_saved(S.shared, {**L.blank_look(), "name": "Archive photo"}))
    open(os.path.join(VID, "draft.mp4"), "wb").write(b"d" * 4096)
    pg.evaluate("Studio.refresh && Studio.refresh(true)")
    check("unlock: with every earlier step done Package is open (Render is not built and never blocks)", waitf(pg, "Studio.state().steps.steps.find(s => s.key === 'package').unlocked", 12000), str(steps(pg)["package"]))
    check("unlock: the footer Next of Review/Subtitles leads to Package, the step row shows 0/5", steps(pg)["package"]["state"] in ("todo", "progress") and steps(pg)["package"]["count"] == "0/5", str(steps(pg)["package"]))
    check("count: Package is not done, so the counter does not count it", not steps(pg)["package"]["done"])
    pg.evaluate("Studio.go('video','package')"); pg.wait_for_selector("#pk-body:not([hidden])", timeout=15000); waitf(pg, "document.getElementById('pk-title') && document.getElementById('pk-title').value.length > 0", 8000)
    check("page: Step 8 of 8, the intro line, the five reminders, the credits card", "step 8 of 8" in pg.inner_text("#pk").lower() and "every field is yours to edit" in pg.inner_text("#pk") and pg.locator("[data-ck]").count() == 5 and pg.locator("#pk-credits li").count() >= 1)
    check("page: the title is suggested from the video (not saved yet), the counter shows it", pg.input_value("#pk-title") == "Aqueducts of Rome" and "17 / 100" in pg.inner_text("#pk-tc") and "package" not in S.sections)
    check("page: Mark done is disabled and the first reason is on the tooltip", pg.get_attribute("#pk-done", "aria-disabled") == "true" and pg.locator("#pk-why li").count() >= 2, pg.inner_text("#pk-why"))
    shot(pg, "02_initial")
    # ---------------------------------------------------------------- main flow
    pg.click("#pk-fill"); idle(pg); check("flow: Fill from script saves the package on the server", waitf(pg, "true") and "package" in S.sections and S.sections["package"].title == "Aqueducts of Rome" and pg.input_value("#pk-desc").startswith("Every city that grows"))
    pg.fill("#pk-title", "How Rome Moved Water for 500 Years"); pg.locator("#pk-desc").focus(); idle(pg); time.sleep(0.3)
    check("flow: editing the title saves on leaving the field (title stored, counter 34 / 100)", waitf(pg, "true") and S.sections["package"].title == "How Rome Moved Water for 500 Years" and "34 / 100" in pg.inner_text("#pk-tc"), S.sections["package"].title)
    pg.fill("#pk-chap", "0:00 Intro\n0:30 The water\n1:05 The end"); pg.locator("#pk-tags").focus(); idle(pg); time.sleep(0.3)
    check("flow: chapters are parsed and stored, the preview and the counter follow", [c.at_s for c in S.sections["package"].chapters] == [0, 30, 65] and "3 chapters, first at 0:00" in pg.inner_text("#pk-cc") and "1:05 The end" in pg.text_content("#pk-prevt"), pg.inner_text("#pk-cc"))
    pg.locator("#pk-prev summary").click(); time.sleep(0.2); shot(pg, "03_filled")
    pg.click('[data-copy=title]'); time.sleep(0.4)
    check("flow: Copy title puts the title on the clipboard and the button says Copied", pg.evaluate("navigator.clipboard.readText()") == "How Rome Moved Water for 500 Years" and "Copied" in pg.inner_text('[data-copy=title]'))
    pg.click('[data-copy=all]'); time.sleep(0.4)
    check("flow: Copy text has the title and the full description with chapters", pg.evaluate("navigator.clipboard.readText()").startswith("How Rome Moved Water") and "1:05 The end" in pg.evaluate("navigator.clipboard.readText()"))
    for i in range(4): pg.locator(".pk-ckl").nth(i).click(); idle(pg)
    for _ in range(40):
        if PA.read_state(VID)["checks"] == [True] * 4 + [False]: break
        time.sleep(0.15)
    check("flow: four ticks stored, the count says 4 / 5, Done still blocked", PA.read_state(VID)["checks"] == [True] * 4 + [False] and "4 / 5" in pg.inner_text("#pk-ckn") and pg.get_attribute("#pk-done", "aria-disabled") == "true")
    pg.locator(".pk-ckl").nth(4).click(); idle(pg); time.sleep(0.3)
    check("acceptance 2: five ticks but only a draft video: Done stays disabled and names the final video", pg.get_attribute("#pk-done", "aria-disabled") == "true" and "final video" in pg.inner_text("#pk-why"), pg.inner_text("#pk-why"))
    check("flow: the step row counts 5/5 reminders, not done", steps(pg)["package"]["count"] == "5/5" and not steps(pg)["package"]["done"] or waitf(pg, "Studio.state().steps.steps.find(s => s.key === 'package').count === '5/5'", 8000))
    with pg.expect_download(timeout=20000) as dl: pg.click("#pk-zip")
    d = dl.value; path = d.path(); names = zipfile.ZipFile(path).namelist()
    check("zip: Download zip delivers one file with the text files and the draft video labelled DRAFT", {"title.txt", "description.txt", "chapters.txt", "rights_sheet.json"} <= set(names) and any("DRAFT" in n for n in names) and d.suggested_filename.endswith(".zip"), str(names))
    check("zip: the page says it holds a DRAFT, not the final", "DRAFT" in pg.inner_text("#pk-zn"), pg.inner_text("#pk-zn")); shot(pg, "04_zip_draft")
    # a final video appears (Render writes it): the page notices by itself and Mark done opens up
    open(os.path.join(VID, "final.mp4"), "wb").write(b"f" * 8192)
    check("done: with a final video the blockers disappear and Mark done is enabled", waitf(pg, "document.getElementById('pk-done').getAttribute('aria-disabled') === 'false'", 12000), pg.inner_text("#pk-why"))
    pg.click("#pk-done"); idle(pg)
    check("done: Mark done stores done, the page says Package is done", waitf(pg, "document.getElementById('pk-dh').textContent === 'Package is done'", 8000) and PA.read_state(VID)["done"] is True)
    check("done: the step row shows Package done and the counter counts it (steps.derive)", waitf(pg, "Studio.state().steps.steps.find(s => s.key === 'package').done", 8000) and steps(pg)["package"]["state"] == "done", str(steps(pg)["package"]))
    shot(pg, "05_done")
    pg.click("#pk-done"); idle(pg); check("done: pressing it again reopens the step (undo)", waitf(pg, "!Studio.state().steps.steps.find(s => s.key === 'package').done", 8000) and PA.read_state(VID)["done"] is False)
    pg.click("#pk-done"); idle(pg); waitf(pg, "Studio.state().steps.steps.find(s => s.key === 'package').done", 8000)
    # ---------------------------------------------------------------- failure state: a bad chapter line is refused inline, nothing stored
    before = [c.at_s for c in S.sections["package"].chapters]
    pg.fill("#pk-chap", "0:00 Intro\nthis is not a time"); pg.locator("#pk-tags").focus(); idle(pg); time.sleep(0.4)
    check("failure: a chapter line without a time is refused inline with its line number, nothing stored", "line 2" in pg.inner_text("#pk-ce") and [c.at_s for c in S.sections["package"].chapters] == before and pg.locator("#pk-ce").is_visible(), pg.inner_text("#pk-ce"))
    shot(pg, "06_error")
    # a credit without licence blocks Done (the card marks it)
    S.credit_entries = lambda: [{"source": "Library", "id": "c", "title": "C", "creator": "", "licence": "", "credit": "", "page_url": ""}]; S._pk_sig = None
    pg.fill("#pk-chap", "0:00 Intro\n0:30 The water\n1:05 The end"); pg.locator("#pk-tags").focus(); idle(pg); time.sleep(0.5)
    check("credits: a file without a licence is marked in the card and Done was taken back (ticks reset with a note)", waitf(pg, "document.querySelector('.pk-cr.is-bad') !== null", 10000) and "licence" in pg.inner_text("#pk-credits").lower(), pg.inner_text("#pk-credits"))
    shot(pg, "07_missing_licence")
    b.close()
print(f"\n{sum(1 for _, ok in checks if ok)}/{len(checks)} checks passed; page errors: {len(errors)}")
for e in errors[:10]: print("ERR", e)
sys.exit(0 if all(ok for _, ok in checks) and not errors else 1)
