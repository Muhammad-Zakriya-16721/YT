from h import *
S, root, clip = setup(look=False)
js = json.dumps({"name":"Engineering Blueprint","medium":"blueprint","palette":["#102542","#1b3a63","#f4efe6","#d4a373"],"lighting":"soft","grain":"low","detail":"high","avoid":["text in the image"],"description":"Technical drawing on blueprint paper"})
with sync_playwright() as p:
    b = launch(p); ctx, pg = open_page(b)
    pg.evaluate("Studio.go('video','look',{force:true})"); pg.wait_for_selector("#lp-body:not([hidden])", timeout=15000); time.sleep(1)
    ids = pg.evaluate("[...document.querySelectorAll('#lp-body [id]')].map(e=>e.id).filter(i=>/paste|check|save|ai|ans/.test(i))"); print(ids)
    ta = [i for i in ids if 'paste' in i or 'ans' in i]
    pg.fill("#lp-paste textarea", js)
    pg.click("#lp-check"); time.sleep(1.2)
    shot(pg,"k_look_after_paste")
    print("footer:", pg.evaluate("document.getElementById('ft-1').innerText.replace(/\\n/g,' ')"), "| next disabled:", pg.evaluate("document.getElementById('ft-next').disabled"))
    print("status text:", pg.evaluate("[...document.querySelectorAll('#lp-body *')].filter(e=>/Not saved|Applied to|Save as new/.test(e.textContent)&&e.children.length==0).map(e=>e.textContent.trim())"))
    # clicking thumbs
    print("thumbs interactive:", pg.evaluate("[...document.querySelectorAll('#lp-thumbs > *')].map(e=>[e.tagName,e.getAttribute('role'),e.tabIndex,getComputedStyle(e).cursor])"))
    # click save as new look
    pg.click("#lp-savenew") if pg.query_selector("#lp-savenew") else print("no #lp-savenew", pg.evaluate("[...document.querySelectorAll('#lp-body button')].map(e=>e.id+':'+e.textContent.trim().slice(0,25))"))
    time.sleep(1.0); print("after save footer:", pg.evaluate("document.getElementById('ft-1').innerText.replace(/\\n/g,' ')"), pg.evaluate("document.getElementById('ft-next').disabled"))
    print(errors)
