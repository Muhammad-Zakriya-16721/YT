"""Read / apply of the two app-wide Inspector sections (`app_prefs`, `library`) and the Connection panel data. No Gradio. These need no open video."""
import copy
import shutil, subprocess, time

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


def probe_gpu():
    """The graphics card of THIS runtime, from real sources: nvidia-smi (name, memory used/total, utilisation), else torch. Returns (info or None, reason). Never raises."""
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=4)
        if r.returncode == 0 and r.stdout.strip():
            n, used, tot, util = [x.strip() for x in r.stdout.strip().splitlines()[0].split(",")[:4]]
            return {"name": n, "used_mb": float(used), "total_mb": float(tot), "util": (float(util) if util.replace(".", "", 1).isdigit() else None)}, ""
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    try:
        import torch
        if torch.cuda.is_available():
            free, tot = torch.cuda.mem_get_info()
            return {"name": torch.cuda.get_device_name(0), "used_mb": round((tot - free) / 1048576, 1), "total_mb": round(tot / 1048576, 1), "util": None}, ""
    except Exception:
        pass
    return None, "No GPU in this runtime"


def _drive_free(S):
    try:
        return shutil.disk_usage(S.drive_root).free if getattr(S, "drive_root", None) else None
    except OSError:
        return None


def connection(S):
    """Rows of the Settings Connection panel. Drive copy comes from the open video's engine (Session.info); without a video there is nothing to report."""
    out = {"server_since": time.strftime("%H:%M", time.localtime(SERVER_START)), "server_since_ts": SERVER_START, "uptime_s": int(time.time() - SERVER_START), "gpu": None, "gpu_reason": "", "drive_free": _drive_free(S), "drive": None, "drive_pending": 0, "has_video": bool(S.dir)}
    out["gpu"], out["gpu_reason"] = probe_gpu()
    if S.hub is not None:                                     # storage session: ALL videos, not only the open one
        h = S.hub.status()
        out["drive"], out["drive_pending"], out["has_video"] = ("copying" if h["pending"] else "ok"), h["pending"], True
    elif S.dir:
        i = S.info()
        out["drive"], out["drive_pending"] = i["drive_sync"], int(i["drive_pending"] or 0)
    return out
