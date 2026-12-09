"""Card editor backend (v3-10, no Gradio): one act() for static/card_page.js. The page keeps the drawing state; the server owns validation (cards.validate), the finished PNG (cards.render, the SAME
renderer Render uses), saved styles (card_styles: local first, queued for Drive), the draft autosave and the hand-off to the beat (scenes_api.make_card_doc: same replace / undo rules as every maker)."""
import json
import os
import time

from . import card_styles as CS, cards, library as LIB, looks as L, media_ctl as MC, render, scenes_api as SA, store

DRAFTS = os.path.join("visual", "card_drafts")


class Bad(ValueError):
    pass


def _need(S):
    if not S.dir:
        raise Bad("Open or create a video first.")


def _beat(S, n):
    b = next((x for x in S.beats() if x.id == n), None)
    if b is None:
        raise Bad(f"The script has no beat {n}.")
    return b


def _palette(S):
    try:
        r = L.read_video(S.dir)
        ch = None if r["damaged"] else r["data"].get("chosen")
        if ch and ch.get("look"):
            return ch["look"].get("palette") or [], ch["look"].get("name", "")
    except Exception:
        pass
    return [], ""


def _media(S):
    out = []
    for e in S.media().items():
        if e.get("kind") != "image":
            continue
        out.append({"id": e["id"], "name": e.get("label") or e.get("orig_name") or e["id"], "path": os.path.join(S.dir, e.get("poster") or e["file"]), "full": os.path.join(S.dir, e["file"])})
    return out


def _draft_path(S, beat):
    return store.safe_join(os.path.join(S.dir, DRAFTS), f"beat{int(beat)}.json")


def _read_draft(S, beat):
    try:
        with open(_draft_path(S, beat), encoding="utf-8") as f:
            d = json.load(f)
        doc, _e, _n = cards.validate(d.get("doc"), strict=False)
        return {"doc": doc, "ts": d.get("ts", 0)} if doc else None
    except (OSError, ValueError, AttributeError):
        return None


def _frame(S):
    try:
        return render.frame_size(S.get("render"))
    except Exception:
        return (1920, 1080)


def op_open(S, a):
    _need(S)
    beat = int(a.get("beat") or 0)
    b = _beat(S, beat)
    cs, err = MC.cards(S)
    row = next((c for c in (cs or []) if c["beat"] == beat), None)
    pal, look_name = _palette(S)
    src, doc = "starting", None
    if row and row["kind"] == "card" and row.get("card"):
        c = row["card"]
        doc = c.get("doc") or cards.from_title_text(c["title"], c["text"])
        src = "card" if c.get("doc") else "legacy"
    if doc is None:
        doc = cards.starting_point("title", pal)
    W, H = _frame(S)
    styles, bad = CS.list_styles(S)
    style_edit = None
    if a.get("style"):                                                   # v3-14: the Styles page edits a saved style here: the PURE style document, no draft, the beat is never touched
        hit = next((s for s in styles if s["id"] == a.get("style")), None)
        if hit is None:
            raise Bad("That style is not there any more. Reload the Styles page.")
        doc, src, style_edit = hit["doc"], "style", {"id": hit["id"], "name": hit["name"]}
    used = CS.used_counts(S)
    present = {m["id"] for m in _media(S)}
    lib = []
    try:
        for it in LIB.list_items(S.shared, S.root, kind="image")["rows"][:48]:
            lib.append({"id": it["id"], "name": it.get("title") or it.get("name") or it["id"], "path": LIB.abs_path(S.shared, it["file"])})
    except Exception:
        lib = []
    strip = []
    for c in cs or []:
        if c["kind"] == "card" and c.get("card"):
            try:
                strip.append({"beat": c["beat"], "title": c["card"]["title"], "path": MC.drawn_frame(S, c)})
            except Exception:
                strip.append({"beat": c["beat"], "title": c["card"]["title"], "path": ""})
    return {"ok": True, "beat": {"n": beat, "text": b.text}, "doc": doc, "source": src, "style_edit": style_edit, "draft": None if style_edit else _read_draft(S, beat), "frame": {"w": W, "h": H, "aspect": "9:16" if H > W else "16:9"},
            "fonts": [{"face": f, "label": cards.FACE_LABELS[f], "path": os.path.join(render.FONTS_DIR, fn)} for f, fn in cards.FACES.items()], "icons": cards.ICONS,
            "palette": {"colours": pal, "look": look_name}, "styles": [{"id": s["id"], "name": s["name"], "doc": s["doc"], "used": used.get(s["id"], 0)} for s in styles], "bad_styles": bad,
            "cards": strip, "media": _media(S), "library": lib, "warnings": cards.warnings(doc, present), "pending": CS.pending(S), "safe": cards.SAFE_ZONES,
            "starts": {k: cards.starting_point(k, pal) for k in ("title", "quote", "chapter", "fact")}, "now": time.time()}


