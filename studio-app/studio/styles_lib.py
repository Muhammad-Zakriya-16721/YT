"""Styles page backend (v3-14): ONE place that lists, renames, duplicates, deletes (with Undo), exports/imports and previews the four kinds of saved style, by calling each kind's own store
(never writing their files any other way):

  subtitles  subtitle_styles  <root>/styles/subtitles/<id>.json   (SyncQueue -> Drive)
  looks      looks            <shared>/styles/looks/<id>.json     (written straight into the shared folder; Drive itself on Colab)
  cards      card_styles      <root>/styles/cards/<id>.json       (SyncQueue)
  diagrams   diagram_designs  <root>/styles/diagrams/<id>.json    (SyncQueue)

Rules (USER): rename = display name only, every reference is by id; a video keeps its OWN copy of its look / subtitle style / card / diagram, so deleting or renaming a style never changes a
video; delete = a synced record + a local backup first (style_trash.py), the Drive copy is never removed; hidden look preambles are only returned by `get` (the detail panel), never by `listing`."""
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
import types

from . import card_styles as CS, cards, diagram, diagram_designs as DS, diagram_doc as DD, looks as L, render, spec, store, style_trash as TR, subtitle_styles as ST
from .subtitles import Word

KINDS = TR.KINDS
LABEL = {"subtitles": "Subtitles", "looks": "Looks", "cards": "Cards", "diagrams": "Diagrams"}
ONE = {"subtitles": "subtitle style", "looks": "look", "cards": "card style", "diagrams": "diagram design"}
MAX_PER_KIND = 200
MAX_IMPORT_BYTES = 5 * 1024 * 1024
MAX_IMPORT_ITEMS = 400
BUNDLE = "voice-studio-styles"
THUMB_VERSION = "1"


class StyleError(ValueError):
    """A message written for people."""


# ------------------------------------------------------------------ places
def base_of(S, kind):
    return os.path.join(S.shared if kind == "looks" else S.root, "styles")


def folder_of(S, kind):
    return os.path.join(base_of(S, kind), kind)


def _path(S, kind, sid):
    if kind not in KINDS:
        raise StyleError("Unknown kind of style.")
    if not isinstance(sid, str) or not sid or sid.startswith("."):
        raise StyleError("Unknown style.")
    try:
        return store.safe_join(folder_of(S, kind), sid + ".json")
    except ValueError:
        raise StyleError("Unknown style.")


def _queue(S):
    return S.hub.shared_queue() if getattr(S, "hub", None) is not None and getattr(S, "drive_root", None) else None


def _enq(S, kind, rel):
    """Queue <root>/styles/<rel> for Drive (not for looks: they already live in the shared folder)."""
    q = _queue(S)
    if q is not None and kind != "looks":
        q.enqueue(rel)


def _read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# ------------------------------------------------------------------ the four kinds: read one file
def _parse(kind, text, strict=False):
    """text -> (name, doc) or raises ValueError. The kind's own validator decides; a file of another kind is an error, not a 'New look'. strict=True (imports) also refuses unknown fields and wrong types
    that the lenient reader of existing files would quietly repair."""
    raw = json.loads(text)
    if not isinstance(raw, dict):
        raise ValueError("not a JSON object")
    if kind == "subtitles":
        data = raw.get("data") if "data" in raw else raw
        m = spec.validate("subtitle_style", data)
        return str(raw.get("name") or "")[:60], m.model_dump()
    if kind == "looks":
        if "medium" not in raw and "palette" not in raw and "preambles" not in raw:
            raise ValueError("not a look (no medium or palette)")
        clean, errs = L.validate(raw, strict=strict)
        if clean is None:
            raise ValueError(errs[0]["msg"])
        return clean["name"], clean
    if kind == "cards":
        if "layers" not in raw:
            raise ValueError("not a card (no layers)")
        doc, errs, _n = cards.validate(raw, strict=strict)
        if doc is None:
            raise ValueError("not a card" + (": " + errs[0]["path"] + " " + errs[0]["msg"] if strict and errs else ""))
        return doc["name"], doc
    if "nodes" not in raw and "elements" not in raw:
        raise ValueError("not a diagram (no nodes)")
    doc, errs = DD.validate(raw, strict=strict)
    if doc is None:
        raise ValueError("not a diagram" + (": " + errs[0]["path"] + " " + errs[0]["msg"] if strict and errs else ""))
    return doc["name"], doc


def summary_of(kind, doc):
    if kind == "subtitles":
        return f"{doc['font']} {doc['size']} px · {doc['highlight_mode']} · {doc['position']}"
    if kind == "looks":
        return f"{L.MEDIUMS.get(doc['medium'], doc['medium'])} · {doc['lighting']} light · {doc['detail']} detail"
    if kind == "cards":
        n = len(doc.get("layers") or []) - 1
        return f"{n} layer{'s' if n != 1 else ''} · in: {(doc.get('animation') or {}).get('in', 'none')}"
    nn, nl = len(doc.get("nodes") or []), len(doc.get("links") or [])
    return f"{nn} node{'s' if nn != 1 else ''} · {nl} link{'s' if nl != 1 else ''}" if "nodes" in doc else "imported elements"


