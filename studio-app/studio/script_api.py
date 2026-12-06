"""Script page backend (no Gradio): one state() and one act() for the custom page. State is server-side (Session + app-only script_ui.json), so a reload keeps it.
Heard-back marks, the pre-edit text for Undo, "stale" memory and waveform peaks live in script_ui.json next to the project (never pasted, never part of the spec)."""
import hashlib, json, os, re, time
import numpy as np
from . import audio, estimate, store, textprep, voices
from .session import split_paragraphs, whole_number

UI_FILE = "script_ui.json"


def _locked(fn):
    """Every function that reads script_ui.json, changes it and writes it back runs under store.UI_LK, the same lock the Voice step takes (a lost update was reproduced without it)."""
    import functools

    @functools.wraps(fn)
    def run(*a, **k):
        with store.UI_LK:
            return fn(*a, **k)
    return run
MAX_CHARS = 4000                                    # one paragraph
PEAKS = 96


# ---------------------------------------------------------------- app-only UI file
def _ui(S):
    try:
        with open(os.path.join(S.dir, UI_FILE), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    return {"selected": 0, "heard": {}, "stale": {}, "undo": {}, "peaks": {}, **d}


def _save_ui(S, d):
    store.atomic_write_json(os.path.join(S.dir, UI_FILE), d)
    S._enq(UI_FILE)


def _peaks(S, i, q, ui):
    """A small amplitude envelope of the paragraph's wav, computed once per audio file and stored (cheap: one read, no ML)."""
    rel = q.get("audio_file")
    if not rel:
        return None
    path = store.safe_join(S.dir, rel)
    try:
        m = os.path.getmtime(path)
    except OSError:
        return None
    hit = ui["peaks"].get(str(i))
    if hit and hit.get("f") == rel and hit.get("m") == m:
        return hit["p"]
    x, _ = audio.read_wav(path)
    if not len(x):
        return None
    edges = np.linspace(0, len(x), PEAKS + 1).astype(int)
    p = [float(np.abs(x[a:b]).max()) if b > a else 0.0 for a, b in zip(edges[:-1], edges[1:])]
    top = max(p) or 1.0
    p = [round(v / top, 3) for v in p]
    ui["peaks"][str(i)] = {"f": rel, "m": m, "p": p}
    return p


# ---------------------------------------------------------------- helpers
def _words(t):
    return len(textprep_clean(t).split())


def textprep_clean(t):
    import re
    return re.sub(r"\[\s*pause[^\]]*\]", " ", t or "")


RISKY = set("*_#<>|~^{}\\=@")


def clean_text(t):
    """Paste cleanup: smart quotes/dashes spacing, non-breaking and zero-width characters, tabs, runs of spaces. Paragraph breaks (blank lines) are kept."""
    t = (t or "").replace("\r\n", "\n").replace("\r", "\n")
    for a, b in (("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u00a0", " "), ("\u2009", " "), ("\u202f", " "), ("\t", " ")):
        t = t.replace(a, b)
    t = re.sub("[\u200b\u200c\u200d\ufeff]", "", t)
    return "\n".join(re.sub(" {2,}", " ", ln).rstrip() for ln in t.split("\n"))


def reading(text, pron=None, chunk=store.DEFAULT_MAX_CHUNK_CHARS):
    """(spoken form or None, hints[]): what the voice will actually say when it differs from the text, and gentle hints (never errors)."""
    spoken = " ".join(pt.tts_text for pt in textprep.prepare_paragraph(text, pron or {}))
    plain = re.sub(r"\s+", " ", textprep_clean(text)).strip()
    same = re.sub(r"[^\w]+", "", plain).lower() == re.sub(r"[^\w]+", "", spoken).lower()
    hints = []
    risky = sorted({c for c in text if c in RISKY})
    if risky:
        hints.append("The voice may stumble on " + " ".join(risky) + ". Consider writing it out in words.")
    if "  " in text:
        hints.append("There are double spaces; they are ignored by the voice but look untidy.")
    if len(text) > chunk:
        hints.append(f"Long paragraph ({len(text)} characters): it is read in {-(-len(text) // chunk)} chunks, so the pacing may change mid-way.")
    return (None if same else spoken), hints


def count(text):
    """Live numbers for the new-video form: paragraphs, words and a rough audio length from SPOKEN characters (numbers/years expanded) plus pauses."""
    paras = split_paragraphs(text)
    chars = pause = 0.0
    for p in paras:
        parts = textprep.prepare_paragraph(p, {})
        chars += sum(len(pt.tts_text) for pt in parts)
        pause += sum(pt.pause_after for pt in parts) + textprep.lead_pause(p)
    return {"paragraphs": len(paras), "words": sum(_words(p) for p in paras), "est_s": round(estimate.estimate_audio_seconds(chars, None, pause), 1)}


def _channels(root):
    """[{name, next}]: next = the lowest unused episode number for that channel (a starting value, the person can change it)."""
    base = os.path.join(root, "channels")
    out = []
    for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        d = os.path.join(base, n)
        if not os.path.isdir(d):
            continue
        used = set()
        for v in os.listdir(d):
            if v.startswith("EP") and v[2:4].isdigit():
                used.add(int(v[2:4]))
        k = 1
        while k in used:
            k += 1
        out.append({"name": n, "next": k})
    return out


def _voices(S):
    out = []
    for v in voices.list_voices(S.shared):
        out.append({"id": v["id"], "ready": not v["needs_transcript"], "consent": bool((v.get("consent_note") or "").strip()), "consent_note": (v.get("consent_note") or "")[:120],
                    "issues": [str(x) for x in (v.get("clip_issues") or [])][:3]})
    return out


def human_error(raw):
    """A sentence a person can act on for the raw engine error; the raw text stays available behind a details toggle."""
    r = (raw or "").lower()
    if "out of memory" in r or "cuda" in r and "memory" in r:
        return "The graphics card ran out of memory. Close other notebooks or lower the quality steps, then retry."
    if "timeout" in r or "timed out" in r:
        return "The voice model took too long and was stopped. Retry; if it repeats, shorten the paragraph."
    if any(k in r for k in ("no such file", "filenotfound", "clip", "voice")):
        return "The voice clip could not be read. Check the voice in the Voices tab, then retry."
    if any(k in r for k in ("connection", "network", "drive", "ssl")):
        return "The connection was interrupted. Check the internet or Drive link, then retry."
    return "The voice model stopped with an error. Retry; if it repeats, open the details and send them to whoever maintains the app."


def _status(S, i, q, snap_p, ui, error):
    a = snap_p["audio"]
    if a == "failed":
        return "failed"
    if a == "running":
        return "generating"
    if q.get("audio_file") and a == "done":
        h = ui["heard"].get(str(i))
        return "heard" if h == "ok" else ("redo" if h == "redo" else "to hear")
    if str(i) in ui["stale"]:
        return "stale"
    return "queued" if a == "queued" and S.engine.state in ("running", "pausing") else "no audio"


def _audio_url(S, q, root):
    rel = q.get("audio_file")
    return {"path": os.path.join(S.dir, rel), "v": int(os.path.getmtime(os.path.join(S.dir, rel)))} if rel and os.path.exists(os.path.join(S.dir, rel)) else None


# ---------------------------------------------------------------- state
@_locked
def state(S, root):
    base = {"open": bool(S.dir), "channels": _channels(root), "voices": _voices(S)}
    if not S.dir:
        return {**base, "sig": hashlib.sha1(json.dumps(base, sort_keys=True).encode()).hexdigest()[:12]}
    eng = S.engine
    snap = eng.snapshot()
    ui = _ui(S)
    ui0 = json.dumps([ui["peaks"], ui.get("errors", {})], sort_keys=True)
    ui.setdefault("errors", {})
    paras = []
    with eng.lock:
        qs = [dict(q) for q in eng.p["paragraphs"]]
        exp = [eng._expected_audio(q) for q in eng.p["paragraphs"]]
    for i, (q, sp) in enumerate(zip(qs, snap["paragraphs"])):
        st = _status(S, i, q, sp, ui, snap["error"])
        if st == "failed":
            if str(i) not in ui["errors"]:                                  # the engine error is global: attach it to the paragraph that failed
                raw = snap["error"] or "unknown error"
                ui["errors"][str(i)] = {"raw": raw, "msg": human_error(raw)}
        else:
            ui["errors"].pop(str(i), None)
        pk = _peaks(S, i, q, ui) if st not in ("failed", "generating") else None
        au = _audio_url(S, q, root)
        spoken, hints = reading(q["text"], eng._pron(), S.project["settings"].get("max_chunk_chars", store.DEFAULT_MAX_CHUNK_CHARS))
        paras.append({"i": i, "text": q["text"], "status": st, "words": _words(q["text"]), "chars": len(textprep_clean(q["text"])), "est_s": round(exp[i], 1),
                      "duration": round(q["duration"], 1) if q.get("duration") else None, "audio": au, "peaks": pk, "heard": ui["heard"].get(str(i)),
                      "stale": ui["stale"].get(str(i)), "error": ui["errors"].get(str(i)) if st == "failed" else None, "can_undo": str(i) in ui["undo"], "gen": round(sp["gen"], 3), "spoken": spoken, "hints": hints})
    if json.dumps([ui["peaks"], ui["errors"]], sort_keys=True) != ui0:
        _save_ui(S, ui)
    sel = min(max(int(ui.get("selected") or 0), 0), len(paras) - 1)
    audio_n = sum(1 for p in paras if p["audio"])
    done_s = sum(p["duration"] or 0 for p in paras if p["audio"])
    remaining = [p for p in paras if not p["audio"]]
    cur = snap["current"]
    out = {**base, "video": {"title": S.project["title"], "channel": S.project["channel"], "number": S.project["number"], "voice": S.project.get("voice_id")},
           "paragraphs": paras, "selected": sel, "filter": ui.get("filter") or "all",
           "engine": {"state": snap["state"], "overall": round(snap["overall"], 3), "eta_s": round(snap["eta_s"] or 0), "current": cur["pi"] if cur else None,
                      "log": [x["msg"] for x in snap["log"][-3:]]},
           "counts": {"n": len(paras), "audio": audio_n, "heard": sum(1 for p in paras if p["heard"] == "ok")},
           "estimates": {"script_s": round(sum(p["duration"] or p["est_s"] for p in paras), 1), "done_s": round(done_s, 1), "remaining_n": len(remaining),
                         "remaining_audio_s": round(sum(p["est_s"] for p in remaining), 1),
                         "gen_eta_s": round(snap["eta_s"]) if eng.calib.speed_factor else None}}
    out["sig"] = hashlib.sha1(json.dumps(out, sort_keys=True, default=str).encode()).hexdigest()[:12]
    return out


# ---------------------------------------------------------------- actions
class Bad(Exception):
    """A message for the person, shown inline or as a toast (never a traceback)."""


def _check_i(S, i):
    n = len(S.project["paragraphs"])
    if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < n:
        raise Bad(f"paragraph {i} does not exist")
    return i


def create(S, root, a):
    errs = {}
    ch = (a.get("channel") or "").strip()
    title = (a.get("title") or "").strip()
    paras = split_paragraphs(clean_text(a.get("text")) if a.get("clean") else (a.get("text") or ""))
    if not ch:
        errs["channel"] = "Choose a channel or type a new one."
    elif any(c in ch for c in "/\\") or ch.startswith("."):
        errs["channel"] = "Use letters, numbers and spaces only."
    try:
        n = whole_number(a.get("number"), "Number")
    except ValueError as e:
        n = None; errs["number"] = str(e)
    if not title:
        errs["title"] = "Give the video a title."
    if not paras:
        errs["text"] = "Paste the script: a blank line starts a new paragraph."
    elif len(paras) > 2000:
        errs["text"] = "At most 2000 paragraphs."
    elif max(len(p) for p in paras) > MAX_CHARS:
        errs["text"] = f"A paragraph is longer than {MAX_CHARS} characters; split it with a blank line."
    vid = a.get("voice") or None
    voice = None
    if vid:
        try:
            voice = voices.load_voice(S.shared, vid)
        except Exception:
            errs["voice"] = "That voice was not found."
    if errs:
        return {"ok": False, "errors": errs}
    try:
        S.new_video(ch, n, title, paras, vid, voice_sig=voices.signature(voice) if voice else None)
    except ValueError as e:
        return {"ok": False, "errors": {"title": str(e)}}
    return {"ok": True, "toast": {"kind": "ok", "text": f"Created EP{n:02d} with {len(paras)} paragraphs."}}


@_locked
def edit(S, a):
    i = _check_i(S, a.get("i"))
    text = (a.get("text") or "").replace("\r\n", "\n").strip()
    if not text:
        raise Bad("A paragraph cannot be empty.")
    if len(text) > MAX_CHARS:
        raise Bad(f"A paragraph can have at most {MAX_CHARS} characters.")
    old = S.project["paragraphs"][i]["text"]
    if text == old:
        return {"ok": True}
    had = bool(S.project["paragraphs"][i].get("audio_file"))
    old_dur = S.project["paragraphs"][i].get("duration")
    S.engine.update_text(i, text)
    S.write_script_txt()
    ui = _ui(S)
    ui["undo"][str(i)] = old
    ui["heard"].pop(str(i), None)
    if had and not S.project["paragraphs"][i].get("audio_file"):
        ui["stale"][str(i)] = {"dur": round(old_dur, 1) if old_dur else None, "at": time.strftime("%H:%M")}
    _save_ui(S, ui)
    return {"ok": True}


@_locked
def undo(S, a):
    i = _check_i(S, a.get("i"))
    ui = _ui(S)
    old = ui["undo"].get(str(i))
    if old is None:
        raise Bad("Nothing to undo for this paragraph.")
    cur = S.project["paragraphs"][i]["text"]
    had = bool(S.project["paragraphs"][i].get("audio_file"))
    S.engine.update_text(i, old)
    S.write_script_txt()
    ui = _ui(S)
    ui["undo"].pop(str(i), None)
    ui["heard"].pop(str(i), None)
    if had and not S.project["paragraphs"][i].get("audio_file"):
        ui["stale"][str(i)] = {"dur": None, "at": time.strftime("%H:%M")}
    _save_ui(S, ui)
    return {"ok": True, "text": old, "was": cur}


@_locked
def heard(S, a):
    i = _check_i(S, a.get("i"))
    mark = a.get("mark")
    if mark not in ("ok", "redo", None):
        raise Bad("unknown mark")
    if not S.project["paragraphs"][i].get("audio_file"):
        raise Bad("There is no audio to mark yet.")
    ui = _ui(S)
    if mark is None:
        ui["heard"].pop(str(i), None)
    else:
        ui["heard"][str(i)] = mark
    _save_ui(S, ui)
    return {"ok": True}


@_locked
def select(S, a):
    i = _check_i(S, a.get("i"))
    ui = _ui(S)
    ui["selected"] = i
    _save_ui(S, ui)
    return {"ok": True}


FILTERS = ("all", "no audio", "stale", "failed", "to hear", "heard")


@_locked
def set_filter(S, a):
    f = a.get("filter")
    if f not in FILTERS:
        raise Bad("unknown filter")
    ui = _ui(S); ui["filter"] = f; _save_ui(S, ui)
    return {"ok": True}


def _clear_after_redo(S, i):
    ui = _ui(S)
    ui["heard"].pop(str(i), None)
    ui["stale"].pop(str(i), None)
    _save_ui(S, ui)


@_locked
def make(S, a):
    """Make audio for ONE paragraph: its audio switch is on, every other paragraph that has no audio yet is switched off until 'Generate all'."""
    i = _check_i(S, a.get("i"))
    eng = S.engine
    if eng.state in ("running", "pausing"):
        raise Bad("Audio is being made right now. Wait for it to finish or press Pause.")
    ui = _ui(S); ui.setdefault("errors", {}).pop(str(i), None); _save_ui(S, ui)
    for k, q in enumerate(S.project["paragraphs"]):
        if k != i and not q.get("audio_file"):
            eng.set_flag(k, "audio", False)
    eng.set_flag(i, "audio", True)
    if S.project["paragraphs"][i].get("audio_file") or a.get("redo"):
        eng.redo(i, "audio")
    _clear_after_redo(S, i)
    eng.start()
    return {"ok": True}


@_locked
def make_all(S, a):
    eng = S.engine
    if eng.state in ("running", "pausing"):
        raise Bad("Audio is already being made.")
    eng.set_flag(None, "audio", True)
    for i, q in enumerate(S.project["paragraphs"]):
        if not q.get("audio_file"):
            _clear_after_redo(S, i)
    eng.start()
    return {"ok": True}


def script_json(S, a):
    return {"ok": True, "text": S.get_json("script")}


@_locked
def paste(S, a):
    """Apply pasted JSON for the script section. Same rules as before (the paragraph COUNT is fixed); changed paragraphs lose their audio, so remember they were stale."""
    before = [(q.get("audio_file"), q.get("duration"), q["text"]) for q in S.project["paragraphs"]]
    lines = S.apply_paste(a.get("text") or "", default_section="script", strict_section=True)
    ui = _ui(S)
    for i, (had, dur, old) in enumerate(before):
        q = S.project["paragraphs"][i]
        if q["text"] != old:
            ui["undo"][str(i)] = old
            ui["heard"].pop(str(i), None)
            if had and not q.get("audio_file"):
                ui["stale"][str(i)] = {"dur": round(dur, 1) if dur else None, "at": time.strftime("%H:%M")}
    _save_ui(S, ui)
    return {"ok": True, "toast": {"kind": "ok", "text": "; ".join(lines) or "Applied."}}


def ai_docs(S, a):
    return {"ok": True, "text": S.docs("script")}


def pause(S, a):
    S.engine.request_pause()
    return {"ok": True}


def stop(S, a):
    S.engine.request_stop("after")
    return {"ok": True}


# ---------------------------------------------------------------- dispatcher
def act(S, root, a):
    op = (a or {}).get("op")
    try:
        if op == "state" or op == "poll":
            return {"ok": True, "state": state(S, root)}
        if op == "count":
            return {"ok": True, **count(a.get("text") or "")}
        if op == "create":
            r = create(S, root, a)
            if r["ok"]:
                r["state"] = state(S, root)
            return r
        if not S.dir:
            raise Bad("Open or create a video first.")
        fn = {"edit": lambda: edit(S, a), "undo": lambda: undo(S, a), "heard": lambda: heard(S, a), "select": lambda: select(S, a), "filter": lambda: set_filter(S, a), "make": lambda: make(S, a),
              "make_all": lambda: make_all(S, a), "paste": lambda: paste(S, a), "script_json": lambda: script_json(S, a), "ai": lambda: ai_docs(S, a), "pause": lambda: pause(S, a), "stop": lambda: stop(S, a)}.get(op)
        if fn is None:
            raise Bad(f"unknown action {op!r}")
        r = fn()
        r["state"] = state(S, root)
        return r
    except Bad as e:
        return {"ok": False, "error": str(e)}
    except ValueError as e:                                      # engine and session messages are written for people
        return {"ok": False, "error": str(e)}
    except Exception as e:                                       # shown in the page, never a blank screen
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
