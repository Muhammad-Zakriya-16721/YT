"""Home screen data (no Gradio): the project list with stage progress, and opening a project. Pure functions over the project folder and the Session."""
import os, time
from . import modelload, steps as steps_mod, storage as storage_mod, store


def list_projects(root):
    """Every video folder under channels/<channel>/<folder>. Never raises for one bad folder: a project.json that cannot be read (half-written, not JSON, JSON that is not an object) is listed as 'broken',
    a folder with no project.json at all as 'missing' (user ruling 2026-12-04: show a 'No project file' row). Nothing is read from or written to such folders beyond the file itself."""
    out = []
    base = os.path.join(root, "channels")
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        cdir = os.path.join(base, ch)
        for v in sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []:
            vdir = os.path.join(cdir, v)
            if not os.path.isdir(vdir):
                continue
            pj = os.path.join(vdir, "project.json")
            st_ = storage_mod.state_of(vdir)
            if st_ in ("drive", "restoring", "damaged") and not os.path.exists(pj):
                m = storage_mod.read_manifest(vdir) or {}
                fatal = storage_mod.fatal_text(vdir) if st_ == "restoring" else None
                if m.get("damaged") or fatal:
                    st_ = "damaged"
                out.append({"id": f"{ch}/{v}", "title": m.get("title") or v, "channel": ch, "number": m.get("number"), "paras": m.get("paras") or 0, "mtime": storage_mod.written_ts(m, os.path.getmtime(vdir)),
                            "storage": {"restoring": "restoring", "damaged": "damaged"}.get(st_, "drive"), "manifest": m, "fatal": fatal})
                continue
            if not os.path.exists(pj):
                out.append({"id": f"{ch}/{v}", "title": v, "channel": ch, "paras": 0, "mtime": os.path.getmtime(vdir), "missing": True})
                continue
            try:
                p = store.load_project(pj)
                if not isinstance(p, dict) or not isinstance(p.get("paragraphs", []), list):
                    raise ValueError("project.json is not a project object")
            except (OSError, ValueError, UnicodeDecodeError):
                out.append({"id": f"{ch}/{v}", "title": v, "channel": ch, "paras": 0, "mtime": os.path.getmtime(pj), "broken": True})
                continue
            mt = max([os.path.getmtime(pj)] + [os.path.getmtime(os.path.join(vdir, f)) for f in ("sections.json",) if os.path.exists(os.path.join(vdir, f))])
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
    return all(s["done"] for s in d["steps"] if s["key"] in b and not s.get("optional"))          # an older video's Look is optional


def status_line(d):
    """The exact blocker of the video's current step, from the footer of the SAME derived state the frame shows."""
    s = next(x for x in d["steps"] if x["key"] == d["current"])
    f = s["footer"]
    return f"{s['label']}: " + (f["missing"][0]["text"] if f["missing"] else f["text"])


_CACHE = {}


def _sig(d):
    """What a closed video's derived state depends on: stat (name, mtime, size) of every file in the folder and its sub-folders. Same signature = same state."""
    out = []
    stack = [d]
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        else:
                            st = e.stat(follow_symlinks=False)
                            out.append((os.path.relpath(e.path, d), st.st_mtime_ns, st.st_size))
                    except OSError:
                        out.append((e.path, 0, 0))
        except OSError:
            pass
    return tuple(sorted(out))


def facts_closed(root, d_):
    """EXACT facts for a video that is not open: the same steps.facts_open on a throw-away read-only Session (an inert engine: it only scans files, it never generates and writes nothing),
    so the row on Home is the state the frame will show after opening it. Falls back to the file-only estimate (flagged approx) if anything fails."""
    try:
        from .jobs import Engine
        from .session import Session
        proj = store.load_project(os.path.join(d_, "project.json"))
        T = Session(root, lambda pr, dd: Engine(pr, dd, None, None, None))
        T._attach(d_, proj)
        return steps_mod.facts_open(T)
    except Exception:
        return steps_mod.facts_disk(d_)


