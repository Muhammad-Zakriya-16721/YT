"""Backup / export of all videos as ONE zip, built in a background thread (no Gradio). Scope (USER, via MAIN 2026-12-04):
ON by default: project JSON (every video's small text files), the media you uploaded, the Library + presets + defaults + saved styles.
OFF by default (checkboxes, each with its size): generated voice audio (caption timings in the project JSON depend on it) and rendered videos.
NEVER included: settings.json (it holds the Wikimedia contact), voice reference clips (voices/), the UI prefs, caches, derived posters/previews, the exports folder itself.
The zip holds manifest.json: every file with path, size and sha256, plus the app label and the date (a later Storage session reuses it)."""
import hashlib
import json
import os
import threading
import time
import zipfile

APP = "Voice Studio"
APP_VERSION = "IA v3"                       # the repo has no version number yet; this names the UI generation
FORMAT = 1
CATS = ("project", "media", "library", "audio", "renders")
DEFAULT_ON = {"project": True, "media": True, "library": True, "audio": False, "renders": False}
LABEL = {"project": "Project files (JSON)", "media": "Your uploaded pictures, GIFs and clips", "library": "Library, presets and defaults", "audio": "Generated voice audio", "renders": "Rendered videos"}
TEXT_EXT = (".json", ".srt", ".ass", ".vtt", ".html", ".txt")
DERIVED = (".poster.jpg", ".preview.mp4", ".part", ".tmp")
SHARED_DIRS = ("library", "presets", "defaults", "styles")          # v3-14: saved styles (looks live here) and the "deleted" records are part of the backup
SHARED_FILES = ("pronunciations.json",)
NEVER = ("settings.json",)
STATE = {"state": "idle", "done": 0, "total": 0, "file": None, "error": None, "bytes": 0, "name": None}
_lock = threading.Lock()


def _walk(base, rel_prefix=""):
    for dp, dn, fn in os.walk(base):
        dn[:] = sorted(d for d in dn if not d.startswith(".") and d not in ("exports", "cache", "__pycache__"))
        for f in sorted(fn):
            if f.startswith(".") or f in NEVER or f.endswith(DERIVED):
                continue
            full = os.path.join(dp, f)
            yield full, rel_prefix + os.path.relpath(full, base).replace(os.sep, "/")


def collect(root, shared):
    """[(category, absolute path, path inside the zip, size)] for everything that could be exported."""
    out = []
    base = os.path.join(root, "channels")
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        for v in sorted(os.listdir(os.path.join(base, ch))):
            d = os.path.join(base, ch, v)
            if not os.path.isfile(os.path.join(d, "project.json")):
                continue
            pre = f"channels/{ch}/{v}/"
            for full, rel in _walk(d):
                top = rel.split("/", 1)
                if len(top) == 2:
                    cat = "media" if top[0] == "media" else "audio" if top[0] == "audio" else None
                    if cat is None and top[0] == "inspector":
                        cat = "project"
                else:
                    cat = "renders" if rel.endswith(".mp4") else "project" if rel.endswith(TEXT_EXT) else None
                if cat:
                    out.append((cat, full, pre + rel, os.path.getsize(full)))
    for sd in SHARED_DIRS:
        p = os.path.join(shared, sd)
        if os.path.isdir(p):
            for full, rel in _walk(p, sd + "/"):
                out.append(("library", full, "shared/" + rel, os.path.getsize(full)))
    if os.path.abspath(root) != os.path.abspath(shared):                  # Colab: cards, diagrams and subtitle styles live on the local disk first, looks on Drive
        p = os.path.join(root, "styles")
        if os.path.isdir(p):
            for full, rel in _walk(p, "styles/"):
                out.append(("library", full, "local/" + rel, os.path.getsize(full)))
    for sf in SHARED_FILES:
        p = os.path.join(shared, sf)
        if os.path.isfile(p):
            out.append(("library", p, "shared/" + sf, os.path.getsize(p)))
    return out


