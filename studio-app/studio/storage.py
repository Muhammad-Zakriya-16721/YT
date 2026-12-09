"""Storage session (v3-19): per-video manifest, Drive verification, Archive / lazy Restore, soft delete, the sync hub, the Files list. No Gradio.

Design rules (research: notes/research/storage_2026.md):
- Work happens on local disk, Drive is a verified copy. A video is removed locally ONLY after every file of its manifest was read back from Drive with the same size AND sha256.
- Copies are copy-then-rename, never moves (Colab FAQ: an interrupted move can lose data).
- Nothing on Drive is ever deleted by this module (soft delete only moves the LOCAL folder to `.trash` and records it in `<shared>/trash.json`).
- Archived video = local folder holding only `manifest.json` (a stub); Home lists it from that file.
"""
import hashlib
import json
import os
import shutil
import threading
import time
import uuid

from . import store, style_trash

MANIFEST = "manifest.json"
RESTORING = ".restoring"
TRASH = ".trash"
TRASH_INDEX = "trash.json"
LAST_OPENED = "last_opened.json"
FORMAT = 1
APP_VERSION = "IA v3"
PURGE_DAYS = 30
SKIP_PREFIX = (".tmp_",)
SKIP_SUFFIX = (".part",)
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp")


class StorageError(ValueError):
    """Message is written for a person (shown in a dialog or toast)."""


class StorageDamaged(StorageError):
    """A final state: the Drive copy does not match its manifest. Retry cannot help (the UI shows no Retry)."""


class Crash(BaseException):
    """Test hook only: simulates the process being killed at a named step (BaseException so no `except Exception` swallows it)."""


FAULT = None                                    # tests set e.g. "archive:after_stub"; production never does


def _fault(point):
    if FAULT == point:
        raise Crash(point)


SENTINEL = ".voice_studio_drive"
ALLOW_SAME_DEVICE = False                       # tests only: their 'Drive' is a temp folder on the same disk

_LOCKS, _LOCKS_GUARD = {}, threading.Lock()


def mark_drive(drive_root, mount_point=None):
    """Called by the Colab cell once Drive is mounted: writes the sentinel that proves this folder is the real Drive (never created in a folder that merely exists on the local disk).
    With `mount_point` (e.g. /content/drive) the mount must really be a mount."""
    if mount_point is not None and not os.path.ismount(mount_point):
        raise StorageError(f"{mount_point} is not mounted: Drive is not connected, so nothing was marked.")
    if not os.path.isdir(drive_root):
        raise StorageError("The Drive folder does not exist.")
    p = os.path.join(drive_root, SENTINEL)
    if not os.path.exists(p):
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"note": "Voice Studio Drive folder marker. Do not delete.", "mount_point": mount_point}, f)


def drive_ok(root, drive_root):
    """(ok, reason). Drive counts as connected only when the folder exists, carries the sentinel, and is not the local studio folder (or inside it / around it)."""
    if not drive_root:
        return False, "No Drive folder is connected to this run, so archiving and restoring are off. Everything stays on this disk."
    d, r = os.path.realpath(drive_root), os.path.realpath(root)
    if d == r or d.startswith(r + os.sep) or r.startswith(d + os.sep):
        return False, "The Drive folder is the same as the local studio folder, so it would not be a second copy. Archiving is off."
    if not os.path.isdir(d):
        return False, "The Drive folder is not there (Drive is not mounted). Nothing is copied or removed until it is back."
    if not os.path.isfile(os.path.join(d, SENTINEL)):
        return False, "This folder is not marked as your mounted Drive (marker missing). Nothing is copied or removed until the notebook marks it."
    try:
        same_dev = os.stat(d).st_dev == os.stat(r).st_dev
    except OSError:
        same_dev = False
    if same_dev and not ALLOW_SAME_DEVICE:                                # a real Drive mount is another device than the runtime disk; the same device means a plain folder
        try:
            with open(os.path.join(d, SENTINEL), encoding="utf-8") as f:
                mp = (json.load(f) or {}).get("mount_point")
        except (OSError, ValueError, AttributeError):
            mp = None
        if not (isinstance(mp, str) and mp and os.path.ismount(mp) and (d == os.path.realpath(mp) or d.startswith(os.path.realpath(mp) + os.sep))):
            return False, "The Drive folder is on the same disk as the studio folder, so it is not a separate copy (Drive is not mounted). Nothing is copied or removed."
    return True, None


def _vlock(vdir):
    with _LOCKS_GUARD:
        return _LOCKS.setdefault(os.path.abspath(vdir), threading.Lock())


# ------------------------------------------------------------------ files and manifest
def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def _skip(rel):
    base = os.path.basename(rel)
    return base.startswith(".") or base.startswith(SKIP_PREFIX) or base.endswith(SKIP_SUFFIX) or rel == MANIFEST


def list_files(vdir):
    """Relative paths (forward slashes) of every real file of a video, sorted. Dot files, temp copies and the manifest itself are not listed."""
    out = []
    for dp, dn, fn in os.walk(vdir):
        dn[:] = sorted(d for d in dn if not d.startswith("."))
        for f in sorted(fn):
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, vdir).replace(os.sep, "/")
            if not _skip(rel) and not os.path.islink(full):          # a symlink could point at another video or at a system file: never listed, hashed, exported or served
                out.append(rel)
    return sorted(out)


def _is_noise(rel):
    """Files this app itself makes and may delete without a second thought: the pending list and half-finished temp copies."""
    base = os.path.basename(rel)
    return base == store.PENDING_FILE or base.startswith(".tmp_")


def all_files(vdir):
    """EVERY real file under a folder (dot files, dot folders, .part, .restore_conflict included; symlinks and our own noise excluded; the folder-level manifest.json and .restoring marker excluded).
    list_files() is what a video IS; all_files() is what could be LOST."""
    out = []
    for dp, dn, fn in os.walk(vdir):
        dn.sort()
        for f in sorted(fn):
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, vdir).replace(os.sep, "/")
            if os.path.islink(full) or _is_noise(rel) or rel in (MANIFEST, RESTORING):
                continue
            out.append(rel)
    return sorted(out)


def _plain_project(vdir):
    """The project of a video folder, or a plain-language StorageError (never a raw JSON error)."""
    try:
        return store.load_project(os.path.join(vdir, "project.json"))
    except (OSError, ValueError):
        raise StorageError("This video's project file cannot be read, so it cannot be handled safely. Nothing was changed. Open the folder in Drive or restore a backup.")


def thumbnail_of(files):
    """The first picture file (media/ first, then the folder root), or None. A reference only; the file is a normal member of `files`."""
    for pre in ("media/", ""):
        for rel in files:
            if rel.startswith(pre) and rel.lower().endswith(IMAGE_EXT) and (pre or "/" not in rel):
                return rel
    return None


