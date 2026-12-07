"""Script step: one gr.HTML that carries static/script_step.js (script_step.css goes in <head> from app.py). The page is drawn into the frame's page layer (shell.js asks Studio.scriptStep.html()).
One server function: script_step_api.act (draft autosave, analysis, clean/split, check/create, edits of an open video)."""
import os
import gradio as gr
from . import vidguard, script_step_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
JS = open(os.path.join(_HERE, "script_step.js"), encoding="utf-8").read()
CSS = open(os.path.join(_HERE, "script_step.css"), encoding="utf-8").read()


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: script_step_api.act(S, root, a))
    return gr.HTML('<div id="ss-root" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="ss-html")
