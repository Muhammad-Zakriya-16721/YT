"""Review step (v3-15): one gr.HTML that carries static/review_page.js (+ the shared editor kit and the canvas caption renderer; review_page.css goes in <head> from app.py). The page is drawn into the frame's
page layer (shell.js asks Studio.reviewStep.html()). One server function: review_api.act (state with a cheap `sig` answer, beat, player data, approve / flag / resolve / approve all clean, packet and paste,
watch done, skip, export). Every call goes through vidguard (B2)."""
import os
import gradio as gr
from . import vidguard, review_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_rd = lambda n: open(os.path.join(_HERE, n), encoding="utf-8").read()
JS = _rd("editor_kit.js") + "\n" + _rd("subtitle_render.js") + "\n" + _rd("review_page.js")
CSS = _rd("review_page.css")


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: review_api.act(S, root, a))
    return gr.HTML('<div id="rv-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="rv-html")