def _files(S, kind):
    d = folder_of(S, kind)
    return [fn for fn in sorted(os.listdir(d)) if fn.endswith(".json") and not fn.startswith(".")] if os.path.isdir(d) else []


def read_all(S, kind):
    """-> (items [{kind, id, name, doc, saved, text}], bad [{id, file, error}]). One broken file never hides the others. For subtitles the migration of the old presets runs first (as the studio does)."""
    if kind == "subtitles":
        try:
            ST.migrate(S)
        except OSError:
            pass
    out, bad = [], []
    for fn in _files(S, kind):
        sid, p = fn[:-5], os.path.join(folder_of(S, kind), fn)
        try:
            text = _read_text(p)
            name, doc = _parse(kind, text)
            out.append({"kind": kind, "id": sid, "name": name or sid, "doc": doc, "saved": os.path.getmtime(p), "text": text})
        except (OSError, ValueError, spec.SpecError, UnicodeDecodeError) as e:
            bad.append({"kind": kind, "id": sid, "file": fn, "error": str(e)[:160] or "unreadable"})
    out.sort(key=lambda x: (-x["saved"], x["name"].lower()))
    return out, bad


def get_item(S, kind, sid):
    p = _path(S, kind, sid)
    if not os.path.isfile(p):
        raise StyleError("That style is not there any more. Reload the list.")
    try:
        text = _read_text(p)
        name, doc = _parse(kind, text)
    except (OSError, ValueError, spec.SpecError, UnicodeDecodeError) as e:
        raise StyleError("This file cannot be read as a " + ONE[kind] + ": " + (str(e)[:120] or "unreadable") + ". Repair it or remove it.")
    return {"kind": kind, "id": sid, "name": name or sid, "doc": doc, "saved": os.path.getmtime(p), "text": text}


# ------------------------------------------------------------------ where each style is used (videos on THIS machine)
def _title(d):
    try:
        with open(os.path.join(d, "project.json"), encoding="utf-8") as f:
            t = json.load(f).get("title")
        return t if isinstance(t, str) and t else os.path.basename(d)
    except (OSError, ValueError, AttributeError):
        return os.path.basename(d)


def usage(S):
    """{kind: {style id: [{vid, title, n}]}} from the small files each video keeps (look.json, subtitle_choice.json, sections.json). Diagram designs are copied into a beat and not tracked."""
    out = {k: {} for k in KINDS}
    base = os.path.join(S.root, "channels")
    for d in ST.video_dirs(S.root):
        vid = os.path.relpath(d, base).replace(os.sep, "/")

        def add(kind, sid, n=1):
            if isinstance(sid, str) and sid:
                lst = out[kind].setdefault(sid, [])
                row = next((r for r in lst if r["vid"] == vid), None)
                if row:
                    row["n"] += n
                else:
                    lst.append({"vid": vid, "dir": d, "n": n})
        try:
            with open(os.path.join(d, L.FILE), encoding="utf-8") as f:
                add("looks", ((json.load(f) or {}).get("chosen") or {}).get("id"))
        except (OSError, ValueError, AttributeError):
            pass
        try:
            with open(os.path.join(d, ST.CHOICE), encoding="utf-8") as f:
                add("subtitles", (json.load(f) or {}).get("id"))
        except (OSError, ValueError, AttributeError):
            pass
        try:
            with open(os.path.join(d, "sections.json"), encoding="utf-8") as f:
                recs = ((json.load(f) or {}).get("visual_plan") or {}).get("beats") or []
            for r in recs:
                if isinstance(r, dict):
                    add("cards", ((r.get("card") or {}).get("doc") or {}).get("style"))
        except (OSError, ValueError, AttributeError):
            pass
    return out


def used_in_rows(S, kind, sid, use=None):
    rows = (use or usage(S))[kind].get(sid) or []
    return [{"vid": r["vid"], "title": _title(r["dir"]), "n": r["n"]} for r in sorted(rows, key=lambda r: r["vid"])]


def defaults(S, subs=None):
    """{subtitles: id or None, looks: id or None}: what a new video starts with (the channel default subtitle style; the Starting look of the Script form). `subs` = the subtitle items when the caller read them already."""
    out = {"subtitles": None, "looks": None}
    d = store.load_default(S.shared, "subtitle_style")
    if isinstance(d, dict):
        try:
            cur = spec.validate("subtitle_style", d).model_dump()
            for it in subs if subs is not None else read_all(S, "subtitles")[0]:
                if it["doc"] == cur:
                    out["subtitles"] = it["id"]
                    break
        except spec.SpecError:
            pass
    ll = store.load_default(S.shared, "last_look")
    if isinstance(ll, dict) and isinstance(ll.get("id"), str):
        out["looks"] = ll["id"]
    return out


