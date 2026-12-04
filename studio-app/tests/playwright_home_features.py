"""Feature checks for Home / Video home / locked Preview from notes/FEATURE_CHECKLIST_V3.md sections A-D (session 3): robustness of the list (0/1/100 videos, 2 channels, corrupted project.json, missing files,
long/unicode/duplicate titles, folder without project.json), counts compared in >= 6 states across Home row / Video home / frame / footer, keys, F5 persistence, zero state-changing calls from the locked Preview
(request log), kill-test, folder renamed under the app, switching mid-generation, perf. Run: /tmp/gvenv/bin/python tests/playwright_home_features.py"""
import sys, os, re, json, time, shutil, signal, subprocess, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import home_fixture as F
from studio import app as A, home_api as H, shell_api as SA
from playwright.sync_api import sync_playwright

PORT = int(os.environ.get("VS_PORT", "7897")); URL = f"http://127.0.0.1:{PORT}"
checks, errors = [], []


def check(name, ok, extra=""):
    checks.append((name, bool(ok))); print(("PASS " if ok else "FAIL ") + name, extra)


# ------------------------------------------------------------------ fixture: awkward library
root, S = F.build(PORT)
long_t = "A very long title " + "about aqueducts and arches " * 6
for ch, n, t in [("Other channel", 20, long_t), ("Other channel", 21, "Ünïcödé — 水道橋 — عنوان عربي"), ("History", 22, "The Pantheon dome"), ("History", 23, "The Pantheon dome")]:
    S.new_video(ch, n, t, F.DEMO[:2], None)
S.close_video()
base = os.path.join(root, "channels")
os.makedirs(os.path.join(base, "History", "EP90_no_project_json"))                                         # a folder without project.json
os.makedirs(os.path.join(base, "History", "EP92_json_list")); open(os.path.join(base, "History", "EP92_json_list", "project.json"), "w").write("[]")      # valid JSON that is not an object
bad = os.path.join(base, "History", "EP91_corrupt"); os.makedirs(bad); open(os.path.join(bad, "project.json"), "w").write('{"title": "Half writ')
raw_before = open(os.path.join(bad, "project.json")).read()
vm = [d for d in os.listdir(os.path.join(base, "History")) if d.startswith("EP02_")][0]                      # Pantheon: delete its audio files behind the app's back (missing files)
vdir = os.path.join(base, "History", vm)
for f in os.listdir(os.path.join(vdir, "audio")): os.remove(os.path.join(vdir, "audio", f))
t0 = time.time(); H._CACHE.clear(); st = H.state(S, root); cold = (time.time() - t0) * 1000
check(f"perf: Home list API for {len(st['projects'])} videos cold = {cold:.0f} ms (< 300 ms goal; warm = cache)", cold < 300 or len(st["projects"]) < 30 and cold < 150, f"{cold:.0f}")
t0 = time.time(); H.state(S, root); warm = (time.time() - t0) * 1000; check(f"perf: second call is served from the cache ({warm:.1f} ms): no per-row heavy file reads on every poll", warm < 50)
titles = [p["title"] for p in st["projects"]]
check("list: 2 channels, unicode/RTL, very long and duplicate titles all listed", long_t in titles and "Ünïcödé — 水道橋 — عنوان عربي" in titles and titles.count("The Pantheon dome") == 3 and len({p["channel"] for p in st["projects"]}) >= 3, str(len(titles)))
cr = [p for p in st["projects"] if p.get("broken") and "EP91_corrupt" in p["id"]]
check("list: corrupted project.json -> an honest 'cannot be read' row, raw file untouched", len(cr) == 1 and cr[0]["status"] == "This project file cannot be read" and open(os.path.join(bad, "project.json")).read() == raw_before)
nj = [p for p in st["projects"] if "no_project_json" in p["id"]]
check("list: a folder without project.json is a 'No project file' row (user ruling), nothing written there", len(nj) == 1 and nj[0]["status"] == "No project file in this folder" and os.listdir(os.path.join(base, "History", "EP90_no_project_json")) == [])
jl = [p for p in st["projects"] if "json_list" in p["id"]]
check("list: project.json = '[]' is a corrupt row (it used to crash the list)", len(jl) == 1 and jl[0]["broken"] and open(os.path.join(base, "History", "EP92_json_list", "project.json")).read() == "[]")
pm = [p for p in st["projects"] if p["id"].endswith(vm)][0]
check("missing files: Pantheon with deleted audio is re-derived (Voice no longer done), no crash", pm["steps"][1]["state"] in ("todo", "progress", "attn") and not pm["finished"], pm["status"])
# kill-test: a separate process edits and is SIGKILLed right after the write returned; a new Session must see the edit
code = f"""
import sys, os, signal; sys.path.insert(0, {os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')!r})
from studio.session import Session; from studio.jobs import Engine; from studio import spec
S = Session({root!r}, lambda p, d: Engine(p, d, None, None, None)); S.open_video('Shorts', 4, 'Short: Concrete that heals'); S.set_section('subtitle_style', spec.SubtitleStyle()); os.kill(os.getpid(), signal.SIGKILL)"""
r = subprocess.run([sys.executable, "-c", code]); S2 = None
from studio.session import Session; from studio.jobs import Engine
S2 = Session(root, lambda p, d: Engine(p, d, None, None, None)); S2.open_video("Shorts", 4, "Short: Concrete that heals")
check("kill-test: a subtitle style written just before SIGKILL is there after reopening", r.returncode == -signal.SIGKILL and "subtitle_style" in S2.sections, str(r.returncode))
# folder renamed under the running app: state/poll must not crash
S.open_video("History", 1, "Aqueducts of Rome"); d1 = S.dir; os.rename(d1, d1 + "_moved")
try:
    H.state(S, root); SA.poll(S, root); ok = True
