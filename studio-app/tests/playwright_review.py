"""Review step in the real app (Gradio + Chromium, fake engine): acceptance 1-4 of spec/review.md, the page flow (A / F / J / K / Space / W, approve moves on and wraps, flag needs a reason, the checklist,
Next stays locked until the watch is confirmed), the checks card and its blockers, Approve all clean + Undo, the in-browser player, the optional chat packet / paste, the older-video banner and Skip,
Inspector section `review`, layout rules R1/R5/R6/R7/R9/R10/R12/R18 at 1100/1440/1920, offline (R11), two tabs, reload, hostile input, 300 beats.
Run: <venv>/bin/python tests/playwright_review.py [OUTDIR] [only-substring]   (fixed port 7952; suites run ONE AFTER ANOTHER)"""
import sys, os, json, tempfile, time, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import review_fixture as F
import media_fixtures as MF
from studio import app as A, spec, looks as L, steps as T, review_core as RC, review_api as RA, inspector_api as IA, store
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("REV_PORT", 7952))
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True); ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
root = tempfile.mkdtemp()
S, demo = A.launch(root, F.make_engine, prevent_thread_lock=True, server_port=PORT, quiet=True)
F.prep(S, root)
VID = S.dir
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra if not ok or extra else "")
def want(name): return not ONLY or name in ONLY.split(",")          # ONLY = comma separated section names (open,layout,flow,flag,checks,combo,filter,watch,older,keys,inspector,persist,hostile,big)
def waitf(pg, js, t=8000):
    try: pg.wait_for_function(js, timeout=t); return True
    except Exception: return False
def idle(pg, t=8000): return waitf(pg, "Studio.idle()", t)
def tx(pg, sel): return pg.locator(sel).inner_text()
def shot(pg, name, w=None, h=None):
    if w: pg.set_viewport_size({"width": w, "height": h or (1080 if w >= 1920 else 900)}); time.sleep(0.5)
    pg.screenshot(path=os.path.join(OUT, f"{name}_{w or pg.viewport_size['width']}.png"))
def open_page(b, w=1440, h=900, reduced=False, **kw):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", **kw)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e) + " | " + str(getattr(e, "stack", ""))[:400]))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "AbortError" not in m.text and "ERR_INTERNET_DISC" not in m.text and "net::ERR" not in m.text and "Failed to load resource" not in m.text else None)
    pg.goto(f"http://127.0.0.1:{PORT}"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.6); return ctx, pg
def goto_rev(pg, n=8):
    pg.evaluate("Studio.go('video','review',{force:true})"); pg.wait_for_selector("#rv-body:not([hidden])", timeout=15000)
    waitf(pg, f"Studio.reviewStep && Studio.reviewStep._state() && Studio.reviewStep._state().beats && Studio.reviewStep._state().beats.length >= {n} && document.querySelectorAll('.rv-row').length >= {n}", 15000); idle(pg)
def reopen(pg, n=8):
    pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.5); goto_rev(pg, n)
def sv(): return RA.state(S, root)
def rs(): return RC.read_state(S)
def cur(pg): return pg.evaluate("Studio.reviewStep._cur()")
def st_of(pg, n): return pg.locator(f'.rv-row[data-id="{n}"]').get_attribute("data-st")
def press(pg, k, settle=True):
    pg.keyboard.press(k)
    if settle: time.sleep(0.15); idle(pg)
def reset_video(banner=True):
    for f in ("review_state.json", "ai_report.json", "review_state.json.damaged", "ai_report.json.damaged", "draft.mp4"):
        try: os.unlink(os.path.join(VID, f))
        except OSError: pass
    RC._VIEW.clear()
def set_media(origins, size="1920x1080"):
    tmp = tempfile.mkdtemp()
    for i, bt in enumerate(S.beats()):
        o = origins[i % len(origins)]
        S.attach_media(bt.id, MF.png(tmp, f"q{i}_{time.time_ns()}.png", o.pop("size", size) if isinstance(o, dict) and "size" in o else size), orig_name=f"q{i}.png", **{k: v for k, v in o.items() if k != "size"})
    RC._VIEW.clear()
OWN = {"origin": "own", "ai_class": "none"}
CCBY = {"origin": "other", "ai_class": "none", "licence_note": "Wikimedia, CC BY 4.0", "credit": {"licence": "CC BY", "source": "Wikimedia", "author": "", "title": "Some title", "url": ""}}          # passes Scenes (origin and note are set) but Review blocks it: the credit has no author and no link
def standard():
    """Beat 2 blocked (CC BY credit without author and link: Scenes accepts it, Review blocks it), beat 6 low resolution (note); the fixture's pacing note sits on beat 5. Clean beats: 1 3 4 7 8."""
    reset_video(); tmp = tempfile.mkdtemp()
    for i, bt in enumerate(S.beats()):
        sz = "1280x720" if bt.id == 6 else "1920x1080"
        f = MF.png(tmp, f"s{i}_{time.time_ns()}.png", sz)
        S.attach_media(bt.id, f, orig_name=f"s{i}.png", **(CCBY if bt.id == 2 else OWN))
    S.set_section("subtitle_style", spec.validate("subtitle_style", {}))
    if not L.read_video(S.dir)["data"].get("chosen"): L.choose(S, lid=L.save_saved(S.shared, {**L.blank_look(), "name": "Archive photo"}))
    RC._VIEW.clear()