# ------------------------------------------------------------------ listing
def listing(S):
    """The rows of the page, ALL kinds in one answer (the page filters, searches and sorts them locally: one read of the style folders per load, which matters when they live on Drive).
    NO hidden prompt text and no full document: `detail` returns those for the detail panel only. -> {rows, bad, counts, deleted_n, defaults, pending}."""
    use = usage(S)
    rows, bad, counts, read = [], [], {}, {}
    for k in KINDS:
        items, b = read[k] = read_all(S, k)
        counts[k] = len(items) + len(b)
        for it in items:
            doc = it["doc"]
            rows.append({"kind": k, "id": it["id"], "name": it["name"], "saved": it["saved"], "summary": summary_of(k, doc), "used_n": len(use[k].get(it["id"]) or []) if k != "diagrams" else None, "used_titles": [_title(u["dir"]) for u in sorted(use[k].get(it["id"]) or [], key=lambda u: u["vid"])[:5]],
                         "palette": doc["palette"] if k == "looks" else None, "medium": doc["medium"] if k == "looks" else None, "default": False, "key": _thumb_key(k, it["text"])})
        bad += b
    dflt = defaults(S, read["subtitles"][0])
    for r in rows:
        r["default"] = dflt.get(r["kind"]) == r["id"]
    rows.sort(key=lambda r: -r["saved"])
    return {"rows": rows, "bad": bad, "counts": counts, "deleted_n": len(deleted_list(S)), "defaults": dflt, "pending": pending(S)}


def pending(S):
    q = _queue(S)
    return len(q.pending) if q is not None else 0


def detail(S, kind, sid):
    """Everything the detail panel and the Inspector show for one style, including the hidden look preambles (R13: only here)."""
    it = get_item(S, kind, sid)
    use = usage(S)
    d = {"kind": kind, "id": sid, "name": it["name"], "saved": it["saved"], "doc": it["doc"], "summary": summary_of(kind, it["doc"]), "used_in": used_in_rows(S, kind, sid, use), "default": defaults(S).get(kind) == sid,
         "can_default": kind in ("subtitles", "looks"), "can_apply": kind in ("subtitles", "looks"), "key": _thumb_key(kind, it["text"])}
    if kind == "looks":
        res = L.resolve(it["doc"], S.shared)
        d["preambles"] = {t: {"text": res[t]["text"], "from": res[t]["from"]} for t in L.TOOLS}
        d["palette"] = it["doc"]["palette"]
    return d


# ------------------------------------------------------------------ names
def _norm(name):
    return re.sub(r"\s+", " ", str(name or "")).strip()[:60]


def _name_hit(S, kind, name, ignore=None):
    n = name.lower()
    for it in read_all(S, kind)[0]:
        if it["id"] != ignore and it["name"].strip().lower() == n:
            return it["id"]
    return None


def _unique_name(S, kind, name):
    taken = {it["name"].strip().lower() for it in read_all(S, kind)[0]}
    if name.lower() not in taken:
        return name
    n = 2
    while True:
        suffix = f" ({n})"
        cand = name[:60 - len(suffix)] + suffix
        if cand.lower() not in taken:
            return cand
        n += 1


def _count(S, kind):
    return len(_files(S, kind))


# ------------------------------------------------------------------ writes through each kind's own store
def _save(S, kind, doc, name, mode, sid=None):
    """-> id. `doc` is the kind's own document (subtitles: the style data)."""
    try:
        if kind == "subtitles":
            return ST.save(S, doc, name, mode, sid)
        if kind == "cards":
            return CS.save(S, doc, name, mode, sid)
        if kind == "diagrams":
            return DS.save(S, doc, name, mode, sid)
        look = {**doc, "name": name}
        clean, errs = L.validate(look)
        if clean is None:
            raise StyleError("The look is not valid: " + (errs[0]["path"] or "look") + ": " + errs[0]["msg"])
        if mode == "new":
            if _count(S, kind) >= MAX_PER_KIND:
                raise StyleError(f"At most {MAX_PER_KIND} looks.")
            lid = L.save_saved(S.shared, clean)
        else:
            if not sid or not os.path.isfile(_path(S, kind, sid)):
                raise StyleError("That look is not there any more: save it as a new look.")
            lid = L.save_saved(S.shared, clean, sid)
        return lid
    except (CS.NameTaken, DS.NameTaken, ST.NameTaken) as e:
        raise StyleError(str(e))
    except OSError as e:
        raise StyleError("Not saved: " + (e.strerror or str(e)))


def rename(S, kind, sid, name):
    name = _norm(name)
    if not name:
        raise StyleError("Give the style a name.")
    it = get_item(S, kind, sid)
    if it["name"] == name:
        return detail(S, kind, sid)
    if _name_hit(S, kind, name, ignore=sid):
        raise StyleError(f"A {ONE[kind]} called \"{name}\" already exists. Pick another name.")
    _save(S, kind, it["doc"], name, "update", sid)
    return detail(S, kind, sid)


def duplicate(S, kind, sid):
    it = get_item(S, kind, sid)
    if _count(S, kind) >= MAX_PER_KIND:
        raise StyleError(f"At most {MAX_PER_KIND} {LABEL[kind].lower()} styles. Delete one first." if kind != "looks" else f"At most {MAX_PER_KIND} looks. Delete one first.")
    name = _unique_name(S, kind, _norm(it["name"] + " copy"))
    new = _save(S, kind, it["doc"], name, "new")
    return detail(S, kind, new)


def blank(S, kind):
    if kind == "subtitles":
        return spec.validate("subtitle_style", {}).model_dump()
    if kind == "looks":
        return L.blank_look()
    if kind == "cards":
        return cards.starting_point("title", None)
    return DD.starting_point("flow")


