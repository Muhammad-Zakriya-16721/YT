from h import *
S, root, clip = setup()
GATE["delay"]=2.0
with sync_playwright() as p:
    b = launch(p); ctx, pg = open_page(b)
    pg.evaluate("Studio.go('video','voice',{force:true})"); pg.wait_for_selector("#vp-body:not([hidden])", timeout=15000); time.sleep(0.8)
    pg.click("#vp-i1"); time.sleep(0.6); print(pg.evaluate("(document.body.innerText.match(/PARAGRAPH [0-9] OF [0-9]/)||[0])[0]"))
    n0=len(S.engine.jobs_log); pg.click("#vp-make"); time.sleep(0.8); print("mouse click Make ->", [j["pi"] for j in S.engine.jobs_log[n0:]]); time.sleep(5)
    n0=len(S.engine.jobs_log); pg.focus("#vp-make"); pg.keyboard.press("Control+Enter"); time.sleep(0.8); print("Ctrl+Enter(focused Make) ->", [j["pi"] for j in S.engine.jobs_log[n0:]]); time.sleep(5)
    n0=len(S.engine.jobs_log); pg.focus("#vp-make"); pg.keyboard.press("Enter"); time.sleep(0.8); print("Enter(focused Make) ->", [j["pi"] for j in S.engine.jobs_log[n0:]])
