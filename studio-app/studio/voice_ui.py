"""Voice step: one gr.HTML that carries static/voice_page.js (voice_page.css goes in <head> from app.py). The page is drawn into the frame's page layer (shell.js asks Studio.voiceStep.html()).
One server function: voice_api.act (state/poll with a cheap `sig` answer, make / make all / remake stale / stop, heard marks, takes, voice change, text edit, the new-voice drawer's clip check + save)."""
import os
import gradio as gr
from . import vidguard, voice_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
JS = open(os.path.join(_HERE, "voice_page.js"), encoding="utf-8").read()
CSS = open(os.path.join(_HERE, "voice_page.css"), encoding="utf-8").read()


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: voice_api.act(S, root, a))
    return gr.HTML('<div id="vp-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="vp-html")
