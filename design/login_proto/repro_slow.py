import re
import time, json
from playwright.sync_api import sync_playwright
CH="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"; B="http://127.0.0.1:7801"
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CH,args=["--no-sandbox"]); pg=b.new_page()
    pg.goto(B+"/login"); pg.fill("#u","studio"); pg.fill("#p","correct horse"); pg.click("#go"); pg.wait_for_url(B+"/"); pg.wait_for_function("window.__srv && window.__srv.slow",timeout=15000)
    # 1) proxy-style failure: HTML error body with a leading newline, status 504
    pg.route(re.compile("component_server"), lambda r: r.fulfill(status=504, content_type="text/html", body="\n<html><body>504 Gateway Time-out</body></html>"))
    print("504 html ->", pg.evaluate("window.__srv.slow({s:0}).then(r=>JSON.stringify(r),e=>'REJECT: '+e)"))
    pg.unroute(re.compile("component_server"))
    # 2) connection dropped (tunnel gone)
    pg.route(re.compile("component_server"), lambda r: r.abort("connectionreset"))
    print("conn reset ->", pg.evaluate("window.__srv.slow({s:0}).then(r=>JSON.stringify(r),e=>'REJECT: '+e)"))
    pg.unroute(re.compile("component_server"))
    # 3) 130 s blocking call, local server, no proxy
    t=time.time(); print("130 s call ->", pg.evaluate("window.__srv.slow({s:130}).then(r=>JSON.stringify(r),e=>'REJECT: '+e)", ), f"after {time.time()-t:.0f}s")
    b.close()
