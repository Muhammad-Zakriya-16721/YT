"""Diagram editor backend (v3-11, no Gradio): one act() for static/diagram_page.js. The page keeps the document (nodes + links + reveal, studio/diagram_doc.py); this server owns validation, the compiled
element spec, and EVERY pixel: the canvas shows PNGs from diagram.render_frame (the renderer Render uses), so the editor cannot drift from the video. Designs: diagram_designs (styles/diagrams, queued for
Drive). Done goes through scenes_api.make_diagram_doc (same replace / undo rules as every maker)."""
import base64
import io
import json
import os
import time

from . import cards, diagram, diagram_designs as DS, diagram_doc as DD, diagram_schema as SC, library as LIB, looks as L, media_ctl as MC, render, scenes_api as SA, store

DRAFTS = os.path.join("visual", "diagram_drafts")
PREVIEW_W = 960
MAX_FRAMES = 150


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


def _draft_path(S, beat):
    return store.safe_join(os.path.join(S.dir, DRAFTS), f"beat{int(beat)}.json")


def _read_draft(S, beat):
    try:
        with open(_draft_path(S, beat), encoding="utf-8") as f:
            d = json.load(f)
        doc, _e = DD.validate(d.get("doc"), strict=False)
        return {"doc": doc, "ts": d.get("ts", 0)} if doc else None
    except (OSError, ValueError, AttributeError):
        return None


def _frame(S):
    try:
        return render.frame_size(S.get("render"))
    except Exception:
        return (1920, 1080)


def _png_url(im, fmt="PNG"):
    b = io.BytesIO()
    im.save(b, fmt, **({"quality": 82} if fmt == "JPEG" else {}))
    return f"data:image/{fmt.lower()};base64," + base64.b64encode(b.getvalue()).decode()


def _lints(doc, spec, warns):
    """Chips for the editor: limits, contrast of colours against the background, the pre-Done warnings (safe-zone corners, small text at 480p), plus the renderer's own warnings."""
    out = list(warns) + DD.precheck(doc, spec)[1]
    n, l = DD.counts(doc)
    els = len(spec["elements"]) if spec else 0
    if els >= SC.MAX_ELEMENTS * 0.85:
        out.append(f"{els} of {SC.MAX_ELEMENTS} drawn parts are used: a few more links or labels and the diagram is too big")
    if spec and len(spec["steps"]) >= SC.MAX_STEPS * 0.85:
        out.append(f"{len(spec['steps'])} of {SC.MAX_STEPS} reveal steps are used")
    bg = SC.PALETTE.get(doc["background"], doc["background"])
    for nd in doc["nodes"]:
        c = SC.PALETTE.get(nd["color"], nd["color"])
        if nd["text"] and cards.ratio(c, bg) < 3:
            out.append(f"'{nd['id']}': its colour is hard to read on the background (contrast {cards.ratio(c, bg):.1f}, aim for 3 or more)")
        x, y, w, h = DD.box(nd)
        if x < 0 or y < 0 or x + w > SC.CW or y + h > SC.CH:
            out.append(f"'{nd['id']}' reaches outside the canvas")
    return out


def _notes(raw, doc):
    if DD.looks_old(raw) and doc is not None:
        n = len((doc.get("imported") or {}).get("elements") or [])
        return [f"This diagram is in the old element format. It was imported as it is ({n} elements, same timing); add nodes and links on top. The imported part is not editable here."]
    return []


def _starts(S, pal):
    out = {k: DD.starting_point(k) for k in DD.STARTS}
    out.update(DD.library_starts())
    return {k: DD.recolour(v, pal)[0] for k, v in out.items()}


