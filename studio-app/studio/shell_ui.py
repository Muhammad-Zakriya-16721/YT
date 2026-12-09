"""The v3 app frame (static/shell.js + static/frame.css, VS kit): row 1 (brand, video switcher, + menu, pages, Ctrl K, connection chip, bell, gear, Paste JSON, help), row 2 (the 8 steps), hint bar,
footer, connection manager (Studio.conn), palette, first-run guide, placeholder pages. The frame DOM is built into <body> by shell.js; this gr.HTML only carries the script and its single server function.
The Gradio tabs stay as hidden containers that the frame switches; the old Gradio controls stay only as hidden plumbing."""
import os
import gradio as gr
from . import vidguard, shell_api

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
import json
from . import schematools
INSPECTOR_JS = open(os.path.join(_HERE, "inspector.js"), encoding="utf-8").read()
PAGES_JS = "\n".join(open(os.path.join(_HERE, f), encoding="utf-8").read() for f in ("storage.js", "library.js", "styles_page.js", "settings.js"))      # Library + Settings pages (session 18), same scope as the shell
# schemas and plain-text docs are embedded so the Inspector's Form, live JSON check and Docs work with the server stopped; adding a schema file adds a section
EMBED = "window.VS_SCHEMAS=" + json.dumps(schematools.all_schemas(), ensure_ascii=False).replace("</", "<\\/") + ";window.VS_DOCS=" + json.dumps(schematools.load_docs(), ensure_ascii=False).replace("</", "<\\/") + ";\n"
JS = EMBED + open(os.path.join(_HERE, "shell.js"), encoding="utf-8").read() + "\n" + INSPECTOR_JS + "\n" + PAGES_JS


def layout(S, root):
    def act(a=None):
        return vidguard.run(S, a, lambda a: shell_api.act(S, root, a))
    return gr.HTML('<div id="sh-root"></div>', js_on_load=JS, server_functions=[act], apply_default_css=False, elem_id="sh-html")
