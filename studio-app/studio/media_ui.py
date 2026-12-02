"""Gradio layer of the main Visuals screen: one card per beat (narration, generation prompt with Copy, a drop zone, preview, Adjust, 'use a diagram or title card instead'),
a top strip 'n of N beats have your media', the per-video Look and tool, 'Copy all prompts' and a compact Compile. Thin: every action calls media_ctl (tested without a browser).
A card is updated in place after an action (its accordions stay open); the whole list is rebuilt only when the video, the tool / Look or the filter changes."""
import os
from types import SimpleNamespace

import gradio as gr

from . import media_ctl as MC, prompts as PR, ui_text as U, visuals_ctl as V
from .visuals_ui import copy_js

CSS = """
.mc-card{border:1px solid #3a3731;border-radius:10px;padding:10px 12px;margin:8px 0;background:var(--panel)}
.mc-card.mc-needs{border-left:5px solid #7d776c}.mc-card.mc-ready{border-left:5px solid #8fbf8f}.mc-card.mc-check{border-left:5px solid #e0b04a}.mc-card.mc-blocked{border-left:5px solid #e07a6a}
.mc-head{font-size:1.02em}.mc-narr{color:var(--text);margin:2px 0 6px 0}
.mc-card textarea{font-size:.92em}
"""
SLUG = {MC.NEEDS: "needs", MC.READY: "ready", MC.WARN: "check", MC.BLOCKED: "blocked"}
TOOL_CHOICES = [(label, key) for key, label in PR.TOOLS.items()]
ORIGIN_CHOICES = [(v, k) for k, v in MC.ORIGINS.items()]
AI_CHOICES = [(v, k) for k, v in MC.AI_CLASSES.items()]
FIT_CHOICES = [(v, k) for k, v in MC.FITS.items()]
MODE_CHOICES = [(v, k) for k, v in MC.MODES.items()]
CLAIM_CHOICES = [(v, k) for k, v in MC.CLAIMS.items()]


def _html(msg):
    return U.banner_html(msg) if msg and msg.text else ""


def head_md(c):
    t0 = MC.fmt_time(c["start_s"])
    line = f"**Beat {c['beat']}**  ·  ~{t0}  ·  about {c['est_s']:.1f} s  ·  **{MC.chip(c['state'])}**" + (f"  ·  {c['claim']} tag" if c["claim"] in ("legend", "disputed", "speculation") else "")
    return line + (f"\n\n{c['detail']}" if c["detail"] else "")


def card_values(S, c):
    """The values of every in-card component for card c (same order as CARD_KEYS). Rebuilds missing posters / previews; a preview that cannot be made is simply not shown."""
    try:
        kind, path = MC.preview_for(S, c)
    except Exception:
        kind, path = None, None
    m = c["media"] or {}
    return {"head": head_md(c), "img": path if kind in ("image", "card", "diagram") else None, "vid": path if kind == "video" else None,
            "fit": c["fit"], "in_s": c["in_s"], "mode": c["mode"], "claim": c["claim"],
            "origin": m.get("origin") or "", "ai_class": m.get("ai_class") or "", "label": m.get("label") or "",
            "no_label": bool(m) and m["id"] in set(S.review().get("no_label", [])), "tool_note": m.get("tool_note") or "", "licence_note": m.get("licence_note") or "",
            "c_title": (c["card"] or {}).get("title", ""), "c_text": (c["card"] or {}).get("text", ""),
            "d_json": __import__("json").dumps(c["diagram"], indent=1) if c["diagram"] else "",
            "has_media": bool(m), "stale": c["stale"], "kind": c["kind"]}


CARD_KEYS = ["head", "img", "vid", "drop", "fit", "in_s", "mode", "claim", "origin", "ai_class", "label", "no_label", "tool_note", "licence_note", "c_title", "c_text", "d_json", "confirm", "remove"]


def card_updates(v):
    """Gradio updates in CARD_KEYS order from card_values()."""
    return [v["head"], gr.update(value=v["img"], visible=v["img"] is not None), gr.update(value=v["vid"], visible=v["vid"] is not None), None,
            v["fit"], v["in_s"], v["mode"], v["claim"], v["origin"], v["ai_class"], v["label"], v["no_label"], v["tool_note"], v["licence_note"], v["c_title"], v["c_text"], v["d_json"],
            gr.update(visible=v["stale"]), gr.update(visible=v["kind"] != "none")]


