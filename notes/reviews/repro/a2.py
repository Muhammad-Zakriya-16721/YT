from h import *
import os
os.environ.setdefault("TAG","new")
root = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=7991, quiet=True)
clip = os.path.join(root, "clip.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 12))).astype(np.float32), 24000)
v = voices.save_voice(S.shared, "narrator_v2", clip, prompt_text="Hello there, this is a test.", consent_note="My own voice."); voices.set_transcript(S.shared, v["id"], "Hello there, this is a test.", True)
voice_api.ensure_hook(S)
with sync_playwright() as p:
    b = launch(p)
    ctx = b.new_context(viewport={"width":1920,"height":970}); pg = ctx.new_page(); pg.on("pageerror", lambda e: print("PAGEERR", str(e)[:400])); pg.on("console", lambda m: print("CONSOLE", m.text[:300]) if m.type in ("error","warning") else None)
    pg.goto("http://127.0.0.1:7991"); pg.wait_for_function("window.Studio && Studio.state", timeout=25000); time.sleep(1)
    pg.evaluate("Studio.newVideo()"); pg.wait_for_selector("#ss-ta", timeout=8000); time.sleep(1)
    pg.fill("#ss-ta", "This is a Demo\n\nSo be ready"); pg.fill("#ss-title","Demo 3"); time.sleep(0.4)
    pg.click("#ss-ch"); time.sleep(0.3)
    shot(pg,"tmp_chsel")
    print(pg.evaluate("[...document.querySelectorAll('.vs-pop [role=option],.vs-select__opt')].map(x=>x.textContent)"))
    pg.evaluate("document.querySelectorAll('.vs-pop [role=option],.vs-select__opt').forEach(o=>{if(/new/i.test(o.textContent))o.click()})"); time.sleep(0.3)
    pg.fill("#ss-chnew-in","History"); time.sleep(0.5)
    pg.click("#ft-next"); 
    pg.wait_for_function("Studio.view().step==='voice'", timeout=15000); time.sleep(1.2)
    q = """()=>{const b=document.getElementById('ft-next'),l=document.getElementById('ft-next-l'),cs=getComputedStyle(b);return {step:Studio.view().step,busy:b.getAttribute('aria-busy'),disabled:b.disabled,target:b.dataset.target,lab:l.textContent,color:getComputedStyle(l).color,svgop:getComputedStyle(b.querySelector('svg')).opacity,cursor:cs.cursor}}"""
    print("after Start, on Voice:", pg.evaluate(q))
    shot(pg, "next_busy_bug_voice")
    # make audio via the page
    S.engine.set_flag(None,"audio",True)
    S.engine.start(); S.engine.join(60); time.sleep(2.5)
    print("audio made:", pg.evaluate(q))
    print("elementFromPoint:", pg.evaluate("(()=>{const r=document.getElementById('ft-next').getBoundingClientRect();const e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return e.tagName+'#'+e.id+'.'+e.className}) ()"))
    print("onclick:", pg.evaluate("String(document.getElementById('ft-next').onclick).slice(0,200)"), pg.evaluate("Studio.view()"))
    pg.evaluate("window.__ev=[];document.addEventListener('studio:view',e=>__ev.push(JSON.stringify(e.detail)))")
    pg.evaluate("document.getElementById('ft-next').click()"); time.sleep(0.3); print("events", pg.evaluate("__ev"), pg.evaluate("Studio.view()"))
    pg.evaluate("Studio.go('video','look')"); time.sleep(0.5); print("Studio.go:", pg.evaluate("Studio.view()"), pg.evaluate("__ev"))
    pg.evaluate("Studio.go('video','voice',{force:true})"); time.sleep(0.5); time.sleep(1.0); print("after js click Next:", pg.evaluate(q))
    pg.click("#ft-next"); time.sleep(1.0); print("after click Next:", pg.evaluate(q))
    shot(pg, "next_busy_bug_after_click")
    # keys
    pg.keyboard.press("Control+Enter"); time.sleep(0.6); print("ctrl+enter:", pg.evaluate("Studio.view().step"))
    print(errors)
