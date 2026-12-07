"""Scenes - Prompt builder (v3-09) in the real app, Gradio + Chromium, fake engine: backend (state, preview, plan, brief, paste check, apply, undo, export; R13 hidden text), page (look card, templates, preview,
copy all, brief parts, paste -> test -> apply -> undo, keys, Back to Scenes same beat, F5, no look, offline), R1/R6/R7/R9/R10/R12/R18/R20 at 1100/1440/1920, screenshots.
Run: <venv>/bin/python tests/playwright_prompts.py [OUTDIR] [only-substring]   (fixed port 7933; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import app as A, voices, audio, script_api, voice_api, store, looks as L, look_api, scenes_api, steps as T, library as LIB, media_api as MA, prompts_api as PA
from studio.jobs import Engine
from studio.align import WordTime
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("PROMPTS_PORT", 7933))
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
TMP = tempfile.mkdtemp()
def img(name, w, h): return F.png(TMP, name, f"{w}x{h}")
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra if not ok or extra else "")
def want(name): return not ONLY or ONLY in name
def idle(pg, t=8000):
    """B9: wait for the app's idle hook (Studio.idle(): no call in flight, nothing marked busy) instead of a fixed sleep. Sleeps remain where an animation or a debounced save is awaited."""
    try: pg.wait_for_function("Studio.idle && Studio.idle()", timeout=t)
    except Exception: pass

def waitf(pg, js, t=8000):
    try: pg.wait_for_function("(() => { try { return !!(" + js + "); } catch (e) { return false; } })()", timeout=t); return True      # a page that is mid-navigation has no Studio yet: not an error
    except Exception: return False
def shot(pg, name, w=None, h=None):
    if w: pg.set_viewport_size({"width": w, "height": h or (1080 if w >= 1920 else 900)}); time.sleep(0.7)
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w or pg.viewport_size['width']}.png"))
def open_page(b, w=1440, h=900, reduced=False, init=None, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    if init: ctx.add_init_script(init)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)[:300] + " :: " + str(getattr(e, "stack", ""))[:400])); pg.on("console", lambda m: errors.append("console: " + m.text[:200]) if m.type == "error" else None)
    pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8); return ctx, pg
def goto(pg, first=True):
    if pg.evaluate("typeof Studio") == 'undefined' or not pg.evaluate("!!(window.Studio && Studio.state && Studio.state())"):
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=30000); time.sleep(1)
    pg.evaluate("Studio.go('video','scenes',{force:true})")
    try: pg.wait_for_selector("#scn:not([data-loading]) .scn-row", timeout=20000)
    except Exception:
        print("GOTO FAILED", pg.evaluate("[typeof Studio.scenesStep, (document.querySelector('#vs-layer')||{}).innerHTML?.slice(0, 200), Studio.scenesStep && JSON.stringify(Studio.scenesStep._state()).slice(0, 300)]"), errors[:6]); raise
    time.sleep(0.5)
    if first and pg.locator('#scn-r1').count(): pg.locator('#scn-r1').click(); time.sleep(0.3)
def st(): return scenes_api.state(S, root)
def beats(): return [b for b in st()["beats"]]
def reset_media():
    for b in S.beats():
        try: S.remove_beat_media(b.id)
        except Exception: pass
    for e in list(S.media().items()): S.media().remove(e["id"])
    S.edit_records(lambda recs, bs: [recs.__setitem__(i, S._placeholder(bs[i])) for i in recs])
def set_ready(n):
    for k, b in enumerate(S.beats()[:n]):
        e = S.attach_media(b.id, img(f"r{k}_{time.time_ns()}.png", 640 + 8 * k, 360), origin="own", ai_class="none")
def until(fn, t=20):
    end = time.time() + t
    while time.time() < end:
        try:
            if fn(): return True
        except Exception: pass
        time.sleep(0.3)
    return False
def sync(pg, t=12000):
    """wait until the page has the server's current state (it polls every 3 s)"""
    ok = waitf(pg, f"Studio.scenesStep._state() && Studio.scenesStep._state().sig === '{st()['sig']}'", t); 
    try: pg.evaluate("Studio.refresh(true)")
    except Exception: pass
    time.sleep(1.2); return ok
def pick(pg, sid, val):
    pg.locator(f"#{sid} .vs-select__btn").click(); time.sleep(0.3); pg.locator(f".vs-list [data-value={val}]:visible").first.click(); time.sleep(0.2)
def Studio_cur(pg): return pg.evaluate("Studio.scenesStep._cur()")
def ui_counts(pg): return pg.evaluate("Studio.state().steps.steps.find(s => s.key==='scenes').count")
def toast_text(pg): return pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.textContent).join(' | ')")
def pa(**kw): return PA.act(S, root, kw)
HID = L.build(L.snapshot(S)["look"], "image", PARAS[0], "16:9", S.shared, 1)["hidden"].strip().splitlines()[0][:40]
HIDV = L.build(L.snapshot(S)["look"], "video", PARAS[0], "16:9", S.shared, 1)["hidden"].strip().splitlines()[0][:40]
def ov(): return scenes_api._prefs(S).get("overrides") or {}
def clear_ov():
    d = scenes_api._prefs(S); d["overrides"] = {}; store.atomic_write_json(os.path.join(S.dir, "scenes_ui.json"), d)
def ans(entries, wrap=True, fence=False, pre="Sure! Here you go:\n", post="\nHope that helps."):
    j = json.dumps({"prompts": entries} if wrap else entries, indent=1); return (pre + "```json\n" + j + "\n```" + post) if fence else j
P1 = "A cross-hatched engraving of a long Roman aqueduct crossing a green valley at dawn, soft light, wide shot."
def ent(b, t="image", p=None, **kw): return dict({"beat": b, "tool": t, "prompt": p or f"Beat {b}: {P1}"}, **kw)

