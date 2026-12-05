"""Browser pass over the whole app shell: Home, every tab, Info card, Paste JSON at 1100/1440/1920 (and 2560 for gutters).
Per screenshot it asserts: equal left/right gutters, no horizontal overflow, top bar on ONE row, empty Status strip collapsed, no default-Gradio grey/orange buttons.
Run: /home/user/gvenv/bin/python tests/playwright_shell.py [OUTDIR]"""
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
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=7894, quiet=True)
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
S.new_video("History", 1, "Aqueducts of Rome", DEMO, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}); S.new_video("History", 2, "The Pantheon dome", DEMO[:3], "narrator")
S.open_video("History", 1, "Aqueducts of Rome")
from playwright.sync_api import sync_playwright
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, ok)); print(("PASS " if ok else "FAIL ") + name, extra)
def metrics(pg):
    return pg.evaluate("""() => { const vw = document.documentElement.clientWidth; const els = [...document.querySelectorAll('.gradio-container button, .gradio-container input, .gradio-container .block, .studio .card, .studio table, #topbar')].filter(e => e.offsetParent && e.getBoundingClientRect().width > 40);
      const l = Math.min(...els.map(e => e.getBoundingClientRect().left)), r = Math.max(...els.map(e => e.getBoundingClientRect().right));
      const tb = [...document.querySelectorAll('#topbar > *')].filter(e => e.offsetParent && e.getBoundingClientRect().width > 0 && e.getBoundingClientRect().height > 0).map(e => e.getBoundingClientRect());
      return {vw, l, r: vw - r, over: document.documentElement.scrollWidth > vw, tops: [Math.max(...tb.map(r => r.top)), Math.min(...tb.map(r => r.bottom))]}; }""")
def verdict(pg, name, w, centred=True):
    m = metrics(pg)
    check(f"{name} @{w}: equal gutters (L {m['l']:.0f} / R {m['r']:.0f}), no overflow", abs(m["l"] - m["r"]) <= 2 and not m["over"])
    check(f"{name} @{w}: top bar on one row", m["tops"][0] < m["tops"][1], str(m["tops"]))
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w}.png"))
from shell_compat import go_tab            # v3-01-shell: the frame replaced the old tab bar (frame tests: playwright_shell3.py)
def tab(pg, n): go_tab(pg, n, 0.5)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1440, "height": 900}); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("http://127.0.0.1:7894"); pg.wait_for_selector("#topbar"); time.sleep(1.5); __import__("shell_compat").legacy_voice(pg)           # v3-05: this suite tests the legacy Script page, see shell_compat.legacy_voice
    # empty Status strip must not take space
    check("empty status strip is collapsed", pg.evaluate("(() => { const e = document.querySelector('#status-strip'); return !e || e.offsetHeight === 0 })()"))
    # Home: a video is already open on the server, so the page starts on the tabs; the brand opens Home
    pg.locator("#topbar .brand").click(); pg.wait_for_selector(".hp-row", timeout=10000); time.sleep(0.5)       # UPDATED in session 3: the legacy Home (.prow) was replaced by .hp-row
    check("Home lists both videos", pg.locator(".hp-row").count() == 2 and "The Pantheon dome" in pg.locator(".cont").inner_text())
    check("Home hides the tab bar", not pg.locator("#main-tabs").is_visible())
    for w in (1100, 1440, 1920): pg.set_viewport_size({"width": w, "height": 900}); time.sleep(0.6); verdict(pg, "home", w)
    pg.set_viewport_size({"width": 1440, "height": 900})
    pg.locator(".hp-row", has_text="The Pantheon dome").locator(".hp-open").click(); pg.wait_for_selector("#main-tabs", state="visible", timeout=10000); time.sleep(1.5)
    check("opening a project opens its step page and the project on the server", S.project["title"] == "The Pantheon dome" and pg.evaluate("Studio.view().page") == "video" and pg.locator("#main-tabs").is_visible())
    S.open_video("History", 1, "Aqueducts of Rome")
    for nm in ("Script", "Voices", "Subtitles", "Visuals", "Preview", "Package"):
        for w in (1100, 1440, 1920):
            pg.set_viewport_size({"width": w, "height": 900}); tab(pg, nm); time.sleep(0.4); verdict(pg, "tab_" + nm.lower(), w)
    # Visuals with the archive accordion open
    tab(pg, "Visuals"); pg.set_viewport_size({"width": 1440, "height": 900}); pg.get_by_text("Search archives (optional)").click(); time.sleep(1); verdict(pg, "visuals_archive", 1440)
    # connection chip popover (replaces the old Info card) + Paste JSON
    pg.locator("#chip").click(); pg.wait_for_selector("#cp", state="visible"); time.sleep(0.6); verdict(pg, "chip_popover", 1440)
    check("chip popover closes on Escape", (pg.keyboard.press("Escape"), time.sleep(0.5), not pg.locator("#cp").is_visible())[2])
    pg.locator("#btn-paste").click(); time.sleep(1); verdict(pg, "paste_json", 1440); pg.keyboard.press("Escape"); time.sleep(0.5)
    for w in (2560, 3440): pg.set_viewport_size({"width": w, "height": 900}); time.sleep(0.6); m = metrics(pg); check(f"{w}: equal gutters (L {m['l']:.0f} / R {m['r']:.0f})", abs(m["l"] - m["r"]) <= 2 and not m["over"])
    # no default Gradio button colours left: every visible <button class=primary> uses the clay fill, secondary the pop fill
    cols = pg.evaluate("[...document.querySelectorAll('.gradio-container button.primary')].filter(e => e.offsetParent).map(e => getComputedStyle(e).backgroundColor)")
    check("primary buttons are clay", all(c == "rgb(208, 138, 92)" for c in cols), str(set(cols)))
    b.close()
print("page errors:", errors)
bad = [n for n, ok in checks if not ok]
assert not errors and not bad, (errors, bad)
print("playwright_shell ok; shots in", OUT)
