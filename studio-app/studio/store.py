"""Project files: atomic JSON, folder names, resume scan, and a local-to-Drive sync queue.

Rules (from the official Colab FAQ, read 2026-11-27): Drive access from Colab is slow and can hit quota errors,
"reduce read/writes from Drive", and interrupted moves can lose data. So everything is written to local disk first
and copied to Drive afterwards, one file at a time, verified by size, retried later on failure.
"""
import hashlib
import json
import os
import re
import shutil
import tempfile
import uuid
import threading
import time
import wave

from .textprep import fold

SCHEMA = 1
# The CTC aligner's word STARTS run late on real VoxCPM audio. By ear (sync preview, one clip, 2026-11-29) 0.20-0.25 s earlier looked right;
# against Whisper word times on 82 words the starts were 0.11 s late (stdev 0.08) and the ENDS matched (-0.04 s). So the shift applies to
# starts only. Positive = earlier. Re-measure with more clips.
DEFAULT_SUB_SHIFT = 0.0   # user, 2026-11-29: 0 is fine for sidecar and highlight; the range they like is 0-0.3. (Measured aligner start lateness vs Whisper ~0.11 s, n=1.)


# User listened (L4 GPU, 2026-11-29, n=1): chunks of ~200 chars had robotic words and slower pace (pace spread 12.6%, pitch 13.4%);
# ~380 chars (pace 3.4%, pitch 1.1%) and ~560 chars (6.0%, 0.9%) sounded good. 380 is the tested middle; prompt-continuation is required.
DEFAULT_MAX_CHUNK_CHARS = 380


def slug(s):
    """Letters, digits and underscores only; safe as a folder name on Drive."""
    out = re.sub(r"[^A-Za-z0-9]+", "_", fold(s).strip()).strip("_")
    if not out and re.search(r"\w", s):                                        # e.g. "日本語": a stable name instead of a shared empty one
        out = "u" + hashlib.sha1(s.strip().encode("utf-8")).hexdigest()[:8]
    return out


def folder_name(number, title):
    return f"EP{int(number):02d}_{slug(title) or 'Untitled'}"


def safe_join(root, *parts):
    """Join under root and refuse anything that escapes it (names come from user input)."""
    path = os.path.realpath(os.path.join(root, *parts))
    base = os.path.realpath(root)
    if path != base and not path.startswith(base + os.sep):
        raise ValueError("path escapes project folder")
    return path


UI_LK = threading.RLock()                         # ONE lock for read-modify-write of script_ui.json (heard/stale/undo marks): the Voice step and the Script page APIs both take it (v3-05, MAIN decision Q9)


class DamagedFile(ValueError):
    """A JSON file of the app cannot be read. The raw file was kept next to it as `<name>.damaged`; nothing was overwritten."""


def read_json(path, default, damaged="aside", kind=dict, sticky=False):
    """ONE reader for every app JSON file that is read, changed and written back (B3/B4/B19, v3-20). Missing file -> `default`.
    Unreadable JSON or the wrong top-level type (`kind`) -> the raw file is moved to `<path>.damaged` (never overwritten, never deleted) and DamagedFile is raised, so the
    operation that found it is refused with a clear message instead of writing defaults over the user's data. `sticky=True` (registries whose ids other files point to, e.g.
    media.json) keeps refusing while a `.damaged` copy exists and the file itself is missing."""
    bad = path + ".damaged"
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, kind):
            return d
        why = "wrong kind of content"
    except FileNotFoundError:
        if sticky and os.path.exists(bad):
            raise DamagedFile(f"{os.path.basename(path)} was damaged earlier: the raw file is kept as {os.path.basename(bad)}. Repair it and rename it back (or delete it to start empty), then try again.")
        return default
    except (OSError, ValueError) as e:
        if isinstance(e, OSError) and not isinstance(e, UnicodeDecodeError):
            raise                                                   # a real disk error is not "damaged": the caller's own handler reports it
        why = "not valid JSON"
    if damaged != "aside":
        raise DamagedFile(f"{os.path.basename(path)} is damaged ({why}).")
    n, dst = 0, bad
    while os.path.exists(dst):
        n += 1
        dst = f"{bad}.{n}"
    try:
        os.replace(path, dst)
    except OSError:
        dst = path
    raise DamagedFile(f"{os.path.basename(path)} is damaged ({why}), so nothing was saved. The raw file was kept as {os.path.basename(dst)}.")


