"""Server side of the Review step page (v3-15): one function, act(S, root, a), like the Subtitles step. Reads are cheap (review_core.view is cached by a file signature); every write goes through
review_core.txn (one lock, atomic file, queued for Drive) and checks the key of the beat the page was looking at, so a decision is never stored for something that changed under the user's eyes."""
import json
import os
import re

from . import review_core as RC, steps, store, subtitle_api as SA
from .review_core import CHECKS, GROUPS, REASONS, REASON_IDS, ReviewError, clean

def _n(n, w):
    return f"{n} {w}{'' if n == 1 else 's'}"


STATES = ("approved", "flagged", "changed", "todo")


def _need(S):
    if not S.dir:
        raise ReviewError("Open or create a video first.")


def _line(b):
    """The one line shown under a beat in the list: the open flag, else the first blocker, else the first note."""
    if b["flag"]:
        r = dict(REASONS).get(b["flag"]["reason"], "Flag")
        return ("Changed since flagged: " if b["flag_changed"] else "Flag: ") + r + (f" - {clean(b['flag']['note'], 60)}" if b["flag"].get("note") else "")
    if b["blockers"]:
        return b["blockers"][0]["title"]
    if b["notes"]:
        return b["notes"][0]["title"]
    return "Changed since you approved it" if b["state"] == "changed" else ""


def _fresh_flags(st):
    return [f for f in st["flags"] if f["state"] == "open"]


def panel(v):
    """The 'AI checks ran first' card: one row per group with a plain summary. A check set to off says so; a check that failed says so; the optional chat check says it was not run."""
    rep, cfg, st, cnt = v["rep"], v["cfg"], v["st"], v["cnt"]
    n = cnt["n"]
    chat, chat_stale = RC.chat_findings(st, v["rows"])
    allf = [(b["id"], x) for b in v["beats"] for x in b["blockers"] + b["notes"]]
    failed = {f["check"] for f in rep.get("failed", [])}
    fmap = {"licence": "licence", "label": "claim", "sync": "sync", "subtitle": "subtitle", "quality": "quality"}
    rows = []
    for g, label in GROUPS:
        codes = [c for c, m in CHECKS.items() if m[2] == g]
        on = [c for c in codes if RC.level(cfg, c) != "off"]
        fs = [(b, x) for b, x in allf if CHECKS[x["code"]][2] == g]
        bl = sum(1 for b, x in fs if x["sev"] == "blocker")
        nt = len(fs) - bl
        row = {"group": g, "label": label, "blockers": bl, "notes": nt, "beats": len({b for b, x in fs})}
        if g == "picture":
            if not on:
                row.update(state="off", summary="Switched off in the Review settings.")
            elif st.get("chat") and (st["chat"].get("notes") is not None):
                row.update(state="notes" if nt else "ok", summary=(f"{len(st['chat']['notes'])} notes pasted" if st["chat"]["notes"] else "Answer pasted: nothing wrong") + (f", {chat_stale} out of date" if chat_stale else ""))
            else:
                row.update(state="manual", summary="Optional: copy the packet into a chat AI and paste its answer.")
        elif not on:
            row.update(state="off", summary="Switched off in the Review settings.")
        elif (fmap.get(g) in failed) or (g == "label" and "claim" in failed) or (g == "licence" and "licence" in failed):
            row.update(state="failed", summary="This check could not run. Retry.")
        else:
            extra = ""
            sy = rep.get("sync") or {}
            if g == "sync" and sy.get("paras"):
                extra = f"{sy.get('checked', 0)} of {sy.get('paras', 0)} paragraphs compared. "
            row.update(state="blockers" if bl else "notes" if nt else "ok", summary=extra + (f"{bl} to fix" + (f", {_n(nt, 'note')}" if nt else "") if bl else f"{_n(nt, 'note')} on {_n(row['beats'], 'beat')}" if nt else "All clear"))
            if g == "sync" and sy.get("paras") and not sy.get("checked") and not bl and not nt:
                row.update(state="manual", summary="Nothing was compared: the clips have no speech-recognition result yet.")
        rows.append(row)
    return {"rows": rows, "ran_at": rep.get("ran_at"), "secs": rep.get("secs"), "n": n, "failed": rep.get("failed", []), "notes": cnt["notes"], "blockers": cnt["blocked_beats"]}


