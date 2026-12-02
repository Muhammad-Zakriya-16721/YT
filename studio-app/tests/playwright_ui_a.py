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
from playwright.sync_api import sync_playwright
errors, checks = [], []
def check(name, ok, extra=""):
    checks.append((name, ok)); print(("PASS " if ok else "FAIL ") + name, extra)
def overflow(pg): return pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=["clipboard-read", "clipboard-write"], device_scale_factor=1)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("http://127.0.0.1:7898"); pg.wait_for_selector("text=Voice Studio")
    pg.get_by_role("tab", name="Visuals").click(); pg.wait_for_selector("#vs-rail")
    pg.wait_for_function("document.querySelectorAll('#vs-rail input').length >= 2"); time.sleep(1)
    pg.screenshot(path=os.path.join(OUT, "step1_beats.png"))
    check("1440 no horizontal overflow (step 1)", not overflow(pg))
    # copy plan packet with clipboard allowed
    pg.get_by_role("button", name="Copy plan packet").click(); pg.wait_for_function("document.querySelector('#vs-copy1').innerText.includes('Copied')", timeout=10000)
    clip = pg.evaluate("navigator.clipboard.readText()"); check("packet copied to the clipboard", clip.startswith("=== PLAN PACKET") and clip.rstrip().endswith("=== END PLAN PACKET ==="), pg.locator("#vs-copy1").inner_text())
    # step 2
    pg.locator("#vs-rail label", has_text="Plan").click(); pg.wait_for_selector("#vs-apply")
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
    ctx.close()
    # clipboard denied: the text is selected and the fallback line is shown
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=[]); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.add_init_script("Object.defineProperty(navigator, 'clipboard', {get: () => ({writeText: () => Promise.reject(new Error('denied'))})})")
    pg.goto("http://127.0.0.1:7898"); pg.wait_for_selector("text=Voice Studio"); pg.get_by_role("tab", name="Visuals").click(); pg.wait_for_selector("#vs-rail")
    pg.get_by_role("button", name="Copy plan packet").click(); pg.wait_for_function("document.querySelector('#vs-copy1').innerText.includes('Could not copy')", timeout=10000)
    sel = pg.evaluate("(() => { const t = document.querySelector('#vs-plan-packet textarea'); return t.value.substring(t.selectionStart, t.selectionEnd).length })()")
    check("clipboard denied: fallback line and the text is selected", sel > 100, f"selected {sel} chars")
    pg.screenshot(path=os.path.join(OUT, "step1_copy_fallback.png"))
    ctx.close(); b.close()
print("page errors:", errors)
bad = [n for n, ok in checks if not ok]
assert not errors and not bad, (errors, bad)
print("playwright_ui_a ok; shots in", OUT)
