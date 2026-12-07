"""Saved diagram designs (v3-11): <root>/styles/diagrams/<id>.json, one nodes/links document (studio/diagram_doc.py) per file; own namespace, NOT card styles. Same rules as card_styles:
written LOCALLY first, queued for Drive through the storage layer's shared SyncQueue (`diagrams/<id>.json`), atomic write, a name never overwrites silently (NameTaken), a broken file is listed
separately and never hides the others, no delete here (session 14 owns it with a tombstone)."""
import json
import os

from . import diagram_doc as DD, looks as L, store

MAX_DESIGNS = 200


class NameTaken(ValueError):
    def __init__(self, sid, name):
        super().__init__(f"A diagram design called \"{name}\" already exists.")
        self.sid, self.name = sid, name


def dir_of(S):
    return os.path.join(S.root, "styles", "diagrams")


def list_designs(S):
    """-> (designs [{id, name, doc, saved}], bad [file names])."""
    d, out, bad = dir_of(S), [], []
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not fn.endswith(".json") or fn.startswith("."):
            continue
        try:
            with open(os.path.join(d, fn), encoding="utf-8") as f:
                doc, errs = DD.validate(json.load(f), strict=False)
            if doc is None:
                raise ValueError("not a diagram")
            out.append({"id": fn[:-5], "name": doc["name"] or fn[:-5], "doc": doc, "saved": os.path.getmtime(os.path.join(d, fn))})
        except (OSError, ValueError):
            bad.append(fn)
    out.sort(key=lambda x: (-x["saved"], x["name"].lower()))
    return out, bad


def find_name(S, name, designs=None):
    n = (name or "").strip().lower()
    for s in (designs if designs is not None else list_designs(S)[0]):
        if s["name"].strip().lower() == n:
            return s["id"]
    return None


def _q(S):
    return S.hub.shared_queue() if getattr(S, "hub", None) is not None and getattr(S, "drive_root", None) else None


def save(S, doc, name, mode="new", sid=None):
    """-> design id. mode 'new' refuses an existing name (NameTaken); 'update' rewrites design `sid`. OSError -> ValueError('Not saved: ...')."""
    name = (name or "").strip()[:60]
    if not name:
        raise ValueError("Give the design a name.")
    designs, _ = list_designs(S)
    hit = find_name(S, name, designs)
    if mode == "new":
        if hit:
            raise NameTaken(hit, name)
        if len(designs) >= MAX_DESIGNS:
            raise ValueError(f"At most {MAX_DESIGNS} diagram designs.")
        base, n = L.slug(name), 1
        sid = base
        while os.path.exists(os.path.join(dir_of(S), sid + ".json")):
            n += 1
            sid = f"{base}-{n}"
    else:
        if not sid or not any(s["id"] == sid for s in designs):
            raise ValueError("That design is not there any more: save it as a new design.")
        if hit and hit != sid:
            raise NameTaken(hit, name)
    clean, errs = DD.validate({**doc, "name": name})
    if clean is None:
        raise ValueError("The diagram is not valid: " + errs[0]["path"] + ": " + errs[0]["msg"])
    try:
        store.atomic_write_json(store.safe_join(dir_of(S), sid + ".json"), clean)
    except OSError as e:
        raise ValueError("Not saved: " + (e.strerror or str(e)))
    q = _q(S)
    if q is not None:
        q.enqueue(f"diagrams/{sid}.json")
    return sid


def pending(S):
    q = _q(S)
    return len(q.pending) if q is not None else 0
