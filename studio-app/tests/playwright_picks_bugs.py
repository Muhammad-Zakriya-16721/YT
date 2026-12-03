"""The two Picks-UI bugs reported on Colab (archive workflow, now inside 'Search archives'): 'Add as an extra picture' must ADD to the picks, and the viewer must show the SELECTED result's image.
Run with /home/user/gvenv/bin/python tests/playwright_picks_bugs.py. Needs gradio + playwright."""
import sys, os, json, tempfile, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from PIL import Image
from studio import app as A, finder
from studio.jobs import Engine
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
HERE = os.path.dirname(os.path.abspath(__file__)); root = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, lambda p, w: []), prevent_thread_lock=True, server_port=7891, quiet=True)
DEMO = json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"]
S.new_video("History", 1, "Picks", DEMO, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
bs = S.beats(); b1 = bs[0].id
def cand(k): return {"source": "wikimedia", "id": f"File:c{k}.jpg", "url": f"https://upload.wikimedia.org/c{k}.jpg", "page_url": f"https://commons.wikimedia.org/wiki/File:c{k}.jpg", "title": f"Result {k}", "creator": "x",
                     "licence": "PD", "credit": "", "thumb": f"https://upload.wikimedia.org/thumb{k}.jpg", "width": 2000, "height": 1300}
S.save_candidates({str(b1): [cand(1), cand(2), cand(3)]})
S.apply_paste(json.dumps({"section": "visual_plan", "data": {"beats": [{"beat": b.id, "sha": b.sha, "show": "picture", "queries": ["q"]} for b in bs]}}))
def fake_sheet(b, c, path, get=None, **k): os.makedirs(os.path.dirname(path), exist_ok=True); Image.new("RGB", (900, 300), (80, 60, 40)).save(path)
finder.contact_sheet = fake_sheet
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
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"]); pg = b.new_page(viewport={"width": 1440, "height": 900})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("http://127.0.0.1:7891"); pg.wait_for_selector("text=Voice Studio"); to_tabs(pg); pg.get_by_role("tab", name="Visuals").click(); pg.get_by_text("Search archives (optional)").click(); pg.wait_for_selector("#vs-rail")
    pg.locator("#vs-rail label").nth(3).click(); time.sleep(1.5)                     # step 4 Picks
    pg.get_by_text("Results (click a row to select its number)").scroll_into_view_if_needed(); time.sleep(1)
    cell = lambda k: pg.locator("#vs-main [role=gridcell]", has_text=f"Result {k}").first
    # select result 1 -> the viewer shows THAT result's image (the candidate's own picture), not only the numbered sheet
    cell(1).click(); time.sleep(0.8)
    shown = pg.evaluate("[...document.querySelectorAll('#vs-main img')].map(i => i.src)")
    check("selected result's image is shown", any("thumb1.jpg" in s for s in shown), str([s[-40:] for s in shown]))
    cell(2).click(); time.sleep(0.8)
    shown = pg.evaluate("[...document.querySelectorAll('#vs-main img')].map(i => i.src)")
    check("selecting another result swaps the image", any("thumb2.jpg" in s for s in shown) and not any("thumb1.jpg" in s for s in shown), str([s[-40:] for s in shown]))
    # use result 1, then add result 3 as an extra: both must be picked
    cell(1).click(); time.sleep(0.5); pg.get_by_role("button", name="Use this result").click(); time.sleep(1.5)
    check("first pick stored", S.sections["visual_plan"].beats[0].picks == [f"{b1}.1"], str(S.sections["visual_plan"].beats[0].picks))
    cell(3).click(); time.sleep(0.5)
    pg.get_by_role("button", name="Add as an extra picture").click(); time.sleep(1.5)
    check("'Add as an extra picture' ADDS", S.sections["visual_plan"].beats[0].picks == [f"{b1}.1", f"{b1}.3"], str(S.sections["visual_plan"].beats[0].picks))
    b.close()
print("page errors:", errors)
bad = [n for n, ok in checks if not ok]
assert not errors and not bad, (errors, bad)
print("playwright_picks_bugs ok")
