"""Server functions of the Styles page (v3-14): ops sty_*, dispatched from shell_api.act (every call arrives through vidguard). Every answer is JSON; errors are written for people.
The work is in styles_lib.py; this file only maps ops to it. Reads never need a video; 'Use in videos' and the editors' Edit do."""
from . import styles_lib as SL


def act(S, root, a):
    op = (a or {}).get("op")
    try:
        k, sid = a.get("kind"), a.get("id")
        if op == "sty_list":
            return {"ok": True, **SL.listing(S), "labels": SL.LABEL, "open": bool(S.dir)}
        if op == "sty_get":
            return {"ok": True, "style": SL.detail(S, k, sid), "open": bool(S.dir)}
        if op == "sty_new":
            return {"ok": True, "style": SL.create(S, k, a.get("name"))}
        if op == "sty_rename":
            return {"ok": True, "style": SL.rename(S, k, sid, a.get("name"))}
        if op == "sty_dup":
            return {"ok": True, "style": SL.duplicate(S, k, sid)}
        if op == "sty_apply_doc":
            return {"ok": True, "style": SL.apply_doc(S, k, sid, a.get("doc"))}
        if op == "sty_raw":
            p = SL._path(S, k, sid)
            with open(p, encoding="utf-8") as f:
                return {"ok": True, "text": f.read()}
        if op == "sty_repair":
            return {"ok": True, "style": SL.repair(S, k, sid, a.get("text"))}
        if op == "sty_delete":
            return {"ok": True, **SL.delete(S, k, sid), "deleted_n": len(SL.deleted_list(S))}
        if op == "sty_deleted":
            return {"ok": True, "items": SL.deleted_list(S)}
        if op == "sty_restore":
            return {"ok": True, "style": SL.restore(S, k, sid), "deleted_n": len(SL.deleted_list(S))}
        if op == "sty_default":
            return {"ok": True, "style": SL.set_default(S, k, sid)}
        if op == "sty_videos":
            return {"ok": True, "videos": SL.videos(S, k or "looks", sid)}
        if op == "sty_apply":
            return {"ok": True, **SL.apply_to(S, k, sid, a.get("vids") or [], bool(a.get("replace_edits")))}
        if op == "sty_apply_undo":
            return {"ok": True, **SL.undo_apply(S, a.get("token"))}
        if op == "sty_export":
            fn, text = SL.export_bundle(S, a.get("items"), a.get("kinds"))
            return {"ok": True, "name": fn, "text": text}
        if op == "sty_import_check":
            return {"ok": True, **SL.import_check(S, a.get("text") or "")}
        if op == "sty_import_apply":
            return {"ok": True, **SL.import_apply(S, a.get("text") or "", a.get("decisions") or {})}
        if op == "sty_compare":
            return {"ok": True, **SL.compare(S, k, sid, a.get("other"))}
        if op == "sty_thumb":
            return {"ok": True, "path": SL.thumb(S, k, sid)}
        return {"ok": False, "error": f"unknown action {op!r}"}
    except Exception as e:
        return {"ok": False, "error": str(e) if isinstance(e, ValueError) else f"{type(e).__name__}: {e}"}
