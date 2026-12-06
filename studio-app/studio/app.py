"""Gradio front end. Thin: every action calls Session (tested) and shows its result or its error in the page.
Rules from the design review: nothing technical (GPU, Drive sync, timings) is shown on the main screens; each tab has an Info button
that opens a card. Every section can be pasted as JSON, and every tab can copy its AI instructions."""
import json
import os

import gradio as gr

from . import assets, media_ui, spec, store, visuals_ui, voices
from . import audio_serving, gate, theme as theme_mod, home_ui, script_step_ui, script_ui, shell_ui, voice_ui, look_ui
from .session import Session, split_paragraphs, whole_number

KIT_CSS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "vs", "ui.css"), encoding="utf-8").read()
# FRAME_CSS goes in <head>, not in css=: Gradio prefixes every selector inside @media with '.gradio-container .contain', which never matches the body-level frame (found in the browser test).
FRAME_CSS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "frame.css"), encoding="utf-8").read()
LIBSET_CSS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "library_settings.css"), encoding="utf-8").read()
STORAGE_CSS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "storage.css"), encoding="utf-8").read()
INSPECTOR_CSS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "inspector.css"), encoding="utf-8").read()
KIT_JS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "vs", "ui.js"), encoding="utf-8").read()
CSS = theme_mod.css() + """
.err{color:#e07a6a}.ok{color:#8fbf8f}.hide{display:none!important}
""" + visuals_ui.CSS + media_ui.CSS + KIT_CSS + script_ui.CSS


def _safe(fn):
    """A failing action shows its message in the status box instead of an empty page (learned in the Colab spike)."""
    def run(*a):
        try:
            return fn(*a)
        except Exception as e:                                     # shown to the user, never swallowed
            return f"ERROR: {e}"
    return run


def list_videos(root):
    out = []
    base = os.path.join(root, "channels")
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        for v in sorted(os.listdir(os.path.join(base, ch))):
            if os.path.exists(os.path.join(base, ch, v, "project.json")):
                out.append(f"{ch}/{v}")
    return out


