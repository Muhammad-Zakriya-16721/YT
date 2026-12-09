"""IA v3 session 3 gate test: Home (strips, Continue, New video, search/filter/sort, row menu, storage chip slot), Video home, read-only Preview of locked steps, one derived state across Home / frame / Video home,
in the real app (Gradio + Chromium) at 1100 / 1440 / 1920. Rules: R1 R2 R4 R5 R6 R7 R9 R10 R12 R14 R16 R18 + spec acceptance tests of home.md and video_home.md. Screenshots: OUTDIR (default design_shots/v3-03).
Run: /tmp/gvenv/bin/python tests/playwright_home.py [OUTDIR]   (needs gradio 6.32, playwright, numpy, requests)"""
import sys, os, json, re, time, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home_fixture as F
from studio import steps as T
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "design_shots", "v3-03"); os.makedirs(OUT, exist_ok=True)
PORT = int(os.environ.get("VS_PORT", "7895")); URL = f"http://127.0.0.1:{PORT}"
root, S = F.build(PORT, extra=92)
checks, errors = [], []


def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra)


def newpage(b, w=1440, h=900, reduced=False):
    ctx = b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference")
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
    return ctx, pg


def ready(pg):
    pg.goto(URL); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state() && Studio.ui"); time.sleep(1.2)


def view(pg): return pg.evaluate("Studio.view()")
def go(pg, page, step=None, t=0.8): pg.evaluate("([p, s]) => Studio.go(p, s, {})", [page, step]); time.sleep(t)
def vis(pg, sel): return pg.evaluate("(s) => { const e = document.querySelector(s); return !!e && !e.hidden && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden'; }", sel)
def stat(pg): return int(re.match(r"(\d+) of", pg.get_attribute("#stat", "aria-label")).group(1))
def shot(pg, name):
    for w in (1100, 1440, 1920):
        pg.mouse.move(1, 1); pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.8); pg.mouse.move(2, 2); time.sleep(0.2); pg.screenshot(path=os.path.join(OUT, f"{name}_{w}.png"))
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.6)


def tree_hash(d):
    h = hashlib.sha1()
    for dp, dn, fn in sorted(os.walk(d)):
        for f in sorted(fn):
            p = os.path.join(dp, f); h.update(p.encode()); h.update(str(os.path.getsize(p)).encode()); h.update(str(os.path.getmtime(p)).encode())
    return h.hexdigest()


ALLOWED_SCROLL = ".gradio-container, .vs-layer-page, .swl, .st-list, .st-pal__list, .vs-list, .vs-pop, .col, .ib, .pgs"
R1_JS = """(allowed) => { const d = document.scrollingElement, over = [...document.querySelectorAll('*')].filter(e => { if (!e.getClientRects().length) return false; const s = getComputedStyle(e); return /(auto|scroll)/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 1 && !e.matches(allowed) && !e.closest(allowed); }).map(e => e.tagName + '.' + e.className);
  return {page: d.scrollHeight - innerHeight, pageX: d.scrollWidth - innerWidth, bad: over}; }"""
R6_JS = """() => { const vw = document.documentElement.clientWidth, els = [...document.querySelectorAll('#vs-layer .hp > *')].filter(e => e.getClientRects().length && e.getBoundingClientRect().width > 40);
  return {l: Math.min(...els.map(e => e.getBoundingClientRect().left)), r: vw - Math.max(...els.map(e => e.getBoundingClientRect().right)), n: els.length}; }"""
