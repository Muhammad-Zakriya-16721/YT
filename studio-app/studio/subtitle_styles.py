"""Saved subtitle styles (v3-13): <root>/styles/subtitles/<id>.json, one flat SubtitleStyle per file, written LOCALLY first and queued for Drive through the storage layer's shared
SyncQueue (like card styles, v3-10; ORCHESTRATION_V3 section 8.4). Same envelope as the old presets ({schema, kind, name, data}) so a file can be copied either way.

Older styles: `<shared>/presets/subtitle_style/*.json` (the Inspector's presets and the old tab). They are COPIED here the first time a name is not yet present (never deleted, never
overwritten), and the old folder is read on every listing, so a preset saved in the Inspector later shows up too.

Which style a video chose: `<video>/subtitle_choice.json` ({id, name, at, base}); `base` is the style data at the moment of choosing, so 'edited since' is a comparison, not a guess.
A name never overwrites silently: save(mode="new") refuses an existing name (NameTaken); mode="update" rewrites style `sid`. Delete / rename / duplicate: studio/styles_lib.py (session 14) with the synced record in style_trash.py."""
import json
import os
import time

from . import looks as L, spec, store, style_trash as TR

MAX_STYLES = 200
CHOICE = "subtitle_choice.json"


class NameTaken(ValueError):
    def __init__(self, sid, name):
        super().__init__(f"A subtitle style called \"{name}\" already exists.")
        self.sid, self.name = sid, name


def dir_of(S):
    return os.path.join(S.root, "styles", "subtitles")


def _old_dir(S):
    return os.path.join(S.shared, "presets", "subtitle_style")


