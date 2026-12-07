from h import *
S, root, clip = setup()
with sync_playwright() as p:
    b = launch(p); ctx, pg = open_page(b, w=1100, h=640)
    pg.evaluate("Studio.go('video','voice',{force:true})"); pg.wait_for_selector("#vp-body:not([hidden])", timeout=15000); time.sleep(0.8)
    for k in range(4):
        pg.click("#vp-make"); time.sleep(0.6)
        pg.wait_for_function("Studio.idle()", timeout=20000); time.sleep(0.5)
    print("takes:", pg.evaluate("[...document.querySelectorAll('#vp-takes > *')].map(e=>e.innerText.replace(/\\n/g,' '))"))
    print(pg.evaluate("""()=>{const out=[];let e=document.getElementById('vp-takes');while(e&&e!==document.body){const cs=getComputedStyle(e);if(/auto|scroll/.test(cs.overflowY))out.push([e.id||e.className,e.scrollHeight,e.clientHeight]);e=e.parentElement}return out}"""))
    shot(pg,"i_takes_1100x640")
    # scroll the center column
    print(pg.evaluate("""()=>{const c=document.querySelector('#vp-main, .vp__main, .vp-main'); return c?[c.id,c.className,c.scrollHeight,c.clientHeight]:null}"""))
    # play take 2 and see main player
    pg.evaluate("document.querySelectorAll('#vp-takes button')[0].scrollIntoView()")
    btns = pg.query_selector_all("#vp-takes button"); print("take buttons:", [x.inner_text() for x in btns])
    for x in btns:
        if x.inner_text()=="Play": x.click(); break
    time.sleep(0.8); shot(pg,"i_take_play")
    print("main player after take play:", pg.evaluate("({pl:document.getElementById('vp-play').dataset.playing, time:document.getElementById('vp-time').textContent, sw:document.querySelector('#vp-play .vs-swap').dataset.state})"))
    print(errors)
