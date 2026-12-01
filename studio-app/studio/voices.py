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
         "prompt_text_confirmed": False, "consent_note": consent_note.strip(), "notes": notes, "clip_issues": issues,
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
    base = os.path.join(root, "voices")
    out = []
    for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        if os.path.exists(os.path.join(base, n, "voice.json")):
            out.append(load_voice(root, n))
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
