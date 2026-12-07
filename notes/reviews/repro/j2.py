from h import *
import wave
S, root, clip = setup()
# 26 s speech-like clip
sr=24000; t=np.arange(sr*26)/sr; env=(0.5+0.5*np.sin(2*np.pi*3*t))**2*(((t%3.0)<2.4)); w=(0.68*env*np.sin(2*np.pi*140*t)+0.001*np.random.randn(len(t))).astype(np.float32)
c26=os.path.join(root,"c26.wav"); audio.write_wav(c26,w,sr)
with sync_playwright() as p:
    b = launch(p); ctx, pg = open_page(b)
    pg.evaluate("Studio.go('video','voice',{force:true})"); pg.wait_for_selector("#vp-body:not([hidden])", timeout=15000); time.sleep(0.6)
    pg.click("#vp-newvoice"); time.sleep(0.6)
    pg.click("#vp-src [data-value=imp]"); time.sleep(0.3)
    pg.set_input_files("#vp-file", c26); time.sleep(2.0)
    pg.fill("#vp-iwords","Hi"); pg.fill("#vp-vname","Testing")
    shot(pg,"j_drawer_26s_Hi")
    print("checks:", pg.evaluate("document.getElementById('vp-checks').innerText.replace(/\\n/g,' | ')"))
    print("save btn disabled:", pg.evaluate("[document.getElementById('vp-save').disabled, document.getElementById('vp-save').dataset.vsTip]"))
    # click scrim
    pg.mouse.click(200,500); time.sleep(0.8)
    print("drawer present after outside click:", pg.evaluate("!!document.querySelector('.vp-drawer')"))
    pg.click("#vp-newvoice"); time.sleep(0.6)
    print("reopened: words=", repr(pg.input_value("#vp-iwords")), "name=", repr(pg.input_value("#vp-vname")), "checks=", pg.evaluate("document.getElementById('vp-checks').innerText.slice(0,60)"))
    pg.keyboard.press("Escape"); time.sleep(0.5)
    # save with Hi to check acceptance
    pg.click("#vp-newvoice"); time.sleep(0.5); pg.click("#vp-src [data-value=imp]"); pg.set_input_files("#vp-file", c26); time.sleep(2); pg.fill("#vp-iwords","Hi"); pg.fill("#vp-vname","Testing"); pg.check("#vp-own") if not pg.is_checked("#vp-own") else None
    pg.click("#vp-save"); time.sleep(1.5)
    print("saved with 'Hi'? serr:", pg.evaluate("(document.getElementById('vp-serr')||{}).innerText"), "voices:", "")
    print([v for v in os.listdir(os.path.join(root,"..") ) ][:0])
    import glob; print("voices on disk:", glob.glob(os.path.join(S.shared,"voices","*","voice.json")))
    # Voices page
    pg.evaluate("Studio.go('voices')"); time.sleep(1.2); shot(pg,"j_voices_page")
    print(errors)