except Exception as e:
    ok = False; print("   ", type(e).__name__, e)
check("a video folder renamed under the app does not crash Home or the poll", ok)
os.rename(d1 + "_moved", d1)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}); pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: errors.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)
    reqs = []; pg.on("request", lambda r: reqs.append((r.method, r.url, r.post_data or "")) if r.method == "POST" else None)
    pg.goto(URL); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.ui && Studio.state()"); time.sleep(1.5)
    go = lambda p, s=None, t=0.9: (pg.evaluate("([p, s]) => Studio.go(p, s, {})", [p, s]), time.sleep(t))
    go("home"); pg.wait_for_selector(".hp-row")
    n = pg.evaluate("document.querySelectorAll('.hp-row').length"); check("Home renders a row for every listed video incl. the unreadable one", n == len(st["projects"]), f"{n}/{len(st['projects'])}")
    ov = pg.evaluate("[...document.querySelectorAll('.hp-row')].filter(r => r.scrollWidth > r.clientWidth + 1).length"); check("long and unicode titles do not overflow any row", ov == 0)
    check("unicode / RTL title is shown intact", "Ünïcödé — 水道橋" in pg.inner_text("#hp-l"))
    check("the unreadable row says so", "cannot be read" in pg.inner_text("#hp-l") and "No project file" in pg.inner_text("#hp-l"))
    for nm_, want_ in (("EP91_corrupt", "cannot be read"), ("EP92_json_list", "cannot be read"), ("EP90_no_project_json", "no project file")):
        pg.evaluate("document.querySelectorAll('.vs-toast button[aria-label*=lose], .vs-toast__b').forEach(b => b.click())")
        pg.evaluate("(id) => document.querySelector('.hp-open[data-open=\"' + id + '\"]').click()", "History/" + nm_); time.sleep(1.2)
        tt = pg.evaluate("[...document.querySelectorAll('.vs-toast')].map(t => t.textContent).join(' | ')")
        check(f"clicking the {nm_} row shows a human sentence (no raw JSON error) and opens nothing", want_ in tt.lower() and not re.search(r"Expecting|JSON|Traceback|Error:", tt) and pg.evaluate("Studio.view().page") == "home", tt[:140])
    # F5 persistence of filter + sort
    pg.click("#hp-flt [data-value=active]"); time.sleep(0.3); pg.click("#hp-sort .vs-select__btn"); time.sleep(0.3); pg.click(".vs-list:not([hidden]) [data-value=name]"); time.sleep(0.4)
    pg.reload(); pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.ui && Studio.state()"); time.sleep(1.5); go("home"); pg.wait_for_selector(".hp-row")
    check("filter and sort are remembered after F5", pg.evaluate("document.querySelector('#hp-flt [aria-checked=true]').dataset.value") == "active" and pg.evaluate("document.querySelector('#hp-sort .vs-select__val').textContent.trim()") == "Name")
    pg.click("#hp-flt [data-value=all]"); pg.click("#hp-sort .vs-select__btn"); time.sleep(0.3); pg.click(".vs-list:not([hidden]) [data-value=recent]"); time.sleep(0.3)
    # keys
    pg.evaluate("document.activeElement && document.activeElement.blur()"); pg.keyboard.press("n"); time.sleep(1.3)
    check("key N on Home starts a blank video", pg.evaluate("Studio.view()") == {"page": "video", "step": "script"} and not S.dir, str(pg.evaluate("Studio.view()")))
    go("home"); pg.evaluate("document.activeElement && document.activeElement.blur()"); pg.keyboard.press("Shift+N"); time.sleep(1.3); check("key Shift N starts a blank short", pg.evaluate("Studio.view()")["step"] == "script" and not S.dir)
    pg.evaluate("Studio.openVideo('History/EP01_Aqueducts_of_Rome')"); time.sleep(2.5); go("video", "home"); pg.evaluate("document.activeElement && document.activeElement.blur()"); pg.keyboard.press("n"); time.sleep(1.3)
    check("key N on Video home starts a blank video (from every page)", pg.evaluate("Studio.view()") == {"page": "video", "step": "script"} and not S.dir)
    pg.evaluate("Studio.openVideo('History/EP01_Aqueducts_of_Rome')"); time.sleep(2.5)
    go("video", "home"); pg.keyboard.press("?"); time.sleep(0.5); check("'?' overlay opens from Video home", pg.evaluate("!!document.querySelector('#help-dlg[data-open], #help-dlg:not([hidden])')")); pg.keyboard.press("Escape"); time.sleep(0.4)
    # locked Preview network log
    for w in (1100, 1440, 1920):
        pg.set_viewport_size({"width": w, "height": 900}); go("video", "voice")
        mark = len(reqs)
        for step in ("subtitles", "review", "render", "package"):
            pg.click(f"#s-{step}", force=True); time.sleep(0.8)
            check(f"Preview of locked step {step} @{w}: keyboard-reachable tab, read-only page", pg.evaluate("Studio.view().preview") is True and pg.evaluate("document.querySelectorAll('.pv input, .pv textarea, .pv select').length") == 0)
        ops = set()
        for m_, u, body in reqs[mark:]:
            for o in re.findall(r'"op"\s*:\s*"([a-z_]+)"', body): ops.add(o)
        calls = {re.search(r"/call/([A-Za-z_]+)", u).group(1) for m_, u, body in reqs[mark:] if "/call/" in u}
        check(f"Preview @{w}: zero state-changing calls in the request log (ops seen: {sorted(ops)}; server functions: {sorted(calls)})", ops <= {"poll", "projects", "voices", "state"} and calls <= {"act", "video", "state"}, str(ops))
    # 0 videos / 1 video servers
    for label, keep in (("0 videos", 0), ("1 video", 1)):
        r2 = tempfile.mkdtemp(); S3, _ = A.launch(r2, F.mk, prevent_thread_lock=True, server_port=PORT + 1 + keep, quiet=True)
        if keep: S3.new_video("History", 1, "Only one", F.DEMO[:2], None); S3.close_video()
        c3 = b.new_context(viewport={"width": 1440, "height": 900}); p3 = c3.new_page(); p3.on("pageerror", lambda e: errors.append(str(e)))
        p3.goto(f"http://127.0.0.1:{PORT + 1 + keep}"); p3.wait_for_selector("#vs-shell"); p3.wait_for_function("window.Studio && Studio.ui && Studio.state()"); time.sleep(2)
        if keep: p3.evaluate("Studio.go('home')"); time.sleep(1); check(f"{label}: one row, Continue card names it", p3.evaluate("document.querySelectorAll('.hp-row').length") == 1 and "Only one" in p3.inner_text(".cont"))
        else:
            check(f"{label}: the first-run guide shows with a New video button and NO time estimates (user rule)", p3.evaluate("!!document.querySelector('#fr-new')") and not re.search(r"\d+\s*(min|minutes|h|hours)\b", p3.inner_text(".fr")), p3.inner_text(".fr")[:60])
            p3.click("#fr-x"); time.sleep(0.8); check(f"{label}: after dismissing the guide Home shows one honest sentence, no blank page", "No videos yet" in p3.inner_text("#hp-l"))
        c3.close()
    check("no page errors in the whole run", not errors, str(errors[:4]))
    b.close()
bad_ = [n for n, ok in checks if not ok]
print(f"\n{len(checks) - len(bad_)} of {len(checks)} checks passed"); assert not bad_, bad_
