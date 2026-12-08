"""Server functions of the Storage session (ops `sto_*`): storage card data, archive, lazy restore, idle prompts, soft delete, duplicate, Files panel, per-video zip.
No Gradio. Every answer is JSON; errors come back as {"ok": False, "error": text written for people}. Nothing here runs on a timer: the page's own poll calls `poll_part`."""
import os
import shutil
import threading
import time

from . import backup, home_api, idle as idle_mod, modelload, settings_api, steps as steps_mod, storage, store

POLL_EVERY_S = 15.0                                   # the idle check is recomputed at most this often (it walks folders)


def _vid(S):
    return f"{S.project['channel']}/{S.project['folder']}" if S.dir and S.project else None


def _vdir(S, root, vid):
    ch, v = storage._split(vid)
    return store.safe_join(root, "channels", ch, v)


def _size(d):
    n = 0
    for dp, dn, fn in os.walk(d):
        for f in fn:
            try:
                n += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return n


def _busy(S, vid=None):
    """A job runs for the OPEN video (jobs live in memory for the open video only)."""
    if vid is not None and vid != _vid(S):
        return False
    return bool(S.dir and (S.engine.state in ("running", "pausing") or (S.render_state or {}).get("state") == "running" or (S._rt and S._rt.is_alive())
                           or (S._sjob and S._sjob.running())))


def job_running(S):
    return _busy(S) or bool(S.restores.running()) or modelload.running(S)


def _pending(S, vid):
    if S.hub is None:
        return 0 if S.drive_root else None
    st = S.hub.status()["per_video"]
    return st.get(vid, 0)


def _has_drive(S):
    return storage.drive_ok(S.root, S.drive_root)[0]


def video_rows(S, root):
    """Every video folder with its storage state: id, title, state, size, mtime, pending, open."""
    out = []
    base = os.path.join(root, "channels")
    cur = _vid(S)
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        cdir = os.path.join(base, ch)
        for v in sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []:
            d = os.path.join(cdir, v)
            if not os.path.isdir(d):
                continue
            st = storage.state_of(d)
            if st == "missing":
                continue
            vid = f"{ch}/{v}"
            m = storage.read_manifest(d) if st != "local" else None
            title = (m or {}).get("title") or v
            if st == "local":
                try:
                    title = store.load_project(os.path.join(d, "project.json")).get("title") or v
                except (OSError, ValueError):
                    pass
            try:
                mt = os.path.getmtime(os.path.join(d, "project.json")) if st == "local" else os.path.getmtime(d)
            except OSError:
                mt = time.time()
            out.append({"id": vid, "title": title, "state": st, "size": _size(d) if st == "local" else (m or {}).get("bytes", 0), "mtime": mt, "open": vid == cur,
                        "pending": _pending(S, vid) if st == "local" else 0, "broken": bool(st == "local" and title == v and _unreadable(d))})
    return out


def _unreadable(d):
    try:
        store.load_project(os.path.join(d, "project.json"))
        return False
    except (OSError, ValueError):
        return True


def _models_info(S):
    if S.models is None:
        return []
    inf = S.models.info()
    for i in inf:
        i["label"] = idle_mod.MODEL_LABEL[i["kind"]]
        i["pinned"] = i["kind"] in idle_mod.PINNED
    return inf


def state(S, root):
    prefs = settings_api.storage_prefs(S)
    vids = video_rows(S, root)
    try:
        du = shutil.disk_usage(root)
        disk = {"total": du.total, "used": du.used, "free": du.free}
    except OSError:
        disk = None
    gpu = S.models.gpu_mb() if S.models else None
    hub = S.hub.status() if S.hub else {"pending": 0, "per_video": {}, "last_error": None, "failing": 0, "running": False}
    for v in vids:
        v["idle_min"] = int(S.idle.idle_minutes("video:" + v["id"], v["mtime"])) if v["state"] == "local" and not v["open"] else 0
    return {"ok": True, "prefs": prefs, "videos": vids, "models": _models_info(S), "gpu_mb": gpu, "disk": disk, "drive": {"connected": _has_drive(S), "reason": storage.drive_ok(S.root, S.drive_root)[1], **hub},
            "trash": storage.deleted_items(S.root, S.shared, S.drive_root), "events": list(S.events[-20:]), "busy": job_running(S), "open": _vid(S),
            "finished": [v["id"] for v in vids if v["state"] == "local" and not v["open"] and _finished(S, root, v["id"])]}


