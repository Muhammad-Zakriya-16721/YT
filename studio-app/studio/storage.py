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

from . import store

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
            rel = os.path.relpath(os.path.join(dp, f), vdir).replace(os.sep, "/")
            if not _skip(rel):
                out.append(rel)
    return sorted(out)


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


def read_manifest(vdir):
    """The manifest of a folder, or None when missing / damaged / not a manifest. Never raises."""
    try:
        with open(os.path.join(vdir, MANIFEST), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("files"), list) or not isinstance(d.get("title", ""), (str, type(None))):
        return None
    good = []
    for f in d["files"]:
        if isinstance(f, dict) and isinstance(f.get("path"), str) and isinstance(f.get("size"), int) and isinstance(f.get("sha256"), str):
            try:
                store.safe_join(vdir, f["path"])
            except ValueError:
                return None                                     # a manifest naming a path outside the folder is refused as a whole
            good.append(f)
    d["files"] = good
    return d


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
            elif check_sha and sha256_file(p) != f["sha256"]:
                bad.append((f["path"], "content differs (sha256)"))
        except OSError as e:
            bad.append((f["path"], f"unreadable: {e}"))
    return bad


# ------------------------------------------------------------------ state of a video folder
def state_of(vdir):
    """local | drive (archived stub) | restoring (interrupted or running restore) | missing."""
    if os.path.exists(os.path.join(vdir, RESTORING)):
        return "restoring"
    if os.path.isfile(os.path.join(vdir, "project.json")):
        return "local"
    m = read_manifest(vdir)
    return "drive" if m is not None and os.path.isdir(vdir) else "missing"


def remote_dir_for(root, drive_root, vdir):
    if not drive_root:
        raise StorageError("No Drive folder is connected to this app, so nothing can be archived or restored. Files stay on this runtime's disk.")
    rel = os.path.relpath(os.path.abspath(vdir), os.path.abspath(root))
    return store.safe_join(drive_root, rel)


