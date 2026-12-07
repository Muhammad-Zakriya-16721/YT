from h import *
S, root, clip = setup()
J = """(e)=>{const c=getComputedStyle(e);return [c.backgroundColor,c.borderTopColor,c.color,c.boxShadow.slice(0,50)].join(' ; ')}"""
with sync_playwright() as p:
    b = launch(p); ctx, pg = open_page(b)
    pg.evaluate("Studio.go('home')"); time.sleep(1.0)
    for name, sel in [("gear","button[aria-label='Quick settings']"),("plus","button[aria-label^='New video or short']"),("bell","button[aria-label*='otification']"),("switcher","#sw"),("chip","#chip"),("kebab","button[aria-label^='Actions for']"),("kcmd","#kcmd")]:
        el = pg.query_selector(sel)
        if not el: print(name,"NOT FOUND"); continue
        pg.mouse.move(600,600); time.sleep(0.3); a = pg.evaluate(J, el)
        el.click(); time.sleep(0.6); pg.mouse.move(600,700); time.sleep(0.4)
        el = pg.query_selector(sel); b2 = pg.evaluate(J, el); h = None
        print(f"{name:9s} closed: {a}\n{'':9s} open  : {b2}   expanded={el.get_attribute('aria-expanded')}")
        pg.keyboard.press("Escape"); time.sleep(0.4)
