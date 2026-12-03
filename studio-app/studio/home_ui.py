"""Home screen: one gr.HTML whose JS (static/home.js) draws the project list; state comes from home_api through two server functions."""
import os
import gradio as gr
from . import home_api

JS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "home.js"), encoding="utf-8").read()


def layout(S, root):
    def state(_=None):
        return home_api.state(S, root)

    def open_project(pid):
        return home_api.open_project(S, root, pid)
    return gr.HTML('<div id="home-root" class="studio" hidden></div>', js_on_load=JS, server_functions=[state, open_project], apply_default_css=False, elem_id="home-html")
