"""Diagram editor (full screen, v3-11): one gr.HTML carrying static/diagram_page.js (diagram_page.css goes in <head> from app.py; the layout classes come from card_page.css). Opens on top of the frame
from Scenes (Studio.diagramEditor.open). One server function: diagram_api.act."""
import os
import gradio as gr
from . import vidguard, diagram_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_rd = lambda n: open(os.path.join(_HERE, n), encoding="utf-8").read() if os.path.exists(os.path.join(_HERE, n)) else ""
JS = _rd("editor_kit.js") + "\n" + _rd("diagram_page.js")
CSS = _rd("diagram_page.css")


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: diagram_api.act(S, root, a))
    return gr.HTML('<div id="dg-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="dg-html")
