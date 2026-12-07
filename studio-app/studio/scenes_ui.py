"""Scenes step: one gr.HTML that carries static/scenes_page.js (scenes_page.css goes in <head> from app.py). The page is drawn into the frame's page layer (shell.js asks Studio.scenesStep.html()).
One server function: scenes_api.act (state with a cheap `sig` answer, drop / use_existing / library / undo / purge / remove / tag / ptype / source / adjust / prompt (read only) / prefs / banner_done)."""
import os
import gradio as gr
from . import vidguard, scenes_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
JS = open(os.path.join(_HERE, "scenes_page.js"), encoding="utf-8").read()
CSS = open(os.path.join(_HERE, "scenes_page.css"), encoding="utf-8").read()


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: scenes_api.act(S, root, a))
    return gr.HTML('<div id="scn-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="scn-html")
