"""Browser pass for the main Visuals screen (beat cards): upload -> Adjust -> prompts -> title card -> compile, screenshots at 1100 and 1440 px.
Run with /home/user/gvenv/bin/python tests/playwright_media.py [OUTDIR]. Needs gradio + playwright + ffmpeg."""
import sys, os, json, tempfile, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import app as A
from studio.jobs import Engine
from studio.align import WordTime
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True)
root = tempfile.mkdtemp(); src = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=7893, quiet=True)
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
S.new_video("History", 1, "Media", DEMO, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
I = [b.id for b in S.beats()]
from playwright.sync_api import sync_playwright
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, ok)); print(("PASS " if ok else "FAIL ") + name, extra)
def overflow(pg): return pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
def pick(pg, scope, label, option):
    """Choose `option` in the Gradio dropdown / radio whose label is `label` inside `scope` (a locator)."""
    box = scope.get_by_label(label, exact=False).first; box.click(); pg.get_by_role("option", name=option).first.click()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("http://127.0.0.1:7893"); pg.wait_for_selector("text=Voice Studio"); pg.get_by_role("tab", name="Visuals").click()
    pg.wait_for_selector("#mc-card-1", timeout=20000); time.sleep(1)
    check("a card per beat", pg.locator("[id^=mc-card-]").count() == len(I), str(pg.locator("[id^=mc-card-]").count()))
    pg.wait_for_function(f"document.querySelector('#mc-strip').innerText.includes('0 of {len(I)} beats have your media')", timeout=15000)
    check("top strip", f"0 of {len(I)} beats have your media" in pg.locator("#mc-strip").inner_text(), pg.locator("#mc-strip").inner_text())
    pg.screenshot(path=os.path.join(OUT, "cards_empty_1440.png"))
    check("1440 no overflow (empty)", not overflow(pg))
    # drop a picture on beat 1
    card = pg.locator("#mc-card-1")
    pg.locator("#mc-drop-1 input[type=file]").set_input_files(F.png(src, "a.png", "1920x1080"))
    pg.wait_for_function("document.querySelector('#mc-banner').innerText.includes('image added')", timeout=30000); time.sleep(1)
    check("upload stored", len(S.media().items()) == 1 and S.sections["visual_plan"].beats[0].show == "media")
    check("chip says blocked until origin is chosen", "blocked" in card.inner_text() and "where it comes from" in card.inner_text())
    check("preview image shown", card.locator("img").count() >= 1)
    check("strip updated", "1 of" in pg.locator("#mc-strip").inner_text(), pg.locator("#mc-strip").inner_text())
    # Adjust: origin + AI class, save
    card.get_by_text("Adjust", exact=True).click(); time.sleep(0.5)
    pick(pg, card, "Where it comes from", "My own"); pick(pg, card, "Is it AI-made?", "Not AI")
    card.get_by_role("button", name="Save settings").click(); pg.wait_for_function("document.querySelector('#mc-banner').innerText.includes('Saved')", timeout=15000); time.sleep(0.5)
    check("origin / AI class saved -> not blocked", "blocked" not in card.locator(".mc-head").first.inner_text() and S.media().items()[0]["origin"] == "own", card.locator(".mc-head").first.inner_text()[:80])
    check("Adjust stays open after saving", card.get_by_role("button", name="Save settings").is_visible())
    # prompt copy
    card.get_by_role("button", name="Copy prompt").click(); pg.wait_for_function("document.querySelector('#mc-card-1').innerText.includes('Copied')", timeout=10000)
    clip = pg.evaluate("navigator.clipboard.readText()"); check("prompt copied", "No text in the image" in clip and DEMO[0].split(".")[0] in clip, clip[:60])
    # a video on beat 2
    pg.locator("#mc-drop-2 input[type=file]").set_input_files(F.mp4(src, "c.mp4", s="640x360", t=2))
    pg.wait_for_function("document.querySelector('#mc-banner').innerText.includes('video added')", timeout=60000); time.sleep(1)
    check("video preview shown", pg.locator("#mc-card-2 video").count() >= 1 and (pg.locator("#mc-card-2 video").first.get_attribute("src") or "").endswith(".mp4"))
    # title card on beat 3
    c3 = pg.locator("#mc-card-3"); c3.get_by_text("Use a diagram or title card instead").click(); time.sleep(0.4)
    c3.get_by_label("Card title").fill("Pont du Gard"); c3.get_by_role("button", name="Use this title card").click()
    pg.wait_for_function("document.querySelector('#mc-banner').innerText.includes('title card set')", timeout=15000); time.sleep(1)
    check("title card shows a rendered preview", c3.locator("img").count() >= 1 and S.sections["visual_plan"].beats[2].show == "card")
    pg.screenshot(path=os.path.join(OUT, "cards_filled_1440.png"))
    # tool + look change prompts everywhere
    pg.locator("#mc-look textarea").fill("painterly film still"); pg.locator("#mc-look textarea").blur(); time.sleep(2)
    check("Look is in every prompt", "painterly film still" in pg.locator("#mc-prompt-4 textarea").input_value() and S.media_prefs()["look"] == "painterly film still")
    # draft compile from the main screen
    pg.get_by_label("Draft: allow gaps").first.check(); time.sleep(0.5); pg.keyboard.press("Control+Enter")
    try: pg.wait_for_function("document.body.innerText.includes('DRAFT')", timeout=20000)
    except Exception: print("DEBUG problems:", [(p.level, p.beat, p.text) for p in S.compile_visuals(allow_gaps=True)["problems"]][:4], "| banner:", pg.evaluate("[...document.querySelectorAll('.vs-banner')].map(e => e.innerText).join(' | ')")[:400], "| plan:", "scene_plan" in S.sections); raise
    check("draft compile from the main screen", "scene_plan" in S.sections and any(sc.media for sc in S.get("scene_plan").scenes))
    check("1440 no overflow (filled)", not overflow(pg))
    # 1100 px (the Colab iframe is about this wide)
    pg.set_viewport_size({"width": 1100, "height": 900}); time.sleep(1); pg.evaluate("window.scrollTo(0,0)")
    check("1100 no overflow", not overflow(pg)); pg.screenshot(path=os.path.join(OUT, "cards_filled_1100.png"))
    pg.locator("#mc-card-1").scroll_into_view_if_needed(); pg.locator("#mc-card-1").screenshot(path=os.path.join(OUT, "card_1100.png"))
    # reload keeps everything (state is server-side)
    pg.reload(); pg.wait_for_selector("text=Voice Studio"); pg.get_by_role("tab", name="Visuals").click(); pg.wait_for_selector("#mc-card-1", timeout=20000); time.sleep(1)
    pg.wait_for_function("document.querySelector('#mc-strip').innerText.includes('of 6 beats have your media')", timeout=15000)
    check("reload shows the same cards", "2 of 6 beats have your media" in pg.locator("#mc-strip").inner_text() and pg.locator("#mc-card-2 video").count() >= 1)
    ctx.close(); b.close()
print("page errors:", errors)
bad = [n for n, ok in checks if not ok]
assert not errors and not bad, (errors, bad)
print("playwright_media ok; shots in", OUT)
