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
            # ------------------------------------------------ 3 Search
            with gr.Column(visible=False) as ns.panels["search"]:
                gr.Markdown("### 3  Search\nFinds open-licence images for every picture beat that has no results yet. It runs in the background: you can leave this tab.")
                ns.contact_note = gr.HTML("")
                with gr.Row():
                    ns.search_btn = gr.Button("Search", variant="primary", elem_id="vs-search")
                    ns.cancel_btn = gr.Button("Cancel search")
                ns.progress = gr.Markdown("", elem_id="vs-progress")
                ns.src_df = gr.Dataframe(headers=V.SOURCE_HEADERS, interactive=False, wrap=True, label="Sources", column_widths=["25%", "20%", "55%"])
                ns.search_notes = gr.HTML("")
                gr.Markdown("**Search one beat again** (results are replaced; if the beat already has a pick it is cleared first)")
                with gr.Row():
                    ns.rs_beat = gr.Number(1, precision=0, minimum=1, label="Beat", scale=1)
                    ns.rs_btn = gr.Button("Search this beat again", scale=2)
                    ns.rs_yes = gr.Button("Yes, clear and search again", variant="stop", visible=False, scale=2)
            # ------------------------------------------------ 4 Picks
            with gr.Column(visible=False) as ns.panels["picks"]:
                gr.Markdown("### 4  Picks\nLook at the numbered sheet, then choose the result that best shows the narration.")
                with gr.Row():
                    ns.prev_btn = gr.Button("◀ Previous beat")
                    ns.pk_beat = gr.Number(1, precision=0, minimum=1, label="Beat", scale=1)
                    ns.next_btn = gr.Button("Next beat ▶")
                    ns.next_need = gr.Button("Next beat needing a pick")
                with gr.Row():
                    ns.pk_n = gr.Number(1, precision=0, minimum=1, label="Result #", scale=1)
                    ns.pick_btn = gr.Button("Use this result", variant="primary", scale=2)
                    ns.addpick_btn = gr.Button("Add as an extra picture", scale=2)
                    ns.unpick_btn = gr.Button("Clear pick", scale=1)
                ns.viewer_head = gr.Markdown("")
                ns.sheet = gr.Image(label="Numbered sheet", interactive=False, height=240, buttons=[])
                ns.cand_df = gr.Dataframe(headers=V.CAND_HEADERS, datatype=["str", "str", "str", "str", "str", "str", "markdown"], interactive=False, wrap=True,
                                          label="Results (click a row to select its number)", column_widths=["7%", "30%", "16%", "9%", "9%", "11%", "18%"])
                ns.pick_warn = gr.Markdown("")
                ns.picks_df = gr.Dataframe(headers=V.PICK_HEADERS, interactive=False, wrap=True, label="All beats", column_widths=["7%", "40%", "13%", "40%"])
                with gr.Row():
                    ns.copy_picks = gr.Button("Copy picks packet")
                ns.copy_status4 = gr.Markdown("", elem_id="vs-copy4")
                ns.picks_box = gr.Textbox(label="Picks packet (if copying did not work the text is selected, press Ctrl+C)", lines=5, interactive=False, elem_id="vs-picks-packet")
    return ns


def _html(msg):
    return U.banner_html(msg) if msg else ""


