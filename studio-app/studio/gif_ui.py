"""GIF studio (v3-12): one gr.HTML carrying static/gif_page.js (gif_page.css goes in <head> from app.py). The studio opens on top of the frame from Scenes, the card and diagram editors, the Library and (session 16)
the Render result: Studio.gifStudio.open({from, source, beat, type}). One server function: gif_api.act (every call goes through vidguard)."""
import os
import gradio as gr
from . import vidguard, gif_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_rd = lambda n: open(os.path.join(_HERE, n), encoding="utf-8").read()
JS = _rd("editor_kit.js") + "\n" + _rd("gif_page.js")
CSS = _rd("gif_page.css")


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: gif_api.act(S, root, a))
    return gr.HTML('<div id="gf-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="gf-html")
