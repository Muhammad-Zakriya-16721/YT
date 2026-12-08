"""Browser pass for the Visuals tab (Stage A): screenshots at 1440x900 and the clipboard cases. Needs gradio + playwright: /home/user/gvenv/bin/python tests/playwright_ui_a.py OUTDIR
Not part of run_all.py (needs a browser); smoke_app.py is."""
import sys, os, json, tempfile, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import app as A
from studio.jobs import Engine
from studio.align import WordTime
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True)
root = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=7898, quiet=True)
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
S.new_video("History", 1, "Shot", DEMO, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
bs = S.beats()
from studio import finder, net, assets
from PIL import Image, ImageDraw
def cand(b, k, **kw):
    return {"source": "wikimedia", "id": f"File:c{b}_{k}.jpg", "url": f"https://upload.wikimedia.org/c{b}_{k}.jpg", "page_url": f"https://commons.wikimedia.org/wiki/File:c{b}_{k}.jpg", "title": f"Roman aqueduct {b}.{k}",
            "creator": "Ann Example", "date": "1890", "licence": "PD", "credit": "", "thumb": "https://x/t.jpg", "width": 2000 if k != 2 else 600, "height": 1300 if k != 2 else 400, **kw}
def slow_find(todo, sources, get=None, **k):
    time.sleep(1.5); b = todo[0]; return {b["id"]: [cand(b["id"], j) for j in (1, 2, 3)]}, {"wikimedia": net.status_ok(), "aic": net.SourceStatus("HTTPError: HTTP 429 rate limited, retry after 30s", "rate_limited", 30.0)}
def fake_sheet(b, c, path, get=None, **k):
    im = Image.new("RGB", (1200, 700), (30, 28, 25)); d = ImageDraw.Draw(im)
    for i in range(len(c)): d.rectangle((20 + i * 390, 60, 380 + i * 390, 360), fill=(90 + 40 * i, 80, 70)); d.text((30 + i * 390, 70), str(i + 1), fill=(255, 255, 255))
    d.text((20, 20), f"BEAT {b['id']}", fill=(208, 138, 92)); os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path)
finder.find, finder.contact_sheet = slow_find, fake_sheet
assets.SEARCHERS = {"wikimedia": lambda q, n=12, get=None: [], "aic": lambda q, n=12, get=None: []}
from playwright.sync_api import sync_playwright
import time
from shell_compat import to_tabs, go_tab           # v3-01-shell: the frame replaced the old header (see shell_compat.py)

errors, checks = [], []
def check(name, ok, extra=""):
    checks.append((name, ok)); print(("PASS " if ok else "FAIL ") + name, extra)
