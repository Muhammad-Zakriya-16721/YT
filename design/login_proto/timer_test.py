import re
from playwright.sync_api import sync_playwright
CH="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CH,args=["--no-sandbox"]); pg=b.new_page(viewport={"width":1000,"height":600})
    n=[0]; pg.goto("http://127.0.0.1:7810/"); pg.wait_for_timeout(3000)
    def bad(r): n[0]+=1; r.fulfill(status=502,content_type="text/html",body="\n<html><body>502 Bad Gateway</body></html>")
    pg.route(re.compile("queue/join"), bad)
    pg.wait_for_timeout(8000)
    print("failed tick POSTs in 8 s:", n[0])
    print("toast texts:", [t.strip()[:90] for t in pg.locator(".toast-text, .toast-body, [class*=toast]").all_inner_texts()][:6])
    pg.screenshot(path="shots/g_timer_toasts.png"); b.close()
