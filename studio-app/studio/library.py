"""The global media Library: reusable pictures, clips and GIFs with licence, credit and 'used in'. Lives in <shared>/library/ (index.json + files/), shared by every video.
No Gradio, no Session needed except `use_in_beat` (a thin wrapper over Session.attach_media, so the Scenes session can call it unchanged).

Licence rules (USER, via MAIN 2026-12-04): CC0, Public domain, CC BY, Own, AI-made, Other. CC BY needs author + title + source link (Package builds the credit line from them).
Other needs BOTH a source and a licence note and carries an 'unverified licence' marker. CC BY-SA is never accepted; an unknown licence blocks the upload. Duplicates (sha256 of the bytes) warn, never block.
Used-in is computed, never stored: a video 'uses' an item when its media.json holds an entry with the same sha8 (the first 8 hex of the same sha256) and a beat of its visual_plan shows that entry."""
import hashlib
import json
import os
import re
import shutil
import tempfile
import threading
import time

from . import media as M, store

LICENCES = ("CC0", "Public domain", "CC BY", "Own", "AI-made", "Other")
KINDS = ("image", "video", "gif")                                   # Pictures, Clips, GIFs; Cards and Diagrams have no library yet (sessions 10 and 11)
KIND_LABEL = {"image": "Pictures", "video": "Clips", "gif": "GIFs"}
AI_TOOLS = ("ai_chatgpt", "ai_flow", "ai_local")
LOCK = threading.RLock()
SETTINGS_DEFAULT = {"allowed_licences": list(LICENCES), "default_licence": "", "warn_duplicates": True}


class LibraryError(ValueError):
    """A refusal with a message a person can act on."""


def _dir(shared):
    return os.path.join(shared, "library")


def _index_path(shared):
    return os.path.join(_dir(shared), "index.json")


def _load(shared):
    p = _index_path(shared)
    if not os.path.exists(p):
        return {"next": 1, "items": []}
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and isinstance(d.get("items"), list):
            return d
        raise ValueError("not an index")
    except (OSError, ValueError):
        keep = p + ".damaged"                                         # never overwrite a damaged index with an empty one: keep the raw file and say so
        try:
            if not os.path.exists(keep):
                shutil.copyfile(p, keep)
        except OSError:
            pass
        raise LibraryError("The library index file is damaged, so the library is not shown. The raw file was kept as library/index.json.damaged; nothing was changed.")


def _save(shared, d):
    store.atomic_write_json(_index_path(shared), d)


