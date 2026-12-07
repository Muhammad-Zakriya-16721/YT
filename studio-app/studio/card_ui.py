"""Card editor (full screen, v3-10): one gr.HTML carrying static/card_page.js (card_page.css goes in <head> from app.py). The editor opens on top of the frame from Scenes (Studio.cardEditor.open).
One server function: card_api.act."""
import os
import gradio as gr
from . import vidguard, card_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
KIT = open(os.path.join(_HERE, "editor_kit.js"), encoding="utf-8").read()
JS = KIT + "\n" + open(os.path.join(_HERE, "card_page.js"), encoding="utf-8").read() if os.path.exists(os.path.join(_HERE, "card_page.js")) else ""
CSS = open(os.path.join(_HERE, "card_page.css"), encoding="utf-8").read() if os.path.exists(os.path.join(_HERE, "card_page.css")) else ""


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: card_api.act(S, root, a))
    return gr.HTML('<div id="cd-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="cd-html")
