"""Browser pass for the final-look beat cards (Visuals tab): upload (chooser and real drag-drop events) -> Adjust -> prompts -> title card -> compile, screenshots at 1100 and 1440 px.
Run with /home/user/gvenv/bin/python tests/playwright_media.py [OUTDIR]. Needs gradio + playwright + ffmpeg."""
import sys, os, json, base64, tempfile, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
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
def fills(pg, vw):
    """Rightmost content edge (cards, header buttons, tabs, inputs) must reach vw-48; reports the number."""
    r = pg.evaluate("Math.max(...[...document.querySelectorAll('.studio .card, .studio .tools, .gradio-container button, .gradio-container input, .gradio-container .tab-wrapper, .gradio-container [role=tablist]')].filter(e => e.offsetParent).map(e => e.getBoundingClientRect().right))")
    return r, r >= vw - 48 or vw > 1800
def gutters(pg):
    """left gap of the leftmost content edge vs right gap of the rightmost, over visible Gradio blocks and our cards."""
    return pg.evaluate("""() => { const els = [...document.querySelectorAll('.gradio-container button, .gradio-container input, .gradio-container .block, #topbar')].filter(e => e.offsetParent && e.getBoundingClientRect().width > 40);
      const l = Math.min(...els.map(e => e.getBoundingClientRect().left)), r = Math.max(...els.map(e => e.getBoundingClientRect().right)); const vw = document.documentElement.clientWidth; return [l, vw - r, vw]; }""")