def build_manifest(vdir, prev=None, summary=None, now=None):
    """The manifest dict of a LOCAL video folder. sha256 is reused from `prev` when size and mtime did not change (a 600 MB render is hashed once)."""
    pj = os.path.join(vdir, "project.json")
    proj = store.load_project(pj)
    old = {f["path"]: f for f in (prev or {}).get("files", []) if isinstance(f, dict) and "path" in f}
    files = []
    for rel in list_files(vdir):
        p = os.path.join(vdir, rel)
        st = os.stat(p)
        o = old.get(rel)
        if o and o.get("size") == st.st_size and o.get("mtime_ns") == st.st_mtime_ns and o.get("sha256"):
            sha = o["sha256"]
        else:
            sha = sha256_file(p)
        files.append({"path": rel, "size": st.st_size, "sha256": sha, "mtime": round(st.st_mtime, 3), "mtime_ns": st.st_mtime_ns})
    return {"format": FORMAT, "app": "Voice Studio", "app_version": APP_VERSION, "written": now or time.strftime("%Y-%m-%dT%H:%M:%S"),
            "title": proj.get("title"), "channel": proj.get("channel"), "number": proj.get("number"), "folder": os.path.basename(vdir.rstrip("/")),
            "paras": len(proj.get("paragraphs") or []), "summary": summary, "thumbnail": thumbnail_of([f["path"] for f in files]), "files": files,
            "bytes": sum(f["size"] for f in files)}


def _clean_summary(sm):
    """The step summary a manifest keeps (Home reads it for an archived row). Anything that is not exactly that shape becomes None: a damaged or hand-edited manifest must never crash a list."""
    if not isinstance(sm, dict):
        return None
    steps = sm.get("steps")
    if not isinstance(steps, list) or not steps or not all(isinstance(x, dict) and isinstance(x.get("key"), str) and isinstance(x.get("label"), str) and isinstance(x.get("state"), str) for x in steps):
        return None
    if not isinstance(sm.get("done_n"), int) or not isinstance(sm.get("total"), int) or not isinstance(sm.get("step"), str) or not isinstance(sm.get("step_label"), str):
        return None
    return sm


def read_manifest(vdir):
    """The manifest of a folder, or None when missing / damaged / not a manifest. Never raises. Text fields are type-checked; a summary of the wrong shape is dropped (not trusted)."""
    try:
        with open(os.path.join(vdir, MANIFEST), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("files"), list):
        return None
    for k in ("title", "channel", "folder", "written", "deleted_at"):
        if d.get(k) is not None and not isinstance(d.get(k), str):
            return None
    for k in ("number", "paras", "bytes"):
        if d.get(k) is not None and (isinstance(d.get(k), bool) or not isinstance(d.get(k), int)):
            d[k] = None
    good = []
    for f in d["files"]:
        if isinstance(f, dict) and isinstance(f.get("path"), str) and isinstance(f.get("size"), int) and isinstance(f.get("sha256"), str):
            try:
                store.safe_join(vdir, f["path"])
            except ValueError:
                return None                                     # a manifest naming a path outside the folder is refused as a whole
            good.append(f)
        else:
            return None                                         # one malformed entry: the manifest cannot be trusted to verify anything
    d["files"] = good
    d["summary"] = _clean_summary(d.get("summary"))
    return d


def manifest_state(vdir):
    """'none' (no manifest.json), 'ok', or 'damaged' (a manifest.json that cannot be trusted)."""
    if not os.path.isfile(os.path.join(vdir, MANIFEST)):
        return "none"
    return "ok" if read_manifest(vdir) is not None else "damaged"


def write_manifest(vdir, summary=None, extra=None):
    """Rebuild from disk (re-using hashes of the previous one) and write atomically. Returns the manifest."""
    prev = read_manifest(vdir)
    if summary is None and prev:
        summary = prev.get("summary")
    m = build_manifest(vdir, prev, summary)
    if extra:
        m.update(extra)
    store.atomic_write_json(os.path.join(vdir, MANIFEST), m)
    return m


def verify_files(base, manifest, check_sha=True, only=None):
    """[(path, reason)] for every manifest file that is missing under `base`, has another size or (check_sha) another sha256. Empty = verified."""
    bad = []
    for f in manifest["files"]:
        if only is not None and f["path"] not in only:
            continue
        p = store.safe_join(base, f["path"])
        try:
            if not os.path.isfile(p):
                bad.append((f["path"], "missing"))
            elif os.path.getsize(p) != f["size"]:
                bad.append((f["path"], "size differs"))
            elif check_sha and f["sha256"] and sha256_file(p) != f["sha256"]:
                bad.append((f["path"], "content differs (sha256)"))
        except OSError as e:
            bad.append((f["path"], f"unreadable: {e}"))
    return bad


# ------------------------------------------------------------------ state of a video folder
def state_of(vdir):
    """local | drive (archived stub) | restoring (interrupted or running restore) | damaged (a stub whose manifest.json cannot be read) | missing."""
    if os.path.exists(os.path.join(vdir, RESTORING)):
        return "restoring"
    if os.path.isfile(os.path.join(vdir, "project.json")):
        return "local"                                              # a crash after the stub was written but before project.json went: still complete, recover() clears the flag
    ms = manifest_state(vdir)
    if ms == "ok":
        return "drive"
    return "damaged" if ms == "damaged" else "missing"


def remote_dir_for(root, drive_root, vdir):
    if not drive_root:
        raise StorageError("No Drive folder is connected to this app, so nothing can be archived or restored. Files stay on this runtime's disk.")
    rel = os.path.relpath(os.path.abspath(vdir), os.path.abspath(root))
    return store.safe_join(drive_root, rel)


def _unchanged(vdir, m):
    """True when the local folder is still EXACTLY what the manifest describes: same file set, sizes and modification times (nothing created, edited or removed since it was written)."""
    want = {f["path"]: f for f in m["files"]}
    have = set(list_files(vdir))
    if have != set(want):
        return False
    for rel, f in want.items():
        try:
            st = os.stat(os.path.join(vdir, rel))
        except OSError:
            return False
        if st.st_size != f["size"] or (f.get("mtime_ns") is not None and st.st_mtime_ns != f["mtime_ns"]):
            return False
    return True


def _copy_verified(src, dst, copy=shutil.copy2, expect_sha=None, aside=None):
    """Copy beside the target, check size and sha256 of what arrived (and, when given, that it is the EXPECTED content), then rename. Raises OSError on any difference: the temp file is
    removed and an existing `dst` is never touched."""
    tmp = os.path.join(os.path.dirname(dst), ".tmp_" + uuid.uuid4().hex[:10] + "_" + os.path.basename(dst))      # unique: the sync thread and an archive never share a temp name (B6)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        copy(src, tmp)
        if os.path.getsize(tmp) != os.path.getsize(src):
            raise OSError("size mismatch after copy")
        got = sha256_file(tmp)
        if got != sha256_file(src):
            raise OSError("content mismatch after copy")
        if expect_sha and got != expect_sha:
            raise OSError("the file is not what the manifest lists (changed or damaged)")
        if aside and os.path.exists(dst):                            # a different local file of that name is moved aside, never overwritten silently
            os.makedirs(os.path.dirname(aside), exist_ok=True)
            os.replace(dst, aside)
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def push_to_drive(vdir, remote, manifest, copy=shutil.copy2, progress=None):
    """Make Drive hold every file of `manifest` (copy what is missing or different). Returns the list of files copied. Raises OSError on a failed copy."""
    done = []
    files = manifest["files"]
    for i, f in enumerate(files):
        rel = f["path"]
        dst = os.path.join(remote, rel)
        ok = False
        try:
            ok = os.path.isfile(dst) and os.path.getsize(dst) == f["size"] and sha256_file(dst) == f["sha256"]
        except OSError:
            ok = False
        if not ok:
            _copy_verified(store.safe_join(vdir, rel), dst, copy)
            done.append(rel)
        if progress:
            progress(i + 1, len(files), rel)
    return done


