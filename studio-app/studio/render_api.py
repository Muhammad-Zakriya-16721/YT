"""Server side of the Render step page (v3-16): one function, act(S, root, a), like the Review and Subtitles steps. It wraps Session.render / cancel_render / check_ready (the pipeline is NOT forked).
ops: state (cheap; `sig` answer when nothing changed), start {kind: draft|final, aspect}, cancel, format {aspect}. Outputs are read from disk (steps.RENDER_FILES): a render survives a restart
because the file does, the in-memory render_state does not (the page says so honestly)."""
import os
import time

from . import steps

KINDS = ("draft", "final")
NAMES = {"draft.mp4": ("draft", "16:9"), "final.mp4": ("final", "16:9"), "draft_vertical.mp4": ("draft", "9:16"), "final_vertical.mp4": ("final", "9:16")}


class RenderError(ValueError):
    pass


def _need(S):
    if not S.dir:
        raise RenderError("Open or create a video first.")


def _fmt_size(n):
    return f"{n / 1e6:.1f} MB" if n >= 1e6 else f"{max(1, round(n / 1e3))} kB"


_PROBE = {}


def _length(p, mtime):
    k = (p, mtime)
    if k not in _PROBE:
        from . import render as render_mod
        try:
            _PROBE[k] = round(render_mod.probe_duration(p), 1)
        except Exception:
            _PROBE[k] = None
    return _PROBE[k]


def outputs(S):
    """Rendered files on disk, newest first: name, kind, aspect, size, when, length (ffprobe; None if it cannot be read), path."""
    out = []
    for n in steps.RENDER_FILES:
        p = os.path.join(S.dir, n)
        try:
            st = os.stat(p)
        except OSError:
            continue
        kind, asp = NAMES[n]
        dur = _length(p, int(st.st_mtime))
        out.append({"name": n, "kind": kind, "aspect": asp, "bytes": st.st_size, "size": _fmt_size(st.st_size), "mtime": int(st.st_mtime), "at": time.strftime("%H:%M", time.localtime(st.st_mtime)),
                    "length": dur, "path": p})
    out.sort(key=lambda o: -o["mtime"])
    return out


def _snap(S):
    r = dict(S.render_state or {})
    run = r.get("state") == "running" and r.get("t0")
    return {"state": r.get("state", "idle"), "progress": round(float(r.get("progress") or 0), 3), "error": r.get("error"), "kind": r.get("kind"), "seconds": r.get("seconds"),
            "elapsed": round(time.time() - r["t0"], 1) if run else None,
            "out": os.path.basename(r["out"]) if r.get("state") == "done" and r.get("out") else None}


def readiness(S, kind):
    """[(level, text)] that stop or weaken a render. Session.check_ready reads the COMPILED scene plan, but the v3 Scenes step only writes the visual plan (beat cards): the scene plan is built from
    it when a render starts (start). So until then 'no scene plan yet' is not a blocker; what the compile would refuse (a beat without a visual) is, in plain words."""
    out = [(lv, t) for lv, t in S.check_ready(kind) if "no scene plan yet" not in t]
    if "visual_plan" not in S.sections:
        out.append(("block", "No beat has a picture, clip or card yet. Give every beat a visual in Scenes."))
    else:
        out += [(p.level, p.text) for p in S.plan_problems(allow_gaps=(kind == "draft"))]
    seen, uniq = set(), []
    for lv, t in out:
        if t not in seen:
            seen.add(t)
            uniq.append((lv, t))
    return uniq


def state(S, root, a=None):
    if not S.dir:
        return {"ok": True, "open": False}
    rs = S.get("render")
    snap = _snap(S)
    outs = outputs(S)
    checks = {k: [{"level": "block" if lv == "block" else "warn", "text": t} for lv, t in readiness(S, k)] for k in KINDS}
    stp = {s["key"]: s for s in steps.derive(steps.facts_open(S))["steps"]}["render"]
    sig = repr((snap["state"], snap["progress"], snap["kind"], snap["error"], rs.aspect, rs.film_look, rs.transition, rs.soundtrack.model_dump_json(), [(o["name"], o["mtime"], o["bytes"]) for o in outs], [(k, [c["text"] for c in v]) for k, v in checks.items()], stp["state"], stp["unlocked"]))
    if a and a.get("sig") == sig:
        return {"ok": True, "same": True, "sig": sig}
    return {"ok": True, "open": True, "title": S.project["title"], "aspect": rs.aspect, "render": snap, "outputs": outs, "checks": checks, "sig": sig,
            "draft_note": "Draft: 480p, fast, for checking. Free to repeat.", "final_note": f"Final: {rs.resolution}, {rs.fps} fps, quality {rs.crf}. Slower; change these in the Inspector, Render section.",
            "step": {"state": stp["state"], "unlocked": stp["unlocked"], "reason": stp["reason"], "done": stp["done"]}, "burn": bool(rs.burn_captions), "lufs": rs.loudness_lufs,
            "sound": sound_state(rs.soundtrack), "film_look": rs.film_look, "transition": rs.transition}


