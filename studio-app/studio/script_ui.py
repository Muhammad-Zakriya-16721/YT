"""Script tab: one gr.HTML. JS in static/script_page.js draws everything; state/actions come from script_api through two server functions (single JSON argument)."""
import os
import gradio as gr
from . import vidguard, script_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
JS = open(os.path.join(_HERE, "script_page.js"), encoding="utf-8").read()
CSS = open(os.path.join(_HERE, "script_page.css"), encoding="utf-8").read()


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: script_api.act(S, root, a))
    return gr.HTML('<div id="sp-root"></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="sp-html")
