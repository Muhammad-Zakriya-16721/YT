from h import *
S, root, clip = setup()
with sync_playwright() as p:
    b = launch(p); ctx = b.new_context(viewport={"width":460,"height":464}); pg = ctx.new_page()
    # slow the app's JS to catch the splash
    pg.route("**/*.js", lambda r: (time.sleep(0.4), r.continue_()))
    pg.goto("http://127.0.0.1:7990", wait_until="commit"); 
    for k in range(6):
        time.sleep(0.5); pg.screenshot(path=f"{SHOTS}/g_splash_{k}.png")
        print(k, pg.evaluate("document.body? document.body.innerText.slice(0,40).replace(/\\n/g,' | '):''"))
