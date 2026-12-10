"""Server side of the Section Inspector (static/inspector.js). Everything is keyed by (section, ctx): ctx = {} or {"beat": n}.
Reads a section's value for the open video, applies it (checked twice: schema file, then the real model), keeps history (last 20 versions per video+section), named presets
(shared with all videos, `shared/presets/<section>/`), channel defaults (`shared/defaults/<section>.json`), and builds the AI instruction text (hidden preambles first)."""
import json
import os
import time

from . import preambles as pre_mod, schematools as st, spec, store

VOICE_KEYS = ("steps", "cfg", "max_chunk_chars", "lock_seed", "pause", "chunk_gap", "sub_shift", "sub_end_shift")
MAX_HISTORY = 20
GLOBAL_SECTIONS = ("app_prefs", "library", "script", "style_subtitle", "style_look", "style_card", "style_diagram")      # app-wide, no open video needed (Settings, Library, Styles pages); read/apply live in settings_api / styles_lib
PRESET_SECTIONS = ("voice", "subtitle_style", "render")                  # spec: presets exist where the schema says x-presets; this is the check used server-side too


def _key(section, ctx):
    b = (ctx or {}).get("beat")
    sid = (ctx or {}).get("id")
    if isinstance(sid, str) and section.startswith("style_"):               # one history per saved style (v3-14); the id is a file name, keep it to plain characters
        return f"{section}__" + "".join(c if (c.isalnum() or c in "-_") else "_" for c in sid)[:80]
    return f"{section}-{int(b)}" if b else section


def _hist_path(S, section, ctx):
    return os.path.join(S.shared if section in GLOBAL_SECTIONS else S.dir, "inspector", "history", _key(section, ctx) + ".json")


def _applied_path(S):
    return os.path.join(S.dir, "inspector", "applied.json")


def _read(path, default):
    return store.read_json(path, default, kind=type(default))             # damaged: kept as .damaged, the operation is refused (B4)


def _need(S):
    if not S.dir:
        raise ValueError("Open or create a video first.")


def _schema(section):
    return st.load(section)


# ---------------------------------------------------------------- values
def read_value(S, section, ctx):
    """(value, extra) of a section for the open video, with schema defaults filled in."""
    if section.startswith("style_"):                           # v3-14: a saved style of the Styles page (no video needed)
        return _read_style(S, section, ctx)
    if section in GLOBAL_SECTIONS:
        from . import settings_api
        return st.merge_defaults(_schema(section), settings_api.read(S, section)), {}
    _need(S)
    sch = _schema(section)
    if section == "voice":
        stt = S.project["settings"]
        v = {k: stt[k] for k in VOICE_KEYS if k in stt}
        v["pronunciations"] = dict(S.project.get("pronunciations") or {})
        return st.merge_defaults(sch, v), {}
    if section == "beat":
        beats = {b.id: b for b in S.beats()}
        n = int((ctx or {}).get("beat") or (min(beats) if beats else 0))
        if n not in beats:
            raise ValueError(f"The script has no beat {n}." if beats else "The script has no beats yet.")
        plan = S.sections.get("visual_plan")
        rec = next((r.model_dump(exclude_none=True) for r in (plan.beats if plan else []) if r.beat == n), None)
        stale = bool(rec and rec["sha"] != beats[n].sha)
        if rec is None:
            rec = S._placeholder(beats[n])
        return st.merge_defaults(sch, rec), {"beat": n, "stale": stale, "beats": [{"id": i, "text": b.text[:60]} for i, b in sorted(beats.items())], "sha": beats[n].sha}
    if section == "review":                                     # v3-15: which Review checks run, what blocks, what resets an approval (review_state.json config)
        from . import review_core as RC
        return st.merge_defaults(sch, RC.config_of(RC.read_state(S))), {}
    if section == "gif":                                        # v3-12: the GIF studio's encode settings of this video (gif_settings.json)
        from . import gif_api
        cfg = gif_api.read_cfg(S)
        return st.merge_defaults(sch, {**cfg["settings"], "target_mb": cfg["target_mb"]}), {}
    if section == "diagram":                                    # v3-11: the nodes/links document of one beat (the Diagram editor edits the same record)
        from . import diagram_doc as DD
        beats = {b.id: b for b in S.beats()}
        n = int((ctx or {}).get("beat") or (min(beats) if beats else 0))
        if n not in beats:
            raise ValueError(f"The script has no beat {n}." if beats else "The script has no beats yet.")
        plan = S.sections.get("visual_plan")
        rec = next((r for r in (plan.beats if plan else []) if r.beat == n), None)
        doc = None
        if rec is not None and rec.show == "diagram":
            doc = rec.diagram_doc or (DD.from_elements(rec.diagram)[0] if rec.diagram else None)
        return st.merge_defaults(sch, doc or DD.starting_point("flow")), {"beat": n, "has_diagram": doc is not None, "beats": [{"id": i, "text": b.text[:60]} for i, b in sorted(beats.items())]}
    if section == "card":                                       # v3-11: the layered card of one beat (the Card editor edits the same record)
        from . import cards
        beats = {b.id: b for b in S.beats()}
        n = int((ctx or {}).get("beat") or (min(beats) if beats else 0))
        if n not in beats:
            raise ValueError(f"The script has no beat {n}." if beats else "The script has no beats yet.")
        plan = S.sections.get("visual_plan")
        rec = next((r for r in (plan.beats if plan else []) if r.beat == n), None)
        doc = None
        if rec is not None and rec.show == "card" and rec.card:
            doc = rec.card.doc or cards.from_title_text(rec.card.title, rec.card.text)
        return st.merge_defaults(sch, doc or cards.starting_point("title", None)), {"beat": n, "has_card": doc is not None, "beats": [{"id": i, "text": b.text[:60]} for i, b in sorted(beats.items())]}
    if section == "look":                                       # v3-07: this video's own copy of the look (look.json), hidden templates shown resolved (the default text when the look has no override)
        from . import looks as L
        ch = L.snapshot(S)
        if ch is None:
            raise ValueError("Choose or create a look first (Look step).")
        res = L.resolve(ch["look"], S.shared)
        v = {**ch["look"], "preambles": {k: res[k]["text"] for k in L.TOOLS}}
        return st.merge_defaults(sch, v), {"saved_name": ch.get("name"), "saved_id": ch.get("id"), "diff": [d["field"] for d in L.working_diff(S)], "from": {k: res[k]["from"] for k in L.TOOLS}}
    m = S.get(section)
    return st.merge_defaults(sch, m.model_dump()), {}


