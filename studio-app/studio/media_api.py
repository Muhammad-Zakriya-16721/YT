"""Server functions of the beat-card screen (the FINAL LOOK Visuals screen). The page (static/media_cards.js) is plain HTML + JS inside one gr.HTML; it calls these through
gr.HTML(server_functions=...): `get_state` (everything the page draws) and `act` (one dispatcher: every action returns only what changed). Everything returned is JSON.
No Gradio import here: tested with a real Session and no browser."""
import os
import tempfile
import threading

from . import media as M, media_ctl as MC, prompts as PR, ui_text as U, visuals_ctl as V

OPTIONS = {"fit": MC.FITS, "mode": MC.MODES, "origin": MC.ORIGINS, "ai_class": MC.AI_CLASSES, "claim": MC.CLAIMS}
CHIP = {MC.NEEDS: ("empty", "needs media", "○"), MC.READY: ("ok", "ready", "✓"), MC.WARN: ("warn", "check", "▲"), MC.BLOCKED: ("bad", "blocked", "✖")}
_deriving = set()                                                  # media ids whose poster / preview are being rebuilt in the background


def msg_json(m):
    return {"level": m.level, "text": m.text, "action": m.action, "details": m.details} if m is not None and m.text else None


def upload_root():
    """Where Gradio puts uploads (the only place a client-named path is accepted from)."""
    return os.path.realpath(os.environ.get("GRADIO_TEMP_DIR") or os.path.join(tempfile.gettempdir(), "gradio"))


def safe_upload(path):
    """The real path of an uploaded file, or None. The page sends the path Gradio's upload route returned; anything outside the upload folder is refused (no reading of other files)."""
    try:
        real = os.path.realpath(str(path))
    except (TypeError, ValueError, OSError):
        return None
    root = upload_root()
    return real if real.startswith(root + os.sep) and os.path.isfile(real) else None


def _exists(S, rel):
    return os.path.join(S.dir, rel) if rel and os.path.exists(os.path.join(S.dir, rel)) else None


def _derive_later(S, mid):
    """Poster / preview files are not synced to Drive: after a restore they are rebuilt in the background (never in the request), the page picks them up on its next poll."""
    if mid in _deriving:
        return
    _deriving.add(mid)

    def run():
        try:
            S.media().ensure_derived(mid)
        except Exception:
            pass
        finally:
            _deriving.discard(mid)
    threading.Thread(target=run, daemon=True).start()


def card_json(S, c):
    chip = CHIP[c["state"]]
    out = {"beat": c["beat"], "paragraph": c["paragraph"], "start_s": c["start_s"], "est_s": c["est_s"], "text": c["text"], "state": c["state"], "chip": {"cls": "stale" if c["stale"] else chip[0], "word": "text changed" if c["stale"] else chip[1], "icon": "↻" if c["stale"] else chip[2]},
           "detail": c["detail"], "kind": c["kind"], "stale": c["stale"], "claim": c["claim"], "fit": c["fit"], "in_s": c["in_s"], "mode": c["mode"], "prompt": c["prompt"],
           "media": None, "poster": None, "preview": None, "frame": None, "card": c["card"], "diagram": __import__("json").dumps(c["diagram"], indent=1) if c["diagram"] else ""}
    m = c["media"]
    if m:
        out["media"] = {"id": m["id"], "kind": m["kind"], "orig_name": m["orig_name"], "w": m["probe"]["display_w"], "h": m["probe"]["display_h"], "duration": m["probe"].get("duration") if m["kind"] != "image" else None,
                        "hdr": bool(m["probe"].get("hdr")), "origin": m.get("origin") or "", "ai_class": m.get("ai_class") or "", "label": m.get("label") or "", "tool_note": m.get("tool_note") or "",
                        "licence_note": m.get("licence_note") or "", "no_label": m["id"] in set(S.review().get("no_label", []))}
        out["poster"], out["preview"] = _exists(S, m.get("poster")), _exists(S, m.get("preview"))
        if out["poster"] is None or (m["kind"] != "image" and out["preview"] is None):
            _derive_later(S, m["id"])
    elif c["card"] or c["diagram"]:
        try:
            out["frame"] = MC.drawn_frame(S, c)
        except Exception as e:                                       # a diagram that cannot be drawn: the card still shows, with the reason
            out["detail"] = (out["detail"] + "; " if out["detail"] else "") + f"preview not available ({e})"
    return out