def _read(path):
    """-> (name, style dict) or raises ValueError. Validated with the real model, so an unusable file is reported, never half-read."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d, dict):
        raise ValueError("not an object")
    data = d.get("data") if "data" in d else d
    m = spec.validate("subtitle_style", data)
    return str(d.get("name") or os.path.basename(path)[:-5])[:60], m.model_dump()


def _queue(S):
    return S.hub.shared_queue() if getattr(S, "hub", None) is not None and getattr(S, "drive_root", None) else None


def migrate(S):
    """Copy old presets whose slug is not here yet. -> names copied. Never deletes or overwrites; a preset that does not validate is skipped (it stays where it is)."""
    old = _old_dir(S)
    if not os.path.isdir(old):
        return []
    got = []
    for fn in sorted(os.listdir(old)):
        if not fn.endswith(".json") or fn.startswith("."):
            continue
        dst = os.path.join(dir_of(S), fn)
        if os.path.exists(dst):
            continue
        rec = TR.read_record(os.path.join(S.root, "styles"), "subtitles", fn[:-5])
        if rec and rec.get("state") == "deleted":                      # v3-14: deleted in the Styles page: the old preset must not bring it back
            continue
        try:
            name, data = _read(os.path.join(old, fn))
            store.atomic_write_json(dst, {"schema": store.SCHEMA, "kind": "subtitle_style", "name": name, "data": data})
        except (OSError, ValueError):
            continue
        q = _queue(S)
        if q is not None:
            q.enqueue(f"subtitles/{fn}")
        got.append(name)
    return got


def list_styles(S):
    """-> (styles [{id, name, data, saved}], bad [file names]). One broken file never hides the others."""
    try:
        migrate(S)
    except OSError:
        pass
    d, out, bad = dir_of(S), [], []
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not fn.endswith(".json") or fn.startswith("."):
            continue
        try:
            name, data = _read(os.path.join(d, fn))
            out.append({"id": fn[:-5], "name": name, "data": data, "saved": os.path.getmtime(os.path.join(d, fn))})
        except (OSError, ValueError):
            bad.append(fn)
    out.sort(key=lambda x: (-x["saved"], x["name"].lower()))
    return out, bad


def get(S, sid):
    for s in list_styles(S)[0]:
        if s["id"] == sid:
            return s
    return None


def find_name(name, styles):
    n = (name or "").strip().lower()
    for s in styles:
        if s["name"].strip().lower() == n:
            return s["id"]
    return None


def save(S, data, name, mode="new", sid=None):
    """-> style id. mode 'new': a fresh file, refuses an existing name (NameTaken). mode 'update': rewrites style `sid` (its name may change, but not to another style's name).
    OSError (disk full, read-only) is raised as ValueError('Not saved: ...') so the Saved chip tells the truth."""
    name = (name or "").strip()[:60]
    if not name:
        raise ValueError("Give the style a name.")
    clean = spec.validate("subtitle_style", data).model_dump()
    styles, _ = list_styles(S)
    hit = find_name(name, styles)
    if mode == "new":
        if hit:
            raise NameTaken(hit, name)
        if len(styles) >= MAX_STYLES:
            raise ValueError(f"At most {MAX_STYLES} subtitle styles.")
        base, n = L.slug(name) or "style", 1
        sid = base
        while os.path.exists(os.path.join(dir_of(S), sid + ".json")):
            n += 1
            sid = f"{base}-{n}"
    else:
        if not sid or not any(s["id"] == sid for s in styles):
            raise ValueError("That style is not there any more: save it as a new style.")
        if hit and hit != sid:
            raise NameTaken(hit, name)
    try:
        store.atomic_write_json(store.safe_join(dir_of(S), sid + ".json"), {"schema": store.SCHEMA, "kind": "subtitle_style", "name": name, "data": clean})
    except OSError as e:
        raise ValueError("Not saved: " + (e.strerror or str(e)))
    q = _queue(S)
    if q is not None:
        q.enqueue(f"subtitles/{sid}.json")
    return sid


def pending(S):
    q = _queue(S)
    return len(q.pending) if q is not None else 0


# ------------------------------------------------------------------ what a video chose
def read_choice(d):
    """-> dict or None. A damaged file is moved aside and DamagedFile raised (never read as empty)."""
    return store.read_json(os.path.join(d, CHOICE), None)


def write_choice(S, sid, name, base, scope="video"):
    store.atomic_write_json(os.path.join(S.dir, CHOICE), {"id": sid, "name": name, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "base": base, "scope": scope})
    S._enq(CHOICE)


def video_dirs(root):
    """Every video folder on this machine (a folder with project.json). Not looks.video_dirs: that one only lists videos that already have a look.json."""
    base = os.path.join(root, "channels")
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        cd = os.path.join(base, ch)
        for v in sorted(os.listdir(cd)) if os.path.isdir(cd) else []:
            d = os.path.join(cd, v)
            if os.path.isfile(os.path.join(d, "project.json")):
                yield d


def used_counts(S):
    """{style id: number of videos on this machine that chose it}. Reads only the small choice file of each video."""
    out = {}
    for d in video_dirs(S.root):
        try:
            with open(os.path.join(d, CHOICE), encoding="utf-8") as f:
                sid = json.load(f).get("id")
        except (OSError, ValueError, AttributeError):
            continue
        if sid:
            out[sid] = out.get(sid, 0) + 1
    return out


def used_by(S, sid, skip_dir=None):
    """[(video dir, choice dict)] of the other videos that chose style `sid`."""
    out = []
    for d in video_dirs(S.root):
        if skip_dir and os.path.abspath(d) == os.path.abspath(skip_dir):
            continue
        try:
            with open(os.path.join(d, CHOICE), encoding="utf-8") as f:
                c = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(c, dict) and c.get("id") == sid:
            out.append((d, c))
    return out


def push_update(S, sid, old_data, new_data):
    """'Update changes it everywhere' (USER rule, section 8.7): every OTHER video that chose style `sid` and still has the unedited old copy gets the new style in its sections.json.
    A video whose own copy differs from the old saved style (edited by hand) keeps its edit. -> (updated [dir], kept [dir], failed [dir])."""
    up, kept, bad = [], [], []
    for d, c in used_by(S, sid, S.dir):
        p = os.path.join(d, "sections.json")
        try:
            sec = store.read_json(p, {})
            cur = sec.get("subtitle_style")
            if cur is None or spec.validate("subtitle_style", cur).model_dump() != old_data:
                kept.append(d)
                continue
            sec["subtitle_style"] = new_data
            store.atomic_write_json(p, sec)
            store.atomic_write_json(os.path.join(d, CHOICE), {**c, "base": new_data, "at": time.strftime("%Y-%m-%dT%H:%M:%S")})
            up.append(d)
        except (OSError, ValueError):
            bad.append(d)
    return up, kept, bad