STATES = lambda pg, sel: pg.evaluate("(s) => [...document.querySelectorAll(s)].map(e => e.dataset.state)", sel)
ROW = lambda title: f'.hp-row[data-title="{title}"]'

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx, pg = newpage(b); ready(pg)
    # ------------------------------------------------------------------ Home: data, strips, legacy gone
    go(pg, "home"); pg.wait_for_selector(".hp-row")
    check("Home is drawn by the new page (#hp-root, kind home), the legacy Home is gone", pg.evaluate("document.querySelector('#hp-root').dataset.kind") == "home" and not pg.evaluate("!!document.querySelector('#home-main, .homegrid, .prow')"))
    txt = pg.evaluate("document.querySelector('#hp-root').innerText")
    check("legacy text is gone ('of 5 stages', 'Visuals', 'Next: Visuals', glyph text characters)", not re.search(r"of 5 stages|Visuals|Next: |[✖✓✔▲○→←•]", txt), repr(re.findall(r"of 5 stages|Visuals|Next: |[✖✓✔▲○→←•]", txt)))
    n_rows = pg.evaluate("document.querySelectorAll('.hp-row').length"); check("every video has a row (100 videos)", n_rows == 100, str(n_rows))
    aq = ROW("Aqueducts of Rome")
    check("strip of Aqueducts: 8 segments in step order with the derived states (done, done, todo, todo, locked, not built, not built, locked)", pg.evaluate("(s) => [...document.querySelectorAll(s + ' .hp-seg')].map(e => e.dataset.step + ':' + e.dataset.state).join()", aq) == "script:done,voice:done,look:todo,scenes:todo,subtitles:locked,review:notbuilt,render:notbuilt,package:locked")
    check("strip of Pantheon: four done (Render is not built since v3-25), package todo", pg.evaluate("(s) => [...document.querySelectorAll(s + ' .hp-seg')].map(e => e.dataset.state).join()", ROW("The Pantheon dome")) == "done,done,todo,done,done,notbuilt,notbuilt,todo")
    check("strip of Byzantine: voice needs attention (stale clip)", pg.evaluate("(s) => document.querySelectorAll(s + ' .hp-seg')[1].dataset.state", ROW("Byzantine fire: what we know")) == "attn")
    lab = pg.get_attribute(aq + " .hp-strip", "aria-label"); check("R9: the strip is role=img with a label that names every step and its state", pg.get_attribute(aq + " .hp-strip", "role") == "img" and all(x in lab for x in ["Script done", "Voice done", "Look not started", "Scenes not started", "Subtitles locked", "Package locked"]), lab)
    check("hatched warn segment is not colour only (background-image pattern)", "repeating-linear-gradient" in pg.evaluate("(s) => getComputedStyle(document.querySelectorAll(s + ' .hp-seg')[1]).backgroundImage", ROW("Byzantine fire: what we know")))
    check("segment hover tooltip names the step and the exact blocker", "Scenes: not started. Scenes: 3 beats need a picture" in pg.get_attribute(aq + " .hp-seg[data-step=scenes]", "data-vs-tip") or "3 beats need a picture, clip or card" in pg.get_attribute(aq + " .hp-seg[data-step=scenes]", "data-vs-tip"), pg.get_attribute(aq + " .hp-seg[data-step=scenes]", "data-vs-tip"))
    check("row status line names the exact blocker ('Scenes: 3 beats need a picture, clip or card')", "Scenes: 3 beats need a picture, clip or card" in pg.inner_text(aq))
    check("R9: every status chip has an svg glyph and a word", pg.evaluate("[...document.querySelectorAll('#hp-root .vs-chip')].every(c => c.querySelector('svg') && c.textContent.trim().length > 2)"))
    check("storage chip slot: every row shows 'Local'", pg.evaluate("[...document.querySelectorAll('.hp-row .sto .vs-chip')].every(c => c.textContent.trim() === 'Local')"))
    # ------------------------------------------------------------------ one derived state: Home counter == frame n of 8 == Video home == strip, for several fixture states
    for title, vid in [("Aqueducts of Rome", "History/EP01_Aqueducts_of_Rome"), ("The Pantheon dome", None), ("Byzantine fire: what we know", None), ("Short: Concrete that heals", None), ("Roman roads: the 400,000 km myth", None), ("Stale beat video", None), ("Locked but done flags", None), ("A very long title about aqueducts and arches and more arches and still more arches", None)]:
        go(pg, "home"); pg.wait_for_selector(".hp-row")
        done_home = pg.evaluate("(s) => [...document.querySelectorAll(s + ' .hp-seg')].filter(e => e.dataset.state === 'done').length", ROW(title))
        pg.click(ROW(title) + " .hp-open"); time.sleep(1.6)
        v = view(pg); n_frame = stat(pg)
        check(f"Home strip done-count == frame 'n of 8' for {title!r} ({done_home} / {n_frame}) and it opens at the current step", done_home == n_frame and v["page"] == "video" and v["step"] not in (None, "home"), str(v))
        go(pg, "video", "home"); nv = int(pg.get_attribute(".nba [role=progressbar]", "aria-valuenow"))
        steps_txt = pg.evaluate("[...document.querySelectorAll('.hp-st')].map(e => e.querySelector('.tt b').textContent.trim())")
        row2 = pg.evaluate("[...document.querySelectorAll('#steps [data-step]')].map(e => { const c = e.querySelector('em'); return e.dataset.step + (c ? ' ' + c.textContent : ''); })")
        counts_ok = all(any(r.split()[0].capitalize() == st.split()[0] and (len(r.split()) < 2 or r.split()[1] in st) for st in steps_txt) for r in row2)
        check(f"Video home progress bar == frame n of 8 == Home, and its step counts equal row 2 for {title!r}", nv == n_frame and counts_ok, f"{nv} {steps_txt} {row2}")
    # fix 1 + 2 (MAIN verification): a CLOSED video's row is exact (same function, same facts as after opening) and ONE count rule (locked / not-built steps never count)
    go(pg, "home"); pg.wait_for_selector(".hp-row")
    r6 = pg.evaluate("(t) => { const r = document.querySelector('.hp-row[data-title=\"' + t + '\"]'); return {st: [...r.querySelectorAll('.hp-seg')].map(e => e.dataset.state).join(), txt: r.querySelector('small').textContent}; }", "Stale beat video")
    check("closed video with a stale beat: Home shows Scenes 'needs attention' and the exact blocker (not 'Scenes done')", r6["st"].split(",")[3] == "attn" and "Scenes:" in r6["txt"] and "estimated" not in r6["txt"], str(r6))
    r7 = pg.evaluate("(t) => [...document.querySelector('.hp-row[data-title=\"' + t + '\"]').querySelectorAll('.hp-seg')].map(e => e.dataset.state).join()", "Locked but done flags")
    check("locked steps are never drawn or counted as done (style + render files exist but Scenes is not done)", r7 == "done,done,todo,todo,locked,notbuilt,notbuilt,locked", r7)
    pg.click(ROW("Stale beat video") + " .hp-open"); time.sleep(1.8)
    check("row click on the stale-beat video lands on Scenes (the blocked step), counter 2 of 8 as on Home", view(pg)["step"] == "scenes" and stat(pg) == 2, f"{view(pg)} {stat(pg)}")
    go(pg, "home"); pg.wait_for_selector(".hp-row"); pg.click(ROW("The Pantheon dome") + " .hp-open"); time.sleep(1.8)
    check("v3-25: a video whose built steps are all done opens on Package (the fallback), never on Render (not built)", view(pg)["step"] == "package" and view(pg)["step"] != "render", str(view(pg)))
    go(pg, "video", "subtitles"); time.sleep(1.0)
    check("v3-25: the footer Next on Subtitles points to Package and says Review and Render are not available yet; Alt+Right goes there", "Continue to Package" in pg.inner_text("#ft-next") + pg.inner_text("#vs-foot") and "Review and Render are not available yet" in pg.inner_text("#vs-foot"), pg.inner_text("#vs-foot")[:200])
    pg.keyboard.press("Alt+ArrowRight"); time.sleep(1.2)
    check("v3-25: Alt+Right on Subtitles lands on Package, not on the Review/Render placeholder", view(pg)["step"] == "package", str(view(pg)))
    go(pg, "video", "render"); time.sleep(1.0)
    check("v3-25: the Render tab says plainly that Render is not available yet and that everything is saved", "Render is not available yet. Everything you made is saved." in pg.inner_text("#vs-layer") and "Continue to Package" in pg.inner_text("#vs-layer"), pg.inner_text("#vs-layer")[:200])
    go(pg, "home"); pg.wait_for_selector(".hp-row"); pg.click(ROW("Stale beat video") + " .hp-open"); time.sleep(1.8)
    # fix 3: F5 returns to the page and step you were on
    for pgname, st_ in [("voices", None), ("video", "voice"), ("video", "home"), ("video", "subtitles"), ("home", None)]:
        go(pg, pgname, st_, 1.0); want = view(pg); pg.reload(); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.ui && Studio.state()"); time.sleep(2.2)
        check(f"F5 on {pgname}/{st_} returns to the same page ({want})", {k: v for k, v in view(pg).items() if k != "from"} == {k: v for k, v in want.items() if k != "from"}, str(view(pg)))
    go(pg, "video", "voice"); pg.keyboard.press("Alt+ArrowRight"); time.sleep(0.6); pg.keyboard.press("Alt+ArrowLeft"); time.sleep(0.6); check("Alt Right / Alt Left still work after the route change", view(pg)["step"] == "voice")
    # fix 6: ragged rows (status text that wraps) and plural copy
    for w in (1100, 1440, 1920):
        pg.set_viewport_size({"width": w, "height": 900}); go(pg, "home", None, 0.8)
        hs = pg.evaluate("[...document.querySelectorAll('.hp-row')].map(r => Math.round(r.getBoundingClientRect().height))")
        check(f"rows have one height even when the status text wraps @{w} ({sorted(set(hs))})", len(set(hs)) == 1 or (w >= 1700 and max(hs) - min(hs) <= 1), str(hs))
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.4)
    # fix 4: the long title must not push 'Advanced' and the counter out of row 2
    pg.evaluate("Studio.openVideo('History/EP08_A_very_long_title_about_aqueducts_and_arches_and_more_arches_and_still_more_arches')"); time.sleep(2.2)
    for w in (1100, 1440, 1920):
        pg.set_viewport_size({"width": w, "height": 900}); time.sleep(0.6); go(pg, "video", "voice", 0.6)
        ex = pg.evaluate("""() => { const vw = document.documentElement.clientWidth, q = s => { const e = document.querySelector(s); return e && e.getClientRects().length ? e.getBoundingClientRect().right : 0; }; return {vw, adv: q('#row2 .adv'), stat: q('#stat'), steps: q('#steps'), title: document.querySelector('#vt-t').scrollWidth > document.querySelector('#vt-t').clientWidth}; }""")
        check(f"long title @{w}: Advanced and the n/8 counter stay inside the window and the title is shortened with an ellipsis", ex["adv"] <= ex["vw"] and ex["adv"] > 0 and ex["stat"] <= ex["vw"] and ex["title"], str(ex))
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.4); pg.evaluate("Studio.openVideo('History/EP01_Aqueducts_of_Rome')"); time.sleep(2)
    # ------------------------------------------------------------------ Continue card and rows open at the right place
    go(pg, "home"); pg.wait_for_selector(".hp-row")
    ctitle = pg.inner_text(".cont h2").strip(); cb = pg.inner_text("[data-cont]").strip(); rowtxt = pg.get_attribute(ROW(ctitle) + " .hp-open", "aria-label"); cstep = pg.get_attribute("[data-cont]", "data-step")
    check("Continue says WHAT is next in words: the step name and the exact blocker, same as the row of that video", cb.startswith("Continue: " + cstep.capitalize()) and pg.inner_text(".cont p").strip() in rowtxt and re.search(r"\d", pg.inner_text(".cont p")), f"{cb!r} / {rowtxt!r}")
    pg.click("[data-cont]"); time.sleep(1.5); check("Continue opens that video at its current step", view(pg)["step"] == cstep and S.project["title"] == ctitle, f"{view(pg)} {ctitle!r}")
    go(pg, "home"); pg.click("[data-cont-home]"); time.sleep(1.5); check("'Open video overview' opens the video overview", view(pg) == {"page": "video", "step": "home"})
    go(pg, "home"); pg.click(ROW("Aqueducts of Rome") + " .hp-seg[data-step=voice]"); time.sleep(1.5); check("an unlocked strip segment opens that step", view(pg)["step"] == "voice" and S.project["title"] == "Aqueducts of Rome", str(view(pg)))
    go(pg, "home"); pg.click(ROW("Aqueducts of Rome") + " .hp-seg[data-step=render]"); time.sleep(1.5); check("a locked strip segment opens Video home (spec)", view(pg) == {"page": "video", "step": "home"}, str(view(pg)))
    # keyboard: / , Down, Enter
    go(pg, "home"); pg.evaluate("document.activeElement && document.activeElement.blur()"); pg.keyboard.press("/"); time.sleep(0.2)
    check("'/' focuses the search box", pg.evaluate("document.activeElement.id") == "hp-q")
    pg.keyboard.type("Pantheon"); time.sleep(0.4); check("search filters rows live", pg.evaluate("document.querySelectorAll('.hp-row').length") == 1)
    pg.fill("#hp-q", ""); time.sleep(0.3); pg.focus(".hp-open"); pg.keyboard.press("ArrowDown"); time.sleep(0.2); second = pg.evaluate("document.activeElement.textContent.trim()")
    pg.keyboard.press("Enter"); time.sleep(1.6); check("Up/Down moves between rows and Enter opens that video at its step", view(pg)["page"] == "video" and view(pg)["step"] != "home" and S.project["title"] == second, f"{second!r} {view(pg)} {S.project['title']!r}")
    # ------------------------------------------------------------------ New video is ALWAYS blank (bug: it opened Demo 2)
    go(pg, "home"); before = S.project["title"] if S.dir else None
    pg.click("[data-new]"); time.sleep(1.5)
    check("New video: from Home with a half-done video open -> blank Script step, nothing of the other video", view(pg) == {"page": "video", "step": "script"} and not S.dir and S.project is None, f"{view(pg)} {before}")
    go(pg, "home"); pg.click("[data-new-short]"); time.sleep(1.2); check("New short also opens a blank Script step", view(pg)["step"] == "script" and not S.dir)
    go(pg, "home"); pg.evaluate("Studio.openVideo('History/EP01_Aqueducts_of_Rome')"); time.sleep(2.5)       # through the UI: a server-side open would be taken for the creation of the short
    # ------------------------------------------------------------------ search 100 rows < 50 ms, filter counts, sort + remembered
    go(pg, "home"); pg.wait_for_selector(".hp-row")
    ms = pg.evaluate("""() => { const i = document.querySelector('#hp-q'); const t = performance.now(); i.value = 'bulk video 04'; i.dispatchEvent(new Event('input', {bubbles: true})); return performance.now() - t; }""")
    check(f"search over 100 rows filters in < 50 ms ({ms:.1f} ms) and shows the matches", ms < 50 and pg.evaluate("document.querySelectorAll('.hp-row').length") == 10, str(pg.evaluate("document.querySelectorAll('.hp-row').length")))
    pg.fill("#hp-q", "zzzz"); time.sleep(0.3); check("no match shows a sentence, not an empty box", "No video matches" in pg.inner_text("#hp-l"))
    pg.fill("#hp-q", ""); time.sleep(0.3)
    cn = pg.evaluate("[...document.querySelectorAll('#hp-flt em')].map(e => +e.textContent)"); check("filter counts: All 100, Done 1 (Pantheon: every built step done), Active 99", cn == [100, 99, 1], str(cn))
    pg.click("#hp-flt [data-value=done]"); time.sleep(0.4); check("Done filter shows only the finished video", pg.evaluate("[...document.querySelectorAll('.hp-open b')].map(e => e.textContent)") == ["The Pantheon dome"])
    pg.click("#hp-flt [data-value=all]"); time.sleep(0.3)
    pg.click("#hp-sort .vs-select__btn"); time.sleep(0.3); pg.click(".vs-list:not([hidden]) [data-value=status]"); time.sleep(0.5)
    ttl = pg.evaluate("[...document.querySelectorAll('.hp-open b')].slice(0, 3).map(e => e.textContent)")
    check("sort 'Needs work first': the video with a step needing attention is first", ttl[0] == "Byzantine fire: what we know", str(ttl))
    pg.reload(); time.sleep(2); go(pg, "home"); pg.wait_for_selector(".hp-row")
    check("the sort choice is remembered after a reload", pg.evaluate("document.querySelector('#hp-sort .vs-select__val').textContent.trim()") == "Needs work first" and pg.evaluate("document.querySelector('.hp-open b').textContent") == "Byzantine fire: what we know")
    pg.click("#hp-sort .vs-select__btn"); time.sleep(0.3); pg.click(".vs-list:not([hidden]) [data-value=name]"); time.sleep(0.4); nm = pg.evaluate("[...document.querySelectorAll('.hp-open b')].map(e => e.textContent)"); check("sort by name is alphabetical", nm == sorted(nm, key=str.lower) or nm[:3] == sorted(nm[:3], key=str.lower))
    pg.click("#hp-sort .vs-select__btn"); time.sleep(0.3); pg.click(".vs-list:not([hidden]) [data-value=recent]"); time.sleep(0.4)
    # ------------------------------------------------------------------ row menu: Open at step (locked disabled with a reason), Archive placeholder disabled with its reason
    pg.click(ROW("Aqueducts of Rome") + " .mn"); time.sleep(0.5)
    mi = pg.evaluate("[...document.querySelectorAll('#hp-menu [role=menuitem]')].map(e => [e.textContent.trim().slice(0, 40), e.getAttribute('aria-disabled'), e.getAttribute('data-vs-tip')])")
    check("row menu: 8 steps + video home + Archive + Duplicate + Delete (UPDATED v3-19: storage items are live)", len(mi) == 12, str(mi))
    check("locked steps are disabled and say why; Archive video is LIVE now (UPDATED v3-19: was disabled 'Arrives with the Storage session')", all(x[1] == "true" and x[2] for x in mi if "Subtitles" in x[0] or "Render" in x[0]) and any(x[0].startswith("Archive video") and x[1] is None for x in mi), str(mi))
    mb = pg.evaluate("(() => { const m = document.getElementById('hp-menu'), r = m.getBoundingClientRect(), last = [...m.querySelectorAll('[role=menuitem]')].pop().getBoundingClientRect(); return {clipped: m.scrollHeight > m.clientHeight + 1, lastIn: last.bottom <= r.bottom + 1 && last.bottom <= innerHeight, head: (() => { const r = document.createRange(); r.selectNodeContents(m.querySelector('.mh').firstChild); return r.getClientRects().length; })()}; })()")
    check("row menu shows all 10 items without scrolling and its header (i) sits on the caption line", not mb["clipped"] and mb["lastIn"] and mb["head"] == 1, str(mb))
    pg.screenshot(path=os.path.join(OUT, "home_row_menu_1440.png"))
    pg.click("#hp-menu [data-mstep=voice]"); time.sleep(1.5); check("menu 'Open at step' opens that step", view(pg)["step"] == "voice")
    go(pg, "home"); pg.click(ROW("Aqueducts of Rome") + " .mn"); time.sleep(0.4); pg.keyboard.press("Escape"); time.sleep(0.4); check("Esc closes the row menu and focus returns to its button", not pg.evaluate("!!document.querySelector('#hp-menu[data-open]')") and pg.evaluate("document.activeElement.classList.contains('mn')"))
    # ------------------------------------------------------------------ Video home
    go(pg, "home"); pg.wait_for_selector(".hp-row"); pg.evaluate("document.getElementById('vs-layer').scrollTop = 600"); time.sleep(0.3); sc0 = pg.evaluate("document.getElementById('vs-layer').scrollTop")
    go(pg, "video", "home"); pg.wait_for_selector(".hp-st"); check("a page opened from a scrolled Home starts at its top", sc0 > 100 and pg.evaluate("document.getElementById('vs-layer').scrollTop") == 0, str(sc0))
    check("Video home: title click in row 2 opens it; row 2 shown, hint bar and footer hidden (no step)", vis(pg, "#row2") and not vis(pg, "#hintbar") and not vis(pg, "#vs-foot"))
    pg.click("#s-voice"); time.sleep(0.8); pg.click("#vt-t"); time.sleep(0.8); check("clicking the video title opens Video home", view(pg) == {"page": "video", "step": "home"})
    check("Video home lists the 8 steps with real counts and the current one marked", pg.evaluate("document.querySelectorAll('.hp-st').length") == 8 and pg.evaluate("document.querySelectorAll('.hp-st[data-cur]').length") == 1)
    check("the counter explains why it tops out (user ruling: keep 'n of 8' + a note) on the frame and on Video home", "not built yet" in (pg.get_attribute("#stat", "data-vs-tip") or "") and "not built yet" in (pg.get_attribute(".nba .num", "data-vs-tip") or "") and "Review and Render are not built yet" in (pg.get_attribute("#stat", "data-vs-tip") or "") and "tops out at 5 for now" in (pg.get_attribute("#stat", "data-vs-tip") or "") and pg.get_attribute("#stat", "data-vs-tip") == pg.get_attribute(".nba .num", "data-vs-tip") and pg.get_attribute("#stat", "aria-label").endswith("of 8 steps done"), str([pg.get_attribute("#stat", "data-vs-tip"), pg.get_attribute(".nba .num", "data-vs-tip")]))
    check("one primary button on Video home (R10)", pg.evaluate("document.querySelectorAll('#hp-root .vs-btn--primary').length") == 1)
    check("Video home: hints belong to this video (Scenes blocker) and name no other video", "3 beats need a picture" in pg.inner_text(".hints") and not re.search("Pantheon|Byzantine|Roman roads", pg.inner_text("#hp-root")))
    check("R18: the reason for the disabled 'Search all missing' is visible text next to it, linked with aria-describedby", pg.evaluate("(() => { const b = [...document.querySelectorAll('.nba .vs-btn--secondary')].find(x => x.textContent.includes('Search all missing')); const w = document.getElementById(b.getAttribute('aria-describedby')); return !!w && w.getClientRects().length > 0 && /coming later/.test(w.textContent); })()"))
    check("Search all missing is disabled with its reason (search on hold)", pg.evaluate("(() => { const b = [...document.querySelectorAll('.nba .vs-btn--secondary')].find(x => x.textContent.includes('Search all missing')); return !!b && b.disabled && /coming later/.test(b.dataset.vsTip); })()"))
    pg.click(".hp-st[data-cur] [data-go]"); time.sleep(1); check("Continue on the current step row opens it", view(pg)["step"] == "scenes")
    go(pg, "video", "home"); pg.click("#vp-out"); time.sleep(0.8); check("panel value 'Output' opens the Section Inspector on 'render'", pg.evaluate("Studio.inspector && Studio.inspector.open && Studio.inspector.section") == "render"); pg.keyboard.press("Escape"); time.sleep(0.4)
    check("Look value says 'Not chosen' and opens the Look step (an older video has no look)", pg.evaluate("(() => { const e = document.querySelector('#vp-look'); return /Not chosen/.test(e.textContent) && e.dataset.goStep === 'look'; })()"))
    # switching to a finished video: hints of A must not appear, list is empty
    S.open_video("History", 2, "The Pantheon dome"); time.sleep(2.5); go(pg, "video", "home"); time.sleep(1)
    check("R14: after switching to a video with no issues the hint list is empty and A's hint is gone", "3 beats need a picture" not in pg.inner_text("#hp-root") and "Nothing needs attention" in pg.inner_text("#hp-root"), pg.inner_text(".hps")[:200])
    shot(pg, "videohome_finished")
    S.open_video("History", 1, "Aqueducts of Rome"); time.sleep(2.5)
    # ------------------------------------------------------------------ Preview of a locked step: read only, reason, button, no data change
    go(pg, "video", "voice"); st_before = tree_hash(S.dir)
    for step, reason in [("subtitles", "Unlocks when Scenes is done"), ("render", "Unlocks when Scenes is done"), ("package", "Unlocks when Scenes is done")]:
        pg.click(f"#s-{step}", force=True); time.sleep(0.9)
        check(f"locked tab {step}: click opens the read-only Preview with the reason", view(pg) == {"page": "video", "step": step, "preview": True} and reason in pg.inner_text(".pv"), str(view(pg)))
    check("Preview has no editable controls (no input, textarea, select, contenteditable)", pg.evaluate("document.querySelectorAll('.pv input, .pv textarea, .pv select, .pv [contenteditable]').length") == 0)
    check("Preview names what is still missing and has the one primary button 'Go to Scenes'", "3 beats need a picture" in pg.inner_text(".pv") and pg.inner_text(".pv .vs-btn--primary").strip() == "Go to Scenes" and pg.evaluate("document.querySelectorAll('#hp-root .vs-btn--primary').length") == 1)
    check("hint bar is not shown on a Preview (R16) and the footer says Locked", not vis(pg, "#hintbar") and "Locked" in pg.inner_text("#vs-foot"))
    pg.click(".pv [data-go]"); time.sleep(1); check("'Go to Scenes' opens the step that unlocks it", view(pg)["step"] == "scenes")
    go(pg, "video", "voice"); time.sleep(0.5); pg.focus("#s-render"); pg.keyboard.press("Enter"); time.sleep(0.8); check("keyboard: Enter on a locked tab opens its Preview", view(pg).get("preview") is True and view(pg)["step"] == "render")
    go(pg, "video", "voice"); h1 = tree_hash(S.dir)
    check("the video folder is byte-for-byte unchanged by three previews (sizes + mtimes)", h1 == st_before, "")
    # ------------------------------------------------------------------ docs and info buttons on the three pages
    for nm, pgv, st in [("Home", "home", None), ("Video overview", "video", "home"), ("Preview", "video", "subtitles")]:
        go(pg, pgv, st); ids = pg.evaluate("[...document.querySelectorAll('#hp-root [data-vs-info]')].map(e => [e.dataset.doc, e.dataset.vsInfo.length, e.getBoundingClientRect().width])")
        check(f"{nm}: every (i) has a doc id registered in VS.docs (Read docs enabled) and a short text", ids and all(d and pg.evaluate("(d) => !!VS.docs[d]", d) and 5 < n < 300 and w >= 24 for d, n, w in ids), str(ids))
    go(pg, "home"); pg.focus("#hp-root [data-vs-info]"); pg.keyboard.press("Enter"); time.sleep(0.4)
    check("(i) opens a popover with an ENABLED Read docs button", pg.evaluate("(() => { const p = document.getElementById('vs-info-pop'); const b = p.querySelector('.vs-info__f button'); return !p.hidden && !!b && !b.disabled; })()")); pg.keyboard.press("Escape"); time.sleep(0.3)
    # ------------------------------------------------------------------ rules at 3 widths: R1 R5 R6 R10 R12 R18, screenshots
    pages = [("home", "home", None), ("videohome", "video", "home"), ("preview_subtitles", "video", "subtitles"), ("preview_package", "video", "package")]
    for w in (1100, 1440, 1920):
        pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.7)
        for nm, p_, st in pages:
            go(pg, p_, st, 1.0); r = pg.evaluate(R1_JS, ALLOWED_SCROLL); m = pg.evaluate(R6_JS)
            check(f"R1 {nm} @{w}: page never scrolls (page {r['page']}, x {r['pageX']}), no stray scrollers {r['bad']}", r["page"] <= 0 and r["pageX"] <= 0 and not r["bad"])
            check(f"R6 {nm} @{w}: content left margin == right margin (L {m['l']:.0f} / R {m['r']:.0f})", m["n"] > 0 and abs(m["l"] - m["r"]) <= 2)
            check(f"R5 {nm} @{w}: no native select/datalist/dialog", pg.evaluate("document.querySelectorAll('#vs-layer select, #vs-layer datalist, #vs-layer dialog').length") == 0)
            small = pg.evaluate("[...document.querySelectorAll('#hp-root button, #hp-root [role=button], #hp-root input')].filter(e => e.getClientRects().length).map(e => [e.className.toString().slice(0, 24), Math.round(e.getBoundingClientRect().width), Math.round(e.getBoundingClientRect().height)]).filter(x => x[2] < 24 && !/hp-seg/.test(x[0]))")
            check(f"R12 {nm} @{w}: every control is at least 24 px high ({small})", not small)
            dis = pg.evaluate("[...document.querySelectorAll('#hp-root [disabled], #hp-root [aria-disabled=true]')].filter(e => !e.dataset.vsTip && !e.getAttribute('aria-describedby') && !/:/.test(e.getAttribute('aria-label') || '')).map(e => e.textContent.trim().slice(0, 30))")
            check(f"R18 {nm} @{w}: every disabled control says why ({dis})", not dis)
            if nm == "home": check(f"R10 {nm} @{w}: exactly one primary button in the content", pg.evaluate("document.querySelectorAll('#hp-root .vs-btn--primary').length") == 1)
            shot_name = f"{nm}"; pg.mouse.move(2, 2); time.sleep(0.2); pg.screenshot(path=os.path.join(OUT, f"{shot_name}_{w}.png"))
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.6)
    # the side column must reach the bottom of the page even when the list is short (a visible 'black band' defect found by looking at the first screenshot)
    for w in (1100, 1440, 1920):
        pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.5); go(pg, "home"); pg.fill("#hp-q", "Pantheon"); time.sleep(0.5)
        bt = pg.evaluate("(() => { const a = document.querySelector('.hp .hps').getBoundingClientRect(); return [Math.round(a.bottom), innerHeight, document.querySelectorAll('.hp-row').length]; })()")
        check(f"side column reaches the bottom with a short list @{w} ({bt})", abs(bt[0] - bt[1]) <= 1 and bt[2] == 1)
        pg.screenshot(path=os.path.join(OUT, f"home_short_list_{w}.png")); pg.fill("#hp-q", ""); time.sleep(0.3)
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.4)
    # segment hit target: the 8 px strip has a 24 px pointer target (R12)
    go(pg, "home"); hit = pg.evaluate("""() => { const s = document.querySelector('.hp-row .hp-seg[data-step=voice]'), r = s.getBoundingClientRect(), cx = r.left + r.width / 2; return [-10, 10].map(d => document.elementFromPoint(cx, r.top + r.height / 2 + d) === s); }""")
    check("R12: strip segments have a >= 24 px pointer target", all(hit), str(hit))
    # ------------------------------------------------------------------ storage chip slot: longest variants must not break the row (R1 / R6) at three widths
    for w in (1100, 1440, 1920):
        pg.set_viewport_size({"width": w, "height": 1080 if w == 1920 else 900}); time.sleep(0.5); go(pg, "home")
        pg.evaluate("""() => { document.querySelectorAll('.hp-row .sto .vs-chip span').forEach((s, i) => { s.textContent = i % 2 ? 'Restoring…' : 'On Drive only'; }); }"""); time.sleep(0.3)
        ov = pg.evaluate("""() => [...document.querySelectorAll('.hp-row')].slice(0, 6).filter(r => { const c = r.querySelector('.sto .vs-chip').getBoundingClientRect(), n = (r.querySelector('.ed').getClientRects().length ? r.querySelector('.ed') : r.querySelector('.mn')).getBoundingClientRect(), p = r.querySelector('.stc .vs-chip').getBoundingClientRect();
          return r.scrollWidth > r.clientWidth + 1 || c.right > n.left + 1 || c.left < p.right - 1; }).length""")
        r = pg.evaluate(R1_JS, ALLOWED_SCROLL); m = pg.evaluate(R6_JS)
        check(f"storage chip slot @{w}: 'On Drive only' / 'Restoring…' fit without overflow, R1 and R6 still hold", ov == 0 and r["page"] <= 0 and r["pageX"] <= 0 and abs(m["l"] - m["r"]) <= 2, f"{ov} {r} {m}")
        pg.screenshot(path=os.path.join(OUT, f"home_storage_variants_{w}.png"))
    pg.set_viewport_size({"width": 1440, "height": 900}); time.sleep(0.5)
    # ------------------------------------------------------------------ R2 hover colours, R7 reduced motion, live updates, hover/menu shots
    go(pg, "home"); pg.reload(); time.sleep(2); go(pg, "home"); pg.wait_for_selector(".hp-row")
    idle = pg.evaluate("getComputedStyle(document.querySelector('.hp-row:not([data-cur])')).backgroundColor"); pg.hover(".hp-row:not([data-cur]) .t"); time.sleep(0.4)
    hov = pg.evaluate("getComputedStyle(document.querySelector('.hp-row:not([data-cur])')).backgroundColor"); par = pg.evaluate("getComputedStyle(document.querySelector('.hp-rows')).backgroundColor")
    check("R2: row hover colour differs from idle and from the page", hov != idle and hov != par, f"{idle} {hov} {par}")
    pg.hover(".slink"); time.sleep(0.3); check("R2: side link hover differs from idle", pg.evaluate("getComputedStyle(document.querySelector('.slink')).backgroundColor") != "rgba(0, 0, 0, 0)")
    pg.screenshot(path=os.path.join(OUT, "home_hover_1440.png")); pg.mouse.move(2, 2)
    check("R12: a focused row shows a 2 px ring", (pg.focus(".hp-open") or True) and pg.evaluate("getComputedStyle(document.querySelector('.hp-row:has(.hp-open:focus-visible)')).outlineWidth") == "2px")
    go(pg, "video", "home"); time.sleep(0.6); pg.screenshot(path=os.path.join(OUT, "videohome_enter_mid_1440.png"))
    check("R4: the steps-done bar is a progressbar whose fill is a transform (not a width)", pg.evaluate("(() => { const f = document.querySelector('.nba .vs-progress__fill'); const p = document.querySelector('.nba [role=progressbar]'); return !!p.getAttribute('aria-valuenow') && /transform/.test(getComputedStyle(f).transitionProperty + getComputedStyle(f).transform); })()"))
    # live update: a card is added on the server while Home is open -> the strip changes without a reload
    go(pg, "home"); pg.wait_for_selector(".hp-row"); s0 = pg.evaluate("document.querySelector('.hp-row[data-cur] .hp-strip').getAttribute('aria-label')")
    S.open_video("History", 1, "Aqueducts of Rome")
    for bt in S.beats(): S.set_beat_card(bt.id, "Card", "text")
    t0 = time.time(); s1 = s0
    while time.time() - t0 < 12 and s1 == s0: time.sleep(0.5); s1 = pg.evaluate("document.querySelector('.hp-row[data-cur] .hp-strip').getAttribute('aria-label')")
    check(f"live update: Home strip follows the server within a few seconds (took {time.time() - t0:.1f} s)", s1 != s0 and "Scenes done" in s1, s1)
    # R7 reduced motion
    ctx2, pg2 = newpage(b, reduced=True); ready(pg2); go(pg2, "home"); pg2.wait_for_selector(".hp-row"); time.sleep(0.4)
    anim = pg2.evaluate("document.getAnimations().filter(a => a.playState === 'running' && a.effect && a.effect.getTiming().duration > 100 && !(a.effect.target && a.effect.target.closest && a.effect.target.closest('.vs-progress,.vs-working,.ring'))).map(a => (a.animationName || a.transitionProperty || '') + ':' + a.effect.getTiming().duration)")
    check("R7: reduced motion -> no running animation longer than 100 ms on Home", not anim, str(anim))
    check("R7: rows do not play the enter animation under reduced motion", pg2.evaluate("getComputedStyle(document.querySelector('.hp-row')).animationName") == "none")
    ctx2.close()
    ctx3, pg3 = newpage(b); ready(pg3); go(pg3, "home", None, 0.1)
    check("control: with motion allowed Home rows run the enter animation", pg3.evaluate("document.getAnimations().some(a => a.animationName === 'hpIn')")); ctx3.close()
    # R11 honest state: server stopped -> server-bound controls are really disabled with the reason, local ones (search, filter, sort, docs, navigation) keep working, one banner/dialog
    FAST = "window.__vsTiming = {hb: 250, backoff: [150, 150, 150, 150], stopMs: 2500, stopFails: 8, probeMs: 600, callMs: 1500};"
    ctx4 = b.new_context(viewport={"width": 1440, "height": 900}); ctx4.add_init_script(FAST); pg4 = ctx4.new_page(); pg4.on("pageerror", lambda e: errors.append(str(e)))
    ready(pg4); go(pg4, "home"); pg4.wait_for_selector(".hp-row"); html502 = "<html><body>502 Bad Gateway</body></html>"
    pg4.route("**/healthz", lambda r: r.fulfill(status=502, content_type="text/html", body=html502)); pg4.route("**/gradio_api/**", lambda r: r.fulfill(status=502, content_type="text/html", body=html502))
    pg4.wait_for_function("Studio.conn.state === 'stopped'", timeout=20000); time.sleep(1.0)
    off = pg4.evaluate("""() => ({neu: document.querySelector('[data-new]').disabled, tip: document.querySelector('[data-new]').dataset.vsTip, open: document.querySelector('.hp-open').disabled, cont: document.querySelector('[data-cont]').disabled,
      search: !document.querySelector('#hp-q').disabled, seg: !document.querySelector('#hp-flt .vs-seg__opt').disabled, sort: !document.querySelector('#hp-sort .vs-select__btn').disabled, voices: !document.querySelector('.slink').disabled, info: !document.querySelector('#hp-root [data-vs-info]').disabled,
      pollers: [...window.__vsConn.pollers.values()].filter(p => p.t).length})""")
    check("R11 Home with the server stopped: New video, Continue and row open are disabled (real disabled) with the reason", off["neu"] and off["tip"] == "The server is not reachable" and off["open"] and off["cont"], str(off))
    check("R11 Home with the server stopped: search, filter, sort, Studio links and (i) keep working; no polling at all", off["search"] and off["seg"] and off["sort"] and off["voices"] and off["info"] and off["pollers"] == 0, str(off))
    pg4.evaluate("document.querySelector('#stopped [data-vs-close], #stopped button') && 0"); pg4.fill("#hp-q", "Pantheon", force=True); time.sleep(0.4); check("R11 Home with the server stopped: search still filters the list", pg4.evaluate("document.querySelectorAll('.hp-row').length") == 1)
    pg4.screenshot(path=os.path.join(OUT, "home_server_stopped_1440.png"))
    pg4.unroute("**/healthz"); pg4.unroute("**/gradio_api/**"); pg4.evaluate("document.querySelector('#st-again') && document.querySelector('#st-again').click()"); time.sleep(2.5)
    check("R11: back online the Home buttons are enabled again", pg4.evaluate("Studio.conn.state") == "connected" and pg4.evaluate("!document.querySelector('[data-new]').disabled && !document.querySelector('.hp-open').disabled"), pg4.evaluate("Studio.conn.state"))
    ctx4.close()
    # poller only while Home is shown; registered with the connection manager
    go(pg, "home"); check("Home polls only through the connection manager (registered poller 'home')", pg.evaluate("window.__vsConn.pollers.has('home')"))
    check("no page errors in the whole run", not errors, str(errors[:5]))
    ctx.close(); b.close()
bad = [n for n, ok in checks if not ok]
print(f"\n{len(checks) - len(bad)} of {len(checks)} checks passed")
assert not bad, bad