def _derived_closed(root, d_):
    key = _sig(d_)
    hit = _CACHE.get(d_)
    if hit and hit[0] == key:
        return hit[1], hit[2]
    f = facts_closed(root, d_)
    d = steps_mod.derive(f)
    _CACHE[d_] = (key, d, f.get("approx", False))
    return d, f.get("approx", False)


def summary_of(d):
    """The part of a derived state a manifest keeps, so an archived video's row shows the SAME counts and strip it had when it was archived (one count rule: it is steps.derive's own output)."""
    return {"steps": [{k: s[k] for k in ("key", "label", "state", "unlocked", "count", "reason")} | {"line": (s["footer"]["missing"][0]["text"] if s["footer"]["missing"] else s["footer"]["text"])} for s in d["steps"]],
            "done_n": d["done_n"], "total": d["total"], "step": d["current"], "step_label": steps_mod.LABELS[d["current"]], "status": status_line(d), "issues": d["issues"],
            "finished": finished(d), "attn": any(s["state"] == "attn" for s in d["steps"])}


def _storage_of(S, vid, local):
    """Chip data for a local video: copying n files / on Drive."""
    if S.drive_root is None:
        return {"storage": "local", "pending": None}
    n = S.hub.status()["per_video"].get(vid, 0) if S.hub else 0
    return {"storage": "local", "pending": n}


def archived_row(p):
    m = p.get("manifest") or {}
    sm = m.get("summary") or {}
    steps = sm.get("steps") or []
    dmg = p["storage"] == "damaged"
    return {"id": p["id"], "title": p["title"], "channel": p["channel"], "paras": p["paras"], "edited": _when(p["mtime"]), "mtime": p["mtime"], "current": False,
            "storage": p["storage"], "pending": 0, "bytes": m.get("bytes") or 0, "steps": steps, "done_n": sm.get("done_n", 0), "total": sm.get("total", len(steps_mod.STEPS)), "step": sm.get("step", "script"),
            "step_label": sm.get("step_label", "Script"), "fatal": bool(p.get("fatal")), "status": ((p.get("fatal") or "Drive copy damaged") if p.get("fatal") else "Manifest damaged: the list of this video's files cannot be read. Open it to try a checked restore from Drive" if dmg else "Restoring from Drive…" if p["storage"] == "restoring" else "On Drive only: opening it copies it back") + ("" if steps or dmg else " (no step summary stored)"),
            "issues": sm.get("issues", 0), "finished": bool(sm.get("finished")), "attn": bool(sm.get("attn")), "approx": False, "no_summary": not steps}


def row(S, root, p, cur):
    if p.get("storage") in ("drive", "restoring", "damaged"):
        return archived_row(p)
    d_ = os.path.join(root, "channels", p["id"])
    is_open = p["id"] == cur
    if is_open:
        f = steps_mod.facts_open(S)
        d, approx = steps_mod.derive(f), f.get("approx", False)
    else:
        d, approx = _derived_closed(root, d_)                       # a video that is not open: exact (same function as the open one), cached until a file in its folder changes
    st = [{"key": s["key"], "label": s["label"], "state": s["state"], "unlocked": s["unlocked"], "count": s["count"], "reason": s["reason"],
           "line": (s["footer"]["missing"][0]["text"] if s["footer"]["missing"] else s["footer"]["text"])} for s in d["steps"]]
    return {"id": p["id"], "title": p["title"], "channel": p["channel"], "paras": p["paras"], "edited": _when(p["mtime"]), "mtime": p["mtime"], "current": is_open,
            **_storage_of(S, p["id"], True), "steps": st, "done_n": d["done_n"], "total": d["total"], "step": d["current"], "step_label": steps_mod.LABELS[d["current"]],
            "status": status_line(d), "issues": d["issues"], "finished": finished(d), "attn": any(s["state"] == "attn" for s in d["steps"]), "approx": approx}


