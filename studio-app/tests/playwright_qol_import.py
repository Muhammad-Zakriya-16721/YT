"""QoL group H + paste cleanup (E) on the New video form: import .txt/.md, size/encoding/extension limits, clipboard button with permission-denied fallback, cleanup option.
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
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e))); pg.goto("http://127.0.0.1:7898"); pg.wait_for_selector("#topbar"); time.sleep(1); pg.locator("[data-new]").first.click(); pg.wait_for_selector("#sp-create .sp-cr", timeout=15000); time.sleep(0.6); return pg
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    # clipboard permission denied -> a calm message and focus in the box, nothing breaks
    ctx2 = b.new_context(viewport={"width": 1440, "height": 900}); ctx2.add_init_script("Object.defineProperty(navigator, 'clipboard', {get: () => ({readText: () => Promise.reject(new Error('denied')), writeText: () => Promise.reject(new Error('denied'))})})")
    pg2 = fresh(ctx2); pg2.locator("#sp-clip").click(); time.sleep(0.6)
    check("H: clipboard permission denied -> fallback message (Ctrl+V), no error", "blocked reading the clipboard" in pg2.locator("#sp-tx-h").inner_text() and pg2.evaluate("document.activeElement.className").startswith("sp-hl__ta")); ctx2.close()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=["clipboard-read", "clipboard-write"]); pg = fresh(ctx)
    ta = pg.locator("#sp-script textarea"); help_ = pg.locator("#sp-tx-h")
    pg.locator("#sp-file-in").set_input_files(w("script.txt", "First paragraph.\n\nSecond one here.\n\nThird."))
    time.sleep(0.8); check("H: a .txt file fills the script box (UTF-8)", ta.input_value().startswith("First paragraph.") and "3 paragraphs" in pg.locator("#sp-c1").inner_text())
    pg.locator("#sp-file-in").set_input_files(w("notes.md", "# Title\n\nOnly body.")); time.sleep(0.6); check("H: .md is accepted too", ta.input_value().startswith("# Title"))
    pg.locator("#sp-file-in").set_input_files(w("bad.exe", "MZ")); time.sleep(0.5); check("H: other extensions are refused with a message", "Only .txt or .md" in help_.inner_text() and help_.is_visible() and ta.input_value().startswith("# Title"))
    pg.locator("#sp-file-in").set_input_files(w("big.txt", "x" * (1024 * 1024 + 10))); time.sleep(0.6); check("H: files over 1 MB are refused", "1 MB" in help_.inner_text())
    pg.locator("#sp-file-in").set_input_files(w("latin.txt", b"caf\xe9 not utf8")); time.sleep(0.6); check("H: non-UTF-8 files are refused", "UTF-8" in help_.inner_text())
    # nothing is executed: an HTML/script payload is just text
    pg.locator("#sp-file-in").set_input_files(w("evil.txt", "<script>window.__pwned=1</script>\n\nTwo.")); time.sleep(0.6)
    check("H: file content is only ever text (never executed)", pg.evaluate("window.__pwned") is None and "<script>" in ta.input_value())
    # clipboard button
    pg.evaluate("navigator.clipboard.writeText('From the clipboard.\\n\\nSecond.')"); pg.locator("#sp-clip").click(); time.sleep(0.6)
    check("H: Paste from clipboard fills the box", ta.input_value().startswith("From the clipboard."))
    pg.screenshot(path=os.path.join(OUT, "import_1440.png"))
    # cleanup option on creation
    pg.locator("#sp-ch .vs-select__btn").click(); pg.locator(".vs-layer [role=option]", has_text="New channel").click(); pg.locator("#sp-chnew-in").fill("History"); pg.locator("#sp-ti").fill("Clean me")
    ta.fill("“Quoted”  text here.\n\nSecond\tone."); time.sleep(0.4)
    check("E: cleanup option is on by default", pg.locator("#sp-clean").is_checked())
    pg.locator("#sp-create-go").click(); pg.wait_for_selector("#sp-open .sp-os", timeout=15000)
    check("E: smart quotes / NBSP / tabs / double spaces cleaned on create", S.project["paragraphs"][0]["text"] == '"Quoted" text here.' and S.project["paragraphs"][1]["text"] == "Second one.", repr(S.project["paragraphs"][0]["text"]))
    ctx.close()
    b.close()
print("page errors:", errors)
bad = [n for n, ok in checks if not ok]
assert not errors and not bad, (errors, bad)
print("playwright_qol_import ok; shots in", OUT)