def _copy_verified(src, dst, copy=shutil.copy2):
    """Copy beside the target, check size and sha256 of what arrived, then rename. Raises OSError on any difference (the temp file is removed)."""
    tmp = os.path.join(os.path.dirname(dst), ".tmp_" + os.path.basename(dst))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        copy(src, tmp)
        if os.path.getsize(tmp) != os.path.getsize(src):
            raise OSError("size mismatch after copy")
        if sha256_file(tmp) != sha256_file(src):
            raise OSError("content mismatch after copy")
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
def archive_video(root, drive_root, vdir, busy=None, is_open=False, summary=None, copy=shutil.copy2, progress=None):
    """Verify every file on Drive (size + sha256 from a fresh manifest), THEN remove the local copy, keeping manifest.json as the stub.
    Refused (nothing removed) when: no Drive, the video is open, a job runs for it, the video is not local, a file cannot be copied or does not match.
    Returns {"files": n, "bytes": freed}."""
    if is_open:
        raise StorageError("This video is open. Close it (open another video or start a new one) before archiving it.")
    if busy:
        raise StorageError("A job is running for this video. Wait for it to finish or stop it, then archive.")
    st = state_of(vdir)
    if st != "local":
        raise StorageError({"drive": "This video is already on Drive only.", "restoring": "This video is being restored; finish that first.", "missing": "There is no local copy to archive."}[st])
    remote = remote_dir_for(root, drive_root, vdir)
    m = write_manifest(vdir, summary=summary)
    try:
        push_to_drive(vdir, remote, m, copy, progress)
        store.atomic_write_json(os.path.join(remote, MANIFEST), m)
    except OSError as e:
        raise StorageError(f"The copy to Drive failed ({e}). Nothing was removed from this runtime.")
    bad = verify_files(remote, m, check_sha=True)                    # read back from Drive, never trust the copy call
    if bad:
        raise StorageError("Drive does not hold an exact copy yet (" + "; ".join(f"{p}: {why}" for p, why in bad[:4]) + ("…" if len(bad) > 4 else "") + "). Nothing was removed from this runtime.")
    freed = m["bytes"]
    stub = dict(m, archived=True, archived_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
    store.atomic_write_json(os.path.join(vdir, MANIFEST), stub)       # stub first: if the removal below is interrupted the folder is still listed and restorable
    root_real = os.path.realpath(root)
    if not os.path.realpath(vdir).startswith(root_real + os.sep):
        raise StorageError("Refusing to remove a folder outside the studio folder.")
    for name in os.listdir(vdir):
        if name == MANIFEST:
            continue
        p = os.path.join(vdir, name)
        shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
    return {"files": len(m["files"]), "bytes": freed}


# ------------------------------------------------------------------ restore (lazy, on open)
class RestoreCancelled(Exception):
    pass


def restore_video(root, drive_root, vdir, progress=None, cancel=None, copy=shutil.copy2):
    """Copy a video back from Drive, file by file, each verified against the Drive manifest. Files already present and exact are kept (so Retry resumes).
    `progress(i, n, rel)`; `cancel` is a threading.Event. On cancel or error the `.restoring` marker stays (the video shows 'Restoring', Retry continues)."""
    remote = remote_dir_for(root, drive_root, vdir)
    m = read_manifest(remote)
    if m is None:
        raise StorageError("Drive has no readable manifest for this video, so a restore cannot be checked. Nothing was changed.")
    os.makedirs(vdir, exist_ok=True)
    store.atomic_write_json(os.path.join(vdir, RESTORING), {"started": time.strftime("%Y-%m-%dT%H:%M:%S")})
    files = m["files"]
    for i, f in enumerate(files):
        if cancel is not None and cancel.is_set():
            raise RestoreCancelled()
        rel = f["path"]
        src, dst = store.safe_join(remote, rel), store.safe_join(vdir, rel)
        try:
            exact = os.path.isfile(dst) and os.path.getsize(dst) == f["size"] and sha256_file(dst) == f["sha256"]
        except OSError:
            exact = False
        if not exact:
            if not os.path.isfile(src):
                raise StorageError(f"Drive is missing {rel}. The restore stopped; the files already copied are kept.")
            try:
                _copy_verified(src, dst, copy)
            except OSError as e:
                raise StorageError(f"Copying {rel} from Drive failed ({e}). Press Retry to continue where it stopped.")
            if sha256_file(dst) != f["sha256"]:                       # the copy equals Drive but Drive differs from the manifest: Drive file changed after the manifest
                os.remove(dst)
                raise StorageError(f"{rel} on Drive does not match its manifest (changed or damaged). It was not kept.")
        if progress:
            progress(i + 1, len(files), rel)
    bad = verify_files(vdir, m, check_sha=False)
    if bad:
        raise StorageError("After copying, these files do not match: " + ", ".join(p for p, _ in bad[:4]))
    store.atomic_write_json(os.path.join(vdir, MANIFEST), {k: v for k, v in m.items() if k not in ("archived", "archived_at")})
    os.remove(os.path.join(vdir, RESTORING))
    return {"files": len(files), "bytes": m["bytes"]}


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
            j = {"state": "running", "i": 0, "n": 0, "file": None, "error": None, "cancel": cancel, "t0": time.time()}
            self.jobs[key] = j

        def run():
            def prog(i, n, rel):
                j.update(i=i, n=n, file=rel)
            try:
                fn(prog, cancel)
                j["state"] = "done"
            except RestoreCancelled:
                j["state"] = "cancelled"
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
def sync_stubs(root, drive_root, skip_ids=()):
    """After a runtime reset /content is empty. Create an archived stub (manifest.json only) for every Drive video this runtime does not have, so Home lists it
    without restoring it. Videos present locally are left alone. Returns the ids created."""
    made = []
    base = os.path.join(drive_root, "channels")
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        cdir = os.path.join(base, ch)
        for v in sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []:
            vid = f"{ch}/{v}"
            ldir = os.path.join(root, "channels", ch, v)
            if vid in skip_ids or os.path.exists(ldir):
                continue
            m = read_manifest(os.path.join(cdir, v))
            if m is None:
                continue
            os.makedirs(ldir, exist_ok=True)
            store.atomic_write_json(os.path.join(ldir, MANIFEST), dict(m, archived=True))
            made.append(vid)
    return made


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


# ------------------------------------------------------------------ soft delete (30 days, undo) - the Drive folder is never touched (Q1 option A)
def _trash_path(shared):
    return os.path.join(shared, TRASH_INDEX)


def trash_list(shared):
    try:
        with open(_trash_path(shared), encoding="utf-8") as f:
            d = json.load(f)
        items = d.get("items") if isinstance(d, dict) else None
        return [i for i in items if isinstance(i, dict) and isinstance(i.get("id"), str)] if isinstance(items, list) else []
    except (OSError, ValueError):
        return []


def _trash_save(shared, items):
    store.atomic_write_json(_trash_path(shared), {"schema": 1, "items": items})


def soft_delete(root, shared, vid, is_open=False, busy=False, now=None):
    """Move the LOCAL folder to <root>/.trash/ and record it. Refused when open or busy. Drive is untouched. Returns the trash item."""
    if is_open:
        raise StorageError("This video is open. Open another video first, then delete it.")
    if busy:
        raise StorageError("A job is running for this video. Wait for it to finish.")
    ch, v = _split(vid)
    vdir = store.safe_join(root, "channels", ch, v)
    if not os.path.isdir(vdir):
        raise StorageError("This video folder no longer exists.")
    now = now or time.time()
    m = read_manifest(vdir)
    title = (m or {}).get("title")
    if not title:
        try:
            title = store.load_project(os.path.join(vdir, "project.json")).get("title")
        except (OSError, ValueError):
            title = v
    tdir_name = f"{ch}__{v}__{int(now)}"
    tdir = os.path.join(root, TRASH, tdir_name)
    os.makedirs(os.path.dirname(tdir), exist_ok=True)
    os.rename(vdir, tdir)
    item = {"id": vid, "title": title or v, "channel": ch, "deleted_at": now, "purge_after": now + PURGE_DAYS * 86400, "local": tdir_name,
            "was": state_of(tdir) if os.path.isdir(tdir) else "local"}
    _trash_save(shared, [i for i in trash_list(shared) if i["id"] != vid] + [item])
    return item


def undo_delete(root, shared, vid):
    """Put a soft-deleted video back. If the local trash copy is gone (runtime reset) the Drive folder is listed again as 'On Drive only'."""
    items = trash_list(shared)
    it = next((i for i in items if i["id"] == vid), None)
    if it is None:
        raise StorageError("That video is not in Recently deleted any more.")
    ch, v = _split(vid)
    vdir = store.safe_join(root, "channels", ch, v)
    if os.path.exists(vdir):
        raise StorageError("A video with that name already exists; rename or archive it first.")
    tdir = os.path.join(root, TRASH, it["local"])
    if os.path.isdir(tdir):
        os.makedirs(os.path.dirname(vdir), exist_ok=True)
        os.rename(tdir, vdir)
    _trash_save(shared, [i for i in items if i["id"] != vid])
    return it


def purge(root, shared, vid, confirm=False, now=None):
    """Delete the LOCAL trash copy for good (typed confirmation in the UI). Only after the 30 days; the Drive folder stays (manual in Drive)."""
    if not confirm:
        raise StorageError("Confirm first: this removes the local copy for good.")
    items = trash_list(shared)
    it = next((i for i in items if i["id"] == vid), None)
    if it is None:
        raise StorageError("That video is not in Recently deleted.")
    if (now or time.time()) < it["purge_after"]:
        raise StorageError(f"Videos stay {PURGE_DAYS} days in Recently deleted. This one can be removed for good after {time.strftime('%d %b', time.localtime(it['purge_after']))}.")
    tdir = os.path.join(root, TRASH, it["local"])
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


# ------------------------------------------------------------------ duplicate as blank script
def duplicate_blank(root, vid, new_title=None):
    """Copies title, voice, settings, pronunciations, paragraphs' TEXT (no audio, no media) into a new video folder with the next free episode number.
    Naming: 'Copy of <title>' unless a title is given. Returns the new project dict. Look/section files are copied (voice and look are kept), media/audio are not."""
    ch, v = _split(vid)
    src = store.safe_join(root, "channels", ch, v)
    if state_of(src) != "local":
        raise StorageError("This video is on Drive only. Open it first (it is copied back), then duplicate it.")
    p = store.load_project(os.path.join(src, "project.json"))
    base = os.path.join(root, "channels", ch)
    nums = [store.load_project(os.path.join(base, d, "project.json")).get("number", 0) for d in os.listdir(base) if os.path.isfile(os.path.join(base, d, "project.json"))]
    number = max([n for n in nums if isinstance(n, int)] + [0]) + 1
    title = (new_title or f"Copy of {p.get('title') or v}").strip()
    ndir = store.video_dir(root, p["channel"], number, title)
    if os.path.exists(ndir):
        raise StorageError("A video with that title and number exists already.")
    proj = store.new_project(p["channel"], number, title, [q["text"] for q in p["paragraphs"]], p.get("voice_id"), dict(p.get("settings") or {}), dict(p.get("pronunciations") or {}),
                             voice_sig=p.get("voice_sig"))
    os.makedirs(ndir)
    store.atomic_write_json(os.path.join(ndir, "project.json"), proj)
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
    return rows


def file_path(vdir, rel):
    """Absolute path of one file of THIS video for a download. Refuses '..', absolute paths, dot files and anything not in the file list."""
    if not isinstance(rel, str) or not rel or rel.startswith(("/", "\\")) or ".." in rel.replace("\\", "/").split("/") or "\x00" in rel:
        raise StorageError("That file name is not allowed.")
    if rel not in set(list_files(vdir)):
        raise StorageError("That file does not exist in this video (it may not have been made yet).")
    p = store.safe_join(vdir, rel)
    if not os.path.isfile(p):
        raise StorageError("That file does not exist in this video (it may not have been made yet).")
    return p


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
                q = store.SyncQueue(vdir, os.path.join(self.drive_root, os.path.relpath(vdir, os.path.abspath(self.root))), copy=self.copy, on_idle=self.on_idle)
                self.queues[vdir] = q
            return q

    def adopt_local(self):
        """After a restart: a durable queue for every local video (its saved pending list is loaded) plus a comparison with Drive. Returns the files re-queued."""
        n = []
        base = os.path.join(self.root, "channels")
        for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            for v in sorted(os.listdir(os.path.join(base, ch))):
                d = os.path.join(base, ch, v)
                if state_of(d) == "local":
                    n += self.queue_for(d).compare_with_remote()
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
            failing = sum(1 for q in self.queues.values() for n in q.failed.values() if n >= 3)
        return {"pending": sum(per.values()), "per_video": per, "last_error": errs[0] if errs else None, "failing": failing, "running": bool(self._thread)}
