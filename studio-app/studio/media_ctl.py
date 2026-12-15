"""Handlers for the beat cards (the main Visuals screen): plain data in, plain data out, no Gradio. Every function takes the Session; failures come back as ui_text.Msg
(never a raised exception), like visuals_ctl. The Gradio layer is media_ui.py."""
import json
import os

from . import media as M, prompts as PR, render, ui_text as U
from .visual import checks as K, state as st

# card states (word + glyph on the chip; never colour alone)
NEEDS, READY, WARN, BLOCKED = "needs media", "ready", "check", "blocked"
GLYPH = {NEEDS: "○", READY: "✔", WARN: "▲", BLOCKED: "✖"}
FITS = {"auto": "Auto", "fit": "Fit (whole picture)", "fill": "Fill (cover)"}
MODES = {"": "Default (hold / loop)", "hold": "Hold the last frame", "loop": "Loop", "slow": "Slow down"}
ORIGINS = {"": "choose...", "ai_chatgpt": "AI: ChatGPT", "ai_flow": "AI: Google Flow", "ai_local": "AI: made in the app (Wan2.1)", "own": "My own (photo / drawing)", "other": "Other source (licence note needed)"}
AI_CLASSES = {"": "choose...", "photoreal": "AI, photorealistic (could be mistaken for real)", "stylised": "AI, clearly stylised / illustration", "none": "Not AI"}
CLAIMS = {"": "None", "legend": "Legend", "disputed": "Disputed", "speculation": "Reconstruction", "documented": "Documented (no tag)"}


def fmt_time(s):
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def _guard(S, fn):
    try:
        if not S.dir:
            return None, U.no_video()
        return fn(), None
    except Exception as e:                                         # shown as a banner, never swallowed
        return None, U.from_exception(e)


def chip(state):
    return f"{GLYPH[state]} {state}"


# ------------------------------------------------------------------ the cards
def media_problem(S, e, rec_beat, est_s, frame):
    """(state, detail) of a beat that shows media entry e."""
    if e is None:
        return BLOCKED, "its media was removed: drop a file again"
    if not os.path.exists(os.path.join(S.dir, e["file"])):
        return BLOCKED, "the file is missing from the project: drop it again"
    if not e.get("origin") or not e.get("ai_class"):
        return BLOCKED, "say where it comes from and whether it is AI (Adjust)"
    if e["ai_class"] == "photoreal" and not (e.get("label") or "").strip() and e["id"] not in set(S.review().get("no_label", [])):
        return BLOCKED, "photoreal AI needs an on-screen label (Adjust), or tick 'no label'"
    notes = []
    p = e["probe"]
    if e["kind"] != "image" and p.get("duration") and p["duration"] + 0.05 < est_s:
        notes.append(f"clip {p['duration']:.1f} s, beat about {est_s:.1f} s: " + ("it plays again" if e["kind"] == "gif" else "the last frame holds"))
    if K.is_low_res({"width": p["display_w"], "height": p["display_h"]}, frame):
        notes.append(f"low resolution ({p['display_w']}x{p['display_h']}) for this video size")
    if p.get("hdr"):
        notes.append("HDR clip: colours are converted to normal (SDR)")
    return (WARN, "; ".join(notes)) if notes else (READY, "")