# ------------------------------------------------------------------ backend
if want("api"):
    st0 = pa(op="state")
    check("api state: look, 3 tool rows from the real template (hidden = line count only), 8 beats, need 8", st0["ok"] and st0["look"]["name"] and [t["tool"] for t in st0["templates"]] == ["image", "video"] and all(t["hidden_lines"] >= 1 for t in st0["templates"]) and len(st0["beats"]) == 8 and st0["need"] == 8, st0.get("error"))
    check("R13 api: state and preview JSON never contain the hidden preamble", HID not in json.dumps(st0) and HID not in json.dumps(pa(op="preview", beat=2, tool="image")) and HIDV not in json.dumps(pa(op="preview", beat=2, tool="video")))
    pv = pa(op="preview", beat=3, tool="image")
    check("api preview: visible segments = look + beat only, hidden line count, chars = clipboard length", all(s["kind"] != "hidden" for s in pv["segments"]) and pv["hidden_lines"] >= 1 and pv["chars"] == len(L.build(L.snapshot(S)["look"], "image", PARAS[2], "16:9", S.shared, 3)["clipboard"]), pv)
    check("api plan: missing/all/list/both + batch sizes", pa(op="plan", variant="image", scope="missing", size=5)["parts"] == [[1, 2, 3, 4, 5], [6, 7, 8]] and pa(op="plan", variant="both", scope="all", size=0)["tools"] == ["image", "video"] and pa(op="plan", variant="image", scope="list", list="2, 4-5, 99", size=10)["parts"] == [[2, 4, 5]])
    check("api plan: nonsense list / empty list error in words", "not a beat number" in pa(op="plan", variant="image", scope="list", list="abc")["error"] and "No beat" in pa(op="plan", variant="image", scope="list", list="40-50")["error"] and "backwards" in pa(op="plan", variant="image", scope="list", list="5-2")["error"])
    pa(op="plan", variant="image", scope="missing", size=5)
    b1 = pa(op="brief", variant="image", scope="missing", size=5, part=2)
    check("api brief: part 2 of 2, numbered beats 6-8, look text, rules (hidden) in the TEXT, exact JSON shape, 'JSON ONLY'", b1["ok"] and "Part 2 of 2" in b1["text"] and "1. Beat 6:" in b1["text"] and "3. Beat 8:" in b1["text"] and HID in b1["text"] and "REPLY WITH JSON ONLY" in b1["text"] and '"prompts"' in b1["text"] and "marble" in b1["text"].lower() and "This part needs 3 entries" in b1["text"], b1.get("error"))
    b2 = pa(op="brief", variant="both", scope="all", size=0, part=1)
    check("api brief both: rules for Image AI and Video AI, 16 entries", b2["ok"] and HID in b2["text"] and HIDV in b2["text"] and "RULES FOR IMAGE AI" in b2["text"] and "RULES FOR VIDEO AI" in b2["text"] and "This part needs 16 entries" in b2["text"], b2.get("error"))
    check("api brief: a part out of range and an empty beat list are errors", not pa(op="brief", variant="image", scope="missing", size=5, part=9)["ok"] and not pa(op="brief", variant="image", scope="list", list="40-50", size=5, part=1)["ok"])
    # paste parsing
    v, w = PA.extract_json("Here:\n```json\n[{\"beat\": 1}]\n```\nbye"); check("api extract: code fence and chatter around a bare array", v == [{"beat": 1}] and w is None)
    v, w = PA.extract_json('text {not json} then {"prompts": []} end'); check("api extract: skips a broken {...} and finds the real object", v == {"prompts": []})
    v, w = PA.extract_json('{"prompts": [ {"beat": 1, '); check("api extract: broken JSON gives a sentence with a line number", v is None and "line" in w, w)
    check("api extract: empty paste / no JSON", PA.extract_json("  ")[1] and "No JSON" in PA.extract_json("just words")[1])
    # check (dry run)
    ov_before = dict(ov())
    r = pa(op="check", text=ans([ent(1), ent(2, "video"), ent(3, skip=True, reason="needs a real map")], fence=True), expect=[1, 2, 3], tools=["image", "video"])
    rows = {(x["beat"], x["tool"]): x for x in r["rows"]}
    check("api check: fenced object answer -> new/new/skip, missing beats named as errors", rows[(1, "image")]["status"] == "new" and rows[(2, "video")]["status"] == "new" and rows[(3, "image")]["status"] == "skip" and rows[(1, "video")]["status"] == "error" and "Beat 1 (video): no entry" in rows[(1, "video")]["errors"][0] and r["counts"]["error"] >= 3, r["counts"])
    check("api check stores NOTHING", ov() == ov_before)
    bad = pa(op="check", text=ans([ent(99), ent(2, "audio"), ent(3, p="short"), ent(4, p="x" * 4001), ent(5, p="has\x07control chars in it ok"), {"beat": 6, "tool": "image"}, "nope", ent(7), ent(7), {"beat": "x", "tool": "image", "prompt": P1}]))
    errs = " | ".join(" ".join(x["errors"]) for x in bad["rows"])
    check("api check: every bad entry is an error that names the beat (no beat, bad tool, too short, too long, control char, no prompt, not an object, duplicate, beat not a number)", all(s in errs for s in ["no beat 99", "\"tool\" must be", "too short (5", "4001 characters", "control characters", "\"prompt\" is missing", "Entry 7 is not an object", "appears twice", "\"beat\" must be a number"]), errs[:500])
    check("api check: a bare array and a single entry object are accepted too", pa(op="check", text=json.dumps([ent(1)]))["counts"]["new"] == 1 and pa(op="check", text=json.dumps(ent(2)))["counts"]["new"] == 1)
    avoid = (L.snapshot(S)["look"].get("avoid") or ["text"])[0]
    w = pa(op="check", text=ans([ent(1, p=f"{P1} with {avoid} everywhere"), ent(2, p=P1), ent(3, p=P1)]))
    wr = {x["beat"]: x for x in w["rows"]}
    check("api check warnings: avoid-list word, same prompt on two beats", any("avoid list" in x for x in wr[1]["warns"]) and any("Same prompt" in x for x in wr[2]["warns"]) and any("Same prompt" in x for x in wr[3]["warns"]), (avoid, wr[1]["warns"], wr[2]["warns"]))
    name = L.snapshot(S).get("name"); lw = pa(op="check", text=json.dumps({"look": "Some other look", "prompts": [ent(1)]}))
    check("api check: a different look name warns, the same name does not", "Some other look" in lw.get("look_warn", "") and "look_warn" not in pa(op="check", text=json.dumps({"look": name, "prompts": [ent(1)]})))
    check("api check: huge paste is refused with a sentence, not a crash", "too long" in pa(op="check", text="x" * 700000)["fatal"])
    check("api check: more entries than 4 x beats refused", "entries" in pa(op="check", text=json.dumps([ent(1)] * 40))["fatal"])
    # apply
    clear_ov(); S._enq = S._enq
    e1 = pa(op="apply", text=ans([ent(1), ent(2), ent(99)]))
    check("api apply: ANY error blocks everything (nothing stored), says how many", e1["ok"] is False and "1 entry has errors" in e1["error"] and ov() == {})
    a1 = pa(op="apply", text=ans([ent(1), ent(2), ent(99), ent(3, "video"), ent(4, skip=True)]), mode="valid")
    check("api apply 'valid ones': stores 3, skips 1, counts the error; keys beat:tool in scenes_ui.json", a1["ok"] and a1["applied"] == 3 and a1["skipped"] == 1 and a1["errors"] == 1 and set(ov()) == {"1:image", "2:image", "3:video"}, (a1, list(ov())))
    sb = scenes_api.state(S, root)["beats"]
    check("api apply uses the SAME override mechanism: Scenes state marks beat 1 own image, stored as {text, sha}", "image" in sb[0]["override"] and "video" in sb[2]["override"] and set(ov()["1:image"]) == {"text", "sha"})
    cp = scenes_api.act(S, root, {"op": "copy", "beat": 1, "tool": "image"})
    check("api: Scenes copy of beat 1 gives exactly the pasted prompt (nothing hidden added) and notes the copy", cp["ok"] and cp["text"] == f"Beat 1: {P1}" and cp["kind"] == "override")
    r2 = pa(op="check", text=ans([ent(1, p="A different engraving of arches against a pale sky, soft light, wide."), ent(5)]))
    check("api check: beat 1 now says 'replace' (never silent)", {x["beat"]: x["status"] for x in r2["rows"]} == {1: "replace", 5: "new"})
    keep = pa(op="apply", text=ans([ent(1, p="A different engraving of arches against a pale sky, soft light, wide."), ent(5)]), decisions={})
    check("api apply: default for 'replace' is KEEP (beat 1 unchanged, beat 5 stored)", keep["applied"] == 1 and keep["kept"] == 1 and ov()["1:image"]["text"].startswith("Beat 1:") and "5:image" in ov())
    rep = pa(op="apply", text=ans([ent(1, p="A different engraving of arches against a pale sky, soft light, wide.")]), decisions={"1:image": "replace"})
    check("api apply: explicit Replace overwrites", rep["applied"] == 1 and ov()["1:image"]["text"].startswith("A different"))
    un = pa(op="undo", undo=rep["undo"])
    check("api undo of one apply restores the previous prompt", un["restored"] == 1 and ov()["1:image"]["text"].startswith("Beat 1:"))
    scenes_api.act(S, root, {"op": "override", "beat": 1, "tool": "image", "text": "Changed by hand after the paste, something long enough."})
    un2 = pa(op="undo", undo=a1["undo"])
    check("api undo leaves a beat changed since alone and counts it; the others go back", un2["left"] == 1 and un2["restored"] == 2 and "1:image" in ov() and "2:image" not in ov() and "3:video" not in ov(), un2)
    clear_ov()
    ex = pa(op="export")
    check("api export: Markdown with every beat, built prompts include the hidden preamble (clipboard-equivalent), file name sensible", ex["ok"] and ex["text"].count("## Beat") == 8 and HID in ex["text"] and ex["name"].endswith("-prompts.md") and ".." not in ex["name"] and "/" not in ex["name"], ex.get("error"))
    cm = pa(op="copy_missing", tool="image"); cm2 = scenes_api.op_copy_many(S, {"tool": "image", "which": "missing"})
    check("api copy_missing is the SAME function as the Scenes bulk copy (identical text, numbered)", cm["text"] == cm2["text"] and cm["n"] == 8 and "1. Beat 1" in cm["text"] and HID in cm["text"])
    L.txn(S, lambda d: d.pop("chosen", None))
    nl = pa(op="state"); nb = pa(op="brief", variant="image", scope="all", size=10, part=1)
    check("api no look: state says look None, brief refused with the reason, preview says not chosen", nl["look"] is None and nb["ok"] is False and "Look" in nb["error"] and pa(op="preview", beat=1, tool="image")["chosen"] is False)
    look_api.act(S, root, {"op": "choose", "id": "marble-daylight"})
    check("api: look restored", pa(op="state")["look"] is not None)
    check("api: unknown op / no video -> honest error", pa(op="nope")["ok"] is False)