# ------------------------------------------------------------------ archive
def _remove_local(root, vdir):
    """Remove the files of the video that its manifest lists (they were read back from Drive) plus our own noise, keeping manifest.json as the stub. project.json goes FIRST: from that moment
    state_of() says 'drive', so a kill during the rest leaves harmless leftovers, never a 'local' video with half its files. A file that is NOT in the manifest (a dot file, a .part, a
    .restore_conflict) is NEVER deleted here: it is on no Drive."""
    root_real = os.path.realpath(root)
    if not os.path.realpath(vdir).startswith(root_real + os.sep):
        raise StorageError("Refusing to remove a folder outside the studio folder.")
    m = read_manifest(vdir)
    if m is None:
        raise StorageError("No readable manifest: nothing is removed.")
    known = {f["path"] for f in m["files"]}
    pj = os.path.join(vdir, "project.json")
    if "project.json" in known and os.path.exists(pj):
        os.remove(pj)
    _fault("archive:after_project_removed")
    first = True
    for dp, dn, fn in os.walk(vdir):
        for f in fn:
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, vdir).replace(os.sep, "/")
            if rel == MANIFEST or rel == RESTORING:
                continue
            if rel in known and not os.path.islink(full) or _is_noise(rel):
                os.remove(full)
                if first:
                    first = False
                    _fault("archive:mid_removal")
    for dp, dn, fn in sorted(os.walk(vdir, topdown=False), key=lambda x: -len(x[0])):      # empty folders go, folders that still hold something stay
        if dp != vdir:
            try:
                os.rmdir(dp)
            except OSError:
                pass


def archive_video(root, drive_root, vdir, busy=None, is_open=False, summary=None, copy=shutil.copy2, progress=None, still_closed=None):
    """Verify every file on Drive (size + sha256 from a fresh manifest), THEN remove the local copy, keeping manifest.json as the stub.
    Refused (nothing removed) when: Drive is not really mounted (sentinel), the video is open, a job runs for it, the video is not local, another archive/restore of it is running,
    a file cannot be copied or does not match. Returns {"files": n, "bytes": freed}."""
    ok, why = drive_ok(root, drive_root)
    if not ok:
        raise StorageError(why)
    if is_open:
        raise StorageError("This video is open. Close it (open another video or start a new one) before archiving it.")
    if busy:
        raise StorageError("A job is running for this video. Wait for it to finish or stop it, then archive.")
    lk = _vlock(vdir)
    if not lk.acquire(blocking=False):
        raise StorageError("This video is already being archived or restored. Wait for that to finish.")
    try:
        recover(root, drive_root, vdir)
        st = state_of(vdir)
        if st != "local":
            raise StorageError({"drive": "This video is already on Drive only.", "restoring": "This video is being restored; finish that first.", "missing": "There is no local copy to archive."}[st])
        remote = remote_dir_for(root, drive_root, vdir)
        _plain_project(vdir)
        known_now = set(list_files(vdir))
        unknown = [r for r in all_files(vdir) if r not in known_now]
        if unknown:
            raise StorageError("These files are in the video folder but are not part of the video, so they are not on Drive: " + ", ".join(unknown[:4]) + ("…" if len(unknown) > 4 else "") +
                               ". Archiving would delete them. Move them out of the folder (or delete them yourself), then archive. Nothing was removed.")
        m = write_manifest(vdir, summary=summary)
        m.pop("archived", None)
        try:
            push_to_drive(vdir, remote, m, copy, progress)
            _fault("archive:after_push")
            store.atomic_write_json(os.path.join(remote, MANIFEST), m)       # the Drive manifest never says 'archived': that is a local state
            _fault("archive:after_drive_manifest")
        except FileNotFoundError:
            raise StorageError("A file of this video changed or disappeared while it was being copied. Nothing was removed; try again.")
        except OSError as e:
            raise StorageError(f"The copy to Drive failed ({e}). Nothing was removed from this runtime.")
        ok, why = drive_ok(root, drive_root)                                  # re-check right before anything is removed (Drive may have gone while copying)
        if not ok:
            raise StorageError(why + " Nothing was removed.")
        bad = verify_files(remote, m, check_sha=True)                    # read back from Drive, never trust the copy call
        if bad:
            raise StorageError("Drive does not hold an exact copy yet (" + "; ".join(f"{p}: {w}" for p, w in bad[:4]) + ("…" if len(bad) > 4 else "") + "). Nothing was removed from this runtime.")
        def guard_unchanged():                                                # run IMMEDIATELY before anything is removed (not once at the start)
            if still_closed is not None and not still_closed():
                raise StorageError("This video was opened while it was being archived. Nothing was removed.")
            if not _unchanged(vdir, m) or [r for r in all_files(vdir) if r not in {f["path"] for f in m["files"]}]:
                raise StorageError("The video changed while it was being archived (a file was added, edited or removed). Nothing was removed; archive it again.")
        guard_unchanged()
        freed = m["bytes"]
        store.atomic_write_json(os.path.join(vdir, MANIFEST), dict(m, archived=True, archived_at=time.strftime("%Y-%m-%dT%H:%M:%S")))
        _fault("archive:after_stub")
        try:
            guard_unchanged()
        except StorageError:
            store.atomic_write_json(os.path.join(vdir, MANIFEST), m)          # roll the stub flag back: still a complete local video with an honest manifest
            raise
        _remove_local(root, vdir)
        return {"files": len(m["files"]), "bytes": freed}
    finally:
        lk.release()


def recover(root, drive_root, vdir):
    """Startup / before archive: finish or roll back what a kill left behind. (a) stub written but project.json still there: the copy is complete, clear the flag. (b) 'drive' state with
    leftover files: they are verified copies, remove the ones the manifest lists and that match Drive (nothing else is touched). Never rewrites a manifest from an incomplete folder."""
    m = read_manifest(vdir)
    if m is None:
        return
    if os.path.isfile(os.path.join(vdir, "project.json")):
        if m.get("archived"):
            if not verify_files(vdir, m, check_sha=False):
                write_manifest(vdir, summary=m.get("summary"))
                mm = read_manifest(vdir)
                if mm and mm.get("archived"):
                    mm.pop("archived", None); mm.pop("archived_at", None)
                    store.atomic_write_json(os.path.join(vdir, MANIFEST), mm)
            else:                                                          # incomplete although flagged: finish the restore rather than guess
                store.atomic_write_json(os.path.join(vdir, RESTORING), {"started": time.strftime("%Y-%m-%dT%H:%M:%S"), "recovered": True})
        return
    if m.get("archived") and not os.path.exists(os.path.join(vdir, RESTORING)):
        left = [n for n in os.listdir(vdir) if n != MANIFEST]
        if left:
            try:
                _remove_local(root, vdir)
            except (OSError, StorageError):
                pass


# ------------------------------------------------------------------ restore (lazy, on open)
class RestoreCancelled(Exception):
    pass


