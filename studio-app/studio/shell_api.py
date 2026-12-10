"""App header backend (no Gradio): project list/open, session info, paste any section, AI instructions, saved time. One act() with a single JSON argument."""
import hashlib, json, os, time
from . import diag, home_api, inspector_api, modelload, spec, steps as steps_mod, storage_api, store, voices


def _saved(S):
    """Time of the last write to the project file (the engine and the page both save through it)."""
    if not S.dir:
        return ""
    try:
        return "Saved " + time.strftime("%H:%M", time.localtime(os.path.getmtime(os.path.join(S.dir, "project.json"))))
    except OSError:
        return ""


def state(S, root):
    projs = [{"id": p["id"], "title": p["title"], "channel": p["channel"], "paras": p["paras"], "edited": ""} for p in home_api.list_projects(root)]
    cur = f"{S.project['channel']}/{S.project['folder']}" if S.dir and S.project else None
    busy = bool(S.dir and (S.engine.state in ("running", "pausing") or (S.render_state or {}).get("state") == "running"))
    return {"open": bool(S.dir), "busy": busy, "current": cur, "title": (S.project or {}).get("title") if S.dir else None, "projects": projs, "saved": _saved(S), "sections": list(spec.SECTIONS)}


def _render_snap(S):
    r = dict(S.render_state or {})
    return {"state": r.get("state", "idle"), "progress": round(float(r.get("progress") or 0), 3), "error": r.get("error"), "kind": r.get("kind"), "seconds": r.get("seconds"),
            "elapsed": round(time.time() - r["t0"], 1) if r.get("state") == "running" and r.get("t0") else None,          # v3-16: the Render page's elapsed time (measured)
            "out": r.get("out") if r.get("state") == "done" else None}


def _search_snap(S):
    if not S.dir:
        return {"state": "idle", "done": 0, "total": 0}
    j = S.search_state()
    return {"state": j.get("state", "idle"), "done": j.get("done", 0), "total": j.get("total", 0)}


def poll(S, root):
    """The one cheap answer the connection manager polls: the open video's derived steps (steps.py), job states (render, search, voice engine), save time. Jobs themselves return at once;
    this is how every page and the footer learn about them (there is no gr.Timer any more)."""
    d = steps_mod.derive(steps_mod.facts_open(S)) if S.dir else steps_mod.derive({})
    cur = f"{S.project['channel']}/{S.project['folder']}" if S.dir and S.project else None
    busy = bool(S.dir and (S.engine.state in ("running", "pausing") or (S.render_state or {}).get("state") == "running"))
    out = {"open": bool(S.dir), "current": cur, "title": (S.project or {}).get("title") if S.dir else None, "busy": busy, "saved": _saved(S), "steps": d,
           "render": _render_snap(S), "search": _search_snap(S), "engine": (S.engine.state if S.dir else "idle"),
           "drive": (S.engine.snapshot()["sync"] if S.dir else None), "storage": storage_api.poll_part(S, root)}
    out["sig"] = hashlib.sha1(json.dumps(out, sort_keys=True, default=str).encode()).hexdigest()[:12]
    return out


def projects(S, root):
    """Switcher rows: every video with its current step, that step's state, issue count and a 'running' flag (the open video only: jobs live in memory)."""
    cur = f"{S.project['channel']}/{S.project['folder']}" if S.dir and S.project else None
    rows = []
    for p in home_api.list_projects(root):
        if p.get("storage") in ("drive", "restoring", "damaged"):
            r = home_api.archived_row(p)
            rows.append({"id": p["id"], "title": p["title"], "channel": p["channel"], "paras": p["paras"], "step": r["step"], "state": "idle", "issues": r["issues"], "done_n": r["done_n"],
                         "label": "On Drive only" if p["storage"] == "drive" else "Restoring", "running": False, "current": False, "approx": False, "storage": p["storage"]})
            continue
        if p.get("broken") or p.get("missing"):
            rows.append({"id": p["id"], "title": p["title"], "channel": p["channel"], "step": "script", "state": "attn", "issues": 1, "label": "No project file" if p.get("missing") else "Unreadable", "running": False, "current": False})
            continue
        d_ = os.path.join(root, "channels", p["id"])
        if p["id"] == cur:
            f = steps_mod.facts_open(S); d = steps_mod.derive(f)
        else:
            d, ap = home_api._derived_closed(root, d_)                     # ONE derivation with Home (the exact one), not the file-only estimate
            f = {"approx": ap}
        st = next(x for x in d["steps"] if x["key"] == d["current"])
        busy = bool(p["id"] == cur and S.engine is not None and (S.engine.state in ("running", "pausing") or (S.render_state or {}).get("state") == "running"))
        rows.append({"id": p["id"], "title": p["title"], "channel": p["channel"], "paras": p["paras"], "step": d["current"], "state": st["state"], "issues": d["issues"], "done_n": d["done_n"],
                     "label": st["label"] + (" " + st["count"] if st["count"] else ""), "running": busy, "current": p["id"] == cur, "approx": f.get("approx", False)})
    return rows