def op_check(S, a):
    present = {m["id"] for m in _media(S)} if S.dir else set()
    doc, errs, notes = cards.validate(a.get("doc"), strict=bool(a.get("strict", True)))
    return {"ok": True, "valid": doc is not None and not errs, "doc": doc, "errors": errs, "notes": notes, "warnings": cards.warnings(doc, present) if doc else []}


def op_draft(S, a):
    _need(S)
    beat = int(a.get("beat") or 0)
    doc, errs, _n = cards.validate(a.get("doc"), strict=False)
    if doc is None:
        raise Bad("The draft is not a card.")
    try:
        store.atomic_write_json(_draft_path(S, beat), {"doc": doc, "ts": time.time()})
    except OSError as e:
        raise Bad("Not saved: " + (e.strerror or str(e)))
    S._enq(os.path.join(DRAFTS, f"beat{beat}.json").replace(os.sep, "/"))
    return {"ok": True, "ts": time.time(), "pending": CS.pending(S)}


def op_draft_clear(S, a):
    _need(S)
    try:
        os.unlink(_draft_path(S, int(a.get("beat") or 0)))
    except OSError:
        pass
    return {"ok": True}


def _paths(S, doc):
    reg = S._media_by_id()
    return {m: reg[m]["abs"] for m in cards.media_ids(doc) if m in reg}


def op_done(S, a):
    """Use this card on the beat. Refuses an image layer whose picture is missing or not yet cleared (origin / AI class: the same rules as a beat that shows media)."""
    _need(S)
    beat = int(a.get("beat") or 0)
    doc, errs, _n = cards.validate(a.get("doc"))
    if doc is None:
        raise Bad("The card is not valid: " + errs[0]["path"] + ": " + errs[0]["msg"])
    reg = S._media_by_id()
    b = _beat(S, beat)
    for mid in cards.media_ids(doc):
        if mid not in reg:
            raise Bad(f"A picture on this card is not in this video any more ({mid}): choose another picture or delete the layer.")
        st, why = MC.media_problem(S, reg.get(mid), beat, b.est_s, render.frame_size(S.get("render")))
        if st == MC.BLOCKED:
            raise Bad(f"A picture on this card is not ready ({mid}): {why}")
    r = SA.make_card_doc(S, beat, {"doc": doc, "mode": a.get("mode")})
    if r.get("ok") and not r.get("need_choice"):
        op_draft_clear(S, {"beat": beat})
    return r