def _finished(S, root, vid):
    try:
        p = {"id": vid, "title": vid, "channel": vid.split("/")[0], "paras": 0, "mtime": time.time()}
        d, _ = home_api._derived_closed(root, _vdir(S, root, vid))
        return home_api.finished(d)
    except Exception:
        return False


# ------------------------------------------------------------------ actions
def archive(S, root, vid, summary=None, progress=None):
    d = _vdir(S, root, vid)
    if summary is None:
        try:
            dd, _ = home_api._derived_closed(root, d)
            summary = home_api.summary_of(dd)
        except Exception:
            summary = None
    r = storage.archive_video(root, S.drive_root, d, busy=_busy(S, vid), is_open=(vid == _vid(S)), summary=summary, progress=progress, still_closed=lambda: vid != _vid(S))
    S.log_event("ok", f"Archived {vid.split('/')[1]}: Drive holds an exact copy, {r['bytes'] // 1048576} MB freed here.")
    return r


def archive_bg(S, root, ids):
    """B5 (v3-20): archive one or more videos as ONE background job (the same job class as restore), so the web request returns at once and a slow Drive copy cannot time it out.
    Poll with `sto_archive_poll`. Each video is still archived by `archive()` (copy, read back, verify, only then remove); a failed one is listed, the others continue."""
    ids = [i for i in (ids or []) if isinstance(i, str)]
    if not ids:
        raise storage.StorageError("Nothing to archive.")
    if job_running(S):
        raise storage.StorageError("A job is running. Archive after it finishes.")
    jobs = _arch_jobs(S)
    if jobs.running():
        raise storage.StorageError("An archive is already running. Wait for it to finish.")
    ok, why = storage.drive_ok(root, S.drive_root)
    if not ok:
        raise storage.StorageError(why)
    res = {"done": [], "failed": [], "bytes": 0, "current": None, "asked": len(ids)}
    S._arch_res = res

    def run(prog, cancel):
        for vid in ids:
            res["current"] = vid
            try:
                r = archive(S, root, vid, progress=prog)
                res["done"].append(vid)
                res["bytes"] += r.get("bytes", 0)
            except (storage.StorageError, ValueError, OSError) as e:
                res["failed"].append({"id": vid, "error": str(e)})
        res["current"] = None
    jobs.start("archive", run)
    return archive_poll(S)


def _arch_jobs(S):
    if getattr(S, "archives", None) is None:
        S.archives = storage.RestoreJobs()
    return S.archives


def archive_poll(S):
    st = _arch_jobs(S).status("archive")
    res = getattr(S, "_arch_res", None) or {"done": [], "failed": [], "bytes": 0, "current": None, "asked": 0}
    return {"status": st, **res}


def restore_start(S, root, vid):
    d = _vdir(S, root, vid)
    if storage.state_of(d) not in ("drive", "restoring", "damaged"):
        raise storage.StorageError("This video is already on this runtime.")
    drive = S.drive_root
    ok, why = storage.drive_ok(root, drive)
    if not ok:
        raise storage.StorageError(why)
    def run(prog, cancel):
        r = storage.restore_video(root, drive, d, prog, cancel)
        if r.get("conflicts"):
            S.log_event("warn", f"Restored {vid.split('/')[1]}. {len(r['conflicts'])} local file(s) that differed were kept in .restore_conflict inside the video folder.")
    S.restores.start(vid, run)
    return S.restores.status(vid)