def layout():
    ns = SimpleNamespace()
    ns.version = gr.State(0)
    ns.strip = gr.Markdown("", elem_id="mc-strip")
    ns.banner = gr.HTML("", elem_id="mc-banner")
    with gr.Row():
        ns.tool = gr.Dropdown(TOOL_CHOICES, value=PR.DEFAULT_TOOL, label="Make the pictures with", scale=2)
        ns.look = gr.Textbox(label="Look (optional): the style of every picture", info="Added to every prompt, e.g. 'painterly 35 mm film still, muted earth palette'. Empty = nothing added.", lines=2, scale=5, elem_id="mc-look")
    with gr.Row():
        ns.only_empty = gr.Checkbox(label="Only beats without a visual", value=False)
        ns.copy_all = gr.Button("Copy all prompts")
        ns.compile_btn = gr.Button("Compile  (Ctrl+Enter)", variant="primary", elem_id="vs-compile-main")
        ns.gaps = gr.Checkbox(label="Draft: allow gaps", value=False)
    ns.all_status = gr.Markdown("", elem_id="mc-copy-all")
    ns.all_box = gr.Textbox(label="All prompts (if copying did not work the text is selected, press Ctrl+C)", lines=4, interactive=False, elem_id="mc-all-prompts", visible=False)
    ns.cmp_banner = gr.HTML("")
    ns.prob_df = gr.Dataframe(headers=V.PROBLEM_HEADERS, interactive=False, wrap=True, visible=False, label="Compile problems", column_widths=["10%", "8%", "50%", "32%"])
    ns.credits = gr.Textbox(label="Credit lines", lines=2, interactive=False, visible=False)
    ns.cards_area = gr.Column(elem_id="mc-cards")
    return ns


def wire(ns, S, demo, timer, open_btn, new_btn_event=None):
    """Event wiring. open_btn: the existing 'Open' button. new_btn_event: the Create-video event (to rebuild the cards after it)."""
    version = ns.version

    def bump(v):
        return (v or 0) + 1
    open_btn.click(bump, version, version)
    if new_btn_event is not None:
        new_btn_event.then(bump, version, version)
    seen = {"dir": None}

    def watch(v):
        """1 s timer (the app's existing one): a video opened or created elsewhere rebuilds the cards; nothing else is polled here."""
        if S.dir != seen["dir"]:
            seen["dir"] = S.dir
            return bump(v)
        return gr.skip()
    timer.tick(watch, version, version)

    def prefs_in():
        if not S.dir:
            return gr.update(), gr.update()
        p = S.media_prefs()
        return p["tool"], p["look"]
    version.change(prefs_in, None, [ns.tool, ns.look])
    demo.load(prefs_in, None, [ns.tool, ns.look])

    def strip_text():
        return MC.strip(S) if S.dir else "Open or create a video first."
    version.change(strip_text, None, ns.strip)
    demo.load(strip_text, None, ns.strip)                               # a reload shows the strip at once (the cards are rebuilt by gr.render on load)

    def set_prefs(tool, look, v):
        err = MC.save_prefs(S, tool, look)
        return (_html(err), v) if err else ("", bump(v))
    ns.tool.input(set_prefs, [ns.tool, ns.look, version], [ns.banner, version])
    ns.look.blur(set_prefs, [ns.tool, ns.look, version], [ns.banner, version])

    # ---- Copy all prompts
    def all_prompts():
        text, err = MC.all_prompts(S)
        return gr.update(value=text, visible=bool(text)), _html(err), ""
    ns.copy_all.click(all_prompts, None, [ns.all_box, ns.banner, ns.all_status]).then(None, ns.all_box, ns.all_status, js=copy_js("mc-all-prompts"))

    # ---- compile (the same handler as the archive workflow's step 5)
    def compile_(gaps):
        msg, rows, credits = V.compile_run(S, gaps)
        return _html(msg), gr.update(value=rows, visible=bool(rows)), gr.update(value=credits, visible=bool(credits))
    ns.compile_btn.click(compile_, ns.gaps, [ns.cmp_banner, ns.prob_df, ns.credits])

    # ---- the cards
    with ns.cards_area:
        @gr.render(inputs=[version, ns.only_empty])
        def draw(v, only_empty):
            cs, err = MC.cards(S, only_empty)
            if err:
                gr.HTML(U.banner_html(err))
                return
            if not cs:
                gr.Markdown("No beats to show." if not only_empty else "Every beat has a visual.")
            for c in cs:
                _card(S, c, ns, version)
    return ns