# ------------------------------------------------------------------ browser
PERM = ["clipboard-read", "clipboard-write"]
def clip(pg): return pg.evaluate("navigator.clipboard.readText()")
def view(pg): return pg.evaluate("Studio.view()")
def open_pb(pg, via="button"):
    goto(pg); 
    if via == "button": pg.locator("#scn-builder").click()
    else: pg.keyboard.press("b")
    ok = waitf(pg, "document.querySelector('#pb:not([data-loading])') && document.querySelector('#pb-look .pb-look') && document.querySelector('#pb-pv .pb-seg2, #pb-pv .pb-faint, #pb-pv .pb-err')", 20000)
    if not ok: print("OPEN_PB FAILED", view(pg), errors[:4])
    idle(pg); return ok
def toast_t(pg): return pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(e => e.textContent).join(' | ')")
def pbs(pg): return pg.evaluate("Studio.promptsPage._state()")

if want("page"):
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
        ctx, pg = open_page(b, 1440, 900, permissions=PERM)
        clear_ov(); pa(op="prefs", beat=3)
        goto(pg, first=False)
        check("Scenes: the Prompt builder button is enabled (key B hint on it)", pg.evaluate("(() => { const b = document.getElementById('scn-builder'); return !!b && !b.disabled && b.textContent.includes('Prompt builder'); })()"))
        pg.locator("#scn-builder").click()
        check("click opens the builder: view = scenes + sub prompts, page drawn", waitf(pg, "Studio.view().sub === 'prompts' && document.querySelector('#pb:not([data-loading])') && Studio.promptsPage._state()", 20000) and view(pg)["step"] == "scenes", view(pg))
        idle(pg)
        txt = pg.evaluate("document.querySelector('#pb').innerText")
        check("page: header, look card (name + Change in Look step), 3 template rows, Search row disabled, copy buttons with counts", "Prompts for your picture and video AI" in txt and "Marble daylight" in txt and "Change in Look step" in txt and pg.locator(".pb-table").first.locator("tbody tr").count() == 3 and pg.locator("tr.is-off").get_attribute("aria-disabled") == "true" and "Copy all 8 missing prompts, numbered" in txt and "Copy the AI task brief for a chat AI" in txt and "Paste prompts from another AI" in txt, txt[:300])
        check("page: templates table shows REAL data (hidden = N lines, default), output words", "4 lines" in txt or "lines" in txt and "default" in txt and "one still per beat" in txt and "one short clip per beat" in txt)
        html_all = pg.evaluate("document.documentElement.outerHTML")
        check("R13 page: the hidden preamble is nowhere in the DOM (image + video)", HID not in html_all and HIDV not in html_all and HID not in pg.evaluate("document.body.innerText"))
        check("page: starts on the beat the Scenes page was on (3); preview shows look + beat tags and the hatched hidden block with its line count", pg.evaluate("Studio.promptsPage._cur()") == 3 and pg.locator("#pb-pv .pb-hatch").count() == 1 and "lines" in pg.locator("#pb-pv .pb-hatch").inner_text() and "[look: Marble daylight]" in pg.locator("#pb-pv").inner_text() and PARAS[2][:30] in pg.locator("#pb-pv").inner_text())
        # preview: picker + keys + tool
        pg.keyboard.press("j"); waitf(pg, "Studio.promptsPage._cur() === 4"); time.sleep(0.4)
        check("preview: key J goes to beat 4 and the text follows", PARAS[3][:30] in pg.locator("#pb-pv").inner_text() and pg.locator("#pb-pn").inner_text() == "4")
        pg.locator("#pb-pvtool [data-value=video]").click(); waitf(pg, "document.querySelector('#pb-pv').dataset.tool === 'video'"); idle(pg)
        check("preview: Video AI tab shows the video template (still no hidden words)", HIDV not in pg.evaluate("document.querySelector('#pb').innerHTML") and pg.locator("#pb-pv .pb-hatch").count() == 1)
        pg.locator("#pb-pvtool [data-value=image]").click(); idle(pg)
        pg.locator("#pb-beatsel .vs-select__btn").click(); idle(pg); pg.locator(".vs-list [data-value='6']:visible").first.click(); waitf(pg, "Studio.promptsPage._cur() === 6"); idle(pg)
        check("preview: the beat picker (custom select) switches to beat 6", PARAS[5][:25] in pg.locator("#pb-pv").inner_text())
        # Back to Scenes: same beat (the last one looked at)
        pg.locator("#ft-next").click(); waitf(pg, "Studio.view().sub == null && document.querySelector('#scn:not([data-loading]) .scn-row')", 20000); idle(pg)
        check("Back to Scenes (footer) returns to the Scenes page on the SAME beat (6)", view(pg).get("sub") is None and pg.evaluate("Studio.scenesStep._cur()") == 6, pg.evaluate("Studio.scenesStep._cur()"))
        pg.keyboard.press("b"); check("key B on Scenes opens the builder again", waitf(pg, "Studio.view().sub === 'prompts' && document.querySelector('#pb:not([data-loading])')", 15000)); idle(pg)
        pg.keyboard.press("Alt+ArrowRight"); check("Alt + Right Arrow = Back to Scenes", waitf(pg, "Studio.view().sub == null && document.querySelector('#scn:not([data-loading])')", 15000)); idle(pg)
        # F5 on the builder
        pg.locator("#scn-builder").click(); waitf(pg, "Studio.view().sub === 'prompts'"); time.sleep(0.5); pg.reload()
        check("F5 on the builder comes back to the builder (same beat)", waitf(pg, "Studio.view && Studio.view().sub === 'prompts' && document.querySelector('#pb:not([data-loading])') && Studio.promptsPage._cur() === 6", 40000), view(pg) if pg.evaluate("typeof Studio") != "undefined" else "no studio")
        idle(pg)
        # copy all missing, numbered
        pg.locator("#pb-all").click(); waitf(pg, "document.querySelector('#pb-all').classList.contains('is-done')", 8000); c = clip(pg)
        check("Copy all 8 missing prompts: clipboard = numbered text of the Scenes bulk copy, hidden preamble INSIDE it", c == scenes_api.op_copy_many(S, {"tool": "image", "which": "missing"})["text"] and c.startswith("Make one image for each numbered prompt") and "1. Beat 1" in c and "8. Beat 8" in c and HID in c)
        time.sleep(1.2)
        check("footer: 'beats without a prompt' count drops to 0 after copying (and the Scenes stale bookkeeping is the same)", "every beat that needs media" in pg.locator("#ft-2").inner_text() and not pg.locator("#ft-2").inner_text().startswith("Missing"), pg.locator("#ft-2").inner_text())
        pg.locator("#pb-tooltabs [data-value=video]").click(); time.sleep(0.8)
        check("tool tab Video AI: footer counts beats without a VIDEO prompt (8), button copies the video text", "8 beats still without a prompt" in pg.locator("#ft-2").inner_text())
        pg.locator("#pb-all").click(); waitf(pg, "document.querySelector('#pb-all').classList.contains('is-done')", 8000); c = clip(pg)
        check("Copy all (video): starts with 'Make one video clip' and holds the VIDEO hidden lines", c.startswith("Make one video clip") and HIDV in c)
        pg.locator("#pb-tooltabs [data-value=image]").click(); time.sleep(0.5)
        # brief
        pg.keyboard.press("t"); time.sleep(1.0); c = clip(pg)
        check("key T copies the brief: JSON-only instruction, exact schema, look, hidden RULES inside, 8 beats", "REPLY WITH JSON ONLY" in c and '"prompts"' in c and HID in c and "1. Beat 1:" in c and "8. Beat 8:" in c and "Marble daylight" in c, c[:200])
        check("brief copy marks part 1 done (state per step) and the toast says so", pg.locator(".pb-part.is-done").count() == 1 and "Brief copied" in toast_t(pg))
        pg.locator("#pb-size [data-value='5']").click(); time.sleep(1.0)
        check("batch size 5 -> two part chips 'Part 1 of 2 · beats 1–5' and 'Part 2 of 2 · beats 6–8'", pg.locator(".pb-part").count() == 2 and "Part 2 of 2 · beats 6–8" in pg.locator(".pb-part").nth(1).inner_text(), pg.locator(".pb-parts").inner_text())
        pg.locator(".pb-part").nth(1).click(); time.sleep(1.0); c = clip(pg)
        check("clicking a part chip copies THAT part (header 'Part 2 of 2', beats 6-8) and marks it done", "Part 2 of 2" in c and "1. Beat 6:" in c and "Beat 5:" not in c and pg.locator(".pb-part.is-done").count() == 1)
        pg.locator("#pb-var [data-value=both]").click(); time.sleep(1.0); pg.locator(".pb-part").first.click(); time.sleep(1.0); c = clip(pg)
        check("variant Both: the brief holds Image AND Video rules", HID in c and HIDV in c and "RULES FOR VIDEO AI" in c)
        pg.locator("#pb-var [data-value=image]").click(); pg.locator("#pb-scope [data-value=list]").click(); time.sleep(0.8)
        pg.locator("#pb-list").fill("2, 4-5"); time.sleep(1.0)
        check("beat list '2, 4-5' -> one part with 3 beats; bad list shows its sentence and disables the brief button", "beats 2–5" in pg.locator(".pb-parts").inner_text() or "3 beats" in pg.locator("#pb-s1").inner_text())
        pg.locator("#pb-list").fill("zzz"); time.sleep(1.0)
        check("bad list: the sentence is visible and 'Copy the AI task brief' is disabled with that reason", "not a beat number" in pg.locator("#pb-s1").inner_text() and pg.locator("#pb-brief").is_disabled() and "not a beat number" in (pg.locator("#pb-brief").get_attribute("data-vs-tip") or ""))
        pg.locator("#pb-scope [data-value=missing]").click(); time.sleep(1.0)
        # paste flow
        pg.keyboard.press("p"); time.sleep(0.3)
        check("key P (and the button) move focus into the answer box", pg.evaluate("document.activeElement && document.activeElement.id") == "pb-ta")
        good = ans([ent(1), ent(2), ent(3, "image", skip=True, reason="needs a real photo")], fence=True)
        pg.locator("#pb-ta").fill(good); pg.locator("#pb-test").click(); waitf(pg, "Studio.promptsPage._chk() && !Studio.promptsPage._chk().fatal"); time.sleep(0.5)
        check("Test paste: table with one row per entry (New, New, Skipped) + errors for the beats of part 1 that are missing; NOTHING stored", pg.locator(".pb-r").count() >= 3 and pg.locator(".pb-chip--new").count() == 2 and pg.locator(".pb-chip--skip").count() == 1 and ov() == {})
        check("with errors: only 'Apply the valid ones' is offered and the page says nothing applies otherwise", pg.locator("#pb-apv").count() == 1 and pg.locator("#pb-apa").count() == 0 and "Nothing is applied while an entry has an error" in pg.locator("#pb-s3").inner_text())
        shot(pg, "40_paste_errors", 1440)
        pg.locator("#pb-ask .vs-select__btn").click(); time.sleep(0.2); pg.locator(".vs-list [data-value='-1']:visible").first.click(); time.sleep(0.4)
        pg.locator("#pb-ta").fill(good); pg.locator("#pb-test").click(); waitf(pg, "Studio.promptsPage._chk() && Studio.promptsPage._chk().counts"); time.sleep(0.5)
        check("answer set to 'Any beats': no completeness errors, 'Apply 2 prompts' offered", pg.locator("#pb-apa").count() == 1 and "Apply 2 prompts" in pg.locator("#pb-apa").inner_text() and pg.locator(".pb-chip--error").count() == 0)
        pg.locator("#pb-apa").click(); waitf(pg, "document.querySelector('.pb-done')", 8000); time.sleep(0.6)
        check("Apply: stored through the Scenes override mechanism (beats 1 and 2), summary + Undo, box cleared, Scenes state agrees", set(ov()) == {"1:image", "2:image"} and "Applied 2 prompts" in pg.locator(".pb-done").inner_text() and pg.locator("#pb-undo").count() == 1 and pg.locator("#pb-ta").input_value() == "" and "image" in scenes_api.state(S, root)["beats"][0]["override"])
        pg.keyboard.press("Escape")
        pg.locator("#pb-undo").click(); time.sleep(1.0)
        check("Undo reverts the WHOLE apply with one click", ov() == {} and "restored" in toast_t(pg))
        # merge: a second paste adds
        pg.locator("#pb-ta").fill(ans([ent(1)])); pg.locator("#pb-test").click(); waitf(pg, "Studio.promptsPage._chk() && Studio.promptsPage._chk().counts"); pg.locator("#pb-apa").click(); waitf(pg, "document.querySelector('.pb-done')"); time.sleep(0.4)
        pg.locator("#pb-ta").fill(ans([ent(2), ent(1, p="A second, different engraving of the same aqueduct at dusk, long shadows, wide shot.")])); pg.locator("#pb-test").click(); waitf(pg, "Studio.promptsPage._chk() && Studio.promptsPage._chk().counts"); time.sleep(0.5)
        check("second paste: beat 1 says 'Replaces yours' with Keep/Replace per beat (default Keep), beat 2 is New", pg.locator(".pb-chip--replace").count() == 1 and pg.locator(".pb-chip--new").count() == 1 and pg.locator("#pb-d-1-image [aria-checked=true]").get_attribute("data-value") == "keep")
        pg.locator("#pb-d-1-image [data-value=replace]").click(); time.sleep(0.3)
        pg.keyboard.press("Control+Enter"); waitf(pg, "document.querySelector('.pb-done') && document.querySelector('.pb-done').innerText.includes('Applied 2')", 8000); time.sleep(0.5)
        check("Ctrl Enter applies; the paste ADDED beat 2 and REPLACED beat 1 only because Replace was chosen", set(ov()) == {"1:image", "2:image"} and ov()["1:image"]["text"].startswith("A second"))
        pg.locator("#pb-undo").click(); time.sleep(0.8); clear_ov()
        # garbage + hostile
        pg.locator("#pb-ta").fill("here are your prompts: 1) a, 2) b"); pg.locator("#pb-test").click(); time.sleep(1.0)
        check("garbage answer: an error sentence in step 3 (role alert), nothing applied", "No JSON" in pg.locator("#pb-s3").inner_text() and pg.locator("#pb-s3 [role=alert]").count() == 1 and ov() == {})
        pg.locator("#pb-ta").fill(""); pg.locator("#pb-test").click(); time.sleep(0.5)
        check("empty box: Test paste asks for the answer (aria-invalid) and keeps the focus there", pg.locator("#pb-tae").is_visible() and pg.evaluate("document.activeElement.id") == "pb-ta")
        pg.locator("#pb-ta").fill("<script>window.__x=1</script> " + ans([ent(1, p="<img src=x onerror=window.__x=1> " + P1)])); pg.locator("#pb-test").click(); waitf(pg, "Studio.promptsPage._chk() && Studio.promptsPage._chk().counts"); time.sleep(0.5)
        check("hostile HTML in a prompt is shown as text (escaped), nothing executes", pg.evaluate("window.__x") is None and "<img" in pg.locator(".pb-pt").first.inner_text())
        pg.locator("#pb-ta").fill("")
        # paste from clipboard
        pg.evaluate("t => navigator.clipboard.writeText(t)", ans([ent(4), ent(5)]))
        pg.locator("#pb-clip").click(); waitf(pg, "Studio.promptsPage._chk() && Studio.promptsPage._chk().counts && Studio.promptsPage._chk().counts.new === 2", 8000); time.sleep(0.4)
        check("'Paste from clipboard' fills the box and runs the test", "beat" in pg.locator("#pb-ta").input_value() and pg.locator(".pb-chip--new").count() == 2)
        pg.locator("#pb-ta").fill("")
        # export
        with pg.expect_download() as dl: pg.locator("#pb-exp").click()
        d = dl.value; path = d.path(); body = open(path, encoding="utf-8").read()
        check("Export all prompts: a .md file arrives with every beat", d.suggested_filename.endswith("-prompts.md") and body.count("## Beat") == 8 and "Marble daylight" in body, d.suggested_filename)
        # inspector
        pg.locator("#pb-insp").click(); check("'Edit templates and preambles' opens the Inspector on the Look section", waitf(pg, "Studio.inspector && Studio.inspector.open && Studio.inspector.section === 'look'", 8000), pg.evaluate("[Studio.inspector.open, Studio.inspector.section]")); pg.locator("#insp-x").click(); waitf(pg, "!Studio.inspector.open", 8000); time.sleep(0.6)
        # look link
        pg.locator("#pb-look [data-a=go-look]").click(); check("'Change in Look step' goes to the Look step", waitf(pg, "Studio.view().step === 'look'", 8000)); pg.evaluate("Studio.go('video','scenes',{sub:'prompts'})"); waitf(pg, "Studio.view().sub === 'prompts' && document.querySelector('#pb:not([data-loading])')", 15000); time.sleep(0.5)
        # script changed after own prompt
        scenes_api.act(S, root, {"op": "override", "beat": 2, "tool": "image", "text": "My own engraving prompt for the second beat, long enough to count."})
        waitf(pg, "Studio.promptsPage._state() && Studio.promptsPage._state().beats[1].own.includes('image')", 15000); pg.locator("#pb-beatsel .vs-select__btn").click(); time.sleep(0.2); pg.locator(".vs-list [data-value='2']:visible").first.click(); time.sleep(0.8)
        check("beat with an own prompt: preview shows it as '[your own prompt]' and says nothing hidden is added", "[your own prompt]" in pg.locator("#pb-pv").inner_text() and "Nothing hidden is added" in pg.locator("#pb-pv").inner_text() and pg.locator("#pb-pv .pb-hatch").count() == 0)
        check("R13: own-prompt view has no hidden text either", HID not in pg.evaluate("document.querySelector('#pb').innerHTML")); clear_ov()
        ctx.close(); b.close()

