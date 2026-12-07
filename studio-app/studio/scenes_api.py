"""Scenes step backend (v3-08a, no Gradio): one act() for the Scenes page (static/scenes_page.js). Reuses media.py (registry, limits, probe), media_ctl.cards (the ONE derivation of beat states:
steps.py counts the same list), Session.attach_media / set_beat_media, library.use_in_beat and looks.build. Search stays ON HOLD (USER 2026-12-03): nothing here runs or needs a search.
Replace / remove never delete at once: the old media stays registered until the page's Undo toast ends (op purge), so Undo can always restore it.
Part 2 (v3-08b) adds prompt copy, upload-many, card and diagram drawers on top of this file's ops."""
import hashlib
import os

from . import library as LIB, look_api, looks as L, media as M, media_api as MA, media_ctl as MC, store, ui_text as U

TAGS = (("none", "None"), ("ai", "AI-made"), ("legend", "Legend"), ("disputed", "Disputed"), ("speculation", "Reconstruction"))   # stored claim 'speculation' is shown as Reconstruction (USER 2026-12-07)
PTYPES = (("none", "Real"), ("photoreal", "AI realistic"), ("stylised", "AI stylised"))
ORIGINS = tuple((k, v) for k, v in MC.ORIGINS.items() if k)
PREFS = "scenes_ui.json"
FILTERS = ("all", "need", "blocked", "cards")


class Bad(ValueError):
    pass


def _need(S):
    if not S.dir:
        raise Bad("Open or create a video first.")


# ------------------------------------------------------------------ small per-video prefs (last beat, filter): own file, atomic, queued for Drive
def _prefs(S):
    try:
        import json
        with open(os.path.join(S.dir, PREFS), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _set_prefs(S, **kw):
    with store.UI_LK:
        d = _prefs(S)
        d.update({k: v for k, v in kw.items() if v is not None})
        store.atomic_write_json(os.path.join(S.dir, PREFS), d)
    S._enq(PREFS)


def _sig(S):
    parts = [MA._sig(S)]
    for n in (PREFS, "look.json"):
        p = os.path.join(S.dir, n)
        parts.append(f"{os.path.getmtime(p):.3f}" if os.path.exists(p) else "-")
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:12]


# ------------------------------------------------------------------ one beat as the page draws it
def tag_of(c):
    """The On-screen tag select value of a beat: a claim wins, else 'ai' when the media carries an AI label, else none."""
    if c["claim"] in ("legend", "disputed", "speculation"):
        return c["claim"]
    m = c["media"]
    return "ai" if m and (m.get("label") or "").strip() else "none"


def beat_json(S, c, dups):
    out = MA.card_json(S, c)
    out["detail"] = (out.get("detail") or "").replace(" (Adjust)", "").replace("(Adjust)", "")      # the legacy Adjust panel does not exist on this page
    m = c["media"]
    out["tag"] = tag_of(c)
    out["ptype"] = (m.get("ai_class") or "") if m else ""
    out["media_id"] = m["id"] if m else ""
    if m:
        out["origin_label"] = MC.ORIGINS.get(m.get("origin") or "", "")
        out["credit"] = m.get("credit") or None
        out["sha8"] = m["sha8"]
        out["dup_of"] = [b for b in dups.get(m["sha8"], []) if b != c["beat"]]
        out["media"]["origin"] = m.get("origin") or ""
    else:
        out["dup_of"] = []
    out["filter_card"] = c["kind"] in ("card", "diagram")
    return out


def _dups(cs):
    d = {}
    for c in cs:
        if c["media"]:
            d.setdefault(c["media"]["sha8"], []).append(c["beat"])
    return {k: v for k, v in d.items() if len(v) > 1}


def counts(cs):
    return {"total": len(cs), "ready": sum(1 for c in cs if c["state"] in (MC.READY, MC.WARN)),      # the same rule as steps.facts_open: this is the number everywhere
            "need": sum(1 for c in cs if c["state"] == MC.NEEDS), "blocked": sum(1 for c in cs if c["state"] == MC.BLOCKED),
            "cards": sum(1 for c in cs if c["kind"] in ("card", "diagram"))}


