"""Deleted styles (v3-14): a synced "deleted" record per style, 30 days of Undo, and the Drive copy is NEVER removed (USER 2026-12-07, ORCHESTRATION_V3 answer 3).

Why a record and not just an unlink: SyncHub.pull_shared copies every style file that is on Drive and not local at startup and never deletes, so a local-only delete would come back after the
next restart. A record `<styles>/_deleted/<kind>/<id>.json` says "this exact file was deleted" (sha1 of its bytes, plus the sha1 of the Drive copy that existed at that moment) and CARRIES the
full text of the file, so Restore never depends on Drive. pull_shared skips a Drive file only when its bytes equal a deleted one: a NEW style that reuses the id has different bytes and comes
through. Records are state files ("deleted" / "restored"), never removed, because the sync queue can only copy.

`base` = the styles folder of the kind: <root>/styles (cards, diagrams, subtitles; queued for Drive) or <shared>/styles (looks, which live straight on Drive). A second copy of every deleted file
also goes to <root>/.trash/styles/ (another disk than Drive on Colab)."""
import hashlib
import json
import os
import time

from . import store

DAYS = 30
KINDS = ("subtitles", "looks", "cards", "diagrams")
DIR = "_deleted"


def sha(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def dir_of(base, kind):
    return os.path.join(base, DIR, kind)


def _path(base, kind, sid):
    return store.safe_join(dir_of(base, kind), sid + ".json")


def read_record(base, kind, sid):
    try:
        with open(_path(base, kind, sid), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) and isinstance(d.get("text"), str) else None


def records(base, kind):
    """-> [record] newest first (every state)."""
    d, out = dir_of(base, kind), []
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if fn.endswith(".json") and not fn.startswith("."):
            r = read_record(base, kind, fn[:-5])
            if r is not None:
                out.append({**{k: v for k, v in r.items()}, "id": fn[:-5]})
    out.sort(key=lambda r: -float(r.get("at") or 0))
    return out


def write_record(base, kind, sid, text, name, state="deleted", now=None, drive_sha=None, used_n=None):
    now = now or time.time()
    rec = {"schema": 1, "kind": kind, "id": sid, "name": name, "state": state, "at": now, "purge_after": now + DAYS * 86400, "sha": sha(text), "drive_sha": drive_sha, "used_n": used_n, "text": text}
    store.atomic_write_json(_path(base, kind, sid), rec)
    return rec


def mark_restored(base, kind, sid, now=None):
    r = read_record(base, kind, sid)
    if r is None:
        return
    r.update({"state": "restored", "at": now or time.time()})
    store.atomic_write_json(_path(base, kind, sid), r)


def deleted_shas(base, kind):
    """{sha of the bytes of every style that is currently deleted} (the bytes that were local, and the ones that were on Drive)."""
    out = set()
    for r in records(base, kind):
        if r.get("state") == "deleted":
            out.update(x for x in (r.get("sha"), r.get("drive_sha")) if isinstance(x, str))
    return out


def blocked(base, kind, text):
    """True when a style file with these bytes was deleted and not restored: it must not come back from Drive or from the old presets."""
    return sha(text) in deleted_shas(base, kind)


def live(base, kind, now=None):
    """Records Recently deleted shows: state deleted, inside the 30 days (older ones stay on disk and on Drive, untouched, and simply stop being listed)."""
    now = now or time.time()
    return [r for r in records(base, kind) if r.get("state") == "deleted" and float(r.get("purge_after") or 0) >= now]


def trash_copy(root, kind, sid, text, now=None):
    """The extra local copy before a delete: <root>/.trash/styles/<kind>/<id>-<unix>.json. -> path."""
    d = os.path.join(root, ".trash", "styles", kind)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f"{sid}-{int(now or time.time())}.json")
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    return p


def pull_records(drive_base, base, kind):
    """After a restart on a fresh runtime: copy the records that are on Drive and not here (never overwrites a local one). -> names copied."""
    src, dst, got = dir_of(drive_base, kind), dir_of(base, kind), []
    if not os.path.isdir(src):
        return got
    os.makedirs(dst, exist_ok=True)
    for fn in sorted(os.listdir(src)):
        if fn.endswith(".json") and not fn.startswith(".") and not os.path.exists(os.path.join(dst, fn)):
            try:
                import shutil
                shutil.copy2(os.path.join(src, fn), os.path.join(dst, fn))
                got.append(fn)
            except OSError:
                pass
    return got
