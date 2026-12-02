"""Screenshots + metrics. Usage: python3 shoot.py [url]  (server must be running)"""
import sys, json, time
from playwright.sync_api import sync_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:7860"
OUT = "/home/user/yt/design/screens/"
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME","/opt/pw-browsers/chromium"),args=["--no-sandbox"]); ctx = br.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    pg = ctx.new_page(); reqs = []; msgs = []
    pg.on("request", lambda r: reqs.append((r.resource_type, r.url)))
    pg.on("console", lambda m: msgs.append(m.text) if m.type in ("error", "warning") else None)
    t0 = time.time(); pg.goto(URL, wait_until="load"); pg.wait_for_selector(".beat", timeout=20000); t_beat = time.time() - t0
    pg.wait_for_timeout(1500)
    m = pg.evaluate("""()=>({fcp:(performance.getEntriesByName('first-contentful-paint')[0]||{}).startTime,
      jsStart:performance.getEntriesByName('wf-js-start')[0].startTime, firstRender:performance.getEntriesByName('wf-first-render')[0].startTime,
      lcp:null, imgs:document.images.length, loaded:[...document.images].filter(i=>i.complete&&i.naturalWidth).length,
      dom:document.getElementsByTagName('*').length})""")
    res = pg.evaluate("performance.getEntriesByType('resource').map(r=>[r.initiatorType,r.transferSize])")
    m["requests"] = len(reqs); m["by_type"] = {}
    for t, _ in reqs: m["by_type"][t] = m["by_type"].get(t, 0) + 1
    m["img_requests"] = sum(1 for t, u in reqs if "file=" in u); m["transfer_kb"] = round(sum(s for _, s in res) / 1024)
    m["wall_to_first_beat_s"] = round(t_beat, 2)
    print(json.dumps(m, indent=1)); print("console:", msgs[:5])
    pg.click("#reset"); pg.wait_for_timeout(500); pg.reload(); pg.wait_for_selector(".beat")
    pg.wait_for_timeout(800); pg.screenshot(path=OUT + "wf_doc.png")
    pg.click(".beat[data-i='4']"); pg.wait_for_timeout(1200); pg.screenshot(path=OUT + "wf_selected.png")
    pg.click("[data-cand='2']"); pg.wait_for_timeout(500)  # pick candidate via server function
    print("picked ->", pg.inner_text(".beat[data-i='4'] .chips"))
    # reload keeps state
    pg.reload(); pg.wait_for_selector(".beat"); pg.wait_for_timeout(500)
    print("after reload sel:", pg.evaluate("document.querySelector('.beat.sel')?.dataset.i"), "chips:", pg.inner_text(".beat[data-i='4'] .chips"))
    # review mode
    pg.keyboard.press("Escape"); pg.keyboard.press("r"); pg.wait_for_timeout(400)
    for k in "aaa": pg.keyboard.press(k); pg.wait_for_timeout(450)
    pg.keyboard.press("j"); pg.wait_for_timeout(300); pg.keyboard.press("f"); pg.wait_for_timeout(300)
    pg.keyboard.press("j"); pg.wait_for_timeout(300); pg.keyboard.press("a"); pg.wait_for_timeout(300)
    pg.keyboard.press("u"); pg.wait_for_timeout(300); pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(300); pg.keyboard.press("a"); pg.wait_for_timeout(800)
    print("live:", pg.inner_text("#live"), "| progress:", pg.inner_text("#rtxt"), "| focused:", pg.evaluate("document.activeElement.className+' '+document.activeElement.dataset.i"))
    pg.screenshot(path=OUT + "wf_review.png")
    # flagged-beat state: go to beat 9 (AI flagged) after exiting review
    pg.keyboard.press("Escape"); pg.click(".beat[data-i='8']"); pg.wait_for_timeout(1200)
    pg.screenshot(path=OUT + "wf_flagged.png")
    print("tab roving:", pg.evaluate("[...document.querySelectorAll('.beat')].filter(b=>b.tabIndex==0).length"))
    br.close()
