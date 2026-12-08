"""Read / apply of the two app-wide Inspector sections (`app_prefs`, `library`) and the Connection panel data. No Gradio. These need no open video."""
import copy
import os
import shutil, subprocess, time
from urllib.parse import urlparse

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


NOTEBOOK_HOST = "colab.research.google.com"
SETTINGS_NAME = "settings.json"                      # on Colab: Drive VoxCPM_Studio/settings.json, next to the Wikimedia contact. Only the `notebook_url` key is touched here; other keys (the contact) are neither read nor logged.


def clean_notebook_url(text):
    """The notebook link the person pasted, or '' to clear it. https and the Colab host only, no password part, no spaces: it becomes the target of the 'Open Colab' button."""
    t = (text or "").strip() if isinstance(text, str) else ""
    if not t:
        return ""
    ask = f"Paste the link of your Colab notebook: it starts with https://{NOTEBOOK_HOST}/ (open the notebook in Colab, then copy the address from the browser bar)."
    if len(t) > 500 or any(c.isspace() or ord(c) < 32 for c in t):
        raise ValueError(ask)
    try:
        u = urlparse(t)
        host = u.hostname
    except ValueError:
        raise ValueError(ask)
    if u.scheme != "https" or host != NOTEBOOK_HOST or u.username or u.password or u.port not in (None, 443):
        raise ValueError(ask)
    return t


def _settings_path(S):
    return os.path.join(S.shared, SETTINGS_NAME)


def notebook_get(S):
    """The saved notebook link ('' when none). Reads settings.json but returns only that one key."""
    from . import store
    try:
        v = store.read_json(_settings_path(S), {}).get("notebook_url", "")
    except (store.DamagedFile, OSError):
        return ""
    try:
        return clean_notebook_url(v)
    except ValueError:
        return ""


def notebook_set(S, url):
    """Saves (or, with '', removes) the link next to the other settings, keeping every other key as it is. Atomic. Never logged."""
    from . import store
    url = clean_notebook_url(url)
    path = _settings_path(S)
    try:
        d = store.read_json(path, {})
    except store.DamagedFile:
        raise ValueError("settings.json on Drive is damaged, so the link was not saved. The damaged file was kept next to it as settings.json.damaged: repair it and put it back, or delete it, then try again.")
    if url:
        d["notebook_url"] = url
    else:
        d.pop("notebook_url", None)
    os.makedirs(S.shared, exist_ok=True)
    store.atomic_write_json(path, d)
    return url


def connection(S):
    """Rows of the Settings Connection panel. Drive copy comes from the open video's engine (Session.info); without a video there is nothing to report."""
    out = {"server_since": time.strftime("%H:%M", time.localtime(SERVER_START)), "server_since_ts": SERVER_START, "uptime_s": int(time.time() - SERVER_START), "gpu": None, "gpu_reason": "", "drive_free": _drive_free(S), "notebook": notebook_get(S), "drive": None, "drive_pending": 0, "has_video": bool(S.dir)}
    out["gpu"], out["gpu_reason"] = probe_gpu()
    if S.hub is not None:                                     # storage session: ALL videos, not only the open one
        h = S.hub.status()
        out["drive"], out["drive_pending"], out["has_video"] = ("copying" if h["pending"] else "ok"), h["pending"], True
    elif S.dir:
        i = S.info()
        out["drive"], out["drive_pending"] = i["drive_sync"], int(i["drive_pending"] or 0)
    return out