STYLE_KIND = {"style_subtitle": "subtitles", "style_look": "looks", "style_card": "cards", "style_diagram": "diagrams"}


def _read_style(S, section, ctx):
    from . import looks as L, styles_lib as SL
    kind, sid = STYLE_KIND[section], (ctx or {}).get("id")
    if not sid:
        raise ValueError("Choose a style in the Styles page first.")
    it = SL.get_item(S, kind, sid)
    v = dict(it["doc"])
    if kind == "looks":
        res = L.resolve(it["doc"], S.shared)
        v["preambles"] = {k: res[k]["text"] for k in L.TOOLS}
    return st.merge_defaults(_schema(section), v), {"style": {"id": sid, "name": it["name"], "kind": kind}}


def _apply_style(S, section, ctx, value):
    from . import looks as L, styles_lib as SL
    kind, sid = STYLE_KIND[section], (ctx or {}).get("id")
    if not sid:
        raise ValueError("Choose a style in the Styles page first.")
    v = dict(value)
    if kind == "looks":
        dflt = L.default_templates(S.shared)
        v["preambles"] = {k: t for k, t in (v.get("preambles") or {}).items() if isinstance(t, str) and t.strip() and t.strip() != dflt.get(k, "").strip()}      # a text equal to the app default is no override
    SL.apply_doc(S, kind, sid, v)


def channel_default(S, section):
    d = store.load_default(S.shared, section)
    return None if d is None else st.merge_defaults(_schema(section), d)


def schema_default(section):
    return st.defaults(_schema(section))


def _differs(a, b):
    return bool(st.diff(a, b))


# ---------------------------------------------------------------- history / presets bookkeeping
def history(S, section, ctx):
    return _read(_hist_path(S, section, ctx), [])


def _push_history(S, section, ctx, value, label):
    h = history(S, section, ctx)
    if h and h[-1]["value"] == value:
        return h
    h.append({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "label": label, "value": value})
    h = h[-MAX_HISTORY:]
    store.atomic_write_json(_hist_path(S, section, ctx), h)
    return h


def _videos(S):
    base = os.path.join(S.root, "channels")
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        for v in sorted(os.listdir(os.path.join(base, ch))):
            d = os.path.join(base, ch, v)
            if os.path.exists(os.path.join(d, "project.json")):
                yield d


def preset_list(S, section):
    if section not in PRESET_SECTIONS:
        return []
    used = {}
    for d in _videos(S):
        for sec, name in _read(os.path.join(d, "inspector", "applied.json"), {}).items():
            if sec == section:
                used[name] = used.get(name, 0) + 1
    out = []
    for n in store.list_presets(S.shared, section):
        try:
            out.append({"name": n, "used": used.get(n, 0), "value": store.load_preset(S.shared, section, n)})
        except (OSError, ValueError, KeyError, TypeError):                          # B17: a damaged preset is skipped
            continue
    return out


def _mark_applied(S, section, preset):
    p = _applied_path(S)
    a = _read(p, {})
    if preset:
        a[section] = preset
    else:
        a.pop(section, None)
    store.atomic_write_json(p, a)


