"""Scenes step backend (v3-08a, no Gradio): one act() for the Scenes page (static/scenes_page.js). Reuses media.py (registry, limits, probe), media_ctl.cards (the ONE derivation of beat states:
steps.py counts the same list), Session.attach_media / set_beat_media, library.use_in_beat and looks.build. Search stays ON HOLD (USER 2026-12-03): nothing here runs or needs a search.
Replace / remove never delete at once: the old media stays registered until the page's Undo toast ends (op purge), so Undo can always restore it.
Part 2 (v3-08b): prompt copy (looks.build in the clipboard only, R13), per-beat override, upload-many (preview first, nothing applied before confirm), card and diagram makers, unused-media sweep."""
import hashlib
import json
import os
import re
import time

from . import library as LIB, look_api, looks as L, media as M, media_api as MA, media_ctl as MC, store, ui_text as U

TAGS = (("none", "None"), ("ai", "AI-made"), ("legend", "Legend"), ("disputed", "Disputed"), ("speculation", "Reconstruction"))   # stored claim 'speculation' is shown as Reconstruction (USER 2026-12-07)
PTYPES = (("none", "Real"), ("photoreal", "AI realistic"), ("stylised", "AI stylised"))
ORIGINS = tuple((k, v) for k, v in MC.ORIGINS.items() if k)
PREFS = "scenes_ui.json"
FILTERS = ("all", "need", "blocked", "cards")
TOOLS2 = ("image", "video")        # the Search tab stays disabled (search on hold)


class Bad(ValueError):
    pass


def _need(S):
    if not S.dir:
        raise Bad("Open or create a video first.")


# ------------------------------------------------------------------ small per-video prefs (last beat, filter): own file, atomic, queued for Drive
def _prefs(S):
    return store.read_json(os.path.join(S.dir, PREFS), {})              # damaged: kept as .damaged, the operation is refused (B4)


def _set_prefs(S, **kw):
    with store.UI_LK:
        d = _prefs(S)
        d.update({k: v for k, v in kw.items() if v is not None})
        store.atomic_write_json(os.path.join(S.dir, PREFS), d)
    S._enq(PREFS)


PENDING_GRACE = 60.0     # seconds: media replaced / removed stays restorable at least this long (the Undo toast lasts ~10 s)


def _note_pending(S, ids):
    """Replaced / removed media waits here until the page's purge call; if the page is closed before that, the sweep in state() deletes it later (no orphan files: fix-first 3)."""
    ids = [i for i in ids if isinstance(i, str) and i]
    if not ids:
        return
    with store.UI_LK:
        d = _prefs(S)
        pend = d.get("pending") if isinstance(d.get("pending"), dict) else {}
        for i in ids:
            pend[i] = time.time()
        store.atomic_write_json(os.path.join(S.dir, PREFS), dict(d, pending=pend))
    S._enq(PREFS)


def _unpend(S, ids):
    with store.UI_LK:
        d = _prefs(S)
        pend = d.get("pending") if isinstance(d.get("pending"), dict) else {}
        if not any(i in pend for i in ids):
            return
        for i in ids:
            pend.pop(i, None)
        store.atomic_write_json(os.path.join(S.dir, PREFS), dict(d, pending=pend))
    S._enq(PREFS)


def _sweep(S, now=None):
    """Delete media that was replaced / removed more than PENDING_GRACE ago and is still used by no beat. Returns how many files went."""
    pend = _prefs(S).get("pending")
    if not isinstance(pend, dict) or not pend:
        return 0
    now = time.time() if now is None else now
    old = [i for i, t in pend.items() if not isinstance(t, (int, float)) or now - t > PENDING_GRACE]
    n = sum(1 for i in old if S.drop_media_if_unused(i))
    _unpend(S, old)
    return n


def unused(S):
    """Registered media that no beat shows (left by something older than the pending list). Listed on the page for an explicit Delete, never removed silently."""
    pend = _prefs(S).get("pending")
    pend = pend if isinstance(pend, dict) else {}
    return [e for e in S.media().items() if e["id"] not in pend and not S.media_users(e["id"])]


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


