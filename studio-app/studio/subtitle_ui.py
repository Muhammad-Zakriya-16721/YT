"""Subtitles step (v3-13): one gr.HTML that carries static/subtitle_page.js (+ the shared editor kit and the canvas renderer; subtitle_page.css goes in <head> from app.py). The page is drawn into
the frame's page layer (shell.js asks Studio.subtitlesStep.html()). One server function: subtitle_api.act (state with a cheap `sig` answer, choose / apply / save / update, JSON check,
word edits, libass frame, contrast, overlaps, pacing fix, export, audio peaks). Every call goes through vidguard (B2)."""
import os
import gradio as gr
from . import vidguard, subtitle_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_rd = lambda n: open(os.path.join(_HERE, n), encoding="utf-8").read()
JS = _rd("editor_kit.js") + "\n" + _rd("subtitle_render.js") + "\n" + _rd("subtitle_page.js")
CSS = _rd("subtitle_page.css")


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: subtitle_api.act(S, root, a))
    return gr.HTML('<div id="sp-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="sp-html")
