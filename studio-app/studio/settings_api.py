"""Read / apply of the two app-wide Inspector sections (`app_prefs`, `library`) and the Connection panel data. No Gradio. These need no open video."""
import copy
import time

from . import library, schematools as st, script_settings, shell_api, store

SERVER_START = time.time()
STORAGE_DEFAULT = {"auto_archive": "ask", "video_idle_minutes": 20, "models": {k: {"idle_minutes": 10, "policy": "ask"} for k in ("voice", "checker", "aligner")},
                   "unload_after_work": False, "backup_reminder": False}              # live since the Storage session (v3-19); defaults: ask, 20 min videos, 10 min models (USER 2026-12-04)


def storage_prefs(S):
    """The `storage` block with every default filled in (an older file with only some keys still works)."""
    raw = shell_api._prefs_raw(S).get("storage")
    out = copy.deepcopy(STORAGE_DEFAULT)
    if isinstance(raw, dict) and not st.check(st.load("app_prefs")["properties"]["storage"], raw):
        for k, v in raw.items():
            if k == "models":
                for mk, mv in v.items():
                    out["models"][mk].update(mv)
            else:
                out[k] = v
    return out


def read(S, section):
    if section == "library":
        return library.settings_get(S.shared)
    if section == "script":
        return script_settings.read(S.shared)
    v = shell_api.prefs_get(S)
    v["storage"] = storage_prefs(S)
    return v


def apply(S, section, value):
    if section == "library":
        library.settings_set(S.shared, value)
        return
    if section == "script":
        script_settings.apply(S.shared, value)
        return
    cur = read(S, "app_prefs")
    ns = value.get("storage", cur["storage"])
    errs = st.check(st.load("app_prefs")["properties"]["storage"], ns) if ns != cur["storage"] else []
    if errs:
        raise ValueError("Storage and memory: " + "; ".join(f"{e.get('path', '')} {e['msg']}".strip() for e in errs[:3]))
    for k in shell_api.PREF_DEFAULTS:
        if k in value and value[k] != cur[k]:
            shell_api.prefs_set(S, k, value[k])
    raw = shell_api._prefs_raw(S)
    raw["storage"] = ns
    store.atomic_write_json(shell_api._prefs_path(S), raw)


def connection(S):
    """Rows of the Settings Connection panel. Drive copy comes from the open video's engine (Session.info); without a video there is nothing to report."""
    out = {"server_since": time.strftime("%H:%M", time.localtime(SERVER_START)), "server_since_ts": SERVER_START, "gpu": None, "drive": None, "drive_pending": 0, "has_video": bool(S.dir)}
    if S.hub is not None:                                     # storage session: ALL videos, not only the open one
        h = S.hub.status()
        out["drive"], out["drive_pending"], out["has_video"] = ("copying" if h["pending"] else "ok"), h["pending"], True
    elif S.dir:
        i = S.info()
        out["drive"], out["drive_pending"] = i["drive_sync"], int(i["drive_pending"] or 0)
    return out