def create(S, kind, name=None):
    """New style from the kind's starting point; the page opens it in the Inspector. An unused name is picked ('New look', 'New look (2)')."""
    if _count(S, kind) >= MAX_PER_KIND:
        raise StyleError(f"At most {MAX_PER_KIND} {LABEL[kind].lower()}.")
    name = _unique_name(S, kind, _norm(name) or "New " + ONE[kind])
    return detail(S, kind, _save(S, kind, blank(S, kind), name, "new"))


def apply_doc(S, kind, sid, doc):
    """Save an edited document (the Inspector form / JSON, or the Repair dialog) over style `sid`. The name stays unless the document carries another unused one."""
    it = get_item(S, kind, sid)
    name = _norm(doc.get("name")) if kind != "subtitles" and isinstance(doc, dict) and doc.get("name") else it["name"]
    if name != it["name"] and _name_hit(S, kind, name, ignore=sid):
        raise StyleError(f"A {ONE[kind]} called \"{name}\" already exists. Pick another name.")
    _save(S, kind, doc, name, "update", sid)
    return detail(S, kind, sid)


def repair(S, kind, sid, text):
    """Overwrite a broken file with corrected JSON text. The broken text is kept next to it as <id>.json.broken-<unix> (never lost). -> detail."""
    p = _path(S, kind, sid)
    if len(text or "") > MAX_IMPORT_BYTES:
        raise StyleError("That text is too big.")
    try:
        name, doc = _parse(kind, text or "")
    except (ValueError, spec.SpecError) as e:
        raise StyleError("Still not a valid " + ONE[kind] + ": " + (str(e)[:160] or "unreadable"))
    if os.path.isfile(p):
        try:
            old = _read_text(p)
        except (OSError, UnicodeDecodeError):
            old = None
        if old is not None:
            store.atomic_write_text(p + f".broken-{int(time.time())}", old)
    store.atomic_write_text(p, text)
    _enq(S, kind, f"{kind}/{sid}.json")
    return detail(S, kind, sid)


# ------------------------------------------------------------------ delete with Undo
def delete(S, kind, sid, now=None):
    """Back up, write the synced record, verify it, only then remove the file. Returns {id, name, used_n, record}. A failure at any step leaves the style exactly as it was."""
    p = _path(S, kind, sid)
    if not os.path.isfile(p):
        raise StyleError("That style is not there any more. Reload the list.")
    try:
        text = _read_text(p)
    except (OSError, UnicodeDecodeError):
        raise StyleError("This file cannot be read as text, so it is not deleted. Repair it first.")
    try:
        name = _parse(kind, text)[0] or sid
    except (ValueError, spec.SpecError):
        name = sid
    used_n = len(usage(S)[kind].get(sid) or [])
    drive_sha = None
    if getattr(S, "drive_root", None) and kind != "looks":
        dp = os.path.join(S.drive_root, "styles", kind, sid + ".json")
        try:
            drive_sha = TR.sha(_read_text(dp)) if os.path.isfile(dp) else None
        except (OSError, UnicodeDecodeError):
            drive_sha = None
    base = base_of(S, kind)
    now = now or time.time()
    try:
        TR.trash_copy(S.root, kind, sid, text, now)
        rec = TR.write_record(base, kind, sid, text, name, "deleted", now, drive_sha, used_n)
        back = TR.read_record(base, kind, sid)
        if not back or back.get("sha") != TR.sha(text) or back.get("state") != "deleted":
            raise OSError("the deleted-record could not be read back")
    except OSError as e:
        raise StyleError("Not deleted: " + (e.strerror or str(e)) + ". Nothing was changed.")
    _enq(S, kind, f"_deleted/{kind}/{sid}.json")
    try:
        os.unlink(p)
    except OSError as e:
        TR.mark_restored(base, kind, sid)
        raise StyleError("Not deleted: " + (e.strerror or str(e)) + ". Nothing was changed.")
    return {"id": sid, "kind": kind, "name": name, "used_n": used_n, "purge_after": rec["purge_after"]}


