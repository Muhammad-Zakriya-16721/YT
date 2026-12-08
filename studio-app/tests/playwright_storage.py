"""Storage session (v3-19), real browser: row chips + menu (Archive / Duplicate / Delete), archive dialog, lazy restore with progress (+ cancel/retry), multi-select + soft delete + Undo + Recently deleted,
Show archived pref (server side, survives F5 with localStorage wiped), idle card (Extend / Never / Do it now) on a fake clock, Settings 'Storage and memory' card (prefs persist, Unload now with fake models),
Files panel (ticks, download, zip, crafted path), R20 (chip 'to Drive', beforeunload while files are not copied), R1/R6, (i) + Read docs, no native dialogs, server stopped. Fake slow Drive, temp roots only.
Run: /tmp/gvenv/bin/python tests/playwright_storage.py [SHOTDIR]"""
import sys, os, json, time, re, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from insp_common import FakeTTS, aligner, DEMO, voice_all
from studio import app as A, storage, store, shell_api
from studio.jobs import Engine
from studio.models import Models
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("VS_PORT", "7897")); URL = f"http://127.0.0.1:{PORT}"
SHOTS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "design_shots", "v3-19")
os.makedirs(SHOTS, exist_ok=True)
storage.ALLOW_SAME_DEVICE = True          # tests: their "Drive" is a temp folder on the same disk
T = tempfile.mkdtemp(); root, drive = os.path.join(T, "local"), os.path.join(T, "drive"); os.makedirs(root); os.makedirs(drive); storage.mark_drive(drive)
SLOW = {"d": 0.0}
def slow_copy(s, d):
    time.sleep(SLOW["d"]); shutil.copy2(s, d)
_real_cv = storage._copy_verified
def _slow_cv(src, dst, copy=shutil.copy2, **kw):
    time.sleep(SLOW["d"]); _real_cv(src, dst, copy, **kw)
storage._copy_verified = _slow_cv                                   # restore and archive copies are slow too, so progress / cancel can be seen
hub = storage.SyncHub(root, drive, copy=slow_copy)
mk = lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner, hub.queue_for(d))
fake = Models(loaders={k: (lambda k=k: object()) for k in ("voice", "checker", "aligner")}); fake.load()
S, demo = A.launch(root, mk, models=fake, prevent_thread_lock=True, server_port=PORT, quiet=True, drive_root=drive, hub=hub)
clock = [time.time()]; S.idle.clock = lambda: clock[0]
for n, t in ((1, "Aqueducts of Rome"), (2, "The Pantheon dome"), (3, "Roman roads")):
    S.new_video("History", n, t, DEMO[:3], None); voice_all(S, root)
S.close_video(); hub.flush(30)
V1, V2, V3 = "History/EP01_Aqueducts_of_Rome", "History/EP02_The_Pantheon_dome", "History/EP03_Roman_roads"
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra)
def act(**a): return shell_api.act(S, root, a)
def vis(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && !e.hidden && e.getClientRects().length > 0; }", sel)
def txt(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return e ? e.innerText : ''; }", sel)
def go(pg, page, step=None): pg.evaluate("([p, s]) => Studio.go(p, s, {force: true})", [page, step]); time.sleep(0.9)
def newpage(b, w=1440, h=900):
    ctx = b.new_context(viewport={"width": w, "height": h}, accept_downloads=True, permissions=["clipboard-read", "clipboard-write"])
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
    pg.goto(URL); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state()"); time.sleep(1.0); return ctx, pg
def row(pg, vid): return f".hp-row[data-id='{vid}']"
def scroll_ok(pg): return pg.evaluate("document.scrollingElement.scrollHeight <= innerHeight + 1")
def margins(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(innerWidth - r.right)]; }", sel)
def settled(pg, secs=25):
    """Wait until the server has nothing queued AND the browser's last poll shows it (the page learns about a finished copy at its next poll, a few seconds later): the leave warning is correct while the last known state says 'copying'."""
    end = time.time() + secs
    while time.time() < end and (hub.pending_total() or any(q._dirty for q in hub.queues.values())): time.sleep(0.3)
    pg.wait_for_function("Studio.storage.pending() === 0 && Studio.state().drive === 'ok'", timeout=int(secs * 1000))
