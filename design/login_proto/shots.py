import time
from playwright.sync_api import sync_playwright
CH="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"
B="http://127.0.0.1:7801"
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CH,args=["--no-sandbox"])
    def ctx(**k): return b.new_context(**k)
    c=ctx(viewport={"width":1280,"height":760}); pg=c.new_page()
    pg.goto(B+"/"); print("redirected to",pg.url)
    pg.wait_for_timeout(700); pg.screenshot(path="shots/a_early.png")
    pg.wait_for_timeout(4200); pg.screenshot(path="shots/b_settled.png")
    pg.fill("#u","studio"); pg.fill("#p","wrong"); pg.keyboard.press("Enter"); pg.wait_for_timeout(700); pg.screenshot(path="shots/c_error.png")
    m=ctx(viewport={"width":390,"height":780},device_scale_factor=2); mp=m.new_page(); mp.goto(B+"/login"); mp.wait_for_timeout(4500); mp.screenshot(path="shots/d_mobile.png")
    r=ctx(viewport={"width":1280,"height":760},reduced_motion="reduce"); rp=r.new_page(); rp.goto(B+"/login"); rp.wait_for_timeout(300); rp.screenshot(path="shots/e_reduced.png")
    print("reduced-motion computed animation-name of .sun:", rp.evaluate("getComputedStyle(document.querySelector('.sun')).animationName"))
    # real login -> Gradio app, click Echo
    pg.fill("#u","studio"); pg.fill("#p","correct horse"); pg.click("#go"); pg.wait_for_url(B+"/", timeout=5000); pg.wait_for_selector("#echo",timeout=15000)
    pg.click("#echo"); pg.wait_for_timeout(1500); pg.screenshot(path="shots/f_app.png")
    print("cookies:",[(x['name'],x['httpOnly'],x['secure'],x['sameSite']) for x in c.cookies()])
    b.close()