def row_json(b):
    return {"id": b["id"], "paragraph": b["paragraph"], "title": clean(b["text"], 90), "start": b["start"], "end": b["end"], "state": b["state"], "kind": b["kind"], "n_notes": len(b["notes"]), "n_blockers": len(b["blockers"]),
            "line": _line(b), "flag": (b["flag"] or {}).get("reason") or "", "key": b["key"]}


def state(S, root, a=None):
    _need(S)
    try:
        v = RC.view(S)
    except store.DamagedFile as e:
        return {"ok": True, "open": True, "damaged": str(e), "beats": [], "counts": {"n": 0}}
    st, cnt = v["st"], v["cnt"]
    sig = RC.quick_sig(S)
    if a and a.get("sig") and a["sig"] == sig + str(bool(a.get("full"))):
        return {"ok": True, "same": True, "sig": sig + str(bool(a.get("full")))}
    fd = steps.derive(steps.facts_open(S))
    stp = next(s for s in fd["steps"] if s["key"] == "review")
    ch = st.get("chat") or {}
    older = not RC.gate_on(st) and not st["skipped"]
    return {"ok": True, "open": True, "title": S.project["title"], "aspect": S.get("render").aspect, "gate": v["gate"], "skipped": bool(st["skipped"]), "older": older, "banner_done": bool(st.get("banner_done")),
            "beats": [row_json(b) for b in v["beats"]], "counts": cnt, "panel": panel(v), "reasons": REASONS, "last": st.get("last") or 0, "config": {k: v["cfg"][k] for k in RC.CONFIG_DEFAULT},
            "chat": {"at": ch.get("at"), "n": len(ch.get("notes") or []), "stale": v["cnt"]["chat_stale"]} if ch else None, "flags_history": sum(1 for f in st["flags"] if f["state"] == "resolved"),
            "step": {"state": stp["state"], "unlocked": stp["unlocked"], "reason": stp["reason"], "done": stp["done"]}, "sig": sig + str(bool(a and a.get("full"))), "psig": _psig(S), "ran_now": v["ran"], "limits": {"note": RC.MAX_NOTE}}


def _psig(S):
    """Changes when the caption data the player draws changes (words, style, timing)."""
    parts = []
    for n in ("subtitle_words.json", "subtitle_choice.json", "sections.json", "project.json"):
        try:
            stt = os.stat(os.path.join(S.dir, n))
            parts.append(f"{stt.st_mtime_ns}:{stt.st_size}")
        except OSError:
            parts.append("-")
    st = S.engine.p["settings"]
    return "|".join(parts + [str(st.get("sub_shift")), str(st.get("pause"))])


def source_chip(c):
    k, m = c["kind"], c.get("media")
    if k == "media" and m:
        word = {"image": "photo", "video": "clip", "gif": "GIF"}.get(m["kind"], "file")
        o = m.get("origin") or ""
        cred = m.get("credit") or {}
        src = {"own": "my own", "ai_chatgpt": "AI, ChatGPT", "ai_flow": "AI, Flow", "ai_local": "AI, Wan2.1 in the app"}.get(o, "")
        if o == "other":
            src = ", ".join(x for x in (cred.get("source"), cred.get("licence")) if x) or clean(m.get("licence_note"), 60) or "another source"
        return {"word": word, "src": src or "source not set", "text": f"{word} - {src or 'source not set'}"}
    return {"word": {"card": "title card", "diagram": "diagram", "picture": "archive picture"}.get(k, "no visual"), "src": "drawn in the app" if k in ("card", "diagram") else "", "text": {"card": "title card - drawn in the app", "diagram": "diagram - drawn in the app", "picture": "archive picture"}.get(k, "no visual yet")}


