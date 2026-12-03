"""Home screen data (no Gradio): the project list with stage progress, and opening a project. Pure functions over the project folder and the Session."""
import os, json, time
from . import store

STAGES = ["Script", "Voice", "Visuals", "Render", "Package"]


def _stage_flags(d, project):
    paras = project.get("paragraphs") or []
    secs = {}
    try:
        with open(os.path.join(d, "sections.json"), encoding="utf-8") as f:
            secs = json.load(f)
    except (OSError, ValueError):
        pass
    voice = bool(paras) and all(q.get("audio_file") for q in paras)
    return [True, voice, "scene_plan" in secs, os.path.exists(os.path.join(d, "final.mp4")), "package" in secs]


def _next_step(flags):
    for ok, name in zip(flags, STAGES):
        if not ok:
            return name
    return None


def list_projects(root):
    out = []
    base = os.path.join(root, "channels")
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        cdir = os.path.join(base, ch)
        for v in sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []:
            pj = os.path.join(cdir, v, "project.json")
            if not os.path.exists(pj):
                continue
            try:
                p = store.load_project(pj)
            except (OSError, ValueError):
                out.append({"id": f"{ch}/{v}", "title": v, "channel": ch, "paras": 0, "flags": [False] * 5, "next": "Script", "mtime": os.path.getmtime(pj), "broken": True})
                continue
            flags = _stage_flags(os.path.join(cdir, v), p)
            mt = max([os.path.getmtime(pj)] + [os.path.getmtime(os.path.join(cdir, v, f)) for f in ("sections.json",) if os.path.exists(os.path.join(cdir, v, f))])
            out.append({"id": f"{ch}/{v}", "title": p.get("title") or v, "channel": ch, "number": p.get("number"), "paras": len(p.get("paragraphs") or []),
                        "flags": flags, "next": _next_step(flags), "mtime": mt})
    out.sort(key=lambda x: -x["mtime"])
    return out


def _when(t):
    d = time.localtime(t); n = time.localtime()
    if (d.tm_year, d.tm_yday) == (n.tm_year, n.tm_yday):
        return time.strftime("Today %H:%M", d)
    if time.time() - t < 172800 and d.tm_yday == n.tm_yday - 1:
        return "Yesterday"
    return time.strftime("%d %b", d)


def state(S, root):
    projs = list_projects(root)
    for p in projs:
        p["edited"] = _when(p["mtime"]); p.pop("mtime")
    cur = f"{S.project['channel']}/{S.project['folder']}" if S.dir and S.project else None
    return {"open": bool(S.dir), "current": cur, "title": (S.project or {}).get("title") if S.dir else None, "projects": projs, "stages": STAGES}


def open_project(S, root, pid):
    """pid is 'channel/folder' from list_projects only; anything else is refused."""
    if pid not in {p["id"] for p in list_projects(root)}:
        return {"ok": False, "error": "unknown project"}
    ch, v = pid.split("/", 1)
    p = store.load_project(os.path.join(root, "channels", ch, v, "project.json"))
    S.open_video(p["channel"], p["number"], p["title"])
    return {"ok": True}