# ---------------------------------------------------------------- ops
def get(S, a):
    section, ctx = a.get("section"), a.get("ctx") or {}
    sch = _schema(section)
    if section == "voice" and ctx.get("defaults"):             # Voices page (v3-06): the channel DEFAULT only, no video needed
        cd = channel_default(S, section)
        sd = schema_default(section)
        val = st.merge_defaults(sch, dict(cd or {}))
        return {"ok": True, "section": section, "value": val, "extra": {}, "schema_default": sd, "channel_default": cd, "overrides_default": False, "history": [], "presets": preset_list(S, section),
                "applied_preset": None, "preambles": [], "video": "", "can_default": True, "defaults_only": True}
    value, extra = read_value(S, section, ctx)
    cd = channel_default(S, section) if "default" in sch.get("x-scopes", []) else None
    applied = None if section in GLOBAL_SECTIONS else _read(_applied_path(S), {}).get(section)
    return {"ok": True, "section": section, "value": value, "extra": extra, "schema_default": schema_default(section), "channel_default": cd,
            "overrides_default": bool(cd is not None and _differs(cd, value)), "history": history(S, section, ctx), "presets": preset_list(S, section), "applied_preset": applied,
            "preambles": [{"id": k, **{x: v[x] for x in ("name", "use", "text")}} for k, v in pre_mod.load(S.shared).items()],
            "video": (S.project or {}).get("title", "") if S.dir else "", "can_default": "default" in sch.get("x-scopes", [])}


def _apply_voice(S, value):
    eng = S.engine
    cur = S.project["settings"]
    for k in VOICE_KEYS:
        if k in value and cur.get(k) != value[k]:
            eng.set_setting(k, value[k])
    pr = dict(value.get("pronunciations") or {})
    if pr != (S.project.get("pronunciations") or {}):
        eng.set_pronunciations(pr)


def _apply_beat(S, value, ctx):
    n = int((ctx or {}).get("beat") or value.get("beat", 0))
    if value.get("beat") != n:
        raise ValueError(f"This record is for beat {value.get('beat')}, not beat {n}.")

    def mut(recs, beats):
        if n not in beats:
            raise ValueError(f"The script has no beat {n}.")
        if value.get("sha") != beats[n].sha:
            raise ValueError(f"The text of beat {n} changed since this record was made. Close and open the settings again.")
        recs[n] = {k: v for k, v in value.items() if v is not None}
    S.edit_records(mut)


def apply(S, root, a):
    section, ctx, scope, value = a.get("section"), a.get("ctx") or {}, a.get("scope") or "video", a.get("value")
    sch = _schema(section)
    if scope not in sch.get("x-scopes", ["video"]):
        raise ValueError(f"{sch.get('title', section)} has no '{scope}' scope.")
    errs = st.check(sch, value)
    if errs:
        raise ValueError(f"{len(errs)} problem(s): {errs[0]['path'] or 'value'}: {errs[0]['msg']}")
    label = (a.get("label") or "Applied")[:60]
    if scope == "default":
        data = {k: v for k, v in value.items() if k != "pronunciations"} if section == "voice" else value
        if section in spec.SECTIONS:
            spec.validate(section, data)                              # the real model must accept it too
        store.save_default(S.shared, section, data)
        return {"ok": True, "scope": "default", **get(S, {"section": section, "ctx": ctx})}
    if section.startswith("style_"):
        _apply_style(S, section, ctx, value)
        _push_history(S, section, ctx, value, label)
        return {"ok": True, "scope": "video", **get(S, {"section": section, "ctx": ctx})}
    if section in GLOBAL_SECTIONS:
        from . import settings_api
        settings_api.apply(S, section, value)
        _push_history(S, section, ctx, value, label)
        return {"ok": True, "scope": "video", **get(S, {"section": section, "ctx": ctx})}
    _need(S)
    if section == "voice":
        _apply_voice(S, value)
    elif section == "beat":
        _apply_beat(S, value, ctx)
    elif section == "review":
        from . import review_core as RC
        clean_cfg = {k: value[k] for k in RC.CONFIG_DEFAULT if k in value}
        RC.txn(S, lambda d: d.__setitem__("config", clean_cfg))
        RC._VIEW.pop(S.dir, None)
    elif section == "gif":
        from . import gif_api
        cfg = gif_api.read_cfg(S)
        v = dict(value)
        cfg["target_mb"] = v.pop("target_mb", cfg["target_mb"])
        cfg["settings"] = gif_api.G.clean_settings(v)
        gif_api.write_cfg(S, cfg)
    elif section == "card":
        n = int((ctx or {}).get("beat") or 0)
        if not any(b.id == n for b in S.beats()):
            raise ValueError(f"The script has no beat {n}.")
        S.set_beat_card_doc(n, value)
    elif section == "diagram":
        n = int((ctx or {}).get("beat") or 0)
        if not any(b.id == n for b in S.beats()):
            raise ValueError(f"The script has no beat {n}.")
        S.set_beat_diagram_doc(n, value)
    elif section == "look":
        from . import looks as L
        dflt = L.default_templates(S.shared)
        L.set_working(S, {**value, "preambles": {k: t for k, t in (value.get("preambles") or {}).items() if isinstance(t, str) and t.strip() and t.strip() != dflt.get(k, "").strip()}})          # a template equal to the default is no override (it follows the global default)
    else:
        S.set_section(section, spec.validate(section, value))
    _push_history(S, section, ctx, value, label)
    if a.get("preset") is not None:
        _mark_applied(S, section, a.get("preset") or None)
    return {"ok": True, "scope": "video", **get(S, {"section": section, "ctx": ctx})}