def _pic(S, c):
    """{kind, path} of the picture to draw under the caption of one beat (the same answer as the Subtitles step's beat_pic, from the card this view already holds)."""
    from . import media_api as MA
    out = MA.card_json(S, c)
    p = out.get("poster") or out.get("frame")
    return {"kind": c["kind"], "path": p if p and os.path.exists(p) else None, "card": c.get("card"), "diagram": bool(c.get("diagram"))}


def beat(S, root, a):
    _need(S)
    v = RC.view(S)
    n = int(a.get("beat") or 0)
    b = next((x for x in v["beats"] if x["id"] == n), None)
    if b is None:
        raise ReviewError(f"There is no beat {n}.")
    row = next(r for r in v["rows"] if r["id"] == n)
    c = row["card"]
    pic = _pic(S, c)
    prev = None
    m = c.get("media")
    if m and m["kind"] != "image" and m.get("preview") and os.path.exists(os.path.join(S.dir, m["preview"])):
        prev = os.path.join(S.dir, m["preview"])
    fl = b["flag"]
    return {"ok": True, "beat": n, "text": b["text"], "start": b["start"], "end": b["end"], "state": b["state"], "key": b["key"], "pic": pic, "preview": prev, "chip": source_chip(c), "claim": c.get("claim") or "",
            "in_s": c.get("in_s") or 0, "findings": [{**x, "sev": x["sev"]} for x in b["blockers"] + b["notes"]], "flag": fl, "flag_changed": b["flag_changed"], "approved_at": b["approved_at"],
            "media": ({"w": m["probe"].get("display_w"), "h": m["probe"].get("display_h"), "kind": m["kind"], "duration": m["probe"].get("duration")} if m else None), "paragraph": b["paragraph"]}


def player(S, root, a):
    """Everything the in-browser player draws: caption words, cues, style and fonts (the Subtitles step's data), the beats with their times, and the combined audio."""
    _need(S)
    v = RC.view(S)
    words, paras, _am = SA.gather(S)
    style = S.get("subtitle_style").model_dump()
    cj = SA.cues_json(words, SA._model(style)) if words else {"cues": [], "flags": {}}
    au = SA.episode_audio(S)
    return {"ok": True, "style": style, "fonts": SA.fonts_json(), "words": words, "cues": cj["cues"], "aspect": S.get("render").aspect, "psig": _psig(S),
            "audio": {"have": bool(au.get("have")), "path": au.get("path"), "v": au.get("v"), "duration": au.get("duration"), "why": au.get("why") or ("The combined audio is older than a clip: remake it in Voice." if au.get("stale") else ""), "stale": bool(au.get("stale"))},
            "beats": [{"id": b["id"], "title": clean(b["text"], 70), "start": b["start"], "end": b["end"], "state": b["state"], "kind": b["kind"]} for b in v["beats"]], "total": v["cnt"]["total_s"], "watch": v["cnt"]["watch"]}


# ------------------------------------------------------------------ writes
def _current(S, a):
    """The beat the page means, only when its key still matches what the page saw. -> (view, beat) or raises."""
    v = RC.view(S)
    n = int(a.get("beat") or 0)
    b = next((x for x in v["beats"] if x["id"] == n), None)
    if b is None:
        raise ReviewError(f"There is no beat {n}. The list has changed: reload it.")
    if a.get("key") and a["key"] != b["key"]:
        raise Changed()
    return v, b


class Changed(ReviewError):
    pass


def _after(S, **extra):
    RC._VIEW.pop(S.dir, None)
    return {"ok": True, **extra}


def _next_open(v, n, after_ids=()):
    """The next beat after `n` that is not approved (wraps). None = every beat is approved."""
    bs = v["beats"]
    if not bs:
        return None
    i = next((k for k, b in enumerate(bs) if b["id"] == n), -1)
    order = bs[i + 1:] + bs[:i + 1]
    return next((b["id"] for b in order if b["state"] != "approved" and b["id"] not in after_ids), None)