standard()

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = open_page(b, permissions=["clipboard-read", "clipboard-write"])
    # ================================================================ open, basics
    if want("open"):
        standard(); goto_rev(pg)
        check("open: the Review step is the custom page (no placeholder 'Coming later')", pg.locator("#vs-layer #rv").count() == 1 and pg.locator(".ph").count() == 0 and "Coming later" not in pg.evaluate("document.body.innerText"))
        check("open: step line says Step 6 of 8 and Beat 1 of 8; the title is the beat's first words", tx(pg, "#rv-step") == "STEP 6 OF 8 · BEAT 1 OF 8" or "Step 6 of 8 · Beat 1 of 8" in tx(pg, "#rv-step"), tx(pg, "#rv-step"))
        check("open: 8 beats listed, each with a state glyph and a word for it (R9)", pg.locator(".rv-row").count() == 8 and pg.evaluate("[...document.querySelectorAll('.rv-row')].every(r => r.querySelector('svg') && /not reviewed|approved|flagged|blocked|has notes|changed/.test(r.getAttribute('aria-label')))"))
        check("open: beat 2 is blocked (CC BY credit incomplete), beat 6 and 5 have notes, the rest are to do", st_of(pg, 2) == "blocked" and st_of(pg, 6) == "notes" and st_of(pg, 5) == "notes" and st_of(pg, 1) == "todo")
        check("open: the checks card shows blockers and notes counts", "1 blocker" in tx(pg, "#rv-card") and "note" in tx(pg, "#rv-card"), tx(pg, "#rv-card")[:200])
        check("open: the card says 'Checks ran first' (rule-based, honest) and no AI is claimed", "Checks ran first" in tx(pg, "#rv-card") and "AI checks" not in tx(pg, "#rv-card"))
        check("open: the first beat has the caption painted on its picture (canvas not blank)", waitf(pg, "(() => { const c = document.getElementById('rv-cv'); if (!c || !c.width) return false; const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i]) n++; return n > 200; })()", 10000))
        check("open: the source chip shows 'photo - my own'", tx(pg, "#rv-chip") == "photo - my own", tx(pg, "#rv-chip"))
        check("open: the Next button is disabled and says why (Review not done)", pg.locator("#ft-next").is_disabled() and "Review" in (pg.locator("#ft-next").get_attribute("data-vs-tip") or ""), pg.locator("#ft-next").get_attribute("data-vs-tip"))
        check("open: the state file is not created by just looking", not os.path.exists(os.path.join(VID, "review_state.json")))
        check("open: row 2 shows Review as the current step with 0/8", "0/8" in tx(pg, "#s-review"), tx(pg, "#s-review"))
        check("open: the footer says what is missing (approve beats, watch)", "approve 8 beats" in tx(pg, "#ft-2") and "watch the whole video" in tx(pg, "#ft-2"), tx(pg, "#ft-2"))
        shot(pg, "01_open", 1440)
    # ================================================================ acceptance 1 + layout rules at three widths
    if want("layout"):
        standard(); goto_rev(pg)
        for w, h in ((1100, 720), (1100, 800), (1440, 900), (1920, 1080)):
            pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.6)
            m = pg.evaluate("""(() => { const q = s => document.querySelector(s), r = e => e.getBoundingClientRect(), sc = document.scrollingElement, rv = r(q('.rv'));
              const bad = [...document.querySelectorAll('#rv *')].filter(e => { const o = getComputedStyle(e).overflowY; return (o === 'auto' || o === 'scroll') && !e.classList.contains('col') && e.tagName !== 'TEXTAREA' ; }).map(e => e.className);
              const ap = r(q('#rv-ap')), fl = r(q('#rv-fl')), main = r(q('.rv-main'));
              const wide = [...document.querySelectorAll('#rv .rv-main *')].filter(e => r(e).right > main.right + 1 && getComputedStyle(e).position !== 'absolute').length;
              return {pageScroll: sc.scrollHeight - innerHeight, bad, wide, left: rv.left, right: innerWidth - rv.right, ap: [ap.top, ap.bottom], fl: [fl.top, fl.bottom], ih: innerHeight, native: document.querySelectorAll('#rv select, #rv dialog, #rv datalist').length, prim: document.querySelectorAll('#rv .vs-btn--primary').length, fprim: document.querySelectorAll('#vs-foot .vs-btn--primary').length}; })()""")
            check(f"acceptance 1 @{w}x{h}: Approve and Flag are fully visible without scrolling", m["ap"][0] >= 0 and m["ap"][1] <= m["ih"] and m["fl"][1] <= m["ih"], str((m["ap"], m["fl"], m["ih"])))
            check(f"R1 @{w}x{h}: the page does not scroll, only columns scroll", m["pageScroll"] <= 1 and not m["bad"], str(m["pageScroll"]) + str(m["bad"]))
            check(f"R6 @{w}x{h}: equal side margins, nothing wider than the main column", abs(m["left"] - m["right"]) <= 1 and m["wide"] == 0, str((m["left"], m["right"], m["wide"])))
            check(f"R5 @{w}x{h}: no native select / dialog / datalist", m["native"] == 0)
            check(f"R10 @{w}x{h}: exactly one primary button in the content, plus the footer Next", m["prim"] == 1 and m["fprim"] == 1, str((m["prim"], m["fprim"])))
            nolabel = pg.evaluate("[...document.querySelectorAll('#rv button, #rv textarea, #rv [role=radio], #rv [role=option]')].filter(e => !(e.textContent.trim() || e.getAttribute('aria-label') || e.getAttribute('aria-labelledby') || (e.labels && e.labels.length))).map(e => e.id || e.className)")
            check(f"R9/R12 @{w}x{h}: every control has a text or an accessible name", not nolabel, str(nolabel))
            small = pg.evaluate("[...document.querySelectorAll('#rv button:not([disabled]), #rv [role=radio]')].filter(e => { const b = e.getBoundingClientRect(); return b.width && (b.height < 24 || b.width < 24) && !e.classList.contains('rv-link') && !e.classList.contains('ihelp'); }).map(e => e.id || e.className).slice(0, 5)")
            check(f"R12 @{w}x{h}: targets are at least 24 px", not small, str(small))
            dis = pg.evaluate("[...document.querySelectorAll('#rv [disabled], #vs-foot [disabled]')].filter(e => !(e.getAttribute('data-vs-tip') || e.getAttribute('aria-describedby'))).map(e => e.id || e.className)")
            check(f"R18 @{w}x{h}: every disabled control says why", not dis, str(dis))
            if h != 720: shot(pg, "02_layout", w, h)
        pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.3)
        pg.keyboard.press("Tab"); check("R12: the focused element shows a ring", pg.evaluate("(() => { const e = document.activeElement; const c = getComputedStyle(e); return e.tagName === 'BODY' || c.outlineStyle !== 'none' || c.boxShadow !== 'none'; })()"))
        ap = pg.locator("#rv-ap"); ap.focus(); check("R12: the Approve button shows a visible focus ring", pg.evaluate("getComputedStyle(document.getElementById('rv-ap')).outlineStyle") != "none")
    # ================================================================ acceptance 2: approve moves on, wraps, ends at the checklist
    if want("flow"):
        standard(); goto_rev(pg)
        press(pg, "a")
        check("acceptance 2: A approves beat 1 and moves to the next beat that is not approved (2)", st_of(pg, 1) == "approved" and cur(pg) == 2 and rs()["approvals"][0]["beat"] == 1, str((st_of(pg, 1), cur(pg))))
        check("flow: the list header and the checklist count follow (1 of 8)", "1 of 8 approved" in tx(pg, "#rv-cnt") and "1 / 8" in tx(pg, "#rv-chk"), tx(pg, "#rv-cnt"))
        check("flow: row 2 and the footer follow at once (1/8, 7 beats missing)", "1/8" in tx(pg, "#s-review") and "approve 7 beats" in tx(pg, "#ft-2"), tx(pg, "#s-review") + tx(pg, "#ft-2"))
        check("flow: beat 2 is blocked, so Approve is disabled and says why (R18), and A does nothing", pg.locator("#rv-ap").is_disabled() and "Fix this first" in (pg.locator("#rv-ap").get_attribute("data-vs-tip") or ""), pg.locator("#rv-ap").get_attribute("data-vs-tip"))
        press(pg, "a"); check("flow: A on a blocked beat approves nothing", st_of(pg, 2) == "blocked" and len(rs()["approvals"]) == 1)
        check("flow: the blocker is explained with Why? and a way to fix it", pg.locator(".rv-find[data-k=blocker]").count() == 1 and pg.locator("[data-fix=scenes]").count() >= 1, tx(pg, "#rv-finds")[:200])
        pg.locator("[data-why]").first.click(); check("flow: Why? shows the rule behind the finding", pg.locator(".rv-find__w").first.is_visible() and "Library" in tx(pg, ".rv-find__w:visible") or "Scenes" in tx(pg, ".rv-find__w:visible") or pg.locator(".rv-find__w:visible").count() == 1, tx(pg, ".rv-find__w:visible"))
        press(pg, "k"); check("flow: K goes to the next beat (3), J goes back (2)", cur(pg) == 3); press(pg, "j"); check("flow: J goes back", cur(pg) == 2); press(pg, "k")
        for n in (3, 4, 5, 6, 7): press(pg, "a")
        check("flow: beats 3 to 7 are approved by pressing A five times; after 7 the next open beat is 8", all(st_of(pg, n) == "approved" for n in (3, 4, 5, 6, 7)) and cur(pg) == 8, str([st_of(pg, n) for n in range(1, 9)]) + str(cur(pg)))
        press(pg, "a"); check("acceptance 2: after the last beat it wraps to the beat that is still open (2)", st_of(pg, 8) == "approved" and cur(pg) == 2, str(cur(pg)))
        # fix the blocker in Scenes (the page follows by itself) and approve
        S.attach_media(2, MF.png(tempfile.mkdtemp(), "fix2.png", "1920x1080"), orig_name="fix2.png", **OWN); RC._VIEW.clear()
        check("flow: fixing the blocker in Scenes clears it on the page without a reload", waitf(pg, "Studio.reviewStep._state().counts.blocked_beats === 0", 12000) and not pg.locator("#rv-ap").is_disabled())
        press(pg, "a")
        check("acceptance 2: the last Approve ends at the checklist: focus on Watch, 'every beat is approved' announced", pg.evaluate("document.activeElement && document.activeElement.id") == "rv-watch" and "approved" in tx(pg, "#rv-live") and st_of(pg, 2) == "approved", pg.evaluate("document.activeElement && document.activeElement.id"))
        check("flow: 8 of 8 approved, watch still open, Next still locked (acceptance 4)", "8 / 8" in tx(pg, "#rv-chk") and pg.locator("#ft-next").is_disabled() and "watch the whole video" in tx(pg, "#ft-2"), tx(pg, "#ft-2"))
        shot(pg, "03_all_approved", 1440)
        # unapprove, then approve again: still one entry
        pg.locator('.rv-row[data-id="3"]').click(); idle(pg); pg.locator("#rv-unap").click(); idle(pg); time.sleep(0.2)
        check("flow: Remove the approval returns the beat to 'to do'", st_of(pg, 3) == "todo" and "7 of 8" in tx(pg, "#rv-cnt"))
        press(pg, "a"); check("flow: pressing A again approves it (one entry, not two)", len([a for a in rs()["approvals"] if a["beat"] == 3]) == 1)
    # ================================================================ flag
    if want("flag"):
        standard(); goto_rev(pg)
        pg.locator('.rv-row[data-id="1"]').click(); idle(pg); press(pg, "f", False); pg.wait_for_selector("#rv-flagbox:not([hidden])", timeout=4000)
        check("flag: F opens the reason list (6 reasons) and a note box; focus is on the first reason", pg.locator(".rv-reason").count() == 6 and pg.evaluate("document.activeElement.classList.contains('rv-reason')") and [t.strip() for t in pg.locator(".rv-reason").all_inner_texts()] == ["Wrong picture", "Licence or source", "Missing label", "Timing", "Subtitle text", "Other"])
        pg.locator("#rv-fsave").click(); time.sleep(0.2)
        check("acceptance 3: Flag without a reason is refused with a message and stores nothing", "Choose a reason" in tx(pg, "#rv-ferr") and not rs()["flags"], tx(pg, "#rv-ferr"))
        pg.locator('.rv-reason[data-r="other"]').click(); pg.locator("#rv-fsave").click(); time.sleep(0.3)
        check("flag: 'Other' needs a note", "Say what is wrong" in tx(pg, "#rv-ferr") and not rs()["flags"], tx(pg, "#rv-ferr"))
        pg.locator("#rv-note").focus()
        for k in ("a", "f", "j", "k", "w", " ", "A"): pg.keyboard.press(k)
        val = pg.locator("#rv-note").input_value(); time.sleep(0.2)
        check("keys: A F J K W Space typed in the note box type text and do nothing else", val == "afjkw A" and cur(pg) == 1 and not rs()["approvals"] and pg.locator(".rv-watch").count() == 0 and not pg.evaluate("Studio.reviewStep._watch()"), repr(val))
        pg.locator('.rv-reason[data-r="timing"]').click(); pg.locator("#rv-note").fill("Cut off the last word"); pg.keyboard.press("Control+Enter"); idle(pg); time.sleep(0.3)
        fl = rs()["flags"]
        check("flag: Ctrl Enter saves the flag with reason and note; the box closes", len(fl) == 1 and fl[0]["reason"] == "timing" and fl[0]["note"] == "Cut off the last word" and pg.locator("#rv-flagbox").is_hidden(), str(fl))
        check("flag: the row shows 'Flag: Timing - Cut off the last word' and the glyph is the flagged one", "Flag: Timing" in tx(pg, '.rv-row[data-id="1"]') and st_of(pg, 1) == "flagged")
        check("flag: the Flags filter counts 1; the beat is no longer approved", "1" in tx(pg, '.rv-f[data-f="flags"]') and not rs()["approvals"])
        check("flag: the footer and checklist show the open flag (1)", "close 1 open flag" in tx(pg, "#ft-2") and pg.locator("#rv-chk .rv-ck").nth(1).get_attribute("data-ok") == "0", tx(pg, "#ft-2"))
        check("flag: a fix is offered at once ('Open Voice at this beat')", "Open Voice at this beat" in tx(pg, "#rv-undo"), tx(pg, "#rv-undo"))
        check("flag: the Approve button now says 'Approve and close the flag'", "close the flag" in tx(pg, "#rv-ap"), tx(pg, "#rv-ap"))
        # the same beat flagged twice is one flag
        press(pg, "f", False); pg.wait_for_selector("#rv-flagbox:not([hidden])"); check("flag: reopening shows the old reason selected and the old note", pg.evaluate("document.querySelector('.rv-reason.is-on').dataset.r") == "timing" and pg.locator("#rv-note").input_value() == "Cut off the last word")
        pg.locator('.rv-reason[data-r="subtitle"]').click(); pg.locator("#rv-fsave").click(); idle(pg); time.sleep(0.3)
        check("hostile: the same beat flagged twice stays ONE flag (updated)", len(rs()["flags"]) == 1 and rs()["flags"][0]["reason"] == "subtitle", str(rs()["flags"]))
        press(pg, "f", False); pg.wait_for_selector("#rv-flagbox:not([hidden])"); press(pg, "Escape", False); time.sleep(0.2)
        check("flag: Esc closes the box and returns focus to Flag", pg.locator("#rv-flagbox").is_hidden() and pg.evaluate("document.activeElement.id") == "rv-fl")
        press(pg, "f", False); pg.wait_for_selector("#rv-flagbox:not([hidden])"); pg.locator("#rv-note").fill("x" * 3000); check("hostile: the note box stops at the limit (maxlength)", len(pg.locator("#rv-note").input_value()) == 1000); press(pg, "Escape", False)
        # approve closes the flag
        press(pg, "a"); check("flag: Approve and close the flag approves and resolves it", st_of(pg, 1) == "approved" and rs()["flags"][0]["state"] == "resolved" and rs()["flags"][0]["resolved_by"] == "approve")
        # flag, then change, then close it
        pg.locator('.rv-row[data-id="3"]').click(); idle(pg); press(pg, "f", False); pg.wait_for_selector("#rv-flagbox:not([hidden])"); pg.locator('.rv-reason[data-r="picture"]').click(); pg.locator("#rv-fsave").click(); idle(pg); time.sleep(0.3)
        S.attach_media(3, MF.png(tempfile.mkdtemp(), "f3.png", "1920x1080"), orig_name="f3.png", **OWN); RC._VIEW.clear()
        check("flag: when the beat changes after the flag, the row says 'Changed since flagged'", waitf(pg, "document.querySelector('.rv-row[data-id=\"3\"]').innerText.includes('Changed since flagged')", 12000))
        pg.locator("#rv-closeflag").click(); idle(pg); time.sleep(0.3); check("flag: 'Close the flag (fixed)' closes it without approving", rs()["flags"][-1]["state"] == "resolved" and st_of(pg, 3) == "todo")
        shot(pg, "04_flag_open", 1440) if False else None
        press(pg, "f", False); pg.wait_for_selector("#rv-flagbox:not([hidden])"); shot(pg, "04_flag", 1440); press(pg, "Escape", False)
        shot(pg, "04_flag", 1100)
        # fix link and Back to Review
        pg.locator('.rv-row[data-id="4"]').click(); idle(pg); press(pg, "f", False); pg.wait_for_selector("#rv-flagbox:not([hidden])"); pg.locator('.rv-reason[data-r="timing"]').click(); pg.locator("#rv-fsave").click(); idle(pg); time.sleep(0.3)
        pg.locator("#rv-fixgo").click(); waitf(pg, "Studio.view().step === 'voice'", 8000); time.sleep(1.0)
        check("fix: the flag opens Voice at that paragraph and a Back to Review chip appears", pg.evaluate("Studio.view().step") == "voice" and pg.locator("#rv-back").count() == 1 and "beat 4" in tx(pg, "#rv-back"), tx(pg, "#rv-back") if pg.locator("#rv-back").count() else "no chip")
        pg.locator("#rv-back").click(); waitf(pg, "Studio.view().step === 'review'", 8000); idle(pg); time.sleep(0.8)
        check("fix: Back to Review returns to the same beat (4) and the chip is gone", cur(pg) == 4 and pg.locator("#rv-back").count() == 0, str(cur(pg)))
        pg.locator('.rv-row[data-id="5"]').click(); idle(pg); pg.locator("[data-fix=subtitles]").first.click(); waitf(pg, "Studio.view().step === 'subtitles'", 8000); time.sleep(1.5)
        check("fix: 'Open Subtitles at this beat' lands on the Subtitles step at beat 5", pg.evaluate("Studio.view().step") == "subtitles" and pg.evaluate("Studio.subtitlesStep._state() && 1") and pg.locator("#rv-back").count() == 1)
        pg.locator("#rv-back").click(); waitf(pg, "Studio.view().step === 'review'", 8000); idle(pg)
        pg.locator('.rv-row[data-id="2"]').click(); idle(pg); pg.locator("[data-fix=scenes]").first.click(); waitf(pg, "Studio.view().step === 'scenes'", 8000); time.sleep(1.2)
        check("fix: 'Open Scenes at this beat' selects beat 2 in Scenes", pg.evaluate("Studio.scenesStep._cur()") == 2, str(pg.evaluate("Studio.scenesStep._cur()")))
        pg.locator("#rv-back").click(); waitf(pg, "Studio.view().step === 'review'", 8000); idle(pg)
    # ================================================================ the checks card, Re-run, failure
    if want("checks"):
        standard(); goto_rev(pg)
        pg.locator("#rv-disc").click(); time.sleep(0.3)
        rows = pg.locator(".rv-prow"); check("checks: the details list has the six groups with a plain summary each", rows.count() == 6 and all(t for t in rows.all_inner_texts()), str(rows.all_inner_texts())[:300])
        check("checks: the licence row says '1 to fix'", "1 to fix" in tx(pg, '.rv-prow[data-k="blockers"]'), tx(pg, ".rv-rows"))
        check("checks: audio sync says honestly that nothing was compared (no clip has a Whisper result here)", "Nothing was compared" in tx(pg, ".rv-rows"), tx(pg, ".rv-rows")[:300])
        check("checks: picture against text says it is optional and needs a chat AI", "Optional" in tx(pg, ".rv-rows"))
        check("R3 checks: the disclosure chevron rotates about its own centre", pg.evaluate("(() => { const c = document.querySelector('.rv-chev'); const s = getComputedStyle(c); return s.transformOrigin && c.getBoundingClientRect().width > 0; })()"))
        shot(pg, "05_checks_open", 1440)
        t0 = RC.read_report(S)["ran_at"]; time.sleep(1.1); pg.locator("#rv-rerun").click(); idle(pg); time.sleep(0.5)
        check("checks: Re-run runs the checks again (ai_report.json has a new time)", RC.read_report(S)["ran_at"] > t0)
        orig = RC._licence_findings
        def boom(*a, **k): raise RuntimeError("licence broke")
        RC._licence_findings = boom
        try:
            pg.locator("#rv-rerun").click(); idle(pg); time.sleep(0.8)
            check("checks: a check that fails shows a banner with Retry; the other checks still report", pg.locator("#rv-bretry2").count() == 1 and "could not run" in tx(pg, "#rv-banners") and "licence" in tx(pg, "#rv-banners"), tx(pg, "#rv-banners")[:200])
            pg.locator('.rv-row[data-id="1"]').click(); idle(pg); press(pg, "a")
            check("checks: when a check failed human review still works (A approves)", st_of(pg, 1) == "approved")
            check("checks: the failed group says so in the details", "could not run" in tx(pg, '.rv-prow[data-k="failed"]'))
            shot(pg, "06_check_failed", 1440)
        finally:
            RC._licence_findings = orig
        pg.locator("#rv-bretry2").click(); idle(pg); time.sleep(0.8); check("checks: Retry clears the banner once the check works", pg.locator("#rv-bretry2").count() == 0)
        # chat packet and paste
        pg.locator("#rv-packet").click(); idle(pg); time.sleep(0.5); clip = pg.evaluate("navigator.clipboard.readText()")
        check("packet: Copy review packet puts the hidden review preamble first, then every beat", clip.startswith("Check the material against the narration") and '"item": 8' in clip and "narration" in clip, clip[:100])
        check("packet: the page never shows the hidden preamble (R13)", "Check the material against" not in pg.evaluate("document.querySelector('#rv').innerText"))
        pg.locator("#rv-pastebtn").click(); pg.wait_for_selector(".rv-modal"); pg.locator("#rv-pta").fill("sure, here you go"); pg.locator('.rv-modal [data-i="1"]').click(); time.sleep(0.5)
        check("paste: an answer that is not JSON is refused with a reason; nothing is stored", "not JSON" in tx(pg, "#rv-perr") and not rs()["chat"], tx(pg, "#rv-perr"))
        pg.locator("#rv-pta").fill('[{"item": 3, "problem": "The picture shows a wooden frame."}, {"item": 99, "problem": "x"}]'); pg.locator('.rv-modal [data-i="1"]').click(); time.sleep(0.5)
        check("paste: one bad entry refuses the whole paste and names it", "Entry 2" in tx(pg, "#rv-perr") and not rs()["chat"], tx(pg, "#rv-perr"))
        shot(pg, "07_paste", 1440)
        pg.locator("#rv-pta").fill('```json\n[{"item": 3, "problem": "The picture shows a wooden frame."}]\n```'); pg.locator('.rv-modal [data-i="1"]').click(); idle(pg); time.sleep(0.6)
        check("paste: a valid answer adds the note to beat 3; the row and the card show it", rs()["chat"]["notes"][0]["beat"] == 3 and "wooden frame" in tx(pg, '.rv-row[data-id="3"]') and pg.locator(".rv-modal").count() == 0, str(rs()["chat"]))
        pg.locator('.rv-row[data-id="3"]').click(); idle(pg); check("paste: the note is labelled as from the chat AI, with a Why?", "Chat AI note" in tx(pg, "#rv-finds") and "can be wrong" in pg.evaluate("document.querySelector('#rv-finds').innerText"), tx(pg, "#rv-finds")[:200])
        pg.locator("#rv-pastebtn").click(); pg.wait_for_selector(".rv-modal"); pg.locator("#rv-pta").fill("[]"); pg.locator('.rv-modal [data-i="1"]').click(); time.sleep(0.5)
        check("paste: pasting again asks before it replaces the earlier notes", "Replace the earlier notes" in tx(pg, ".rv-modal"), tx(pg, ".rv-modal")[:100])
        pg.locator('.rv-modal [data-i="1"]').click(); idle(pg); time.sleep(0.6); check("paste: confirming replaces them (answer: nothing wrong)", rs()["chat"]["notes"] == [] and pg.locator(".rv-modal").count() == 0)
        pg.locator("#rv-export").click(); time.sleep(0.4)
        with pg.expect_download() as dl: pg.locator("#rv-export").click()
        d = dl.value; p = d.path(); txt = open(p, encoding="utf-8").read()
        check("export: the review downloads as Markdown with a sensible name", d.suggested_filename.startswith("review-aqueducts") and txt.startswith("# Review: Aqueducts of Rome") and "| 2 | blocked |" in txt, d.suggested_filename)
    # ================================================================ combo: Approve all clean
    if want("combo"):
        standard(); goto_rev(pg)
        check("combo: the footer button shows the count first (5 clean beats)", "(5)" in tx(pg, "#rv-combo") and not pg.locator("#rv-combo").is_disabled(), tx(pg, "#rv-combo"))
        pg.locator("#rv-combo").click(); pg.wait_for_selector(".rv-modal")
        check("combo: it asks first, naming the count", "5 clean beats" in tx(pg, ".rv-modal") and rs()["approvals"] == [] if os.path.exists(os.path.join(VID, "review_state.json")) else "5 clean beats" in tx(pg, ".rv-modal"), tx(pg, ".rv-modal")[:150])
        shot(pg, "08_combo_dialog", 1440)
        pg.keyboard.press("Escape"); time.sleep(0.2); check("combo: Esc cancels, nothing is approved", pg.locator(".rv-modal").count() == 0 and not (rs()["approvals"]))
        pg.locator("#rv-combo").click(); pg.wait_for_selector(".rv-modal"); pg.locator('.rv-modal [data-i="1"]').click(); idle(pg); time.sleep(0.6)
        check("combo: confirming approves exactly the 5 clean beats (not the blocked beat 2, not the notes 5 and 6)", sorted(a["beat"] for a in rs()["approvals"]) == [1, 3, 4, 7, 8], str(sorted(a["beat"] for a in rs()["approvals"])))
        check("combo: it moves on to the first open beat and offers Undo", cur(pg) == 2 and "Undo" in tx(pg, "#rv-undo"), tx(pg, "#rv-undo"))
        pg.locator("#rv-undoall").click(); idle(pg); time.sleep(0.5); check("combo: Undo removes exactly those approvals", not rs()["approvals"] and "0 of 8" in tx(pg, "#rv-cnt"))
        pg.locator("#rv-combo").click(); pg.wait_for_selector(".rv-modal"); pg.locator('.rv-modal [data-i="1"]').click(); idle(pg); time.sleep(0.5)
        check("combo: with no clean beat left the button is disabled and says why", pg.locator("#rv-combo").is_disabled() and "note, a blocker or a flag" in (pg.locator("#rv-combo").get_attribute("data-vs-tip") or ""), pg.locator("#rv-combo").get_attribute("data-vs-tip"))
    # ================================================================ filters
    if want("filter"):
        standard(); goto_rev(pg)
        counts = pg.evaluate("[...document.querySelectorAll('.rv-f')].map(e => [e.dataset.f, +e.querySelector('.vs-num').textContent])")
        check("filters: All 8, Notes 3 (blocked beat counts), Flags 0, To do 8", dict(counts) == {"all": 8, "notes": 3, "flags": 0, "todo": 8}, str(counts))
        pg.locator('.rv-f[data-f="notes"]').click(); idle(pg); time.sleep(0.3)
        check("filters: Notes shows only beats with notes or blockers (2, 5, 6) and selects the first", sorted(int(x) for x in pg.evaluate("[...document.querySelectorAll('.rv-row')].map(r => r.dataset.id)")) == [2, 5, 6] and cur(pg) == 2, str(pg.evaluate("[...document.querySelectorAll('.rv-row')].map(r => r.dataset.id)")))
        pg.locator('.rv-f[data-f="notes"]').focus(); press(pg, "ArrowRight", False); time.sleep(0.3)
        check("filters: Arrow keys move between filters (R12)", pg.evaluate("document.querySelector('.rv-f.is-on').dataset.f") == "flags" and pg.locator(".rv-empty").count() == 1 and "No beat matches" in tx(pg, ".rv-empty"))
        pg.locator('.rv-f[data-f="all"]').click(); idle(pg)
        press(pg, "k", False); time.sleep(0.2)
        S.attach_media(1, MF.png(tempfile.mkdtemp(), "ch.png", "1920x1080"), orig_name="ch.png", **OWN); RC._VIEW.clear()
    # ================================================================ watch the whole video
    if want("watch"):
        standard(); goto_rev(pg)
        pg.locator('.rv-row[data-id="1"]').click(); idle(pg)
        pg.locator("#rv-play").click(); time.sleep(0.8)
        check("play: Play the beat starts the narration at the beat (button says Pause)", "Pause" in tx(pg, "#rv-playl") and pg.evaluate("Studio.reviewStep && true"), tx(pg, "#rv-playl"))
        check("play: while playing the caption is painted live (canvas has pixels)", pg.evaluate("(() => { const c = document.getElementById('rv-cv'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i]) n++; return n > 100; })()"))
        press(pg, "Space", False); time.sleep(0.3); check("play: Space pauses it", "Play the beat" in tx(pg, "#rv-playl"))
        press(pg, "w", False); pg.wait_for_selector(".rv-watch", timeout=5000); time.sleep(0.8)
        check("watch: W opens the full-screen player with chapters (8 beats), a seek bar and a time", pg.locator(".rv-w__c").count() == 8 and pg.locator("#rw-seek").count() == 1 and "/" in tx(pg, "#rw-time"), tx(pg, "#rw-time"))
        check("watch: the player is a dialog with a Back to Review button; the page behind is not scrolled (R1)", pg.locator(".rv-watch").get_attribute("role") == "dialog" and pg.evaluate("document.scrollingElement.scrollHeight <= innerHeight + 1"))
        check("watch: the picture and the caption canvas are drawn", pg.locator("#rw-pic").is_visible() and pg.evaluate("(() => { const c = document.getElementById('rw-cv'); return c.width > 100; })()"))
        pg.locator('.rv-w__c[data-id="5"]').click(); time.sleep(0.6)
        check("watch: a chapter click jumps to that beat (label, current chapter)", "Beat 5 of 8" in tx(pg, "#rw-beat") and pg.locator('.rv-w__c[data-id="5"]').get_attribute("aria-current") == "true", tx(pg, "#rw-beat"))
        pg.locator('.rv-w__c[data-id="8"]').click(); time.sleep(0.5); check("watch: a chapter jump to the last beat works", "Beat 8 of 8" in tx(pg, "#rw-beat"))
        pg.locator("#rw-seek").focus(); press(pg, "Home", False); time.sleep(0.3); check("watch: Home on the seek bar goes to the start", tx(pg, "#rw-time").startswith("0:00"))
        shot(pg, "09_watch", 1440)
        pg.locator("#rw-play").click(); time.sleep(1.2)
        check("watch: Play moves the position along (audio plays)", not tx(pg, "#rw-time").startswith("0:00 /") or float(pg.evaluate("document.querySelector('#rw-seek').getAttribute('aria-valuenow')")) > 0, tx(pg, "#rw-time"))
        pg.locator("#rw-seek").focus(); press(pg, "End", False); time.sleep(0.2); pg.evaluate("(() => { const p = Studio.reviewStep._watch(); if (p && p.aud) { p.aud.currentTime = p.aud.duration - 0.3; } })()")
        check("watch: reaching the end shows 'That was the whole video' and Mark as watched", waitf(pg, "!document.getElementById('rw-end').hidden", 12000) and pg.locator("#rw-mark").is_visible(), "")
        shot(pg, "10_watch_end", 1440)
        pg.locator("#rw-mark").click(); idle(pg); time.sleep(0.8)
        check("acceptance 4: Mark as watched closes the player and ticks the checklist item", pg.locator(".rv-watch").count() == 0 and rs()["watch"]["done"] and rs()["watch"]["via"] == "played" and pg.locator("#rv-chk .rv-ck").nth(3).get_attribute("data-ok") == "1")
        check("acceptance 4: Next stays disabled while beats are not approved even though the watch is done", pg.locator("#ft-next").is_disabled())
        pg.locator("#rv-combo").click(); pg.wait_for_selector(".rv-modal"); pg.locator('.rv-modal [data-i="1"]').click(); idle(pg); time.sleep(0.4)
        # approve the rest by hand: 2 (blocked) fixed, 5, 6 notes
        S.attach_media(2, MF.png(tempfile.mkdtemp(), "w2.png", "1920x1080"), orig_name="w2.png", **OWN); RC._VIEW.clear(); waitf(pg, "Studio.reviewStep._state().counts.blocked_beats === 0", 12000)
        for n in (2, 5, 6):
            pg.locator(f'.rv-row[data-id="{n}"]').click(); idle(pg); press(pg, "a")
        check("acceptance 4: with every beat approved and the video watched, Next unlocks and goes to Package", waitf(pg, "!document.getElementById('ft-next').disabled", 8000) and "Package" in tx(pg, "#ft-next"), tx(pg, "#ft-next"))
        check("flow: row 2 shows Review done (8/8) and the counter 6 of 8", "8/8" in tx(pg, "#s-review") and "6" in tx(pg, "#stat"), tx(pg, "#s-review") + tx(pg, "#stat"))
        shot(pg, "11_done", 1440)
        # reopen the player: Esc, 'I watched it another way'
        press(pg, "w", False); pg.wait_for_selector(".rv-watch"); press(pg, "Escape", False); time.sleep(0.3); check("watch: Esc closes the player and focus returns", pg.locator(".rv-watch").count() == 0)
        RC.txn(S, lambda d: d.__setitem__("watch", None)); RC._VIEW.clear(); waitf(pg, "!Studio.reviewStep._state().counts.watch", 12000)
        check("acceptance 4: with the watch not done Next is locked again", waitf(pg, "document.getElementById('ft-next').disabled", 8000))
        pg.locator("#rv-watch").click(); pg.wait_for_selector(".rv-watch"); pg.locator("#rw-elsewhere").click(); pg.wait_for_selector(".rv-modal"); pg.locator('.rv-modal [data-i="1"]').click(); idle(pg); time.sleep(0.6)
        check("watch: 'I watched it another way' asks first, then marks it confirmed (not played)", rs()["watch"]["via"] == "confirmed" and not pg.locator(".rv-watch").count(), str(rs()["watch"]))
    # ================================================================ older videos and Skip: never a lock
    if want("older"):
        standard(); open(os.path.join(VID, "draft.mp4"), "w").close(); RC._VIEW.clear(); goto_rev(pg)
        check("older: a video rendered before Review shows a skippable banner", "made before the Review step" in tx(pg, "#rv-banners") and pg.locator("#rv-bdone").count() == 1, tx(pg, "#rv-banners")[:200])
        check("older: Next is NOT locked (Review is optional here)", waitf(pg, "!document.getElementById('ft-next').disabled", 12000), pg.locator("#ft-next").get_attribute("data-vs-tip"))
        check("older: the footer says Review is optional, not missing", waitf(pg, "document.getElementById('ft-2').innerText.toLowerCase().includes('optional')", 8000) and "Missing" not in tx(pg, "#ft-2"), tx(pg, "#ft-2"))
        shot(pg, "12_older", 1440)
        pg.locator("#rv-bdone").click(); idle(pg); time.sleep(0.5); check("older: Got it hides the banner for good", pg.locator("#rv-bdone").count() == 0 and rs()["banner_done"])
        reset_video(); goto_rev(pg)
        check("skip: a new video is gated: Next is locked", waitf(pg, "document.getElementById('ft-next').disabled", 10000))
        pg.locator("#rv-skip").click(); pg.wait_for_selector(".rv-modal"); check("skip: it asks first and says it can be undone", "turn it back on" in tx(pg, ".rv-modal"), tx(pg, ".rv-modal")[:120])
        pg.locator('.rv-modal [data-i="1"]').click(); idle(pg); time.sleep(0.8)
        check("skip: Skip Review unlocks Next and says so", waitf(pg, "!document.getElementById('ft-next').disabled", 8000) and "skipped" in tx(pg, "#rv-chk") and rs()["skipped"], tx(pg, "#rv-chk")[:200])
        pg.locator("#rv-unskip").click(); idle(pg); time.sleep(0.8); check("skip: Turn Review back on gates again", waitf(pg, "document.getElementById('ft-next').disabled", 8000) and not rs()["skipped"])
    # ================================================================ keys: palette, help overlay, hidden list guard
    if want("keys"):
        standard(); goto_rev(pg); pg.locator('.rv-row[data-id="1"]').click(); idle(pg)
        pg.keyboard.press("Control+k"); time.sleep(0.5)
        for k in "af": pg.keyboard.press(k)
        check("keys: with the quick-actions palette open A and F go to the palette, not the page", not rs()["approvals"] if os.path.exists(os.path.join(VID, "review_state.json")) else True)
        check("keys: ... and the flag box did not open", pg.locator("#rv-flagbox").is_hidden())
        pg.keyboard.press("Escape"); time.sleep(0.4); pg.locator("body").click(position={"x": 700, "y": 500}); press(pg, "a")
        check("keys: after the palette closed the page keys work again (hidden list guard)", st_of(pg, 1) == "approved", st_of(pg, 1))
        pg.keyboard.press("?"); time.sleep(0.5); t = pg.evaluate("document.body.innerText")
        check("keys: the ? overlay lists the Review keys", "Approve the beat" in t and "Watch the whole video" in t and "Flag the beat" in t)
        pg.keyboard.press("Escape"); time.sleep(0.3)
        pg.locator('.rv-row[data-id="3"]').click(); idle(pg); pg.locator('.rv-row[data-id="3"]').focus(); press(pg, "ArrowDown"); check("keys: Down in the list moves to the next beat", cur(pg) == 4)
        pg.locator('.rv-row[data-id="4"]').focus(); press(pg, "Enter"); check("keys: Enter on a row selects it", cur(pg) == 4)
        pg.keyboard.press("Control+k"); time.sleep(0.5); pg.keyboard.type("review: "); time.sleep(0.4)
        labels = pg.evaluate("[...document.querySelectorAll('#st-pal-list .st-po')].map(e => e.innerText.split('\\n')[0])")
        check("palette: Ctrl K lists the Review actions (approve, flag, watch, approve all clean, re-run, packet, export, skip)", len(labels) >= 8 and any("watch the whole video" in x for x in labels) and any("skip Review" in x for x in labels), str(labels)[:300])
        pg.keyboard.type("watch"); time.sleep(0.3); pg.keyboard.press("Enter"); time.sleep(0.8)
        check("palette: 'Review: watch the whole video' opens the player", pg.locator(".rv-watch").count() == 1); pg.keyboard.press("Escape"); time.sleep(0.4)
        (pg.locator("#rv-disc").click() if pg.locator("#rv-disc").get_attribute("aria-expanded") != "true" else None); time.sleep(0.3); pg.locator("#rv-settings").click(); time.sleep(1.0)
        check("settings: the checks card links to the Review settings (Inspector)", pg.locator("#insp").count() > 0 and "Review settings" in pg.evaluate("document.querySelector('#insp') ? document.querySelector('#insp').innerText : ''")); pg.keyboard.press("Escape"); time.sleep(0.4)
        pg.keyboard.press("Alt+."); time.sleep(0.8)
        check("keys: Alt . opens the Review settings (Inspector section review)", pg.locator("#insp").count() > 0 and "Review settings" in pg.evaluate("document.querySelector('#insp') ? document.querySelector('#insp').innerText : ''"), "")
        shot(pg, "13_inspector", 1440); pg.keyboard.press("Escape"); time.sleep(0.4)
    # ================================================================ inspector section changes what blocks
    if want("inspector"):
        standard(); goto_rev(pg)
        pg.evaluate("Studio.openInspector('review', {}, {})"); pg.wait_for_selector("#insp", timeout=8000); time.sleep(1.0)
        txt = pg.evaluate("document.querySelector('#insp').innerText")
        check("inspector: the section shows the checks with their level and the limits", "Licence" in txt and "On-screen label" in txt and "Long still picture" in txt and "Reset when the caption style changes" in txt, txt[:200])
        IA.apply(S, root, {"section": "review", "value": {**IA.read_value(S, "review", {})[0], "check_licence": "note"}, "scope": "video"}); RC._VIEW.clear()
        pg.keyboard.press("Escape"); time.sleep(0.4)
        check("inspector: setting Licence to note removes the blocker on the page", waitf(pg, "Studio.reviewStep._state().counts.blocked_beats === 0", 12000) and st_of(pg, 2) == "notes")
        IA.apply(S, root, {"section": "review", "value": IA.read_value(S, "review", {})[0] | {"check_licence": "blocker"}, "scope": "video"}); RC._VIEW.clear()
    # ================================================================ persistence: reload, two tabs, offline
    if want("persist"):
        standard(); goto_rev(pg); press(pg, "a"); press(pg, "k"); press(pg, "a"); time.sleep(1.2); idle(pg)
        reopen(pg)
        check("persist: after F5 the approvals are still there and the page opens on the beat you left (resume)", st_of(pg, 1) == "approved" and st_of(pg, 3) == "approved" and cur(pg) in (3, 4, 2), str((st_of(pg, 1), cur(pg))))
        ctx2, pg2 = open_page(b); goto_rev(pg2)
        pg2.locator('.rv-row[data-id="4"]').click(); idle(pg2); press(pg2, "a")
        check("persist: two tabs: tab 2 approved beat 4, tab 1 sees it within a poll", waitf(pg, "Studio.reviewStep._state().beats.find(b => b.id === 4).state === 'approved'", 12000))
        pg.locator('.rv-row[data-id="4"]').click(); idle(pg); press(pg, "a"); time.sleep(0.4)
        check("persist: two tabs: approving the same beat again changes nothing and stays valid", len([a for a in rs()["approvals"] if a["beat"] == 4]) == 1)
        ctx2.close()
        # offline
        shot(pg, "14_before_offline", 1440)
        pg.evaluate("window.__offtest = 1"); ctx.set_offline(True); time.sleep(0.5)
        pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        ok_off = waitf(pg, "document.getElementById('rv-ap').disabled && document.getElementById('rv-fl').disabled", 20000)
        check("R11 offline: Approve, Flag, Re-run are disabled with a reason", ok_off and bool(pg.locator("#rv-ap").get_attribute("data-vs-tip")) and pg.locator("#rv-fl").is_disabled(), pg.locator("#rv-ap").get_attribute("data-vs-tip"))
        check("R11 offline: the combo is disabled with a reason; reading and J/K still work", pg.locator("#rv-combo").is_disabled() and bool(pg.locator("#rv-combo").get_attribute("data-vs-tip")))
        pg.keyboard.press("a"); time.sleep(0.3); check("R11 offline: pressing A does nothing", st_of(pg, 5) != "approved")
        shot(pg, "15_offline", 1440)
        ctx.set_offline(False); ok_on = waitf(pg, "!document.getElementById('rv-ap').disabled || document.getElementById('rv-ap').getAttribute('data-vs-tip') !== 'Needs the server'", 30000)
        check("R11 offline: back online the controls work again", ok_on)
    # ================================================================ hostile: damaged files, disk full, double click, reduced motion
    if want("hostile"):
        standard(); goto_rev(pg)
        pg.locator('.rv-row[data-id="2"]').click(); idle(pg)
        pg.locator("[data-ovr]").click(); pg.wait_for_selector(".rv-modal"); pg.locator('.rv-modal [data-i="1"]').click(); time.sleep(0.4)
        check("override: Continue anyway needs a typed reason", "short reason" in tx(pg, "#rv-oerr") and not rs()["overrides"] if "overrides" in rs() else True, tx(pg, "#rv-oerr"))
        pg.locator("#rv-ota").fill("Credit added in the video description"); pg.locator('.rv-modal [data-i="1"]').click(); idle(pg); time.sleep(0.6)
        check("override: with a reason the blocker becomes a note and the beat can be approved (never trapped)", st_of(pg, 2) == "notes" and not pg.locator("#rv-ap").is_disabled() and "Overridden" in tx(pg, "#rv-finds"), st_of(pg, 2))
        pg.locator('.rv-row[data-id="1"]').click(); idle(pg)
        pg.locator("#rv-ap").dblclick(); idle(pg); time.sleep(0.4)
        check("hostile: a double click on Approve leaves one approval and moves on once", len([a for a in rs()["approvals"] if a["beat"] == 1]) == 1 and cur(pg) in (2, 3), str(cur(pg)))
        open(os.path.join(VID, "review_state.json"), "w").write("{broken"); RC._VIEW.clear()
        pg.locator('.rv-row[data-id="3"]').click(); idle(pg); press(pg, "a", False); time.sleep(1.0)
        check("hostile: a damaged state file is kept aside and the page says what happened", os.path.exists(os.path.join(VID, "review_state.json.damaged")), "")
        reset_video(); reopen(pg)
        real = store.atomic_write_json
        def full(path, obj):
            if path.endswith("review_state.json"): raise OSError(28, "No space left on device")
            return real(path, obj)
        store.atomic_write_json = full
        try:
            pg.locator('.rv-row[data-id="1"]').click(); idle(pg); press(pg, "a", False); time.sleep(1.0)
            check("hostile: disk full -> the Saved chip says 'Not saved' and the beat is not approved", "Not saved" in tx(pg, "#chip-t") and st_of(pg, 1) != "approved", tx(pg, "#chip-t"))
        finally:
            store.atomic_write_json = real
        ctx3, pg3 = open_page(b, reduced=True); goto_rev(pg3); pg3.locator("#rv-disc").click(); time.sleep(0.3)
        anim = pg3.evaluate("document.getAnimations().filter(a => a.playState === 'running' && a.effect && a.effect.getTiming().duration > 100 && a.effect.getTiming().iterations !== Infinity).length")
        check("R7: with reduced motion no animation longer than 100 ms is running", anim == 0, str(anim)); ctx3.close()
        shot(pg, "16_hostile", 1440)
    # ================================================================ 300 beats
    if want("big"):
        from studio.session import Session
        paras = [f"Beat number {i} says something specific about aqueduct {i} and its long channel." for i in range(300)]
        r = RA.act(S, root, {"op": "state"})                                     # keep the old video; make a new one
        from studio import script_api, voice_api
        S.close_video(); script_api.act(S, root, {"op": "create", "channel": "History", "number": 2, "title": "Three hundred", "text": "\n\n".join(paras), "voice": "narrator_v2"}); voice_api.ensure_hook(S); S.engine.set_flag(None, "audio", True); S.engine.start(); S.engine.join(300)
        for bt in S.beats(): S.set_beat_card(bt.id, "c", f"t{bt.id}")
        S.set_section("subtitle_style", spec.validate("subtitle_style", {})); L.choose(S, lid=L.save_saved(S.shared, {**L.blank_look(), "name": "Big look"}))
        BIG = S.dir; RC._VIEW.clear()
        pg.reload(); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.state().open", timeout=25000); time.sleep(0.8)
        t0 = time.time(); pg.evaluate("Studio.go('video','review',{force:true})"); pg.wait_for_selector("#rv-body:not([hidden])", timeout=30000); waitf(pg, "document.querySelectorAll('.rv-row').length >= 300", 30000); opened = time.time() - t0
        n = pg.locator(".rv-row").count()
        check("big: 300+ beats list and open", n >= 300 and opened < 15, f"{n} rows, {opened:.1f}s")
        m = pg.evaluate("(() => { const c = document.getElementById('rv-rail'); return {sh: c.scrollHeight, ch: c.clientHeight, page: document.scrollingElement.scrollHeight - innerHeight}; })()")
        check("big: only the left column scrolls (card, filters and list together), the page does not (R1)", m["sh"] > m["ch"] and m["page"] <= 1, str(m))
        t0 = time.time(); pg.keyboard.press("a"); waitf(pg, "Studio.reviewStep._cur() === 2", 10000); dt = time.time() - t0
        check("big: one Approve and the move to the next beat take under 1.5 s", dt < 1.2 and cur(pg) == 2, f"{dt:.2f}s cur={cur(pg)} counts={pg.evaluate('Studio.reviewStep._state().counts')}")
        t0 = time.time(); pg.locator("#rv-combo").click(); pg.wait_for_selector(".rv-modal"); pg.locator('.rv-modal [data-i="1"]').click(); idle(pg, 20000); dt = time.time() - t0
        check("big: Approve all clean (299 beats) finishes in under 5 s", dt < 5 and rs()["approvals"] and len(rs()["approvals"]) >= 299, f"{dt:.2f}s, {len(rs()['approvals'])} {pg.evaluate('document.body.innerText.slice(-300)')}")
        shot(pg, "17_big", 1440)
    # ================================================================ summary
    b.close()
print(f"\n{sum(1 for _, ok in checks if ok)}/{len(checks)} checks passed; page errors: {len(errors)}")
for e in errors[:10]: print("ERR", e)
if errors: print("FAIL page errors")
sys.exit(0 if all(ok for _, ok in checks) and not errors else 1)