def op_png(S, a):
    """The finished card as a PNG file (download, Package thumbnail): the same renderer as Render, at the video's size (or `w` wide)."""
    _need(S)
    doc, errs, _n = cards.validate(a.get("doc"))
    if doc is None:
        raise Bad("The card is not valid: " + errs[0]["path"] + ": " + errs[0]["msg"])
    W, H = _frame(S)
    w = int(a.get("w") or 0)
    if w:
        W, H = w, round(w * H / W)
    out = os.path.join(S.dir, "visual", "frames", f"card-export-{int(a.get('beat') or 0)}.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cards.render(doc, W, H, None, _paths(S, doc)).save(out)
    return {"ok": True, "path": out, "name": f"card-beat{int(a.get('beat') or 0)}.png", "w": W, "h": H}


def op_style_save(S, a):
    doc = a.get("doc")
    try:
        sid = CS.save(S, doc, a.get("name"), a.get("mode") or "new", a.get("id"))
    except CS.NameTaken as e:
        return {"ok": False, "name_taken": True, "id": e.sid, "error": str(e)}
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    styles, _ = CS.list_styles(S)
    return {"ok": True, "id": sid, "styles": [{"id": s["id"], "name": s["name"], "doc": s["doc"], "used": CS.used_counts(S).get(s["id"], 0)} for s in styles], "pending": CS.pending(S)}


def op_ai(S, a):
    _need(S)
    b = _beat(S, int(a.get("beat") or 0))
    pal, nm = _palette(S)
    title = (S.project or {}).get("title", "")
    ctx = [f"VIDEO TOPIC: {title}" if title else "", f"BEAT {b.id} TEXT (the card appears while this is said): {b.text}", f"LOOK PALETTE (use these colours): {', '.join(pal)}" if pal else "", ""]
    return {"ok": True, "text": "\n".join(x for x in ctx if x is not None) + "\n" + cards.schema_text()}


def op_apply_all(S, a):
    """The style's look on every card of this video (texts stay). Returns the beats changed; one undo-less batch of visual_plan edits."""
    _need(S)
    style, _e, _n = cards.validate(a.get("doc"))
    if style is None:
        raise Bad("The style is not valid.")
    cs, _ = MC.cards(S)
    done, skipped = [], []
    for c in cs or []:
        if c["kind"] == "card" and c.get("card"):
            tgt = c["card"].get("doc") or cards.from_title_text(c["card"]["title"], c["card"]["text"])
            if int(a.get("except") or 0) == c["beat"]:
                continue
            try:
                S.set_beat_card_doc(c["beat"], CS.apply_style(tgt, style))
                done.append(c["beat"])
            except ValueError as e:                                       # e.g. a picture that was removed: that card keeps its old look, the rest go on
                skipped.append({"beat": c["beat"], "why": str(e)})
    return {"ok": True, "beats": done, "skipped": skipped}


def op_dup_next(S, a):
    """Copy this card to the next beat that has nothing yet."""
    _need(S)
    beat = int(a.get("beat") or 0)
    cs, _ = MC.cards(S)
    nxt = next((c["beat"] for c in (cs or []) if c["beat"] > beat and c["kind"] == "none"), 0)
    if not nxt:
        return {"ok": False, "error": "No later beat is empty: every later beat already has a visual."}
    S.set_beat_card_doc(nxt, a.get("doc"))
    return {"ok": True, "beat": nxt}


def op_library_use(S, a):
    """Bring a Library picture into this video's media (not onto a beat) so an image layer can use it."""
    _need(S)
    it = LIB.get(S.shared, a.get("id"))
    src = LIB.abs_path(S.shared, it["file"])
    e = S.import_media(src, orig_name=it["orig_name"], **LIB.origin_fields(it))
    return {"ok": True, "media": {"id": e["id"], "name": e.get("label") or e["id"], "path": os.path.join(S.dir, e.get("poster") or e["file"]), "full": os.path.join(S.dir, e["file"])}}


OPS = {"open": op_open, "check": op_check, "draft": op_draft, "draft_clear": op_draft_clear, "done": op_done, "png": op_png, "style_save": op_style_save, "ai": op_ai, "apply_all": op_apply_all,
       "dup_next": op_dup_next, "library_use": op_library_use}


def act(S, root, a):
    try:
        op = OPS.get(str((a or {}).get("op") or "open"))
        if op is None:
            raise Bad("Unknown action.")
        return op(S, a or {})
    except (Bad, ValueError, KeyError) as e:
        return {"ok": False, "error": str(e.args[0] if isinstance(e, KeyError) and e.args else e)}
    except Exception as e:                                                # shown, never swallowed
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
