"""Look step: one gr.HTML that carries static/look_page.js (look_page.css goes in <head> from app.py). The page is drawn into the frame's page layer (shell.js asks Studio.lookStep.html()).
One server function: look_api.act (state with a cheap `sig` answer, choose / new / apply / reset / save, paste-in check, proposals, AI instructions, test prompts, copy notes, compare, delete)."""
import os
import gradio as gr
from . import vidguard, look_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
JS = open(os.path.join(_HERE, "look_page.js"), encoding="utf-8").read()
CSS = open(os.path.join(_HERE, "look_page.css"), encoding="utf-8").read()


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: look_api.act(S, root, a))
    return gr.HTML('<div id="lp-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="lp-html")