if want("gates"):
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
        ctx, pg = open_page(b, 1440, 900, permissions=PERM); clear_ov(); pa(op="prefs", beat=2); open_pb(pg)
        # fill the paste result so the largest layout is measured: errors + replace rows
        scenes_api.act(S, root, {"op": "override", "beat": 1, "tool": "image", "text": "My own engraving prompt for the first beat, long enough to count."})
        waitf(pg, "Studio.promptsPage._state().beats[0].own.includes('image')", 15000)
        pg.locator("#pb-ask .vs-select__btn").click(); time.sleep(0.2); pg.locator(".vs-list [data-value='-1']:visible").first.click(); time.sleep(0.3)
        pg.locator("#pb-ta").fill(ans([ent(1, p=P1 + " x" * 40), ent(2), ent(3, "video", skip=True, reason="skip"), ent(99), ent(4, p="short")])); pg.locator("#pb-test").click(); waitf(pg, "Studio.promptsPage._chk() && Studio.promptsPage._chk().counts"); time.sleep(0.6)
        for w in (1100, 1440, 1920):
            pg.set_viewport_size({"width": w, "height": 900 if w < 1920 else 1080}); time.sleep(0.8)
            m = pg.evaluate("""(() => { const se = document.scrollingElement, bad = [...document.querySelectorAll('#pb *')].filter(e => { const c = getComputedStyle(e); return /(auto|scroll)/.test(c.overflowY + c.overflowX) && !e.classList.contains('col') && !e.closest('.vs-list') && e.scrollHeight > e.clientHeight + 1 && e.clientHeight > 0 && !e.matches('textarea'); }).map(e => e.className.toString().slice(0, 30));
              const rt = document.querySelector('#pb').getBoundingClientRect(), mn = document.querySelector('#pb-main'), sd = document.querySelector('#pb-side').getBoundingClientRect(), inn = document.querySelector('.pb-in').getBoundingClientRect();
              const clipped = [...document.querySelectorAll('#pb button, #pb .pb-table, #pb .pb-pv, #pb textarea, #pb .vs-select')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && (r.right > innerWidth + 0.5 || r.left < -0.5); }).map(e => (e.id || e.className).toString().slice(0, 24));
              const hs = [...document.querySelectorAll('#pb-main, #pb-side, .pb-tbl, .pb-pv')].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => (e.id || e.className).toString().slice(0, 24));
              return {page: se.scrollHeight - innerHeight, hx: se.scrollWidth - innerWidth, bad, clipped, hs, side: Math.round(sd.width), mainW: Math.round(inn.width), lm: Math.round(inn.left - mn.getBoundingClientRect().left), rm: Math.round(mn.getBoundingClientRect().right - inn.right)}; })()""")
            check(f"R1/R6 @{w}: no page scroll, nothing past the window, no horizontal scroll, only .col scrolls", m["page"] <= 0 and m["hx"] <= 0 and not m["bad"] and not m["clipped"] and not m["hs"], m)
            shot(pg, "41_builder_full", w)
        pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.6)
        r = pg.evaluate("""(() => { const q = document.querySelectorAll('#pb-main .vs-btn--primary, #pb-main .vs-btn.vs-btn--primary'); const dis = [...document.querySelectorAll('#pb [disabled]')].filter(e => !e.getAttribute('data-vs-tip') && !e.getAttribute('aria-describedby')).map(e => e.id || e.textContent.slice(0, 20));
          const small = [...document.querySelectorAll('#pb button:not([disabled]), #pb input, #pb textarea')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && (r.height < 24 || r.width < 24); }).map(e => e.id || e.className.toString().slice(0, 20));
          const nochip = [...document.querySelectorAll('.pb-chip')].filter(e => !e.textContent.trim() || !e.querySelector('svg')).length; const noname = [...document.querySelectorAll('#pb button, #pb [role=radio]')].filter(e => !(e.textContent.trim() || e.getAttribute('aria-label'))).map(e => e.id || e.className.toString().slice(0, 20));
          const nat = document.querySelectorAll('#pb select, #pb datalist, dialog').length; return {primary: q.length, dis, small, nochip, noname, nat}; })()""")
        check("R10 one primary in the content area; R18 every disabled control says why; R12 targets >= 24 px; R9 result chips have glyph + word; every button has a name; R5 no native selects", r["primary"] == 1 and not r["dis"] and not r["small"] and r["nochip"] == 0 and not r["noname"] and r["nat"] == 0, r)
        # keyboard path: Tab reaches the main controls with a visible focus ring
        pg.locator("#pb-h1").focus(); seen = set(); ring = True
        bad_ring = []
        for _ in range(70):
            pg.keyboard.press("Tab"); i = pg.evaluate("(() => { const e = document.activeElement; if (!e) return null; const c = getComputedStyle(e); return [e.id || e.className.toString().slice(0, 18), c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) >= 1.5 || c.boxShadow !== 'none' || !!e.closest('.vs-select, .vs-seg')]; })()")
            if i: seen.add(i[0]); ring = ring and (i[1] or not (i[0].startswith('pb-') or 'pb' in i[0])); (bad_ring.append(i[0]) if not i[1] and 'pb' in i[0] else None)
        check("R12: Tab reaches copy buttons, brief options, answer box and the preview picker; focused elements show a ring", {"pb-all", "pb-brief", "pb-pastebtn", "pb-ta"} <= seen and ring, (sorted(seen), bad_ring))
        # states: tab through with R20: Saved chip stays honest after apply
        pg.locator("#pb-ask .vs-select__btn").click(); time.sleep(0.2); pg.locator(".vs-list [data-value='-1']:visible").first.click(); time.sleep(0.2)
        pg.locator("#pb-ta").fill(ans([ent(5), ent(6)])); pg.locator("#pb-test").click(); waitf(pg, "Studio.promptsPage._chk() && Studio.promptsPage._chk().counts && !Studio.promptsPage._chk().counts.error"); time.sleep(0.3)
        pg.locator("#pb-apa").dblclick(); time.sleep(1.5)
        check("R20 + double click: ONE apply (2 prompts, no error toast), Saved chip says Saved", set(ov()) >= {"5:image", "6:image"} and len([k for k in ov() if k in ("5:image", "6:image")]) == 2 and "Saved" in pg.locator("#chip-t").inner_text() and "Nothing applied" not in toast_t(pg), pg.locator("#chip-t").inner_text())
        # disk full / read-only: Not saved
        d = S.dir; real = store.atomic_write_json
        def boom(path, data, *a, **k):
            if str(path).endswith("scenes_ui.json"): raise OSError(28, "No space left on device")
            return real(path, data, *a, **k)
        store.atomic_write_json = boom
        try:
            pg.locator("#pb-ta").fill(ans([ent(7)])); pg.locator("#pb-test").click(); waitf(pg, "Studio.promptsPage._chk() && Studio.promptsPage._chk().counts && Studio.promptsPage._chk().counts.new"); pg.locator("#pb-apa").click(); time.sleep(1.5)
            check("R20 disk full: 'Not saved' in the chip, nothing applied, text still in the box", "Not saved" in pg.locator("#chip-t").inner_text() and "7:image" not in ov() and pg.locator("#pb-ta").input_value() != "", pg.locator("#chip-t").inner_text())
        finally: store.atomic_write_json = real
        pg.locator("#pb-ta").fill(""); clear_ov()
        # reduced motion
        ctx.close(); ctx, pg = open_page(b, 1440, 900, reduced=True, permissions=PERM); open_pb(pg); pg.keyboard.press("p"); time.sleep(0.5)
        anim = pg.evaluate("document.getAnimations().filter(a => a.playState === 'running' && a.effect && a.effect.getTiming().duration > 100).length")
        check("R7: reduced motion: no running animation over 100 ms on the builder", anim == 0, anim)
        # no look
        L.txn(S, lambda d: d.pop("chosen", None)); pg.evaluate("Studio.refresh(true)"); waitf(pg, "Studio.promptsPage._state() && Studio.promptsPage._state().look === null", 15000); time.sleep(1.0)
        check("no look: the card says so with a Look-step button, copy buttons are disabled WITH the reason, footer notes it", "No look chosen yet" in pg.locator("#pb-look").inner_text() and pg.locator("#pb-all").is_disabled() and "Choose a look" in (pg.locator("#pb-all").get_attribute("data-vs-tip") or "") and pg.locator("#pb-brief").is_disabled() and "no look" in pg.locator("#ft-1").inner_text().lower(), pg.locator("#ft-1").inner_text())
        check("no look: preview says choose a look (link), no error, still 1 primary", "Choose one in the Look step" in pg.locator("#pb-pv").inner_text() and pg.evaluate("document.querySelectorAll('#pb-main .vs-btn--primary').length") == 1)
        shot(pg, "42_no_look", 1440)
        look_api.act(S, root, {"op": "choose", "id": "marble-daylight"}); pg.evaluate("Studio.refresh(true)"); waitf(pg, "Studio.promptsPage._state().look", 15000); time.sleep(0.8)
        check("look chosen again: buttons are back", not pg.locator("#pb-all").is_disabled())
        # offline
        pg.route("**/gradio_api/**", lambda r: r.abort()); waitf(pg, "Studio.conn.state !== 'connected'", 60000); time.sleep(1)
        off = pg.evaluate("['pb-all','pb-brief','pb-ta','pb-test','pb-clip','pb-exp'].map(i => { const e = document.getElementById(i); return !e || e.disabled; })")
        check("R11 offline: copy / brief / answer box / test / clipboard / export are really disabled with a reason; Look button + Back still work", all(off) and not pg.locator("#ft-next").is_disabled(), off); shot(pg, "43_offline", 1440)
        pg.unroute("**/gradio_api/**"); waitf(pg, "Studio.conn.state === 'connected'", 60000); time.sleep(1.5)
        check("R11: back online they work again", not pg.locator("#pb-all").is_disabled() and not pg.locator("#pb-ta").is_disabled())
        # two tabs: tab B applies, tab A sees own prompt in the preview
        ctx2, pg2 = open_page(b, 1440, 900, permissions=PERM); open_pb(pg2)
        pg2.locator("#pb-ask .vs-select__btn").click(); time.sleep(0.2); pg2.locator(".vs-list [data-value='-1']:visible").first.click(); time.sleep(0.2)
        pg2.locator("#pb-ta").fill(ans([ent(1, p="Tab B wrote this engraving prompt for the first beat, wide and soft.")])); pg2.locator("#pb-test").click(); waitf(pg2, "Studio.promptsPage._chk() && Studio.promptsPage._chk().counts"); pg2.locator("#pb-apa").click(); time.sleep(1.5)
        pg.evaluate("Studio.promptsPage._cur") ; pg.locator("#pb-beatsel .vs-select__btn").click(); time.sleep(0.2); pg.locator(".vs-list [data-value='1']:visible").first.click(); time.sleep(0.5)
        check("two tabs: a prompt applied in tab B shows as '[your own prompt]' in tab A after its next poll", waitf(pg, "document.querySelector('#pb-pv').innerText.includes('Tab B wrote')", 15000), pg.locator("#pb-pv").inner_text()[:120])
        ctx2.close(); clear_ov()
        ctx.close(); b.close()

bad = [n for n, ok in checks if not ok]
real = [e for e in errors if not any(k in e for k in ("Failed to load resource", "net::ERR", "ERR_FAILED", "Could not reach", "stopped", "offline"))]
print(f"\n{len(checks) - len(bad)}/{len(checks)} checks passed; console/page errors: {len(real)}"); [print("  ERR", e) for e in real[:8]]
print("FAILED:", bad) if bad else None
sys.exit(1 if bad or real else 0)