def atomic_write_json(path, obj):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def atomic_write_text(path, text):
    """Same guarantee as atomic_write_json for a plain text file (temp file beside it, fsync, rename): a crash leaves the old file or the new one, never half."""
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp_", suffix=".txt")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def script_text(paragraphs):
    """The plain script file of a video: paragraphs separated by one blank line, one final newline. Same text the Script step shows."""
    return "\n\n".join(paragraphs) + "\n"


def load_project(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("project file is not a project object")                 # valid JSON of another kind ('[]', '5'): was an AttributeError that crashed the Home list
    sc = data.get("schema", 0)
    if not isinstance(sc, int) or isinstance(sc, bool) or sc > SCHEMA:                # B16: a text schema ("1") was a TypeError that no caller catches
        raise ValueError(f"project file is from a newer version or has a bad schema ({sc!r})")
    return data


def new_project(channel, number, title, paragraphs, voice_id, settings=None, pronunciations=None, voice_sig=None):
    return {
        "schema": SCHEMA, "channel": channel, "number": int(number), "title": title,
        "folder": folder_name(number, title), "voice_id": voice_id, "voice_sig": voice_sig,
        "settings": settings or {"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_shift": DEFAULT_SUB_SHIFT,
                                 "max_chunk_chars": DEFAULT_MAX_CHUNK_CHARS},
        "pronunciations": pronunciations or {},
        "paragraphs": [{"text": t, "flags": {"audio": True, "check": True, "subs": True},
                        "audio_file": None, "duration": None, "iters": None, "check_result": None, "words": None}
                       for t in paragraphs],
        "created": time.strftime("%Y-%m-%dT%H:%M:%S"), "updated": None,
    }


_RANGES = {"steps": (1, 50, True), "cfg": (0.5, 5.0, False), "pause": (0.0, 30.0, False), "chunk_gap": (0.0, 5.0, False),
           "max_chunk_chars": (100, 1000, True), "sub_shift": (-1.0, 1.0, False), "sub_end_shift": (-1.0, 1.0, False)}


def validate_project(d):
    """Checks a project dict that came from outside (import, Drive) and returns a clean copy. Raises ValueError with a plain message.
    Never trusts: types, numeric ranges (a huge value would allocate gigabytes), file paths (must stay inside the project folder)."""
    if not isinstance(d, dict):
        raise ValueError("project file is not a JSON object")
    if not isinstance(d.get("schema", 0), int) or d.get("schema", 0) > SCHEMA:
        raise ValueError(f"project file is from a newer version (schema {d.get('schema')})")
    paras = d.get("paragraphs")
    if not isinstance(paras, list) or not paras or len(paras) > 2000:
        raise ValueError("project needs 1 to 2000 paragraphs")
    out = {k: d.get(k) for k in ("channel", "title", "voice_id", "voice_sig", "created", "updated", "calibration", "auto_pronunciations")
           if k in d}
    out["schema"] = SCHEMA
    try:
        out["number"] = int(d.get("number", 1))
    except (TypeError, ValueError):
        raise ValueError("episode number must be a whole number")
    for k in ("channel", "title", "voice_id"):
        if not isinstance(d.get(k, ""), str):
            raise ValueError(f"{k} must be text")
    out["folder"] = folder_name(out["number"], d.get("title") or "")
    st = d.get("settings", {})
    if not isinstance(st, dict):
        raise ValueError("settings must be an object")
    clean = dict(st)
    for k, (lo, hi, is_int) in _RANGES.items():
        if k in st:
            v = st[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
                raise ValueError(f"setting {k} must be a number from {lo} to {hi}")
            clean[k] = int(v) if is_int else float(v)
    out["settings"] = clean
    pr = d.get("pronunciations", {})
    if not isinstance(pr, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in pr.items()):
        raise ValueError("pronunciations must map text to text")
    out["pronunciations"] = pr
    out["paragraphs"] = []
    for i, q in enumerate(paras):
        if not isinstance(q, dict) or not isinstance(q.get("text"), str) or len(q["text"]) > 20000:
            raise ValueError(f"paragraph {i + 1}: text missing or longer than 20000 characters")
        fl = q.get("flags", {})
        flags = {k: bool(fl.get(k, True)) if isinstance(fl, dict) else True for k in ("audio", "check", "subs")}
        af = q.get("audio_file")
        if af is not None:
            if not isinstance(af, str):
                raise ValueError(f"paragraph {i + 1}: audio_file must be text")
            safe_join("/project", af)                                   # raises if it escapes the project folder
        out["paragraphs"].append({**{k: q.get(k) for k in ("audio_file", "duration", "iters", "check_result", "words", "fingerprint", "seed",
                                                          "gen_settings")}, "text": q["text"], "flags": flags})
    return out


def export_project(p, with_progress=False):
    """JSON text of a project. By default only the script + settings + voice + pronunciations (portable); with_progress keeps audio paths/words."""
    d = validate_project(p)
    if not with_progress:
        for q in d["paragraphs"]:
            q.update(audio_file=None, duration=None, iters=None, check_result=None, words=None, fingerprint=None, seed=None, gen_settings=None)
        d["calibration"] = None
    return json.dumps(d, ensure_ascii=False, indent=2)


def import_project(text):
    try:
        d = json.loads(text)
    except ValueError as e:
        raise ValueError(f"not valid JSON: {e}")
    return validate_project(d)


def audio_ok(path):
    """A finished paragraph file exists and is a readable, non-empty WAV (guards against half-written files)."""
    try:
        if os.path.getsize(path) < 64:
            return False
        with wave.open(path, "rb") as w:
            return w.getnframes() > 0
    except (OSError, wave.Error, EOFError):
        return False


def scan_resume(project, project_dir):
    """Which paragraphs already have usable audio on disk? Returns list of bools and fixes the project dict."""
    done = []
    for p in project["paragraphs"]:
        f = p.get("audio_file")
        ok = bool(f) and audio_ok(safe_join(project_dir, f))
        if not ok:
            p["audio_file"], p["duration"] = None, None
        done.append(ok)
    return done


PENDING_FILE = ".sync_pending.json"                              # inside the local video folder; never copied to Drive, never listed in a manifest


class SyncQueue:
    """Copies files from `local_root` to `remote_root` (Drive) one at a time; failures stay queued.
    The pending list is also written to `<local_root>/.sync_pending.json` (atomic), so it survives a restart of the app (storage session)."""

    def __init__(self, local_root, remote_root, copy=shutil.copy2, persist=True, on_idle=None, guard=None, skip=None):
        self.local, self.remote, self._copy = local_root, remote_root, copy
        self.guard, self.skip = guard, skip                           # guard() -> None when Drive may be written, else a reason; skip(rel) -> True for files that must not be copied (an archived stub's manifest)
        self._lk, self._ver = threading.RLock(), {}                   # one lock for the pending list (request threads enqueue, the hub thread copies); a version per file catches 'changed while copying'
        self.pending, self.failed, self.done, self.skipped = [], {}, [], []
        self.last_error = None
        self.persist = persist
        self.on_idle = on_idle                                          # called (local_root) once when everything queued is copied: the manifest writer
        self._dirty = False
        if persist:
            self._load_pending()

    # ---- durable pending list
    def _pending_path(self):
        return os.path.join(self.local, PENDING_FILE)

    def _load_pending(self):
        try:
            with open(self._pending_path(), encoding="utf-8") as f:
                d = json.load(f)
            for rel in d.get("pending", []) if isinstance(d, dict) else []:
                try:
                    safe_join(self.local, rel)
                except (ValueError, TypeError):
                    continue                                            # a tampered entry is dropped, never copied
                if rel not in self.pending:
                    self.pending.append(rel)
        except (OSError, ValueError):
            pass                                                        # no file or a damaged one: start empty; compare_with_remote() re-finds differences

    def _save_pending(self):
        if not self.persist or not os.path.isdir(self.local):
            return
        try:
            if self.pending:
                atomic_write_json(self._pending_path(), {"schema": 1, "pending": list(self.pending)})
            elif os.path.exists(self._pending_path()):
                os.unlink(self._pending_path())
        except OSError:
            pass                                                        # a full disk must not stop generation; the in-memory list still works

    def compare_with_remote(self, files=None):
        """Re-queue every local file that is missing on Drive or differs in size (after a restart or a reconnect). `files` = relative paths to check (default: all
        real files in the folder). Returns the list queued."""
        queued = []
        rels = files if files is not None else [r for r in _walk_rel(self.local) if not r.startswith(".")]
        for rel in rels:
            if os.path.basename(rel).startswith(".") or rel == PENDING_FILE:
                continue
            src, dst = safe_join(self.local, rel), os.path.join(self.remote, rel)
            if not os.path.isfile(src):
                continue
            try:
                same = os.path.isfile(dst) and os.path.getsize(dst) == os.path.getsize(src)
            except OSError:
                same = False
            if not same and rel not in self.pending:
                self.pending.append(rel)
                queued.append(rel)
        if queued:
            self._save_pending()
        return queued

    def failed_counts(self):
        """Copy of the failure counters, taken under the queue lock (B7: the copy thread changes the dict while the status poll reads it)."""
        with self._lk:
            return list(self.failed.values())

    def enqueue(self, rel):
        safe_join(self.local, rel)
        with self._lk:
            self._ver[rel] = self._ver.get(rel, 0) + 1                   # every enqueue is a new version: a copy that started earlier does not count as done
            if rel not in self.pending and rel not in self.done:
                self.pending.append(rel)
            elif rel in self.done:                                   # changed again after being copied
                self.done.remove(rel)
                self.pending.append(rel)
            if rel != "manifest.json":
                self._dirty = True                                   # the manifest is rewritten when the queue drains
            self._save_pending()

    def run_once(self, max_files=None):
        n = 0
        if self.pending and self.guard:
            why = self.guard()
            if why:
                self.last_error = why                                    # Drive is not there: nothing is copied, nothing is dropped, the files stay queued
                return 0
        for rel in list(self.pending):
            if max_files is not None and n >= max_files:
                break
            src, dst = safe_join(self.local, rel), os.path.join(self.remote, rel)
            if self.skip and self.skip(rel):
                with self._lk:
                    self.pending.remove(rel) if rel in self.pending else None
                    self.skipped.append(rel)
                continue
            if not os.path.exists(src):                                  # deleted or replaced since it was queued: nothing to copy, do not retry forever
                with self._lk:
                    self.pending.remove(rel) if rel in self.pending else None
                    self.skipped.append(rel)
                continue
            tmp = os.path.join(os.path.dirname(dst), ".tmp_" + uuid.uuid4().hex[:10] + "_" + os.path.basename(dst))      # unique (B6)
            with self._lk:
                ver = self._ver.get(rel, 0)
            try:
                s0 = os.stat(src)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                self._copy(src, tmp)                                     # copy beside the target, then rename: an interrupted copy never leaves a truncated file
                if os.path.getsize(tmp) != os.path.getsize(src):
                    raise OSError("size mismatch after copy")
                s1 = os.stat(src)
                with self._lk:
                    changed = (s1.st_size, s1.st_mtime_ns) != (s0.st_size, s0.st_mtime_ns) or self._ver.get(rel, 0) != ver
                    if changed:                                          # the file was edited while it copied: Drive would be stale. Keep it queued, copy again next round
                        try:
                            os.remove(tmp)
                        except OSError:
                            pass
                        n += 1
                        continue
                    os.replace(tmp, dst)
                    self.pending.remove(rel) if rel in self.pending else None
                    self.done.append(rel)
                    self.failed.pop(rel, None)
            except Exception as e:                                       # any failure (not only OSError) keeps the file queued and the loop alive
                with self._lk:                                           # B7: `failed` is read by the status poll on another thread
                    self.failed[rel] = self.failed.get(rel, 0) + 1
                self.last_error = f"{type(e).__name__}: {e}"
                try:
                    os.remove(tmp)
                except OSError:
                    pass
            n += 1
        with self._lk:
            self._save_pending()
            idle = not self.pending and self._dirty and self.on_idle
            if idle:
                self._dirty = False
        if idle:
            try:
                self.on_idle(self.local)                                 # writes manifest.json ...
                if os.path.isfile(os.path.join(self.local, "manifest.json")):
                    self.enqueue("manifest.json")                        # ... and queues it (its own enqueue does not set _dirty)
            except Exception as e:
                self.last_error = f"manifest: {type(e).__name__}: {e}"
        return n

    @property
    def state(self):
        return "ok" if not self.pending else "copying"

    def start(self, interval=2.0):
        """Copies in a background thread so the UI and generation never wait for Drive. Safe to call once."""
        import threading
        if getattr(self, "_thread", None):
            return
        self._stop = threading.Event()
        self._lock = threading.Lock()

        def loop():
            while not self._stop.is_set():
                with self._lock:
                    self.run_once(max_files=5)
                self._stop.wait(interval)
        self._thread = threading.Thread(target=loop, daemon=True)
        self._thread.start()

    def flush(self, timeout=60.0):
        """Waits until everything queued is copied (call before ending a session). True if all copied."""
        end = time.time() + timeout
        while self.pending and time.time() < end:
            if getattr(self, "_thread", None):
                time.sleep(0.05)
            else:
                self.run_once()
        return not self.pending

    def stop(self):
        if getattr(self, "_thread", None):
            self._stop.set()
            self._thread.join(5)
            self._thread = None


def _walk_rel(base):
    for dp, dn, fn in os.walk(base):
        dn[:] = [d for d in dn if not d.startswith(".")]
        for f in fn:
            yield os.path.relpath(os.path.join(dp, f), base).replace(os.sep, "/")


def restore_project(remote_dir, local_dir):
    """After a Colab reset /content is empty: copy the project folder back from Drive (only files that are missing or differ in size),
    then the engine's resume scan decides which paragraphs are usable. Returns the list of files copied."""
    copied = []
    for base, _, files in os.walk(remote_dir):
        for f in files:
            if f.startswith(".tmp_") or f.endswith(".part"):
                continue
            src = os.path.join(base, f)
            rel = os.path.relpath(src, remote_dir)
            dst = safe_join(local_dir, rel)
            if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src) or os.path.getmtime(src) > os.path.getmtime(dst) + 1:   # same-size edits count too
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
                copied.append(rel)
    return copied


# ---- named presets (subtitle style, voice settings, ...) reusable across videos
def preset_path(root, kind, name):
    k, n = slug(kind), slug(name)
    if not k or not n:
        raise ValueError("preset needs a kind and a name with letters or digits")
    return safe_join(root, "presets", k, n + ".json")


def save_preset(root, kind, name, data):
    """Saves under a slug of the name; saving the same name again replaces it."""
    atomic_write_json(preset_path(root, kind, name), {"schema": SCHEMA, "kind": kind, "name": name.strip(), "data": data})


def load_preset(root, kind, name):
    return load_project(preset_path(root, kind, name))["data"]


def list_presets(root, kind):
    d = os.path.join(root, "presets", slug(kind))
    out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if f.endswith(".json"):
            try:
                out.append(load_project(os.path.join(d, f))["name"])
            except (OSError, ValueError, KeyError, TypeError):                       # B17: one damaged preset must not break the list; it is skipped (the file stays where it is)
                continue
    return out


# ---- channel defaults (Inspector scope "Default"): one file per section, used by videos that have no value of their own
def default_path(root, section):
    k = slug(section)
    if not k:
        raise ValueError("default needs a section name")
    return safe_join(root, "defaults", k + ".json")


def save_default(root, section, data):
    atomic_write_json(default_path(root, section), {"schema": SCHEMA, "section": section, "data": data})


def load_default(root, section):
    """The channel default data of a section, or None when none was saved (or the file is unreadable)."""
    p = default_path(root, section)
    if not os.path.exists(p):
        return None
    try:
        return load_project(p)["data"]
    except (OSError, ValueError, KeyError):
        return None


def delete_default(root, section):
    p = default_path(root, section)
    if os.path.exists(p):
        os.unlink(p)


def delete_preset(root, kind, name):
    os.unlink(preset_path(root, kind, name))


# ---- Drive layout (decided 2026-11-29)
# VoxCPM_Studio/
#   voices/<voice_id>/            ref clips + voice.json (name, consent note, chosen clip, calibration)
#   presets/<kind>/<name>.json    subtitle styles, voice settings
#   pronunciations.json           your shared overrides (a video can add its own on top)
#   cache/                        cmudict.dict, pronunciations_auto.json (safe to delete)
#   channels/<Channel>/channel.json  and  channels/<Channel>/<EP01_Title>/ (project.json, audio/, subtitles, words.json, preview.html)
def voice_dir(root, voice_id):
    return safe_join(root, "voices", slug(voice_id) or "voice")


def video_dir(root, channel, number, title):
    ch = slug(channel)
    if not ch:
        raise ValueError("channel needs a name with letters or digits")
    return safe_join(root, "channels", ch, folder_name(number, title))


def shared_file(root, name):
    return safe_join(root, name)
