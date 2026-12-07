"""Navigation helpers for the older browser tests after the v3 frame replaced the old header (v3-01-shell). The old header had Gradio tab names (Script, Voices, Subtitles, Visuals,
Preview, Package) and a Home screen with a "+ New video" button; the frame has global pages and 8 steps. These helpers go to the same page through the frame's own API
(Studio.go with force: the tests visit pages whose step is still locked for the fixture video). The frame itself is tested in playwright_shell3.py."""
import time

TABS = {"Script": ("video", "voice"),          # the old Script tab held the whole page including the audio panel: that is the Voice step now
        "ScriptText": ("video", "script"), "Voice": ("video", "voice"), "Voices": ("voices", None), "Subtitles": ("video", "subtitles"), "Visuals": ("video", "scenes"),
        "Preview": ("video", "render"), "Package": ("video", "package")}


def wait_frame(pg):
    pg.wait_for_selector("#vs-shell"); pg.wait_for_function("window.Studio && Studio.state && Studio.state()"); time.sleep(0.8)
    legacy_voice(pg)


def legacy_voice(pg):
    """v3-05: the Voice step is now its own page (voice_page.js, tested by playwright_voice.py). These older suites test the LEGACY audio panel of the old Script page (script_page.js, kept in the repository
    until the Script session removes it): switching Studio.voiceStep off makes go('video', 'voice') open that legacy page exactly as before. The override also ignores the page script running again
    after Gradio re-mounts it (it does that when the connection drops)."""
    pg.wait_for_function("window.Studio && Studio.voiceStep !== undefined && (Studio.voiceStep === null || Studio.voiceStep)", timeout=20000)
    pg.evaluate("if (Studio.voiceStep) Object.defineProperty(Studio, 'voiceStep', {get: () => null, set: () => {}, configurable: true})")
    legacy_scenes(pg)


def legacy_scenes(pg):
    """v3-08a: the Scenes step is now its own page (scenes_page.js, tested by playwright_scenes.py). The older media / picks / ui_a suites test the LEGACY Visuals tab (media_cards.js, kept until the Scenes
    session removes it): switching Studio.scenesStep off makes go('video', 'scenes') open that hidden tab exactly as before (same mechanism as legacy_voice)."""
    pg.wait_for_function("window.Studio && Studio.scenesStep !== undefined && (Studio.scenesStep === null || Studio.scenesStep)", timeout=20000)
    pg.evaluate("if (Studio.scenesStep) Object.defineProperty(Studio, 'scenesStep', {get: () => null, set: () => {}, configurable: true})")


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
    pg.wait_for_selector("#main-tabs", state="attached")          # a blank Script step is the v3 page layer, which covers the tabs until go_tab shows one


def new_video(pg):
    wait_frame(pg); pg.evaluate("Studio.newVideo()"); time.sleep(1.0)


def create_video_ui(pg, channel, title, text, voice=None, wait=20):
    """Creates a video through the v3 Script step page (session 4), the way a person does: text, title, channel, optional voice, then Start process. Ends on the Voice step."""
    pg.wait_for_selector("#ss-ta", timeout=15000); time.sleep(0.5)
    pg.fill("#ss-ta", text); pg.fill("#ss-title", title); time.sleep(0.3)
    have = pg.evaluate("[...document.querySelectorAll('#ss-ch [role=option]')].map(o => o.dataset.value)")
    pick = lambda sel, val: (pg.click(f"{sel} .vs-select__btn"), time.sleep(0.35), pg.locator(f'[role=option][data-value="{val}"]:visible').first.click(), time.sleep(0.4))
    if channel in have:
        pick("#ss-ch", channel)
    else:
        pick("#ss-ch", "__new"); pg.fill("#ss-chnew-in", channel)
    if voice: pick("#ss-vo", voice)
    time.sleep(0.5); pg.click("#ft-next")
    pg.wait_for_function("Studio.view().step === 'voice'", timeout=wait * 1000); time.sleep(0.8)