def unload_model(S, kind, why="by you"):
    if S.models is None:
        raise storage.StorageError("The AI models are not part of this run.")
    if kind not in idle_mod.MODEL_KINDS:
        raise storage.StorageError("Unknown model.")
    if kind in idle_mod.PINNED:
        raise storage.StorageError(idle_mod.PINNED_WHY)
    if job_running(S):
        raise storage.StorageError("A job is running. Unload after it finishes (models reload by themselves when needed).")
    r = S.models.unload(kind)
    mb = r["freed_mb"]
    S.log_event("info", f"Unloaded {idle_mod.MODEL_LABEL[kind]} ({why})." + (f" Freed {mb:.0f} MB of GPU memory." if mb else ""))
    return r


def idle_answer(S, root, key, choice, minutes=None):
    """choice: extend (snooze `minutes`), now (do it), never (set the kind's policy to Manual)."""
    kind, _, ident = key.partition(":")
    if kind not in ("video", "model"):
        raise storage.StorageError("Unknown item.")
    if choice == "extend":
        S.idle.snooze(key, float(minutes or 10))
        return {}
    if choice == "never":
        raw = settings_api.read(S, "app_prefs")
        sp = raw["storage"]
        if kind == "video":
            sp["auto_archive"] = "off"
        else:
            sp["models"][ident]["policy"] = "off"
        settings_api.apply(S, "app_prefs", raw)
        return {}
    if choice == "now":
        return archive(S, root, ident) if kind == "video" else unload_model(S, ident, "you pressed Unload now")
    raise storage.StorageError("Unknown choice.")


def poll_part(S, root):
    """Called by the page's poll. Cheap: at most one recompute per POLL_EVERY_S. Returns drive pending, due 'ask' prompts and the recent automatic actions. Auto items run in a thread."""
    now = time.time()
    c = S._storage_cache
    busy = job_running(S)
    hub = S.hub.status() if S.hub else None
    out = {"drive": ({"pending": hub["pending"], "open_pending": hub["per_video"].get(_vid(S) or "", 0), "failing": hub["failing"], "error": hub["last_error"]} if hub else None), "restoring": S.restores.running(), "events": list(S.events[-5:]),
           "loading": ({"kind": S.models.loading, "last_s": S.models.load_s.get(S.models.loading)} if S.models and S.models.loading else None), "mload": modelload.status(S)}
    if c.get("at", 0) + POLL_EVERY_S > now and c.get("busy") == busy:
        out["idle"] = c.get("idle", [])
        return out
    prefs = settings_api.storage_prefs(S)
    videos, ask, auto = [], [], []
    for v in video_rows(S, root):
        videos.append({"id": v["id"], "title": v["title"], "mtime": v["mtime"], "size": v["size"], "local": v["state"] == "local",
                       "on_drive_ok": _has_drive(S) and v["pending"] == 0 and v["state"] == "local"})
    models = [{"kind": i["kind"], "loaded": i["loaded"], "mb": i["mb"], "load_s": i["load_s"]} for i in _models_info(S)]
    for it in S.idle.due(prefs, videos, models, open_id=_vid(S), busy=_busy(S), job_running=busy):
        (auto if it["policy"] == "auto" else ask).append(it)
    out["idle"] = c["idle"] = ask
    c["at"], c["busy"] = now, busy
    if prefs.get("unload_after_work") and S._was_busy and not busy and S.models:
        auto += [{"key": "model:" + i["kind"], "kind": i["kind"], "id": i["kind"], "policy": "auto", "after_work": True} for i in _models_info(S) if i["loaded"] and not i["pinned"]]
    S._was_busy = busy
    if auto and not (S._auto and S._auto.is_alive()) and not busy:
        S._auto = threading.Thread(target=_run_auto, args=(S, root, auto), daemon=True)
        S._auto.start()
    return out


def _run_auto(S, root, items):
    for it in items:
        if job_running(S):                                              # a job started meanwhile: stop, nothing is done while work runs
            return
        try:
            if it["kind"] == "video":
                archive(S, root, it["id"])
            else:
                unload_model(S, it["id"], "after the work was done" if it.get("after_work") else f"idle {it.get('limit_min', '')} min, automatic")
        except Exception as e:
            S.idle.snooze(it["key"], 30)                               # a failing automatic action must not retry every poll
            S.log_event("bad", f"Automatic action skipped ({it['label'] if 'label' in it else it['id']}): {e}")


