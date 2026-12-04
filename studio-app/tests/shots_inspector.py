"""Screenshots of every Inspector tab / width / state at 1100, 1440, 1920 into design_shots/v3-02 (viewport 1920x1080 at 1920). Run: <venv>/bin/python tests/shots_inspector.py [OUTDIR]"""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from insp_common import *
from playwright.sync_api import sync_playwright

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "design_shots", "v3-02"); os.makedirs(OUT, exist_ok=True)
PORT = int(os.environ.get("VS_PORT", "7895")); URL = f"http://127.0.0.1:{PORT}"
root, S, demo = make_app(PORT)
S.set_section("subtitle_style", spec.SubtitleStyle())
SIZES = ((1100, 900), (1440, 900), (1920, 1080))


def go(pg, step): pg.evaluate("([s]) => Studio.go('video', s, {force: true})", [step]); time.sleep(0.7)
def op(pg, section, ctx=None, tab=None):
    pg.evaluate("([s, c, t]) => Studio.openInspector(s, c || {}, {tab: t || undefined, opener: document.activeElement})", [section, ctx, tab]); pg.wait_for_function("window.Studio.inspector.state === 'ready'"); time.sleep(0.6)
def close(pg):
    pg.keyboard.press("Escape"); time.sleep(0.5)
    if pg.evaluate("!!document.querySelector('#insp-dlg:not([hidden])')"): pg.click("#insp-dlg [data-r=discard]"); time.sleep(0.5)
def shoot(pg, name, w, h):
    pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.9); pg.mouse.move(2, 2); time.sleep(0.2); pg.screenshot(path=os.path.join(OUT, f"{name}_{w}.png"))
def set_num(pg, path, v): pg.fill(f'#ip-form input[type=number][data-path="{path}"]', str(v)); time.sleep(0.25)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, permissions=["clipboard-read", "clipboard-write"]); pg = ctx.new_page(); ready(pg, URL)
    states = []
    ONLY = os.environ.get("VS_ONLY", "")
    def state(name, setup, section="voice", step="voice", ctxd=None, tab=None, teardown=close):
        if ONLY and ONLY not in name: return
        for w, h in SIZES:
            pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.7); go(pg, step); op(pg, section, ctxd, tab); setup(pg); shoot(pg, name, w, h); teardown(pg)
    state("01_form_voice", lambda pg: set_num(pg, "cfg", 1.6))
    state("02_form_subtitles", lambda pg: pg.click(".fgrp summary"), "subtitle_style", "subtitles")
    state("03_form_render", lambda pg: None, "render", "render")
    state("04_form_beat", lambda pg: None, "beat", "scenes", {"beat": 1})
    def json_err(pg):
        pg.click("#itab-json"); time.sleep(0.4); t = pg.input_value("#je-t"); pg.fill("#je-t", t.replace('"fade_ms": 80', '"fade_ms": "fast"')); time.sleep(0.5)
    state("05_json_error", json_err, "subtitle_style", "subtitles")
    state("06_docs", lambda pg: (pg.click("#itab-docs"), time.sleep(0.5)), "voice", "voice")
    state("07_ask_ai", lambda pg: (pg.click("#itab-ai"), pg.wait_for_function("document.getElementById('ai-prev').textContent.length > 50"), time.sleep(0.4)), "voice", "voice")
    def ai_variants(pg):
        pg.click("#itab-ai"); pg.wait_for_function("document.getElementById('ai-prev').textContent.length > 50"); pg.click("#ai-pre > summary"); time.sleep(0.5); pg.evaluate("document.getElementById('ai-pre').scrollIntoView()"); time.sleep(0.3)
    state("08_ask_ai_preamble_variants", ai_variants, "voice", "voice")
    def hist(pg):
        set_num(pg, "steps", 20); set_num(pg, "pause", 1.2); pg.click("#itab-hist"); time.sleep(0.5)
    state("09_history_diff", hist, "render", "render") if False else None
    def hist_v(pg):
        pg.click("#itab-form"); set_num(pg, "steps", 20); set_num(pg, "pause", 1.2); pg.click("#itab-hist"); time.sleep(0.5)
    state("09_history_diff", hist_v, "voice", "voice")
    # presets + history versions: apply twice, save two presets
    go(pg, "voice"); op(pg, "voice"); pg.click("#itab-form"); set_num(pg, "steps", 14); pg.click("#if-apply"); time.sleep(1.2); set_num(pg, "pause", 1.0); pg.click("#if-apply"); time.sleep(1.2)
    for n, v in (("Calm narration", 12), ("Fast and punchy", 9)):
        set_num(pg, "steps", v); pg.click("#if-preset"); time.sleep(0.4); pg.fill("#pn-in", n); pg.keyboard.press("Enter"); time.sleep(0.9)
    pg.click("#if-reset"); close(pg)
    def presets(pg):
        pg.click("#itab-hist"); time.sleep(0.5); pg.evaluate("document.querySelector('.hp').scrollIntoView()"); time.sleep(0.3)
    state("10_presets_and_versions", presets, "voice", "voice")
    def full(pg):
        if pg.evaluate("document.getElementById('insp').dataset.mode") != "full": pg.click("#insp-exp")
        time.sleep(0.9)
    state("11_full_screen_form_json", full, "subtitle_style", "subtitles")
    def full_err(pg):
        if pg.evaluate("document.getElementById('insp').dataset.mode") != "full": pg.click("#insp-exp"); time.sleep(0.8)
        pg.click("#itab-json"); t = pg.input_value("#je-t"); pg.fill("#je-t", t.replace('"fade_ms": 80', '"fade_ms": "fast"')); time.sleep(0.5)
    state("12_full_screen_json_error", full_err, "subtitle_style", "subtitles")
    def prompt(pg):
        set_num(pg, "steps", 9); pg.focus("#itab-form"); pg.keyboard.press("Escape"); time.sleep(0.7)
    state("13_unsaved_prompt", prompt, "voice", "voice", teardown=lambda pg: (pg.click("#insp-dlg [data-r=discard]"), time.sleep(0.6)))
    def offline(pg):
        set_num(pg, "steps", 22); ctx.set_offline(True); pg.wait_for_function("window.Studio.conn.state !== 'connected'", timeout=15000); time.sleep(1.2)
    def back_online(pg):
        ctx.set_offline(False); pg.wait_for_function("window.Studio.conn.state === 'connected'", timeout=20000); time.sleep(1.0); close(pg)
    state("14_offline", offline, "voice", "voice", teardown=back_online)
    def read_docs(pg):
        pg.click("#step-i"); time.sleep(0.4); pg.click("#vs-info-pop [data-doc-go]"); time.sleep(0.7)
    for w, h in SIZES:
        pg.set_viewport_size({"width": w, "height": h}); time.sleep(0.7); go(pg, "voice"); read_docs(pg); shoot(pg, "15_docs_reader", w, h); pg.keyboard.press("Escape"); time.sleep(0.5)
    print("shots written to", OUT, len(os.listdir(OUT)))
    ctx.close(); b.close()