def _sig(S):
    parts = [S.dir]
    for n in ("sections.json", "media.json", "media_prefs.json", "review.json"):
        p = os.path.join(S.dir, n)
        parts.append(f"{os.path.getmtime(p):.3f}" if os.path.exists(p) else "-")
    mdir = os.path.join(S.dir, "media")
    parts.append(str(len(os.listdir(mdir))) if os.path.isdir(mdir) else "0")
    return "|".join(parts)


def counts(cs):
    return {"total": len(cs), "media": sum(1 for c in cs if c["kind"] == "media"), "some": sum(1 for c in cs if c["state"] != MC.NEEDS), "blocked": sum(1 for c in cs if c["state"] == MC.BLOCKED)}


def get_state(S, _=None):
    """Everything the page draws. {"open": False} when no video is open."""
    if not S.dir:
        return {"open": False}
    cs, err = MC.cards(S)
    if err:
        return {"open": True, "error": msg_json(err), "cards": [], "sig": _sig(S)}
    pr = S.media_prefs()
    return {"open": True, "sig": _sig(S), "title": S.project["title"], "cards": [card_json(S, c) for c in cs], "counts": counts(cs), "prefs": pr, "tools": PR.TOOLS, "options": OPTIONS,
            "aspect": S.get("render").aspect, "limits": {"mb": M.MAX_BYTES // 1024 // 1024}}


def _changed(S, beat, msg):
    cs, err = MC.cards(S)
    row = next((c for c in cs if c["beat"] == beat), None)
    return {"beat": card_json(S, row) if row else None, "counts": counts(cs), "msg": msg_json(msg), "sig": _sig(S)}


def act(S, a):
    """One dispatcher: op in prefs | drop | adjust | meta | remove | confirm | card | diagram | compile | prompts | ai_instructions | poll. Returns the changed card (or the whole state for prefs)."""
    try:
        op = a.get("op")
        if not S.dir:
            return {"msg": msg_json(U.no_video())}
        if op == "poll":
            return {"sig": _sig(S)}
        beat = int(a.get("beat") or 0)
        if op == "prefs":
            err = MC.save_prefs(S, a.get("tool"), a.get("look", ""))
            st = get_state(S)
            st["msg"] = msg_json(err)
            return st
        if op == "drop":
            real = safe_upload(a.get("path"))
            if real is None:
                return {**_changed(S, beat, U.Msg("error", "That upload was not found: drop the file again."))}
            return _changed(S, beat, MC.drop_file(S, beat, real, name=a.get("name")))
        if op == "adjust":
            return _changed(S, beat, MC.adjust(S, beat, a.get("fit"), a.get("in_s"), a.get("mode"), a.get("claim")))
        if op == "meta":
            mid = next((c["media"]["id"] for c in MC.cards(S)[0] if c["beat"] == beat and c["media"]), None)
            if not mid:
                return _changed(S, beat, U.Msg("error", "This beat has no media yet."))
            msg = MC.set_meta(S, mid, a.get("origin"), a.get("ai_class"), a.get("label", ""), a.get("tool_note", ""), a.get("licence_note", ""), a.get("no_label"))
            return _changed(S, beat, msg)
        if op == "remove":
            return _changed(S, beat, MC.remove(S, beat))
        if op == "confirm":
            return _changed(S, beat, MC.confirm(S, beat))
        if op == "card":
            return _changed(S, beat, MC.use_card(S, beat, a.get("title"), a.get("text")))
        if op == "diagram":
            return _changed(S, beat, MC.use_diagram(S, beat, a.get("text", "")))
        if op == "compile":
            m, rows, credits = V.compile_run(S, bool(a.get("gaps")))
            return {"msg": msg_json(m), "problems": rows, "credits": credits, "headers": V.PROBLEM_HEADERS}
        if op == "prompts":
            text, err = MC.all_prompts(S)
            return {"text": text, "msg": msg_json(err)}
        if op == "ai_instructions":
            return {"text": S.docs("visual_plan")}
        return {"msg": msg_json(U.Msg("error", f"unknown action '{op}'"))}
    except Exception as e:                                          # shown as a banner, never swallowed
        return {"msg": msg_json(U.from_exception(e))}