def _check(S, doc_raw, strict, t=None, png=True):
    doc, errs = DD.validate(doc_raw, strict=False)
    if doc is None:
        return {"ok": True, "valid": False, "doc": None, "errors": errs, "warnings": [], "notes": []}
    res = {"ok": True, "doc": doc, "errors": errs, "warnings": [], "valid": False, "notes": _notes(doc_raw, doc)}
    if errs:
        return res
    spec, cerrs, warns = DD.compile_checked(doc)
    if spec is None:
        res["errors"] = [{"path": "", "msg": m, "id": ""} for m in cerrs]
        return res
    res.update(valid=True, duration=spec["duration"], warnings=_lints(doc, spec, warns), routes={e["id"]: e["points"] for e in spec["elements"] if e["type"] == "polyline" and e["id"] in {k["id"] for k in doc["links"]}},
               counts={"nodes": len(doc["nodes"]), "links": len(doc["links"])})
    if png:
        d, _e, _w = diagram.validate(spec)
        tt = spec["duration"] if t is None else float(t)
        res["png"] = _png_url(diagram.render_frame(d, tt, PREVIEW_W, PREVIEW_W * 9 // 16, ss=1))
    return res


def op_open(S, a):
    _need(S)
    beat = int(a.get("beat") or 0)
    b = _beat(S, beat)
    cs, err = MC.cards(S)
    row = next((c for c in (cs or []) if c["beat"] == beat), None)
    pal, look_name = _palette(S)
    src, doc, legacy = "starting", None, False
    if row and row["kind"] == "diagram" and row.get("diagram"):
        if row.get("diagram_doc"):
            doc, src = row["diagram_doc"], "diagram"
        else:                                           # made with the old drawer: its element spec opens through the import path, nothing is lost
            doc, _e = DD.from_elements(row["diagram"])
            if doc is not None:
                src, legacy = "imported", True
    if doc is None:
        doc = DD.recolour(DD.starting_point("flow"), pal)[0]
    designs, bad = DS.list_designs(S)
    design_edit = None
    if a.get("design"):                                                  # v3-14: the Styles page edits a saved design here: the PURE design document, no draft, the beat is never touched
        hit = next((s for s in designs if s["id"] == a.get("design")), None)
        if hit is None:
            raise Bad("That design is not there any more. Reload the Styles page.")
        doc, src, legacy, design_edit = hit["doc"], "design", False, {"id": hit["id"], "name": hit["name"]}
    W, H = _frame(S)
    return {"ok": True, "beat": {"n": beat, "text": b.text, "est_s": b.est_s}, "doc": doc, "source": src, "legacy": legacy, "design_edit": design_edit, "draft": None if design_edit else _read_draft(S, beat), "frame": {"w": W, "h": H, "aspect": "9:16" if H > W else "16:9"},
            "palette": {"colours": pal, "look": look_name, "names": SC.PALETTE}, "designs": [{"id": s["id"], "name": s["name"], "doc": s["doc"]} for s in designs], "bad_designs": bad,
            "starts": _starts(S, pal), "pending": DS.pending(S), "limits": {"nodes": DD.MAX_NODES, "links": DD.MAX_LINKS, "elements": SC.MAX_ELEMENTS, "steps": SC.MAX_STEPS}, "kinds": list(DD.KINDS),
            "sizes": DD.SIZE, "canvas": [SC.CW, SC.CH], "now": time.time(), "check": _check(S, doc, False)}


def op_recolour(S, a):
    doc, errs = DD.validate(a.get("doc"), strict=False)
    if doc is None:
        raise Bad(errs[0]["msg"])
    pal, name = _palette(S)
    new, changed = DD.recolour(doc, pal)
    if not changed:
        return {"ok": True, "changed": False, "doc": doc, "why": "The look has no pair of colours that read well together, or the diagram already uses them." if pal else "This video has no look yet: choose one on the Look page."}
    return {"ok": True, "changed": True, "doc": new, "look": name}


def op_order(S, a):
    """Reveal order = the order the beat's narration mentions things (nodes by their text), links as soon as both ends are shown."""
    doc, errs = DD.validate(a.get("doc"), strict=False)
    if doc is None:
        raise Bad(errs[0]["msg"])
    b = _beat(S, int(a.get("beat") or 0))
    new, n = DD.order_by_text(doc, b.text)
    return {"ok": True, "doc": new, "mentioned": n, "nodes": len(doc["nodes"])}


def op_check(S, a):
    return _check(S, a.get("doc"), bool(a.get("strict", True)), a.get("t"), png=a.get("png", True))


def op_frames(S, a):
    """The reveal as a short run of JPEG frames (10 per second, fewer for a long diagram) drawn by the real renderer: Space plays them."""
    doc, errs = DD.validate(a.get("doc"))
    if doc is None:
        raise Bad("Fix the red items first: " + errs[0]["msg"])
    spec, cerrs, _w = DD.compile_checked(doc)
    if spec is None:
        raise Bad("The diagram cannot be drawn: " + cerrs[0])
    d, _e, _w = diagram.validate(spec)
    fps = min(10.0, MAX_FRAMES / spec["duration"])
    n = max(2, int(spec["duration"] * fps) + 1)
    st = diagram.states
    frames = [_png_url(diagram.render_frame(d, min(spec["duration"], i / fps), PREVIEW_W, PREVIEW_W * 9 // 16, ss=1), "JPEG") for i in range(n)]
    return {"ok": True, "frames": frames, "fps": fps, "duration": spec["duration"]}


def op_layout(S, a):
    doc, errs = DD.validate(a.get("doc"), strict=False)
    if doc is None:
        raise Bad(errs[0]["msg"])
    return {"ok": True, "doc": DD.layout_all(doc) if a.get("all") else DD.auto_layout(doc)}


def op_fit(S, a):
    """Reveal step so the reveal finishes about 1.5 s before the beat's narration ends (the last 1.5 s stay still, as the AI instructions ask)."""
    doc, errs = DD.validate(a.get("doc"), strict=False)
    if doc is None:
        raise Bad(errs[0]["msg"])
    b = _beat(S, int(a.get("beat") or 0))
    n = max(1, len(doc["reveal"]))
    step = round(max(0.2, min(5.0, (b.est_s - 1.5) / n)), 2)
    return {"ok": True, "step": step, "est_s": b.est_s}


def op_draft(S, a):
    _need(S)
    beat = int(a.get("beat") or 0)
    doc, errs = DD.validate(a.get("doc"), strict=False)
    if doc is None:
        raise Bad("The draft is not a diagram.")
    try:
        store.atomic_write_json(_draft_path(S, beat), {"doc": doc, "ts": time.time()})
    except OSError as e:
        raise Bad("Not saved: " + (e.strerror or str(e)))
    S._enq(os.path.join(DRAFTS, f"beat{beat}.json").replace(os.sep, "/"))
    return {"ok": True, "ts": time.time(), "pending": DS.pending(S)}


def op_draft_clear(S, a):
    _need(S)
    try:
        os.unlink(_draft_path(S, int(a.get("beat") or 0)))
    except OSError:
        pass
    return {"ok": True}


def op_done(S, a):
    _need(S)
    beat = int(a.get("beat") or 0)
    doc, errs = DD.validate(a.get("doc"))
    if doc is None:
        raise Bad("The diagram has a problem: " + errs[0]["path"] + ": " + errs[0]["msg"])
    errs2, warns = DD.precheck(doc)
    if errs2:
        raise Bad("The diagram cannot be drawn: " + errs2[0])
    if warns and not a.get("ack"):
        return {"ok": True, "need_ack": True, "warnings": warns}
    r = SA.make_diagram_doc(S, beat, {"doc": doc, "mode": a.get("mode")})
    if r.get("ok") and not r.get("need_choice"):
        op_draft_clear(S, {"beat": beat})
    return r


def op_png(S, a):
    _need(S)
    doc, errs = DD.validate(a.get("doc"))
    if doc is None:
        raise Bad("The diagram has a problem: " + errs[0]["path"] + ": " + errs[0]["msg"])
    spec, cerrs, _w = DD.compile_checked(doc)
    if spec is None:
        raise Bad("The diagram cannot be drawn: " + cerrs[0])
    W, H = _frame(S)
    w = int(a.get("w") or 0)
    if w:
        W, H = w, round(w * H / W)
    d, _e, _w = diagram.validate(spec, 1.3 if H > W else 1.0)
    out = os.path.join(S.dir, "visual", "frames", f"diagram-export-{int(a.get('beat') or 0)}.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    diagram.render_frame(d, spec["duration"], W, H).save(out)
    return {"ok": True, "path": out, "name": f"diagram-beat{int(a.get('beat') or 0)}.png", "w": W, "h": H}


def _design_list(S):
    ds, bad = DS.list_designs(S)
    return [{"id": s["id"], "name": s["name"], "doc": s["doc"]} for s in ds], bad


def op_design_save(S, a):
    try:
        sid = DS.save(S, a.get("doc"), a.get("name"), a.get("mode") or "new", a.get("id"))
    except DS.NameTaken as e:
        return {"ok": False, "name_taken": True, "id": e.sid, "error": str(e)}
    except ValueError as e:
        return {"ok": False, "error": str(e)}
    ds, bad = _design_list(S)
    return {"ok": True, "id": sid, "designs": ds, "bad_designs": bad, "pending": DS.pending(S)}


def op_ai(S, a):
    _need(S)
    b = _beat(S, int(a.get("beat") or 0))
    pal, _nm = _palette(S)
    title = (S.project or {}).get("title", "")
    ctx = [f"VIDEO TOPIC: {title}" if title else "", f"BEAT {b.id} TEXT (the diagram appears while this is said, about {b.est_s:.0f} s): {b.text}", f"LOOK PALETTE (use these colours): {', '.join(pal)}" if pal else ""]
    ex = json.dumps(DD.starting_point("siphon"), separators=(",", ":"))
    return {"ok": True, "text": "\n".join(x for x in ctx if x) + "\n\n" + DD.schema_text() + "\n\nEXAMPLE (valid):\n" + ex}


def op_dup_next(S, a):
    _need(S)
    beat = int(a.get("beat") or 0)
    cs, _ = MC.cards(S)
    nxt = next((c["beat"] for c in (cs or []) if c["beat"] > beat and c["kind"] == "none"), 0)
    if not nxt:
        return {"ok": False, "error": "No later beat is empty: every later beat already has a visual."}
    S.set_beat_diagram_doc(nxt, a.get("doc"))
    return {"ok": True, "beat": nxt}


OPS = {"open": op_open, "check": op_check, "frames": op_frames, "layout": op_layout, "fit": op_fit, "draft": op_draft, "draft_clear": op_draft_clear, "done": op_done, "png": op_png,
       "design_save": op_design_save, "recolour": op_recolour, "order": op_order, "ai": op_ai, "dup_next": op_dup_next}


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
