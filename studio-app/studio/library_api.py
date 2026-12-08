"""Server functions of the Library and Settings pages: one dispatcher, ops lib_* / set_* / backup_*. Every answer is JSON; errors come back as {"ok": False, "error": text} written for people."""
import os

from . import backup, library, media_api, settings_api, shell_api


def _upload(a):
    real = media_api.safe_upload(a.get("path"))
    if real is None:
        raise library.LibraryError("That upload was not found: add the file again.")
    return real


def act(S, root, a):
    op = (a or {}).get("op")
    try:
        if op == "lib_list":
            r = library.list_items(S.shared, root, a.get("kind") or None, a.get("q") or "", a.get("licence") or "", a.get("used") or "", a.get("sort") or "newest")
            return {"ok": True, **r, "shared_prefix": os.path.join(os.path.abspath(S.shared), "library") + os.sep, "settings": library.settings_get(S.shared), "licences": list(library.LICENCES), "open": bool(S.dir)}
        if op == "lib_check":
            return {"ok": True, **library.check_upload(S.shared, _upload(a))}
        if op == "lib_add":
            return {"ok": True, "item": library.add(S.shared, _upload(a), a.get("name"), a.get("fields") or {})}
        if op == "lib_update":
            return {"ok": True, "item": library.update(S.shared, a.get("id"), a.get("fields") or {})}
        if op == "lib_delete":
            return {"ok": True, **library.delete(S.shared, root, a.get("id"), bool(a.get("confirm")))}
        if op == "lib_undo":
            return {"ok": True, "item": library.undo_delete(S.shared, a.get("id"))}
        if op == "lib_use":
            if not S.dir:
                raise library.LibraryError("Open a video first: the file is copied into that video.")
            e = library.use_in_beat(S, a.get("id"), a.get("beat"))
            return {"ok": True, "media": e["id"]}
        if op == "lib_beats":
            if not S.dir:
                return {"ok": True, "beats": [], "title": None}
            return {"ok": True, "title": S.project["title"], "beats": [{"id": b.id, "text": b.text[:70] + ("…" if len(b.text) > 70 else "")} for b in S.beats()]}
        if op == "set_connection":
            return {"ok": True, **settings_api.connection(S)}
        if op == "set_notebook":
            return {"ok": True, "notebook": settings_api.notebook_set(S, a.get("url"))}
        if op == "backup_estimate":
            return {"ok": True, **backup.estimate(root, S.shared, a.get("opts"))}
        if op == "backup_start":
            backup.start(root, S.shared, a.get("opts"))
            return {"ok": True, "status": backup.status()}
        if op == "backup_status":
            st = backup.status()
            st = {**st, "file": st["file"] if st["state"] == "done" else None}
            return {"ok": True, "status": st}
        return {"ok": False, "error": f"unknown action {op!r}"}
    except Exception as e:
        return {"ok": False, "error": str(e) if isinstance(e, ValueError) else f"{type(e).__name__}: {e}"}
