"""Render step (v3-16, minimal scope) in the real app (Gradio + Chromium, fake voice engine, REAL ffmpeg): the page opens, one primary button, a draft renders end to end (progress, result panel, file on disk),
the unlock (Render done + Package open + footer Next), a failing render shows the error and Retry, cancel keeps no video, a blocker disables the primary with its reason, a rendered older video is never locked out.
Run: <venv>/bin/python tests/playwright_render.py [OUTDIR]   (fixed port 7960; suites run ONE AFTER ANOTHER)"""
import sys, os, tempfile, time, glob
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review_fixture as F
from studio import app as A, spec, looks as L, render as RM, steps as T
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("RN_PORT", 7960))
OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True)
root = tempfile.mkdtemp()
S, demo = A.launch(root, F.make_engine, prevent_thread_lock=True, server_port=PORT, quiet=True)
F.prep(S, root); F.give_media(S)
S.set_section("subtitle_style", spec.validate("subtitle_style", {}))
L.choose(S, lid=L.save_saved(S.shared, {**L.blank_look(), "name": "Archive photo"}))
VID = S.dir
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra if not ok or extra else "")
def waitf(pg, js, t=15000):
    try: pg.wait_for_function(js, timeout=t); return True
    except Exception: return False
def shot(pg, name): pg.screenshot(path=os.path.join(OUT, f"{name}_1440.png"))
def step(pg, k): return pg.evaluate(f"Studio.state().steps.steps.find(s => s.key === '{k}')")
def rn_state(pg): return pg.evaluate("Studio.state().render.state")
def parts(): return glob.glob(os.path.join(VID, "*.part.mp4"))
def goto(pg):
    pg.evaluate("Studio.go('video','render',{force:true})"); pg.wait_for_selector("#rn-body:not([hidden])", timeout=15000)
    waitf(pg, "Studio.renderStep && Studio.renderStep._state() && Studio.renderStep._state().open")

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "net::ERR" not in m.text and "Failed to load resource" not in m.text else None)
    pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.6)

    # ---- 1. the gate: nothing rendered, Review not done -> Render is locked (its reason is said), Package locked
    check("gate: Render is locked until Review is done, with the reason", step(pg, "render")["state"] == "locked" and "Review" in step(pg, "render")["reason"], step(pg, "render"))
    check("gate: Render is a built step now (no step reads 'not built')", not any(s["state"] == "notbuilt" for s in pg.evaluate("Studio.state().steps.steps")))
    goto(pg)
    check("page: title 'Render', Step 7 of 8, Draft selected, both quality cards + format shown", pg.locator("#rn h1").inner_text().startswith("Render") and "step 7 of 8" in pg.locator("#rn .vs-cap").first.inner_text().lower()
          and pg.locator(".rn-card[aria-checked=true]").get_attribute("data-k") == "draft" and pg.locator(".rn-card").count() == 2 and pg.locator(".rn-fb").count() == 2, (pg.locator("#rn h1").inner_text(), pg.locator("#rn .vs-cap").first.inner_text()))
    check("page: the old 'not available yet' text is gone", "not available yet" not in pg.locator("#vs-layer").inner_text().lower())
    check("page: ready line, exactly ONE primary button, Render draft", "Ready to render" in pg.locator("#rn-chk").inner_text() and pg.locator("#rn .vs-btn--primary").count() == 1 and "Render draft" in pg.locator("#rn-go").inner_text())
    check("page: no result yet says so plainly", "No rendered video yet" in pg.locator("#rn-res").inner_text())
    shot(pg, "01_ready")
    pg.locator('.rn-card[data-k=final]').click()
    check("Final card selects; the primary says Render final", pg.locator("#rn-go").inner_text().startswith("Render final") or "Render final" in pg.locator("#rn-go").inner_text())
    pg.locator('.rn-card[data-k=draft]').click()

    # ---- 2. a blocker disables the primary and names the reason
    ep = os.path.join(VID, "episode.wav"); os.rename(ep, ep + ".bak")
    waitf(pg, "document.querySelector('#rn-chk .rn-list')", 12000)
    check("blocker: no combined audio -> list says so, primary disabled with a reason", "audio" in pg.locator("#rn-chk").inner_text().lower() and pg.locator("#rn-go").is_disabled() and pg.locator("#rn-go").get_attribute("data-vs-tip"), pg.locator("#rn-chk").inner_text())
    shot(pg, "02_blocked"); os.rename(ep + ".bak", ep)
    waitf(pg, "!document.querySelector('#rn-chk .rn-list') || !document.querySelector('#rn-go').disabled", 12000)

    # ---- 3. failure: the render raises -> failed card names the error, Retry, nothing half written, the failure is not a video
    real = RM.render
    def boom(*a, **k): raise RuntimeError("ffmpeg exploded on purpose")
    RM.render = boom
    pg.locator("#rn-go").click()
    ok = waitf(pg, "Studio.state().render.state === 'failed'", 20000)
    waitf(pg, "document.querySelector('#rn-run[data-k=failed]')", 8000)
    check("failure: failed card shows the real error and the kept-work note", ok and "ffmpeg exploded on purpose" in pg.locator("#rn-run").inner_text() and "kept" in pg.locator("#rn-run").inner_text())
    check("failure: the primary becomes 'Retry draft'; no video file, no .part file", "Retry draft" in pg.locator("#rn-go").inner_text() and not os.path.exists(os.path.join(VID, "draft.mp4")) and not parts())
    check("failure: Package stays locked, Render not done", not step(pg, "package")["unlocked"] and not step(pg, "render")["done"])
    shot(pg, "03_failed")

    # ---- 4. cancel: a slow fake renderer, Cancel asks first, Keep rendering keeps going, Stop ends it, no video
    def slow(segs, audio, ass, out, rs, paths, on_progress=None, cancel=None, **k):
        for i in range(400):
            if cancel and cancel(): raise RuntimeError("render cancelled")
            on_progress(i / 400); time.sleep(0.05)
        open(out, "wb").write(b"x")
    RM.render = slow
    pg.locator("#rn-go").click()
    waitf(pg, "Studio.state().render.state === 'running' && Studio.state().render.progress > 0.02", 15000)
    waitf(pg, "document.querySelector('#rn-fill')", 8000)
    check("running: progress card with % and elapsed time, the bar follows the server fraction", "running" in pg.locator("#rn-run").inner_text() and "Elapsed" in pg.locator("#rn-sub").inner_text() and pg.locator("#rn-pct").inner_text().endswith("%"), (pg.locator("#rn-run").inner_text(), pg.locator("#rn-sub").inner_text()))
    check("running: quality and format are frozen; the only action is Cancel render (no primary)", pg.locator(".rn-card").first.is_disabled() and pg.locator("#rn-cancel").count() == 1 and pg.locator("#rn .vs-btn--primary").count() == 0)
    p1 = pg.evaluate("Studio.state().render.progress"); p2 = p1 if waitf(pg, f"Studio.state().render.progress > {p1}", 6000) is False else pg.evaluate("Studio.state().render.progress")
    check("running: the fraction really advances", p2 > p1, (p1, p2))
    shot(pg, "04_running")
    pg.locator("#rn-cancel").click()
    check("cancel asks first (keeps finished pictures)", pg.locator("#rn-keep").count() == 1 and "Stop this render" in pg.locator("#rn-act").inner_text())
    pg.keyboard.press("Escape"); time.sleep(0.2)
    check("Esc closes the confirm and the render goes on", pg.locator("#rn-keep").count() == 0 and rn_state(pg) == "running")
    pg.locator("#rn-cancel").click(); pg.locator("#rn-stop").click()
    check("Stop ends the render as cancelled; no video, no .part file", waitf(pg, "Studio.state().render.state === 'cancelled'", 15000) and not os.path.exists(os.path.join(VID, "draft.mp4")) and not parts())
    waitf(pg, "document.querySelector('#rn-run[data-k=cancelled]')", 8000)
    check("cancelled card says nothing half-written is kept", "cancelled" in pg.locator("#rn-run").inner_text() and "Nothing half-written" in pg.locator("#rn-run").inner_text())
    shot(pg, "05_cancelled")

    # ---- 5. the real thing: a draft end to end with ffmpeg
    RM.render = real
    waitf(pg, "!document.querySelector('#rn-go').disabled", 8000)
    pg.locator("#rn-go").click()
    check("start: running at once", waitf(pg, "Studio.state().render.state === 'running'", 15000))
    pg.keyboard.press("Tab")
    ok = waitf(pg, "Studio.state().render.state === 'done'", 180000)
    check("draft: the render finishes", ok, pg.evaluate("Studio.state().render"))
    waitf(pg, "document.querySelector('#rn-video')", 15000)
    d = os.path.join(VID, "draft.mp4")
    check("draft: draft.mp4 exists on disk, no .part file left", os.path.exists(d) and os.path.getsize(d) > 1000 and not parts())
    check("result: the video element points at draft.mp4 and a Download link has the file name", "draft.mp4" in pg.locator("#rn-video").get_attribute("src") and pg.locator("#rn-dl").get_attribute("download") == "draft.mp4")
    facts = pg.locator(".rn-facts").inner_text()
    check("result: version, length and size are the measured file's", "Draft, 16:9" in facts and ":" in facts and "MB" in facts, facts)
    waitf(pg, "document.querySelector('#rn-video').readyState >= 1", 15000)
    check("result: the browser can load the video (metadata)", pg.evaluate("document.querySelector('#rn-video').duration > 5"), pg.evaluate("document.querySelector('#rn-video').error && document.querySelector('#rn-video').error.message"))
    shot(pg, "06_done")

    # ---- 6. the unlock: a rendered file makes Render done and opens Package, the footer Next leads there
    waitf(pg, "Studio.state().steps.steps.find(s => s.key === 'package').unlocked", 10000)
    check("unlock: Render is done and Package is open (even though Review is not done)", step(pg, "render")["done"] and step(pg, "package")["unlocked"] and step(pg, "package")["state"] == "todo", (step(pg, "render"), step(pg, "package")["state"]))
    waitf(pg, "!document.querySelector('#ft-next').disabled", 8000)
    check("unlock: the footer button on Render is 'Next: Package' and enabled", "Next: Package" in pg.locator("#ft-next").inner_text() and not pg.locator("#ft-next").is_disabled(), pg.locator("#ft-next").inner_text())
    check("unlock: Render's step footer says a video exists", "rendered video exists" in step(pg, "render")["footer"]["text"])
    pg.locator("#ft-next").click(); waitf(pg, "Studio.view().step === 'package'", 8000)
    check("unlock: pressing Next opens Package (not a locked preview)", pg.evaluate("Studio.view().step") == "package" and not pg.evaluate("!!Studio.view().preview"), pg.evaluate("JSON.stringify(Studio.view())"))
    goto(pg)

    # ---- 7. a final, then reload keeps the result; format change is saved and listed
    pg.locator('.rn-card[data-k=final]').click(); pg.locator('.rn-fb[data-v="9:16"]').click()
    waitf(pg, "Studio.renderStep._state().aspect === '9:16'", 8000)
    check("format: 9:16 is saved in the render section", S.get("render").aspect == "9:16" and pg.locator('.rn-fb[aria-checked=true]').get_attribute("data-v") == "9:16")
    pg.locator('.rn-fb[data-v="16:9"]').click(); waitf(pg, "Studio.renderStep._state().aspect === '16:9'", 8000)
    pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.5); goto(pg)
    check("reload: the finished draft is still shown (files on disk are the truth)", pg.locator("#rn-video").count() == 1 and "draft.mp4" in pg.locator("#rn-video").get_attribute("src"))
    check("reload: still exactly one primary", pg.locator("#rn .vs-btn--primary").count() == 1)

    # ---- 8. an already rendered older video is never locked out: Review/Subtitles undone, draft exists -> Render and Package open
    os.unlink(os.path.join(VID, "sections.json")) if False else None
    facts = T.facts_open(S)
    check("never locked out: a rendered video keeps Render and Package unlocked whatever the earlier steps say", T.derive({**facts, "review_n": 0, "review_approved": 0, "style_applied": False, "rendered": True})["steps"][6]["unlocked"] and T.derive({**facts, "style_applied": False, "rendered": True})["steps"][7]["unlocked"])
    ctx.close(); b.close()
    S.close_video() if hasattr(S, "close_video") else None
    demo.close()

bad = [n for n, ok in checks if not ok]
print(f"\n{len(checks) - len(bad)}/{len(checks)} checks passed; page errors: {len(errors)}")
for e in errors[:8]: print("ERR", e[:300])
sys.exit(1 if bad or errors else 0)
