"""Gradio layer of the Visuals tab: the step rail on the left, the active step on the right. Thin on purpose: every action calls visuals_ctl (tested without a browser).
Dark look and tab names as before; the old scene-plan editor and manual search stay in an 'Advanced' accordion (app.py)."""
import json
import os
import tempfile
from types import SimpleNamespace

import gradio as gr

from . import ui_text as U, visuals_ctl as V

CSS = """
#vs-rail label{display:block;border:1px solid #3a3731;border-radius:8px;padding:10px 12px;margin-bottom:6px;background:var(--panel)}
#vs-rail label:has(input:checked){border-color:var(--accent);background:#2a2620}
.vs-banner{border-left:4px solid #a39d92;background:#201f1c;padding:8px 12px;margin:6px 0;border-radius:4px}
.vs-banner.vs-error{border-color:#e07a6a}.vs-banner.vs-warn{border-color:#e0b04a}.vs-banner.vs-ok{border-color:#8fbf8f}
.vs-banner .vs-action{color:#a39d92;font-size:.9em}.vs-banner pre{white-space:pre-wrap}
#vs-main{min-width:0}
"""
# Ctrl+Enter presses the visible primary action of the active step (Apply / Compile); every action also has its own button.
KEYS_JS = """() => {
  document.body.classList.add('dark');
  if (window.__vsKeys) return; window.__vsKeys = true;
  document.addEventListener('keydown', (e) => {
    if (e.ctrlKey && e.key === 'Enter') {
      const b = ['vs-apply', 'vs-compile'].map(i => document.getElementById(i)).find(el => el && el.offsetParent !== null);
      if (b) { e.preventDefault(); b.click(); }
    }
  });
}"""


def copy_js(elem_id):
    return f"(t) => ({U.COPY_JS})(t, '{elem_id}')"


def layout():
    """Creates the components (call inside the Visuals tab) and returns them as a namespace."""
    ns = SimpleNamespace()
    with gr.Row(equal_height=False):
        with gr.Column(scale=1, min_width=230):
            ns.rail = gr.Radio([], label="Steps", elem_id="vs-rail", interactive=True)
        with gr.Column(scale=4, elem_id="vs-main"):
            ns.banner = gr.HTML("", elem_id="vs-banner")
            ns.panels = {}
            # ------------------------------------------------ 1 Beats
            with gr.Column(visible=True) as ns.panels["beats"]:
                gr.Markdown("### 1  Beats\nThe script cut into picture-sized pieces. Times are estimates (about 13.6 characters per second) until the voice exists.")
                with gr.Row():
                    ns.only_problems = gr.Checkbox(label="Problems only", value=False)
                    ns.beats_refresh = gr.Button("Refresh")
                    ns.copy_plan = gr.Button("Copy plan packet", variant="primary")
                ns.beats_df = gr.Dataframe(headers=V.BEAT_HEADERS, interactive=False, wrap=True, max_height=420, column_widths=["8%", "8%", "11%", "25%", "48%"])
                ns.copy_status1 = gr.Markdown("", elem_id="vs-copy1")
                ns.packet_box = gr.Textbox(label="Plan packet (paste it into an AI chat; if copying did not work the text is selected, press Ctrl+C)", lines=6, interactive=False, elem_id="vs-plan-packet")
            # ------------------------------------------------ 2 Plan
            with gr.Column(visible=False) as ns.panels["plan"]:
                gr.Markdown("### 2  Plan\nPaste the AI's visual_plan JSON. Nothing is applied unless every record is valid.")
                ns.plan_code = gr.Code(language="json", lines=8, label="visual_plan (JSON)", interactive=True)
                with gr.Row():
                    ns.apply_btn = gr.Button("Apply  (Ctrl+Enter)", variant="primary", elem_id="vs-apply")
                    ns.undo_btn = gr.Button("Undo last apply")
                    ns.dl_btn = gr.Button("Download current JSON")
                    ns.copy_json = gr.Button("Copy current JSON")
                ns.err_df = gr.Dataframe(headers=["Beat", "Field", "Problem"], interactive=False, wrap=True, visible=False, label="What to fix", column_widths=["14%", "26%", "60%"])
                with gr.Row():
                    ns.copy_err = gr.Button("Copy error list for the AI", visible=False)
                ns.err_box = gr.Textbox(label="Error list for the AI", lines=4, interactive=False, visible=False, elem_id="vs-err-box")
                ns.copy_status2 = gr.Markdown("", elem_id="vs-copy2")
                ns.json_box = gr.Textbox(label="Current JSON (if copying did not work the text is selected, press Ctrl+C)", lines=4, interactive=False, visible=False, elem_id="vs-json-box")
                ns.dl_file = gr.File(label="Download", visible=False)
    return ns