def build(root, S: Session, models=None):
    def need_video():
        if not S.dir:
            raise ValueError("open or create a video first (top of the page)")

    with gr.Blocks(title="Voice Studio", fill_width=True) as demo:
        shell_ui.layout(S, root)                                   # the visible header + tab bar (custom); everything below in this row is hidden plumbing
        with gr.Row(elem_id="plumb"):
            video_pick = gr.Dropdown(list_videos(root), label="Open video", show_label=False, container=False, scale=0, elem_id="video-pick-plumb", allow_custom_value=False)
            open_btn = gr.Button("Open", size="sm", elem_id="btn-open-plumb")
            refresh_btn = gr.Button("↻", size="sm", elem_id="btn-refresh-plumb")
        status = gr.Textbox(show_label=False, container=False, interactive=False, lines=1, max_lines=1, placeholder="status", elem_id="status-strip")
        home = home_ui.layout(S, root)
        script_step_ui.layout(S, root)                              # the Script step page (drawn into the frame's page layer for step 'script')
        voice_ui.layout(S, root)                                    # the Voice step page (drawn into the frame's page layer for step 'voice')
        look_ui.layout(S, root)                                     # the Look step page (step 'look')
        reload_btn = gr.Button("reload", elem_id="btn-reload", elem_classes=["hide"])
        # Hidden triggers the shell's connection manager clicks when a job state changes. They replace the old always-on gr.Timer(1.0), which fired a Gradio event every
        # second forever and produced the repeated "Could not parse server response" toasts when the tunnel answered with an HTML error page.
        render_tick_btn = gr.Button("render tick", elem_id="btn-render-tick", elem_classes=["hide"])
        vis_tick_btn = gr.Button("visuals tick", elem_id="btn-vis-tick", elem_classes=["hide"])

        with gr.Tabs(elem_id="main-tabs"):
            # ------------------------------------------------ video + script
            with gr.Tab("Script"):
                script_ui.layout(S, root)


            # ------------------------------------------------ voices
            with gr.Tab("Voices"):
                gr.Markdown("Clone-only. Use your own voice, or a person who agreed. The transcript must be exactly what is said in the clip.")
                v_file = gr.Audio(type="filepath", label="Clip (wav, 10–30 s, clean)")
                with gr.Row():
                    v_name = gr.Textbox(label="Voice name")
                    v_consent = gr.Textbox(label="Consent note (whose voice, and that they agreed)")
                v_text = gr.Textbox(lines=3, label="Words in the clip")
                v_suggest = gr.Button("Suggest words with Whisper (needs models loaded)")
                v_played = gr.Checkbox(label="I played the clip and compared the words", value=False)
                v_save = gr.Button("Save voice", variant="primary")
                v_list = gr.Dataframe(headers=["Voice", "Words confirmed", "Clip issues"], interactive=False)
                v_refresh = gr.Button("Refresh")

            # ------------------------------------------------ subtitles
            with gr.Tab("Subtitles"):
                sub_json = gr.Code(language="json", lines=18, label="Caption style (JSON)")
                with gr.Row():
                    sub_load = gr.Button("Reload from video")
                    sub_apply = gr.Button("Apply", variant="primary")
                    sub_prev = gr.Button("Preview look")
                with gr.Row():
                    preset_dd = gr.Dropdown([], label="Saved styles", allow_custom_value=True)
                    preset_name = gr.Textbox(label="Save as")
                    preset_load = gr.Button("Load")
                    preset_save = gr.Button("Save current")
                sub_img = gr.Image(label="Preview", interactive=False)
                sub_ai = gr.Button("Copy AI instructions")
                sub_ai_box = gr.Textbox(lines=8, buttons=["copy"], label="AI instructions: subtitle_style")

            # ------------------------------------------------ visuals
            with gr.Tab("Visuals"):
                mui = media_ui.layout(S)
                chk = visuals_ui.checklist_card()
                with gr.Accordion("Search archives (optional)", open=False):
                    gr.Markdown("**Archive search is coming later.** The controls below are built but switched off: your own pictures, GIFs and clips above are the main source.")
                    vis = visuals_ui.layout()
                    gr.Markdown("---")
                    adv = gr.Accordion("Advanced: scene plan JSON and manual image search", open=False)
                with adv:
                    plan_json = gr.Code(language="json", lines=14, label="Scene plan (JSON)")
                    with gr.Row():
                        plan_load = gr.Button("Reload")
                        plan_apply = gr.Button("Apply", variant="primary")
                        plan_tl = gr.Button("Show timeline")
                    tl_table = gr.Dataframe(headers=["Start", "End", "Para", "Scene", "Image", "Motion"], interactive=False)
                    tl_warn = gr.Textbox(label="Warnings", lines=4, interactive=False)
                    gr.Markdown("### Find images")
                    with gr.Row():
                        q = gr.Textbox(label="Search", scale=3)
                        src = gr.CheckboxGroup(["cleveland", "aic"], value=["cleveland", "aic"], label="Sources", scale=2)
                        q_btn = gr.Button("Search", variant="primary", elem_id="vs-manual-search", interactive=False)
                    gallery = gr.Gallery(label="Results (open licence only)", columns=4, height=420)
                    found = gr.State([])
                    pick_json = gr.Textbox(label="Selected image as asset JSON (paste into a scene)", lines=8, buttons=["copy"])
                    vis_ai = gr.Button("Copy AI instructions")
                    vis_ai_box = gr.Textbox(lines=8, buttons=["copy"], label="AI instructions: scene_plan")

            # ------------------------------------------------ preview
            with gr.Tab("Preview"):
                gr.HTML("", elem_id="rn-prog", apply_default_css=False)         # animated render progress, drawn by the shell from the connection manager's poll
                ready_box = gr.Textbox(label="Before you render", lines=5, interactive=False)
                ready_btn = gr.Button("Check")
                render_json = gr.Code(language="json", lines=8, label="Render settings (JSON)")
                render_apply = gr.Button("Apply settings")
                with gr.Row():
                    draft_btn = gr.Button("Draft (480p, fast)")
                    final_btn = gr.Button("Final render", variant="primary")
                    cancel_btn = gr.Button("Cancel render")
                rstat = gr.Textbox(label="Render", interactive=False)
                video = gr.Video(label="Result")

            # ------------------------------------------------ package
            with gr.Tab("Package"):
                pk_json = gr.Code(language="json", lines=14, label="YouTube package (JSON)")
                with gr.Row():
                    pk_apply = gr.Button("Apply", variant="primary")
                    pk_build = gr.Button("Build text")
                pk_out = gr.Textbox(lines=14, buttons=["copy"], label="Title and description (credits added automatically)")
                pk_ai = gr.Button("Copy AI instructions")
                pk_ai_box = gr.Textbox(lines=8, buttons=["copy"], label="AI instructions: package")

        demo.load(None, None, None, js=visuals_ui.KEYS_JS)

        # ---------------------------------------------------------------- wiring
        def do_open(v):
            need = v or ""
            ch_, vid = need.split("/", 1)
            d = os.path.join(root, "channels", ch_, vid)
            p = store.load_project(os.path.join(d, "project.json"))
            S.open_video(p["channel"], p["number"], p["title"])
            return f"Opened {need}"
        open_btn.click(_safe(do_open), video_pick, status)
        refresh_btn.click(lambda: gr.update(choices=list_videos(root)), None, video_pick)

        def reload_sections():
            cur = f"{S.project['channel']}/{S.project['folder']}" if S.dir else None
            return [S.get_json("subtitle_style") if S.dir else "", S.get_json("scene_plan") if S.dir else "", S.get_json("render") if S.dir else "", S.get_json("package") if S.dir else "",
                    gr.update(choices=list_videos(root), value=cur)]
        reload_btn.click(reload_sections, None, [sub_json, plan_json, render_json, pk_json, video_pick])

        for btn, box, sec in ((sub_ai, sub_ai_box, "subtitle_style"), (vis_ai, vis_ai_box, "scene_plan"), (pk_ai, pk_ai_box, "package")):
            btn.click(lambda s=sec: S.docs(s), None, box)

        def v_rows():
            return [[v["id"], "yes" if not v["needs_transcript"] else "NO", "; ".join(map(str, v.get("clip_issues") or [])) or "none"] for v in voices.list_voices(S.shared)]
        v_refresh.click(v_rows, None, v_list)

        def do_vsave(f, n, c, t, played):
            if not f:
                raise ValueError("add a clip")
            if not played:
                raise ValueError("play the clip and compare the words, then tick the box")
            v = voices.save_voice(S.shared, n, f, prompt_text=t, consent_note=c)
            voices.set_transcript(S.shared, v["id"], t, True)
            return f"Saved voice '{v['id']}'"
        v_save.click(_safe(do_vsave), [v_file, v_name, v_consent, v_text, v_played], status).then(v_rows, None, v_list)

        def do_suggest(f):
            if not models:
                raise ValueError("the speech models are not available in this run")
            return models.get("checker")(f)                      # reloads the checker when it was unloaded (first call can take a few seconds)
        v_suggest.click(_safe(do_suggest), v_file, v_text)

        def section_loader(sec, box):
            return lambda: (need_video(), S.get_json(sec))[1]
        for sec, box, ld in (("subtitle_style", sub_json, sub_load), ("scene_plan", plan_json, plan_load), ("render", render_json, None), ("package", pk_json, None)):
            if ld is not None:
                ld.click(_safe(section_loader(sec, box)), None, box)
        open_btn.click(lambda: [S.get_json("subtitle_style") if S.dir else "", S.get_json("scene_plan") if S.dir else "",
                                S.get_json("render") if S.dir else "", S.get_json("package") if S.dir else ""], None,
                       [sub_json, plan_json, render_json, pk_json])

        def applier(sec):
            def f(t):
                need_video()
                r = S.apply_paste(t, default_section=sec)
                return "\n".join(r)
            return _safe(f)
        for sec, box, btn in (("subtitle_style", sub_json, sub_apply), ("scene_plan", plan_json, plan_apply), ("render", render_json, render_apply), ("package", pk_json, pk_apply)):
            btn.click(applier(sec), box, status)

        sub_prev.click(_safe(lambda: (need_video(), S.style_preview())[1]), None, sub_img)
        preset_save.click(_safe(lambda n: (need_video(), S.save_preset("subtitle_style", n), f"Saved style '{n}'")[2]), preset_name, status).then(
            lambda: gr.update(choices=S.presets("subtitle_style") if S.dir else []), None, preset_dd)
        preset_load.click(_safe(lambda n: (need_video(), S.load_preset("subtitle_style", n), f"Loaded style '{n}'")[2]), preset_dd, status).then(
            _safe(lambda: S.get_json("subtitle_style")), None, sub_json)

        def do_tl():
            need_video()
            segs, warns = S.timeline()
            rows = [[f"{g.start:.1f}", f"{g.end:.1f}", g.paragraph, g.scene or "-", (g.asset or {}).get("title") or (f"media {g.media['id']}" if g.media else None) or "(none)", g.motion] for g in segs]
            return rows, "\n".join(warns) or "none"
        plan_tl.click(_safe(do_tl), None, [tl_table, tl_warn])

        def do_search(qq, sources):
            res, st = assets.search(qq, sources, 12)
            gal = [(r["thumb"], f"{r['title']} · {r['creator']} · {r['source']} {r['licence']}") for r in res]
            return gal, res, "; ".join(f"{k}: {v}" for k, v in st.items())
        q_btn.click(_safe(do_search), [q, src], [gallery, found, status])

        def do_pick(res, evt: gr.SelectData):
            r = res[evt.index]
            keep = ("source", "id", "url", "page_url", "title", "creator", "licence", "credit")
            return json.dumps({"paragraph": 1, "starts_at": "", "asset": {k: r[k] for k in keep}}, indent=2, ensure_ascii=False)
        gallery.select(do_pick, found, pick_json)

        ready_btn.click(_safe(lambda: (need_video(), "\n".join(f"[{lv.upper()}] {t}" for lv, t in S.check_ready()) or "Ready to render")[1]), None, ready_box)
        draft_btn.click(_safe(lambda: (need_video(), S.render("draft"), "Draft started")[2]), None, rstat)
        final_btn.click(_safe(lambda: (need_video(), S.render("final"), "Final render started")[2]), None, rstat)
        cancel_btn.click(lambda: S.cancel_render() or "Cancelling", None, rstat)

        shown = {"out": None}

        def rtick():
            r = S.render_state
            txt = f"{r['state']} {int(100 * r['progress'])}%" + (f"  {r['error']}" if r["error"] else "") + (f"  took {r['seconds']}s" if r["seconds"] else "")
            out = r["out"] if r["state"] == "done" else None
            if out == shown["out"]:
                return txt, gr.update()                                  # same video as last tick: do not send it again (Gradio re-hashes and copies a big file every second)
            shown["out"] = out
            return txt, out
        render_tick_btn.click(rtick, None, [rstat, video])
        visuals_ui.wire(vis, S, open_btn, demo, vis_tick_btn)
        visuals_ui.wire_checklist(chk, S)

        def do_pk():
            need_video()
            p = S.package_text()
            return f"{p['title']}\n\n{p['description']}\n\nTags: {', '.join(p['tags'])}" + ("\n\nPROBLEMS:\n- " + "\n- ".join(p["problems"]) if p["problems"] else "")
        pk_build.click(_safe(do_pk), None, pk_out)
    return demo