def _rows(S):
    i = S.info()
    r = i.get("render") or {}
    rows = [("Video", i["video"]), ("Voice", i["voice"] or "none"), ("Paragraphs", f"{i['paragraphs']} ({i['audio_done']} with audio)"), ("Voice engine", i["engine"]),
            ("Drive copy", f"{i['drive_sync']}" + (f", {i['drive_pending']} waiting" if i["drive_pending"] else "")), ("Render", f"{r.get('state', 'idle')}" + (f" {int(100 * (r.get('progress') or 0))}%" if r.get("state") == "running" else "")),
            ("Audio made, total", f"{i['generation_seconds_total']} s of generation")]
    if i.get("sections_dropped_on_open"):
        rows.append(("Sections dropped on open", ", ".join(i["sections_dropped_on_open"])))
    return rows, i


PREF_DEFAULTS = {"show_archived": True, "motion": "system", "text_size": "M", "density": "comfortable", "quiet": False, "listen_speed": 1, "chime": False, "leave_warn": True}
PREF_ALLOWED = {"show_archived": (True, False), "motion": ("system", "reduce", "full"), "text_size": ("S", "M", "L"), "density": ("comfortable", "compact"), "quiet": (True, False), "listen_speed": (0.75, 1, 1.25, 1.5, 2), "chime": (True, False), "leave_warn": (True, False)}


def _prefs_path(S):
    return os.path.join(S.shared, "ui_prefs.json")


def prefs_get(S):
    try:
        d = store.read_json(_prefs_path(S), {})
    except store.DamagedFile:                                         # shown with defaults; the raw file is kept as .damaged and the next SAVE of a setting is refused with a message
        d = {}
    return {k: (d[k] if k in d and d[k] in PREF_ALLOWED[k] else v) for k, v in PREF_DEFAULTS.items()}


def _prefs_raw(S):
    return store.read_json(_prefs_path(S), {})


def prefs_set(S, key, value):
    if key not in PREF_ALLOWED or value not in PREF_ALLOWED[key]:
        raise ValueError(f"unknown setting {key!r}")
    raw = _prefs_raw(S)                                           # keeps keys this function does not own (the reserved `storage` block)
    d = prefs_get(S); d[key] = value
    os.makedirs(S.shared, exist_ok=True)
    store.atomic_write_json(_prefs_path(S), {**{k: v for k, v in raw.items() if k not in PREF_DEFAULTS}, **d})
    return d


def act(S, root, a):
    op = (a or {}).get("op")
    try:
        if isinstance(op, str) and op.startswith("insp_"):
            return inspector_api.act(S, root, a)
        if isinstance(op, str) and op.startswith("sto_"):
            return storage_api.act(S, root, a)
        if isinstance(op, str) and op.startswith("sty_"):
            from . import styles_api
            return styles_api.act(S, root, a)
        if isinstance(op, str) and op.startswith(("lib_", "set_", "backup_")):
            from . import library_api
            return library_api.act(S, root, a)
        if op == "poll":
            return {"ok": True, "state": poll(S, root)}
        if op == "state":
            return {"ok": True, "state": {**state(S, root), **poll(S, root)}}
        if op == "projects":
            return {"ok": True, "projects": projects(S, root)}
        if op == "new":
            S.close_video()                              # ALWAYS blank: nothing of the previous video is kept (the old 'New video opened Demo 2' bug)
            return {"ok": True, "state": {**state(S, root), **poll(S, root)}}
        if op == "format":
            if not S.dir:
                return {"ok": False, "error": "no video is open"}
            fmt = a.get("aspect")
            if fmt not in ("16:9", "9:16"):
                return {"ok": False, "error": "unknown format"}
            rs = S.get("render")
            S.set_section("render", rs.model_copy(update={"aspect": fmt}))
            return {"ok": True}
        if op == "diag_dump":                                          # read-only (see diag.py): what support needs; no contact, no password
            return {"ok": True, "diag": diag.dump(S, root, bool(a.get("pip")))}
        if op == "model_status":
            return {"ok": True, "load": modelload.status(S)}
        if op == "voices":
            return {"ok": True, "n": len(voices.list_voices(S.shared))}
        if op == "open":
            return {**home_api.open_project(S, root, a.get("id")), "state": {**state(S, root), **poll(S, root)}}
        if op == "info":
            if not S.dir:
                return {"ok": True, "rows": [], "note": "Open or create a video to see its session info."}
            rows, raw = _rows(S)
            return {"ok": True, "rows": rows, "raw": raw}
        if op == "prefs_get":
            return {"ok": True, "prefs": prefs_get(S)}
        if op == "prefs_set":
            return {"ok": True, "prefs": prefs_set(S, a.get("key"), a.get("value"))}
        if op == "paste":
            return {"ok": True, "lines": S.apply_paste(a.get("text") or "")}
        if op == "ai":
            sec = a.get("section")
            return {"ok": True, "text": S.docs(None if sec in (None, "", "all") else sec)}
        return {"ok": False, "error": f"unknown action {op!r}"}
    except Exception as e:                       # messages from the session/spec are written for people; shown in the dialog or a toast
        return {"ok": False, "error": str(e) if isinstance(e, ValueError) else f"{type(e).__name__}: {e}"}