def _html(msg):
    return U.banner_html(msg) if msg else ""


def wire(ns, S, open_btn, demo):
    """Event wiring. open_btn: the existing 'Open' button (the rail must refresh when a video is opened)."""
    panels = ns.panels
    steps = list(panels)

    def refresh(step, only):
        rows, err = V.beats_rows(S, only)
        plan = V.plan_text(S)
        return (gr.update(choices=V.rail_choices(S), value=step if step in steps else "beats"), rows, plan, _html(err))
    outs = [ns.rail, ns.beats_df, ns.plan_code, ns.banner]
    ins = [ns.rail, ns.only_problems]

    def show(step):
        return [gr.update(visible=(s == step)) for s in steps]
    ns.rail.change(show, ns.rail, [panels[s] for s in steps])
    ns.beats_refresh.click(refresh, ins, outs)
    ns.only_problems.change(refresh, ins, outs)
    open_btn.click(refresh, ins, outs)
    demo.load(refresh, ins, outs)

    # ---- step 1: copy the plan packet (builds the text, then copies it in the browser; the box is the fallback)
    def make_packet():
        text, err = V.plan_packet(S)
        return text, _html(err), ""
    ns.copy_plan.click(make_packet, None, [ns.packet_box, ns.banner, ns.copy_status1]).then(
        None, ns.packet_box, ns.copy_status1, js=copy_js("vs-plan-packet"))

    # ---- step 2: apply / undo / download / copy
    def apply(text, step, only):
        msg, rows, ai = V.apply_plan(S, text)
        ok = msg.level == "ok"
        rail, beats, plan, _ = refresh(step, only)
        return (_html(msg), gr.update(value=rows, visible=bool(rows)), gr.update(visible=bool(ai)), gr.update(value=ai, visible=bool(ai)),
                rail, beats, plan if ok else gr.update())
    aouts = [ns.banner, ns.err_df, ns.copy_err, ns.err_box, ns.rail, ns.beats_df, ns.plan_code]
    ns.apply_btn.click(apply, [ns.plan_code, ns.rail, ns.only_problems], aouts)

    def undo(step, only):
        msg = V.undo_plan(S)
        rail, beats, plan, _ = refresh(step, only)
        return _html(msg), gr.update(visible=False), gr.update(visible=False), gr.update(visible=False), rail, beats, plan
    ns.undo_btn.click(undo, ins, aouts)

    def download():
        text = V.plan_text(S)
        if not text:
            return gr.update(visible=False), _html(U.Msg("warn", "There is no visual_plan to download yet.", "Apply one first."))
        path = os.path.join(tempfile.mkdtemp(), "visual_plan.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return gr.update(value=path, visible=True), ""
    ns.dl_btn.click(download, None, [ns.dl_file, ns.banner])

    def current_json():
        text = V.plan_text(S)
        return gr.update(value=text, visible=bool(text)), ("" if text else _html(U.Msg("warn", "There is no visual_plan to copy yet.", "Apply one first.")))
    ns.copy_json.click(current_json, None, [ns.json_box, ns.banner]).then(None, ns.json_box, ns.copy_status2, js=copy_js("vs-json-box"))
    ns.copy_err.click(lambda t: t, ns.err_box, ns.err_box).then(None, ns.err_box, ns.copy_status2, js=copy_js("vs-err-box"))
    return ns
