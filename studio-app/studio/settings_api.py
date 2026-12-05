"""Read / apply of the two app-wide Inspector sections (`app_prefs`, `library`) and the Connection panel data. No Gradio. These need no open video."""
import copy
import time

from . import library, schematools as st, script_settings, shell_api, store

SERVER_START = time.time()
STORAGE_DEFAULT = {"auto_archive": "off", "video_idle_minutes": 20, "models": {k: {"idle_minutes": 10} for k in ("voice", "checker", "aligner")}}   # reserved for the Storage session; nothing reads them


def read(S, section):
    if section == "library":
        return library.settings_get(S.shared)
    if section == "script":
        return script_settings.read(S.shared)
    v = shell_api.prefs_get(S)
    raw = shell_api._prefs_raw(S).get("storage")
    v["storage"] = raw if isinstance(raw, dict) and not st.check(st.load("app_prefs")["properties"]["storage"], raw) else copy.deepcopy(STORAGE_DEFAULT)
    return v


def apply(S, section, value):
    if section == "library":
        library.settings_set(S.shared, value)
        return
    if section == "script":
        script_settings.apply(S.shared, value)
        return
    cur = read(S, "app_prefs")
    if value.get("storage") != cur["storage"]:
        raise ValueError("The Storage and memory keys are reserved: they are stored but cannot be changed until the Storage session arrives.")
    for k in shell_api.PREF_DEFAULTS:
        if k in value and value[k] != cur[k]:
            shell_api.prefs_set(S, k, value[k])
    raw = shell_api._prefs_raw(S)
    raw["storage"] = value["storage"]
    store.atomic_write_json(shell_api._prefs_path(S), raw)


def connection(S):
    """Rows of the Settings Connection panel. Drive copy comes from the open video's engine (Session.info); without a video there is nothing to report."""
    out = {"server_since": time.strftime("%H:%M", time.localtime(SERVER_START)), "server_since_ts": SERVER_START, "gpu": None, "drive": None, "drive_pending": 0, "has_video": bool(S.dir)}
    if S.dir:
        i = S.info()
        out["drive"], out["drive_pending"] = i["drive_sync"], int(i["drive_pending"] or 0)
    return out