def legacy_manifest(remote):
    """A video that was made before manifests existed (a Drive folder with project.json and no manifest.json): list its files from the folder (sizes; sha256 unknown = '')."""
    pj = os.path.join(remote, "project.json")
    try:
        proj = store.load_project(pj)
    except (OSError, ValueError):
        return None
    files = []
    for rel in list_files(remote):
        files.append({"path": rel, "size": os.path.getsize(os.path.join(remote, rel)), "sha256": "", "mtime": round(os.path.getmtime(os.path.join(remote, rel)), 3)})
    return {"format": FORMAT, "app": "Voice Studio", "app_version": "legacy", "legacy": True, "written": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(pj))),
            "title": proj.get("title"), "channel": proj.get("channel"), "number": proj.get("number"), "folder": os.path.basename(remote.rstrip("/")), "paras": len(proj.get("paragraphs") or []),
            "summary": None, "thumbnail": thumbnail_of([f["path"] for f in files]), "files": files, "bytes": sum(f["size"] for f in files)}


def restore_video(root, drive_root, vdir, progress=None, cancel=None, copy=shutil.copy2):
    """Copy a video back from Drive, file by file, each verified against the Drive manifest (a legacy video without one: sizes only, and a real manifest is built afterwards). Files already
    present and exact are kept (so Retry resumes). An EXISTING local file that differs is only replaced by a Drive file that verifies first. `progress(i, n, rel)`; `cancel` is a threading.Event.
    On cancel or error the `.restoring` marker stays (the video shows 'Restoring', Retry continues)."""
    ok, why = drive_ok(root, drive_root)
    if not ok:
        raise StorageError(why)
    remote = remote_dir_for(root, drive_root, vdir)
    lk = _vlock(vdir)
    if not lk.acquire(blocking=False):
        raise StorageError("This video is already being archived or restored. Wait for that to finish.")
    try:
        ms = manifest_state(remote)
        if ms == "damaged":
            raise StorageError("The manifest of this video on Drive is damaged, so a restore cannot be checked file by file. Nothing was changed. Ask for help before trying anything else with this video.")
        m = read_manifest(remote) if ms == "ok" else legacy_manifest(remote)     # only a video WITHOUT a manifest (made before manifests) is restored by size
        if m is None:
            raise StorageError("Drive has no readable manifest for this video, so a restore cannot be checked. Nothing was changed.")
        m.pop("archived", None)
        conflicts = []
        os.makedirs(vdir, exist_ok=True)
        store.atomic_write_json(os.path.join(vdir, RESTORING), {"started": time.strftime("%Y-%m-%dT%H:%M:%S")})
        _fault("restore:after_marker")
        files = m["files"]
        for i, f in enumerate(files):
            if cancel is not None and cancel.is_set():
                raise RestoreCancelled()
            rel = f["path"]
            src, dst = store.safe_join(remote, rel), store.safe_join(vdir, rel)
            try:
                exact = os.path.isfile(dst) and os.path.getsize(dst) == f["size"] and (not f["sha256"] or sha256_file(dst) == f["sha256"])
            except OSError:
                exact = False
            if not exact:
                if not os.path.isfile(src):
                    raise StorageError(f"Drive is missing {rel}. The restore stopped; the files already copied are kept.")
                aside = os.path.join(vdir, ".restore_conflict", time.strftime("%Y%m%d-%H%M%S"), rel) if os.path.exists(dst) else None
                try:
                    _copy_verified(src, dst, copy, expect_sha=f["sha256"] or None, aside=aside)     # the Drive file must match the manifest BEFORE it replaces anything local; a differing local file is kept aside
                    if aside and os.path.exists(aside):
                        conflicts.append(rel)
                except OSError as e:
                    if "not what the manifest lists" in str(e):
                        msg = (f"The Drive copy of {rel} does not match its manifest (it was changed or is damaged), so this video cannot be restored with a check. Drive was not touched; "
                               "the files already copied are kept. If you repair the file in Drive, open the video again to check once more.")
                        store.atomic_write_json(os.path.join(vdir, RESTORING), {"started": time.strftime("%Y-%m-%dT%H:%M:%S"), "fatal": msg})
                        raise StorageDamaged(msg)
                    raise StorageError(f"Copying {rel} from Drive failed ({e}). A local file of that name, if there was one, was left as it is. Press Retry to continue.")
            if progress:
                progress(i + 1, len(files), rel)
            if i == 0:
                _fault("restore:after_first_file")
        _fault("restore:after_all_files")
        bad = verify_files(vdir, m, check_sha=False)
        if bad:
            raise StorageError("After copying, these files do not match: " + ", ".join(p for p, _ in bad[:4]))
        if m.get("legacy"):
            write_manifest(vdir)                                           # first real manifest of a legacy video (hashes of what is now local)
        else:
            store.atomic_write_json(os.path.join(vdir, MANIFEST), {k: v for k, v in m.items() if k not in ("archived", "archived_at")})
        _fault("restore:after_manifest")
        os.remove(os.path.join(vdir, RESTORING))
        return {"files": len(files), "bytes": m["bytes"], "conflicts": conflicts}
    finally:
        lk.release()


class RestoreJobs:
    """One background restore per video id; status polled by the page (no timer on the server)."""

    def __init__(self):
        self.jobs, self.lock = {}, threading.Lock()

    def start(self, key, fn):
        with self.lock:
            j = self.jobs.get(key)
            if j and j["state"] == "running":
                return j
            cancel = threading.Event()
            j = {"state": "running", "i": 0, "n": 0, "file": None, "error": None, "fatal": False, "cancel": cancel, "t0": time.time()}
            self.jobs[key] = j

        def run():
            def prog(i, n, rel):
                j.update(i=i, n=n, file=rel)
            try:
                fn(prog, cancel)
                j["state"] = "done"
            except RestoreCancelled:
                j["state"] = "cancelled"
            except StorageDamaged as e:
                j["state"], j["error"], j["fatal"] = "error", str(e), True
            except Exception as e:
                j["state"], j["error"] = "error", str(e) if isinstance(e, ValueError) else f"{type(e).__name__}: {e}"
        threading.Thread(target=run, daemon=True).start()
        return j

    def status(self, key):
        j = self.jobs.get(key)
        return None if j is None else {k: v for k, v in j.items() if k != "cancel"} | {"seconds": round(time.time() - j["t0"], 1)}

    def cancel(self, key):
        j = self.jobs.get(key)
        if j and j["state"] == "running":
            j["cancel"].set()

    def running(self):
        return [k for k, j in self.jobs.items() if j["state"] == "running"]


# ------------------------------------------------------------------ stubs at startup (manifests only)
def _stub_manifest(rdir):
    """Manifest of a Drive video folder: its own, or (legacy folder made before manifests) one built from the folder. None when it is neither."""
    m = read_manifest(rdir)
    if m is not None:
        return m
    return legacy_manifest(rdir)


