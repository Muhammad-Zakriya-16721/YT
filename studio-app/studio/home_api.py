"""Home screen data (no Gradio): the project list with stage progress, and opening a project. Pure functions over the project folder and the Session."""
import os, time
from . import steps as steps_mod, store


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
                out.append({"id": f"{ch}/{v}", "title": v, "channel": ch, "paras": 0, "mtime": os.path.getmtime(pj), "broken": True})
                continue
            mt = max([os.path.getmtime(pj)] + [os.path.getmtime(os.path.join(cdir, v, f)) for f in ("sections.json",) if os.path.exists(os.path.join(cdir, v, f))])
            out.append({"id": f"{ch}/{v}", "title": p.get("title") or v, "channel": ch, "number": p.get("number"), "paras": len(p.get("paragraphs") or []), "mtime": mt})
    out.sort(key=lambda x: -x["mtime"])
    return out


def _when(t):
    d = time.localtime(t); n = time.localtime()
    if (d.tm_year, d.tm_yday) == (n.tm_year, n.tm_yday):
        return time.strftime("Today %H:%M", d)
    if time.time() - t < 172800 and d.tm_yday == n.tm_yday - 1:
        return "Yesterday"
    return time.strftime("%d %b", d)


def built():
    """The steps that count for 'Done': every step steps.py has built (read on every call, so building Look, Review or Package changes it with no edit here)."""
    return tuple(k for k in steps_mod.STEPS if k not in steps_mod.NOT_BUILT and k not in steps_mod.NEVER_DONE)


def finished(d):
    """A video is 'Done' when every BUILT step is done."""
    b = built()
    return all(s["done"] for s in d["steps"] if s["key"] in b)


def status_line(d):
    """The exact blocker of the video's current step, from the footer of the SAME derived state the frame shows."""
    s = next(x for x in d["steps"] if x["key"] == d["current"])
    f = s["footer"]
    return f"{s['label']}: " + (f["missing"][0]["text"] if f["missing"] else f["text"])


_CACHE = {}
_WATCH = ("project.json", "sections.json", "script_ui.json") + steps_mod.RENDER_FILES


def _sig(d):
    """What a closed video's derived state depends on: its main files, the render files and the folders that hold audio. Same signature = same facts."""
    out = []
    for n in _WATCH + ("", "audio"):
        try:
            st = os.stat(os.path.join(d, n))
            out.append((n, st.st_mtime_ns, st.st_size))
        except OSError:
            out.append((n, 0, 0))
    return tuple(out)


def _derived_closed(d_):
    key = _sig(d_)
    hit = _CACHE.get(d_)
    if hit and hit[0] == key:
        return hit[1], hit[2]
    f = steps_mod.facts_disk(d_)
    d = steps_mod.derive(f)
    _CACHE[d_] = (key, d, f.get("approx", False))
    return d, f.get("approx", False)


def row(S, root, p, cur):
    d_ = os.path.join(root, "channels", p["id"])
    is_open = p["id"] == cur
    if is_open:
        f = steps_mod.facts_open(S)
        d, approx = steps_mod.derive(f), f.get("approx", False)
    else:
        d, approx = _derived_closed(d_)                       # a video that is not open is read from its files, cached until a file changes (100 videos = 240 ms uncached)
    st = [{"key": s["key"], "label": s["label"], "state": s["state"], "unlocked": s["unlocked"], "count": s["count"], "reason": s["reason"],
           "line": (s["footer"]["missing"][0]["text"] if s["footer"]["missing"] else s["footer"]["text"])} for s in d["steps"]]
    return {"id": p["id"], "title": p["title"], "channel": p["channel"], "paras": p["paras"], "edited": _when(p["mtime"]), "mtime": p["mtime"], "current": is_open,
            "storage": "local", "steps": st, "done_n": d["done_n"], "total": d["total"], "step": d["current"], "step_label": steps_mod.LABELS[d["current"]],
            "status": status_line(d), "issues": d["issues"], "finished": finished(d), "attn": any(s["state"] == "attn" for s in d["steps"]), "approx": approx}


def state(S, root):
    cur = f"{S.project['channel']}/{S.project['folder']}" if S.dir and S.project else None
    rows = []
    for p in list_projects(root):
        if p.get("broken"):
            rows.append({"id": p["id"], "title": p["title"], "channel": p["channel"], "paras": 0, "edited": _when(p["mtime"]), "mtime": p["mtime"], "current": False, "storage": "local", "broken": True,
                         "steps": [], "done_n": 0, "total": len(steps_mod.STEPS), "step": "script", "step_label": "Script", "status": "This project file cannot be read", "issues": 1, "finished": False, "attn": True, "approx": False})
            continue
        rows.append(row(S, root, p, cur))
    return {"open": bool(S.dir), "current": cur, "title": (S.project or {}).get("title") if S.dir else None, "projects": rows, "labels": steps_mod.LABELS, "total": len(steps_mod.STEPS)}


def open_project(S, root, pid):
    """pid is 'channel/folder' from list_projects only; anything else is refused."""
    if pid not in {p["id"] for p in list_projects(root)}:
        return {"ok": False, "error": "unknown project"}
    ch, v = pid.split("/", 1)
    p = store.load_project(os.path.join(root, "channels", ch, v, "project.json"))
    S.open_video(p["channel"], p["number"], p["title"])
    return {"ok": True}


def video_info(S):
    """Facts for the 'This video' panel of Video home (the open video only; read only)."""
    if not S.dir:
        return {"open": False}
    r = S.get("render")
    made = [n for n in steps_mod.RENDER_FILES if os.path.exists(os.path.join(S.dir, n))]
    return {"open": True, "title": S.project.get("title"), "voice": S.project.get("voice_id") or "", "aspect": r.aspect, "resolution": r.resolution,
            "subtitles": "subtitle_style" in S.sections, "rendered": made, "paras": len(S.project.get("paragraphs") or [])}