def launch(root, make_engine, models=None, shared=None, login=None, drive_root=None, hub=None, **kw):
    """login = (user, password) turns the own login gate on (gate.py); None = no gate (local runs, tests). /healthz answers either way. share=True is the only working Colab link."""
    S = Session(root, make_engine, shared)
    # storage session (v3-19): Drive = the shared folder when it is not the local one (Colab: root=/content/studio_local, shared=Drive), or an explicit drive_root; hub = durable per-video sync queues
    S.drive_root = drive_root if drive_root is not None else (shared if shared and os.path.abspath(shared) != os.path.abspath(root) else None)
    S.hub, S.models = hub, models
    if models is not None:
        models.on_use = lambda k: S.idle.touch("model:" + k)
    if S.drive_root:
        from . import storage
        storage.sync_stubs(root, S.drive_root, skip_ids={i["id"] for i in storage.trash_list(S.shared)})      # Drive videos this runtime does not have: listed from their manifest, not restored
        if hub is not None:
            hub.adopt_local()                                                                              # saved pending lists + a comparison with Drive: files lost in a crash are queued again
            hub.start()
        last = storage.get_last_opened(S.shared)                                                           # only the last-opened video is copied back at start (the others wait until you open them)
        if last and storage.state_of(os.path.join(root, "channels", *last.split("/"))) == "drive":
            from . import storage_api
            try:
                storage_api.restore_start(S, root, last)
            except ValueError:
                pass
    demo = build(root, S, models)
    demo.queue()
    # Gradio serves (and moves into its cache) only files under the cwd, the temp dir and allowed_paths. The project folder (Colab: /content/studio_local) is usually none of
    # those, so contact sheets and final.mp4 never showed. Allow the project folder only; anything else on disk stays refused.
    allowed = [os.path.abspath(root), os.path.abspath(os.path.join(shared or root, "library"))] + [p for p in (kw.pop("allowed_paths", None) or [])]
    kw.setdefault("max_file_size", "500mb")                           # uploads of the user's own pictures, GIFs and clips (media.MAX_BYTES)
    kw.setdefault("ssr_mode", False)                                   # the Node SSR proxy sits in front of the gate otherwise
    kw["app_kwargs"] = {**(kw.get("app_kwargs") or {}), **gate.app_kwargs(*(login or (None, None)))}
    from starlette.middleware import Middleware                                  # audio files: short private cache + Accept-Ranges on 206 (headers only)
    kw["app_kwargs"]["middleware"] = list(kw["app_kwargs"].get("middleware") or []) + [Middleware(audio_serving.CacheHeaders)]

    demo.launch(theme=theme_mod.theme(), css=CSS, head="<style>" + FRAME_CSS + INSPECTOR_CSS + LIBSET_CSS + STORAGE_CSS + home_ui.CSS + script_step_ui.CSS + voice_ui.CSS + look_ui.CSS + "</style><script>" + KIT_JS + "</script>", allowed_paths=allowed, **kw)
    return S, demo