def sync_stubs(root, drive_root, skip_ids=(), errors=None):
    """After a runtime reset /content is empty. Create an archived stub (manifest.json only) for every Drive video this runtime does not have, so Home lists it without restoring it.
    Videos made before manifests existed (project.json only) get a stub too. Videos deleted by the user (Drive manifest `deleted_at`) are NOT stubbed (they are listed in Recently deleted).
    Videos present locally are left alone. Returns the ids created. A Drive listing that fails (Colab: OSError 5 on a big folder) is appended to `errors` as "channel: reason" and that
    channel is skipped; the app still starts (C8)."""
    ok, _ = drive_ok(root, drive_root)
    if not ok:
        return []
    made = []
    base = os.path.join(drive_root, "channels")
    try:
        chans = sorted(os.listdir(base)) if os.path.isdir(base) else []
    except OSError as e:
        if errors is not None:
            errors.append(f"channels: {e.strerror or e}")
        return made
    for ch in chans:
        cdir = os.path.join(base, ch)
        try:
            vids = sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []
        except OSError as e:
            if errors is not None:
                errors.append(f"{ch}: {e.strerror or e}")
            continue
        for v in vids:
            vid = f"{ch}/{v}"
            ldir = os.path.join(root, "channels", ch, v)
            if vid in skip_ids or os.path.exists(ldir) or not os.path.isdir(os.path.join(cdir, v)):
                continue
            rd = os.path.join(cdir, v)
            if manifest_state(rd) == "damaged":                                   # listed honestly ('Manifest damaged'), never silently dropped
                os.makedirs(ldir, exist_ok=True)
                store.atomic_write_json(os.path.join(ldir, MANIFEST), {"format": FORMAT, "title": v, "channel": ch, "files": [], "damaged": True, "archived": True, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
                made.append(vid)
                continue
            m = _stub_manifest(rd)
            if m is None or m.get("deleted_at"):
                continue
            os.makedirs(ldir, exist_ok=True)
            store.atomic_write_json(os.path.join(ldir, MANIFEST), dict(m, archived=True))
            made.append(vid)
    return made


def fatal_text(vdir):
    """The 'Drive copy is damaged' sentence a failed restore left in its marker, or None."""
    try:
        with open(os.path.join(vdir, RESTORING), encoding="utf-8") as f:
            t = (json.load(f) or {}).get("fatal")
        return t if isinstance(t, str) else None
    except (OSError, ValueError, AttributeError):
        return None


def written_ts(m, fallback):
    """Seconds since epoch of a manifest's 'written' stamp (a stub's list time), else `fallback`."""
    try:
        return time.mktime(time.strptime(m.get("written") or "", "%Y-%m-%dT%H:%M:%S"))
    except (ValueError, TypeError, OverflowError):
        return fallback


# ------------------------------------------------------------------ last opened (cheap restore at startup)
def set_last_opened(shared, vid):
    try:
        store.atomic_write_json(os.path.join(shared, LAST_OPENED), {"id": vid, "at": time.strftime("%Y-%m-%dT%H:%M:%S")})
    except OSError:
        pass


def get_last_opened(shared):
    try:
        with open(os.path.join(shared, LAST_OPENED), encoding="utf-8") as f:
            d = json.load(f)
        return d.get("id") if isinstance(d, dict) and isinstance(d.get("id"), str) else None
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------ soft delete (30 days, undo) - Drive DATA is never deleted (Q1 option A, MAIN-approved)
# Delete moves the LOCAL folder to <root>/.trash/ and writes `deleted_at` into the video's DRIVE manifest (a small file rewrite, nothing removed) so a deleted video does not come back as
# 'On Drive only' after a restart. Deleted videos are listed (Recently deleted / Home "Show deleted") with Restore only. Delete for good removes the LOCAL trash copy only.
def _trash_path(shared):
    return os.path.join(shared, TRASH_INDEX)


def _num(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x else 0.0


def trash_list(shared):
    """The trash index with every field type-checked; an item of the wrong shape is dropped (the index lives on a disk anyone may edit)."""
    try:
        with open(_trash_path(shared), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return []
    items = d.get("items") if isinstance(d, dict) else None
    out = []
    for i in items if isinstance(items, list) else []:
        if not isinstance(i, dict) or not isinstance(i.get("id"), str) or i["id"].count("/") != 1:
            continue
        out.append({"id": i["id"], "title": i["title"] if isinstance(i.get("title"), str) else i["id"], "channel": i["channel"] if isinstance(i.get("channel"), str) else i["id"].split("/")[0],
                    "deleted_at": _num(i.get("deleted_at")), "purge_after": _num(i.get("purge_after")), "local": i.get("local") if isinstance(i.get("local"), str) else "",
                    "was": i.get("was") if isinstance(i.get("was"), str) else "local"})
    return out


def _trash_save(shared, items):
    store.atomic_write_json(_trash_path(shared), {"schema": 1, "items": items})


def _trash_dir(root, it):
    """Absolute path of an item's local trash folder, or None. The recorded name must be ONE plain name inside <root>/.trash (trash.json is only as trustworthy as the disk it lives on)."""
    name = it.get("local")
    if not isinstance(name, str) or not name or name in (".", "..") or "/" in name or "\\" in name or "\x00" in name:
        return None
    base = os.path.join(root, TRASH)
    try:
        return store.safe_join(base, name)
    except ValueError:
        return None


def _mark_deleted(root, drive_root, vid, on):
    """Set/clear `deleted_at` in the Drive manifest of this video (built from the folder for a legacy video). No-op without a mounted Drive."""
    ok, _ = drive_ok(root, drive_root)
    if not ok:
        return False
    ch, v = _split(vid)
    rdir = store.safe_join(drive_root, "channels", ch, v)
    if not os.path.isdir(rdir):
        return False
    m = _stub_manifest(rdir)
    if m is None:
        return False
    m = dict(m)
    m.pop("archived", None)
    if on:
        m["deleted_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    else:
        m.pop("deleted_at", None)
    store.atomic_write_json(os.path.join(rdir, MANIFEST), m)
    return True


def soft_delete(root, shared, vid, is_open=False, busy=False, now=None, drive_root=None):
    """Move the LOCAL folder to <root>/.trash/ and record it (+ `deleted_at` on the Drive manifest). Refused when open or busy. Returns the trash item."""
    if is_open:
        raise StorageError("This video is open. Open another video first, then delete it.")
    if busy:
        raise StorageError("A job is running for this video. Wait for it to finish.")
    ch, v = _split(vid)
    vdir = store.safe_join(root, "channels", ch, v)
    if not os.path.isdir(vdir):
        raise StorageError("This video folder no longer exists.")
    lk = _vlock(vdir)
    if not lk.acquire(blocking=False):
        raise StorageError("This video is being archived or restored. Wait for that to finish.")
    try:
        now = now or time.time()
        m = read_manifest(vdir)
        title = (m or {}).get("title")
        if not title:
            try:
                title = store.load_project(os.path.join(vdir, "project.json")).get("title")
            except (OSError, ValueError):
                title = v
        was = state_of(vdir)
        tdir_name = f"{ch}__{v}__{int(now)}"
        tdir = os.path.join(root, TRASH, tdir_name)
        os.makedirs(os.path.dirname(tdir), exist_ok=True)
        os.rename(vdir, tdir)
        item = {"id": vid, "title": title or v, "channel": ch, "deleted_at": now, "purge_after": now + PURGE_DAYS * 86400, "local": tdir_name, "was": was}
        _trash_save(shared, [i for i in trash_list(shared) if i["id"] != vid] + [item])
        item["drive_marked"] = _mark_deleted(root, drive_root, vid, True)
        return item
    finally:
        lk.release()


def deleted_items(root, shared, drive_root=None):
    """Everything in Recently deleted: the local trash index plus videos whose Drive manifest says deleted (their local copy may be purged or gone after a runtime reset).
    [{id, title, channel, deleted_at, purge_after, local (bool), purged (bool)}], newest first."""
    out, seen = [], set()
    for it in trash_list(shared):
        td = _trash_dir(root, it)
        out.append({"id": it["id"], "title": it.get("title") or it["id"], "channel": it.get("channel") or it["id"].split("/")[0], "deleted_at": it.get("deleted_at"), "purge_after": it.get("purge_after"),
                    "local": bool(td and os.path.isdir(td)), "purged": False})
        seen.add(it["id"])
    ok, _ = drive_ok(root, drive_root)
    base = os.path.join(drive_root, "channels") if ok else None
    for ch in sorted(os.listdir(base)) if base and os.path.isdir(base) else []:
        cdir = os.path.join(base, ch)
        for v in sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []:
            vid = f"{ch}/{v}"
            if vid in seen:
                continue
            m = read_manifest(os.path.join(cdir, v))
            if m and m.get("deleted_at"):
                try:
                    t = time.mktime(time.strptime(m["deleted_at"], "%Y-%m-%dT%H:%M:%S"))
                except (ValueError, TypeError):
                    t = 0
                out.append({"id": vid, "title": m.get("title") or v, "channel": ch, "deleted_at": t, "purge_after": t + PURGE_DAYS * 86400, "local": False, "purged": True})
    out.sort(key=lambda i: -(i["deleted_at"] or 0))
    return out


def undo_delete(root, shared, vid, drive_root=None):
    """Put a deleted video back: the local trash copy moves back; the Drive manifest's `deleted_at` is cleared. If there is no local copy any more (purged, or a runtime reset) the video is
    listed again as 'On Drive only'."""
    items = trash_list(shared)
    it = next((i for i in items if i["id"] == vid), None)
    ch, v = _split(vid)
    vdir = store.safe_join(root, "channels", ch, v)
    if it is None:
        if not any(d["id"] == vid for d in deleted_items(root, shared, drive_root)):
            raise StorageError("That video is not in Recently deleted any more.")
    if os.path.exists(vdir) and state_of(vdir) != "missing":
        raise StorageError("A video with that name already exists; rename or archive it first.")
    tdir = _trash_dir(root, it) if it else None
    if it and tdir is None:
        raise StorageError("The record of this deleted video is damaged; it was not touched.")
    if tdir and os.path.isdir(tdir):
        os.makedirs(os.path.dirname(vdir), exist_ok=True)
        if os.path.isdir(vdir):
            os.rmdir(vdir) if not os.listdir(vdir) else None
        os.rename(tdir, vdir)
    marked = _mark_deleted(root, drive_root, vid, False)
    if not (tdir and os.path.isdir(vdir)) and marked:
        sync_stubs(root, drive_root)
    _trash_save(shared, [i for i in items if i["id"] != vid])
    return it or {"id": vid}


ONLY_COPY = "DELETE ONLY COPY"


def purge_report(root, shared, vid, drive_root=None):
    """What 'Delete for good' would destroy, from reality: how many files of the trashed local copy are verified on Drive (same path, size AND sha256) and which are not."""
    it = next((i for i in trash_list(shared) if i["id"] == vid), None)
    if it is None:
        raise StorageError("That video is not in Recently deleted, or its local copy is already removed.")
    tdir = _trash_dir(root, it)
    if tdir is None or not os.path.isdir(tdir):
        return {"id": vid, "files": 0, "verified": 0, "unverified": [], "drive_ok": drive_ok(root, drive_root)[0], "reason": None, "only_copy": False}
    ok, why = drive_ok(root, drive_root)
    files = all_files(tdir)                                          # EVERY real file (not only a project): a stub holds none, a half-restored or half-archived folder holds some
    ch, v = _split(vid)
    rdir = store.safe_join(drive_root, "channels", ch, v) if ok else None
    bad = []
    for rel in files:
        good = False
        if rdir:
            try:
                rp = os.path.join(rdir, rel)
                good = os.path.isfile(rp) and os.path.getsize(rp) == os.path.getsize(os.path.join(tdir, rel)) and sha256_file(rp) == sha256_file(os.path.join(tdir, rel))
            except OSError:
                good = False
        if not good:
            bad.append(rel)
    return {"id": vid, "files": len(files), "verified": len(files) - len(bad), "unverified": bad, "drive_ok": ok, "reason": why, "only_copy": bool(bad)}


def sync_trash(root, shared, vid, drive_root=None, copy=shutil.copy2):
    """'Sync to Drive first': copy every file of the trashed local copy that belongs to a video (verified) and keep the Drive manifest marked deleted. Files that are not part of a video (dot files,
    .part) cannot be synced: they stay 'not verified' and need an export. Returns the new purge_report."""
    ok, why = drive_ok(root, drive_root)
    if not ok:
        raise StorageError(why)
    it = next((i for i in trash_list(shared) if i["id"] == vid), None)
    tdir = _trash_dir(root, it) if it else None
    if tdir is None or not os.path.isdir(tdir) or not all_files(tdir):
        raise StorageError("There is nothing local to copy for this video.")
    ch, v = _split(vid)
    rdir = store.safe_join(drive_root, "channels", ch, v)
    has_project = os.path.isfile(os.path.join(tdir, "project.json"))
    try:
        if has_project:
            m = build_manifest(tdir, prev=read_manifest(tdir))
        else:
            m = {"files": [{"path": r, "size": os.path.getsize(os.path.join(tdir, r)), "sha256": sha256_file(os.path.join(tdir, r))} for r in list_files(tdir)]}
        push_to_drive(tdir, rdir, m, copy)
        if has_project:
            m2 = dict(m); m2.pop("archived", None); m2["deleted_at"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(it.get("deleted_at") or time.time()))
            store.atomic_write_json(os.path.join(rdir, MANIFEST), m2)
    except OSError as e:
        raise StorageError(f"The copy to Drive failed ({e}). The local copy is untouched.")
    return purge_report(root, shared, vid, drive_root)


def export_trash_zip(root, shared, vid, out_path):
    """'Export a zip first': EVERYTHING in the trashed local copy (dot files and strays included) with a manifest.json of exactly what is inside."""
    import zipfile
    it = next((i for i in trash_list(shared) if i["id"] == vid), None)
    tdir = _trash_dir(root, it) if it else None
    files = all_files(tdir) if tdir and os.path.isdir(tdir) else []
    if not files:
        raise StorageError("There is nothing local to export for this video.")
    tmp = out_path + ".part"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    mani = []
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in files:
            p = os.path.join(tdir, rel)
            z.write(p, rel)
            mani.append({"path": rel, "size": os.path.getsize(p), "sha256": sha256_file(p)})
        z.writestr(MANIFEST, json.dumps({"format": FORMAT, "app": "Voice Studio", "app_version": APP_VERSION, "kind": "video-export", "title": (it or {}).get("title"),
                                         "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "files": mani}, ensure_ascii=False, indent=2))
    os.replace(tmp, out_path)
    return {"files": len(files), "bytes": os.path.getsize(out_path)}


def purge(root, shared, vid, confirm=None, now=None, drive_root=None, only_copy_confirm=None):
    """Delete the LOCAL trash copy for good. `confirm` must be the typed text DELETE or the video title. Only after the 30 days. If ANY file is not verified on Drive (or Drive cannot be reached) this
    is the ONLY copy: it is refused unless `only_copy_confirm` is the typed phrase DELETE ONLY COPY. The Drive folder is never touched."""
    items = trash_list(shared)
    it = next((i for i in items if i["id"] == vid), None)
    if it is None:
        raise StorageError("That video is not in Recently deleted, or its local copy is already removed.")
    if not isinstance(confirm, str) or confirm.strip() not in ("DELETE", (it.get("title") or "\0")):
        raise StorageError("Type DELETE (or the video title) to confirm: this removes the local copy for good.")
    if (now or time.time()) < it["purge_after"]:
        raise StorageError(f"Videos stay {PURGE_DAYS} days in Recently deleted. This one can be removed for good after {time.strftime('%d %b', time.localtime(it['purge_after']))}.")
    tdir = _trash_dir(root, it)
    if tdir is None:
        raise StorageError("The record of this deleted video is damaged; nothing was removed.")
    rep = purge_report(root, shared, vid, drive_root)
    if rep["only_copy"] and only_copy_confirm != ONLY_COPY:
        raise StorageError(f"This is the ONLY copy: {len(rep['unverified'])} of {rep['files']} files are not verified on Drive" + (f" ({rep['reason']})" if rep.get("reason") else "") + f". Sync them to Drive or export a zip first, or type {ONLY_COPY} to destroy it anyway.")
    if os.path.isdir(tdir):
        shutil.rmtree(tdir)
    _trash_save(shared, [i for i in items if i["id"] != vid])


def _split(vid):
    if not isinstance(vid, str) or vid.count("/") != 1:
        raise StorageError("Unknown video.")
    ch, v = vid.split("/")
    if not ch or not v or ch.startswith(".") or v.startswith(".") or ".." in vid:
        raise StorageError("Unknown video.")
    return ch, v


# ------------------------------------------------------------------ name check for new videos (B1)
def name_taken(root, shared, drive_root, channel, number, title):
    """Why a NEW video may not use this channel/number/title, or None when the name is free. Checks the local folder in ANY state (a project, an archived stub, a leftover),
    the Recently-deleted list, and the Drive folder (an archived or deleted video must never be overwritten by a new one)."""
    d = store.video_dir(root, channel, number, title)
    ch, v = os.path.basename(os.path.dirname(d)), os.path.basename(d)
    label = f"EP{int(number):02d} '{title}' already exists in channel {channel}"
    if os.path.exists(os.path.join(d, "project.json")) or os.path.exists(os.path.join(d, MANIFEST)):          # a project or an archived stub; a folder with neither is crash residue (new_video moves into it)
        return label + ". Open it instead."
    vid = f"{ch}/{v}"
    if any(i["id"] == vid for i in trash_list(shared or root)):
        return label + " (in Recently deleted). Restore it or pick another number or title."
    if drive_root and os.path.exists(os.path.join(drive_root, "channels", ch, v)):
        return label + " (on Drive only). Open it from Home or pick another number or title."
    return None


# ------------------------------------------------------------------ duplicate as blank script
def duplicate_blank(root, vid, new_title=None, shared=None):
    """Copies title, voice, settings, pronunciations, paragraphs' TEXT (no audio, no media) into a new video folder with the next free episode number (free against the folders AND the trash, so an
    Undo of a delete never clashes). Look/caption/render settings are kept. Returns the new project dict."""
    ch, v = _split(vid)
    src = store.safe_join(root, "channels", ch, v)
    if state_of(src) != "local":
        raise StorageError("This video is on Drive only. Open it first (it is copied back), then duplicate it.")
    p = _plain_project(src)
    base = os.path.join(root, "channels", ch)
    nums = []
    for d in os.listdir(base):
        try:
            nums.append(int(store.load_project(os.path.join(base, d, "project.json")).get("number", 0)))
        except (OSError, ValueError, TypeError):
            pass
    taken = set(os.listdir(base))
    for i in trash_list(shared) if shared else []:
        c, _, f = i["id"].partition("/")
        if c == ch:
            taken.add(f)
            try:
                nums.append(int(f[2:].split("_", 1)[0]))
            except (ValueError, IndexError):
                pass
    number = max([n for n in nums if isinstance(n, int)] + [0]) + 1
    title = (new_title or f"Copy of {p.get('title') or v}").strip()
    while store.folder_name(number, title) in taken:
        number += 1
    ndir = store.video_dir(root, p["channel"], number, title)
    if os.path.exists(ndir):
        raise StorageError("A video with that title and number exists already.")
    proj = store.new_project(p["channel"], number, title, [q["text"] for q in p["paragraphs"]], p.get("voice_id"), dict(p.get("settings") or {}), dict(p.get("pronunciations") or {}),
                             voice_sig=p.get("voice_sig"))
    os.makedirs(ndir)
    store.atomic_write_json(os.path.join(ndir, "project.json"), proj)
    store.atomic_write_json(os.path.join(ndir, "look.json"), {"v": 1, "chosen": None, "copies": {}, "proposals": [], "banner_done": False})          # a duplicate is a NEW video: Look era, no look yet (never auto-assigned)
    sp = os.path.join(src, "sections.json")
    if os.path.isfile(sp):
        try:
            with open(sp, encoding="utf-8") as f:
                secs = json.load(f)
            keep = {k: val for k, val in secs.items() if k in ("subtitle_style", "channel_look", "render")}    # look, caption style and render settings; plans/package/media are not copied
            if keep:
                store.atomic_write_json(os.path.join(ndir, "sections.json"), keep)
        except (OSError, ValueError):
            pass
    return proj


# ------------------------------------------------------------------ Files list of one video (path-safe)
def file_rows(vdir, remote=None, check_sha=False):
    """[{path,size,mtime,on_drive}] for the Files panel: from the manifest when the video is archived, from disk otherwise. on_drive: True / False / None (no Drive)."""
    manifest = read_manifest(vdir) if state_of(vdir) != "local" else None
    rows = []
    if manifest is not None:
        rows = [{"path": f["path"], "size": f["size"], "mtime": f.get("mtime"), "local": False} for f in manifest["files"]]
    else:
        for rel in list_files(vdir):
            p = os.path.join(vdir, rel)
            rows.append({"path": rel, "size": os.path.getsize(p), "mtime": os.path.getmtime(p), "local": True})
    for r in rows:
        if remote is None:
            r["on_drive"] = None
            continue
        rp = os.path.join(remote, r["path"])
        try:
            ok = os.path.isfile(rp) and os.path.getsize(rp) == r["size"]
            if ok and check_sha:
                lp = os.path.join(vdir, r["path"])
                ok = sha256_file(rp) == (sha256_file(lp) if os.path.isfile(lp) else sha256_file(rp))
        except OSError:
            ok = False
        r["on_drive"] = bool(ok)
        r["verified"] = bool(ok and check_sha)                          # True only when the CONTENT was compared; otherwise 'on_drive' means same size
    return rows


def file_path(vdir, rel):
    """Absolute path of one file of THIS video for a download. Refuses '..', absolute paths, dot files and anything not in the file list."""
    if not isinstance(rel, str) or not rel or rel.startswith(("/", "\\")) or ".." in rel.replace("\\", "/").split("/") or "\x00" in rel:
        raise StorageError("That file name is not allowed.")
    if rel not in set(list_files(vdir)):
        raise StorageError("That file does not exist in this video (it may not have been made yet).")
    p = os.path.join(vdir, rel)
    if os.path.islink(p) or not os.path.isfile(p) or os.path.realpath(p) != os.path.join(os.path.realpath(vdir), rel.replace("/", os.sep)):
        raise StorageError("That file does not exist in this video (it may not have been made yet).")
    return store.safe_join(vdir, rel)


def export_zip(vdir, out_path, include=None):
    """Zip of one video: project JSON files + the chosen extra categories ('media', 'audio', 'renders'), with manifest.json of exactly what is inside.
    Reuses backup.py's category rules."""
    import zipfile
    from . import backup
    inc = {"project"} | set(include or ())
    entries, mani = [], []
    for rel in list_files(vdir):
        top = rel.split("/", 1)
        if len(top) == 2:
            cat = "media" if top[0] == "media" else "audio" if top[0] == "audio" else "project" if top[0] == "inspector" else None
        else:
            cat = "renders" if rel.endswith(".mp4") else "project" if rel.endswith(backup.TEXT_EXT) else None
        if cat in inc and not rel.endswith(backup.DERIVED):
            entries.append(rel)
    tmp = out_path + ".part"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in entries:
            p = os.path.join(vdir, rel)
            z.write(p, rel)
            mani.append({"path": rel, "size": os.path.getsize(p), "sha256": sha256_file(p)})
        z.writestr(MANIFEST, json.dumps({"format": FORMAT, "app": "Voice Studio", "app_version": APP_VERSION, "kind": "video-export", "title": (store.load_project(os.path.join(vdir, "project.json")).get("title")),
                                         "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "files": mani}, ensure_ascii=False, indent=2))
    os.replace(tmp, out_path)
    return {"files": len(entries), "bytes": os.path.getsize(out_path)}


# ------------------------------------------------------------------ the sync hub: one thread, one durable queue per video folder
def manifest_writer(root):
    """on_idle callback for the sync queues: when a video's files are all on Drive, rewrite its manifest (with the step summary Home shows for archived videos)."""
    def write(vdir):
        from . import home_api
        if state_of(vdir) != "local":
            return
        m0 = read_manifest(vdir)
        if m0 and m0.get("archived"):                                      # a kill left a stub on a folder that still has its files: recover() decides, never a blind rewrite
            return
        summary = None
        try:
            d, _ = home_api._derived_closed(root, vdir)
            summary = home_api.summary_of(d)
        except Exception:
            pass
        write_manifest(vdir, summary=summary)
    return write


class SyncHub:
    """Owns the per-video SyncQueues (made by `queue_for(dir)`), runs them all from ONE thread, and answers 'how many files are not on Drive yet'."""

    def __init__(self, root, drive_root, copy=shutil.copy2, on_idle=None):
        self.root, self.drive_root, self.copy, self.on_idle = root, drive_root, copy, on_idle or manifest_writer(root)
        self.queues, self.lock, self._stop, self._thread = {}, threading.RLock(), None, None

    def queue_for(self, vdir):
        vdir = os.path.abspath(vdir)
        with self.lock:
            q = self.queues.get(vdir)
            if q is None:
                q = store.SyncQueue(vdir, os.path.join(self.drive_root, os.path.relpath(vdir, os.path.abspath(self.root))), copy=self.copy, on_idle=self.on_idle,
                                    guard=lambda: drive_ok(self.root, self.drive_root)[1],
                                    skip=lambda rel, vd=vdir: rel == MANIFEST and (state_of(vd) != "local" or bool((read_manifest(vd) or {}).get("archived"))))
                self.queues[vdir] = q
            return q

    def shared_queue(self):
        """The durable queue for the SHARED style files that live outside any video (v3-10: card styles, <root>/styles/** -> <Drive>/styles/**). Same SyncQueue, same thread, same pending count."""
        key = os.path.join(os.path.abspath(self.root), "styles")
        with self.lock:
            q = self.queues.get(key)
            if q is None:
                q = store.SyncQueue(key, os.path.join(self.drive_root, "styles"), copy=self.copy, on_idle=lambda d: None, guard=lambda: drive_ok(self.root, self.drive_root)[1])
                self.queues[key] = q
            return q

    def pull_shared(self, sub="cards"):
        """After a restart on a fresh runtime: copy style files that are on Drive but not here (never overwrites a local file). Returns the names copied."""
        got, src, dst = [], os.path.join(self.drive_root, "styles", sub), os.path.join(os.path.abspath(self.root), "styles", sub)
        if not drive_ok(self.root, self.drive_root)[0] or not os.path.isdir(src):
            return got
        os.makedirs(dst, exist_ok=True)
        base, dbase = os.path.join(os.path.abspath(self.root), "styles"), os.path.join(self.drive_root, "styles")
        try:
            style_trash.pull_records(dbase, base, sub)                     # v3-14: the "deleted" records first, so a deleted style does not come back
            blocked = style_trash.deleted_shas(base, sub)
        except OSError:
            blocked = set()
        for fn in sorted(os.listdir(src)):
            if fn.endswith(".json") and not fn.startswith(".") and not os.path.exists(os.path.join(dst, fn)):
                try:
                    if blocked:
                        with open(os.path.join(src, fn), encoding="utf-8") as f:
                            if style_trash.sha(f.read()) in blocked:
                                continue
                    shutil.copy2(os.path.join(src, fn), os.path.join(dst, fn))
                    got.append(fn)
                except (OSError, UnicodeDecodeError):
                    pass
        return got

    def adopt_local(self):
        """After a restart: a durable queue for every local video (its saved pending list is loaded) plus a comparison with Drive. Returns the files re-queued."""
        n = []
        base = os.path.join(self.root, "channels")
        for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            for v in sorted(os.listdir(os.path.join(base, ch))):
                d = os.path.join(base, ch, v)
                recover(self.root, self.drive_root, d) if drive_ok(self.root, self.drive_root)[0] else None
                if state_of(d) == "local":
                    n += self.queue_for(d).compare_with_remote()
        if drive_ok(self.root, self.drive_root)[0]:
            self.pull_shared()
            self.pull_shared("diagrams")
            self.pull_shared("subtitles")                                  # v3-13: saved subtitle styles
            n += self.shared_queue().compare_with_remote()
        return n

    def run_once(self, max_files=5):
        n = 0
        with self.lock:
            qs = list(self.queues.values())
        for q in qs:
            if q.pending:
                n += q.run_once(max_files=max_files)
            elif q._dirty and q.on_idle:
                q.run_once()
        return n

    def start(self, interval=2.0):
        if self._thread:
            return
        self._stop = threading.Event()

        def loop():
            while not self._stop.is_set():
                try:
                    self.run_once()
                except Exception:
                    pass
                self._stop.wait(interval)
        self._thread = threading.Thread(target=loop, daemon=True)
        self._thread.start()

    def stop(self):
        if self._thread:
            self._stop.set()
            self._thread.join(5)
            self._thread = None

    def flush(self, timeout=60.0):
        end = time.time() + timeout
        while self.pending_total() and time.time() < end:
            if self._thread:
                time.sleep(0.05)
            else:
                self.run_once()
        return not self.pending_total()

    def pending_total(self):
        with self.lock:
            return sum(len(q.pending) for q in self.queues.values())

    def status(self):
        with self.lock:
            per = {os.path.relpath(d, os.path.abspath(self.root)).replace(os.sep, "/").removeprefix("channels/"): len(q.pending) for d, q in self.queues.items() if q.pending}
            errs = [q.last_error for q in self.queues.values() if q.last_error and q.pending]
            failing = sum(1 for q in self.queues.values() for n in q.failed_counts() if n >= 3)
        return {"pending": sum(per.values()), "per_video": per, "last_error": errs[0] if errs else None, "failing": failing, "running": bool(self._thread)}