# v3-24 S11: this page names things once: Source (where it comes from), Licence, On-screen tag, Picture type. The shared checker (media_ctl) keeps its own sentences for the other pages.
DETAIL_WORDS = {"say where it comes from and whether it is AI": "choose the source and the picture type",
                "photoreal AI needs an on-screen label, or tick 'no label'": "realistic AI needs an on-screen tag, or None chosen on purpose"}


def beat_json(S, c, dups, stale=frozenset(), ovr=frozenset()):
    out = MA.card_json(S, c)
    out["stale_copy"] = c["beat"] in stale
    out["override"] = sorted(t for t in TOOLS2 if f"{c['beat']}:{t}" in ovr)
    out["detail"] = (out.get("detail") or "").replace(" (Adjust)", "").replace("(Adjust)", "")      # the legacy Adjust panel does not exist on this page
    out["detail"] = DETAIL_WORDS.get(out["detail"], out["detail"])
    m = c["media"]
    out["tag"] = tag_of(c)
    out["lower_third"] = c.get("lower_third") or None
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
    _sweep(S)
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
    stale = _stale(S) if ch else set()
    ovr = frozenset((pf.get("overrides") or {}).keys())
    un = unused(S)
    return {"ok": True, "open": True, "title": S.project["title"], "sig": _sig(S), "beats": [beat_json(S, c, dups, stale, ovr) for c in cs], "counts": counts(cs), "next": next_needing(cs),
            "look": {"chosen": bool(ch and ch.get("id")), "name": (ch or {}).get("name") or "", "stale": len(stale), "stale_beats": sorted(stale)},
            "unused": [{"id": e["id"], "name": e.get("orig_name") or e["file"]} for e in un[:50]], "tool": pf.get("tool") if pf.get("tool") in TOOLS2 else "image",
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


def _stale(S, tool=None):
    """Beats whose last copied prompt (for this tool; the saved tool when None) used look material that has changed since (keys 'scene:<beat>:<tool>' written by op_copy)."""
    out = set()
    tool = tool or (_prefs(S).get("tool") if _prefs(S).get("tool") in TOOLS2 else "image")
    try:
        for k in L.stale_copies(S):
            m = re.fullmatch(r"scene:(\d+):(image|video)", str(k))
            if m and m.group(2) == tool:
                out.add(int(m.group(1)))
    except Exception:
        pass
    return out


def _changed(S, beat, msg=None, **extra):
    cs, c = _row(S, beat)
    pf = _prefs(S)
    return {"ok": True, "beat": beat_json(S, c, _dups(cs), _stale(S), frozenset((pf.get("overrides") or {}).keys())), "counts": counts(cs), "next": next_needing(cs, beat), "sig": _sig(S), "msg": MA.msg_json(msg), **extra}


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
    if old:
        _note_pending(S, [old])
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
    if old and old != mid:
        _note_pending(S, [old])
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
    _unpend(S, [old])
    if new:
        S.drop_media_if_unused(new)
    return _changed(S, beat, U.Msg("ok", f"Beat {beat}: the previous media is back."))


def op_purge(S, a):
    """The Undo toast ended: delete the replaced / removed media when no beat uses it (only ids the page got from this server, and only unused ones)."""
    n = 0
    ids = [m for m in (a.get("ids") or [])[:20] if isinstance(m, str)]
    for mid in ids:
        if S.drop_media_if_unused(mid):
            n += 1
    _unpend(S, ids)
    return {"ok": True, "purged": n, "sig": _sig(S)}


def op_delete_unused(S, a):
    """The page's 'Delete N unused files' (after the user confirmed): only ids that are registered and used by no beat."""
    want = {m for m in (a.get("ids") or [])[:200] if isinstance(m, str)}
    n = sum(1 for e in unused(S) if e["id"] in want and S.drop_media_if_unused(e["id"]))
    return {"ok": True, "deleted": n, "sig": _sig(S)}


def op_remove(S, a):
    beat = int(a.get("beat") or 0)
    old = _plan_media(S, beat)
    if not old:
        return _fail("This beat has no media.")
    S.clear_beat(beat)
    _note_pending(S, [old])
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


def op_lower_third(S, a):
    """The name bar of a beat (any kind of visual): an empty title removes it."""
    beat = int(a.get("beat") or 0)
    title, subtitle = str(a.get("title") or "").strip(), str(a.get("subtitle") or "").strip()
    if not title and subtitle:
        return _fail("Write the big line first; the small line goes under it.")
    try:
        S.adjust_beat(beat, lower_third={"title": title, "subtitle": subtitle} if title else None)
    except ValueError as e:                                # SpecError is a ValueError
        return _fail(f"Name bar not saved: {e}")
    return _changed(S, beat, U.Msg("ok", f"Beat {beat}: name bar {'saved' if title else 'removed'}."))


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


QUICK_TOOLS = ("ai_chatgpt", "ai_flow")


def op_quick(S, a):
    """One click on the Blocked bar (v3-24 S14): the source, and the picture type when it is still empty, in ONE write.
    'own' = My own (a photo or drawing: not AI); 'public_domain' = Other source with the licence "Public domain" (not AI); 'ai' = an AI tool plus AI realistic / AI stylised (both are needed, the page asks for both first).
    Everything stays editable in the Source and Picture type fields afterwards."""
    beat, ch = int(a.get("beat") or 0), a.get("choice")
    mid = _media_of(S, beat)
    e = S.media().get(mid)
    if ch == "own":
        f = {"origin": "own"}
    elif ch == "public_domain":
        f = {"origin": "other", "licence_note": "Public domain"}
    elif ch == "ai":
        if a.get("tool") not in QUICK_TOOLS:
            return _fail("Choose which AI made it.")
        if a.get("ptype") not in ("photoreal", "stylised"):
            return _fail("Choose AI realistic or AI stylised.")
        f = {"origin": a["tool"], "ai_class": a["ptype"]}
    else:
        return _fail("Unknown choice.")
    if ch != "ai" and not e.get("ai_class"):
        f["ai_class"] = "none"
    S.media().update(mid, **f)
    if f.get("ai_class", e.get("ai_class")) != "photoreal":
        S.set_no_label(mid, False)
    return _changed(S, beat, U.Msg("ok", f"Beat {beat}: source saved."))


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


# ------------------------------------------------------------------ prompts (v3-08b)
OVR_MIN, OVR_MAX = 10, 4000


def _tool(a):
    t = a.get("tool")
    return t if t in TOOLS2 else "image"


def check_override(text):
    """A prompt another AI wrote: plain text, 10 to 4000 characters, no control characters. The whole text replaces the built prompt (nothing hidden is added)."""
    t = str(text or "").replace("\r\n", "\n").strip()
    if t.startswith("{"):                        # JSON another AI wrote: use its string `prompt` field
        try:
            j = json.loads(t)
            if isinstance(j, dict) and isinstance(j.get("prompt"), str):
                t = j["prompt"].strip()
        except ValueError:
            pass
    if not t:
        raise Bad("Paste the prompt first.")
    if len(t) < OVR_MIN:
        raise Bad(f"That is too short to be a prompt (at least {OVR_MIN} characters).")
    if len(t) > OVR_MAX:
        raise Bad(f"That is {len(t)} characters; the limit is {OVR_MAX}.")
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", t):
        raise Bad("The text contains control characters. Paste plain text.")
    return t


def _tsha(c):
    return hashlib.sha1(str(c["text"]).encode()).hexdigest()[:10]


def _ov(S, c, tool):
    """(text, stale) of the beat's own prompt, or ("", False). Stale = the beat's script text changed since it was pasted."""
    v = (_prefs(S).get("overrides") or {}).get(f"{c['beat']}:{tool}")
    if isinstance(v, str):                       # part-2 format (text only): never stale
        v = {"text": v, "sha": _tsha(c)}
    if isinstance(v, dict) and str(v.get("text") or "").strip():
        return v["text"], v.get("sha") != _tsha(c)
    return "", False


def _clip(S, c, tool, note=True):
    """(clipboard text, 'override' | 'look') for one beat. The hidden preamble is in the text, which goes to the clipboard and nowhere else."""
    ov, _ = _ov(S, c, tool)
    if ov:
        if note:
            L.note_copied(S, tool, f"scene:{c['beat']}:{tool}")
        return ov, "override"
    ch = L.snapshot(S)
    if not ch:
        raise Bad("Choose a look in the Look step first: it is part of every prompt.")
    b = L.build(ch["look"], tool, c["text"], S.get("render").aspect, S.shared, c["beat"])
    if note:
        L.note_copied(S, tool, f"scene:{c['beat']}:{tool}")
    return b["clipboard"], "look"


def op_prompt(S, a):
    """The visible parts of a beat's prompt (look + beat text). The hidden preamble stays on the server (R13): copy returns it for the clipboard only."""
    beat, tool = int(a.get("beat") or 0), _tool(a)
    cs, c = _row(S, beat)
    ov, ost = _ov(S, c, tool)
    if ov:
        return {"ok": True, "chosen": bool(L.snapshot(S)), "tool": tool, "override": ov, "override_stale": ost, "segments": [], "hidden_lines": 0}
    ch = L.snapshot(S)
    if not ch:
        return {"ok": True, "chosen": False, "tool": tool}
    b = L.build(ch["look"], tool, c["text"], S.get("render").aspect, S.shared, beat)
    return {"ok": True, "chosen": True, "tool": tool, "segments": [x for x in b["segments"] if x["kind"] != "hidden"], "hidden_lines": b["hidden_lines"], "look": ch.get("name") or "", "override": ""}


def op_copy(S, a):
    beat, tool = int(a.get("beat") or 0), _tool(a)
    cs, c = _row(S, beat)
    text, kind = _clip(S, c, tool)
    _set_prefs(S, tool=tool)
    return {"ok": True, "text": text, "kind": kind, "beat": beat, "stale_beats": sorted(_stale(S, tool)), "sig": _sig(S)}


def op_copy_many(S, a):
    """One clipboard text, numbered, in beat order: for the beats that still need media ('missing') or whose copy used an older look ('stale')."""
    tool, which = _tool(a), a.get("which") if a.get("which") in ("missing", "stale") else "missing"
    cs, err = MC.cards(S)
    if err:
        raise Bad(err.text)
    if which == "stale":
        st = _stale(S, tool)
        pick = [c for c in cs if c["beat"] in st]
    else:
        pick = [c for c in cs if c["state"] == MC.NEEDS]
    if not pick:
        raise Bad("No beats to copy prompts for." if which == "missing" else "No copied prompt is out of date.")
    parts, n_ov = [], 0
    for k, c in enumerate(pick, 1):
        t, kind = _clip(S, c, tool)
        n_ov += kind == "override"
        parts.append(f"{k}. Beat {c['beat']}\n{t}")
    what = "video clip" if tool == "video" else "image"
    head = f"Make one {what} for each numbered prompt below, in this order ({len(pick)} in all)."
    _set_prefs(S, tool=tool)
    return {"ok": True, "text": head + "\n\n" + "\n\n".join(parts), "n": len(pick), "beats": [c["beat"] for c in pick], "overrides": n_ov, "stale_beats": sorted(_stale(S, tool)), "sig": _sig(S)}


def set_overrides(S, items):
    """Store own prompts: items = [(beat, tool, text-or-None)]; None removes. ONE atomic write (also used by the Prompt builder paste-in). Returns [{beat, tool, prev}] (the old values) so the caller can offer Undo."""
    cs, err = MC.cards(S)
    if err:
        raise Bad(err.text)
    by = {c["beat"]: c for c in cs}
    prev = []
    with store.UI_LK:
        d = _prefs(S)
        o = dict(d.get("overrides")) if isinstance(d.get("overrides"), dict) else {}
        for beat, tool, text in items:
            if beat not in by:
                raise Bad(f"the script has no beat {beat}")
            k = f"{beat}:{tool}"
            prev.append({"beat": beat, "tool": tool, "prev": o.get(k)})
            if text is None:
                o.pop(k, None)
            else:
                o[k] = {"text": text, "sha": _tsha(by[beat])}
        store.atomic_write_json(os.path.join(S.dir, PREFS), dict(d, overrides=o))
    S._enq(PREFS)
    return prev


def op_override(S, a):
    beat, tool = int(a.get("beat") or 0), _tool(a)
    _row(S, beat)
    set_overrides(S, [(beat, tool, check_override(a.get("text")))])
    return _changed(S, beat, U.Msg("ok", f"Beat {beat}: your own prompt is used."))


def op_override_clear(S, a):
    beat, tool = int(a.get("beat") or 0), _tool(a)
    _row(S, beat)
    with store.UI_LK:
        d = _prefs(S)
        o = d.get("overrides") if isinstance(d.get("overrides"), dict) else {}
        if o.pop(f"{beat}:{tool}", None) is not None:
            store.atomic_write_json(os.path.join(S.dir, PREFS), dict(d, overrides=o))
            S._enq(PREFS)
    return _changed(S, beat, U.Msg("ok", f"Beat {beat}: back to the built prompt."))


def op_tool(S, a):
    _set_prefs(S, tool=_tool(a))
    return {"ok": True}


# ------------------------------------------------------------------ upload many, auto-assign (USER 2026-12-07)
MANY_MAX = 200
_NUM = re.compile(r"^\s*(?:beat[\s_-]*)?0*(\d{1,4})(?!\d)", re.I)


def file_number(name):
    """03_arches.jpg -> 3; 'Beat 12 - x.png' -> 12; IMG_2041.jpg / pasted-17.png -> 0 (no leading number)."""
    m = _NUM.match(os.path.basename(str(name or "")))
    return int(m.group(1)) if m else 0


def _validate_file(real):
    """Reason string when the file cannot be used (too big, unreadable, hostile, audio only, over a limit), else ''."""
    try:
        size = os.path.getsize(real)
        if not size:
            return "the file is empty"
        if size > M.MAX_BYTES:
            return f"the file is {size / 1e6:.0f} MB, the limit is {M.MAX_BYTES // 1024 // 1024} MB"
        M.check_limits(M.probe(real), size)
    except M.MediaError as e:
        return str(e)
    except OSError as e:
        return f"the file cannot be read ({e.strerror or e})"
    return ""


def assign(cs, files):
    """Pure rule. cs = beat cards, files = [{"name", "ok": bool, "reason"}] in DROP order -> [{"i", "beat" (0 = skipped), "how" ('number' | 'order' | ''), "skip"}].
    A number in the file name picks that beat; the rest fill the beats that still need media, in drop order. A beat that already shows something is never overwritten."""
    n_beats = len(cs)
    by = {c["beat"]: c for c in cs}
    rows = [{"i": i, "beat": 0, "how": "", "skip": f.get("reason") or "" if not f.get("ok", True) else ""} for i, f in enumerate(files)]
    taken = {}
    for i, f in enumerate(files):                                                          # pass 1: numbered files reserve their beat, first come first served
        if rows[i]["skip"]:
            continue
        k = file_number(f.get("name"))
        if not (1 <= k <= n_beats):
            continue
        c = by[k]
        if c["state"] != MC.NEEDS:
            rows[i]["skip"] = f"beat {k} already has " + ("media" if c["kind"] == "media" else f"a {c['kind']}" if c["kind"] in ("card", "diagram") else "something") + " (never replaced here)"
        elif k in taken:
            rows[i]["skip"] = f"beat {k} is already taken by {files[taken[k]].get('name')}"
        else:
            taken[k] = i
            rows[i].update(beat=k, how="number")
    free = [c["beat"] for c in cs if c["state"] == MC.NEEDS and c["beat"] not in taken]
    for i, f in enumerate(files):                                                          # pass 2: everything else fills the free beats in drop order
        if rows[i]["skip"] or rows[i]["beat"]:
            continue
        if free:
            rows[i].update(beat=free.pop(0), how="order")
        else:
            rows[i]["skip"] = "no beat is left that needs media"
    return rows


def op_many_plan(S, a):
    """Preview only: nothing is attached. a.files = [{path, name}] (already uploaded by the page)."""
    fl = a.get("files")
    if not isinstance(fl, list) or not fl:
        raise Bad("Choose or drop the files first.")
    if len(fl) > MANY_MAX:
        raise Bad(f"{len(fl)} files at once is too many: the limit is {MANY_MAX}.")
    cs, err = MC.cards(S)
    if err:
        raise Bad(err.text)
    have = {}
    for c in cs:
        if c["media"]:
            have.setdefault(c["media"]["sha8"], c["beat"])
    files, reals = [], []
    for f in fl:
        name = os.path.basename(str((f or {}).get("name") or "")) or "file"
        pre = str((f or {}).get("reason") or "")[:200]                 # the page refused it before uploading (too big, empty, not a picture or clip)
        real = None if pre else MA.safe_upload((f or {}).get("path"))
        reason = pre or ("that upload was not found: drop the file again" if real is None else _validate_file(real))
        files.append({"name": name, "ok": not reason, "reason": reason})
        reals.append(real)
    rows = assign(cs, files)
    for r, f, real in zip(rows, files, reals):
        r["name"], r["path"] = f["name"], (f_path(fl, r["i"]) if real else "")
        r["size"] = os.path.getsize(real) if real and os.path.exists(real) else 0
        r["dup_of"] = 0
        if r["beat"] and real:
            try:
                r["dup_of"] = have.get(_sha8(real), 0)
            except OSError:
                pass
    return {"ok": True, "rows": rows, "n_ok": sum(1 for r in rows if r["beat"]), "n_skip": sum(1 for r in rows if not r["beat"]), "origins": [o for o in ORIGINS if o[0] != "other"], "ptypes": PTYPES}


def f_path(fl, i):
    return str((fl[i] or {}).get("path") or "")


def op_many_apply(S, a):
    """The user confirmed the preview. Re-checks every row against the CURRENT state (a beat that got something meanwhile is skipped, never overwritten)."""
    rows = a.get("rows")
    if not isinstance(rows, list) or not rows:
        raise Bad("Nothing to add.")
    origin, ptype = a.get("origin") or "", a.get("ptype") or ""
    if origin and origin not in dict(ORIGINS) or origin == "other":
        raise Bad("Unknown source for the batch.")
    if ptype and ptype not in dict(PTYPES):
        raise Bad("Unknown picture type for the batch.")
    cs, err = MC.cards(S)
    if err:
        raise Bad(err.text)
    state = {c["beat"]: c["state"] for c in cs}
    added, skipped, ids = [], [], []
    stop = False
    for r in rows[:MANY_MAX]:
        beat, name = int((r or {}).get("beat") or 0), os.path.basename(str((r or {}).get("name") or "")) or "file"
        real = MA.safe_upload((r or {}).get("path"))
        if stop:
            skipped.append({"name": name, "reason": "not tried: an earlier file could not be saved"})
            continue
        if real is None:
            skipped.append({"name": name, "reason": "that upload was not found"})
            continue
        if state.get(beat) != MC.NEEDS:
            skipped.append({"name": name, "reason": f"beat {beat} no longer needs media (never replaced here)"})
            continue
        fields = {}
        if origin:
            fields["origin"] = origin
        if ptype:
            fields["ai_class"] = ptype
        try:
            e = S.attach_media(beat, real, replace=False, orig_name=name, **fields)
            if ptype == "photoreal":
                S.media().update(e["id"], label=M.default_label(e["kind"], "photoreal"))
        except (M.MediaError, ValueError) as ex:
            skipped.append({"name": name, "reason": str(ex)})
            continue
        except OSError as ex:                                   # disk full / read-only: say so, add nothing more, keep what already went in (the reply lists both)
            skipped.append({"name": name, "reason": f"Not saved: {U.from_exception(ex).text}"})
            stop = True
            continue
        state[beat] = MC.READY
        added.append({"beat": beat, "name": name, "id": e["id"]})
        ids.append(e["id"])
    cs2, _ = MC.cards(S)
    out = {"ok": True, "added": added, "skipped": skipped, "counts": counts(cs2), "next": next_needing(cs2), "sig": _sig(S), "beats": [beat_json(S, c, _dups(cs2), _stale(S)) for c in cs2 if c["beat"] in {x["beat"] for x in added}]}
    out["undo"] = {"beats": [x["beat"] for x in added], "ids": ids} if added else None
    return out


def op_many_undo(S, a):
    """Undo of one upload-many: the beats it filled go back to 'needs media' and their files are deleted (only the ids the batch created, only while still on those beats)."""
    beats, ids = [int(b) for b in (a.get("beats") or [])[:MANY_MAX]], {m for m in (a.get("ids") or [])[:MANY_MAX] if isinstance(m, str)}
    n = 0
    for b in beats:
        mid = _plan_media(S, b)
        if mid in ids:
            S.clear_beat(b)
            S.drop_media_if_unused(mid)
            n += 1
    cs, _ = MC.cards(S)
    return {"ok": True, "undone": n, "counts": counts(cs), "next": next_needing(cs), "sig": _sig(S)}


# ------------------------------------------------------------------ card and diagram makers (the small drawers; sessions 10 / 11 replace them with the full editors: one function each)
def _make(S, beat, a, run, word):
    cs, c = _row(S, beat)
    old = _plan_media(S, beat)
    if old and a.get("mode") != "replace":
        return {"ok": True, "need_choice": True, "beat": beat, "can_keep": False, "next": 0}
    m = run()
    if m.level == "error":
        return _fail(m.text)
    if old:
        _note_pending(S, [old])
    return _changed(S, beat, U.Msg("ok", f"Beat {beat}: {word} set."), undo={"beat": beat, "old": old, "new": None} if old else None)


def make_card(S, beat, a):
    return _make(S, beat, a, lambda: MC.use_card(S, beat, str(a.get("title") or ""), str(a.get("text") or "")), "title card")


def make_card_doc(S, beat, a):
    """The full Card editor's maker (v3-10): a layered card on the beat. Same replace / undo rules as the small drawer."""
    return _make(S, beat, a, lambda: MC.use_card_doc(S, beat, a.get("doc")), "card")


def make_diagram(S, beat, a):
    return _make(S, beat, a, lambda: MC.use_diagram(S, beat, str(a.get("text") or "")), "diagram")


def make_diagram_doc(S, beat, a):
    """The full Diagram editor's maker (v3-11): a nodes/links diagram on the beat. Same replace / undo rules as the small drawer."""
    return _make(S, beat, a, lambda: MC.use_diagram_doc(S, beat, a.get("doc")), "diagram")


def op_make_card(S, a):
    title = str(a.get("title") or "").strip()
    if not title:
        raise Bad("A card needs a title.")
    return make_card(S, int(a.get("beat") or 0), a)


def op_make_diagram(S, a):
    if not str(a.get("text") or "").strip():
        raise Bad("Paste or write the diagram first.")
    return make_diagram(S, int(a.get("beat") or 0), a)


def op_diagram_ai(S, a):
    from . import diagram_schema as DS
    return {"ok": True, "text": DS.instructions()}


def op_diagram_example(S, a):
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams", "slope.json")
    with open(p, encoding="utf-8") as f:
        return {"ok": True, "text": json.dumps(json.load(f), indent=1)}


OPS = {"drop": op_drop, "use_existing": op_use_existing, "library": op_library, "use_library": op_use_library, "undo": op_undo, "purge": op_purge, "remove": op_remove, "tag": op_tag, "lower_third": op_lower_third, "ptype": op_ptype,
       "source": op_source, "adjust": op_adjust, "prompt": op_prompt, "copy": op_copy, "copy_many": op_copy_many, "override": op_override, "override_clear": op_override_clear, "tool": op_tool,
       "many_plan": op_many_plan, "many_apply": op_many_apply, "many_undo": op_many_undo, "make_card": op_make_card, "make_diagram": op_make_diagram, "diagram_example": op_diagram_example, "diagram_ai": op_diagram_ai,
       "delete_unused": op_delete_unused, "quick": op_quick}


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
