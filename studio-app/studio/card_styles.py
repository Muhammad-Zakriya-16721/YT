"""Saved card styles (v3-10): <root>/styles/cards/<id>.json, one layered card per file (studio/cards.py). Written LOCALLY first and queued for Drive through the storage layer's shared SyncQueue
(USER decision 2026-12-07: not straight into the shared folder like voices / looks), so the Saved chip can say how many files are still to copy. A name never overwrites silently:
save() refuses an existing name unless the caller says 'update' for that very id. Deleting is not built (the sync queue only copies; the Styles page owns management)."""
import json
import os

from . import cards, looks as L, store

MAX_STYLES = 200


class NameTaken(ValueError):
    def __init__(self, sid, name):
        super().__init__(f"A card style called \"{name}\" already exists.")
        self.sid, self.name = sid, name


def dir_of(S):
    return os.path.join(S.root, "styles", "cards")


def list_styles(S):
    """-> (styles [{id, name, doc, saved}], bad [file names]). One broken file never hides the others."""
    d, out, bad = dir_of(S), [], []
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not fn.endswith(".json") or fn.startswith("."):
            continue
        try:
            with open(os.path.join(d, fn), encoding="utf-8") as f:
                doc, _e, _n = cards.validate(json.load(f), strict=False)
            if doc is None:
                raise ValueError("not a card")
            out.append({"id": fn[:-5], "name": doc["name"] or fn[:-5], "doc": doc, "saved": os.path.getmtime(os.path.join(d, fn))})
        except (OSError, ValueError):
            bad.append(fn)
    out.sort(key=lambda x: (-x["saved"], x["name"].lower()))
    return out, bad


def used_counts(S):
    """{style id: number of cards (in videos on this machine) that came from it}. Reads each video's sections.json once."""
    out = {}
    for d in L.video_dirs(S.root) if os.path.isdir(os.path.join(S.root, "channels")) else []:
        try:
            with open(os.path.join(d, "sections.json"), encoding="utf-8") as f:
                recs = (json.load(f).get("visual_plan") or {}).get("beats") or []
        except (OSError, ValueError, AttributeError):
            continue
        for r in recs:
            sid = ((r.get("card") or {}).get("doc") or {}).get("style") if isinstance(r, dict) else None
            if sid:
                out[sid] = out.get(sid, 0) + 1
    return out


def find_name(S, name, styles=None):
    n = (name or "").strip().lower()
    for s in (styles if styles is not None else list_styles(S)[0]):
        if s["name"].strip().lower() == n:
            return s["id"]
    return None


def save(S, doc, name, mode="new", sid=None):
    """-> style id. mode 'new': a fresh file; refuses an existing name (NameTaken, so the page asks Update or another name). mode 'update': rewrites style `sid` (its name may change, but not to another style's name).
    The write is atomic and the file is queued for Drive; OSError (disk full, read-only) is raised as ValueError('Not saved: ...') so the Saved chip tells the truth."""
    name = (name or "").strip()[:60]
    if not name:
        raise ValueError("Give the style a name.")
    styles, _ = list_styles(S)
    hit = find_name(S, name, styles)
    if mode == "new":
        if hit:
            raise NameTaken(hit, name)
        if len(styles) >= MAX_STYLES:
            raise ValueError(f"At most {MAX_STYLES} card styles.")
        base, n = L.slug(name), 1
        sid = base
        while os.path.exists(os.path.join(dir_of(S), sid + ".json")):
            n += 1
            sid = f"{base}-{n}"
    else:
        if not sid or not any(s["id"] == sid for s in styles):
            raise ValueError("That style is not there any more: save it as a new style.")
        if hit and hit != sid:
            raise NameTaken(hit, name)
    clean, errs, _n = cards.validate({**doc, "name": name, "style": ""})
    if clean is None:
        raise ValueError("The card is not valid: " + errs[0]["path"] + ": " + errs[0]["msg"])
    if any(l["type"] == "image" for l in clean["layers"]):
        clean["layers"] = [l for l in clean["layers"] if l["type"] != "image"]    # a style is a look, never a picture of one video
    clean["style"] = sid
    try:
        store.atomic_write_json(store.safe_join(dir_of(S), sid + ".json"), clean)
    except OSError as e:
        raise ValueError("Not saved: " + (e.strerror or str(e)))
    q = S.hub.shared_queue() if getattr(S, "hub", None) is not None and getattr(S, "drive_root", None) else None
    if q is not None:
        q.enqueue(f"cards/{sid}.json")
    return sid


def pending(S):
    q = S.hub.shared_queue() if getattr(S, "hub", None) is not None and getattr(S, "drive_root", None) else None
    return len(q.pending) if q is not None else 0


def apply_style(target, style):
    """The style's look on another card: background and every non-image, non-text layer come from the style; the i-th text layer takes the i-th style text layer's look but keeps ITS OWN text; image layers stay."""
    st = [l for l in style["layers"] if l["type"] == "text"]
    out, k = [dict(style["layers"][0])], 0
    for l in target["layers"][1:]:
        if l["type"] == "text":
            src = st[min(k, len(st) - 1)] if st else None
            k += 1
            out.append({**src, "id": l["id"], "name": l["name"] or src["name"], "text": l["text"], "hidden": l["hidden"], "locked": l["locked"]} if src else l)
        elif l["type"] == "image":
            out.append(l)
    seen = {l["id"] for l in out}
    for l in style["layers"][1:]:
        if l["type"] not in ("text", "image"):
            out.append({**l, "id": l["id"] if l["id"] not in seen else l["id"] + "s"})
    return cards.validate({"layers": out, "animation": style["animation"], "style": style.get("style", ""), "name": target.get("name", "")})[0] or target