def state(S, root):
    cur = f"{S.project['channel']}/{S.project['folder']}" if S.dir and S.project else None
    rows = []
    for p in list_projects(root):
        if p.get("broken") or p.get("missing"):
            msg = "This project file cannot be read" if p.get("broken") else "No project file in this folder"
            rows.append({"id": p["id"], "title": p["title"], "channel": p["channel"], "paras": 0, "edited": _when(p["mtime"]), "mtime": p["mtime"], "current": False, "storage": "local", "broken": True,
                         "missing": bool(p.get("missing")), "steps": [], "done_n": 0, "total": len(steps_mod.STEPS), "step": "script", "step_label": "Script", "status": msg, "issues": 1, "finished": False,
                         "attn": True, "approx": False})
            continue
        try:
            rows.append(row(S, root, p, cur))
        except Exception:                                                          # one bad folder never takes the whole Home list down
            rows.append({"id": p["id"], "title": p["title"], "channel": p["channel"], "paras": 0, "edited": _when(p["mtime"]), "mtime": p["mtime"], "current": False, "storage": "local", "broken": True,
                         "missing": False, "steps": [], "done_n": 0, "total": len(steps_mod.STEPS), "step": "script", "step_label": "Script", "status": "This video could not be read", "issues": 1, "finished": False,
                         "attn": True, "approx": False})
    dels = storage_mod.deleted_items(S.root, S.shared, S.drive_root) if S.shared else []
    return {"open": bool(S.dir), "current": cur, "title": (S.project or {}).get("title") if S.dir else None, "projects": rows, "labels": steps_mod.LABELS, "total": len(steps_mod.STEPS),
            "last_opened": storage_mod.get_last_opened(S.shared), "deleted": [{**d, "edited": _when(d["deleted_at"] or 0)} for d in dels]}


def open_project(S, root, pid):
    """pid is 'channel/folder' from list_projects only; anything else is refused. A project that cannot be read gets a human sentence (the raw JSON error is not shown)."""
    found = {p["id"]: p for p in list_projects(root)}
    if pid not in found:
        return {"ok": False, "error": "unknown project"}
    if found[pid].get("storage") in ("drive", "restoring", "damaged"):
        try:
            if not S.drive_root:
                return {"ok": False, "error": "This video is on Drive only, and no Drive folder is connected to this run, so it cannot be restored."}
            from . import storage_api
            return {"ok": False, "restore": storage_api.restore_start(S, root, pid)}
        except ValueError as e:
            return {"ok": False, "error": str(e)}
    if found[pid].get("missing"):
        return {"ok": False, "error": "This folder has no project file (project.json). Nothing was changed. If it is still being copied from Drive, try again in a minute."}
    if found[pid].get("broken"):
        return {"ok": False, "error": "This project file cannot be read (it may be half-written or damaged). The folder was left exactly as it is; nothing was opened."}
    ld = modelload.ensure(S)                                                  # an unloaded voice model is loaded first, outside Session.lock; the page waits on `loading` and asks again
    if ld:
        return {"ok": False, "loading": ld}
    ch, v = pid.split("/", 1)
    try:
        p = store.load_project(os.path.join(root, "channels", ch, v, "project.json"))
        S.open_video(p["channel"], p["number"], p["title"])
        storage_mod.set_last_opened(S.shared, pid)
    except (ValueError, KeyError, TypeError, OSError) as e:
        if isinstance(e, ValueError) and ("running" in str(e) or "busy" in str(e)):
            return {"ok": False, "error": str(e)}
        return {"ok": False, "error": "This project file cannot be read (it may be half-written or damaged). The folder was left exactly as it is; nothing was opened."}
    return {"ok": True}


def _look_name(S):
    from . import looks as looks_mod
    ch = looks_mod.snapshot(S)
    return (ch or {}).get("name", "") if ch and ch.get("id") else ""


def video_info(S):
    """Facts for the 'This video' panel of Video home (the open video only; read only)."""
    if not S.dir:
        return {"open": False}
    r = S.get("render")
    made = [n for n in steps_mod.RENDER_FILES if os.path.exists(os.path.join(S.dir, n))]
    return {"open": True, "title": S.project.get("title"), "voice": S.project.get("voice_id") or "", "aspect": r.aspect, "resolution": r.resolution,
            "subtitles": "subtitle_style" in S.sections, "look": _look_name(S), "rendered": made, "paras": len(S.project.get("paragraphs") or [])}
