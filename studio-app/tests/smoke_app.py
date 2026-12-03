"""Browser smoke test of the Gradio app with a fake voice model. Needs gradio + playwright: run with /home/user/gvenv/bin/python."""
import sys, os, json, tempfile, subprocess, shutil, time, threading; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import app as A, assets, store
from studio.jobs import Engine
from studio.align import WordTime
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
root = tempfile.mkdtemp()
pic = os.path.join(root, "pic.jpg"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=1600x900:r=1", "-frames:v", "1", pic], check=True)
assets.fetch = lambda a, folder, **k: (os.makedirs(folder, exist_ok=True), shutil.copy(pic, os.path.join(folder, a["id"] + ".jpg")))[1]
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=7899, quiet=True)
from playwright.sync_api import sync_playwright
import time
errors = []
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium', args=['--no-sandbox']); pg = b.new_page(viewport={"width": 1400, "height": 1000})
    pg.on("pageerror", lambda e: errors.append(str(e))); pg.goto("http://127.0.0.1:7899"); pg.wait_for_selector("text=Voice Studio")
    st = lambda: pg.locator("#status-strip input").first.input_value()
    pg.get_by_role("button", name="+ New video").first.click()                       # the first screen is Home
    # create a video from the Script tab (custom form: new channel, title, script)
    pg.wait_for_selector("#sp-create .sp-cr"); pg.locator("#sp-ch .vs-select__btn").click(); pg.locator(".vs-layer [role=option]", has_text="New channel").click(); pg.locator("#sp-chnew-in").fill("History")
    pg.locator("#sp-ti").fill("Smoke Test")
    pg.locator("#sp-script textarea").fill("Engineers had two choices: go around the valley, or build across it.\n\nThe Romans chose to build.")
    pg.locator("#sp-create-go").click(); pg.wait_for_selector("#sp-open .sp-os", timeout=15000)
    print("1 created:", S.project["title"])
    # a wrong paste shows an error in the page
    pg.locator("#btn-paste").click(); time.sleep(0.8)
    pg.locator("div.cm-content").first.click(); pg.keyboard.type('{"section":"render","data":{"crf":99}}')
    pg.get_by_role("button", name="Apply", exact=True).first.click(); pg.wait_for_function("[...document.querySelectorAll('input,textarea')].some(t=>t.value.includes('ERROR'))", timeout=10000)
    print("2 bad paste ->", st()[:120])
    # generate voice and wait until done
    pg.locator("#sp-all").click(); time.sleep(0.5)
    deadline = time.time() + 120
    while S.engine.snapshot()["state"] != "done" and time.time() < deadline: time.sleep(0.5)
    print("3 generated:", S.engine.snapshot()["state"])
    # AI instructions
    pg.get_by_role("button", name="Show AI instructions").click(); pg.wait_for_function("[...document.querySelectorAll('input,textarea')].some(t=>t.value.includes('RULES FOR THE AI'))", timeout=10000)
    print("4 ai docs shown")
    pg.get_by_label("AI instructions for").click(); pg.get_by_role("option", name="visual_plan").click()
    pg.get_by_role("button", name="Show AI instructions").click(); pg.wait_for_function("[...document.querySelectorAll('input,textarea')].some(t=>t.value.includes('Section: visual_plan'))", timeout=10000)
    print("4b visual_plan docs shown")
    pg.evaluate("window.scrollTo(0,0)"); pg.screenshot(path=os.path.join(root, "shot.png"))
    b.close()
print("page errors:", errors)
assert not errors, errors
print("smoke ok; screenshot", os.path.join(root, "shot.png"))
