"""The main Visuals screen in the FINAL LOOK: beat cards drawn by static/media_cards.js inside ONE gr.HTML (js_on_load + server_functions), styled by static/studio.css
(tokens and components shared by every final-look screen). All logic is in media_api.py / media_ctl.py (tested without a browser); this file only hands the page its two server functions."""
import os
from types import SimpleNamespace

import gradio as gr

from . import media_api as MA, vidguard

HERE = os.path.dirname(os.path.abspath(__file__))


def _read(name):
    with open(os.path.join(HERE, "static", name), encoding="utf-8") as f:
        return f.read()


CSS = _read("studio.css")


def layout(S):
    """Creates the screen (call inside the Visuals tab). S is the Session the two server functions work on."""
    ns = SimpleNamespace()

    def get_state(_=None):
        return vidguard.run(S, {"op": "get_state"}, lambda a: MA.get_state(S))

    def act(a):
        return vidguard.run(S, a, lambda a: MA.act(S, a))
    ns.html = gr.HTML('<div id="mc-root"></div>', js_on_load=_read("media_cards.js"), server_functions=[get_state, act], apply_default_css=False, elem_id="mc-html")
    return ns