def overflow(pg): return pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
def msg_has(pg, text, t=40000): pg.wait_for_function("t => document.querySelector('#mc-msg') && document.querySelector('#mc-msg').innerText.includes(t)", arg=text, timeout=t)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=["clipboard-read", "clipboard-write"])
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("http://127.0.0.1:7893"); pg.wait_for_selector("text=Voice Studio"); to_tabs(pg); pg.get_by_role("tab", name="Visuals").click()
    pg.wait_for_selector("#mc-root .studio"); time.sleep(1)
    check("no video open: a plain message", "Open or create a video first" in pg.locator("#mc-cards").inner_text())
    S.new_video("History", 1, "Media", DEMO, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}); I = [x.id for x in S.beats()]
    pg.wait_for_selector(".card[data-beat='1']", timeout=15000)                                  # the page follows the server: no reload needed
    check("a card per beat", pg.locator("#mc-cards .card").count() == len(I), str(pg.locator("#mc-cards .card").count()))
    check("strip + progress", f"0 of {len(I)} beats have your media" in pg.locator("#mc-strip").inner_text() and pg.locator("#mc-prog").get_attribute("aria-valuemax") == str(len(I)))
    check("empty cards: dashed drop zone + chip with icon and word", pg.locator(".card[data-beat='1'] .drop").inner_text().startswith("↑ Drop or choose") and "needs media" in pg.locator(".card[data-beat='1'] .chip").first.inner_text())
    pg.screenshot(path=os.path.join(OUT, "cards_empty_1440.png")); check("1440 no overflow (empty)", not overflow(pg)); check("1440 fills width", fills(pg, 1440)[1], str(fills(pg, 1440)[0]))
    # upload by the file chooser
    c1 = pg.locator(".card[data-beat='1']")
    c1.locator("input[type=file]").set_input_files(F.png(src, "a.png", "1920x1080")); msg_has(pg, "image added"); time.sleep(0.8)
    check("upload stored + card updated in place", len(S.media().items()) == 1 and S.sections["visual_plan"].beats[0].show == "media" and "blocked" in c1.locator("h2").inner_text() and c1.locator(".hatch img").count() == 1)
    check("strip counts it", "1 of" in pg.locator("#mc-strip").inner_text(), pg.locator("#mc-strip").inner_text())
    # Adjust: origin + AI class, save; the details stay open
    c1.locator("summary", has_text="Adjust").click(); c1.locator("select[data-f=origin]").select_option("own"); c1.locator("select[data-f=ai_class]").select_option("none")
    c1.get_by_role("button", name="Save settings").click(); time.sleep(2.5)
    check("origin / AI class saved -> ready, Adjust still open", "ready" in c1.locator("h2").inner_text() and c1.locator("details[data-k=adjust]").get_attribute("open") is not None and S.media().items()[0]["origin"] == "own")
    # prompt copy
    c1.get_by_role("button", name="Copy prompt").click(); msg_has(pg, "Copied the prompt", 10000)
    clip = pg.evaluate("navigator.clipboard.readText()"); check("prompt copied", "No text in the image" in clip and DEMO[0].split(".")[0] in clip, clip[:50])
    # a real drag-drop (DataTransfer events) of a small video on beat 2
    vpath = F.mp4(src, "c.mp4", s="640x360", t=2); b64 = base64.b64encode(open(vpath, "rb").read()).decode()
    pg.evaluate("""([sel, b64, name]) => { const z = document.querySelector(sel); const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0)); const dt = new DataTransfer(); dt.items.add(new File([bin], name, {type: 'video/mp4'}));
        z.dispatchEvent(new DragEvent('dragover', {dataTransfer: dt, bubbles: true, cancelable: true})); z.dispatchEvent(new DragEvent('drop', {dataTransfer: dt, bubbles: true, cancelable: true})); }""", [".card[data-beat='2'] .drop", b64, "c.mp4"])
    msg_has(pg, "video added", 60000); time.sleep(1)
    check("drag-drop upload + video preview", pg.locator(".card[data-beat='2'] video").count() == 1 and (pg.locator(".card[data-beat='2'] video").get_attribute("src") or "").endswith(".mp4") and S.sections["visual_plan"].beats[1].show == "media")
    pg.locator(".card[data-beat='2'] .hatch video").scroll_into_view_if_needed()
    check("clip beat has the In field", pg.locator(".card[data-beat='2'] input[data-f=in_s]").count() == 1)
    pg.locator(".card[data-beat='2'] input[data-f=in_s]").fill("0.5"); pg.locator(".card[data-beat='2'] input[data-f=in_s]").press("Tab"); time.sleep(1.2)
    check("In-point saves at once", S.sections["visual_plan"].beats[1].media_in_s == 0.5)
    # title card on beat 3
    c3 = pg.locator(".card[data-beat='3']"); c3.locator("summary", has_text="title card or a diagram").click(); c3.locator("input[data-f=c_title]").fill("Pont du Gard"); c3.get_by_role("button", name="Use this title card").click()
    msg_has(pg, "title card set", 15000); time.sleep(1)
    check("title card shows a rendered preview", c3.locator(".hatch img").count() == 1 and S.sections["visual_plan"].beats[2].show == "card")
    pg.evaluate("window.scrollTo(0,0)"); pg.screenshot(path=os.path.join(OUT, "cards_filled_1440.png"))
    # look + tool change every prompt
    pg.locator("#mc-look").fill("painterly film still"); pg.locator("#mc-look").press("Tab"); time.sleep(1.5)
    check("Look is in every prompt", "painterly film still" in pg.locator(".card[data-beat='4'] .promptbox").inner_text() and S.media_prefs()["look"] == "painterly film still")
    pg.locator("#mc-tool button", has_text="ChatGPT").click(); time.sleep(1.5)
    check("tool switch changes the prompts", "Constraints:" in pg.locator(".card[data-beat='4'] .promptbox").inner_text() and S.media_prefs()["tool"] == "chatgpt")
    # only empty
    pg.locator("#mc-empty").evaluate("e => e.click()"); time.sleep(0.5)
    check("'Only empty' hides filled beats", pg.locator("#mc-cards .card").count() == len(I) - 3, str(pg.locator("#mc-cards .card").count())); pg.locator("#mc-empty").evaluate("e => e.click()")
    # compile (Ctrl+Enter) with gaps
    pg.locator("#mc-gaps").evaluate("e => e.click()"); pg.keyboard.press("Control+Enter"); msg_has(pg, "DRAFT", 30000)
    check("draft compile from the cards screen", "scene_plan" in S.sections and any(sc.media for sc in S.get("scene_plan").scenes) and pg.locator("#mc-compile table").count() == 1)
    check("1440 no overflow (filled)", not overflow(pg))
    # 1100 px (the Colab iframe is about this wide)
    pg.set_viewport_size({"width": 1100, "height": 900}); time.sleep(1); pg.evaluate("window.scrollTo(0,0)")
    check("1100 no overflow", not overflow(pg)); check("1100 fills width", fills(pg, 1100)[1], str(fills(pg, 1100)[0])); pg.screenshot(path=os.path.join(OUT, "cards_filled_1100.png"))
    time.sleep(2); pg.locator(".card[data-beat=\"1\"]").screenshot(path=os.path.join(OUT, "card_1100.png"), timeout=60000)
    pg.locator(".card[data-beat='2']").screenshot(path=os.path.join(OUT, "card_clip_1100.png"))
    pg.set_viewport_size({"width": 1920, "height": 1000}); time.sleep(1); pg.evaluate("window.scrollTo(0,0)")
    check("1920 no overflow", not overflow(pg)); pg.screenshot(path=os.path.join(OUT, "cards_filled_1920.png"))
    pg.get_by_role("tab", name="Script").click(); time.sleep(0.5); pg.screenshot(path=os.path.join(OUT, "tab_script_1920.png")); pg.get_by_role("tab", name="Visuals").click()
    pg.set_viewport_size({"width": 1100, "height": 900}); time.sleep(0.5)
    for w in (1100, 1440, 1920, 2560):
        pg.set_viewport_size({"width": w, "height": 900}); time.sleep(0.8); pg.evaluate("window.scrollTo(0,0)"); l, r, vw = gutters(pg)
        check(f"{w}: equal gutters (L {l:.0f} / R {r:.0f}), 16-24 px below max, no overflow", abs(l - r) <= 2 and not overflow(pg) and (vw > 1840 or 12 <= l <= 28), f"vw {vw}")
        pg.screenshot(path=os.path.join(OUT, f"layout_{w}.png"))
    pg.set_viewport_size({"width": 1100, "height": 900}); time.sleep(0.5)
    # reload keeps everything (state is server-side)
    pg.reload(); pg.wait_for_selector("text=Voice Studio"); to_tabs(pg); pg.get_by_role("tab", name="Visuals").click(); pg.wait_for_selector(".card[data-beat='1']", timeout=20000); time.sleep(1)
    check("reload shows the same cards", "2 of" in pg.locator("#mc-strip").inner_text() and pg.locator(".card[data-beat='2'] video").count() == 1, pg.locator("#mc-strip").inner_text())
    # refused upload -> a message, nothing changes
    bad = os.path.join(src, "bad.png"); open(bad, "w").write("not a picture"); pg.locator(".card[data-beat='5'] input[type=file]").set_input_files(bad); msg_has(pg, "not a readable", 20000)
    check("refused upload shows the reason", len(S.media().items()) == 2 and pg.locator("#mc-msg .banner.error").count() == 1)
    # accessibility basics
    check("cards are labelled groups; chip has icon + word", pg.locator(".card[data-beat='1']").get_attribute("role") == "group" and "Beat 1 of" in (pg.locator(".card[data-beat='1']").get_attribute("aria-label") or ""))
    ctx.close()
    # clipboard denied: the text is selected in a fallback box
    ctx = b.new_context(viewport={"width": 1440, "height": 900}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.add_init_script("Object.defineProperty(navigator, 'clipboard', {get: () => ({writeText: () => Promise.reject(new Error('denied'))})})")
    pg.goto("http://127.0.0.1:7893"); pg.wait_for_selector("text=Voice Studio"); to_tabs(pg); pg.get_by_role("tab", name="Visuals").click(); pg.wait_for_selector(".card[data-beat='1']", timeout=20000)
    pg.locator("#mc-copyall").click(); pg.wait_for_selector("#mc-fallback", timeout=10000)
    sel = pg.evaluate("(() => { const t = document.querySelector('#mc-fallback'); return t.value.substring(t.selectionStart, t.selectionEnd).length })()")
    check("clipboard denied: fallback box with the text selected", sel > 100, f"selected {sel}")
    ctx.close(); b.close()
print("page errors:", errors)
bad = [n for n, ok in checks if not ok]
assert not errors and not bad, (errors, bad)
print("playwright_media ok; shots in", OUT)