def deleted_list(S, now=None):
    out = []
    for k in KINDS:
        for r in TR.live(base_of(S, k), k, now):
            left = max(0, int((float(r["purge_after"]) - (now or time.time())) // 86400) + 1)
            out.append({"kind": k, "id": r["id"], "name": r.get("name") or r["id"], "at": r.get("at"), "days_left": left, "used_n": r.get("used_n")})
    out.sort(key=lambda r: -float(r["at"] or 0))
    return out


def _rename_in_text(kind, text, name):
    raw = json.loads(text)
    raw["name"] = name
    return json.dumps(raw, ensure_ascii=False, indent=1)


def restore(S, kind, sid):
    base = base_of(S, kind)
    r = TR.read_record(base, kind, sid)
    if r is None or r.get("state") != "deleted":
        raise StyleError("That deleted style is not in the list any more.")
    text = r["text"]
    try:
        name, _doc = _parse(kind, text)
    except (ValueError, spec.SpecError) as e:
        raise StyleError("The saved copy cannot be read as a " + ONE[kind] + " (" + (str(e)[:100] or "unreadable") + "), so it is not restored. It is still in the deleted folder.")
    if _count(S, kind) >= MAX_PER_KIND:
        raise StyleError(f"At most {MAX_PER_KIND} {ONE[kind]}s. Delete one first.")
    name = name or r.get("name") or sid
    new = sid
    n = 1
    while os.path.exists(_path(S, kind, new)):
        n += 1
        new = f"{sid}-{n}"
    final = _unique_name(S, kind, name)
    if final != name:
        if kind == "subtitles":
            raw = json.loads(text)
            raw["name"] = final
            text = json.dumps(raw, ensure_ascii=False, indent=1)
        else:
            text = _rename_in_text(kind, text, final)
    os.makedirs(folder_of(S, kind), exist_ok=True)
    try:
        store.atomic_write_text(_path(S, kind, new), text)
        TR.mark_restored(base, kind, sid)
    except OSError as e:
        raise StyleError("Not restored: " + (e.strerror or str(e)))
    _enq(S, kind, f"{kind}/{new}.json")
    _enq(S, kind, f"_deleted/{kind}/{sid}.json")
    return detail(S, kind, new)


# ------------------------------------------------------------------ defaults, apply to videos
def set_default(S, kind, sid):
    it = get_item(S, kind, sid)
    if kind == "subtitles":
        store.save_default(S.shared, "subtitle_style", it["doc"])
    elif kind == "looks":
        store.save_default(S.shared, "last_look", {"id": sid})
    else:
        raise StyleError("There is no channel default for this kind.")
    return detail(S, kind, sid)


def _video_dir(S, vid):
    base = os.path.join(S.root, "channels")
    d = store.safe_join(base, *str(vid).split("/"))
    if not os.path.isfile(os.path.join(d, "project.json")):
        raise StyleError("That video is not on this machine.")
    return d


def _video_state(S, kind, d, sid):
    """-> {now, uses, edits, damaged}: what the video has now, whether it already uses style `sid` as saved, whether it has its own edits on top of the copy it took (those must never be replaced silently)."""
    is_open = bool(S.dir and os.path.abspath(S.dir) == os.path.abspath(d))
    if kind == "looks":
        r = L.read_video(d)
        if r["damaged"]:
            return {"now": "Damaged look file", "uses": False, "edits": False, "damaged": True}
        ch = r["data"].get("chosen")
        if not ch:
            return {"now": None, "uses": False, "edits": False, "damaged": False}
        base, look = ch.get("base"), ch.get("look") or {}
        edits = (not ch.get("id")) or bool(base and any(base.get(k) != look.get(k) for k in L.FIELDS))
        return {"now": ch.get("name") or "Unsaved look", "uses": ch.get("id") == sid and not edits, "edits": edits, "damaged": False}
    try:
        choice = store.read_json(os.path.join(d, ST.CHOICE), None)
        sec = store.read_json(os.path.join(d, "sections.json"), {})
    except store.DamagedFile:
        return {"now": "Damaged style file", "uses": False, "edits": False, "damaged": True}
    default = spec.validate("subtitle_style", {}).model_dump()
    try:
        cur = S.get("subtitle_style").model_dump() if is_open else spec.validate("subtitle_style", sec.get("subtitle_style") or {}).model_dump()
    except (spec.SpecError, ValueError):
        cur = default
    if not isinstance(choice, dict):
        return {"now": None, "uses": False, "edits": cur != default, "damaged": False}
    edits = choice.get("base") != cur
    return {"now": choice.get("name") or "Made for this video", "uses": choice.get("id") == sid and not edits, "edits": edits, "damaged": False}


def videos(S, kind="looks", sid=None):
    """[{vid, title, now, uses, edits, damaged, open}] of the videos on this machine for the 'Use in videos' picker of a look or subtitle style."""
    out, base = [], os.path.join(S.root, "channels")
    for d in ST.video_dirs(S.root):
        st = _video_state(S, kind, d, sid)
        out.append({"vid": os.path.relpath(d, base).replace(os.sep, "/"), "title": _title(d), "open": bool(S.dir and os.path.abspath(S.dir) == os.path.abspath(d)), **st})
    return out


_UNDO = {}


def _snap(S, kind, d, is_open):
    if kind == "looks":
        r = L.read_video(d)
        return {"kind": kind, "dir": d, "open": is_open, "had_file": os.path.exists(os.path.join(d, L.FILE)), "chosen": json.loads(json.dumps(r["data"].get("chosen")))}
    sp, cp = os.path.join(d, "sections.json"), os.path.join(d, ST.CHOICE)
    sec = store.read_json(sp, {})
    try:
        ctext = _read_text(cp) if os.path.exists(cp) else None
    except (OSError, UnicodeDecodeError):
        ctext = None
    return {"kind": kind, "dir": d, "open": is_open, "sec": json.loads(json.dumps(sec.get("subtitle_style"))), "has_sec": "subtitle_style" in sec, "choice_text": ctext}


def _restore(S, snap):
    d, is_open = snap["dir"], snap["open"]
    if snap["kind"] == "looks":
        if not snap["had_file"]:
            try:
                os.unlink(os.path.join(d, L.FILE))
            except OSError:
                pass
            return
        T = S if is_open else types.SimpleNamespace(dir=d, shared=S.shared, _enq=_video_enq(S, d))

        def f(dd):
            dd["chosen"] = snap["chosen"]
        L.txn(T, f)
        return
    cp, sp = os.path.join(d, ST.CHOICE), os.path.join(d, "sections.json")
    if snap["choice_text"] is None:
        try:
            os.unlink(cp)
        except OSError:
            pass
    else:
        store.atomic_write_text(cp, snap["choice_text"])
    if is_open:
        S.set_section("subtitle_style", spec.validate("subtitle_style", snap["sec"] or {}))
    else:
        sec = store.read_json(sp, {})
        if snap["has_sec"]:
            sec["subtitle_style"] = snap["sec"]
        else:
            sec.pop("subtitle_style", None)
        store.atomic_write_json(sp, sec)
        enq = _video_enq(S, d)
        enq("sections.json")
        enq(ST.CHOICE)


def apply_to(S, kind, sid, vids, replace_edits=False):
    """'Use in videos': this look / subtitle style becomes the one of the chosen videos (each keeps its own copy from then on, like choosing it in the step).
    A video that already uses it is skipped; a video with its OWN edits on top of its copy is skipped unless `replace_edits` is true; a damaged file is never overwritten.
    -> {done: [{vid, title}], skipped: [{vid, title, why}], failed: [{vid, title, error}], undo: token or None}; `undo_apply(token)` puts every changed video back."""
    if kind not in ("subtitles", "looks"):
        raise StyleError("Only looks and subtitle styles are chosen per video here. Cards and diagrams are applied from the Scenes editors.")
    it = get_item(S, kind, sid)
    done, skipped, failed, snaps = [], [], [], []
    for vid in vids or []:
        title = str(vid)
        try:
            d = _video_dir(S, vid)
            title = _title(d)
            st = _video_state(S, kind, d, sid)
            if st["damaged"]:
                raise StyleError(f"{st['now']}: it is kept as it is. Repair it in that video first.")
            if st["uses"]:
                skipped.append({"vid": vid, "title": title, "why": "Already uses it"})
                continue
            if st["edits"] and not replace_edits:
                skipped.append({"vid": vid, "title": title, "why": "Has its own edits; not replaced"})
                continue
            is_open = bool(S.dir and os.path.abspath(S.dir) == os.path.abspath(d))
            snap = _snap(S, kind, d, is_open)
            if kind == "looks":
                T = S if is_open else types.SimpleNamespace(dir=d, shared=S.shared, _enq=_video_enq(S, d))
                L.choose(T, lid=sid)
            else:
                model = spec.validate("subtitle_style", it["doc"])
                if is_open:
                    S.set_section("subtitle_style", model)
                    ST.write_choice(S, sid, it["name"], model.model_dump())
                else:
                    sp = os.path.join(d, "sections.json")
                    sec = store.read_json(sp, {})
                    sec["subtitle_style"] = model.model_dump()
                    store.atomic_write_json(sp, sec)
                    store.atomic_write_json(os.path.join(d, ST.CHOICE), {"id": sid, "name": it["name"], "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "base": model.model_dump(), "scope": "video"})
                    enq = _video_enq(S, d)
                    enq("sections.json")
                    enq(ST.CHOICE)
            snaps.append(snap)
            done.append({"vid": vid, "title": title})
        except (ValueError, OSError, spec.SpecError, store.DamagedFile) as e:
            failed.append({"vid": vid, "title": title, "error": str(e)[:160]})
    token = None
    if snaps:
        import uuid
        token = uuid.uuid4().hex[:12]
        for k in [k for k, v in _UNDO.items() if time.time() - v["at"] > 1800][:]:
            _UNDO.pop(k, None)
        while len(_UNDO) >= 10:
            _UNDO.pop(next(iter(_UNDO)))
        _UNDO[token] = {"at": time.time(), "snaps": snaps, "kind": kind}
    return {"done": done, "skipped": skipped, "failed": failed, "undo": token}


def undo_apply(S, token):
    """Put every video changed by one apply_to back as it was. One step, once. -> {restored: n, failed: [{vid, error}]}."""
    rec = _UNDO.pop(token, None)
    if rec is None:
        raise StyleError("That change can no longer be undone here. Choose the previous style in each video.")
    n, failed = 0, []
    for snap in rec["snaps"]:
        try:
            _restore(S, snap)
            n += 1
        except (ValueError, OSError, spec.SpecError, store.DamagedFile) as e:
            failed.append({"vid": os.path.basename(snap["dir"]), "error": str(e)[:160]})
    return {"restored": n, "failed": failed}


def _video_enq(S, d):
    def enq(rel):
        if getattr(S, "hub", None) is not None and getattr(S, "drive_root", None):
            try:
                S.hub.queue_for(d).enqueue(rel)
            except (OSError, ValueError):
                pass
    return enq


# ------------------------------------------------------------------ compare two styles of one kind
def _short(v, n=110):
    t = json.dumps(v, ensure_ascii=False, sort_keys=True) if not isinstance(v, str) else v
    return t if len(t) <= n else t[:n - 1] + "…"


def _flat(v, path=""):
    """{path: value}: dicts by key, lists of {id: ...} objects (card layers, diagram nodes and links) by id, other lists whole. So a card compare names the layer and the field."""
    out = {}
    if isinstance(v, dict):
        for k, x in v.items():
            out.update(_flat(x, f"{path}.{k}" if path else str(k)))
    elif isinstance(v, list) and v and all(isinstance(x, dict) and isinstance(x.get("id"), str) for x in v):
        for x in v:
            out.update(_flat(x, f"{path}[{x['id']}]"))
    else:
        out[path] = v
    return out


def compare(S, kind, a, b):
    """-> {a: {id, name}, b: {id, name}, diffs: [{path, a, b}], note}. Name and id are not compared. A look's hidden prompt text is NEVER returned (R13): the note only says whether it differs."""
    if a == b:
        raise StyleError("Choose two different styles to compare.")
    A, B = get_item(S, kind, a), get_item(S, kind, b)
    da, db, note = dict(A["doc"]), dict(B["doc"]), None
    if kind == "looks":
        if da.pop("preambles", {}) != db.pop("preambles", {}):
            note = "The hidden prompt text differs. Open each look to read it."
    for d in (da, db):
        d.pop("name", None)
        d.pop("style", None)
    fa, fb, missing = _flat(da), _flat(db), object()
    diffs = []
    for path in sorted(set(fa) | set(fb)):
        x, y = fa.get(path, missing), fb.get(path, missing)
        if x != y:
            diffs.append({"path": path, "a": "(not there)" if x is missing else _short(x), "b": "(not there)" if y is missing else _short(y)})
    groups = {}
    for d in diffs:
        m = re.match(r"(.*\[[^\]]+\])\.", d["path"])
        if m:
            groups.setdefault(m.group(1), []).append(d)
    for pre, ds in groups.items():                                    # a whole layer / node that only one side has is ONE row, not one row per field
        for side, other in (("a", "b"), ("b", "a")):
            if all(d[other] == "(not there)" for d in ds) and len(ds) == len([k for k in set(fa) | set(fb) if k.startswith(pre + ".")]):
                diffs = [d for d in diffs if d not in ds] + [{"path": pre, "a": "present" if side == "a" else "(not there)", "b": "present" if side == "b" else "(not there)"}]
                break
    diffs.sort(key=lambda d: d["path"])
    return {"a": {"id": a, "name": A["name"]}, "b": {"id": b, "name": B["name"]}, "diffs": diffs[:200], "note": note}


# ------------------------------------------------------------------ export / import
def export_bundle(S, items=None, kinds=None):
    """-> (file name, text). items = [{kind, id}] or None for every style of `kinds` (default all). Each item carries the file's own JSON (a look keeps its preambles: lossless round trip)."""
    out = []
    for k in kinds or KINDS:
        for it in read_all(S, k)[0]:
            if items is None or any(x.get("kind") == k and x.get("id") == it["id"] for x in items):
                out.append({"kind": k, "id": it["id"], "name": it["name"], "data": json.loads(it["text"])})
    if not out:
        raise StyleError("There is nothing to export.")
    fn = f"styles-{time.strftime('%Y%m%d')}.json" if items is None or len(out) > 1 else f"{out[0]['kind'][:-1]}-{L.slug(out[0]['name'])}.json"
    return fn, json.dumps({"schema": 1, "format": BUNDLE, "exported": time.strftime("%Y-%m-%dT%H:%M:%S"), "items": out}, ensure_ascii=False, indent=1)


def _sniff(raw):
    ok = []
    for k in KINDS:
        try:
            _parse(k, json.dumps(raw), True)
            ok.append(k)
        except (ValueError, spec.SpecError):
            pass
    return ok


def _items_of(text):
    """text -> [(kind, raw dict, label)] or raises StyleError. Accepts a bundle or ONE style file of any kind (the kind is recognised from its fields)."""
    if len((text or "").encode("utf-8")) > MAX_IMPORT_BYTES:
        raise StyleError("That file is bigger than 5 MB. A styles file is small: this is probably not one.")
    try:
        raw = json.loads(text)
    except ValueError:
        raise StyleError("That is not JSON. Choose a styles file you exported here, or a single style file.")
    if isinstance(raw, dict) and isinstance(raw.get("items"), list):
        if raw.get("format") != BUNDLE:
            raise StyleError("That JSON has an items list but is not a Voice Studio styles file.")
        if len(raw["items"]) > MAX_IMPORT_ITEMS:
            raise StyleError(f"At most {MAX_IMPORT_ITEMS} styles in one file.")
        out = []
        for i, x in enumerate(raw["items"]):
            if not isinstance(x, dict) or x.get("kind") not in KINDS or not isinstance(x.get("data"), dict):
                out.append((None, None, f"item {i + 1}", "not a style (needs kind and data)"))
            else:
                out.append((x["kind"], x["data"], str(x.get("name") or f"item {i + 1}")[:60], None))
        return out
    if isinstance(raw, dict):
        kinds = _sniff(raw)
        if len(kinds) == 1:
            return [(kinds[0], raw, str(raw.get("name") or "Imported")[:60], None)]
        if not kinds:
            raise StyleError("That JSON is not a subtitle style, look, card style or diagram design.")
        raise StyleError("That JSON fits more than one kind (" + ", ".join(kinds) + "). Import it from a styles file that says which kind it is.")
    raise StyleError("That JSON is not a style.")


def import_check(S, text):
    """Dry run. -> {items: [{i, kind, name, status: new|same_name|same|invalid, error, id}]}; nothing is written."""
    items, out = _items_of(text), []
    cache = {}
    for i, (kind, raw, label, err) in enumerate(items):
        if err:
            out.append({"i": i, "kind": None, "name": label, "status": "invalid", "error": err})
            continue
        try:
            name, doc = _parse(kind, json.dumps(raw), True)
        except (ValueError, spec.SpecError) as e:
            out.append({"i": i, "kind": kind, "name": label, "status": "invalid", "error": str(e)[:140] or "not valid"})
            continue
        name = _norm(name or label) or "Imported"
        if kind not in cache:
            cache[kind] = read_all(S, kind)[0]
        hit = next((it for it in cache[kind] if it["name"].strip().lower() == name.lower()), None)
        status = "new" if not hit else ("same" if hit["doc"] == doc else "same_name")
        out.append({"i": i, "kind": kind, "name": name, "status": status, "id": hit["id"] if hit else None, "summary": summary_of(kind, doc)})
    return {"items": out}


def import_apply(S, text, decisions):
    """decisions {index: 'new'|'update'|'skip'}; an index without a decision is skipped. -> {added: n, updated: n, skipped: n, failed: [{i, error}]}. 'update' replaces the style with the same name."""
    items, added, updated, skipped, failed = _items_of(text), 0, 0, 0, []
    for i, (kind, raw, label, err) in enumerate(items):
        dec = (decisions or {}).get(str(i)) or (decisions or {}).get(i) or "skip"
        if err or dec == "skip":
            skipped += 1
            continue
        try:
            name, doc = _parse(kind, json.dumps(raw), True)
            name = _norm(name or label) or "Imported"
            hit = _name_hit(S, kind, name)
            if dec == "update" and hit:
                _save(S, kind, doc, name, "update", hit)
                updated += 1
            else:
                _save(S, kind, doc, _unique_name(S, kind, name), "new")
                added += 1
        except (ValueError, spec.SpecError, StyleError) as e:
            failed.append({"i": i, "error": str(e)[:160]})
    return {"added": added, "updated": updated, "skipped": skipped, "failed": failed}


# ------------------------------------------------------------------ thumbnails (each kind's own renderer, cached by content hash)
THUMB_W, THUMB_H = 480, 270
SAMPLE = ["The", "aqueduct", "carried", "water", "for", "miles"]


def _thumb_key(kind, text):
    return hashlib.sha1((THUMB_VERSION + kind + text).encode("utf-8")).hexdigest()[:16]


def thumb_dir(S):
    return os.path.join(S.root, "styles_cache", "thumbs")


def thumb(S, kind, sid):
    """-> absolute path of the PNG preview (looks have none: the page draws their palette). Rendered once per content hash by the kind's own renderer."""
    if kind == "looks":
        raise StyleError("A look is shown by its palette.")
    it = get_item(S, kind, sid)
    out = os.path.join(thumb_dir(S), _thumb_key(kind, it["text"]) + ".png")
    if os.path.isfile(out):
        return out
    os.makedirs(thumb_dir(S), exist_ok=True)
    tmp = out + f".part{os.getpid()}.png"
    try:
        if kind == "cards":
            cards.render(it["doc"], THUMB_W, THUMB_H).convert("RGB").save(tmp, "PNG")
        elif kind == "diagrams":
            spec_, cerrs, _w = DD.compile_checked(it["doc"])
            if spec_ is None:
                raise StyleError("The diagram cannot be drawn: " + cerrs[0])
            d, _e, _w2 = diagram.validate(spec_, 1.0)
            diagram.render_frame(d, spec_["duration"], THUMB_W, THUMB_H).convert("RGB").save(tmp, "PNG")
        else:
            _subtitle_png(it["doc"], tmp)
        os.replace(tmp, out)
    except StyleError:
        raise
    except Exception as e:
        raise StyleError("The preview could not be drawn: " + (str(e)[:140] or type(e).__name__))
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    _trim_thumbs(thumb_dir(S))
    return out


def _subtitle_png(style, out):
    """The caption exactly as the final render draws it (libass), on a dark frame, one ffmpeg run."""
    from . import ass
    m = spec.validate("subtitle_style", style)
    words = [Word(w, 0.3 * i, 0.3 * i + 0.28) for i, w in enumerate(SAMPLE)]
    work = tempfile.mkdtemp(prefix="stythumb")
    try:
        ap = os.path.join(work, "t.ass")
        with open(ap, "w", encoding="utf-8") as f:
            f.write(ass.build_ass(words, m, THUMB_W, THUMB_H))
        vf = render.ass_filter(ap)
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=0x2a2d34:s={THUMB_W}x{THUMB_H}:r=25", "-vf", vf, "-ss", "0.9", "-frames:v", "1", out],
                           capture_output=True, text=True, timeout=40)
        if r.returncode or not os.path.isfile(out):
            raise StyleError("The preview could not be drawn: " + (r.stderr[-160:] or "ffmpeg failed"))
    except FileNotFoundError:
        raise StyleError("The preview needs ffmpeg, which is not installed here.")
    finally:
        import shutil
        shutil.rmtree(work, ignore_errors=True)


def _trim_thumbs(d, keep=600):
    try:
        fs = sorted((os.path.getmtime(os.path.join(d, f)), f) for f in os.listdir(d) if f.endswith(".png"))
        for _t, f in fs[:-keep]:
            os.unlink(os.path.join(d, f))
    except OSError:
        pass
