"""Read-only diagnostics for support (v3-22, op `diag_dump`): what a person or Claude needs to see why a run misbehaves, in one JSON. Nothing is changed. Never included: the Wikimedia contact, the
login password, anything from settings.json. Log lines have e-mail addresses replaced and lines mentioning a password removed."""
import hashlib
import logging
import os
import re
import subprocess
import sys
import time

from . import settings_api, steps as steps_mod, storage_api, vidguard

_MAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
LOG_LINES = 200


def _fingerprint():
    """Which code runs: a hash over the names and sizes of the studio/ files (this build has no version number or git checkout on Colab)."""
    h, n = hashlib.sha256(), 0
    base = os.path.dirname(os.path.abspath(__file__))
    for dp, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for f in sorted(files):
            if f.endswith(".pyc"):
                continue
            p = os.path.join(dp, f)
            try:
                h.update(f"{os.path.relpath(p, base)}:{os.path.getsize(p)}\n".encode())
                n += 1
            except OSError:
                pass
    return {"files": n, "sha256_names_sizes": h.hexdigest()[:16]}


def _log_path():
    for name in ("studio", "uvicorn", "gradio"):
        for h in logging.getLogger(name).handlers:
            p = getattr(h, "baseFilename", None)
            if p:
                return p
    return None


def _clean(line):
    return None if "password" in line.lower() else _MAIL.sub("<email>", line.rstrip("\n"))


def log_tail(n=LOG_LINES):
    p = _log_path()
    if not p:
        return {"path": None, "lines": [], "note": "no log file is attached to this run"}
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()[-n * 3:]
    except OSError as e:
        return {"path": p, "lines": [], "note": f"log not readable: {e.__class__.__name__}"}
    return {"path": p, "lines": [c for c in (_clean(x) for x in lines) if c is not None][-n:]}


def dump(S, root, with_pip=False):
    now = time.time()
    models = S.models.info() if S.models is not None else None
    idle = {"last_use_s_ago": {k: int(now - v) for k, v in (S.idle.last or {}).items()}, "snoozed_for_s": {k: int(v - now) for k, v in (S.idle.snoozed or {}).items() if v > now}, "log": [e["text"] for e in S.idle.log[-10:]]}
    opened = None
    if S.dir and S.project:
        st = steps_mod.derive(steps_mod.facts_open(S))
        opened = {"id": vidguard.vid(S), "step": st.get("current"), "paragraphs": len(S.project.get("paragraphs") or [])}
    out = {"v": 1, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "python": sys.version.split()[0], "code": _fingerprint(), "server_up_s": int(now - settings_api.SERVER_START),
           "open_video": opened, "models": models, "model_load": (S.mload or None), "idle": idle, "events": [{"tone": e["tone"], "text": e["text"], "age_s": int(now - e["t"])} for e in S.events[-20:]],
           "drive": (S.hub.status() if S.hub else None), "gpu": settings_api.probe_gpu()[0], "storage_job_running": storage_api.job_running(S), "log": log_tail()}
    if with_pip:
        try:
            r = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True, timeout=60)
            out["pip_freeze"] = r.stdout.splitlines() if r.returncode == 0 else f"failed (code {r.returncode})"
        except (OSError, subprocess.SubprocessError) as e:
            out["pip_freeze"] = f"failed ({e.__class__.__name__})"
    return out