def _card(S, c, ns, version):
    """One beat card. All handlers close over this beat's number; each returns updates for this card's own components only."""
    b = c["beat"]
    v = card_values(S, c)
    with gr.Column(elem_classes=["mc-card", f"mc-{SLUG[c['state']]}"], elem_id=f"mc-card-{b}"):
        head = gr.Markdown(v["head"], elem_classes=["mc-head"])
        gr.Markdown(c["text"], elem_classes=["mc-narr"])
        with gr.Row(equal_height=False):
            with gr.Column(scale=5, min_width=260):
                prompt = gr.Textbox(value=c["prompt"], label="Generation prompt (copy it into the tool)", lines=6, max_lines=6, interactive=False, elem_id=f"mc-prompt-{b}")
                with gr.Row():
                    copy = gr.Button("Copy prompt", size="sm")
                    copy_status = gr.Markdown("")
            with gr.Column(scale=5, min_width=260):
                img = gr.Image(value=v["img"], visible=v["img"] is not None, interactive=False, height=190, buttons=[], label="Preview")
                vid = gr.Video(value=v["vid"], visible=v["vid"] is not None, interactive=False, height=190, buttons=[], label="Preview (plays the converted clip)")
                drop = gr.File(label="Drop or tap: a picture, GIF or video (a new file replaces the current one)", file_count="single", file_types=["image", "video"], height=130, elem_id=f"mc-drop-{b}")
        with gr.Accordion("Adjust", open=False):
            with gr.Row():
                fit = gr.Radio(FIT_CHOICES, value=v["fit"], label="Fit or fill")
                in_s = gr.Number(value=v["in_s"], minimum=0, label="Start the clip at (seconds)", precision=2)
                mode = gr.Dropdown(MODE_CHOICES, value=v["mode"], label="If the clip is shorter than the beat")
                claim = gr.Dropdown(CLAIM_CHOICES, value=v["claim"], label="On-screen tag for this claim")
            with gr.Row():
                origin = gr.Dropdown(ORIGIN_CHOICES, value=v["origin"], label="Where it comes from")
                ai_class = gr.Dropdown(AI_CHOICES, value=v["ai_class"], label="Is it AI-made?")
                label = gr.Textbox(value=v["label"], label="On-screen label (corner tag)", info="Photoreal AI gets one by default; you can edit it.")
                no_label = gr.Checkbox(value=v["no_label"], label="Show it without a label (I checked the rules)")
            with gr.Row():
                tool_note = gr.Textbox(value=v["tool_note"], label="Tool / model note (optional)")
                licence_note = gr.Textbox(value=v["licence_note"], label="Licence note (needed for 'Other source')")
            save = gr.Button("Save settings")
        with gr.Accordion("Use a diagram or title card instead", open=False):
            with gr.Row():
                c_title = gr.Textbox(value=v["c_title"], label="Card title", max_length=60)
                c_text = gr.Textbox(value=v["c_text"], label="Card text (a date, a place)", max_length=120)
                use_card = gr.Button("Use this title card")
            d_json = gr.Textbox(value=v["d_json"], label="Or a diagram (paste the diagram JSON an AI wrote)", lines=4)
            use_diag = gr.Button("Use this diagram")
        with gr.Row():
            confirm = gr.Button("Still fits (the text changed)", visible=v["stale"], size="sm")
            remove = gr.Button("Remove this visual", visible=v["kind"] != "none", size="sm")

    outs = [head, img, vid, drop, fit, in_s, mode, claim, origin, ai_class, label, no_label, tool_note, licence_note, c_title, c_text, d_json, confirm, remove]
    COUT = outs + [ns.banner, ns.strip]

    def after(msg):
        """Updates for this card + the banner + the top strip, re-read from the Session."""
        cs, err = MC.cards(S)
        row = next((x for x in cs if x["beat"] == b), None)
        vals = card_updates(card_values(S, row)) if row else [gr.update()] * len(outs)
        return vals + [_html(msg), MC.strip(S)]

    copy.click(None, prompt, copy_status, js=copy_js(f"mc-prompt-{b}"))
    drop.upload(lambda f: after(MC.drop_file(S, b, f if isinstance(f, str) else getattr(f, "name", f))), drop, COUT)
    save.click(lambda fi, ins, mo, cl, o, a, lb, nl, tn, ln: after(_save(S, b, fi, ins, mo, cl, o, a, lb, nl, tn, ln)), [fit, in_s, mode, claim, origin, ai_class, label, no_label, tool_note, licence_note], COUT)
    use_card.click(lambda t, x: after(MC.use_card(S, b, t, x)), [c_title, c_text], COUT)
    use_diag.click(lambda t: after(MC.use_diagram(S, b, t)), d_json, COUT)
    confirm.click(lambda: after(MC.confirm(S, b)), None, COUT)
    remove.click(lambda: after(MC.remove(S, b)), None, COUT)
    ai_class.input(lambda cls, cur: MC.default_label(S, _mid(S, b), cls) if (not cur or cur in ("AI illustration", "AI-generated video")) and cls else gr.update(), [ai_class, label], label)


def _mid(S, beat):
    plan = S.sections.get("visual_plan")
    return next((r.media_id for r in (plan.beats if plan else []) if r.beat == beat and r.show == "media"), None)


def _save(S, beat, fit, in_s, mode, claim, origin, ai_class, label, no_label, tool_note, licence_note):
    """Save the card's Adjust box: the clip settings in the plan, and (for a media beat) the media's own fields."""
    msg = MC.adjust(S, beat, fit, in_s, mode, claim)
    if msg.level != "ok":
        return msg
    mid = _mid(S, beat)
    return MC.set_meta(S, mid, origin, ai_class, label, tool_note, licence_note, no_label) if mid else msg
