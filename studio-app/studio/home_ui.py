"""Home, Video home and the read-only Preview of a locked step: one gr.HTML that carries static/home.js (+ home.css goes in <head> from app.py). The pages are drawn into the frame's page layer
(shell.js asks Studio.pageHtml). Server functions: the video list with derived strips, the open video's panel facts, opening a project."""
import os
import gradio as gr
from . import home_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
JS = open(os.path.join(_HERE, "home.js"), encoding="utf-8").read()
CSS = open(os.path.join(_HERE, "home.css"), encoding="utf-8").read()


def layout(S, root):
    def state(_=None):
        return home_api.state(S, root)

    def video(_=None):
        return home_api.video_info(S)

    def open_project(pid):
        return home_api.open_project(S, root, pid)
    return gr.HTML('<div id="home-root" hidden></div>', js_on_load=JS, server_functions=[state, video, open_project], apply_default_css=False, elem_id="home-html")