def approve(S, root, a):
    _need(S)
    v, b = _current(S, a)
    if b["blockers"]:
        x = b["blockers"][0]
        return {"ok": False, "blocked": True, "error": f"Fix this first: {x['title']}.", "fix": x["fix"]}
    if b["flag"] and not a.get("close_flag"):
        return {"ok": False, "need_flag": True, "error": "This beat has an open flag."}
    t = RC.now()

    def mut(d):
        d["approvals"] = [x for x in d["approvals"] if x["key"] != b["key"] and x["beat"] != b["id"]][-5000:] + [{"beat": b["id"], "key": b["key"], "at": t}]
        for f in d["flags"]:
            if f["state"] == "open" and f["beat"] == b["id"]:
                f.update(state="resolved", resolved_at=t, resolved_by="approve")
        d["last"] = b["id"]
    RC.txn(S, mut)
    RC._VIEW.pop(S.dir, None)
    v2 = RC.view(S)
    nxt = _next_open(v2, b["id"])
    return {"ok": True, "next": nxt, "done": v2["cnt"]["approved"] == v2["cnt"]["n"], "approved": v2["cnt"]["approved"], "at": t, "state": state(S, root, None)}          # the page adopts the new state from this answer: one round trip less on the hottest path


def unapprove(S, root, a):
    _need(S)
    v, b = _current(S, {**a, "key": None})
    RC.txn(S, lambda d: d.__setitem__("approvals", [x for x in d["approvals"] if x["beat"] != b["id"] and x["key"] != b["key"]]))
    return _after(S)


def flag(S, root, a):
    _need(S)
    v, b = _current(S, a)
    reason = a.get("reason")
    if reason not in REASON_IDS:
        return {"ok": False, "error": "Choose a reason for the flag.", "field": "reason"}
    note = a.get("note") or ""
    if not isinstance(note, str) or len(note) > RC.MAX_NOTE:
        return {"ok": False, "error": f"Keep the note under {RC.MAX_NOTE} characters.", "field": "note"}
    note = clean(note, RC.MAX_NOTE)
    if reason == "other" and not note:
        return {"ok": False, "error": "Say what is wrong in the note.", "field": "note"}
    t = RC.now()

    def mut(d):
        d["approvals"] = [x for x in d["approvals"] if x["beat"] != b["id"]]             # a flagged beat is not approved
        old = next((f for f in d["flags"] if f["state"] == "open" and f["beat"] == b["id"]), None)
        if old and old["key"] == b["key"]:
            old.update(reason=reason, note=note, at=t)                                    # the same beat flagged twice: one flag, updated
            return old["id"]
        if old:
            old.update(state="resolved", resolved_at=t, resolved_by="replaced")
        nid = "f" + str(1 + max([int(re.sub(r"\D", "", f["id"]) or 0) for f in d["flags"]] or [0]))
        d["flags"].append({"id": nid, "beat": b["id"], "key": b["key"], "reason": reason, "note": note, "at": t, "state": "open", "resolved_at": None, "resolved_by": ""})
        d["last"] = b["id"]
        return nid
    fid = RC.txn(S, mut)
    return _after(S, flag=fid, fix=RC.REASON_FIX.get(reason, ""))


def resolve(S, root, a):
    _need(S)
    t = RC.now()

    def mut(d):
        f = next((x for x in d["flags"] if x["id"] == a.get("flag") and x["state"] == "open"), None)
        if f is None:
            raise ReviewError("That flag is already closed.")
        f.update(state="resolved", resolved_at=t, resolved_by="manual")
    RC.txn(S, mut)
    return _after(S)