def set_format(S, root, a):
    _need(S)
    asp = a.get("aspect")
    if asp not in ("16:9", "9:16"):
        raise RenderError("Format must be 16:9 or 9:16.")
    if (S.render_state or {}).get("state") == "running":
        raise RenderError("A render is running. Wait for it or cancel it first.")
    S.set_section("render", S.get("render").model_copy(update={"aspect": asp}))
    return {"ok": True, "aspect": asp}


def start(S, root, a):
    _need(S)
    kind = a.get("kind")
    if kind not in KINDS:
        raise RenderError("Choose Draft or Final.")
    if a.get("aspect") and a["aspect"] != S.get("render").aspect:
        set_format(S, root, {"aspect": a["aspect"]})
    try:
        res = S.compile_visuals(allow_gaps=(kind == "draft"))          # the scene plan is built from the beat cards right before the render (a final refuses a beat without a visual)
        if not res["written"]:
            raise ValueError("cannot render: " + "; ".join(p.text for p in res["problems"] if p.level == "block") or "the scenes could not be prepared")
        S.render(kind)
    except ValueError as e:                                    # a blocker or a render already running: said plainly, nothing started
        raise RenderError(str(e).replace("cannot render: ", "Cannot render yet: "))
    return {"ok": True, "render": _snap(S)}


def cancel(S, root, a):
    _need(S)
    if (S.render_state or {}).get("state") != "running":
        return {"ok": True, "render": _snap(S)}
    S.cancel_render()
    return {"ok": True, "render": _snap(S)}


SOUND_KEYS = ("music", "mood", "seed", "music_db", "duck", "sfx_cuts", "sfx_cards", "sfx_db")


def sound_state(st):
    """What the Sound section of the page shows. A music file is chosen in the Inspector (it needs a licence); here it can only be kept or switched off."""
    return {**{k: getattr(st, k) for k in SOUND_KEYS}, "file": st.music_file if st.music_file and st.music_licence else "", "licence": st.music_licence}


def set_sound(S, root, a):
    _need(S)
    if (S.render_state or {}).get("state") == "running":
        raise RenderError("A render is running. Wait for it or cancel it first.")
    rs = S.get("render")
    cur = rs.soundtrack.model_dump()
    upd = {k: a[k] for k in SOUND_KEYS if k in a}
    if upd.get("music") == "file" and not (cur["music_file"] and cur["music_licence"]):
        raise RenderError("Choose your music file and its licence in the Inspector, Render section, Soundtrack. The licence must allow YouTube use.")
    from . import spec
    try:
        new = spec.validate("render", {**rs.model_dump(), "soundtrack": {**cur, **upd}})
    except ValueError as e:
        raise RenderError(f"Sound not saved: {e}")
    S.set_section("render", new)
    return {"ok": True, "sound": sound_state(new.soundtrack)}


def set_film_look(S, root, a):
    """Film look and scene change (both optional keys); validated like the Inspector."""
    _need(S)
    upd = {k: a[k] for k in ("film_look", "transition") if k in a}
    if not upd:
        raise RenderError("Nothing to change.")
    if (S.render_state or {}).get("state") == "running":
        raise RenderError("A render is running. Wait for it or cancel it first.")
    from . import spec
    try:
        new = spec.validate("render", {**S.get("render").model_dump(), **upd})
    except ValueError as e:
        raise RenderError(f"Not saved: {e}")
    S.set_section("render", new)
    return {"ok": True, "film_look": new.film_look, "transition": new.transition}


def sound_preview(S, root, a):
    """20 seconds of the narration with the current music settings, so the level and ducking can be judged by ear before a render."""
    _need(S)
    from . import soundtrack
    rs = S.get("render")
    if rs.soundtrack.music == "none":
        raise RenderError("Music is off. Choose a music bed first.")
    out = os.path.join(S.dir, "visual", "sound_preview.wav")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    nar = os.path.join(S.dir, "episode.wav")
    try:
        soundtrack.preview(rs.soundtrack, nar, out, S.dir, seconds=20.0, lufs=rs.loudness_lufs)
    except ValueError as e:
        raise RenderError(str(e)[:1].upper() + str(e)[1:])
    return {"ok": True, "path": out, "mtime": int(os.stat(out).st_mtime * 1000), "voice": os.path.isfile(nar)}


OPS = {"start": start, "cancel": cancel, "format": set_format, "sound": set_sound, "sound_preview": sound_preview, "film_look": set_film_look}


def act(S, root, a):
    a = a if isinstance(a, dict) else {}
    op = a.get("op") or "state"
    try:
        if op == "state":
            return state(S, root, a)
        if op not in OPS:
            return {"ok": False, "error": f"Unknown action {op!r}."}
        return OPS[op](S, root, a)
    except RenderError as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:                                     # shown to the user, never swallowed silently
        return {"ok": False, "error": f"Render: {e}"}
