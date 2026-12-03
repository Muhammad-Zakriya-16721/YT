"""App header backend (no Gradio): project list/open, session info, paste any section, AI instructions, saved time. One act() with a single JSON argument."""
import json, os, time
from . import home_api, spec, store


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


def _rows(S):
    i = S.info()
    r = i.get("render") or {}
    rows = [("Video", i["video"]), ("Voice", i["voice"] or "none"), ("Paragraphs", f"{i['paragraphs']} ({i['audio_done']} with audio)"), ("Voice engine", i["engine"]),
            ("Drive copy", f"{i['drive_sync']}" + (f", {i['drive_pending']} waiting" if i["drive_pending"] else "")), ("Render", f"{r.get('state', 'idle')}" + (f" {int(100 * (r.get('progress') or 0))}%" if r.get("state") == "running" else "")),
            ("Audio made, total", f"{i['generation_seconds_total']} s of generation")]
    if i.get("sections_dropped_on_open"):
        rows.append(("Sections dropped on open", ", ".join(i["sections_dropped_on_open"])))
    return rows, i


PREF_DEFAULTS = {"motion": "system", "text_size": "M", "density": "comfortable", "quiet": False, "listen_speed": 1, "chime": False}
PREF_ALLOWED = {"motion": ("system", "reduce", "full"), "text_size": ("S", "M", "L"), "density": ("comfortable", "compact"), "quiet": (True, False), "listen_speed": (0.75, 1, 1.25, 1.5, 2), "chime": (True, False)}


def _prefs_path(S):
    return os.path.join(S.shared, "ui_prefs.json")


def prefs_get(S):
    try:
        with open(_prefs_path(S), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    return {k: (d[k] if k in d and d[k] in PREF_ALLOWED[k] else v) for k, v in PREF_DEFAULTS.items()}


def prefs_set(S, key, value):
    if key not in PREF_ALLOWED or value not in PREF_ALLOWED[key]:
        raise ValueError(f"unknown setting {key!r}")
    d = prefs_get(S); d[key] = value
    os.makedirs(S.shared, exist_ok=True)
    store.atomic_write_json(_prefs_path(S), d)
    return d


def act(S, root, a):
    op = (a or {}).get("op")
    try:
        if op in ("state", "poll"):
            return {"ok": True, "state": state(S, root)}
        if op == "open":
            return {**home_api.open_project(S, root, a.get("id")), "state": state(S, root)}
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
