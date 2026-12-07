"""Voices page (global tab): one gr.HTML that carries static/voices_page.js (voices_page.css goes in <head> from app.py). The page is drawn into the frame's page layer (Studio.pages.voices).
One server function: voices_api.act. The New-voice drawer is the Voice step's (voice_page.js, Studio.voiceStep.openDrawer): reused, not copied."""
import os
import gradio as gr
from . import voices_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
JS = open(os.path.join(_HERE, "voices_page.js"), encoding="utf-8").read()
CSS = open(os.path.join(_HERE, "voices_page.css"), encoding="utf-8").read()


def layout(S, root):
    def act(a=None):
        return voices_api.act(S, root, a or {})
    return gr.HTML('<div id="vsp-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="vsp-html")
