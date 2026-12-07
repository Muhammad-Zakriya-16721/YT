"""Voice library on Drive: voices/<voice_id>/{ref.wav, voice.json}. Clone-only: every voice is a clip of a real person.

Decided from real-model tests (2026-11-29, user listened): consistent narration needs the clip AND its exact transcript on every call
(prompt-continuation). So a voice without a transcript is saved but flagged `needs_transcript` and the studio warns before using it.
"""
import hashlib
import os
import shutil
import time

from . import adapters, audio, clipcheck, store, textprep, voicecheck


def _clip_hash(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def spoken_chars(text):
    return len(" ".join(p.tts_text for p in textprep.prepare_paragraph(text)))


def save_voice(root, name, clip_path, prompt_text="", consent_note="", notes=""):
    """Copies the clip into the library, measures it (clip check + pace/pitch profile) and writes voice.json.
    Returns the voice dict. The same name again replaces the voice (new clip, new transcript)."""
    if not consent_note.strip():
        raise ValueError("consent note required: write whose voice this is and that they agreed (e.g. 'my own voice')")
    vid = store.slug(name)
    if not vid:
        raise ValueError("voice needs a name with letters or digits")
    x, sr = audio.read_wav(clip_path)
    d = store.voice_dir(root, vid)
    os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, "ref.wav")
    if os.path.abspath(clip_path) != os.path.abspath(dst):
        shutil.copy2(clip_path, dst)
    issues = clipcheck.check_clip(x, sr)
    v = {"id": vid, "name": name.strip(), "clip": "ref.wav", "clip_hash": _clip_hash(dst), "prompt_text": prompt_text.strip(),
         "prompt_text_confirmed": False, "consent_note": consent_note.strip(), "consent_at": time.strftime("%Y-%m-%d"), "notes": notes, "clip_issues": issues,
         "profile": voicecheck.voice_stats(x, sr, chars=spoken_chars(prompt_text) or None), "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
    store.atomic_write_json(os.path.join(d, "voice.json"), {"schema": store.SCHEMA, **v})
    return v


def load_voice(root, vid):
    d = store.voice_dir(root, vid)
    v = store.load_project(os.path.join(d, "voice.json"))
    v["path"] = os.path.join(d, v["clip"])
    v["needs_transcript"] = not (v.get("prompt_text") and v.get("prompt_text_confirmed"))
    return v


def list_voices(root):
    """Every saved voice. A folder starting with `_` (the trash) is not a voice; a voice.json that cannot be read is skipped here and named by `broken_voices` (one bad file must not empty every list)."""
    base = os.path.join(root, "voices")
    out = []
    for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        if n.startswith(("_", ".")) or not os.path.exists(os.path.join(base, n, "voice.json")):
            continue
        try:
            out.append(load_voice(root, n))
        except (OSError, ValueError, KeyError):
            continue
    return out


def broken_voices(root):
    base = os.path.join(root, "voices")
    bad = []
    for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        if n.startswith(("_", ".")) or not os.path.exists(os.path.join(base, n, "voice.json")):
            continue
        try:
            load_voice(root, n)
        except (OSError, ValueError, KeyError):
            bad.append(n)
    return bad


def voice_exists(root, name):
    """The id a name would get, if a voice with that id is already saved (the same name REPLACES a voice, so the UI must ask first)."""
    vid = store.slug(name)
    return vid if vid and os.path.exists(os.path.join(store.voice_dir(root, vid), "voice.json")) else None


def _write(root, vid, v):
    store.atomic_write_json(os.path.join(store.voice_dir(root, vid), "voice.json"), v)


def _raw(root, vid):
    return store.load_project(os.path.join(store.voice_dir(root, vid), "voice.json"))


def rename_voice(root, vid, name):
    """Display name ONLY: the id and the folder stay, so no video can lose its voice."""
    name = (name or "").strip()
    if not name:
        raise ValueError("a voice needs a name")
    if len(name) > 60:
        raise ValueError("the name can have at most 60 characters")
    v = _raw(root, vid)
    v["name"] = name
    _write(root, vid, v)
    return load_voice(root, vid)


def set_notes(root, vid, notes):
    v = _raw(root, vid)
    v["notes"] = (notes or "")[:2000]
    _write(root, vid, v)


def set_consent(root, vid, note):
    v = _raw(root, vid)
    v["consent_note"] = note.strip()
    v["consent_at"] = time.strftime("%Y-%m-%d")
    _write(root, vid, v)


def duplicate_voice(root, vid):
    """A copy under a new id (`<id>_copy`, `_copy_2`...) with the name 'Copy of ...'. The clip is copied, nothing is shared with the original."""
    src = store.voice_dir(root, vid)
    v = _raw(root, vid)
    k, new = 1, f"{vid}_copy"
    while os.path.exists(store.voice_dir(root, new)):
        k += 1
        new = f"{vid}_copy_{k}"
    dst = store.voice_dir(root, new)
    os.makedirs(dst)
    shutil.copy2(os.path.join(src, v["clip"]), os.path.join(dst, v["clip"]))
    v.update({"id": new, "name": f"Copy of {v.get('name') or vid}"[:60], "created": time.strftime("%Y-%m-%dT%H:%M:%S")})
    v.pop("deleted_at", None)
    _write(root, new, v)
    return load_voice(root, new)


# ---- default voice ("Use for new videos"): exactly one id in defaults/default_voice.json
def default_voice(root):
    d = store.load_default(root, "default_voice")
    vid = d.get("id") if isinstance(d, dict) else None
    return vid if vid and os.path.exists(os.path.join(store.voice_dir(root, vid), "voice.json")) else None


def set_default_voice(root, vid):
    if vid is not None:
        store.voice_dir(root, vid)
        if not os.path.exists(os.path.join(store.voice_dir(root, vid), "voice.json")):
            raise ValueError("that voice was not found")
    store.save_default(root, "default_voice", {"id": vid})


# ---- delete = MOVE to voices/_trash (user ruling 2026-12-07): the app never deletes data; the folder stays on Drive and is easy to find
TRASH = "_trash"


def _trash_dir(root):
    return os.path.join(root, "voices", TRASH)


def trash_voice(root, vid):
    src = store.voice_dir(root, vid)
    if not os.path.exists(os.path.join(src, "voice.json")):
        raise ValueError("that voice was not found")
    v = _raw(root, vid)
    v["deleted_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    _write(root, vid, v)
    os.makedirs(_trash_dir(root), exist_ok=True)
    k, name = 1, vid
    while os.path.exists(os.path.join(_trash_dir(root), name)):
        k += 1
        name = f"{vid}_{k}"
    os.rename(src, os.path.join(_trash_dir(root), name))
    return name


def list_trash(root):
    out = []
    t = _trash_dir(root)
    for n in sorted(os.listdir(t)) if os.path.isdir(t) else []:
        try:
            v = store.load_project(os.path.join(t, n, "voice.json"))
            out.append({"folder": n, "id": v.get("id") or n, "name": v.get("name") or n, "deleted_at": v.get("deleted_at")})
        except (OSError, ValueError):
            continue
    return out


def restore_voice(root, folder):
    """Moves a trashed voice back. Refused when a voice with that id exists again (never overwrites)."""
    src = os.path.join(_trash_dir(root), os.path.basename(folder))
    v = store.load_project(os.path.join(src, "voice.json"))
    vid = v.get("id") or os.path.basename(folder)
    dst = store.voice_dir(root, vid)
    if os.path.exists(dst):
        raise ValueError(f"A voice named '{v.get('name') or vid}' exists again. Rename or remove that one first; the deleted copy stays in voices/_trash.")
    v.pop("deleted_at", None)
    store.atomic_write_json(os.path.join(src, "voice.json"), v)
    os.rename(src, dst)
    return load_voice(root, vid)


# ---- clip check cached by clip_hash (re-checking the same saved sample costs nothing)
def voice_check(root, vid, force=False):
    from . import clipcheck
    d = store.voice_dir(root, vid)
    v = load_voice(root, vid)
    cp = os.path.join(d, "check.json")
    if not force:
        try:
            c = store.load_project(cp)
            if c.get("clip_hash") == v.get("clip_hash") and c.get("rows"):
                return c
        except (OSError, ValueError):
            pass
    x, sr = audio.read_wav(v["path"])
    c = clipcheck.check_clip(x, sr)
    out = {"schema": store.SCHEMA, "clip_hash": v["clip_hash"], "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "rows": clipcheck.rows(c, sr), "duration": c["duration"], "sr": sr,
           "good": c["ok"], "issues": [m for _, m in c["issues"]]}
    try:
        store.atomic_write_json(cp, out)
    except OSError:
        pass
    return out


def set_transcript(root, vid, text, confirmed):
    """The user confirms (or edits) the words spoken in the clip. Whisper's guess is only a suggestion until confirmed."""
    d = store.voice_dir(root, vid)
    v = store.load_project(os.path.join(d, "voice.json"))
    v["prompt_text"], v["prompt_text_confirmed"] = text.strip(), bool(confirmed) and bool(text.strip())
    x, sr = audio.read_wav(os.path.join(d, v["clip"]))
    v["profile"] = voicecheck.voice_stats(x, sr, chars=spoken_chars(text) or None)
    store.atomic_write_json(os.path.join(d, "voice.json"), v)
    return load_voice(root, vid)


def suggest_transcript(voice, whisper_check):
    """Whisper's guess of the clip's words (writes digits; the adapter converts them to spoken form). Not trusted until confirmed."""
    return whisper_check(voice["path"]).strip()


def signature(voice):
    """Changes when the audio would change: another clip or another transcript."""
    return hashlib.sha1(f"{voice['clip_hash']}|{voice.get('prompt_text', '')}".encode("utf-8")).hexdigest()[:12]


def make_tts(model, voice, allow_unconfirmed=False, **kw):
    """tts callable for the engine. Needs the CONFIRMED transcript: without it narration drifts between paragraphs (measured), so refuse
    instead of silently falling back; the UI offers 'use clip only' as an explicit choice (allow_unconfirmed=True)."""
    if voice.get("needs_transcript", True):
        if not allow_unconfirmed:
            raise ValueError("this voice has no confirmed transcript of its clip; confirm it first (narration would drift between paragraphs)")
        return adapters.make_voxcpm_tts(model, voice["path"], prompt_text=None, **kw)
    return adapters.make_voxcpm_tts(model, voice["path"], prompt_text=voice["prompt_text"], **kw)


# ---- which videos use which voice ("Used in N videos"): read from every project.json, cached by file + mtime (one stat per video per call)
_USED_CACHE = {}


def used_by(video_root):
    """{voice_id: [{"id": 'channel/folder', "title": ...}]} from the videos on THIS machine (a video that exists only on Drive is not counted until it is restored)."""
    out, base = {}, os.path.join(video_root, "channels")
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        cd = os.path.join(base, ch)
        for n in sorted(os.listdir(cd)) if os.path.isdir(cd) else []:
            pj = os.path.join(cd, n, "project.json")
            try:
                m = os.path.getmtime(pj)
            except OSError:
                continue
            hit = _USED_CACHE.get(pj)
            if not hit or hit[0] != m:
                try:
                    p = store.load_project(pj)
                    hit = (m, p.get("voice_id") if isinstance(p, dict) else None, (p.get("title") if isinstance(p, dict) else None) or n)
                except (OSError, ValueError):
                    hit = (m, None, n)
                _USED_CACHE[pj] = hit
            if hit[1]:
                out.setdefault(hit[1], []).append({"id": f"{ch}/{n}", "title": hit[2]})
    return out
