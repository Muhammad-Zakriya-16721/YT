"""Voices page backend (v3-06, no Gradio): one act() for the global Voices page (static/voices_page.js).
A voice = <shared>/voices/<id>/{ref.wav, voice.json} (ONE clip + its exact words; voices.py). Everything the page writes goes through voices.py (atomic files, on Drive when shared is the Drive folder).
Rules: every action answers at once; the engine (test sentence, compare) runs in its own thread and is polled; rename = display name only; delete = MOVE to voices/_trash (never a real delete) with undo;
the same name never overwrites silently (voice_api.save_new_voice asks first); no fake data: every number comes from the clip or from the videos on this machine."""
import hashlib
import json
import os
import threading
import time

import numpy as np

from . import audio, store, voices
from .script_api import Bad

TEST_SENTENCE = "The water came down out of the hills in a thin line, and the city learned to wait for it."
MAX_SENTENCE = 400
_LK = threading.RLock()
JOBS = {}
_JOB_N = [0]


# ---------------------------------------------------------------- engine
def engine_info(S):
    """Can this session make speech right now? (The test sentence and the A/B compare need the voice model: GPU on Colab.) Never a fake: unavailable says why."""
    if getattr(S, "voice_test_tts", None) is not None:
        return {"ok": True, "why": "", "loaded": True}
    m = getattr(S, "models", None)
    if m is None:
        return {"ok": False, "why": "The voice engine is not available in this session. It runs on the GPU in Colab."}
    try:
        return {"ok": True, "why": "", "loaded": bool(m.loaded("voice")), "loading": m.loading == "voice"}
    except Exception:
        return {"ok": True, "why": "", "loaded": False}


def _tts(S, v):
    if getattr(S, "voice_test_tts", None) is not None:
        return S.voice_test_tts
    return S.models.tts_for(v)


def _checker(S):
    if getattr(S, "voice_test_checker", None) is not None:
        return S.voice_test_checker
    m = getattr(S, "models", None)
    return m.checker_proxy() if m is not None else None


# ---------------------------------------------------------------- rows
def _issues(ci):
    return [str(x[1]) for x in (ci.get("issues") or []) if isinstance(x, (list, tuple)) and len(x) > 1] if isinstance(ci, dict) else [str(x) for x in (ci or [])]


def _cached_check(S, v):
    try:
        c = store.load_project(os.path.join(store.voice_dir(S.shared, v["id"]), "check.json"))
        return c if c.get("clip_hash") == v.get("clip_hash") else None
    except (OSError, ValueError):
        return None


def _row(S, v, used, default):
    prof = v.get("profile") or {}
    c = _cached_check(S, v)
    dur = (c or {}).get("duration") or prof.get("dur")
    iss = (c or {}).get("issues") if c else _issues(v.get("clip_issues"))
    return {"id": v["id"], "name": v.get("name") or v["id"], "default": v["id"] == default, "words": not v["needs_transcript"], "sample_s": dur, "samples": 1,
            "used_in": len(used.get(v["id"], [])), "rights": bool((v.get("consent_note") or "").strip()), "issues": (iss or [])[:3], "checked": bool(c), "created": v.get("created")}


def _file(path):
    try:
        return {"path": path, "v": int(os.path.getmtime(path))} if os.path.isfile(path) else None
    except OSError:
        return None


def state(S):
    used = voices.used_by(S.root)
    default = voices.default_voice(S.shared)
    vs = voices.list_voices(S.shared)
    rows = sorted((_row(S, v, used, default) for v in vs), key=lambda r: (not r["default"], r["name"].lower()))          # the default first, then by name
    out = {"voices": rows, "default": default, "trash": voices.list_trash(S.shared), "broken": voices.broken_voices(S.shared), "engine": engine_info(S), "sentence": TEST_SENTENCE,
           "open_video": bool(S.dir), "samples_url": {v["id"]: _file(v["path"]) for v in vs}}
    out["sig"] = hashlib.sha1(json.dumps({k: out[k] for k in ("voices", "default", "trash", "broken")}, sort_keys=True, default=str).encode()).hexdigest()[:12]
    return out


def detail(S, vid):
    try:
        v = voices.load_voice(S.shared, vid)
    except (OSError, ValueError, KeyError):
        raise Bad("That voice was not found.")
    used = voices.used_by(S.root).get(vid, [])
    prof = v.get("profile") or {}
    c = _cached_check(S, v)
    return {"id": vid, "name": v.get("name") or vid, "words": v.get("prompt_text") or "", "confirmed": not v["needs_transcript"], "consent_note": v.get("consent_note") or "",
            "consent_at": v.get("consent_at") or (v.get("created") or "")[:10], "notes": v.get("notes") or "", "used_in": len(used), "videos": used[:50], "check": c,
            "samples": [{"file": v.get("clip") or "ref.wav", "duration": (c or {}).get("duration") or prof.get("dur"), "url": _file(v["path"])}], "created": v.get("created")}