# ------------------------------------------------------------------ Files panel
def files(S, root, vid=None, check_sha=False):
    vid = vid or _vid(S)
    if not vid:
        return {"ok": True, "files": [], "state": None, "note": "Open a video to see its files."}
    d = _vdir(S, root, vid)
    st = storage.state_of(d)
    remote = storage.remote_dir_for(root, S.drive_root, d) if S.drive_root else None
    rows = storage.file_rows(d, remote, check_sha) if st in ("local", "drive") else []
    pend = _pending(S, vid)
    return {"ok": True, "id": vid, "state": st, "files": rows, "pending": pend, "drive": bool(S.drive_root), "folder": d, "remote": remote,
            "missing_hint": {"audio": "No audio yet: make it on the Voice step.", "subtitles.srt": "Subtitles are made after the audio check.", "final.mp4": "No final render yet.", "draft.mp4": "No draft render yet."}}


def download(S, root, vid, rel):
    d = _vdir(S, root, vid)
    if storage.state_of(d) != "local":
        raise storage.StorageError("This video is on Drive only. Restore it to download single files.")
    return storage.file_path(d, rel)


def export_zip(S, root, vid, include):
    d = _vdir(S, root, vid)
    if storage.state_of(d) != "local":
        raise storage.StorageError("This video is on Drive only. Restore it first.")
    inc = [c for c in (include or []) if c in ("media", "audio", "renders")]
    title = (store.load_project(os.path.join(d, "project.json")).get("title") or "video")
    out = os.path.join(backup.export_dir(root), f"{store.slug(vid.split('/')[1])}-{time.strftime('%Y%m%d-%H%M%S')}.zip")
    for old in (os.listdir(backup.export_dir(root)) if os.path.isdir(backup.export_dir(root)) else []):
        if old.startswith(store.slug(vid.split("/")[1]) + "-") and old.endswith(".zip"):
            try:
                os.remove(os.path.join(backup.export_dir(root), old))     # latest only, like the backup zip
            except OSError:
                pass
    r = storage.export_zip(d, out, inc)
    return {"file": out, "name": os.path.basename(out), "title": title, **r}