def cards(S, only_empty=False):
    """-> ([card dict per beat], Msg or None). A card: beat, paragraph, text, est_s, start_s, state, detail, kind (media | card | diagram | picture | none), media (registry entry or None),
    record fields (fit, in_s, mode, claim), card {title,text}, prompt."""
    def run():
        beats = S.beats()
        plan = S.sections.get("visual_plan")
        recs = {r.beat: r for r in plan.beats} if plan else {}
        bstate = S.beat_states()
        reg = S._media_by_id()
        prefs = S.media_prefs()
        frame = render.frame_size(S.get("render"))
        aspect = S.get("render").aspect
        out, t = [], 0.0
        for b in beats:
            r = recs.get(b.id)
            card = {"beat": b.id, "paragraph": b.paragraph, "text": b.text, "est_s": b.est_s, "start_s": round(t, 1), "media": None, "kind": "none", "fit": "auto", "in_s": 0.0,
                    "mode": "", "claim": "", "lower_third": None, "card": None, "diagram": None, "state": NEEDS, "detail": "", "stale": False,
                    "prompt": PR.build_prompt(prefs["tool"], b.text, prefs["look"], aspect, b.est_s if prefs["tool"] == "flow_video" else None)}
            t += b.est_s
            if r is not None:
                card["kind"], card["claim"] = r.show, r.claim or ""
                card["lower_third"] = r.lower_third.model_dump() if r.lower_third else None
                if r.show == "picture" and not r.picks:
                    card["kind"] = "none"                              # a draft placeholder, or an archive search that found nothing yet
                if r.sha != b.sha:
                    card.update(state=BLOCKED, stale=True, detail="the script text changed after this was set: check it, then 'Still fits'")
                elif r.show == "media":
                    e = reg.get(r.media_id)
                    card.update(media=e, fit=r.media_fit, in_s=r.media_in_s, mode=r.media_mode or "")
                    card["state"], card["detail"] = media_problem(S, e, b.id, b.est_s, frame)
                elif r.show in ("card", "diagram"):
                    card.update(state=READY, detail="drawn in the app" + (": a schematic, not a picture" if r.show == "diagram" else ""))
                    if r.show == "card":
                        card["card"] = {"title": r.card.title, "text": r.card.text, "doc": r.card.doc}
                    else:
                        card["diagram"] = r.diagram
                        card["diagram_doc"] = r.diagram_doc
                elif r.show == "picture" and r.picks:
                    s = bstate[b.id]
                    card.update(state=READY if s.state == st.OK else BLOCKED, detail="archive picture " + ", ".join(r.picks) if s.state == st.OK else s.detail)
            out.append(card)
        if only_empty:
            out = [c for c in out if c["state"] == NEEDS]
        return out
    r, err = _guard(S, run)
    return (r or []), err


def strip(S):
    """'n of N beats have media' (any finished visual counts: media, a card, a diagram, an archive picture)."""
    cs, err = cards(S)
    if err:
        return err.text
    n = sum(1 for c in cs if c["state"] != NEEDS)
    media = sum(1 for c in cs if c["kind"] == "media")
    return f"{media} of {len(cs)} beats have your media" + (f"  ·  {n} of {len(cs)} have some visual" if n != media else "") + (f"  ·  {sum(1 for c in cs if c['state'] == BLOCKED)} blocked" if any(c["state"] == BLOCKED for c in cs) else "")


# ------------------------------------------------------------------ previews
def preview_for(S, card):
    """(kind, path) to show on a card: ('image', poster), ('video', preview mp4), ('card'/'diagram', PNG of the drawn frame) or (None, None). Rebuilds missing derived files."""
    m = card.get("media")
    if m:
        try:
            S.media().ensure_derived(m["id"])
        except M.MediaError:
            return None, None
        if m["kind"] == "image":
            return "image", os.path.join(S.dir, m["poster"])
        return "video", os.path.join(S.dir, m["preview"])
    if card.get("card") or card.get("diagram"):
        p = drawn_frame(S, card)
        return ("card" if card.get("card") else "diagram"), p
    return None, None


def drawn_frame(S, card, height=360):
    """A PNG of the finished card / diagram (a representative frame: the final state, since the first frame of the animation is mostly empty). Cached by content in <video>/visual/frames/."""
    import hashlib
    from . import diagram, generated
    W, H = round(height * 16 / 9), height
    if S.get("render").aspect == "9:16":
        W, H = H, W
    gen = None
    if card.get("card"):
        from . import cards as cards_mod
        doc = card["card"].get("doc")
        gen = {"kind": "text_card", "title": card["card"]["title"], "text": card["card"]["text"]}
        if doc:
            reg = S._media_by_id()
            gen["card"], gen["card_media"] = doc, {m: reg[m]["abs"] for m in cards_mod.media_ids(doc) if m in reg}
    stamp = [[p, os.path.getmtime(p) if os.path.exists(p) else 0] for p in sorted((gen or {}).get("card_media", {}).values())]
    blob = json.dumps([gen, card.get("diagram"), W, H, stamp, "v2"], sort_keys=True)
    path = os.path.join(S.dir, "visual", "frames", hashlib.sha1(blob.encode()).hexdigest()[:16] + ".png")
    if os.path.exists(path):
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if card.get("card"):
        im = generated.frame(gen, 1.0, W, H)
    else:
        d, errs, _ = diagram.validate(card["diagram"], 1.3 if H > W else 1.0)
        if errs:
            raise ValueError("diagram: " + "; ".join(errs[:4]))
        im = diagram.render_frame(d, float(card["diagram"].get("duration", 4.0)), W, H)
    im.save(path)
    return path


