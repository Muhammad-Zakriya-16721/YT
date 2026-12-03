"""App header backend (no Gradio): project list/open, session info, paste any section, AI instructions, saved time. One act() with a single JSON argument."""
import os, time
from . import home_api, spec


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
    return {"open": bool(S.dir), "current": cur, "title": (S.project or {}).get("title") if S.dir else None, "projects": projs, "saved": _saved(S), "sections": list(spec.SECTIONS)}


def _rows(S):
    i = S.info()
    r = i.get("render") or {}
    rows = [("Video", i["video"]), ("Voice", i["voice"] or "none"), ("Paragraphs", f"{i['paragraphs']} ({i['audio_done']} with audio)"), ("Voice engine", i["engine"]),
            ("Drive copy", f"{i['drive_sync']}" + (f", {i['drive_pending']} waiting" if i["drive_pending"] else "")), ("Render", f"{r.get('state', 'idle')}" + (f" {int(100 * (r.get('progress') or 0))}%" if r.get("state") == "running" else "")),
            ("Audio made, total", f"{i['generation_seconds_total']} s of generation")]
    if i.get("sections_dropped_on_open"):
        rows.append(("Sections dropped on open", ", ".join(i["sections_dropped_on_open"])))
    return rows, i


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
        if op == "paste":
            return {"ok": True, "lines": S.apply_paste(a.get("text") or "")}
        if op == "ai":
            sec = a.get("section")
            return {"ok": True, "text": S.docs(None if sec in (None, "", "all") else sec)}
        return {"ok": False, "error": f"unknown action {op!r}"}
    except Exception as e:                       # messages from the session/spec are written for people; shown in the dialog or a toast
        return {"ok": False, "error": str(e) if isinstance(e, ValueError) else f"{type(e).__name__}: {e}"}
