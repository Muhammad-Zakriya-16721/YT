"""Scenes - Prompt builder: one gr.HTML that carries static/prompts_page.js (prompts_page.css goes in <head> from app.py). The page is drawn into the frame's page layer when the view is Scenes with sub 'prompts' (shell.js asks Studio.promptsPage.html()).
One server function: prompts_api.act (state, preview, plan, brief, check, apply, undo, export, prefs, copy_missing)."""
import os
import gradio as gr
from . import vidguard, prompts_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
JS = open(os.path.join(_HERE, "prompts_page.js"), encoding="utf-8").read()
CSS = open(os.path.join(_HERE, "prompts_page.css"), encoding="utf-8").read()


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: prompts_api.act(S, root, a))
    return gr.HTML('<div id="pb-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="pb-html")
