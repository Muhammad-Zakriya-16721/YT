"""The shared app header (custom, from the VS kit): brand, project dropdown, Open, refresh, Saved text, Paste JSON, Info popover, tab bar. One gr.HTML; the old Gradio controls stay only as hidden plumbing."""
import os
import gradio as gr
from . import shell_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
JS = open(os.path.join(_HERE, "shell.js"), encoding="utf-8").read()


def layout(S, root):
    def act(a=None):
        return shell_api.act(S, root, a or {})
    return gr.HTML('<div id="sh-root"></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="sh-html")