# ---------------------------------------------------------------- simple writes
def _need(S, a, key="id"):
    vid = a.get(key)
    if not isinstance(vid, str) or not vid or not os.path.exists(os.path.join(store.voice_dir(S.shared, vid), "voice.json")):
        raise Bad("That voice was not found.")
    return vid



def _wrap(fn):
    try:
        return fn()
    except ValueError as e:
        raise Bad(str(e))
    except OSError as e:
        raise Bad(_disk(e))


def _disk(e):
    r = str(e).lower()
    if any(k in r for k in ("no space", "read-only", "errno 28", "errno 30", "permission")):
        return "Not saved: the disk is full or not writable. Nothing was changed."
    return f"Not saved: {e}"


def set_default(S, a):
    vid = _need(S, a)
    voices.set_default_voice(S.shared, vid)
    return {}


def rename(S, a):
    vid = _need(S, a)
    v = voices.rename_voice(S.shared, vid, a.get("name"))
    return {"name": v["name"]}


def set_notes(S, a):
    voices.set_notes(S.shared, _need(S, a), a.get("notes") if isinstance(a.get("notes"), str) else "")
    return {}


def duplicate(S, a):
    v = voices.duplicate_voice(S.shared, _need(S, a))
    return {"id": v["id"], "toast": {"kind": "ok", "text": f"Copied as {v['name']}."}}


def delete(S, a):
    vid = _need(S, a)
    default = voices.default_voice(S.shared)
    others = [v["id"] for v in voices.list_voices(S.shared) if v["id"] != vid]
    if vid == default and others:
        nd = a.get("new_default")
        if nd is None:
            return {"ok": False, "code": "need_default", "choices": [{"id": x["id"], "name": x["name"]} for x in voices.list_voices(S.shared) if x["id"] != vid], "error": "This is the voice for new videos. Pick the voice that takes over."}
        if nd not in others:
            raise Bad("That voice cannot be the default.")
    used = voices.used_by(S.root).get(vid, [])
    folder = voices.trash_voice(S.shared, vid)
    if vid == default:
        voices.set_default_voice(S.shared, a.get("new_default") if others else None)
    return {"folder": folder, "used_in": len(used), "was_default": vid == default}


def undo(S, a):
    folder = a.get("folder")
    if not isinstance(folder, str) or not folder:
        raise Bad("Nothing to restore.")
    try:
        v = voices.restore_voice(S.shared, folder)
    except (OSError, KeyError):
        raise Bad("That deleted voice is no longer in voices/_trash.")
    if not voices.default_voice(S.shared) and len(voices.list_voices(S.shared)) == 1:
        voices.set_default_voice(S.shared, v["id"])
    return {"id": v["id"], "toast": {"kind": "ok", "text": f"{v['name']} is back."}}


def check(S, a):
    vid = _need(S, a)
    try:
        c = voices.voice_check(S.shared, vid, force=bool(a.get("force")))
    except Exception:
        raise Bad("The saved sample could not be read as a WAV clip. Record or import it again.")
    return {"check": c}


def confirm_words(S, a):
    vid = _need(S, a)
    text = a.get("text") if isinstance(a.get("text"), str) else ""
    if not text.strip():
        raise Bad("Type the exact words spoken in the clip first.")
    if len(text) > 4000:
        raise Bad("That is longer than 4000 characters. The words of one short clip are enough.")
    from . import clipcheck
    sv = voices.load_voice(S.shared, vid)
    try:
        x, sr = audio.read_wav(sv["path"])
        wc = clipcheck.words_check(text, len(x) / sr, a.get("guess"))
    except Exception:
        wc = None
    if wc and wc["level"] == "stop":
        raise Bad(wc["msg"])
    v = voices.set_transcript(S.shared, vid, text, True)
    return {"confirmed": not v["needs_transcript"]}


def suggest_words(S, a):
    vid = _need(S, a)
    chk = _checker(S)
    if chk is None:
        raise Bad("The speech checker (Whisper) is not available in this session. Type the words yourself.")
    v = voices.load_voice(S.shared, vid)
    try:
        t = voices.suggest_transcript(v, chk)
    except Exception as e:
        raise Bad(f"The speech checker could not read this sample: {e}")
    return {"guess": t}


# ---------------------------------------------------------------- engine jobs (test sentence, A/B compare)
def _settings(S):
    d = store.load_default(S.shared, "voice") or {}
    return int(d.get("steps", 10)), float(d.get("cfg", 2.0))