# ------------------------------------------------------------------ dispatcher
def act(S, root, a):
    op = (a or {}).get("op")
    try:
        if op == "sto_state":
            return state(S, root)
        if op == "sto_archive":
            return {"ok": True, **archive(S, root, a.get("id"))}
        if op == "sto_archive_bg":
            return {"ok": True, **archive_bg(S, root, a.get("ids"))}
        if op == "sto_archive_poll":
            return {"ok": True, **archive_poll(S)}
        if op == "sto_archive_many":
            if job_running(S):
                raise storage.StorageError("A job is running. Archive after it finishes.")
            done, failed = [], []
            for vid in a.get("ids") or []:
                try:
                    archive(S, root, vid)
                    done.append(vid)
                except (storage.StorageError, ValueError, OSError) as e:
                    failed.append({"id": vid, "error": str(e)})
            return {"ok": True, "done": done, "failed": failed}
        if op == "sto_archive_finished":
            ids = state(S, root)["finished"]
            return act(S, root, {"op": "sto_archive_many", "ids": ids}) | {"asked": len(ids)}
        if op == "sto_restore":
            return {"ok": True, "status": restore_start(S, root, a.get("id"))}
        if op == "sto_restore_status":
            return {"ok": True, "status": S.restores.status(a.get("id")), "state": storage.state_of(_vdir(S, root, a.get("id")))}
        if op == "sto_restore_cancel":
            S.restores.cancel(a.get("id"))
            return {"ok": True}
        if op == "sto_prefs":                                           # {patch: {auto_archive, video_idle_minutes, unload_after_work, backup_reminder, models: {kind: {idle_minutes, policy}}}}
            raw = settings_api.read(S, "app_prefs")
            patch = a.get("patch") or {}
            if not isinstance(patch, dict):
                raise storage.StorageError("Nothing to change.")
            sp = raw["storage"]
            for k, v in patch.items():
                if k == "models" and isinstance(v, dict):
                    for mk, mv in v.items():
                        if mk not in sp["models"] or not isinstance(mv, dict):
                            raise storage.StorageError("Unknown model.")
                        sp["models"][mk].update(mv)
                elif k in sp and k != "models":
                    sp[k] = v
                else:
                    raise storage.StorageError(f"Unknown storage setting {k!r}.")
            settings_api.apply(S, "app_prefs", raw)
            S._storage_cache = {}
            return {"ok": True, "prefs": settings_api.storage_prefs(S)}
        if op == "sto_unload":
            return {"ok": True, **unload_model(S, a.get("kind"))}
        if op == "sto_unload_all":
            freed = 0.0
            for k in idle_mod.MODEL_KINDS:
                if k not in idle_mod.PINNED and S.models is not None and S.models.loaded(k):          # "Free GPU memory": the big model(s) only; the pinned one stays
                    freed += unload_model(S, k).get("freed_mb") or 0.0
            return {"ok": True, "freed_mb": round(freed, 1)}
        if op == "sto_idle":
            return {"ok": True, **idle_answer(S, root, a.get("key") or "", a.get("choice"), a.get("minutes"))}
        if op == "sto_files":
            return files(S, root, a.get("id"), bool(a.get("sha")))
        if op == "sto_download":
            p = download(S, root, a.get("id"), a.get("path"))
            return {"ok": True, "file": p, "name": os.path.basename(p), "size": os.path.getsize(p)}
        if op == "sto_export":
            return {"ok": True, **export_zip(S, root, a.get("id"), a.get("include"))}
        if op == "sto_verify":
            return files(S, root, a.get("id"), True)
        if op == "sto_duplicate":
            p = storage.duplicate_blank(root, a.get("id"), a.get("title"), S.shared)
            S.log_event("ok", f"Created {p['title']} (EP{int(p['number']):02d}) from a blank copy.")
            return {"ok": True, "id": f"{p['channel']}/{p['folder']}", "title": p["title"]}
        if op == "sto_delete":
            items = []
            for vid in a.get("ids") or []:
                it = storage.soft_delete(root, S.shared, vid, is_open=(vid == _vid(S)), busy=_busy(S, vid), drive_root=S.drive_root)
                try:
                    it["only_copy"] = storage.purge_report(root, S.shared, vid, S.drive_root)["only_copy"]          # honest text for the toast: is the local copy the ONLY copy?
                except Exception:
                    it["only_copy"] = True
                items.append(it)
            return {"ok": True, "items": items}
        if op == "sto_undo_delete":
            storage.undo_delete(root, S.shared, a.get("id"), drive_root=S.drive_root)
            return {"ok": True}
        if op == "sto_purge":
            storage.purge(root, S.shared, a.get("id"), a.get("confirm"), drive_root=S.drive_root, only_copy_confirm=a.get("only_copy"))
            return {"ok": True}
        if op == "sto_purge_check":
            return {"ok": True, **storage.purge_report(root, S.shared, a.get("id"), S.drive_root)}
        if op == "sto_trash_sync":
            return {"ok": True, **storage.sync_trash(root, S.shared, a.get("id"), S.drive_root)}
        if op == "sto_trash_export":
            out = os.path.join(backup.export_dir(root), f"deleted-{store.slug(a.get('id', '').split('/')[-1]) or 'video'}-{time.strftime('%Y%m%d-%H%M%S')}.zip")
            r = storage.export_trash_zip(root, S.shared, a.get("id"), out)
            return {"ok": True, "file": out, "name": os.path.basename(out), **r}
        return {"ok": False, "error": f"unknown action {op!r}"}
    except Exception as e:
        return {"ok": False, "error": str(e) if isinstance(e, ValueError) else f"{type(e).__name__}: {e}"}