def settings_get(shared):
    try:
        with open(os.path.join(_dir(shared), "prefs.json"), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    out = json.loads(json.dumps(SETTINGS_DEFAULT))
    for k in out:
        if k in d:
            out[k] = d[k]
    return out


def settings_set(shared, value):
    os.makedirs(_dir(shared), exist_ok=True)
    store.atomic_write_json(os.path.join(_dir(shared), "prefs.json"), value)


def _clean(s, n):
    return M.clean_name(s, n)


def check_fields(f, allowed=LICENCES):
    """Validates the licence form. Returns the cleaned dict or raises LibraryError. Every refusal says what to fill in."""
    lic = (f.get("licence") or "").strip()
    if not lic:
        raise LibraryError("Choose a licence. A file with an unknown licence cannot be added.")
    if re.search(r"by[\s-]*sa", lic, re.I):
        raise LibraryError("CC BY-SA is not accepted: its share-alike rule does not fit a video you publish.")
    if lic not in LICENCES:
        raise LibraryError(f"Unknown licence '{_clean(lic, 30)}'. Choose one of: {', '.join(LICENCES)}.")
    if lic not in allowed:
        raise LibraryError(f"{lic} is switched off in Library settings.")
    out = {"licence": lic, "source": _clean(f.get("source"), 200), "author": _clean(f.get("author"), 120), "title": _clean(f.get("title"), 160),
           "source_url": _clean(f.get("source_url"), 400), "licence_note": _clean(f.get("licence_note"), 300), "ai_tool": (f.get("ai_tool") or "").strip()}
    if not out["source"]:
        raise LibraryError("Say where the file comes from (the Source field).")
    if lic == "CC BY":
        miss = [n for n, k in (("author", "author"), ("title", "title"), ("source link", "source_url")) if not out[k]]
        if miss:
            raise LibraryError("CC BY needs " + ", ".join(miss) + " so the credit line can be written.")
        if not re.match(r"https?://", out["source_url"], re.I):
            raise LibraryError("The source link must start with http:// or https://.")
    if lic == "Other" and not out["licence_note"]:
        raise LibraryError("Other needs a licence note: say why you may use this file.")
    if lic == "AI-made" and out["ai_tool"] not in AI_TOOLS:
        raise LibraryError("Say which tool made it (ChatGPT or Flow).")
    out["unverified"] = lic == "Other"
    return out


def credit_line(it):
    """The line Package prints for the item, '' when none is required."""
    if it["licence"] == "CC BY":
        return f'"{it["title"]}" by {it["author"]}, {it["source_url"]} (CC BY)'
    if it["licence"] == "Other":
        return f'{it["source"]}: {it["licence_note"]} (licence not verified)'
    return ""


def origin_fields(it):
    """The media-registry fields a library item becomes when it is used in a beat (media.ORIGINS). ai_class is always set (a render is blocked while it is empty); `credit` is the structured credit Package prints."""
    lic, label = it["licence"], _clean(it["title"] or it["name"], 60)
    credit = {"licence": "Other (licence not verified)" if lic == "Other" else lic, "source": it["source"], "author": it["author"], "title": it["title"] or it["name"], "url": it["source_url"]}
    if lic == "Own":
        return {"origin": "own", "ai_class": "none", "label": label}
    if lic == "AI-made":
        return {"origin": it["ai_tool"], "ai_class": "stylised", "label": label, "tool_note": "from the Library"}
    note = {"CC0": f"CC0, {it['source']}", "Public domain": f"Public domain, {it['source']}", "CC BY": credit_line(it), "Other": f"{it['source']}: {it['licence_note']} (licence not verified)"}[lic]
    return {"origin": "other", "ai_class": "none", "licence_note": _clean(note, 300), "label": label, "credit": credit}


def _view(shared, it):
    d = dict(it)
    d["credit"] = credit_line(it)
    d["credit_required"] = bool(d["credit"])
    d["kind_label"] = KIND_LABEL[it["kind"]]
    return d


def abs_path(shared, rel):
    return store.safe_join(_dir(shared), rel)


# ---------------------------------------------------------------- usage
def usage(root, sha8):
    """[{video, title, beats:[n]}] for every video that holds a media entry with this sha8 (beats = beats of its visual_plan showing it)."""
    out = []
    base = os.path.join(root, "channels")
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        for v in sorted(os.listdir(os.path.join(base, ch))):
            d = os.path.join(base, ch, v)
            try:
                with open(os.path.join(d, "media.json"), encoding="utf-8") as f:
                    items = json.load(f).get("items", [])
            except (OSError, ValueError):
                continue
            ids = {e["id"] for e in items if e.get("sha8") == sha8}
            if not ids:
                continue
            beats = []
            try:
                with open(os.path.join(d, "sections.json"), encoding="utf-8") as f:
                    plan = (json.load(f).get("visual_plan") or {}).get("beats", [])
                beats = sorted(r["beat"] for r in plan if r.get("show") == "media" and r.get("media_id") in ids)
            except (OSError, ValueError, KeyError, TypeError):
                pass
            title = v
            try:
                title = store.load_project(os.path.join(d, "project.json")).get("title") or v
            except (OSError, ValueError):
                pass
            out.append({"video": f"{ch}/{v}", "title": title, "beats": beats})
    return out


def usage_text(use):
    if not use:
        return ""
    parts = []
    for u in use:
        b = ", ".join(str(n) for n in u["beats"])
        parts.append(u["title"] + (f" (beat {b})" if len(u["beats"]) == 1 else f" (beats {b})" if u["beats"] else ""))
    return ", ".join(parts)


# ---------------------------------------------------------------- list / add / delete
def list_items(shared, root, kind=None, q="", licence="", used="", sort="newest"):
    """Rows for the page: filters kind / text / licence / used ('' any, 'yes', 'no'), counts per kind (before the other filters)."""
    items = _load(shared)["items"]
    counts = {k: sum(1 for i in items if i["kind"] == k) for k in KINDS}
    rows = []
    for it in items:
        if kind and it["kind"] != kind:
            continue
        if licence and it["licence"] != licence:
            continue
        hay = " ".join(str(it.get(k, "")) for k in ("name", "title", "source", "author", "licence", "orig_name")).lower()
        if q and q.lower() not in hay:
            continue
        v = _view(shared, it)
        v["used"] = usage(root, it["sha256"][:8])
        v["used_n"] = len(v["used"])
        v["used_text"] = usage_text(v["used"])
        if used == "yes" and not v["used_n"]:
            continue
        if used == "no" and v["used_n"]:
            continue
        rows.append(v)
    if sort == "name":
        rows.sort(key=lambda r: r["name"].lower())
    elif sort == "used":
        rows.sort(key=lambda r: (-r["used_n"], r["name"].lower()))
    else:
        rows.sort(key=lambda r: -int(r["id"][1:]))
    return {"rows": rows, "counts": counts, "total": len(rows)}


def find_duplicate(shared, sha256):
    return next((i for i in _load(shared)["items"] if i["sha256"] == sha256), None)


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def check_upload(shared, src, settings=None):
    """Before the licence form is filled: the file's sha256 and, when the library already holds the same bytes, that item (a warning, never a block)."""
    if not os.path.isfile(src):
        raise LibraryError("The uploaded file is gone: choose it again.")
    if os.path.getsize(src) == 0:
        raise LibraryError("That file is empty (0 bytes). Choose another file.")
    try:                                                                  # refuse a wrong type / hostile header NOW, before the licence form is filled
        pr = M.probe(src)
        if pr["kind"] == "gif":
            pr = {**pr, "frames": M.probe(src, count_packets=True)["frames"]}
        M.check_limits(pr, os.path.getsize(src))
    except M.MediaError as e:
        raise LibraryError(str(e))
    sha = file_sha256(src)
    dup = find_duplicate(shared, sha)
    warn = (settings or settings_get(shared)).get("warn_duplicates", True)
    return {"sha256": sha, "duplicate": _view(shared, dup) if dup and warn else None}


def add(shared, src, orig_name, fields):
    """Copies the file into the library, validates the COPY with the media rules (type, size, pixels, GIF frames), makes the poster, writes the index. Refuses before anything is written when the licence form is incomplete."""
    st = settings_get(shared)
    f = check_fields(fields, tuple(st["allowed_licences"]))
    if not os.path.isfile(src):
        raise LibraryError("The uploaded file is gone: add it again.")
    size = os.path.getsize(src)
    if size == 0:
        raise LibraryError("That file is empty (0 bytes). Choose another file.")
    if size > M.MAX_BYTES:
        raise LibraryError(f"The file is {size / 1e6:.0f} MB, the limit is {M.MAX_BYTES // 1024 // 1024} MB.")
    fdir = os.path.join(_dir(shared), "files")
    os.makedirs(fdir, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=fdir, prefix=".upload_", suffix=".part")
    os.close(fd)
    made = [tmp]
    try:
        shutil.copyfile(src, tmp)
        sha = file_sha256(tmp)
        try:
            p = M.probe(tmp)
            if p["kind"] == "gif":
                p = {**p, "frames": M.probe(tmp, count_packets=True)["frames"]}
            M.check_limits(p, size)
        except M.MediaError as e:
            raise LibraryError(str(e))
        with LOCK:
            d = _load(shared)
            lid = f"L{d['next']}"
            base = f"{lid}_{sha[:8]}"
            rel = f"files/{base}{p['ext']}"
            final = os.path.join(_dir(shared), rel)
            os.replace(tmp, final)
            made[:] = [final]
            prel = f"files/{base}.poster.jpg"
            M.make_poster(final, p, os.path.join(_dir(shared), prel))
            made.append(os.path.join(_dir(shared), prel))
            it = {"id": lid, "kind": p["kind"], "file": rel, "poster": prel, "sha256": sha, "size": size, "orig_name": _clean(orig_name, 80),
                  "name": _clean(fields.get("name"), 80) or f["title"] or _clean(os.path.splitext(orig_name or "")[0], 80) or lid, "w": p.get("display_w"), "h": p.get("display_h"),
                  "duration": p.get("duration") if p["kind"] != "image" else None, "added": time.strftime("%Y-%m-%d"), **f}
            d["items"].append(it)
            d["next"] += 1
            _save(shared, d)
            made.clear()
        return _view(shared, it)
    except Exception:
        for x in made:
            try:
                os.remove(x)
            except OSError:
                pass
        raise


def get(shared, lid):
    it = next((i for i in _load(shared)["items"] if i["id"] == lid), None)
    if it is None:
        raise LibraryError(f"There is no library item {lid}.")
    return it


def update(shared, lid, fields):
    """Edits name and licence data (re-validated with the same rules)."""
    with LOCK:
        d = _load(shared)
        it = next((i for i in d["items"] if i["id"] == lid), None)
        if it is None:
            raise LibraryError(f"There is no library item {lid}.")
        st = settings_get(shared)
        merged = {k: fields.get(k, it.get(k, "")) for k in ("licence", "source", "author", "title", "source_url", "licence_note", "ai_tool")}
        it.update(check_fields(merged, tuple(st["allowed_licences"])))
        if fields.get("name"):
            it["name"] = _clean(fields["name"], 80)
        _save(shared, d)
        return _view(shared, it)


def delete(shared, root, lid, confirm=False):
    """Removes the item and its files. A used item is refused until confirm=True (acceptance test 2). Videos keep their own copy of the file: only the library entry goes."""
    it = get(shared, lid)
    use = usage(root, it["sha256"][:8])
    if use and not confirm:
        raise LibraryError("This file is used in " + usage_text(use) + ". Deleting it from the Library does not remove it from those videos. Confirm to delete.")
    trash = os.path.join(_dir(shared), ".trash", lid)                       # soft delete: the files wait here so Undo works; entries older than a day are purged on the next delete
    with LOCK:
        d = _load(shared)
        d["items"] = [i for i in d["items"] if i["id"] != lid]
        os.makedirs(os.path.join(trash, "files"), exist_ok=True)
        for rel in (it["file"], it.get("poster")):
            if rel and os.path.exists(abs_path(shared, rel)):
                shutil.move(abs_path(shared, rel), os.path.join(trash, rel))
        store.atomic_write_json(os.path.join(trash, "item.json"), it)
        _save(shared, d)
        tdir = os.path.join(_dir(shared), ".trash")
        for old in os.listdir(tdir):
            if old != lid and time.time() - os.path.getmtime(os.path.join(tdir, old)) > 86400:
                shutil.rmtree(os.path.join(tdir, old), ignore_errors=True)
    return {"removed": it["id"], "used": use}


def undo_delete(shared, lid):
    """Puts a deleted item back (same id, same files). Refused when the id is taken or nothing waits in the trash."""
    trash = os.path.join(_dir(shared), ".trash", lid)
    try:
        with open(os.path.join(trash, "item.json"), encoding="utf-8") as f:
            it = json.load(f)
    except (OSError, ValueError):
        raise LibraryError("There is nothing to undo for that file.")
    with LOCK:
        d = _load(shared)
        if any(i["id"] == lid for i in d["items"]):
            raise LibraryError("That file is already back.")
        for rel in (it["file"], it.get("poster")):
            if rel and os.path.exists(os.path.join(trash, rel)):
                shutil.move(os.path.join(trash, rel), abs_path(shared, rel))
        d["items"].append(it)
        _save(shared, d)
    shutil.rmtree(trash, ignore_errors=True)
    return _view(shared, it)


def use_in_beat(S, lid, beat):
    """THIN wrapper over the existing media import (Session.attach_media): the file is copied into the open video, registered with the origin / licence fields the item maps to, and set on the beat.
    Scenes (session 8) can call this unchanged. Returns the media-registry entry."""
    it = get(S.shared, lid)
    src = abs_path(S.shared, it["file"])
    if not os.path.isfile(src):
        raise LibraryError("The library file is missing from the folder: delete this entry and add the file again.")
    try:
        return S.attach_media(int(beat), src, orig_name=it["orig_name"], **origin_fields(it))
    except M.MediaError as e:
        raise LibraryError(str(e))