def approve_clean(S, root, a):
    """COMBO: approve every beat that has no note and no blocker and no flag. `expect` is the count the user saw; if the list moved on, nothing is approved."""
    _need(S)
    v = RC.view(S)
    ids = [b for b in v["beats"] if not b["notes"] and not b["blockers"] and b["state"] in ("todo", "changed") and not b["flag"]]
    exp = a.get("expect")
    if exp is not None and int(exp) != len(ids):
        return {"ok": False, "error": f"The list changed: {len(ids)} beats are clean now, not {int(exp)}. Look again.", "count": len(ids)}
    if not ids:
        return {"ok": False, "error": "No beat is clean right now: every open beat has a note, a blocker or a flag."}
    t = RC.now()
    keys = {b["key"] for b in ids}

    def mut(d):
        ids_ = {b["id"] for b in ids}
        d["approvals"] = [x for x in d["approvals"] if x["key"] not in keys and x["beat"] not in ids_][-5000:] + [{"beat": b["id"], "key": b["key"], "at": t, "auto": True} for b in ids]
    RC.txn(S, mut)
    return _after(S, count=len(ids), beats=[{"beat": b["id"], "key": b["key"]} for b in ids])


def undo_approvals(S, root, a):
    _need(S)
    ks = {str(x.get("key")) for x in (a.get("beats") or []) if isinstance(x, dict)}
    RC.txn(S, lambda d: d.__setitem__("approvals", [x for x in d["approvals"] if x["key"] not in ks]))
    return _after(S)


def override(S, root, a):
    """Continue anyway: a typed reason makes the blockers of THIS version of the beat notes. A change to the beat drops it (the key changes)."""
    _need(S)
    v, b = _current(S, a)
    if not b["blockers"] and not any(x["title"].startswith("Overridden") for x in b["notes"]):
        return {"ok": False, "error": "This beat has no blocker."}
    reason = clean(a.get("reason"), 300)
    if len(reason) < 5:
        return {"ok": False, "error": "Write a short reason (at least 5 characters): it is kept with the review.", "field": "reason"}
    t = RC.now()
    RC.txn(S, lambda d: d.__setitem__("overrides", [o for o in d.get("overrides", []) if o["key"] != b["key"]] + [{"beat": b["id"], "key": b["key"], "reason": reason, "at": t}]))
    return _after(S)


def rerun(S, root, a):
    _need(S)
    RC._VIEW.pop(S.dir, None)
    v = RC.view(S, force=True)
    return {"ok": True, "failed": v["rep"].get("failed", [])}


def packet(S, root, a):
    _need(S)
    v = RC.view(S)
    from . import preambles
    return {"ok": True, "text": RC.packet_text(S, v["rows"], S.shared), "n": len(v["rows"])}


def paste(S, root, a):
    _need(S)
    v = RC.view(S)
    ids = {b["id"] for b in v["beats"]}
    notes, errs = RC.check_paste(a.get("text"), ids)
    if errs:
        return {"ok": False, "errors": errs, "error": errs[0]}
    old = (v["st"].get("chat") or {}).get("notes")
    if old and not a.get("replace"):
        return {"ok": False, "need_confirm": True, "error": f"This replaces the {len(old)} notes pasted before.", "old": len(old)}
    by = {b["id"]: b["key"] for b in v["beats"]}
    t = RC.now()
    RC.txn(S, lambda d: d.__setitem__("chat", {"at": t, "notes": [{"beat": n["beat"], "key": by[n["beat"]], "problem": n["problem"]} for n in notes]}))
    return _after(S, n=len(notes))


def clear_chat(S, root, a):
    _need(S)
    RC.txn(S, lambda d: d.__setitem__("chat", None))
    return _after(S)


def watch_done(S, root, a):
    _need(S)
    v = RC.view(S)
    t = RC.now()
    RC.txn(S, lambda d: d.__setitem__("watch", {"done": True, "at": t, "n": v["cnt"]["n"], "dur": v["cnt"]["total_s"], "via": "played" if a.get("via") == "played" else "confirmed"}))
    return _after(S)


def watch_reset(S, root, a):
    _need(S)
    RC.txn(S, lambda d: d.__setitem__("watch", None))
    return _after(S)


def skip(S, root, a):
    _need(S)
    on = bool(a.get("on", True))
    RC.txn(S, lambda d: d.__setitem__("skipped", on))
    return _after(S)


