"""Navigation helpers for the older browser tests after the v3 frame replaced the old header (v3-01-shell). The old header had Gradio tab names (Script, Voices, Subtitles, Visuals,
Preview, Package) and a Home screen with a "+ New video" button; the frame has global pages and 8 steps. These helpers go to the same page through the frame's own API
(Studio.go with force: the tests visit pages whose step is still locked for the fixture video). The frame itself is tested in playwright_shell3.py."""
import time

TABS = {"Script": ("video", "voice"),          # the old Script tab held the whole page including the audio panel: that is the Voice step now
        "ScriptText": ("video", "script"), "Voice": ("video", "voice"), "Voices": ("voices", None), "Subtitles": ("video", "subtitles"), "Visuals": ("video", "scenes"),
        "Preview": ("video", "render"), "Package": ("video", "package")}


def wait_frame(pg):
    pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state()"); time.sleep(0.8)


def go_tab(pg, name, wait=0.6):
    page, step = TABS[name.strip()]
    pg.evaluate("([p, s]) => Studio.go(p, s, {force: true})", [page, step]); time.sleep(wait)


def to_tabs(pg):
    """The first screen: wait for the frame, then show the open video's Script step (or a blank Script step when no video exists)."""
    wait_frame(pg)
    if not pg.evaluate("Studio.state().open"):
        pg.evaluate("Studio.newVideo()"); time.sleep(1.0)
    else:
        go_tab(pg, "Script")
    pg.wait_for_selector("#main-tabs", state="visible")


def new_video(pg):
    wait_frame(pg); pg.evaluate("Studio.newVideo()"); time.sleep(1.0)
