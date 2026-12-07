from h import *
S, root, clip = setup()
GATE["delay"]=3.0
with sync_playwright() as p:
    b = launch(p); ctx, pg = open_page(b)
    pg.evaluate("Studio.go('video','voice',{force:true})"); pg.wait_for_selector("#vp-body:not([hidden])", timeout=15000); time.sleep(0.8)
    pg.click("#vp-i1"); time.sleep(0.5)
    n0=len(S.engine.jobs_log)
    pg.focus("#vp-next") if False else None
    pg.focus("#vp-make"); pg.keyboard.press("Control+Enter"); time.sleep(1.0)
    print("jobs started by Ctrl+Enter on focused Make button:", len(S.engine.jobs_log)-n0, [j["pi"] for j in S.engine.jobs_log[n0:]])
    time.sleep(8)
    n0=len(S.engine.jobs_log); pg.click("#vp-i1"); pg.focus("body") ; pg.evaluate("document.activeElement.blur()")
    pg.keyboard.press("Control+Enter"); time.sleep(1.0)
    print("jobs started by Ctrl+Enter with no focus:", len(S.engine.jobs_log)-n0)
