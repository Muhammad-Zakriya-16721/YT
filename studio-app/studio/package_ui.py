"""Package step (v3-17): one gr.HTML that carries static/package_page.js (+ the shared editor kit); package_page.css goes in <head> from app.py. Drawn into the frame's page layer (shell.js asks
Studio.packageStep.html()). One server function: package_api.act (state, save, fill from script, ticks, mark done, paste an AI answer, instructions, zip). Every call goes through vidguard (B2)."""
import os
import gradio as gr
from . import vidguard, package_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_rd = lambda n: open(os.path.join(_HERE, n), encoding="utf-8").read()
JS = _rd("editor_kit.js") + "\n" + _rd("package_page.js")
CSS = _rd("package_page.css")


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: package_api.act(S, root, a))
    return gr.HTML('<div id="pk-host" hidden></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="pk-html")