def banner_done(S, root, a):
    _need(S)
    RC.txn(S, lambda d: d.__setitem__("banner_done", True))
    return _after(S)


def last(S, root, a):
    _need(S)
    n = int(a.get("beat") or 0)
    RC.txn(S, lambda d: d.__setitem__("last", n))
    RC._VIEW.pop(S.dir, None)
    return {"ok": True}


def fix_go(S, root, a):
    """The page is about to open Scenes / Voice / Subtitles at this beat: for Scenes, remember the beat there (its own prefs file); the other pages are told by the page itself."""
    _need(S)
    n = int(a.get("beat") or 0)
    if a.get("where") == "scenes":
        from . import scenes_api
        scenes_api._set_prefs(S, beat=n, filter="all")
    RC.txn(S, lambda d: d.__setitem__("last", n))
    return {"ok": True}


def export_md(S, root, a):
    _need(S)
    v = RC.view(S)
    st, cnt = v["st"], v["cnt"]
    title = S.project["title"]
    lines = [f"# Review: {title}", "", f"{cnt['approved']} of {cnt['n']} beats approved, {cnt['flags']} open flags, {cnt['blocked_beats']} blocked beats, watched once: {'yes' if cnt['watch'] else 'no'}.", "",
             "| Beat | State | Text | Notes and flags |", "| --- | --- | --- | --- |"]
    for b in v["beats"]:
        items = [("BLOCKER: " if x["sev"] == "blocker" else "") + x["title"] for x in b["blockers"] + b["notes"]]
        if b["flag"]:
            items.insert(0, "FLAG " + dict(REASONS).get(b["flag"]["reason"], "") + (": " + b["flag"]["note"] if b["flag"].get("note") else ""))
        lines.append(f"| {b['id']} | {'blocked' if b['blockers'] and b['state'] != 'flagged' else b['state']} | {clean(b['text'], 120).replace('|', '/')} | {'; '.join(items).replace('|', '/') or '-'} |")
    ovs = [o for o in st.get("overrides", []) if any(b["key"] == o["key"] for b in v["beats"])]
    if ovs:
        lines += ["", "## Overridden blockers", ""] + [f"- Beat {o['beat']}: {o['reason']}" for o in ovs]
    done = [f for f in st["flags"] if f["state"] == "resolved"]
    if done:
        lines += ["", "## Closed flags", ""] + [f"- Beat {f['beat']}: {dict(REASONS).get(f['reason'], '')}" + (f" - {f['note']}" if f.get("note") else "") + f" (closed by {f.get('resolved_by') or 'you'})" for f in done]
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "video"
    return {"ok": True, "name": f"review-{slug}.md", "text": "\n".join(lines) + "\n"}


OPS = {"state": state, "beat": beat, "player": player, "approve": approve, "unapprove": unapprove, "flag": flag, "resolve": resolve, "approve_clean": approve_clean, "undo_approvals": undo_approvals, "rerun": rerun, "override": override,
       "packet": packet, "paste": paste, "clear_chat": clear_chat, "watch_done": watch_done, "watch_reset": watch_reset, "skip": skip, "banner_done": banner_done, "last": last, "fix_go": fix_go, "export_md": export_md}


def act(S, root, a):
    a = a or {}
    fn = OPS.get(a.get("op"))
    if fn is None:
        return {"ok": False, "error": "Unknown action."}
    try:
        return fn(S, root, a)
    except Changed:
        r = {"ok": False, "changed": True, "error": "This beat changed while you were looking at it. The new version is shown."}
        try:
            r["state"] = state(S, root, None)
        except Exception:
            pass
        return r
    except store.DamagedFile as e:
        return {"ok": False, "damaged": True, "error": str(e)}
    except (ReviewError, ValueError) as e:
        return {"ok": False, "error": str(e)}
    except OSError as e:
        return {"ok": False, "error": f"Not saved: {clean(e.strerror or e, 80)}"}