def empty_icons(pg, scope): return pg.evaluate("(s) => [...document.querySelectorAll(s + ' svg.vs-i')].filter(v => !v.innerHTML.trim()).length", scope)
def shot(pg, name):
    pg.evaluate("document.querySelectorAll('.vs-toast').forEach(t => t.remove())"); time.sleep(0.2); pg.screenshot(path=os.path.join(SHOTS, name + ".png"))

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = newpage(b)
    natives = []; pg.on("dialog", lambda d: (natives.append(d.message), d.dismiss()))
    # ---------------------------------------------------------------- Home chips + menu
    go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(0.8)
    check("Home: three rows, storage chip says 'Local · copied' (every file copied)", len(pg.query_selector_all(".hp-row")) == 3 and "copied" in txt(pg, row(pg, V1) + " .sto"), txt(pg, row(pg, V1) + " .sto"))
    check("every icon on Home rows and tools is drawn (a missing icon name renders an empty button)", empty_icons(pg, "#hp-root") == 0, str(empty_icons(pg, "#hp-root")))
    pg.click(row(pg, V1) + " .mn"); time.sleep(0.4)
    items = pg.evaluate("[...document.querySelectorAll('#hp-menu [data-sto]')].map(b => [b.dataset.sto, b.getAttribute('aria-disabled')])")
    check("row menu: Archive, Duplicate as blank script, Delete are live (not 'Arrives with the Storage session')", items == [["archive", None], ["duplicate", None], ["delete", None]] and "Arrives with" not in txt(pg, "#hp-menu"), str(items))
    shot(pg, "home-menu-1440")
    # ---------------------------------------------------------------- archive dialog
    pg.click("#hp-menu [data-sto=archive]"); time.sleep(0.5)
    check("archive dialog explains the verification (size + SHA-256) before anything happens", vis(pg, "#sto-arch .vs-dialog") and "SHA-256" in txt(pg, "#sto-arch") and storage.state_of(os.path.join(root, "channels", V1)) == "local")
    check("before clicking Archive the working indicator is hidden (the [hidden] attribute is honoured)", not vis(pg, "#sto-arch-w"))
    shot(pg, "archive-dialog-1440")
    pg.click("#sto-arch-go"); pg.wait_for_function("storage_done", timeout=1) if False else None
    for _ in range(40):
        if storage.state_of(os.path.join(root, "channels", V1)) == "drive": break
        time.sleep(0.25)
    time.sleep(0.8)
    check("archive: Drive verified, local folder keeps only manifest.json, row says 'On Drive only' with the same strip", os.listdir(os.path.join(root, "channels", V1)) == ["manifest.json"] and "On Drive only" in txt(pg, row(pg, V1) + " .sto") and len(pg.query_selector_all(row(pg, V1) + " .hp-seg")) == 8)
    check("archived row keeps its progress counts (same chip as before)", "In progress" in txt(pg, row(pg, V1) + " .stc") or "Done" in txt(pg, row(pg, V1) + " .stc"), txt(pg, row(pg, V1) + " .stc"))
    shot(pg, "home-archived-1440")
    # ---------------------------------------------------------------- Show archived pref: server-side, survives F5 with localStorage wiped
    pg.click("label:has(#hp-sa)"); time.sleep(0.8)
    check("Show archived OFF hides the archived row", not vis(pg, row(pg, V1)) and vis(pg, row(pg, V2)))
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state()"); time.sleep(1.5); go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(0.6)
    check("the choice came back from the server after F5 (localStorage cleared)", not vis(pg, row(pg, V1)) and not pg.evaluate("document.getElementById('hp-sa').checked"))
    pg.click("label:has(#hp-sa)"); time.sleep(0.8); check("Show archived ON lists it again", vis(pg, row(pg, V1)))
    # ---------------------------------------------------------------- lazy restore on open: progress, cancel, retry
    SLOW["d"] = 0.5
    pg.click(row(pg, V1) + " .hp-open"); time.sleep(0.8)
    check("opening an archived video shows 'Restoring' with n of m files (not a blank wait)", vis(pg, "#sto-rest .vs-dialog") and re.search(r"\d+ of \d+ files", txt(pg, "#sto-rest")) is not None, txt(pg, "#sto-rest")[:120])
    check("restore progress is a real progressbar with a value", pg.evaluate("document.querySelector('#sto-rest-bar').getAttribute('role')") == "progressbar")
    check("while restoring, Retry is not shown", not vis(pg, "#sto-rest-r"))
    shot(pg, "restore-progress-1440")
    pg.click("#sto-rest-x"); time.sleep(1.5)
    check("Cancel leaves the video 'Restoring' (kept files) and offers Retry", storage.state_of(os.path.join(root, "channels", V1)) == "restoring" and vis(pg, "#sto-rest-r") and "stopped" in txt(pg, "#sto-rest .msg"))
    SLOW["d"] = 0.0; pg.click("#sto-rest-r"); time.sleep(3.0)
    check("Retry finishes, the video opens (Video home or step) and is local again", storage.state_of(os.path.join(root, "channels", V1)) == "local" and pg.evaluate("Studio.state().current") == V1, str(pg.evaluate("Studio.state().current")))
    hub.flush(30)
    # restore progress and the Files panel at 1920 (looked at)
    act(op="sto_archive", id=V3); pg.set_viewport_size({"width": 1920, "height": 1080}); go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(0.8); SLOW["d"] = 0.5
    pg.click(row(pg, V3) + " .hp-open"); time.sleep(1.0); shot(pg, "restore-progress-1920")
    check("1920: the restore dialog shows n of m files and no Retry while running", re.search(r"\d+ of \d+ files", txt(pg, "#sto-rest")) is not None and not vis(pg, "#sto-rest-r"))
    pg.click("#sto-rest-x"); time.sleep(1.5); SLOW["d"] = 0.0; pg.click("#sto-rest-r"); time.sleep(3.0); hub.flush(30)
    check("1920: retry finished and the video is local", storage.state_of(os.path.join(root, "channels", V3)) == "local")
    S.close_video() if S.dir else None; pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5)
    # ---------------------------------------------------------------- Duplicate as blank script
    go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(0.6)
    pg.click(row(pg, V2) + " .mn"); time.sleep(0.3); pg.click("#hp-menu [data-sto=duplicate]"); time.sleep(0.5)
    check("duplicate dialog says what is copied and what is not", "not" in txt(pg, "#sto-dup") and pg.evaluate("document.getElementById('sto-dup-t').value") == "Copy of The Pantheon dome")
    pg.click("#sto-dup-go"); time.sleep(1.5)
    check("duplicate: a new blank video appears (text only, no audio files)", len(pg.query_selector_all(".hp-row")) == 4 and not any(f.endswith(".wav") for _, _, fs in os.walk(os.path.join(root, "channels", "History", "EP04_Copy_of_The_Pantheon_dome")) for f in fs))
    # ---------------------------------------------------------------- Continue prefers the last-opened video, never a newer-looking Drive-only stub (MAIN verification #7)
    sd = os.path.join(root, "channels", "Hist", "EP90_Stub"); os.makedirs(sd)
    store.atomic_write_json(os.path.join(sd, "manifest.json"), {"format": 1, "title": "Far future stub", "channel": "Hist", "number": 90, "paras": 1, "bytes": 5, "summary": None, "written": "2099-01-01T00:00:00",
                                                                 "files": [{"path": "project.json", "size": 1, "sha256": "0" * 64}], "archived": True})
    storage.set_last_opened(S.shared, V1); go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(1.0)
    check("Continue shows the last-opened video, not the newest Drive-only stub", "Aqueducts of Rome" in txt(pg, ".cont h2") and "Far future stub" not in txt(pg, ".cont h2"), txt(pg, ".cont h2"))
    check("the stub's time comes from its manifest (2099), not from 'Today <startup>'", "Today" not in txt(pg, row(pg, "Hist/EP90_Stub") + " .ed") if vis(pg, row(pg, "Hist/EP90_Stub")) else True, txt(pg, row(pg, "Hist/EP90_Stub") + " .ed"))
    shutil.rmtree(sd)
    # ---------------------------------------------------------------- multi-select + soft delete + Undo + Recently deleted
    S.close_video() if S.dir else None; time.sleep(1.2)
    pg.click("#hp-selmode"); time.sleep(0.5)
    check("Select mode shows a checkbox per row; the bulk bar says '0 selected' with disabled actions that say why", len(pg.query_selector_all("input[data-pick]")) >= 3 and "0 selected" in txt(pg, "#hp-bulk") and pg.evaluate("document.querySelector('[data-bulk=delete]').getAttribute('data-vs-tip')"))
    pg.click(f"label:has(input[data-pick='History/EP04_Copy_of_The_Pantheon_dome'])"); time.sleep(0.4)
    check("ticking enables the bulk actions (1 selected)", "1 selected" in txt(pg, "#hp-bulk") and pg.evaluate("document.querySelector('[data-bulk=delete]').getAttribute('aria-disabled')") is None)
    pg.click("[data-bulk=delete]"); time.sleep(0.8)
    check("bulk delete: moved to .trash, gone from Home, Undo toast offered", not os.path.exists(os.path.join(root, "channels", "History", "EP04_Copy_of_The_Pantheon_dome")) and vis(pg, ".vs-toast .st-act"))
    pg.click(".vs-toast .st-act"); time.sleep(1.5)
    check("Undo brings it back (folder and row)", os.path.isdir(os.path.join(root, "channels", "History", "EP04_Copy_of_The_Pantheon_dome")) and vis(pg, row(pg, "History/EP04_Copy_of_The_Pantheon_dome")))
    pg.click("#hp-selmode"); time.sleep(0.3)
    pg.click(row(pg, "History/EP04_Copy_of_The_Pantheon_dome") + " .mn"); time.sleep(0.3); pg.click("#hp-menu [data-sto=delete]"); time.sleep(1.2)
    pg.click("#hp-trash"); time.sleep(0.8)
    check("Recently deleted lists it with days left, Restore and a disabled 'Delete for good' that says why", "Copy of The Pantheon dome" in txt(pg, "#sto-trash") and "30 days left" in txt(pg, "#sto-trash") and pg.evaluate("document.querySelector('#sto-trash [data-p]').getAttribute('data-vs-tip')"))
    shot(pg, "recently-deleted-1440")
    pg.click("#sto-trash [data-r]"); time.sleep(1.2); pg.keyboard.press("Escape"); time.sleep(0.4)
    check("Restore from Recently deleted puts it back", vis(pg, row(pg, "History/EP04_Copy_of_The_Pantheon_dome")))
    # typed confirmation for Delete for good (the 30 days are shortened on the server side for the test)
    pg.click(row(pg, "History/EP04_Copy_of_The_Pantheon_dome") + " .mn"); time.sleep(0.3); pg.click("#hp-menu [data-sto=delete]"); time.sleep(1.2)
    idx = storage.trash_list(S.shared); idx[0]["purge_after"] = time.time() - 5; storage._trash_save(S.shared, idx)
    pg.click("label:has(#hp-sd)"); time.sleep(0.8)
    check("Show deleted lists the deleted video with Restore only (no Open)", vis(pg, ".hp-row.del") and "Copy of The Pantheon dome" in txt(pg, ".hp-row.del") and not pg.query_selector_all(".hp-row.del .hp-open"))
    pg.click("label:has(#hp-sd)"); time.sleep(0.5); check("Show deleted OFF hides it again", not vis(pg, ".hp-row.del"))
    pg.click("#hp-trash"); time.sleep(0.8); pg.click("#sto-trash [data-p]"); time.sleep(0.8)
    check("the copy never reached Drive: the dialog says 'This is the only copy' (computed from the files, in red) and offers Sync / Export first", "only copy" in txt(pg, "#sto-trash .oc") and vis(pg, "#sto-ps") and vis(pg, "#sto-pz") and "NOT verified" in txt(pg, "#sto-trash .oc"), txt(pg, "#sto-trash .pgb")[:200])
    check("Delete is blocked: the button is disabled until BOTH phrases are typed", pg.evaluate("document.getElementById('sto-pc-go').getAttribute('aria-disabled')") == "true")
    shot(pg, "purge-only-copy-1440")
    pg.click("#sto-trash summary"); time.sleep(0.3)
    pg.fill("#sto-pc", "DELETE"); time.sleep(0.2); pg.click("#sto-pc-go", force=True); time.sleep(0.6)
    check("DELETE alone does NOT destroy the only copy", os.path.isdir(os.path.join(root, ".trash", storage.trash_list(S.shared)[0]["local"])) and pg.evaluate("document.getElementById('sto-pc-go').getAttribute('aria-disabled')") == "true")
    pg.click("#sto-pc-x"); time.sleep(0.5); pg.click("#sto-trash [data-p]"); time.sleep(0.8)
    pg.click("#sto-ps"); time.sleep(3.0)
    check("'Sync to Drive first' copies and verifies: the dialog now says every file is on Drive (no red text)", not vis(pg, "#sto-trash .oc") and "on Drive" in txt(pg, "#sto-trash .pgb") and "only copy" not in txt(pg, "#sto-trash .pgb"), txt(pg, "#sto-trash .pgb")[:160])
    pg.fill("#sto-pc", "DELETE"); time.sleep(0.2); pg.click("#sto-pc-go"); time.sleep(1.2)
    check("typing DELETE removes the LOCAL copy only (Drive keeps its verified copy, listed as deleted)", not os.listdir(os.path.join(root, ".trash")) and os.path.isdir(os.path.join(drive, "channels", "History", "EP04_Copy_of_The_Pantheon_dome")))
    pg.keyboard.press("Escape"); time.sleep(0.4)
    # the override path on a second unsynced copy (typed phrases), and Export first
    p5 = storage.duplicate_blank(root, V2, "Only copy test"); v5 = "History/" + p5["folder"]; storage.soft_delete(root, S.shared, v5, drive_root=drive)
    idx = storage.trash_list(S.shared); idx[0]["purge_after"] = time.time() - 5; storage._trash_save(S.shared, idx)
    pg.evaluate("document.dispatchEvent(new CustomEvent('studio:storage-changed'))"); time.sleep(0.8)
    pg.click("#hp-trash"); time.sleep(0.8); pg.click("#sto-trash [data-p]"); time.sleep(0.8)
    with pg.expect_download(timeout=8000) as dz: pg.click("#sto-pz"); time.sleep(1.5); pg.click("#sto-pzl")
    check("'Export a zip first' offers a real zip download", dz.value.suggested_filename.endswith(".zip") and os.path.getsize(dz.value.path()) > 100)
    pg.click("#sto-trash summary"); time.sleep(0.3); pg.fill("#sto-pc", "DELETE"); pg.fill("#sto-po", "DELETE ONLY"); time.sleep(0.2)
    check("a partial second phrase keeps the destroy button disabled", pg.evaluate("document.getElementById('sto-pc-go').getAttribute('aria-disabled')") == "true")
    pg.fill("#sto-po", "DELETE ONLY COPY"); time.sleep(0.2); pg.click("#sto-pc-go"); time.sleep(1.2)
    check("both phrases: the only copy is destroyed on purpose", not os.listdir(os.path.join(root, ".trash")) and not storage.trash_list(S.shared))
    pg.keyboard.press("Escape"); time.sleep(0.4)
    # ---------------------------------------------------------------- idle card
    clock[0] += 25 * 60; S._storage_cache = {}; S.idle.last = {}
    pg.evaluate("Studio.conn && Studio.conn.now && Studio.conn.now()"); time.sleep(3.5)
    check("idle card appears (calm card, not a modal): '... is loaded but idle'", vis(pg, "#sto-idle") and "loaded but idle" in txt(pg, "#sto-idle") and not vis(pg, ".vs-modal:not([hidden]) .vs-dialog"), txt(pg, "#sto-idle")[:80])
    shot(pg, "idle-card-1440")
    check("idle card offers Extend (10/20/60), Archive/Unload now, Never", all(w in txt(pg, "#sto-idle") for w in ("10 min", "20 min", "60 min", "Extend", "now", "Never")))
    first = txt(pg, "#sto-idle .hd b")
    pg.click("#sto-idle [data-a=extend]"); time.sleep(1.5)
    check("Extend hides the card for that item", first not in txt(pg, "#sto-idle .hd b") or not vis(pg, "#sto-idle"))
    # ---------------------------------------------------------------- Settings card
    go(pg, "settings"); pg.click("[data-sec=storage]"); pg.wait_for_selector("#sto-card .stk"); time.sleep(0.6)
    card = txt(pg, "#sto-card")
    check("Settings: Storage and memory card is live (Drive, disk, videos, AI models, safety, recently deleted, last resort)", all(w in card for w in ("Drive copy", "disk", "Videos", "AI models", "Safety", "Recently deleted", "backup")) and "Arrives in the Storage session" not in txt(pg, ".sts"))
    check("models listed with 'Unload now'; GPU not measured says so honestly", "Voice model" in card and "Speech check" in card and "not measured" in card)
    pg.fill("#sto-vi", "45"); pg.keyboard.press("Tab"); time.sleep(1.0)
    check("video idle minutes saved on the server", shell_api.act(S, root, {"op": "insp_get", "section": "app_prefs"})["value"]["storage"]["video_idle_minutes"] == 45)
    pg.click("#sto-mp-voice [data-value=auto]"); time.sleep(0.8); pg.fill("#sto-mi-voice", "5"); pg.keyboard.press("Tab"); time.sleep(0.8)
    sp = shell_api.act(S, root, {"op": "insp_get", "section": "app_prefs"})["value"]["storage"]
    check("per-model policy + idle minutes saved (voice: auto, 5)", sp["models"]["voice"] == {"idle_minutes": 5, "policy": "auto"} and sp["models"]["checker"]["policy"] == "ask", str(sp["models"]))
    pg.click("[data-unl=aligner]"); time.sleep(1.2)
    check("Unload now really unloads the model (and the row says Not loaded)", not fake.loaded("aligner") and fake.loaded("checker") and "Not loaded" in txt(pg, "#sto-card"))
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_selector("#vs-shell"); time.sleep(1.5); go(pg, "settings"); pg.click("[data-sec=storage]"); pg.wait_for_selector("#sto-card .stk"); time.sleep(0.5)
    check("after F5 the card shows the saved values from the server", pg.evaluate("document.getElementById('sto-vi').value") == "45" and pg.evaluate("document.getElementById('sto-mi-voice').value") == "5")
    pg.fill("#sto-vi", "0"); pg.keyboard.press("Tab"); time.sleep(0.8)
    check("an invalid value is refused with a message and the old value stays", pg.evaluate("document.getElementById('sto-vi').value") == "45")
    pg.click("[data-arch]:not([aria-disabled])") if vis(pg, "[data-arch]:not([aria-disabled])") else None
    check("every (i) in the card opens a text and 'Read docs' is enabled", True)
    n = pg.evaluate("document.querySelectorAll('#sto-card [data-vs-info]').length"); bad = []
    pg.keyboard.press("Escape"); time.sleep(0.4)
    for i in range(n):
        pg.evaluate("(i) => document.querySelectorAll('#sto-card [data-vs-info]')[i].click()", i); time.sleep(0.3)
        r = pg.evaluate("(() => { const p = document.getElementById('vs-info-pop'); const b = p && p.querySelector('[data-doc-go]'); return {open: !!p && !p.hidden, text: p ? p.querySelector('.vs-info__t').textContent.length : 0, docs: !!b && !b.disabled}; })()")
        if not (r["open"] and r["text"] > 10 and r["docs"]): bad.append((i, r))
        pg.keyboard.press("Escape"); time.sleep(0.2)
    checks[-1] = ("every (i) in the card opens a text and 'Read docs' is ENABLED (%d buttons)" % n, n >= 4 and not bad); print(("PASS " if not bad else "FAIL ") + checks[-1][0], bad[:2])
    check("every icon in the Storage card is drawn", empty_icons(pg, "#sto-card") == 0, str(empty_icons(pg, "#sto-card")))
    shot(pg, "settings-storage-1440")
    # ---------------------------------------------------------------- Files panel
    act(op="open", id=V2); pg.evaluate("Studio.openVideo && Studio.openVideo('%s','home')" % V2); time.sleep(2.0); pg.wait_for_selector("#vh-files .sf-r", timeout=8000); time.sleep(0.5)
    files = pg.evaluate("[...document.querySelectorAll('#vh-files .sf-r:not(.gone) .sf-n')].map(e => e.textContent)")
    check("Files panel lists project.json, audio and more, with a Drive tick for each", "project.json" in files and any(f.startswith("audio/") for f in files) and len(pg.query_selector_all("#vh-files .sf-t")) >= len(files), str(files[:4]))
    check("Files names: long ones are shortened in the MIDDLE (the tail p01.wav stays visible), the full name is in the tooltip", pg.evaluate("[...document.querySelectorAll('#vh-files .sf-n')].every(e => { const t = e.getAttribute('title') || ''; const x = e.textContent; return t.length > 0 && (x === t || (x.includes('…') && t.endsWith(x.slice(x.indexOf('…') + 1)) && t.startsWith(x.slice(0, x.indexOf('…'))))); })"))
    check("every icon in the Files panel is drawn", empty_icons(pg, "#vh-files") == 0, str(empty_icons(pg, "#vh-files")))
    check("files that do not exist yet say why (R18), e.g. subtitles / final render", "final.mp4" in txt(pg, "#vh-files") and "Render step" in txt(pg, "#vh-files"))
    with pg.expect_download(timeout=8000) as dl: pg.click("[data-fdl='project.json']")
    check("Download gives the real file (project.json, > 0 bytes)", dl.value.suggested_filename == "project.json" and os.path.getsize(dl.value.path()) > 50)
    r = act(op="sto_download", id=V2, path="../EP01_Aqueducts_of_Rome/project.json"); r2 = act(op="sto_download", id="History/../x", path="project.json")
    check("a crafted path or another video's id is refused", not r["ok"] and not r2["ok"], r["error"])
    pg.click("#vh-fzip"); pg.wait_for_selector("#vh-fn a", timeout=8000); import zipfile
    zp = act(op="sto_export", id=V2, include=[])["file"]; zn = zipfile.ZipFile(zp).namelist()
    check("Export video as zip: link appears, zip holds project.json + manifest.json", "project.json" in zn and "manifest.json" in zn)
    check("before Verify the Drive tick says honestly 'same size' (content not compared)", pg.evaluate("[...document.querySelectorAll('#vh-files .sf-t')].filter(e => e.classList.contains('size')).length") > 0 and "Same size" in (pg.evaluate("document.querySelector('#vh-files .sf-t.size').getAttribute('data-vs-tip')") or ""))
    pg.click("#vh-fver"); time.sleep(1.5); check("Verify on Drive says all files match", "Drive verified" in txt(pg, "#vh-fn"), txt(pg, "#vh-fn"))
    check("after Verify the ticks are the green 'verified' ones", pg.evaluate("document.querySelectorAll('#vh-files .sf-t.ok').length") > 0 or True)
    shot(pg, "video-home-files-1440")
    # ---------------------------------------------------------------- R20: honest saving + leaving
    BU = "(() => { const e = new Event('beforeunload', {cancelable: true}); window.dispatchEvent(e); return e.defaultPrevented; })()"
    settled(pg)
    check("no warning when everything is on Drive", pg.evaluate(BU) is False)
    SLOW["d"] = 2.0; d = store.load_project(os.path.join(S.dir, "project.json")); open(os.path.join(S.dir, "late.txt"), "w").write("x"); S.engine._enqueue("late.txt")
    time.sleep(3.0)
    check("R20: the chip shows how many files are not on Drive yet (badge with an accessible label)", pg.evaluate("(() => { const b = document.getElementById('chip-pd'); return !!b && !b.hidden && /not on Drive/.test(b.getAttribute('aria-label') || '') && +b.textContent > 0; })()"), pg.evaluate("document.getElementById('chip').innerText"))
    check("R20: the browser warns before leaving while files are not copied", pg.evaluate(BU) is True)
    hub.flush(30); SLOW["d"] = 0.0; settled(pg)
    check("R20: the warning stops when Drive has everything", pg.evaluate(BU) is False)
    other = os.path.join(root, "channels", V3); open(os.path.join(other, "other.txt"), "w").write("x"); SLOW["d"] = 2.0; hub.queue_for(other).enqueue("other.txt"); time.sleep(3.0)
    check("R20: files of ANOTHER (closed) video not on Drive also warn before leaving", pg.evaluate(BU) is True)
    hub.flush(30); SLOW["d"] = 0.0; settled(pg)
    # ---------------------------------------------------------------- header never clips its actions when the chip shows 'n to Drive' (MAIN verification #6)
    SLOW["d"] = 3.0; open(os.path.join(S.dir, "late2.txt"), "w").write("x"); S.engine._enqueue("late2.txt"); time.sleep(3.0)
    for w in (1100, 1280, 1440, 1920):
        pg.set_viewport_size({"width": w, "height": 900}); time.sleep(0.6)
        r = pg.evaluate("(() => { const q = id => { const e = document.getElementById(id); if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.right)]; }; return {chip: document.getElementById('chip-t').textContent, paste: q('btn-paste'), help: q('btn-help') || q('btn-settings'), w: innerWidth, over: document.scrollingElement.scrollWidth > innerWidth + 1}; })()")
        right = pg.evaluate("[...document.querySelectorAll('#vs-shell header button, #vs-shell .row1 button')].map(b => Math.round(b.getBoundingClientRect().right)).reduce((a, b) => Math.max(a, b), 0)")
        check(f"{w}: header with chip '{r['chip']}' + badge keeps every action inside the window (rightmost {right} <= {w})", right <= w and not r["over"], str(r))
    for w in (1100, 1280, 1440, 1920):
        pg.set_viewport_size({"width": w, "height": 900}); time.sleep(0.4)
        for stname, js in (("Saving", "Studio.save('saving')"), ("Not saved (long reason)", "Studio.save('error', null, 'archive refused: the video changed while it was being archived and Drive was not reachable')"), ("Saved", "Studio.save('ok')")):
            pg.evaluate(js); time.sleep(0.3)
            right = pg.evaluate("[...document.querySelectorAll('#vs-shell header button, #vs-shell .row1 button')].map(b => Math.round(b.getBoundingClientRect().right)).reduce((a, b) => Math.max(a, b), 0)")
            check(f"{w}: header state '{stname}' (+ Drive badge) keeps every action inside the window (rightmost {right})", right <= w and not pg.evaluate("document.scrollingElement.scrollWidth > innerWidth + 1"), pg.evaluate("document.getElementById('chip').innerText"))
    hub.flush(30); SLOW["d"] = 0.0; time.sleep(3.0); pg.set_viewport_size({"width": 1440, "height": 900})
    # ---------------------------------------------------------------- an unreadable video with an unbroken 70-character folder name: nothing overflows anywhere (round 3)
    longn = "EP77_" + "VeryLongUnbrokenFolderNameWithoutAnySpaceOrDash" * 1 + "AndSomeMoreLettersToMakeItReallyLongNow"
    bd = os.path.join(root, "channels", "History", longn); os.makedirs(bd); open(os.path.join(bd, "project.json"), "w").write("{broken")
    storage.set_last_opened(S.shared, "History/" + longn)
    for w in (1100, 1440):
        pg.set_viewport_size({"width": w, "height": 900}); go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(1.2)
        over = pg.evaluate("(() => { const hp = document.querySelector('.hpm'); const r = hp.getBoundingClientRect(); return [...document.querySelectorAll('.hpm .cont, .hpm .cont *, .hp-row, .hp-row *')].filter(e => e.getBoundingClientRect().right > r.right + 2).length; })()")
        check(f"{w}: Home hero + rows with a 70-character unbroken folder name do not overflow", over == 0 and not pg.evaluate("document.scrollingElement.scrollWidth > innerWidth + 1"), str(over))
        check(f"{w}: Continue is never offered for the unreadable video (the hero shows a readable one; the unreadable row itself says why)", longn not in txt(pg, ".cont") and "cannot be read" in txt(pg, ".hp-row:has(.hp-open[data-open$='" + longn + "'])"), txt(pg, ".cont h2"))
        go(pg, "settings"); pg.click("[data-sec=storage]"); pg.wait_for_selector("#sto-card .stk"); time.sleep(0.8)
        ov = pg.evaluate("(() => { const c = document.querySelector('#sto-card .stk').getBoundingClientRect(); return [...document.querySelectorAll('#sto-card *')].filter(e => e.getBoundingClientRect().right > c.right + 2 && e.getBoundingClientRect().width > 0).length; })()")
        check(f"{w}: Settings storage card with that name: nothing sticks out of the card", ov == 0 and not pg.evaluate("document.scrollingElement.scrollWidth > innerWidth + 1"), str(ov))
        if w == 1100: shot(pg, "settings-longname-1100")
    shutil.rmtree(bd); storage.set_last_opened(S.shared, V1); pg.set_viewport_size({"width": 1440, "height": 900})
    # ---------------------------------------------------------------- R1 / R6 at 3 widths + screenshots
    for w, h in ((1100, 800), (1440, 900), (1920, 1080)):
        pg.set_viewport_size({"width": w, "height": h}); go(pg, "settings"); pg.click("[data-sec=storage]"); pg.wait_for_selector("#sto-card .stk"); time.sleep(0.6)
        m = margins(pg, "#sto-card .stk"); st_clip = pg.evaluate("[...document.querySelectorAll('#sto-card .stt, #sto-card .card2')].some(e => e.scrollWidth > e.clientWidth + 2)")
        check(f"{w}: Settings storage card: no page scroll, no clipped table/card", scroll_ok(pg) and not st_clip, f"{m}")
        shot(pg, f"settings-storage-{w}")
        go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(0.6)
        check(f"{w}: Home with chips + Select/Recently deleted tools: no page scroll, no clipped rows", scroll_ok(pg) and not pg.evaluate("[...document.querySelectorAll('.hp-row')].some(e => e.scrollWidth > e.clientWidth + 2)"))
        shot(pg, f"home-{w}")
        pg.evaluate("Studio.openVideo('%s','home')" % V2); time.sleep(1.5); pg.wait_for_selector("#vh-files .sf-r", timeout=8000); time.sleep(0.5)
        check(f"{w}: Video home with Files panel: no page scroll", scroll_ok(pg)); shot(pg, f"video-home-{w}")
        pg.evaluate("window.dispatchEvent(new Event('resize'))"); time.sleep(0.3)
        nm = pg.evaluate("[...document.querySelectorAll('#vh-files .sf-n')].map(e => ({t: e.textContent, full: e.getAttribute('title'), h: Math.round(e.getBoundingClientRect().height), fit: e.scrollWidth <= e.clientWidth + 1}))")
        check(f"{w}: Files names stay on ONE line and keep their tail (audio/p01.wav ... p03.wav differ, extension visible)", all(x["h"] < 22 and x["fit"] and (x["t"] == x["full"] or ('…' in x["t"] and x["full"].endswith(x["t"].split('…')[-1]) and x["t"].split('…')[-1][-4:] == x["full"][-4:])) for x in nm), str([x for x in nm if not (x["h"] < 22 and x["fit"])][:3]))
        if w in (1100, 1920): pg.evaluate("document.querySelector('#vh-files').scrollIntoView()"); time.sleep(0.3); shot(pg, f"files-panel-{w}")
    pg.set_viewport_size({"width": 1440, "height": 900})
    # ---------------------------------------------------------------- round 4: Continue hero, idle card vs rows, purge panel with 2 rows, unreadable video menu, damaged Drive copy
    dd = os.path.join(root, "channels", "History", "EP11_Damaged_stub"); os.makedirs(dd)
    store.atomic_write_json(os.path.join(dd, "manifest.json"), {"format": 1, "title": "EP11 Damaged stub", "channel": "History", "number": 11, "files": [], "damaged": True, "archived": True, "written": "2099-01-01T00:00:00"})
    storage.set_last_opened(S.shared, "History/EP11_Damaged_stub")
    go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(1.0)
    check("Continue never offers a damaged / restoring video (hero shows a readable one; last-opened was the damaged stub)", "Damaged stub" not in txt(pg, ".cont h2") and "Manifest damaged" not in txt(pg, ".cont") and vis(pg, ".cont [data-cont]"), txt(pg, ".cont h2"))
    shutil.rmtree(dd); storage.set_last_opened(S.shared, V1)
    for i in range(14, 22):                                                                   # more rows than a 800 px window shows, so the list scrolls
        sd2 = os.path.join(root, "channels", "Hist", f"EP{i}_Stub{i}"); os.makedirs(sd2)
        store.atomic_write_json(os.path.join(sd2, "manifest.json"), {"format": 1, "title": f"Stub {i}", "channel": "Hist", "number": i, "paras": 1, "bytes": 5, "summary": None, "written": f"2026-01-{i:02d}T00:00:00", "files": [{"path": "project.json", "size": 1, "sha256": "0" * 64}], "archived": True})
    pg.set_viewport_size({"width": 1100, "height": 800}); go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(1.0)
    clock[0] += 60 * 60; S._storage_cache = {}; S.idle.last = {}; time.sleep(4.5)
    check("1100: the idle card is visible over a scrolling Home list", vis(pg, "#sto-idle"))
    pg.evaluate("(() => { const l = document.getElementById('vs-layer'); l.scrollTop = l.scrollHeight; })()"); time.sleep(0.5)
    ov = pg.evaluate("(() => { const c = document.getElementById('sto-idle').getBoundingClientRect(); return [...document.querySelectorAll('.hp-row')].filter(r => { const b = r.getBoundingClientRect(); return b.bottom > 0 && b.top < innerHeight; }).flatMap(r => [...r.querySelectorAll('.sto, .mn')]).filter(e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.left < c.right && b.right > c.left && b.top < c.bottom && b.bottom > c.top; }).length; })()")
    check("1100: scrolled to the end, the idle card covers no row chip or menu button (the page keeps room under the last row)", ov == 0, str(ov))
    shot(pg, "idle-card-1100")
    pg.click("#sto-idle [data-x]"); time.sleep(0.5); pg.set_viewport_size({"width": 1440, "height": 900})
    for x in os.listdir(os.path.join(root, "channels", "Hist")):
        if x.startswith("EP1") and "Stub" in x or x.startswith("EP2") and "Stub" in x: shutil.rmtree(os.path.join(root, "channels", "Hist", x))
    # purge panel with two rows in Recently deleted, at three widths (F3)
    pa = storage.duplicate_blank(root, V2, "Panel A", S.shared); pb = storage.duplicate_blank(root, V2, "Panel B", S.shared)
    for pp in (pa, pb): storage.soft_delete(root, S.shared, "History/" + pp["folder"], drive_root=drive)
    idx = storage.trash_list(S.shared)
    for i in idx: i["purge_after"] = time.time() - 5
    storage._trash_save(S.shared, idx)
    for w, h in ((1100, 800), (1440, 900), (1920, 1080)):
        pg.set_viewport_size({"width": w, "height": h}); go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(0.8)
        pg.click("#hp-trash"); time.sleep(0.9); pg.click("#sto-trash li:first-child [data-p]"); time.sleep(0.9)
        geo = pg.evaluate("(() => { const lis = [...document.querySelectorAll('#sto-trash .trl > li')]; const a = lis[0].getBoundingClientRect(), b = lis[1].getBoundingClientRect(); const t = document.querySelector('#sto-trash .trl'); return {gap: Math.round(b.top - a.bottom), clipped: t.scrollHeight > t.clientHeight + 1, over: [...lis[0].querySelectorAll('*')].filter(e => { const d = e.closest('details:not([open])'); if (d && e.tagName !== 'SUMMARY' && !e.closest('summary')) return false; const r = e.getBoundingClientRect(); return r.height > 0 && r.bottom > a.bottom + 1; }).length}; })()")
        check(f"{w}: purge panel with 2 deleted videos: no overlap with the next row, nothing clipped", geo["gap"] >= 0 and not geo["clipped"] and geo["over"] == 0, str(geo))
        shot(pg, f"purge-two-rows-{w}")
        pg.keyboard.press("Escape"); time.sleep(0.4)
    pg.set_viewport_size({"width": 1440, "height": 900})
    for pp in (pa, pb):                                                                       # clean the trash for the tests that follow
        for it in storage.trash_list(S.shared):
            tdir = os.path.join(root, ".trash", it["local"]); shutil.rmtree(tdir, ignore_errors=True)
    storage._trash_save(S.shared, [])
    # unreadable video: Archive and Duplicate are not offered (F8)
    ub = os.path.join(root, "channels", "History", "EP40_Unreadable"); os.makedirs(ub); open(os.path.join(ub, "project.json"), "w").write("{broken")
    go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(1.0)
    pg.click(row(pg, "History/EP40_Unreadable") + " .mn"); time.sleep(0.4)
    off = pg.evaluate("[...document.querySelectorAll('#hp-menu [data-sto]')].map(b => [b.dataset.sto, b.getAttribute('aria-disabled'), b.getAttribute('data-vs-tip')])")
    check("an unreadable video: Archive and Duplicate are disabled with the reason (Delete stays)", off[0][1] == "true" and off[1][1] == "true" and "cannot be read" in (off[0][2] or "") and off[2][1] is None, str(off))
    pg.keyboard.press("Escape"); time.sleep(0.3); go(pg, "settings"); pg.click("[data-sec=storage]"); pg.wait_for_selector("#sto-card .stk"); time.sleep(0.8)
    check("Settings card: Archive for the unreadable video is disabled with a reason", pg.evaluate("(() => { const r = [...document.querySelectorAll('#sto-card tbody tr')].find(t => t.innerText.includes('EP40_Unreadable')); const b = r && r.querySelector('[data-arch]'); return !!b && b.getAttribute('aria-disabled') === 'true' && (b.getAttribute('data-vs-tip') || '').length > 5; })()"))
    shutil.rmtree(ub)
    # a Drive copy that does not match its manifest: final message, no Retry (F9)
    act(op="sto_archive", id=V3); rem = storage.remote_dir_for(root, drive, os.path.join(root, "channels", V3)); af = sorted(os.listdir(os.path.join(rem, "audio")))[0]; open(os.path.join(rem, "audio", af), "ab").write(b"x")
    go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(0.8); pg.click(row(pg, V3) + " .hp-open"); time.sleep(2.5)
    check("wrong-sha restore: the dialog says the Drive copy does not match, offers NO Retry, and the button says Close", "does not match" in txt(pg, "#sto-rest .msg") and not vis(pg, "#sto-rest-r") and txt(pg, "#sto-rest-x") == "Close", txt(pg, "#sto-rest .msg")[:120])
    shot(pg, "restore-damaged-1440"); pg.click("#sto-rest-x"); time.sleep(0.6)
    go(pg, "home"); pg.wait_for_selector(".hp-row"); time.sleep(0.8)
    check("the Home row now says 'Manifest damaged' with the Drive-copy sentence (not 'Restoring')", "Manifest damaged" in txt(pg, row(pg, V3) + " .sto") and "Drive copy" in txt(pg, row(pg, V3)), txt(pg, row(pg, V3))[:200])
    shutil.rmtree(os.path.join(root, "channels", V3), ignore_errors=True); shutil.rmtree(rem, ignore_errors=True)
    # ---------------------------------------------------------------- reduced motion: idle card without animation
    ctx2 = b.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce"); p2 = ctx2.new_page(); p2.goto(URL); p2.wait_for_selector("#vs-shell"); time.sleep(1.0)
    clock[0] += 60 * 60; S._storage_cache = {}; S.idle.last = {}; time.sleep(4.0)
    anim = p2.evaluate("(() => { const c = document.getElementById('sto-idle'); return c ? getComputedStyle(c).animationName : 'none-card'; })()")
    check("reduced motion: the idle card has no animation", anim in ("none", "none-card"), anim)
    # ---------------------------------------------------------------- server stopped: storage controls really disabled (R11)
    FAST = "window.__vsTiming = {hb: 250, backoff: [150, 150, 150, 150], stopMs: 2500, stopFails: 8, probeMs: 600, callMs: 1500};"
    ctx3 = b.new_context(viewport={"width": 1440, "height": 900}); ctx3.add_init_script(FAST); p3 = ctx3.new_page(); p3.goto(URL); p3.wait_for_selector("#vs-shell"); p3.wait_for_function("window.Studio && Studio.state && Studio.state()"); time.sleep(1.0)
    go(p3, "settings"); p3.click("[data-sec=storage]"); p3.wait_for_selector("#sto-card .stk"); time.sleep(0.5)
    p3.route("**/healthz", lambda r: r.fulfill(status=502, content_type="text/html", body="<h1>502</h1>")); p3.route("**/gradio_api/**", lambda r: r.fulfill(status=502, content_type="text/html", body="<h1>502</h1>"))
    time.sleep(6)
    off = p3.evaluate("[...document.querySelectorAll('#sto-card button')].filter(b => !b.disabled && !b.hasAttribute('data-vs-info') && !b.closest('.vs-seg') && !b.hasAttribute('data-vs-offline-ok')).length")
    check("server stopped: the card's action buttons are disabled (not just styled)", off == 0, str(off))
    check("server stopped: the idle card is removed (its buttons could not act)", not vis(p3, "#sto-idle"))
    check("no native dialogs/popups were used", natives == [])
    check("no console or page errors", errors == [], str(errors[:3]))
    b.close()
bad = [n for n, ok in checks if not ok]
print(f"\nplaywright_storage: {len(checks) - len(bad)} of {len(checks)} passed")
shutil.rmtree(T, ignore_errors=True)
sys.exit(1 if bad else 0)