def wire(ns, S, open_btn, demo, timer):
    """Event wiring. open_btn: the existing 'Open' button (the rail must refresh when a video is opened). timer: the app's 1 s gr.Timer, reused for the search progress."""
    panels = ns.panels
    steps = list(panels)
    OUT = [ns.rail, ns.beats_df, ns.plan_code, ns.banner, ns.picks_df, ns.progress, ns.src_df, ns.search_notes, ns.contact_note]
    ins = [ns.rail, ns.only_problems]

    def notes_html(notes):
        return "".join(U.banner_html(n) for n in notes)

    def refresh_parts(step, only):
        """dict of component -> new value; handlers override entries."""
        rows, err = V.beats_rows(S, only)
        prog, srows, notes, _ = V.search_view(S)
        prows, perr = V.picks_rows(S)
        contact = "" if (not S.dir or S.contact_set()) else U.banner_html(U.no_contact())
        return {ns.rail: gr.update(choices=V.rail_choices(S), value=step if step in steps else "beats"), ns.beats_df: rows, ns.plan_code: V.plan_text(S),
                ns.banner: _html(err or perr), ns.picks_df: prows, ns.progress: prog, ns.src_df: srows, ns.search_notes: notes_html(notes), ns.contact_note: contact}

    def pack(parts, over=None):
        parts = {**parts, **(over or {})}
        return [parts[c] for c in OUT]

    def refresh(step, only):
        return pack(refresh_parts(step, only))

    def show(step):
        return [gr.update(visible=(s == step)) for s in steps]
    ns.rail.change(show, ns.rail, [panels[s] for s in steps])
    ns.beats_refresh.click(refresh, ins, OUT)
    ns.only_problems.change(refresh, ins, OUT)
    open_btn.click(refresh, ins, OUT)
    demo.load(refresh, ins, OUT)                                        # a reload rebuilds every card from Session + files; a running search shows up here

    # ---- step 1: copy the plan packet (builds the text, then copies it in the browser; the box is the fallback)
    def make_packet():
        text, err = V.plan_packet(S)
        return text, _html(err), ""
    ns.copy_plan.click(make_packet, None, [ns.packet_box, ns.banner, ns.copy_status1]).then(
        None, ns.packet_box, ns.copy_status1, js=copy_js("vs-plan-packet"))

    # ---- step 2: apply / undo / download / copy
    EXTRA = [ns.err_df, ns.copy_err, ns.err_box]

    def apply(text, step, only):
        msg, rows, ai = V.apply_plan(S, text)
        parts = refresh_parts(step, only)
        over = {ns.banner: _html(msg)}
        if msg.level != "ok":
            over[ns.plan_code] = gr.update()
        return pack(parts, over) + [gr.update(value=rows, visible=bool(rows)), gr.update(visible=bool(ai)), gr.update(value=ai, visible=bool(ai))]
    ns.apply_btn.click(apply, [ns.plan_code, ns.rail, ns.only_problems], OUT + EXTRA)

    def undo(step, only):
        msg = V.undo_plan(S)
        parts = refresh_parts(step, only)
        return pack(parts, {ns.banner: _html(msg)}) + [gr.update(visible=False)] * 3
    ns.undo_btn.click(undo, ins, OUT + EXTRA)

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

    # ---- step 3: search (background job; the app's 1 s timer shows progress; nothing here blocks)
    def start(step, only):
        msg = V.search_start(S)
        return pack(refresh_parts(step, only), {ns.banner: _html(msg)})
    ns.search_btn.click(start, ins, OUT)

    def cancel(step, only):
        return pack(refresh_parts(step, only), {ns.banner: _html(V.search_cancel(S))})
    ns.cancel_btn.click(cancel, ins, OUT)

    def research(beat, step, only):
        msg, confirm = V.research_beat(S, int(beat or 0), False)
        return pack(refresh_parts(step, only), {ns.banner: _html(msg)}) + [gr.update(visible=confirm)]
    ns.rs_btn.click(research, [ns.rs_beat, ns.rail, ns.only_problems], OUT + [ns.rs_yes])

    def research_yes(beat, step, only):
        msg, _ = V.research_beat(S, int(beat or 0), True)
        return pack(refresh_parts(step, only), {ns.banner: _html(msg)}) + [gr.update(visible=False)]
    ns.rs_yes.click(research_yes, [ns.rs_beat, ns.rail, ns.only_problems], OUT + [ns.rs_yes])

    last = {"key": None}

    def tick(step, only):
        """1 s poll. Cheap while idle: only the progress text; the rail and tables are rebuilt when the job's (state, done) changes."""
        if not S.dir:
            return [gr.update()] * len(OUT)
        j = S.search_state()
        key = (j["state"], j["done"])
        if key == last["key"] and j["state"] != "running":
            return [gr.update()] * len(OUT)
        changed = key != last["key"]
        last["key"] = key
        parts = refresh_parts(step, only) if changed else None
        if parts is None:
            prog, srows, notes, _ = V.search_view(S)
            return [gr.update(), gr.update(), gr.update(), gr.update(), gr.update(), prog, srows, notes_html(notes), gr.update()]
        return pack(parts, {ns.banner: gr.update()})
    timer.tick(tick, ins, OUT)

    # ---- step 4: picks
    def show_beat(beat):
        sheet, rows, head, err = V.viewer(S, int(beat or 1))
        warn = V.pick_warnings(S)
        return sheet, rows, head, warn, _html(err) if err else gr.update()
    VOUT = [ns.sheet, ns.cand_df, ns.viewer_head, ns.pick_warn, ns.banner]
    ns.pk_beat.change(show_beat, ns.pk_beat, VOUT)
    ns.prev_btn.click(lambda b: max(1, int(b or 1) - 1), ns.pk_beat, ns.pk_beat)
    ns.next_btn.click(lambda b: int(b or 0) + 1, ns.pk_beat, ns.pk_beat)

    def go_next_need(b):
        n = V.next_needing_pick(S, int(b or 0))
        return n if n else gr.update(), (gr.update() if n else _html(U.Msg("ok", "No beat needs a pick.")))
    ns.next_need.click(go_next_need, ns.pk_beat, [ns.pk_beat, ns.banner])
    ns.rail.change(lambda step, b: show_beat(b) if step == "picks" else [gr.update()] * 5, [ns.rail, ns.pk_beat], VOUT)

    def pick_from_row(evt: gr.SelectData):
        return evt.index[0] + 1
    ns.cand_df.select(pick_from_row, None, ns.pk_n)

    def do_pick(beat, n, step, only, add=False):
        msg = V.choose(S, int(beat or 0), int(n or 0), add=add)
        sheet, rows, head, warn, _ = show_beat(beat)
        return pack(refresh_parts(step, only), {ns.banner: _html(msg)}) + [head, warn]
    POUT = OUT + [ns.viewer_head, ns.pick_warn]
    ns.pick_btn.click(lambda b, n, st_, o: do_pick(b, n, st_, o), [ns.pk_beat, ns.pk_n, ns.rail, ns.only_problems], POUT)
    ns.addpick_btn.click(lambda b, n, st_, o: do_pick(b, n, st_, o, True), [ns.pk_beat, ns.pk_n, ns.rail, ns.only_problems], POUT)

    def do_unpick(beat, step, only):
        msg = V.unpick(S, int(beat or 0))
        sheet, rows, head, warn, _ = show_beat(beat)
        return pack(refresh_parts(step, only), {ns.banner: _html(msg)}) + [head, warn]
    ns.unpick_btn.click(do_unpick, [ns.pk_beat, ns.rail, ns.only_problems], POUT)

    def make_picks_packet():
        text, err = V.picks_packet(S)
        return text, _html(err), ""
    ns.copy_picks.click(make_picks_packet, None, [ns.picks_box, ns.banner, ns.copy_status4]).then(
        None, ns.picks_box, ns.copy_status4, js=copy_js("vs-picks-packet"))
    return ns