def warnings(root, shared):
    """Plain-text problems the user should know BEFORE trusting a backup: unreadable project.json, clips whose audio file is missing, a damaged library index. Never raises."""
    out = []
    base = os.path.join(root, "channels")
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        for v in sorted(os.listdir(os.path.join(base, ch))):
            d = os.path.join(base, ch, v)
            pj = os.path.join(d, "project.json")
            if not os.path.isfile(pj):
                continue
            try:
                with open(pj, encoding="utf-8") as f:
                    proj = json.load(f)
                missing = [i + 1 for i, q in enumerate(proj.get("paragraphs") or []) if q.get("audio_file") and not os.path.isfile(os.path.join(d, q["audio_file"]))]
            except (OSError, ValueError, AttributeError):
                out.append(f"{ch}/{v}: project.json cannot be read. The file is backed up as it is, but this video may not open after a restore.")
                continue
            if missing:
                out.append(f"{ch}/{v}: {len(missing)} clip(s) are listed in the project but their audio file is missing ({', '.join(map(str, missing[:6]))}{'…' if len(missing) > 6 else ''}).")
    ip = os.path.join(shared, "library", "index.json")
    if os.path.isfile(ip):
        try:
            with open(ip, encoding="utf-8") as f:
                ok = isinstance(json.load(f).get("items"), list)
        except (OSError, ValueError, AttributeError):
            ok = False
        if not ok:
            out.append("The library index file is damaged. It is backed up as it is; the library will not open until it is repaired.")
    return out


def estimate(root, shared, opts=None):
    """Sizes per category and the total for the chosen ones. opts = {category: bool}; missing = default."""
    files = collect(root, shared)
    on = {c: bool((opts or {}).get(c, DEFAULT_ON[c])) for c in CATS}
    on["project"] = True                                      # without the project files the zip is empty
    cats = {c: {"label": LABEL[c], "files": sum(1 for f in files if f[0] == c), "bytes": sum(f[3] for f in files if f[0] == c), "on": on[c], "default": DEFAULT_ON[c], "fixed": c == "project"} for c in CATS}
    videos = len({tuple(f[2].split("/")[1:3]) for f in files if f[2].startswith("channels/") and f[2].count("/") >= 3})
    return {"cats": cats, "bytes": sum(v["bytes"] for v in cats.values() if v["on"]), "files": sum(v["files"] for v in cats.values() if v["on"]), "videos": videos, "warnings": warnings(root, shared)}


def export_dir(root):
    return os.path.join(root, "exports")


def status():
    with _lock:
        return dict(STATE)


def _set(**kw):
    with _lock:
        STATE.update(kw)


def start(root, shared, opts=None, now=None):
    """Starts the build in a background thread and returns at once. Poll status(). Only one build runs at a time."""
    with _lock:
        if STATE["state"] == "running":
            raise ValueError("A backup is already being made.")
        STATE.update({"state": "running", "done": 0, "total": 0, "file": None, "error": None, "bytes": 0, "name": None})
    t = threading.Thread(target=_build, args=(root, shared, opts, now), daemon=True)
    t.start()
    return t


def _build(root, shared, opts, now):
    try:
        on = {c: bool((opts or {}).get(c, DEFAULT_ON[c])) for c in CATS}
        on["project"] = True
        files = [f for f in collect(root, shared) if on[f[0]]]
        _set(total=sum(f[3] for f in files) or 1)
        ed = export_dir(root)
        os.makedirs(ed, exist_ok=True)
        for old in os.listdir(ed):
            if old.startswith("voice-studio-backup-"):
                try:
                    os.remove(os.path.join(ed, old))
                except OSError:
                    pass
        stamp = time.strftime("%Y-%m-%d_%H%M%S", time.localtime(now) if now else time.localtime())
        name = f"voice-studio-backup-{stamp}.zip"
        part = os.path.join(ed, name + ".part")
        manifest = {"app": APP, "app_version": APP_VERSION, "format": FORMAT, "date": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now) if now else time.localtime()),
                    "included": [c for c in CATS if on[c]], "files": []}
        done = 0
        with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for cat, full, arc, size in files:
                h = hashlib.sha256()
                comp = zipfile.ZIP_DEFLATED if arc.endswith(TEXT_EXT) else zipfile.ZIP_STORED
                zi = zipfile.ZipInfo(arc, time.localtime(os.path.getmtime(full))[:6])
                zi.compress_type = comp
                n = 0
                with open(full, "rb") as src, z.open(zi, "w", force_zip64=True) as dst:
                    for b in iter(lambda: src.read(1 << 20), b""):
                        h.update(b)
                        dst.write(b)
                        n += len(b)
                        done += len(b)
                        _set(done=done, file=arc)
                manifest["files"].append({"path": arc, "size": n, "sha256": h.hexdigest(), "category": cat})
            z.writestr("manifest.json", json.dumps(manifest, indent=1, ensure_ascii=False))
        final = os.path.join(ed, name)
        os.replace(part, final)
        _set(state="done", file=final, name=name, bytes=os.path.getsize(final), done=max(done, 1))
    except Exception as e:
        _set(state="error", error=str(e) if isinstance(e, ValueError) else f"{type(e).__name__}: {e}")
