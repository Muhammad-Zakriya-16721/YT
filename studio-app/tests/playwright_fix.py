"""Browser checks for the Colab fix pass (BUG-4 code box height, BUG-6 stale banner, BUG-5 progress text). Run with /home/user/gvenv/bin/python tests/playwright_fix.py [OUTDIR]. Needs gradio + playwright."""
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
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=7895, quiet=True)
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
from playwright.sync_api import sync_playwright
import time
def to_tabs(pg):
    """The first screen is Home while no video is open: press "+ New video" to reach the tabs (the same thing a user does)."""
    pg.wait_for_selector("#topbar"); time.sleep(1)
    if not pg.locator("#main-tabs").is_visible():
        pg.locator("[data-new]").first.click(); pg.wait_for_selector("#main-tabs", state="visible")

checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, ok)); print(("PASS " if ok else "FAIL ") + name, extra)
SELECT = sys.argv[2:] or ["bug4", "bug6"]
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1440, "height": 900}); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("http://127.0.0.1:7895"); pg.wait_for_selector("text=Voice Studio"); to_tabs(pg); pg.get_by_role("tab", name="Visuals").click(); pg.get_by_text("Search archives (optional)").click(); pg.wait_for_selector("#vs-rail")
    if "bug6" in SELECT:
        # BUG-6: no video open -> banner says so; after a video exists the banner must clear by itself (timer refresh) without any click
        time.sleep(1.5)
        check("no video: banner says open a video first", "Open or create a video first" in pg.locator("#vs-banner").inner_text(), pg.locator("#vs-banner").inner_text()[:60])
        S.new_video("History", 1, "Shot", DEMO, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
        time.sleep(3)
        check("video exists: stale banner cleared by the timer", "Open or create" not in pg.locator("#vs-banner").inner_text(), repr(pg.locator("#vs-banner").inner_text()[:60]))
        pg.locator("#vs-rail label").nth(1).click(); pg.wait_for_selector("#vs-apply"); pg.locator("#vs-main .cm-content").first.click(); pg.keyboard.insert_text("{nope")
        pg.keyboard.press("Control+Enter"); pg.wait_for_selector("#vs-banner .vs-error", timeout=10000)
        check("an action error shows", "Not valid JSON" in pg.locator("#vs-banner").inner_text())
        pg.locator("#vs-rail label").nth(0).click(); time.sleep(1.2)
        check("changing step clears the banner", pg.locator("#vs-banner").inner_text().strip() == "", repr(pg.locator("#vs-banner").inner_text()[:50]))
        check("video exists: table shows the beats", pg.locator("#vs-main table tbody tr").count() >= 1 or "Roman" in pg.locator("#vs-main").inner_text())
    if "bug4" in SELECT:
        if not S.dir:
            S.new_video("History", 1, "Shot", DEMO, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
            pg.reload(); pg.wait_for_selector("text=Voice Studio"); to_tabs(pg); pg.get_by_role("tab", name="Visuals").click(); pg.get_by_text("Search archives (optional)").click(); pg.wait_for_selector("#vs-rail")
        bs = S.beats()
        pg.locator("#vs-rail label").nth(1).click(); pg.wait_for_selector("#vs-apply"); time.sleep(0.8)
        h0 = pg.evaluate("document.documentElement.scrollHeight"); box0 = pg.locator("#vs-plan-code").bounding_box()["height"] if pg.locator("#vs-plan-code").count() else None
        big = json.dumps({"beats": [{"beat": (i % 200) + 1, "sha": "0" * 8, "show": "card", "card": {"title": f"T{i}", "text": "x"}} for i in range(100)]}, indent=2)
        assert big.count("\n") > 300, big.count("\n")
        pg.locator("#vs-main .cm-content").first.click(); pg.keyboard.insert_text(big); time.sleep(1.2)
        h1 = pg.evaluate("document.documentElement.scrollHeight"); box1 = pg.locator("#vs-plan-code").bounding_box()["height"]
        pg.screenshot(path=os.path.join(OUT, "bug4_after_paste.png"))
        check("page height unchanged after pasting 300+ lines", abs(h1 - h0) <= 2, f"{h0} -> {h1}; box {box0} -> {box1}")
        check("code box scrolls internally", pg.evaluate("(() => { const s = document.querySelector('#vs-plan-code .cm-scroller'); return s && s.scrollHeight > s.clientHeight })()"))
    b.close()
print("page errors:", errors)
bad = [n for n, ok in checks if not ok]
assert not errors and not bad, (errors, bad)
print("playwright_fix ok")
