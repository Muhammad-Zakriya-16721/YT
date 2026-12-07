from h import *
import media_fixtures as F
S, root, clip = setup()
TMP=tempfile.mkdtemp(); img=F.png(TMP,"g.png","2688x1512")
with sync_playwright() as p:
    b = launch(p); ctx, pg = open_page(b)
    pg.evaluate("Studio.go('video','scenes',{force:true})"); time.sleep(1.5); shot(pg,"m_scenes_b1")
    rows = pg.query_selector_all(".scn-row"); print("rows",len(rows))
    if len(rows)>1: rows[1].click(); time.sleep(0.8)
    pg.set_input_files("#scn-file", img); time.sleep(2.5)
    try: pg.wait_for_function("Studio.idle()", timeout=15000)
    except Exception as e: print("idle?", e)
    time.sleep(1); shot(pg,"m_scenes_b2_media")
    for w,h in ((1100,700),):
        pg.set_viewport_size({"width":w,"height":h}); time.sleep(0.8); shot(pg,f"m_scenes_b2_{w}x{h}")
    print("scroll containers:", pg.evaluate("""()=>[...document.querySelectorAll('*')].filter(e=>{const c=getComputedStyle(e);return /auto|scroll/.test(c.overflowY)&&e.scrollHeight>e.clientHeight+2}).map(e=>(e.id||e.className).toString().slice(0,30)+':'+e.scrollHeight+'/'+e.clientHeight)"""))
    # disabled buttons with reasons
    print("disabled w/o reason:", pg.evaluate("""()=>[...document.querySelectorAll('.scn button:disabled,.scn [aria-disabled=true]')].filter(e=>!e.dataset.vsTip&&!e.getAttribute('aria-describedby')).map(e=>e.textContent.trim().slice(0,30))"""))
    print("primary count in content:", pg.evaluate("document.querySelectorAll('.scn .vs-btn--primary').length"))
    # Render page
    pg.set_viewport_size({"width":1920,"height":970}); pg.evaluate("Studio.go('video','render',{force:true})"); time.sleep(1.5); shot(pg,"m_render")
    print("render text:", pg.evaluate("document.body.innerText.slice(0,200)").replace("\n"," | "))
    pg.evaluate("Studio.go('home')"); time.sleep(1); print("home continue:", pg.evaluate("[...document.querySelectorAll('[data-cont]')].map(e=>e.textContent.trim())"))
    print(errors)
