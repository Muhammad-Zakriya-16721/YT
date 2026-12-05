"""QoL group H + paste cleanup (E) on the v3 Script step page (session 4 rewrote the selectors; the full page is tested in playwright_script_step.py): import .txt/.md, size/encoding/extension limits, clipboard button with permission-denied fallback, cleanup option.
Run: /home/user/gvenv/bin/python tests/playwright_qol_import.py [OUTDIR]"""
import sys, os, tempfile, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import app as A
from studio.jobs import Engine
OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(); os.makedirs(OUT, exist_ok=True)
root = tempfile.mkdtemp(); src = tempfile.mkdtemp()
S, demo = A.launch(root, lambda proj, d: Engine(proj, d, None, None, None), prevent_thread_lock=True, server_port=7898, quiet=True)
from playwright.sync_api import sync_playwright
checks, errors = [], []
def check(name, ok, extra=""):
    checks.append((name, ok)); print(("PASS " if ok else "FAIL ") + name, extra)
def w(name, data, mode="w"):
    p = os.path.join(src, name); open(p, mode + ("b" if isinstance(data, bytes) else "")).write(data); return p
def fresh(ctx):
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e))); pg.goto("http://127.0.0.1:7898"); from shell_compat import new_video; new_video(pg); pg.wait_for_selector("#ss-ta", timeout=15000); time.sleep(0.8); return pg
body = lambda pg: pg.evaluate("document.body.innerText")
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    # clipboard permission denied -> a calm message and focus in the box, nothing breaks
    ctx2 = b.new_context(viewport={"width": 1440, "height": 900}); ctx2.add_init_script("Object.defineProperty(navigator, 'clipboard', {get: () => ({readText: () => Promise.reject(new Error('denied')), writeText: () => Promise.reject(new Error('denied'))})})")
    pg2 = fresh(ctx2); pg2.locator("#ss-clip").click(); time.sleep(0.6)
    check("H: clipboard permission denied -> fallback message (Ctrl+V), no error", "blocked reading the clipboard" in body(pg2) and pg2.evaluate("document.activeElement.id") == "ss-ta"); ctx2.close()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=["clipboard-read", "clipboard-write"]); pg = fresh(ctx)
    ta = pg.locator("#ss-ta")
    def load(path): pg.locator("#ss-file-in").set_input_files(path); time.sleep(0.8)
    load(w("script.txt", "First paragraph.\n\nSecond one here.\n\nThird."))
    check("H: a .txt file fills the script box (UTF-8)", ta.input_value().startswith("First paragraph.") and "3 paragraphs" in pg.locator("#ss-cnt").inner_text())
    ta.fill(""); time.sleep(0.4); load(w("notes.md", "# Title\n\nOnly body.")); check("H: .md is accepted too", ta.input_value().startswith("# Title"))
    load(w("bad.exe", "MZ")); check("H: other extensions are refused with a message", "Only .txt or .md" in body(pg) and ta.input_value().startswith("# Title"))
    load(w("big.txt", "x" * (1024 * 1024 + 10))); check("H: files over 1 MB are refused", "1 MB" in body(pg) and ta.input_value().startswith("# Title"))
    load(w("latin.txt", b"caf\xe9 not utf8")); check("H: non-UTF-8 files are refused", "UTF-8" in body(pg) and ta.input_value().startswith("# Title"))
    # nothing is executed: an HTML/script payload is just text
    ta.fill(""); time.sleep(0.4); load(w("evil.txt", "<script>window.__pwned=1</script>\n\nTwo."))
    check("H: file content is only ever text (never executed)", pg.evaluate("window.__pwned") is None and "<script>" in ta.input_value())
    # clipboard button
    ta.fill(""); time.sleep(0.4); pg.evaluate("navigator.clipboard.writeText('From the clipboard.\\n\\nSecond.')"); pg.locator("#ss-clip").click(); time.sleep(0.8)
    check("H: Paste from clipboard fills the box", ta.input_value().startswith("From the clipboard."))
    pg.screenshot(path=os.path.join(OUT, "import_1440.png"))
    # cleanup on creation (kept from before: on by default, now a Script setting that Start process applies)
    from shell_compat import create_video_ui
    create_video_ui(pg, "History", "Clean me", "\u201cQuoted\u201d  text here.\n\nSecond\tone.")
    check("E: smart quotes / NBSP / tabs / double spaces cleaned on create (Script setting 'Clean when starting', on by default)", S.project["paragraphs"][0]["text"] == '"Quoted" text here.' and S.project["paragraphs"][1]["text"] == "Second one.", repr(S.project["paragraphs"][0]["text"]))
    ctx.close()
    b.close()
print("page errors:", errors)
bad = [n for n, ok in checks if not ok]
assert not errors and not bad, (errors, bad)
print("playwright_qol_import ok; shots in", OUT)