# ------------------------------------------------------------------ actions (each returns a Msg)
def drop_file(S, beat, path, name=None):
    """A file was dropped on a card: copy it into the project NOW, validate, attach. Origin / AI class are asked for afterwards (Adjust); the beat stays 'blocked' until they are set."""
    if not path:
        return U.Msg("info", "")
    _, err = _guard(S, lambda: S.attach_media(beat, path, orig_name=name or os.path.basename(path)))
    if err:
        return err
    e = S.media().items()[-1]
    return U.Msg("ok", f"Beat {beat}: {e['kind']} added ({e['probe']['display_w']}x{e['probe']['display_h']}" + (f", {e['probe']['duration']:.1f} s" if e["kind"] != "image" else "") + ")."
                 + (" " + M.hdr_note(e["probe"]) + "." if e["probe"].get("hdr") else ""), "Open Adjust and say where it comes from and whether it is AI.")


def remove(S, beat):
    _, err = _guard(S, lambda: S.remove_beat_media(beat))
    return err or U.Msg("info", f"Beat {beat}: visual removed.")


def _show(S, beat):
    plan = S.sections.get("visual_plan")
    return next((r.show for r in (plan.beats if plan else []) if r.beat == beat), None)


def adjust(S, beat, fit, in_s, mode, claim):
    """Fit / in-point / if-shorter mode (media beats only) and the claim tag (any beat)."""
    def run():
        if _show(S, beat) == "media":
            S.adjust_beat(beat, media_fit=fit or "auto", media_in_s=float(in_s or 0), media_mode=mode or None, claim=claim or None)
        else:
            S.adjust_beat(beat, claim=claim or None)
    _, err = _guard(S, run)
    return err or U.Msg("ok", f"Beat {beat}: settings saved.")


def set_meta(S, media_id, origin, ai_class, label, tool_note, licence_note, no_label):
    """Where the media comes from, whether it is AI, its on-screen label, notes, and the explicit 'no label' tick."""
    def run():
        S.media().update(media_id, origin=origin or None, ai_class=ai_class or None, label=label, tool_note=tool_note, licence_note=licence_note)
        S.set_no_label(media_id, bool(no_label))
    _, err = _guard(S, run)
    return err or U.Msg("ok", f"Saved.")


def default_label(S, media_id, ai_class):
    e = S.media().get(media_id)
    return M.default_label(e["kind"], ai_class or None) if e else ""


def use_card_doc(S, beat, doc):
    _, err = _guard(S, lambda: S.set_beat_card_doc(beat, doc))
    return err or U.Msg("ok", f"Beat {beat}: card set.")


def use_diagram_doc(S, beat, doc):
    _, err = _guard(S, lambda: S.set_beat_diagram_doc(beat, doc))
    return err or U.Msg("ok", f"Beat {beat}: diagram set.")


def use_card(S, beat, title, text):
    _, err = _guard(S, lambda: S.set_beat_card(beat, (title or "").strip(), (text or "").strip()))
    return err or U.Msg("ok", f"Beat {beat}: title card set.")


def use_diagram(S, beat, text):
    def run():
        try:
            d = json.loads(text)
        except ValueError as e:
            raise ValueError(f"the diagram is not valid JSON ({e.msg} at line {e.lineno})")
        S.set_beat_diagram(beat, d)
    _, err = _guard(S, run)
    return err or U.Msg("ok", f"Beat {beat}: diagram set.")


def confirm(S, beat):
    _, err = _guard(S, lambda: S.confirm_beat(beat))
    return err or U.Msg("ok", f"Beat {beat}: confirmed.")


def save_prefs(S, tool, look):
    r, err = _guard(S, lambda: S.set_media_prefs(tool=tool, look=look))
    return err


def all_prompts(S):
    text, err = _guard(S, S.prompts_packet)
    return (text or ""), err
