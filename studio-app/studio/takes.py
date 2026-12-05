"""Takes of a paragraph (v3-05 Voice step). The engine owns `audio/pNN.wav` (the CURRENT clip, everything downstream reads it). A take is a COPY of a finished clip kept in `audio/takes/pNN_tK.wav`,
described in `takes.json` ({"p07": [{"id","file","seed","duration","made","fp","sig"}], ...}). At most MAX_TAKES per paragraph; when a new one arrives the oldest take that is not the current clip goes.
Crash safety: copies go to `<name>.part` and are renamed (the manifest ignores .part); takes.json is written atomically AFTER the wav; `sync()` is idempotent, so a kill between the clip and its take record is
repaired the next time the page asks (the current clip is recorded then). The takes file never decides what is current: the engine's `audio_file` does."""
import os
import shutil
import threading
import time

from . import audio, store

FILE = "takes.json"
MAX_TAKES = 3
_LK = threading.RLock()


def _key(i):
    return f"p{i + 1:02d}"


def _load(d):
    try:
        import json
        with open(os.path.join(d, FILE), encoding="utf-8") as f:
            x = json.load(f)
        return x if isinstance(x, dict) else {}
    except (OSError, ValueError):
        return {}


def load_all(d):
    """The whole takes.json as a dict (empty when missing or damaged)."""
    return _load(d)


def _save(d, data, enq=None):
    store.atomic_write_json(os.path.join(d, FILE), data)
    if enq:
        enq(FILE)


def _sig(path):
    st = os.stat(path)
    return f"{st.st_size}:{int(st.st_mtime * 1000)}"


def listing(d, i):
    """Takes of paragraph i that still exist on disk (newest last). Entries whose file vanished are dropped from the list (not from disk: there is nothing there)."""
    out = []
    for t in _load(d).get(_key(i), []):
        f = t.get("file")
        try:
            if f and os.path.isfile(store.safe_join(d, f)):
                out.append(t)
        except ValueError:
            continue
    return out


def _copy_atomic(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".part"
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)


def sync(d, i, q, fp, seed, enq=None):
    """Make sure the paragraph's CURRENT clip has a take record. Returns True when something was recorded. Cheap when nothing changed (one stat)."""
    rel = q.get("audio_file")
    if not rel:
        return False
    try:
        src = store.safe_join(d, rel)
        sig = _sig(src)
    except (OSError, ValueError):
        return False
    with _LK:
        data = _load(d)
        k = _key(i)
        cur = [t for t in data.get(k, []) if isinstance(t, dict)]
        if any(t.get("sig") == sig and t.get("fp") == fp for t in cur):
            return False
        n = max([t.get("id", 0) for t in cur] + [0]) + 1
        name = f"audio/takes/{k}_t{n}.wav"
        _copy_atomic(src, store.safe_join(d, name))
        cur.append({"id": n, "file": name, "seed": seed, "duration": round(q.get("duration") or 0, 2), "made": time.strftime("%H:%M"), "fp": fp, "sig": sig})
        dropped = []
        while len(cur) > MAX_TAKES:                           # oldest goes (the newest one is the current clip, never dropped)
            dropped.append(cur.pop(0))
        data[k] = cur
        _save(d, data, enq)                                   # the record is written after the wav and before the old file goes
        if enq:
            enq(name)
        for t in dropped:
            try:
                os.remove(store.safe_join(d, t["file"]))
            except (OSError, ValueError):
                pass
        return True


def use(d, i, take_id, q, fp, enq=None):
    """Make a take the current clip: copy it over `audio_file` atomically. Refused (ValueError, plain message) for a take made from other text or another voice."""
    with _LK:
        t = next((x for x in listing(d, i) if x.get("id") == take_id), None)
        if t is None:
            raise ValueError("That take no longer exists.")
        if t.get("fp") != fp:
            raise ValueError("That take was made from earlier text or another voice, so it cannot be used. Make a new clip.")
        rel = f"audio/p{i + 1:02d}.wav"
        src = store.safe_join(d, t["file"])
        x, sr = audio.read_wav(src)                           # refuses a damaged take before it replaces anything
        if not len(x):
            raise ValueError("That take is empty, so it cannot be used.")
        _copy_atomic(src, store.safe_join(d, rel))
        t["sig"] = _sig(store.safe_join(d, rel))              # the current clip is now this take's copy: no duplicate record on the next sync
        data = _load(d)
        data[_key(i)] = [({**u, "sig": t["sig"]} if u.get("id") == take_id else u) for u in data.get(_key(i), [])]
        _save(d, data, enq)
        if enq:
            enq(rel)
        return t, rel, round(len(x) / sr, 2)


def current_id(d, i, q):
    """Which take is the current clip (matched by the clip file's signature), or None."""
    rel = q.get("audio_file")
    if not rel:
        return None
    try:
        sig = _sig(store.safe_join(d, rel))
    except (OSError, ValueError):
        return None
    for t in listing(d, i):
        if t.get("sig") == sig:
            return t["id"]
    return None


def last_file(d, i):
    """The newest take's file (relative path) or None: the old clip that keeps playing while a new one is made."""
    ts = listing(d, i)
    return ts[-1]["file"] if ts else None


def remove(d, i, take_id, enq=None):
    """Delete one take (never the current clip: the caller checks). Removes the file, then the record; a kill between the two leaves a record without a file, which listing() ignores."""
    with _LK:
        data = _load(d)
        k = _key(i)
        t = next((x for x in data.get(k, []) if x.get("id") == take_id), None)
        if t is None:
            raise ValueError("That take no longer exists.")
        try:
            os.remove(store.safe_join(d, t["file"]))
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as e:
            raise ValueError(f"The take could not be deleted: {e}")
        data[k] = [x for x in data[k] if x.get("id") != take_id]
        _save(d, data, enq)