def overflow(pg): return pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=["clipboard-read", "clipboard-write"], device_scale_factor=1)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("http://127.0.0.1:7898"); pg.wait_for_selector("#vs-shell"); to_tabs(pg)
    go_tab(pg, "Visuals"); pg.get_by_text("Search archives (optional)").click(); pg.wait_for_selector("#vs-rail")
    pg.wait_for_function("document.querySelectorAll('#vs-rail input').length >= 2"); time.sleep(1)
    pg.screenshot(path=os.path.join(OUT, "step1_beats.png"))
    check("1440 no horizontal overflow (step 1)", not overflow(pg))
    # copy plan packet with clipboard allowed
    pg.get_by_role("button", name="Copy plan packet").click(); pg.wait_for_function("document.querySelector('#vs-copy1').innerText.includes('Copied')", timeout=10000)
    clip = pg.evaluate("navigator.clipboard.readText()"); check("packet copied to the clipboard", clip.startswith("=== PLAN PACKET") and clip.rstrip().endswith("=== END PLAN PACKET ==="), pg.locator("#vs-copy1").inner_text())
    # step 2
    pg.locator("#vs-rail label").nth(1).click(); pg.wait_for_selector("#vs-apply")
    bad = json.dumps({"beats": [{"beat": bs[0].id, "sha": bs[0].sha, "show": "card", "card": {"title": "T", "text": "x"}}, {"beat": bs[1].id, "sha": "zz", "show": "weird"}]})
    pg.locator("#vs-main .cm-content").first.click(); pg.keyboard.insert_text(bad)
    pg.keyboard.press("Control+Enter"); pg.wait_for_selector("#vs-banner .vs-error", timeout=10000)
    time.sleep(0.5); pg.screenshot(path=os.path.join(OUT, "step2_plan_errors.png"))
    check("Ctrl+Enter applies; error banner shown", "problem" in pg.locator("#vs-banner").inner_text())
    check("error rows are beat numbers", f"Beat {bs[1].id}" in pg.locator("#vs-main").inner_text())
    check("nothing applied on error", "visual_plan" not in S.sections)
    good = json.dumps({"beats": [{"beat": x.id, "sha": x.sha, "show": "card", "card": {"title": "T", "text": "x"}} for x in bs]})
    pg.locator("#vs-main .cm-content").first.click(); pg.keyboard.press("Control+a"); pg.keyboard.insert_text(good)
    pg.locator("#vs-apply").click(); pg.wait_for_selector("#vs-banner .vs-ok", timeout=10000)
    check("valid plan applied", "visual_plan" in S.sections and len(S.sections["visual_plan"].beats) == len(bs))
    pg.screenshot(path=os.path.join(OUT, "step2_plan_applied.png"))
    pg.get_by_role("button", name="Copy current JSON").click(); pg.wait_for_function("document.querySelector('#vs-copy2').innerText.includes('Copied')", timeout=10000)
    check("current JSON copied", json.loads(pg.evaluate("navigator.clipboard.readText()"))["data"]["beats"][0]["beat"] == bs[0].id)
    check("1440 no horizontal overflow (step 2)", not overflow(pg))
    # step 3: search runs in the background and the 1 s timer shows progress
    S.apply_paste(json.dumps({"beats": [{"beat": x.id, "sha": x.sha, "show": "picture", "queries": [f"aqueduct {x.id}"]} for x in bs]}), "visual_plan")
    pg.locator("#vs-rail label").nth(2).click(); pg.wait_for_selector("#vs-search")
    # v3-01-shell: archive search is ON HOLD, so the UI is built but switched off ("coming later"). This test keeps proving the built code path: it checks the button is disabled WITH a reason,
    # then enables it in the DOM for the rest of the test (the server handler is unchanged).
    check("search button is disabled with the reason 'switched off in this version'", pg.locator("#vs-search").is_disabled() and "switched off" in (pg.locator("#vs-search").get_attribute("data-vs-tip") or ""), str(pg.locator("#vs-search").get_attribute("data-vs-tip")))
    pg.evaluate("document.querySelector('#vs-search').disabled = false"); pg.locator("#vs-search").click(); pg.wait_for_function("document.querySelector('#vs-progress').innerText.includes('Searching')", timeout=10000)
    time.sleep(1.5); pg.screenshot(path=os.path.join(OUT, "step3_search_running.png"))
    check("progress shown while running", "Searching beat" in pg.locator("#vs-progress").inner_text(), pg.locator("#vs-progress").inner_text())
    pg.reload(); pg.wait_for_selector("#vs-shell"); to_tabs(pg); go_tab(pg, "Visuals"); pg.get_by_text("Search archives (optional)").click(); pg.wait_for_selector("#vs-rail")
    for _ in range(20):          # v3-01-shell: the first refresh now comes from the shell poll (about 2 s) instead of a 1 s timer
        if "searching" in pg.locator("#vs-rail").inner_text(): break
        time.sleep(0.3)
    check("reload keeps the running job visible", S.search_state()["state"] == "running" and "Search" in pg.locator("#vs-rail").inner_text() and "searching" in pg.locator("#vs-rail").inner_text(), f"{S.search_state()['state']} | {pg.locator('#vs-rail').inner_text()[:160]!r}")
    pg.wait_for_function("window.__x = 1; true"); end = time.time() + 30
    while S.search_state()["state"] == "running" and time.time() < end: time.sleep(0.3)
    pg.locator("#vs-rail label").nth(2).click(); time.sleep(2); pg.screenshot(path=os.path.join(OUT, "step3_search_done.png"))
    check("search done, rate limit explained", S.search_state()["state"] == "done" and "rate-limiting" in pg.locator("#vs-main").inner_text())
    check("1440 no horizontal overflow (step 3)", not overflow(pg))
    # step 4: viewer, choose, picks table
    pg.locator("#vs-rail label").nth(3).click(); pg.wait_for_selector("#vs-main img", timeout=15000); time.sleep(1)
    pg.screenshot(path=os.path.join(OUT, "step4_picks.png"))
    check("sheet and results shown", pg.locator("#vs-main img").count() >= 1 and "Roman aqueduct 1.1" in pg.locator("#vs-main").inner_text())
    pg.get_by_role("button", name="Use this result").click(); pg.wait_for_selector("#vs-banner .vs-ok", timeout=10000)
    check("pick stored", S.sections["visual_plan"].beats[0].picks == [f"{bs[0].id}.1"])
    pg.get_by_role("button", name="Next beat needing a pick").click(); time.sleep(1.5)
    check("next beat needing a pick selected", pg.locator("#vs-main input[type=number]").first.input_value() == str(bs[1].id))
    pg.screenshot(path=os.path.join(OUT, "step4_picks_next.png"))
    check("1440 no horizontal overflow (step 4)", not overflow(pg))
    # step 5: compile with a gap (draft), then strict
    S.set_picks(bs[1].id, []) if S.sections["visual_plan"].beats[1].picks else None
    for x in bs[2:]: S.set_picks(x.id, [f"{x.id}.1"])
    pg.locator("#vs-rail label").nth(4).click(); pg.wait_for_selector("#vs-compile"); time.sleep(1)
    pg.locator("#vs-compile").click(); pg.wait_for_selector("#vs-banner .vs-error", timeout=10000); time.sleep(0.5)
    check("strict compile blocked with a message", "Not compiled" in pg.locator("#vs-banner").inner_text())
    pg.screenshot(path=os.path.join(OUT, "step5_compile_blocked.png"))
    pg.get_by_label("Draft: allow gaps").last.check(); pg.keyboard.press("Escape"); pg.locator("#vs-compile").click(); pg.wait_for_selector("#vs-banner .vs-warn", timeout=10000); time.sleep(0.5)
    check("draft compile stamped DRAFT", "DRAFT" in pg.locator("#vs-banner").inner_text() and "scene_plan" in S.sections)
    pg.get_by_role("button", name="Show timeline").click(); time.sleep(1); pg.screenshot(path=os.path.join(OUT, "step5_compile_draft.png"))
    S.set_picks(bs[1].id, [f"{bs[1].id}.1"]); pg.get_by_label("Draft: allow gaps").last.uncheck()
    pg.keyboard.press("Control+Enter"); pg.wait_for_selector("#vs-banner .vs-ok", timeout=10000)
    check("Ctrl+Enter compiles", "Compiled" in pg.locator("#vs-banner").inner_text())
    pg.get_by_role("button", name="Restore previous scene plan").click(); pg.wait_for_function("document.querySelector('#vs-banner').innerText.includes('back')", timeout=10000)
    check("restore previous scene plan", "back" in pg.locator("#vs-banner").inner_text())
    check("1440 no horizontal overflow (step 5)", not overflow(pg))
    # info card closes with Esc
    pg.locator("#vs-info").click(); pg.wait_for_selector("#vs-info-card", state="visible"); pg.screenshot(path=os.path.join(OUT, "info_card.png"))
    check("info card has the video facts", "Wikimedia contact" in pg.locator("#vs-info-card").inner_text())
    pg.keyboard.press("Escape"); time.sleep(0.5); check("Esc closes the info card", not pg.locator("#vs-info-card").is_visible())
    # checklist card (now in the Visuals tab, under the media cards)
    go_tab(pg, "Visuals"); pg.locator("#vs-check-btn").click(); pg.wait_for_selector("#vs-check-card", state="visible"); time.sleep(0.5)
    pg.evaluate("window.scrollTo(0,0)"); pg.screenshot(path=os.path.join(OUT, "checklist.png"))
    check("checklist shows 9 ticks", pg.locator("#vs-check-card tbody tr").count() == 9, str(pg.locator("#vs-check-card tbody tr").count()))
    pg.keyboard.press("Escape"); time.sleep(0.3); check("Esc closes the checklist", not pg.locator("#vs-check-card").is_visible())
    # phone width: only 'no horizontal overflow' is promised
    go_tab(pg, "Visuals"); pg.set_viewport_size({"width": 390, "height": 800}); time.sleep(0.5)
    for i, name in enumerate(("beats", "plan", "search", "picks", "compile")):
        pg.locator("#vs-rail label").nth(i).click(); time.sleep(0.8)
        check(f"390px no horizontal overflow ({name})", not overflow(pg), str(pg.evaluate("document.documentElement.scrollWidth")))
    pg.screenshot(path=os.path.join(OUT, "step5_390.png"))
    ctx.close()
    # clipboard denied: the text is selected and the fallback line is shown
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=[]); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.add_init_script("Object.defineProperty(navigator, 'clipboard', {get: () => ({writeText: () => Promise.reject(new Error('denied'))})})")
    pg.goto("http://127.0.0.1:7898"); pg.wait_for_selector("#vs-shell"); to_tabs(pg); go_tab(pg, "Visuals"); pg.get_by_text("Search archives (optional)").click(); pg.wait_for_selector("#vs-rail")
    pg.get_by_role("button", name="Copy plan packet").click(); pg.wait_for_function("document.querySelector('#vs-copy1').innerText.includes('Could not copy')", timeout=10000)
    sel = pg.evaluate("(() => { const t = document.querySelector('#vs-plan-packet textarea'); return t.value.substring(t.selectionStart, t.selectionEnd).length })()")
    check("clipboard denied: fallback line and the text is selected", sel > 100, f"selected {sel} chars")
    pg.screenshot(path=os.path.join(OUT, "step1_copy_fallback.png"))
    ctx.close(); b.close()
print("page errors:", errors)
bad = [n for n, ok in checks if not ok]
assert not errors and not bad, (errors, bad)
print("playwright_ui_a ok; shots in", OUT)
