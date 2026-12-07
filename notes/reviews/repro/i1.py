from h import *
S, root, clip = setup(paras=("This is a Demo paragraph with a few more words to make it long enough.","So be ready"))
GATE["delay"]=0.0
with sync_playwright() as p:
    b = launch(p); ctx, pg = open_page(b)
    pg.evaluate("Studio.go('video','voice',{force:true})"); pg.wait_for_selector("#vp-body:not([hidden])", timeout=15000); time.sleep(0.8)
    # --- play/pause icon
    st0 = pg.evaluate("document.querySelector('#vp-play .vs-swap').dataset.state")
    pg.click("#vp-play"); time.sleep(0.8)
    st1 = pg.evaluate("({s:document.querySelector('#vp-play .vs-swap').dataset.state, ap:document.getElementById('vp-play').getAttribute('aria-pressed'), pl:document.getElementById('vp-play').dataset.playing, paused:(window.Audio&&0), kids:[...document.querySelectorAll('#vp-play .vs-swap>*')].map(e=>getComputedStyle(e).opacity)})")
    print("play state before/after click:", st0, st1)
    shot(pg,"i_playing"); 
    pg.click("#vp-play"); time.sleep(0.4)
    print("after pause:", pg.evaluate("({s:document.querySelector('#vp-play .vs-swap').dataset.state, kids:[...document.querySelectorAll('#vp-play .vs-swap>*')].map(e=>getComputedStyle(e).opacity)})"))
    print("swap css rules:", pg.evaluate("[...document.styleSheets].flatMap(s=>{try{return [...s.cssRules]}catch(e){return []}}).map(r=>r.cssText).filter(t=>/vp-play|data-state=.pause|data-playing/.test(t)).slice(0,8)"))
    # --- generation progress
    GATE["delay"]=10.0
    pg.click("#vp-make"); 
    for k in range(3):
        time.sleep(2.2); shot(pg, f"i_gen_{k}")
    print("pnote:", pg.evaluate("document.getElementById('vp-pnote').innerText"), "| queue:", pg.evaluate("document.getElementById('vp-queue') ? document.getElementById('vp-queue').innerText : ''"))
    print("ring/progress text:", pg.evaluate("[...document.querySelectorAll('.vp-ring, #vp-prog, .vp-prog')].map(e=>e.innerText)"))
    # ctrl+enter while focus on make button
    time.sleep(9)
    pg.focus("#vp-make"); GATE["delay"]=0.0
    pg.keyboard.press("Control+Enter"); time.sleep(0.5)
    print("after ctrl+enter, make aria-busy/ is-making:", pg.evaluate("document.getElementById('vp-make').className+' '+document.getElementById('vp-make').getAttribute('aria-busy')"))
    print(errors)