def preset(S, a):
    """actions: save, delete, rename, duplicate, import. (load happens in the browser: it only fills the form; Apply stores it.)"""
    section, act, name = a.get("section"), a.get("action"), (a.get("name") or "").strip()
    if section not in PRESET_SECTIONS:
        raise ValueError("This section has no presets.")
    sch = _schema(section)
    if act in ("save", "import"):
        value = a.get("value")
        if act == "import":
            r = st.parse_text(section, a.get("text") or "")
            if not r["ok"]:
                raise ValueError(f"The file is not a valid {sch.get('title', section)} preset: {r['errors'][0]['msg']}")
            value, name = r["data"], name or r["preset_name"]
        errs = st.check(sch, value)
        if errs:
            raise ValueError(f"Cannot save: {errs[0]['path'] or 'value'}: {errs[0]['msg']}")
        if not name:
            raise ValueError("Give the preset a name.")
        store.save_preset(S.shared, section, name, value)
    elif act == "delete":
        removed = store.load_preset(S.shared, section, name)
        store.delete_preset(S.shared, section, name)
        return {"ok": True, "removed": {"name": name, "value": removed}, "presets": preset_list(S, section)}
    elif act in ("rename", "duplicate"):
        new = (a.get("new_name") or "").strip()
        if not new:
            raise ValueError("Give the new name.")
        if store.slug(new) != store.slug(name) and new in store.list_presets(S.shared, section):
            raise ValueError(f"A preset called '{new}' exists.")
        val = store.load_preset(S.shared, section, name)
        store.save_preset(S.shared, section, new, val)
        if act == "rename" and store.slug(new) != store.slug(name):
            store.delete_preset(S.shared, section, name)
    else:
        raise ValueError(f"unknown preset action {act!r}")
    return {"ok": True, "presets": preset_list(S, section)}


def default_clear(S, a):
    store.delete_default(S.shared, a.get("section"))
    return {"ok": True}


def ai(S, a):
    section, ctx = a.get("section"), a.get("ctx") or {}
    parts = a.get("parts") or ["task", "schema", "preamble:strict_json"]
    ordered = [p for p in parts if p.startswith("preamble:")] + [p for p in ("task", "schema") if p in parts]
    c = {"video": S.project.get("title", "this video") if S.dir else "this video", "beat": (ctx or {}).get("beat", "?")}
    txt = st.ai_text(section, ordered, c, pre_mod.texts(S.shared), a.get("task") or None)
    n_pre = sum(1 for p in parts if p.startswith("preamble:"))
    shown = st.ai_text(section, [p for p in ordered if not p.startswith("preamble:")], c, pre_mod.texts(S.shared), a.get("task") or None)
    lines = sum(len(pre_mod.texts(S.shared)[p.split(":", 1)[1]].splitlines()) for p in parts if p.startswith("preamble:"))
    preview = (f"// [hidden preamble: {n_pre} variant{'s' if n_pre != 1 else ''}, {lines} line{'s' if lines != 1 else ''}, added when you copy]\n\n" if n_pre else "") + shown
    return {"ok": True, "text": txt, "preview": preview, "tokens": st.tokens(txt), "blank": st.blank_template(section)}


def ai_answer(S, a):
    section = a.get("section")
    r = st.parse_text(section, a.get("text") or "")
    return {"ok": True, "parsed": r}


def act(S, root, a):
    """Entry used by shell_api.act for ops that start with 'insp_'."""
    op = a.get("op")
    if op == "insp_get":
        return get(S, a)
    if op == "insp_apply":
        return apply(S, root, a)
    if op == "insp_preset":
        return preset(S, a)
    if op == "insp_default_clear":
        return default_clear(S, a)
    if op == "insp_ai":
        return ai(S, a)
    if op == "insp_ai_answer":
        return ai_answer(S, a)
    raise ValueError(f"unknown inspector action {op!r}")