def _level(x):
    x = np.asarray(x, dtype=np.float32)
    rms, pk = float(np.sqrt(np.mean(x ** 2) + 1e-12)), float(np.max(np.abs(x)) + 1e-9)
    return (x * min(0.1 / rms, 0.95 / pk)).astype(np.float32)


def _cleanup(d, keep=24):
    try:
        fs = sorted((os.path.join(d, f) for f in os.listdir(d) if f.endswith(".wav")), key=os.path.getmtime)
        for f in fs[:-keep]:
            os.unlink(f)
    except OSError:
        pass


def _run(S, job, vids, text):
    steps, cfg = _settings(S)
    d = os.path.join(S.root, "voice_tests")
    try:
        os.makedirs(d, exist_ok=True)
        for k, vid in enumerate(vids):
            job["stage"] = f"Making {voices.load_voice(S.shared, vid).get('name') or vid}" + (f" ({k + 1} of {len(vids)})" if len(vids) > 1 else "")
            v = voices.load_voice(S.shared, vid)
            x, sr = _tts(S, v)(text, steps, cfg, int(time.time()) % 100000, lambda *_: None, lambda: job.get("stop", False))
            if job.get("stop"):
                job.update(status="stopped")
                return
            x = _level(x)
            path = os.path.join(d, f"{job['id']}_{k}.wav")
            audio.write_wav(path, x, sr)
            job["files"].append({"voice": vid, "name": v.get("name") or vid, "url": _file(path), "dur": round(len(x) / sr, 1)})
        _cleanup(d)
        job.update(status="done")
    except Exception as e:
        job.update(status="error", error=_engine_err(e))


def _engine_err(e):
    r = str(e).lower()
    if "no space" in r or "errno 28" in r:
        return "The test clip could not be saved: the disk is full."
    if "out of memory" in r:
        return "The voice engine ran out of GPU memory. Close other work and try again."
    return f"The voice engine could not make this sentence: {e}"


def _start(S, vids, text, kind):
    eng = engine_info(S)
    if not eng["ok"]:
        raise Bad(eng["why"])
    text = (text or "").strip()
    if not text:
        raise Bad("Type a sentence first.")
    if len(text) > MAX_SENTENCE:
        raise Bad(f"Use at most {MAX_SENTENCE} characters for a test sentence.")
    for vid in vids:
        if voices.load_voice(S.shared, vid)["needs_transcript"]:
            raise Bad("Confirm the words of this voice first. Without them the engine cannot copy the style.")
    with _LK:
        if any(j["status"] == "running" for j in JOBS.values()):
            raise Bad("A test is already being made. Wait for it, or stop it.")
        _JOB_N[0] += 1
        job = {"id": f"t{int(time.time())}{_JOB_N[0]}", "kind": kind, "status": "running", "stage": "Starting", "files": [], "error": "", "text": text}
        JOBS[job["id"]] = job
        for k in list(JOBS)[:-8]:
            JOBS.pop(k, None)
    threading.Thread(target=_run, args=(S, job, vids, text), daemon=True).start()
    return {"job": job["id"]}


def test(S, a):
    return _start(S, [_need(S, a)], a.get("text"), "test")


def compare(S, a):
    x, y = _need(S, a, "a"), _need(S, a, "b")
    if x == y:
        raise Bad("Pick two different voices to compare.")
    return _start(S, [x, y], a.get("text"), "compare")


def job_state(S, a):
    j = JOBS.get(a.get("job"))
    if not j:
        raise Bad("That test is gone. Make it again.")
    if a.get("stop") and j["status"] == "running":
        j["stop"] = True
    return {"j": {k: j[k] for k in ("id", "kind", "status", "stage", "files", "error", "text")}}


# ---------------------------------------------------------------- dispatcher
OPS = {"default": set_default, "rename": rename, "notes": set_notes, "duplicate": duplicate, "delete": delete, "undo": undo, "check": check, "confirm_words": confirm_words,
       "suggest_words": suggest_words, "test": test, "compare": compare, "job": job_state}


def act(S, root, a):
    op = (a or {}).get("op")
    try:
        if op == "state":
            r = {"ok": True, "state": state(S)}
            if a.get("sig") and a["sig"] == r["state"]["sig"] and not a.get("full"):
                r["state"] = {"same": True, "sig": r["state"]["sig"], "engine": r["state"]["engine"]}
            return r
        if op == "detail":
            return {"ok": True, "detail": detail(S, _need(S, a))}
        fn = OPS.get(op)
        if fn is None:
            raise Bad(f"unknown action {op!r}")
        r = _wrap(lambda: fn(S, a))
        r.setdefault("ok", True)
        if r["ok"] is not False and op not in ("job", "test", "compare"):
            r["state"] = state(S)
        return r
    except Bad as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
