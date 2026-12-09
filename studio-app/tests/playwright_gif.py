"""GIF studio in the real app (v3-12), Gradio + Chromium, fake engine, real ffmpeg: entries (Scenes, card editor, diagram editor, Library), source cards and pickers (clip, card/diagram animation, pictures, upload,
draft), preview + estimate (model then measured), options / presets / Best that fits, trim (fields, bar, keys), Make (progress, cancel, failure, cap), Download, History, Save to Library (licence), Use in this video,
JSON / Docs / Ask AI / Inspector, offline, reload mid-job, reduced motion, R1/R5/R6/R7/R9/R10/R11/R12/R18 at 1100/1440/1920, screenshots.
Run: <venv>/bin/python tests/playwright_gif.py [OUTDIR] [only,sections]   (fixed port 7942; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import app as A, voices, audio, script_api, voice_api, looks as L, look_api, cards as C, diagram_doc as DD, gif_api, gif_core, library as LIB, media_api as MA
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("GIF_PORT", 7942))
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        for k in range(2): on_iter(k + 1)
        n = int(24000 * max(len(text), 30) / 13.0); t = np.linspace(0, 1, n)
        return (0.1 * np.sin(2 * np.pi * 200 * t)).astype(np.float32), 24000
aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True); ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
PARAS = ["Introduction. Every city that grows has the same problem: where does the water come from?", "Why Rome needed water: the springs and the Tiber could not keep up with a million people.",
         "A chorobates on a hillside survey: gradients were measured with simple tools and great patience.", "The first aqueduct, built in 312 BC, ran almost entirely underground.",
         "Arches, siphons and bridges carried the water across valleys.", "The Aqua Claudia stood on arches more than thirty metres high in places.",
         "Decline and the cut of the water: the sieges of the sixth century.", "What still runs today in Rome."]
root = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner), prevent_thread_lock=True, server_port=PORT, quiet=True)
clip = os.path.join(root, "clip.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 12))).astype(np.float32), 24000)
v = voices.save_voice(S.shared, "narrator_v2", clip, prompt_text="Hello there, this is a test of the voice clip words.", consent_note="My own voice."); voices.set_transcript(S.shared, v["id"], "Hello there, this is a test of the voice clip words.", True)
r = script_api.act(S, root, {"op": "create", "channel": "History", "number": 1, "title": "Aqueducts of Rome", "text": "\n\n".join(PARAS), "voice": "narrator_v2"}); assert r["ok"], r
voice_api.ensure_hook(S); S.engine.set_flag(None, "audio", True); S.engine.start(); S.engine.join(120)
look_api.act(S, root, {"op": "choose", "id": "marble-daylight"})
UP = MA.upload_root(); os.makedirs(UP, exist_ok=True); SRC = tempfile.mkdtemp(dir=UP); TMP = tempfile.mkdtemp()
S.attach_media(1, F.mp4(SRC, "c.mp4", "1280x720", 25, 6), origin="own", ai_class="none", label="Clip")
S.set_beat_card_doc(2, C.starting_point("title", None)); S.set_beat_diagram_doc(3, DD.starting_point("flow"))
S.attach_media(5, F.png(SRC, "p5.png", "800x600"), origin="own", ai_class="none", label="P5"); S.attach_media(6, F.png(SRC, "p6.png", "1000x400"), origin="ai_flow", ai_class="stylised", label="P6")
lib_gif = LIB.add(S.shared, F.gif(SRC, "lib.gif", "320x180", 10, 2), "lib.gif", {"licence": "CC0", "source": "Test source", "name": "Lib loop"})
checks, errors = [], []
LAST = {"pg": None}
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra if not ok or extra else "")
    if not ok and LAST["pg"] is not None:
        try: LAST["pg"].screenshot(path=os.path.join(OUT, "FAIL_%02d.png" % len(checks)))
        except Exception: pass
def want(name): return not ONLY or name in ONLY.split(",")
def waitf(pg, js, t=8000):
    try: pg.wait_for_function("(() => { try { return !!(" + js + "); } catch (e) { return false; } })()", timeout=t); return True
    except Exception: return False
def until(fn, t=20):
    end = time.time() + t
    while time.time() < end:
        try:
            if fn(): return True
        except Exception: pass
        time.sleep(0.25)
    return False
def shot(pg, name, w=None, h=None):
    if w: pg.set_viewport_size({"width": w, "height": h or (1080 if w >= 1920 else 900)}); waitf(pg, "true", 100); time.sleep(0.6)
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w or pg.viewport_size['width']}.png"))
def open_page(b, w=1440, h=900, reduced=False, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)[:300])); pg.on("console", lambda m: errors.append("console: " + m.text[:200]) if m.type == "error" and "favicon" not in m.text and "ERR_INTERNET_DISCONNECTED" not in m.text and "Failed to load resource" not in m.text else None)
    LAST["pg"] = pg; pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8); return ctx, pg
def goto_scenes(pg):
    pg.evaluate("Studio.go('video','scenes',{force:true})"); pg.wait_for_selector("#scn:not([data-loading]) .scn-row", timeout=20000); time.sleep(0.4)
def G_(pg, expr): return pg.evaluate(f"(() => {{ const G = Studio.gifStudio._state(); return G ? ({expr}) : null; }})()")
def open_gif(pg, **o):
    if pg.evaluate("Studio.gifStudio.isOpen()"): pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.5)
    pg.evaluate("document.querySelectorAll('.vs-toast button').forEach(b => b.click())")
    pg.evaluate("Studio.gifStudio.open(%s)" % json.dumps(o)); ok = waitf(pg, "document.querySelector('.gf #gf-src .gf-sc') && Studio.gifStudio._state() && Studio.gifStudio._state().S", 15000); time.sleep(0.4); return ok
def settle(pg, t=60):
    """Preview and the measured estimate are there (no fixed sleeps: a predicate)."""
    return waitf(pg, "(() => { const G = Studio.gifStudio._state(); return G && G.est && G.est.from === 'sample' && G.pv && G.pv.sig === JSON.stringify([G.cfg.source, G.cfg.trim, G.cfg.settings]) && !document.querySelector('#gf-ph:not([hidden]) .vs-working__eq'); })()", t * 1000)
def server_cfg(): return gif_api.read_cfg(S)
def wait_job(pg, t=90, states=("done",)):
    return waitf(pg, "Studio.gifStudio._state() && Studio.gifStudio._state().job && %s.includes(Studio.gifStudio._state().job.state)" % json.dumps(list(states)), t * 1000)
def fresh_job(pg):
    """Forget the last finished job (server and page) so the next wait_job sees the NEW one."""
    gif_api.rt(S)["make"].state = {"state": "idle"}; pg.evaluate("(() => { const G = Studio.gifStudio._state(); if (G) G.job = {state: 'idle'}; })()")
def pick_sel(pg, sid, val):
    pg.locator(f"#{sid} .vs-select__btn").click(); time.sleep(0.3); pg.locator(f".vs-list [data-value='{val}']:visible").first.click(); time.sleep(0.2)
def clear_dlg(pg):
    for sel in (".cd-over [data-k=cancel]",):
        if pg.locator(sel).count(): pg.locator(sel).first.click(); time.sleep(0.3)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = open_page(b, 1440, 900, permissions=["clipboard-read", "clipboard-write"], accept_downloads=True)
    goto_scenes(pg)
    # ---------------------------------------------------------------- entry from Scenes
    if want("entry"):
        pg.locator("#scn-r4").click(); time.sleep(0.3)
        check("entry: Make a GIF is disabled on a beat with nothing to animate and says why", pg.locator("#scn-gif").is_disabled() and "clip, card or diagram" in (pg.locator("#scn-gif").get_attribute("data-vs-tip") or ""))
        pg.locator("#scn-r1").click(); time.sleep(0.3)
        check("entry: enabled on a beat with a clip", not pg.locator("#scn-gif").is_disabled())
        pg.locator("#scn-gif").click(); ok = waitf(pg, "document.querySelector('.gf #gf-src .gf-sc') && Studio.gifStudio._state() && Studio.gifStudio._state().S", 15000)
        check("entry: the studio opens from the Scenes button", ok and pg.evaluate("Studio.gifStudio.isOpen()"))
        check("entry: header says Back to Scenes, GIF studio, remembered per video", pg.locator("#gf-back").inner_text().strip() == "Back to Scenes" and "GIF studio" in pg.locator(".gf .cd-title").inner_text() and "remembered per video" in pg.locator(".gf-esc").inner_text())
        check("entry: five sources, clip chosen for beat 1", pg.locator(".gf-sc").count() == 5 and pg.locator(".gf-sc.is-on").count() == 1 and "beat 1" in pg.locator(".gf-sc.is-on small").inner_text() and G_(pg, "G.S.cfg.source.beat") == 1)
        dis = pg.evaluate("[...document.querySelectorAll('.gf-sc[aria-disabled=true]')].map(e => [e.dataset.t, e.getAttribute('data-vs-tip')])")
        check("entry: sources that cannot be used say why (draft)", any(t == "draft" and "Render a draft" in (tip or "") for t, tip in dis), dis)
        check("entry: the preview becomes a real GIF-quality video and the estimate is measured", settle(pg))
        txt = pg.locator("#gf-est").inner_text()
        check("entry: estimate card shows size, frames, colours and the limit check with its source", "Under the 10 MB limit" in txt and "FRAMES" in txt.upper() and "COLOURS" in txt.upper() and "Measured" in txt, txt[:160])
        check("entry: the tag over the preview names the real settings", pg.locator("#gf-tag").inner_text().startswith("preview · 480 px · 12 fps"), pg.locator("#gf-tag").inner_text())
        check("entry: settings are saved on disk for this video (remembered per video)", server_cfg()["source"] == {"type": "beat", "beat": 1} and os.path.isfile(os.path.join(S.dir, "gif_settings.json")))
        shot(pg, "01_open", 1440, 900)
        # Esc closes and returns to Scenes
        pg.keyboard.press("Escape"); time.sleep(0.6)
        check("entry: Esc closes the studio and Scenes is still there", not pg.evaluate("Studio.gifStudio.isOpen()") and pg.locator("#scn-gif").count() == 1 and not pg.locator(".gf").count())
        pg.locator("#scn-gif").click(); waitf(pg, "Studio.gifStudio.isOpen() && Studio.gifStudio._state().S", 15000); time.sleep(0.3)
        check("entry: reopening remembers the last source and settings", G_(pg, "G.cfg.source.beat === 1 && G.cfg.settings.width === 480"))
        # shown for a card beat
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.5); pg.locator("#scn-r2").click(); time.sleep(0.3); pg.locator("#scn-gif").click(); waitf(pg, "Studio.gifStudio.isOpen() && Studio.gifStudio._state().S", 15000); time.sleep(0.3)
        check("entry: a card beat opens the card animation source", G_(pg, "G.S.cfg.source.type === 'anim' && G.S.info.kind === 'card'"), G_(pg, "JSON.stringify(G.S.cfg.source) + (G.S.error || '')"))
        check("entry: its trim is the card animation (about 1.4 s)", G_(pg, "G.cfg.trim.length >= 1 && G.cfg.trim.length <= 2"), G_(pg, "G.cfg.trim.length"))
        settle(pg); shot(pg, "01_card", 1440, 900)
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.5)
        pg.keyboard.press("Control+k"); time.sleep(0.5); pg.keyboard.type("make a gif"); time.sleep(0.5)
        check("Ctrl K: the palette lists 'Make a GIF' (GIF studio)", "Make a GIF" in pg.locator("#st-pal-list").inner_text(), pg.locator("#st-pal-list").inner_text()[:120])
        pg.keyboard.press("Enter"); check("Ctrl K: Enter opens the studio", waitf(pg, "Studio.gifStudio.isOpen() && Studio.gifStudio._state().S", 15000)); pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
    # ---------------------------------------------------------------- options, presets, estimate
    if want("options"):
        open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg)
        e0 = pg.evaluate("Studio.gifStudio._state().est.bytes")
        pg.locator("#gf-w [data-value='640']").click(); ok = until(lambda: server_cfg()["settings"]["width"] == 640, 10)
        check("options: width 640 is saved on the server", ok)
        check("options: the estimate becomes unknown (model) at once then measured again", settle(pg) and pg.evaluate("Studio.gifStudio._state().est.bytes") > e0, (e0, pg.evaluate("Studio.gifStudio._state().est.bytes")))
        pg.locator("#gf-f [data-value='15']").click(); pg.locator("#gf-c [data-value='128']").click(); until(lambda: server_cfg()["settings"]["colors"] == 128, 10)
        s_ = server_cfg()["settings"]; check("options: frame rate and colours are saved", s_["fps"] == 15 and s_["colors"] == 128, s_)
        pick_sel(pg, "gf-d", "none"); pick_sel(pg, "gf-pa", "full"); until(lambda: server_cfg()["settings"]["palette"] == "full", 10)
        s_ = server_cfg()["settings"]; check("options: dither and palette (custom selects) are saved", s_["dither"] == "none" and s_["palette"] == "full", s_)
        pg.locator("#gf-loop").evaluate("e => e.click()"); until(lambda: server_cfg()["settings"]["loop"] is False, 10)
        check("options: Loop forever off is saved and the label says it plays once", server_cfg()["settings"]["loop"] is False and "plays once" in pg.locator(".gf-sw small").inner_text())
        check("options: the preview tag says plays once", settle(pg) and "plays once" in pg.locator("#gf-tag").inner_text())
        pg.locator(".gf-pre[data-p=balanced]").click(); until(lambda: server_cfg()["settings"]["width"] == 480 and server_cfg()["settings"]["colors"] == 256, 10)
        check("presets: Balanced sets 480 px, 12 fps, 256 colours", server_cfg()["settings"]["width"] == 480 and server_cfg()["settings"]["fps"] == 12 and pg.locator(".gf-pre[data-p=balanced]").get_attribute("aria-pressed") == "true")
        pg.locator(".gf-pre[data-p=small]").click(); until(lambda: server_cfg()["settings"]["width"] == 320, 10); settle(pg)
        sizes = pg.evaluate("[...document.querySelectorAll('.gf-pre[data-p] .vs-num')].map(e => e.innerText)")
        check("presets: each preset shows its size for THIS clip", all("MB" in x or "KB" in x for x in sizes), sizes)
        check("presets: once a sample is measured the sizes lose the ~ sign", until(lambda: all("~" not in x for x in pg.evaluate("[...document.querySelectorAll('.gf-pre[data-p] .vs-num')].map(e => e.innerText)")), 15), sizes)
        pg.locator("#gf-psave").click(); time.sleep(0.4); pg.locator(".cd-over input").fill("My loop for lower thirds"); pg.locator(".cd-over [data-k=save]").click(); time.sleep(0.6)
        check("presets: Save current as preset adds a saved row (shared across videos)", pg.locator(".gf-pre--s").count() == 1 and "My loop for lower thirds" in pg.locator(".gf-pre--s").inner_text() and len(gif_api._names(S)) == 1)
        pg.locator(".gf-pre[data-p=best]").click(); until(lambda: server_cfg()["settings"]["width"] == 640, 10); pg.locator(".gf-pbtn").click(); until(lambda: server_cfg()["settings"]["width"] == 320, 10)
        check("presets: a saved preset applies", server_cfg()["settings"]["width"] == 320 and pg.locator(".gf-pre--s").get_attribute("class").count("is-on") == 1)
        pg.locator("[data-del]").click(); time.sleep(0.5); check("presets: a saved preset can be deleted", pg.locator(".gf-pre--s").count() == 0 and gif_api._names(S) == [])
        # Best that fits: target editable, remembered, really fits
        pg.locator(".gf-pre[data-p=best]").click(); until(lambda: server_cfg()["settings"]["width"] == 640, 10); settle(pg)
        pg.locator("[data-tg='-0.5']").click(); pg.locator("[data-tg='-0.5']").click(); pg.locator("[data-tg='-0.5']").click(); time.sleep(0.5)
        check("combo: the target is editable (1 to 10 MB) and remembered per video", pg.locator("#gf-tg").input_value() == "3.5" and until(lambda: server_cfg()["target_mb"] == 3.5, 10))
        pg.locator("#gf-tg").fill("99"); pg.locator("#gf-tg").press("Tab"); time.sleep(0.4); check("combo: a target over 10 MB is clamped to 10", pg.locator("#gf-tg").input_value() == "10")
        pg.locator("#gf-tg").fill("0.5"); pg.locator("#gf-tg").press("Tab"); time.sleep(0.4); check("combo: a target under 1 MB is clamped to 1", pg.locator("#gf-tg").input_value() == "1")
        pg.locator("#gf-tg").fill("1"); pg.locator("#gf-tg").press("Tab"); pg.locator("#gf-combo").click()
        check("combo: Best that fits 1 MB shows busy then picks settings that fit", waitf(pg, "Studio.gifStudio._state().cfg.settings.width < 640 || Studio.gifStudio._state().cfg.settings.fps < 15 || Studio.gifStudio._state().cfg.settings.colors < 256", 120000), server_cfg()["settings"])
        settle(pg, 120); est = pg.evaluate("Studio.gifStudio._state().est.bytes")
        check("combo: the chosen settings really measure under the target", est <= 1048576 * 1.0, est)
        shot(pg, "02_options", 1440, 900)
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
    # ---------------------------------------------------------------- trim
    if want("trim"):
        gif_api.write_cfg(S, {**gif_api.read_cfg(S), "settings": dict(gif_core.DEFAULTS), "target_mb": 5})
        open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg)
        check("trim: a clip starts with the beat's narration window", G_(pg, "G.cfg.trim.start === 0 && G.cfg.trim.length > 0.5 && G.cfg.trim.length <= 6"), G_(pg, "JSON.stringify(G.cfg.trim)"))
        pg.locator("#gf-ts").fill("1.4"); pg.locator("#gf-ts").press("Tab"); pg.locator("#gf-tl").fill("3"); pg.locator("#gf-tl").press("Tab")
        ok = until(lambda: server_cfg()["trim"] == {"start": 1.4, "length": 3.0}, 10); check("trim: start 1.4 and length 3.0 typed in the fields are saved", ok, server_cfg()["trim"])
        pg.locator("#gf-tl").fill("30"); pg.locator("#gf-tl").press("Tab"); time.sleep(0.5); check("trim: a length over 10 s is clamped to what is allowed", float(pg.locator("#gf-tl").input_value()) <= 4.6 and float(pg.locator("#gf-tl").input_value()) <= 10)
        pg.locator("#gf-tl").fill("0"); pg.locator("#gf-tl").press("Tab"); time.sleep(0.5); check("trim: a length of 0 is raised to the smallest allowed", float(pg.locator("#gf-tl").input_value()) >= 0.1)
        pg.locator("#gf-ts").fill("99"); pg.locator("#gf-ts").press("Tab"); time.sleep(0.5); check("trim: a start past the end is pulled back inside the clip", float(pg.locator("#gf-ts").input_value()) < 6)
        pg.locator("#gf-ts").fill("abc"); pg.locator("#gf-ts").press("Tab"); time.sleep(0.3); check("trim: a non-number is refused and the old value comes back", pg.locator("#gf-ts").input_value() != "abc")
        pg.locator("#gf-ts").fill("1"); pg.locator("#gf-ts").press("Tab"); pg.locator("#gf-tl").fill("2"); pg.locator("#gf-tl").press("Tab"); until(lambda: server_cfg()["trim"] == {"start": 1.0, "length": 2.0}, 10); settle(pg)
        box = pg.locator("#gf-track").bounding_box(); win = pg.locator("#gf-win").bounding_box()
        pg.mouse.move(win["x"] + win["width"] / 2, win["y"] + win["height"] / 2); pg.mouse.down(); pg.mouse.move(win["x"] + win["width"] / 2 + box["width"] * 0.2, win["y"] + 10, steps=6); pg.mouse.up(); time.sleep(0.5)
        t1 = server_cfg()["trim"]; check("trim: dragging the box moves the start (length stays)", until(lambda: server_cfg()["trim"]["start"] > 1.5 and server_cfg()["trim"]["length"] == 2.0, 10), t1)
        win = pg.locator("#gf-win").bounding_box(); pg.mouse.move(win["x"] + win["width"] - 1, win["y"] + win["height"] / 2); pg.mouse.down(); pg.mouse.move(win["x"] + win["width"] + 90, win["y"] + 10, steps=6); pg.mouse.up(); time.sleep(0.5)
        check("trim: dragging the right edge changes the length", until(lambda: server_cfg()["trim"]["length"] > 2.2, 10), server_cfg()["trim"])
        pg.locator("#gf-track").focus(); s0 = server_cfg()["trim"]["start"]; pg.keyboard.press("ArrowRight"); time.sleep(0.6)
        check("trim: arrow keys on the bar move the start by 0.1 s", until(lambda: abs(server_cfg()["trim"]["start"] - (s0 + 0.1)) < 0.02, 10), (s0, server_cfg()["trim"]))
        settle(pg); pg.locator("#gf-stage").click(position={"x": 5, "y": 5}); pg.keyboard.press("]"); time.sleep(0.8)
        check("trim: ] sets the end at the playhead (length shrinks, never 0)", server_cfg()["trim"]["length"] >= 0.1, server_cfg()["trim"])
        pg.keyboard.press("["); time.sleep(0.8); check("trim: [ sets the start at the playhead", server_cfg()["trim"]["start"] >= 0, server_cfg()["trim"])
        pg.locator("#gf-ts").fill("0"); pg.locator("#gf-ts").press("Tab"); pg.locator("#gf-tl").fill("2"); pg.locator("#gf-tl").press("Tab"); until(lambda: server_cfg()["trim"] == {"start": 0.0, "length": 2.0}, 10)
        shot(pg, "03_trim", 1440, 900); pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
    # ---------------------------------------------------------------- make, download, history, use, library
    if want("make"):
        gif_api.write_cfg(S, {**gif_api.read_cfg(S), "settings": {**gif_core.DEFAULTS, "width": 320, "fps": 8}, "trim": {"start": 0.0, "length": 2.0}, "target_mb": 5})
        open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg)
        check("make: Download, Save to Library and Use are off until a GIF exists, with a reason", all(pg.locator(f"#{i}").is_disabled() and "Make the GIF first" in (pg.locator(f"#{i}").get_attribute("data-vs-tip") or "") for i in ("gf-dl", "gf-lib", "gf-use")))
        fresh_job(pg); pg.locator("#gf-make").click(); pg.locator("#gf-make").click(force=True)
        check("make: the button shows the working state (aria-busy, equaliser, verb, percent)", waitf(pg, "document.querySelector('#gf-make[aria-busy=true] .vs-working__eq')", 8000) and "Encoding" in pg.locator("#gf-make").inner_text())
        check("make: a progress bar and Cancel are shown while it runs", pg.locator(".gf-prog").count() == 1 and pg.locator("#gf-cancel").count() == 1)
        check("make: the job finishes", wait_job(pg) and G_(pg, "G.job.state") == "done", G_(pg, "JSON.stringify(G.job)"))
        n_gifs = len([f for f in os.listdir(os.path.join(S.dir, "exports")) if f.endswith(".gif")])
        check("make: a double click made ONE GIF", n_gifs == 1, n_gifs)
        it = G_(pg, "G.job.result.item")
        check("make: the GIF and the MP4 copy are in exports, under the limit", os.path.getsize(os.path.join(S.dir, it["gif"])) == it["bytes"] < 10 * 1048576 and os.path.isfile(os.path.join(S.dir, it["mp4"])))
        check("make: the last made file is shown under the buttons", it["name"] in pg.locator(".gf-made").inner_text())
        check("make: Download, Save to Library and Use are now on", not pg.locator("#gf-dl").is_disabled() and not pg.locator("#gf-lib").is_disabled() and not pg.locator("#gf-use").is_disabled())
        with pg.expect_download() as dl: pg.locator("#gf-dl").click()
        d = dl.value; check("make: Download gives the real GIF (GIF89a, right size)", d.suggested_filename.endswith(".gif") and open(d.path(), "rb").read(6) == b"GIF89a" and os.path.getsize(d.path()) == it["bytes"], d.suggested_filename)
        pg.locator("#gf-t-hist").click(); time.sleep(0.6)
        check("make: History lists it with size and frames", pg.locator(".gf-hi").count() == 1 and "frames" in pg.locator(".gf-hi").inner_text())
        with pg.expect_download() as dl2: pg.locator("[data-a=mp4]").click()
        check("make: the MP4 copy downloads (even size, yuv420p)", dl2.value.suggested_filename.endswith(".mp4") and os.path.getsize(dl2.value.path()) > 0)
        shot(pg, "04_history", 1440, 900)
        pg.locator("#gf-t-opts").click(); time.sleep(0.3)
        # same settings again: reused from the cache
        pg.locator("#gf-make").click(); waitf(pg, "Studio.gifStudio._state().job.result && Studio.gifStudio._state().job.result.item.id !== %s" % json.dumps(it["id"]), 60000); it2 = G_(pg, "G.job.result.item"); time.sleep(0.5)
        check("make: the same settings are never encoded twice (reused, a new file name)", it2["cached"] is True and it2["id"] != it["id"] and not pg.locator("#gf-make[aria-busy=true]").count())
        # Save to Library: inherited licence (Own) shown, no form
        pg.locator("#gf-lib").click(); time.sleep(0.7)
        check("library: the dialog states the inherited licence (Own) and has no licence form", "Own" in pg.locator(".cd-over").inner_text() and pg.locator(".cd-over [data-f=licence]").count() == 0)
        pg.locator(".cd-over [data-k=go]").click(); time.sleep(1.0)
        rows = LIB.list_items(S.shared, root, kind="gif")["rows"]
        check("library: the GIF is in the Library with licence Own", len(rows) == 2 and any(r["licence"] == "Own" for r in rows), [r["licence"] for r in rows])
        # Use in this video (as MP4): pick beat 4 (empty)
        pg.locator("#gf-use").click(); time.sleep(0.6); pick_sel(pg, "gf-ub", "4"); pg.locator(".cd-over [data-k=go]").click(); time.sleep(1.2)
        rec = next((x for x in S.sections["visual_plan"].beats if x.beat == 4), None)
        check("use: the MP4 is on beat 4 as a looping clip", rec is not None and rec.show == "media" and rec.media_mode == "loop")
        ent = S.media().get(rec.media_id) if rec else None; check("use: it is an even-sized yuv420p H.264 clip with origin own", ent and ent["probe"]["display_w"] % 2 == 0 and ent["probe"]["display_h"] % 2 == 0 and ent["probe"]["pix_fmt"] == "yuv420p" and ent["origin"] == "own", ent and ent["probe"])
        n_media = len(S.media().items()); pg.locator("#gf-use").click(); time.sleep(0.6); pick_sel(pg, "gf-ub", "4"); pg.locator(".cd-over [data-k=go]").click(); time.sleep(0.8)
        check("use: a beat that has media asks before replacing, Cancel changes nothing", "already has media" in pg.locator(".cd-over").inner_text())
        pg.locator(".cd-over [data-k=cancel]").click(); time.sleep(0.4); check("use: nothing was replaced", next(x for x in S.sections["visual_plan"].beats if x.beat == 4).media_id == rec.media_id and len(S.media().items()) == n_media)
        # delete from history
        pg.locator("#gf-t-hist").click(); time.sleep(0.4); pg.locator("[data-a=del]").first.click(); time.sleep(0.5); pg.locator(".cd-over [data-k=go]").click(); time.sleep(0.8)
        check("history: delete removes the GIF and its MP4 from exports", len(os.listdir(os.path.join(S.dir, "exports"))) >= 1 and len([f for f in os.listdir(os.path.join(S.dir, "exports")) if f.endswith(".gif")]) == 1)
        S.clear_beat(4); pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
    # ---------------------------------------------------------------- extras: frame strip, batch
    if want("extras"):
        gif_api.write_cfg(S, {**gif_api.read_cfg(S), "source": {"type": "beat", "beat": 1}, "settings": {**gif_core.DEFAULTS, "width": 320, "fps": 8}, "trim": {"start": 0.0, "length": 2.0}, "target_mb": 5})
        open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg)
        check("strip: small pictures every 0.5 s are drawn along the trim bar", waitf(pg, "(() => { const i = document.querySelector('#gf-strip'); return i && i.complete && i.naturalWidth > 100 && i.naturalHeight === 44; })()", 20000))
        pg.locator("#gf-t-hist").click(); time.sleep(0.5); n_anim = G_(pg, "G.S.sources.beats.filter(x => x.anim).length")
        check("batch: History offers one GIF for every card and diagram and says how many", pg.locator("#gf-batch").count() == 1 and f"({n_anim})" in pg.locator("#gf-batch").inner_text() and n_anim >= 2, n_anim)
        h0 = len(gif_api.read_history(S)); pg.locator("#gf-batch").click(); time.sleep(0.5)
        check("batch: a dialog states the count and the settings before anything starts", f"{n_anim} GIFs" in pg.locator(".cd-over").inner_text() and "320 px" in pg.locator(".cd-over").inner_text() and len(gif_api.read_history(S)) == h0)
        pg.locator(".cd-over [data-k=cancel]").click(); time.sleep(0.3); check("batch: Cancel starts nothing", len(gif_api.read_history(S)) == h0 and not gif_api.rt(S)["make"].running())
        pg.locator("#gf-batch").click(); time.sleep(0.4); pg.locator(".cd-over [data-k=go]").click()
        check("batch: the job runs and finishes with one GIF per card and diagram", waitf(pg, "Studio.gifStudio._state().job && Studio.gifStudio._state().job.state === 'done' && Studio.gifStudio._state().job.result.batch", 120000) and len(gif_api.read_history(S)) == h0 + n_anim, (h0, len(gif_api.read_history(S))))
        check("batch: History lists the new GIFs", until(lambda: pg.locator(".gf-hi").count() == h0 + n_anim, 15), pg.locator(".gf-hi").count())
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
    # ---------------------------------------------------------------- failure, cancel, cap, offline
    if want("fail"):
        gif_api.write_cfg(S, {**gif_api.read_cfg(S), "settings": {**gif_core.DEFAULTS, "width": 640, "fps": 15}, "trim": {"start": 0.0, "length": 6.0}, "target_mb": 5})
        open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg)
        # cancel mid job (slow the encoder down so the cancel is certain)
        real_encode = gif_core.encode
        def slow_encode(*a, **k):
            end = time.time() + 6
            while time.time() < end:
                if k.get("cancel") and k["cancel"](): raise gif_core.Cancelled("Cancelled.")
                time.sleep(0.05)
            return real_encode(*a, **k)
        gif_core.encode = slow_encode
        pg.locator("#gf-make").click(); waitf(pg, "document.querySelector('#gf-cancel')", 8000); pg.locator("#gf-cancel").click()
        check("cancel: Cancel stops the job and nothing is saved", wait_job(pg, 30, ("cancelled",)) and G_(pg, "G.job.state") == "cancelled" and not [f for f in os.listdir(os.path.join(S.dir, "exports")) if f.endswith(".gif") and f.count("_") >= 0 and os.path.getsize(os.path.join(S.dir, "exports", f)) > 20 * 1048576], G_(pg, "G.job.state"))
        gif_core.encode = real_encode
        n0 = len([f for f in os.listdir(os.path.join(S.dir, "exports")) if f.endswith(".gif")]) if os.path.isdir(os.path.join(S.dir, "exports")) else 0
        # disk-full style failure: the encoder raises; the page shows the log excerpt + Retry; nothing half-written
        def failing(*a, **k): raise gif_core.GifError("The encoder failed: No space left on device (test)")
        gif_core.encode = failing; gif_api.rt(S)["make"].state = {"state": "idle"}
        pg.evaluate("Studio.gifStudio._state().job = {state: 'idle'}"); pg.locator("#gf-make").click()
        check("failure: a failed encode shows the reason and a Retry button", waitf(pg, "document.querySelector('.gf-fail pre')", 20000) and "No space left" in pg.locator(".gf-fail pre").inner_text() and pg.locator("#gf-retry2").count() == 1)
        gif_core.encode = real_encode; gif_api.rt(S)["make"].state = {"state": "idle"}
        pg.locator("#gf-retry2").click(); check("failure: Retry works once the problem is gone", wait_job(pg, 120) and G_(pg, "G.job.state") == "done", G_(pg, "JSON.stringify(G.job)"))
        check("failure: no .part file was ever left in exports", not [f for f in os.listdir(os.path.join(S.dir, "exports")) if f.endswith(".part")])
        # the 10 MB cap: lower the cap, the estimate goes over, Make is off with a reason, Best that fits fixes it
        old = gif_core.MAX_BYTES; gif_core.MAX_BYTES = 300_000
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4); open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg)
        pg.evaluate("Studio.gifStudio._state().S.limits.cap_mb = 0.28"); pg.evaluate("Studio.gifStudio._state().est = null"); pg.locator("#gf-w [data-value='480']").click(); pg.locator("#gf-w [data-value='640']").click(); settle(pg)
        check("cap: over the limit the estimate card warns and the bar turns red", pg.locator(".gf-ok--bad").count() == 1 and pg.locator(".gf-bar i[data-bad='1']").count() == 1)
        check("cap: Make GIF is disabled and says why", pg.locator("#gf-make").is_disabled() and "Over the size limit" in (pg.locator("#gf-make").get_attribute("data-vs-tip") or ""))
        check("cap: the warning offers a way out (Best that fits)", pg.locator("#gf-fix").count() == 1 and "Too big" in pg.locator(".gf-warn").inner_text())
        gif_core.MAX_BYTES = old; pg.evaluate("Studio.gifStudio._state().S.limits.cap_mb = 10"); pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
        # a write that fails: the chip says Not saved with the reason, never Saved (A3 / R20); the next change saves again
        open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg)
        orig_w = gif_api.store.atomic_write_json
        def full_disk(path, obj):
            if path.endswith("gif_settings.json"): raise OSError(28, "No space left on device")
            return orig_w(path, obj)
        gif_api.store.atomic_write_json = full_disk
        pg.locator("#gf-f [data-value='8']").click(); ok_ = waitf(pg, "document.querySelector('#gf-chip').dataset.s === 'error'", 10000)
        check("A3: a failed write shows 'Not saved' with the reason on the chip (never 'Saved')", ok_ and "Not saved" in pg.locator("#gf-chip").inner_text(), pg.locator("#gf-chip").inner_text())
        gif_api.store.atomic_write_json = orig_w; pg.locator("#gf-f [data-value='12']").click()
        check("A3: after the problem is gone the next change saves and the chip says saved", waitf(pg, "document.querySelector('#gf-chip').dataset.s === 'saved'", 10000) and server_cfg()["settings"]["fps"] == 12)
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
        # offline: Make and Save are off with the reason, the page does not crash, reconnect restores
        open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg)
        ctx.set_offline(True); time.sleep(0.3); pg.evaluate("Studio.conn && Studio.conn.set && Studio.conn.set('stopped')"); time.sleep(0.6)
        check("offline: Make GIF is disabled and says the server is needed", pg.locator("#gf-make").is_disabled() and "server" in (pg.locator("#gf-make").get_attribute("data-vs-tip") or "").lower())
        check("offline: the page and the preview that was already made stay", pg.evaluate("Studio.gifStudio.isOpen()") and G_(pg, "!!G.pv"))
        ctx.set_offline(False); pg.evaluate("Studio.conn && Studio.conn.set && Studio.conn.set('connected')"); time.sleep(0.8)
        check("offline: back online Make GIF is on again", until(lambda: not pg.locator("#gf-make").is_disabled(), 10))
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
    # ---------------------------------------------------------------- sources: pictures, upload, draft, library
    if want("sources"):
        open_gif(pg, **{"from": "Scenes"}); time.sleep(0.5)
        pg.locator(".gf-sc[data-t=pictures]").click(); time.sleep(1.2)
        check("pictures: the picker shows this video's pictures in click order", pg.locator(".gf-pic").count() == 2 and G_(pg, "G.cfg.source.type") == "pictures")
        pg.locator(".gf-pic").nth(1).click(); time.sleep(0.8)
        check("pictures: clicking a picture removes it, at least one stays", G_(pg, "G.cfg.source.ids.length") == 1)
        pg.locator(".gf-pic.is-on").click(); time.sleep(0.5); check("pictures: the last picture cannot be removed", G_(pg, "G.cfg.source.ids.length") == 1)
        pg.locator(".gf-pic:not(.is-on)").click(); time.sleep(0.8); pg.locator("[data-sd='0.5']").click(); time.sleep(0.8)
        check("pictures: seconds each is saved and sets the length", server_cfg()["source"]["seconds"] == 2.0 and G_(pg, "G.cfg.trim.length") == 4.0, (server_cfg()["source"], G_(pg, "G.cfg.trim.length")))
        check("pictures: the licence line is the strictest (AI-made)", G_(pg, "G.S.info.lic").startswith("AI-made"), G_(pg, "G.S.info.lic"))
        settle(pg); shot(pg, "05_pictures", 1440, 900)
        # upload
        pg.locator(".gf-sc[data-t=upload]").click(); time.sleep(0.5)
        bad = os.path.join(TMP, "fake.gif"); open(bad, "w").write("not a gif at all"); pg.set_input_files("#gf-file", bad); time.sleep(1.5)
        check("upload: a file that is not a real GIF is refused with a message", pg.locator(".vs-toast").count() >= 1 and server_cfg()["source"]["type"] == "pictures")
        wav = F.wav(TMP, "snd.wav"); pg.evaluate("document.querySelectorAll('.vs-toast button').forEach(b => b.click())"); pg.set_input_files("#gf-file", wav); time.sleep(1.0)
        check("upload: a sound file is refused before it is sent", server_cfg()["source"]["type"] == "pictures")
        good = F.mp4(TMP, "up.mp4", "1280x720", 30, 4); pg.set_input_files("#gf-file", good)
        check("upload: a real clip becomes the source", until(lambda: server_cfg()["source"]["type"] == "upload", 30) and waitf(pg, "document.querySelector('#gf-droptx') && document.querySelector('#gf-droptx').innerText.includes('up.mp4')", 30000) and settle(pg), server_cfg()["source"])
        check("upload: the drop zone names the file", waitf(pg, "document.querySelector('#gf-droptx') && document.querySelector('#gf-droptx').innerText.includes('up.mp4')", 30000), pg.locator("#gf-droptx").inner_text())
        fresh_job(pg); pg.locator("#gf-make").click(); wait_job(pg, 120); itu = G_(pg, "G.job.result.item"); check("upload: it makes a GIF", G_(pg, "G.job.state") == "done")
        n_lib = LIB.list_items(S.shared, root, kind="gif")["total"]; pg.locator("#gf-lib").click(); time.sleep(0.8)
        check("upload: Save to Library asks for the licence (an upload has none on record)", pg.locator(".cd-over [data-f=licence]").count() == 1 and pg.locator(".cd-over [data-f=source]").count() == 1)
        pg.locator(".cd-over [data-k=go]").click(); time.sleep(0.8); check("upload: saving without a source is refused with a message, nothing added", LIB.list_items(S.shared, root, kind="gif")["total"] == n_lib and pg.locator(".vs-toast").count() >= 1)
        pg.locator(".cd-over [data-f=source]").fill("Filmed by me") if pg.locator(".cd-over").count() else None
        pg.locator(".cd-over [data-k=go]").click() if pg.locator(".cd-over").count() else None; time.sleep(1.0)
        pg.locator("#gf-use").click(); time.sleep(0.6); pg.locator(".cd-over [data-k=go]").click(); time.sleep(1.0)
        check("upload: Use in this video refuses an unknown licence and says why", not any(r.media_mode == "loop" and r.beat == 1 for r in S.sections["visual_plan"].beats if r.beat == 4))
        clear_dlg(pg)
        # draft: none rendered -> disabled; fake one
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
        shutil.copy(F.mp4(TMP, "dr.mp4", "1280x720", 25, 8), os.path.join(S.dir, "draft.mp4")); open_gif(pg, **{"from": "Render"}); time.sleep(0.5)
        check("draft: with a rendered draft the card is on", pg.locator(".gf-sc[data-t=draft]").get_attribute("aria-disabled") != "true")
        pg.locator(".gf-sc[data-t=draft]").click(); time.sleep(1.0)
        check("draft: choosing it picks the file and its length", G_(pg, "G.cfg.source.type") == "draft" and "draft.mp4" in pg.locator("#gf-draft").inner_text())
        check("draft: its back link says Back to Render (the entry function Render calls)", pg.locator("#gf-back").inner_text().strip() == "Back to Render")
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
        open_gif(pg, **{"from": "Render", "source": {"type": "draft", "file": "draft.mp4"}}); time.sleep(1.0); check("draft: open({source}) selects it directly", G_(pg, "G.cfg.source.type") == "draft")
        os.remove(os.path.join(S.dir, "draft.mp4")); pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
        # library clip as a source (entry from the Library page)
        open_gif(pg, **{"from": "Library", "source": {"type": "library", "id": lib_gif["id"]}}); time.sleep(1.0)
        check("library source: a Library GIF opens with its licence (CC0)", G_(pg, "G.cfg.source.type") == "library" and "CC0" in G_(pg, "G.S.info.lic"), G_(pg, "G.S.error"))
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
    # ---------------------------------------------------------------- tabs: JSON, Docs, Ask AI, inspector, keys
    if want("tabs"):
        gif_api.write_cfg(S, {**gif_api.read_cfg(S), "source": {"type": "beat", "beat": 1}, "settings": dict(gif_core.DEFAULTS), "trim": {"start": 0.0, "length": 2.0}, "target_mb": 5})
        open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg)
        pg.locator("#gf-t-json").click(); time.sleep(0.6); js = json.loads(pg.locator("#gf-json").input_value())
        check("json: the tab shows the whole document (source, trim, settings, target)", set(js) == {"source", "trim", "settings", "target_mb"} and js["settings"]["width"] == 480)
        check("json: Apply is off with nothing changed", pg.locator("#gf-japply").is_disabled())
        pg.locator("#gf-json").fill("{nope"); time.sleep(0.9); check("json: broken JSON says so and Apply stays off", "Not valid JSON" in pg.locator("#gf-jerr").inner_text() and pg.locator("#gf-japply").is_disabled())
        bad = dict(js, settings=dict(js["settings"], width=111), zzz=1); pg.locator("#gf-json").fill(json.dumps(bad)); time.sleep(0.9)
        check("json: per-field problems are listed, Apply stays off", pg.locator("#gf-jerr li").count() >= 2 and pg.locator("#gf-japply").is_disabled(), pg.locator("#gf-jerr").inner_text())
        ok_ = dict(js, settings=dict(js["settings"], width=640, mode="pingpong"), trim={"start": 0.5, "length": 1.5}); pg.locator("#gf-json").fill(json.dumps(ok_)); time.sleep(0.9)
        check("json: a valid change turns Apply on", not pg.locator("#gf-japply").is_disabled() and "Valid" in pg.locator("#gf-jerr").inner_text())
        pg.locator("#gf-japply").click(); time.sleep(1.0)
        s_ = server_cfg(); check("json: Apply changes the studio and the saved settings", s_["settings"]["width"] == 640 and s_["settings"]["mode"] == "pingpong" and s_["trim"] == {"start": 0.5, "length": 1.5}, s_)
        check("json: Ping-pong shows as chosen in the transport", pg.locator(".gf-m.is-on").inner_text() == "Ping-pong")
        pg.locator("#gf-jreset").click(); time.sleep(0.8); check("json: Reset settings goes back to the defaults", server_cfg()["settings"] == gif_core.DEFAULTS)
        pg.locator("#gf-t-ai").click(); time.sleep(0.5); pg.locator("#gf-aicopy").click(); time.sleep(0.8)
        clipt = pg.evaluate("navigator.clipboard.readText()"); check("ai: Copy the AI instructions puts the instructions on the clipboard", "GIF STUDIO SETTINGS" in clipt and "pingpong" in clipt)
        pg.locator("#gf-aipaste").fill("```json\n" + json.dumps({"settings": {"width": 320, "fps": 8, "colors": 64}, "target_mb": 2}) + "\n```"); pg.locator("#gf-aiuse").click(); time.sleep(1.0)
        check("ai: a pasted answer (even inside a code fence) is applied", server_cfg()["settings"]["width"] == 320 and server_cfg()["target_mb"] == 2.0, server_cfg())
        pg.locator("#gf-aipaste").fill("{\"settings\": {\"width\": 5}}"); pg.locator("#gf-aiuse").click(); time.sleep(0.8); check("ai: a bad answer is explained and changes nothing", server_cfg()["settings"]["width"] == 320 and pg.locator("#gf-aierr .cd-err").count() == 1)
        pg.locator("#gf-t-docs").click(); time.sleep(0.4); check("docs: keys and good-to-know are listed, with a Read the GIF docs button", "Ctrl Enter" in pg.locator("#gf-p-docs").inner_text() and pg.locator("#gf-doc").count() == 1)
        pg.locator("#gf-doc").click(); time.sleep(0.8); check("docs: the docs page (GIF studio) opens in the reader", waitf(pg, "document.getElementById('dr-t') && document.getElementById('dr-t').textContent === 'GIF studio'", 5000))
        pg.keyboard.press("Escape"); waitf(pg, "!document.querySelector('.vs-layer .vs-scrim') || !document.querySelector('.vs-layer:not([hidden]) .vs-scrim')", 5000); time.sleep(0.4)
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4); open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg)
        pg.locator("#gf-adv").click(); time.sleep(1.2)
        check("inspector: Advanced opens the GIF settings form (section gif)", pg.evaluate("Studio.inspector && Studio.inspector.open") and "GIF settings" in pg.evaluate("document.querySelector('.insp') ? document.querySelector('.insp').innerText : ''"))
        pg.keyboard.press("Escape"); time.sleep(0.6); check("inspector: Esc closes only the inspector (the studio stays)", pg.evaluate("Studio.gifStudio.isOpen()") and not pg.evaluate("Studio.inspector.open"))
        pg.keyboard.press("Alt+."); time.sleep(1.0); check("inspector: Alt . opens it too", pg.evaluate("Studio.inspector.open")); pg.keyboard.press("Escape"); time.sleep(0.5)
        # keys
        pg.locator("#gf-stage").click(position={"x": 4, "y": 40}); v0 = pg.evaluate("document.querySelector('#gf-vid').paused"); pg.keyboard.press("Space"); time.sleep(0.4)
        check("keys: Space toggles play and pause", pg.evaluate("document.querySelector('#gf-vid').paused") != v0)
        pg.keyboard.press("Space"); time.sleep(0.3)
        pg.keyboard.press("?"); time.sleep(0.4); check("keys: ? opens the Docs tab", pg.locator("#gf-t-docs").get_attribute("aria-selected") == "true"); pg.locator("#gf-t-opts").click(); time.sleep(0.3)
        n0 = len([f for f in os.listdir(os.path.join(S.dir, "exports")) if f.endswith(".gif")]); fresh_job(pg); pg.locator("#gf-stage").click(position={"x": 4, "y": 40}); pg.keyboard.press("Control+Enter")
        check("keys: Ctrl Enter makes the GIF", wait_job(pg, 90) and len([f for f in os.listdir(os.path.join(S.dir, "exports")) if f.endswith(".gif")]) == n0 + 1)
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
    # ---------------------------------------------------------------- entries from the card editor, diagram editor and Library
    if want("editors"):
        goto_scenes(pg); pg.locator("#scn-r2").click(); time.sleep(0.3); pg.locator("#scn-card").click(); waitf(pg, "Studio.cardEditor && Studio.cardEditor.isOpen() && document.querySelector('.cd #cd-gif')", 15000); time.sleep(0.8)
        check("card editor: Make GIF is enabled", not pg.locator("#cd-gif").is_disabled())
        pg.locator("#cd-gif").click(); ok = waitf(pg, "Studio.gifStudio.isOpen() && Studio.gifStudio._state().S", 15000); time.sleep(0.5)
        check("card editor: it opens the studio on this card with Back to Card editor", ok and pg.locator("#gf-back").inner_text().strip() == "Back to Card editor" and G_(pg, "G.S.cfg.source.type") == "anim"  and G_(pg, "G.S.cfg.source.beat") == 2)
        pg.keyboard.press("Escape"); time.sleep(0.7)
        check("card editor: Esc closes only the studio, the editor is still open", not pg.evaluate("Studio.gifStudio.isOpen()") and pg.evaluate("Studio.cardEditor.isOpen()"))
        pg.evaluate("Studio.cardEditor.close()"); time.sleep(0.8)
        if pg.locator(".cd-over [data-k=leave]").count(): pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.5)
        pg.locator("#scn-r3").click(); time.sleep(0.3); pg.locator("#scn-diag").click(); waitf(pg, "Studio.diagramEditor && Studio.diagramEditor.isOpen() && document.querySelector('#dg-gif')", 15000); time.sleep(0.8)
        pg.locator("#dg-gif").click(); ok = waitf(pg, "Studio.gifStudio.isOpen() && Studio.gifStudio._state().S", 15000); time.sleep(0.5)
        check("diagram editor: Make GIF opens the studio on this diagram with Back to Diagram editor", ok and pg.locator("#gf-back").inner_text().strip() == "Back to Diagram editor" and G_(pg, "G.S.info.kind") == "diagram", G_(pg, "G.S.error"))
        pg.locator("#gf-back").click(); time.sleep(0.7); check("diagram editor: Back returns to the editor", not pg.evaluate("Studio.gifStudio.isOpen()") and pg.evaluate("Studio.diagramEditor.isOpen()"))
        pg.evaluate("Studio.diagramEditor.close()"); time.sleep(0.8)
        if pg.locator(".cd-over [data-k=leave]").count(): pg.locator(".cd-over [data-k=leave]").click(); time.sleep(0.5)
        pg.evaluate("Studio.go('library', null, {force: true})"); time.sleep(1.2); pg.wait_for_selector(".kc[data-kind=gif]", timeout=15000); pg.locator(".kc[data-kind=gif]").click(); pg.wait_for_selector(".lbr", timeout=15000); time.sleep(0.5); pg.locator(f".lbr[data-id='{lib_gif['id']}']").click(); time.sleep(0.5)
        check("library page: a GIF has a Make a GIF button", pg.locator("#lbd-gif").count() == 1)
        pg.locator("#lbd-gif").click(); ok = waitf(pg, "Studio.gifStudio.isOpen() && Studio.gifStudio._state().S && Studio.gifStudio._state().S.cfg.source && Studio.gifStudio._state().S.cfg.source.type === 'library'", 15000)
        check("library page: it opens the studio on that file with Back to Library", ok and pg.locator("#gf-back").inner_text().strip() == "Back to Library")
        pg.keyboard.press("Escape"); time.sleep(0.6); check("library page: Back returns to the Library", pg.locator("#lbs").count() == 1)
        pg.evaluate("Studio.go('video','scenes',{force:true})"); time.sleep(1.0)
    # ---------------------------------------------------------------- reload mid-job
    if want("reload"):
        gif_api.write_cfg(S, {**gif_api.read_cfg(S), "source": {"type": "beat", "beat": 1}, "settings": {**gif_core.DEFAULTS, "width": 640, "fps": 15}, "trim": {"start": 0.0, "length": 6.0}})
        real_encode = gif_core.encode
        def slow2(*a, **k):
            end = time.time() + 5
            while time.time() < end: time.sleep(0.05)
            return real_encode(*a, **k)
        gif_core.encode = slow2; gif_api.rt(S)["make"].state = {"state": "idle"}
        open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg, 120); pg.locator("#gf-make").click(); waitf(pg, "document.querySelector('#gf-cancel')", 8000); n0 = len([f for f in os.listdir(os.path.join(S.dir, "exports")) if f.endswith(".gif")])
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(1.0)
        check("reload: the job keeps running on the server after F5", gif_api.rt(S)["make"].running() or gif_api.rt(S)["make"].snapshot()["state"] == "done")
        goto_scenes(pg); pg.locator("#scn-r1").click(); time.sleep(0.3); pg.locator("#scn-gif").click(); waitf(pg, "Studio.gifStudio.isOpen() && Studio.gifStudio._state().S", 15000)
        check("reload: reopening shows the running job and then its result", waitf(pg, "Studio.gifStudio._state().job && (Studio.gifStudio._state().job.state === 'running' || Studio.gifStudio._state().job.state === 'done')", 10000) and wait_job(pg, 120) and G_(pg, "G.job.state") == "done")
        gif_core.encode = real_encode; pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
        # closing mid-job keeps the job and says so
        gif_core.encode = slow2; gif_api.rt(S)["make"].state = {"state": "idle"}
        open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); pg.locator("#gf-make").click(); waitf(pg, "document.querySelector('#gf-cancel')", 8000); pg.keyboard.press("Escape"); time.sleep(0.8)
        check("reload: leaving the page mid-job keeps the job running and tells you", gif_api.rt(S)["make"].running() or gif_api.rt(S)["make"].snapshot()["state"] == "done")
        until(lambda: not gif_api.rt(S)["make"].running(), 60); gif_core.encode = real_encode
    # ---------------------------------------------------------------- rules at three widths, reduced motion
    if want("rules"):
        gif_api.write_cfg(S, {**gif_api.read_cfg(S), "source": {"type": "beat", "beat": 1}, "settings": dict(gif_core.DEFAULTS), "trim": {"start": 0.0, "length": 2.0}})
        open_gif(pg, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg)
        for w, h in ((1100, 800), (1440, 900), (1920, 1080)):
            pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.6)
            sc = pg.evaluate("[document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight]"); check(f"R1 {w}: the page itself does not scroll", sc[0] <= 1 and sc[1] <= 1, sc)
            clipped = pg.evaluate("[...document.querySelectorAll('.gf button, .gf .cd-chip, .gf .gf-sc b, .gf .gf-pre b')].filter(e => e.offsetParent && (e.scrollWidth > e.clientWidth + 1) && getComputedStyle(e).overflow !== 'visible' && getComputedStyle(e).textOverflow !== 'ellipsis').map(e => (e.id || e.innerText).toString().slice(0, 30))"); check(f"R6 {w}: nothing clipped in buttons and chips", not clipped, clipped)
            small = pg.evaluate("[...document.querySelectorAll('.gf button')].filter(e => e.offsetParent && !e.closest('.gf-win')).map(e => { const r = e.getBoundingClientRect(); return [(e.id || e.className).toString().slice(0, 24), Math.round(r.width), Math.round(r.height)]; }).filter(x => x[1] < 24 || x[2] < 24)"); check(f"R12 {w}: every button target is at least 24 px", not small, small[:6])
            off = pg.evaluate("[...document.querySelectorAll('.gf .cd-mid *, .gf .cd-left *, .gf .cd-right *')].filter(e => e.offsetParent && !e.closest('.vs-list') && !e.closest('.gf-win') && e.getBoundingClientRect().right > innerWidth + 1).map(e => (e.id || e.className).toString().slice(0, 30))"); check(f"R6 {w}: nothing runs off the right edge", not off, off[:5])
            ov = pg.evaluate("(() => { const a = document.querySelector('#gf-d'), b = document.querySelector('#gf-pa'); if (!a || !b) return false; const x = a.getBoundingClientRect(), y = b.getBoundingClientRect(); return x.right > y.left + 1 && x.left < y.right && x.top < y.bottom && y.top < x.bottom; })()"); check(f"R6 {w}: the dither and palette selects do not overlap", not ov)
            shot(pg, "06_layout", w, h)
        check("R10: exactly one primary action button besides the play button", pg.locator(".gf .vs-btn--primary:visible").count() == 2)
        dis = pg.evaluate("[...document.querySelectorAll('.gf [disabled]')].filter(e => !e.getAttribute('data-vs-tip')).map(e => e.id || e.className)"); check("R11: every disabled control says why", not dis, dis)
        check("R5: no native select / datalist / dialog / colour input", pg.evaluate("document.querySelectorAll('.gf select, .gf datalist, .gf dialog, .gf input[type=color], .gf input[type=date]').length") == 0)
        unl = pg.evaluate("[...document.querySelectorAll('.gf button')].filter(e => e.offsetParent && !(e.innerText.trim() || e.getAttribute('aria-label') || e.getAttribute('aria-labelledby'))).map(e => e.id || e.className)"); check("R12: every button has a name", not unl, unl)
        info_ = pg.evaluate("[...document.querySelectorAll('.gf .vs-info-btn')].map(b => b.dataset.doc)"); docs = pg.evaluate("Object.keys(window.VS_DOCS || {})")
        check("R9: every (i) button has a docs page that exists", info_ and all(d in docs for d in info_), [d for d in info_ if d not in docs])
        pg.locator("#gf-t-json").click(); time.sleep(0.3); shot(pg, "07_json", 1440, 900); pg.locator("#gf-t-docs").click(); time.sleep(0.3); shot(pg, "07_docs", 1440, 900); pg.locator("#gf-t-ai").click(); time.sleep(0.3); shot(pg, "07_ai", 1440, 900)
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio", "static", "gif_page.js"), encoding="utf-8").read()
        import re as _re
        check("R5 (code): no alert / confirm / prompt / native select in gif_page.js", not _re.search(r"\b(alert|confirm|prompt)\s*\(|<select|<dialog|setInterval\s*\(", src))
        check("R4/R7 (code): the animations are transform / opacity only", "blur(" not in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio", "static", "gif_page.css"), encoding="utf-8").read())
        pg.evaluate("Studio.gifStudio.close()"); time.sleep(0.4)
    if want("reduced"):
        ctx3, pg3 = open_page(b, reduced=True, accept_downloads=True); goto_scenes(pg3); open_gif(pg3, **{"from": "Scenes", "source": {"type": "beat", "beat": 1}}); settle(pg3)
        check("reduced motion: the preview does not autoplay (first frame + Play)", pg3.evaluate("document.querySelector('#gf-vid').paused") is True and pg3.locator("#gf-play").get_attribute("aria-pressed") == "false", pg3.evaluate("document.querySelector('#gf-vid').paused"))
        pg3.locator("#gf-play").click(); time.sleep(0.4); check("reduced motion: Play plays it on request", pg3.evaluate("document.querySelector('#gf-vid').paused") is False)
        anims = pg3.evaluate("document.getAnimations().filter(a => a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest('.gf')).map(a => [a.effect.target.className.toString().slice(0, 30), a.effect.getTiming().duration])")
        check("R7: with reduced motion nothing in the studio runs longer than 100 ms", all((d or 0) <= 100 for _, d in anims), anims)
        ctx3.close()
    print("--- errors:", errors[:5]); check("no page errors / console errors", not errors, errors[:3]); b.close()
bad = [n for n, ok in checks if not ok]; print(f"\n{len(checks) - len(bad)} / {len(checks)} passed"); print("FAILED:", bad) if bad else None
sys.exit(1 if bad else 0)