def next_needing(cs, after=0):
    need = [c["beat"] for c in cs if c["state"] == MC.NEEDS]
    return next((b for b in need if b > after), need[0] if need else 0)


def state(S, root):
    _need(S)
    cs, err = MC.cards(S)
    if err:
        return {"ok": True, "open": True, "error": err.text, "beats": [], "sig": _sig(S)}
    dups = _dups(cs)
    r = L.read_video(S.dir)
    ch = None if r["damaged"] else r["data"].get("chosen")
    pf = _prefs(S)
    lib_n = 0
    try:
        lib_n = len(LIB.list_items(S.shared, S.root)["rows"])
    except Exception:
        pass
    try:
        stale = len(L.stale_copies(S)) if ch else 0
    except Exception:
        stale = 0
    return {"ok": True, "open": True, "title": S.project["title"], "sig": _sig(S), "beats": [beat_json(S, c, dups) for c in cs], "counts": counts(cs), "next": next_needing(cs),
            "look": {"chosen": bool(ch and ch.get("id")), "name": (ch or {}).get("name") or "", "stale": stale},
            "banner": (not r["era"]) and not (ch and ch.get("id")) and not r["data"].get("banner_done"),
            "prefs": {"beat": int(pf.get("beat") or 0), "filter": pf.get("filter") if pf.get("filter") in FILTERS else "all"}, "library": lib_n,
            "aspect": S.get("render").aspect, "limits": {"mb": M.MAX_BYTES // 1024 // 1024}, "tags": TAGS, "ptypes": PTYPES, "origins": ORIGINS}


def _row(S, beat):
    cs, err = MC.cards(S)
    if err:
        raise Bad(err.text)
    c = next((x for x in cs if x["beat"] == beat), None)
    if c is None:
        raise Bad(f"the script has no beat {beat}")
    return cs, c


def _changed(S, beat, msg=None, **extra):
    cs, c = _row(S, beat)
    return {"ok": True, "beat": beat_json(S, c, _dups(cs)), "counts": counts(cs), "next": next_needing(cs, beat), "sig": _sig(S), "msg": MA.msg_json(msg), **extra}


def _fail(text, **extra):
    return {"ok": False, "error": text, **extra}


def _plan_media(S, beat):
    plan = S.sections.get("visual_plan")
    return next((r.media_id for r in (plan.beats if plan else []) if r.beat == beat and r.show == "media"), None)


def _sha8(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:8]


# ------------------------------------------------------------------ getting media in
def _attach(S, beat, how, a, cs):
    """how(beat) -> registry entry. Applies the replace / keep-both rule for a beat that already has media. Returns the reply."""
    old = _plan_media(S, beat)
    mode = a.get("mode") or ""
    target = beat
    if old:
        if mode not in ("replace", "keep"):
            nxt = next_needing(cs, beat)
            return {"ok": True, "need_choice": True, "beat": beat, "can_keep": bool(nxt), "next": nxt}
        if mode == "keep":
            target = next_needing(cs, beat)
            if not target:
                return _fail("Every beat has media, so there is no empty beat for the new file. Replace it or cancel.")
            old = None
    e = how(target, old is not None)
    undo = {"beat": target, "old": old, "new": e["id"]} if old else None
    msg = U.Msg("ok", f"Beat {target}: {e['kind']} added ({e['probe']['display_w']}x{e['probe']['display_h']}" + (f", {e['probe']['duration']:.1f} s" if e["kind"] != "image" else "") + ")."
                + (" " + M.hdr_note(e["probe"]) + "." if e["probe"].get("hdr") else ""))
    return _changed(S, target, msg, undo=undo, moved_to=target if target != beat else 0)


def op_drop(S, a):
    beat = int(a.get("beat") or 0)
    real = MA.safe_upload(a.get("path"))
    if real is None:
        return _fail("That upload was not found: drop the file again.")
    cs, c = _row(S, beat)
    if not a.get("mode") and not a.get("dup_ok") and not _plan_media(S, beat):
        sha = _sha8(real)
        same = [x["beat"] for x in cs if x["media"] and x["media"]["sha8"] == sha]
        if same:
            return {"ok": True, "duplicate": True, "beats": same, "media_id": next(x["media"]["id"] for x in cs if x["beat"] == same[0]), "beat": beat}
    name = a.get("name")

    def how(target, replacing):
        return S.attach_media(target, real, replace=False, orig_name=name or os.path.basename(real))
    return _attach(S, beat, how, a, cs)


def op_use_existing(S, a):
    """The duplicate warning's 'Use existing': the same registered media on this beat too (never blocks, never copies the file twice)."""
    beat, mid = int(a.get("beat") or 0), a.get("media_id")
    if S.media().get(mid) is None:
        return _fail("That media is gone.")
    cs, c = _row(S, beat)
    old = _plan_media(S, beat)
    if old and old != mid and a.get("mode") != "replace":
        return {"ok": True, "need_choice": True, "beat": beat, "can_keep": False, "next": 0}
    S.set_beat_media(beat, mid)
    return _changed(S, beat, U.Msg("ok", f"Beat {beat}: the same media is used again."), undo={"beat": beat, "old": old, "new": None} if old and old != mid else None)


def op_library(S, a):
    q = LIB.list_items(S.shared, S.root, q=str(a.get("q") or "")[:80])
    rows = [{"id": r["id"], "name": r["name"], "kind": r["kind"], "kind_label": r["kind_label"], "licence": r["licence"], "used_n": r["used_n"], "credit": r["credit"], "file": r.get("file", "")} for r in q["rows"][:200]]
    return {"ok": True, "rows": rows, "total": q["total"]}


def op_use_library(S, a):
    beat, lid = int(a.get("beat") or 0), a.get("id")
    cs, c = _row(S, beat)
    LIB.get(S.shared, lid)                       # an unknown id is an error before any question is asked

    def how(target, replacing):
        try:
            return LIB.use_in_beat(S, lid, target)
        except LIB.LibraryError as e:
            raise Bad(str(e))
    return _attach(S, beat, how, a, cs)


def op_undo(S, a):
    """Undo a replace or a remove: the old media goes back on the beat, the new one is dropped when nothing else uses it."""
    beat, old, new = int(a.get("beat") or 0), a.get("old"), a.get("new")
    if not old or S.media().get(old) is None:
        return _fail("The previous media is gone, so it cannot be restored.")
    S.set_beat_media(beat, old)
    if new:
        S.drop_media_if_unused(new)
    return _changed(S, beat, U.Msg("ok", f"Beat {beat}: the previous media is back."))


def op_purge(S, a):
    """The Undo toast ended: delete the replaced / removed media when no beat uses it (only ids the page got from this server, and only unused ones)."""
    n = 0
    for mid in (a.get("ids") or [])[:20]:
        if isinstance(mid, str) and S.drop_media_if_unused(mid):
            n += 1
    return {"ok": True, "purged": n, "sig": _sig(S)}


def op_remove(S, a):
    beat = int(a.get("beat") or 0)
    old = _plan_media(S, beat)
    if not old:
        return _fail("This beat has no media.")
    S.clear_beat(beat)
    return _changed(S, beat, U.Msg("info", f"Beat {beat}: media removed."), undo={"beat": beat, "old": old, "new": None})


# ------------------------------------------------------------------ beat settings
def _media_of(S, beat):
    mid = _plan_media(S, beat)
    if not mid:
        raise Bad("This beat has no media yet.")
    return mid


def op_tag(S, a):
    """One select, two fields (USER 2026-12-07): AI-made = the media's AI label; Legend / Disputed / Reconstruction = the beat's claim; None clears. A photoreal AI picture keeps its label (it needs one or an explicit 'no label')."""
    beat, v = int(a.get("beat") or 0), a.get("value")
    if v not in dict(TAGS):
        return _fail("Unknown tag.")
    mid = _media_of(S, beat)
    e = S.media().get(mid)
    photoreal = e.get("ai_class") == "photoreal"
    if v == "ai":
        kind_word = "video" if e["kind"] in ("video", "gif") else "image"
        S.media().update(mid, label=(M.default_label(e["kind"], "photoreal") if photoreal else f"AI-generated {kind_word}"))
        S.set_no_label(mid, False)
        S.adjust_beat(beat, claim=None)
    elif v == "none":
        S.adjust_beat(beat, claim=None)
        S.media().update(mid, label="")
        if photoreal:
            S.set_no_label(mid, True)                      # an explicit choice of the user: realistic AI shown without a label
    else:
        S.adjust_beat(beat, claim=v)
        if not photoreal:
            S.media().update(mid, label="")                # one tag at a time, except on realistic AI where the label stays
    return _changed(S, beat, U.Msg("ok", f"Beat {beat}: tag set."))


def op_ptype(S, a):
    beat, v = int(a.get("beat") or 0), a.get("value")
    if v not in dict(PTYPES):
        return _fail("Unknown picture type.")
    mid = _media_of(S, beat)
    S.media().update(mid, ai_class=v)
    if v != "photoreal":
        S.set_no_label(mid, False)
    return _changed(S, beat, U.Msg("ok", f"Beat {beat}: picture type saved."))


def op_source(S, a):
    beat = int(a.get("beat") or 0)
    mid = _media_of(S, beat)
    f = {}
    if "origin" in a:
        if a["origin"] not in dict(ORIGINS):
            return _fail("Unknown source.")
        f["origin"] = a["origin"]
    if "licence_note" in a:
        f["licence_note"] = a.get("licence_note") or ""
    if "label" in a:
        f["label"] = a.get("label") or ""
    try:
        S.media().update(mid, **f)
    except M.MediaError as e:
        return _fail(str(e))
    return _changed(S, beat, U.Msg("ok", "Saved."))


def op_adjust(S, a):
    beat = int(a.get("beat") or 0)
    _media_of(S, beat)
    fit = a.get("fit") if a.get("fit") in MC.FITS else "auto"
    try:
        in_s = max(0.0, float(a.get("in_s") or 0))
    except (TypeError, ValueError):
        return _fail("The in-point must be a number of seconds.")
    S.adjust_beat(beat, media_fit=fit, media_in_s=in_s)
    return _changed(S, beat, U.Msg("ok", f"Beat {beat}: fit saved."))


def op_prompt(S, a):
    """Read-only view of the prompt for a beat (visible parts only; the hidden preamble stays on the server, R13). Copy comes in part 2."""
    beat, tool = int(a.get("beat") or 0), a.get("tool") if a.get("tool") in L.TOOLS else "image"
    cs, c = _row(S, beat)
    ch = L.snapshot(S)
    if not ch:
        return {"ok": True, "chosen": False}
    b = L.build(ch["look"], tool, c["text"], S.get("render").aspect, S.shared, beat)
    return {"ok": True, "chosen": True, "tool": tool, "segments": [s for s in b["segments"] if s["kind"] != "hidden"], "hidden_lines": b["hidden_lines"], "look": ch.get("name") or ""}


OPS = {"drop": op_drop, "use_existing": op_use_existing, "library": op_library, "use_library": op_use_library, "undo": op_undo, "purge": op_purge, "remove": op_remove, "tag": op_tag, "ptype": op_ptype,
       "source": op_source, "adjust": op_adjust, "prompt": op_prompt}


def act(S, root, a):
    a = a or {}
    op = a.get("op")
    try:
        _need(S)
        if op == "state":
            if a.get("sig") and a["sig"] == _sig(S) and not a.get("force"):
                return {"ok": True, "same": True}
            return state(S, root)
        if op == "poll":
            return {"ok": True, "sig": _sig(S)}
        if op == "prefs":
            _set_prefs(S, beat=int(a["beat"]) if a.get("beat") is not None else None, filter=a.get("filter") if a.get("filter") in FILTERS else None)
            return {"ok": True}
        if op == "banner_done":
            return look_api.act(S, root, {"op": "banner_done"})
        if op == "confirm":
            beat = int(a.get("beat") or 0)
            S.confirm_beat(beat)
            return _changed(S, beat, U.Msg("ok", f"Beat {beat}: confirmed."))
        fn = OPS.get(op)
        if fn is None:
            return _fail(f"unknown action '{op}'")
        return fn(S, a)
    except (Bad, M.MediaError, LIB.LibraryError) as e:
        return _fail(str(e))
    except (OSError, ValueError) as e:                      # disk full, read-only folder, a refused plan edit: shown honestly, nothing half-done is reported as saved
        return _fail(f"Not saved: {U.from_exception(e).text}")
