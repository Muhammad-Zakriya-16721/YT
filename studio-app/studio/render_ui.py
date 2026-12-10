"""Render step (v3-16): one gr.HTML that carries static/render_page.js (+ the shared editor kit; render_page.css goes in <head> from app.py). Drawn into the frame's page layer (shell.js asks
Studio.renderStep.html()). One server function: render_api.act (state, start, cancel, format). Every call goes through vidguard (B2)."""
import os
import gradio as gr
from . import vidguard, render_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_rd = lambda n: open(os.path.join(_HERE, n), encoding="utf-8").read()
JS = _rd("editor_kit.js") + "\n" + _rd("render_page.js")
CSS = _rd("render_page.css")


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: render_api.act(S, root, a))
    return gr.HTML('<div id="rn-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="rn-html")
