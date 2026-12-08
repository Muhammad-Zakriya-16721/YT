"""Voice step backend (v3-05, no Gradio): one state() and one act() for the Voice page (static/voice_page.js).
State lives on the server (Session + the app-only `script_ui.json` that holds heard marks, stale marks and undo text, shared with the Script step and steps.py) so a reload keeps it.
Rules: every action answers at once (the engine runs in its own thread; the model loads inside that thread, never in a request); the poll is cheap (a `sig` the page already has returns no body);
heard marks and stale marks are written under ONE lock with atomic files; takes are copies (takes.py) so the old clip keeps playing while a new one is made."""
import hashlib
import json
import os
import re
import threading
import time

from . import audio, estimate, script_api as SA, steps, store, takes, textprep, voices

Bad = SA.Bad


def human_error(raw):
    """A sentence for the failure. A full or read-only disk is not the model's fault (the generic text blamed the model); everything else keeps the shared wording."""
    r = (raw or "").lower()
    if any(k in r for k in ("no space left", "disk full", "read-only file system", "errno 28", "errno 30", "permission denied")):
        return "The clip could not be saved: the disk is full or not writable. Free some space, then retry. Nothing else was changed."
    return SA.human_error(raw)
UI_LK = store.UI_LK                                         # one writer at a time for script_ui.json (a poll writing errors must not undo a heard mark); shared with the Script page API
PEAKS_FILE = "audio/peaks.json"
PEAKS = 96
FILTERS = ("all", "no audio", "stale", "to hear")


# ---------------------------------------------------------------- app-only UI file (read-modify-write under UI_LK)
def _txn(S, fn):
    with UI_LK:
        ui = SA._ui(S)
        r = fn(ui)
        SA._save_ui(S, ui)
        return r


def _peaks_for(S, i, q, rel=None, key=None):
    """Amplitude envelope of the paragraph's clip (or of the take `rel`), cached by file + mtime (one read, no ML). None when there is no readable clip."""
    rel = rel or q.get("audio_file")
    key = key or str(i)
    if not rel:
        return None
    try:
        path = store.safe_join(S.dir, rel)
        m = os.path.getmtime(path)
    except (OSError, ValueError):
        return None
    pf = os.path.join(S.dir, PEAKS_FILE)
    try:
        with open(pf, encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    hit = cache.get(key)
    if hit and hit.get("f") == rel and hit.get("m") == m:
        return hit["p"]
    try:
        x, _ = audio.read_wav(path)
    except Exception:
        return None
    if not len(x):
        return None
    import numpy as np
    edges = np.linspace(0, len(x), PEAKS + 1).astype(int)
    p = [float(np.abs(x[a:b]).max()) if b > a else 0.0 for a, b in zip(edges[:-1], edges[1:])]
    top = max(p) or 1.0
    p = [round(v / top, 3) for v in p]
    cache[key] = {"f": rel, "m": m, "p": p}
    try:
        store.atomic_write_json(pf, cache)
        S._enq(PEAKS_FILE)
    except OSError:
        pass
    return p


# ---------------------------------------------------------------- statuses and counts (the ONE rule lives in steps.voice_counts)
def _file_url(S, rel):
    """Relative path of a file inside the open video + a version (mtime) for cache busting; the page builds the URL (served by the app's audio route)."""
    try:
        path = store.safe_join(S.dir, rel)
        return {"path": path, "rel": rel, "v": int(os.path.getmtime(path))} if os.path.isfile(path) else None
    except (OSError, ValueError):
        return None


def _clip(S, q):
    """(ok, real duration, sample rate) of the paragraph's clip from its WAV header; (False, 0, 0) when there is no readable file."""
    rel = q.get("audio_file")
    if not rel:
        return (False, 0.0, 0)
    try:
        return audio.wav_info(store.safe_join(S.dir, rel))
    except ValueError:
        return (False, 0.0, 0)


def _status(S, i, q, sp, ui, bad=False):
    a = sp["audio"]
    if a == "failed":
        return "failed"
    if a == "running":
        return "generating"
    if q.get("audio_file") and a == "done":
        h = ui["heard"].get(str(i))
        if bad:
            return "damaged"
        if str(i) in ui["stale"]:
            return "stale"
        return "heard" if h == "ok" else ("redo" if h == "redo" else "to hear")
    if a in ("queued", "off") and q["flags"].get("audio") and S.engine.state in ("running", "pausing"):
        return "queued"
    return "stale" if str(i) in ui["stale"] else "no audio"


def _voice_list(S):
    out = []
    for v in voices.list_voices(S.shared):
        prof = v.get("profile") or {}
        ci = v.get("clip_issues")
        issues = [str(x[1]) for x in (ci.get("issues") or []) if isinstance(x, (list, tuple)) and len(x) > 1] if isinstance(ci, dict) else [str(x) for x in (ci or [])]
        out.append({"id": v["id"], "name": v.get("name") or v["id"], "ready": not v["needs_transcript"], "consent": bool((v.get("consent_note") or "").strip()),
                    "consent_note": (v.get("consent_note") or "")[:120], "sample_s": prof.get("dur"), "issues": issues[:3]})
    return out


def _warm(S):
    m = getattr(S, "models", None)
    if m is None:
        return {"known": False}
    try:
        ld = m.loading == "voice"
        return {"known": True, "loaded": m.loaded("voice"), "loading": ld, "load_s": m.load_s.get("voice"), "since_s": round(time.time() - m.loading_t0, 1) if (ld and getattr(m, "loading_t0", None)) else None}
    except Exception:
        return {"known": False}


def _queue(S, snap, qs):
    eng = S.engine
    now = time.time()
    rows = []
    for j in reversed(eng.jobs_log[-6:]):
        rows.append({"id": j["id"], "pi": j["pi"], "state": j["state"], "elapsed": round((j["t1"] or now) - j["t0"], 1)})
    waiting = [i for i, (q, sp) in enumerate(zip(qs, snap["paragraphs"])) if sp["audio"] in ("queued", "off") and q["flags"].get("audio") and snap["state"] in ("running", "pausing") and (snap["current"] or {}).get("pi") != i]
    return {"rows": rows, "waiting": waiting}


# ---------------------------------------------------------------- the engine hook: a finished clip becomes a take and stops being stale
def ensure_hook(S):
    """Installed once per engine (a video that is opened again has a new engine). Runs in the engine thread right after a clip's wav is written."""
    eng = S.engine
    if eng is None or getattr(eng, "on_audio_done", None) is not None:
        return

    def done(pi):
        q = eng.p["paragraphs"][pi]
        with eng.lock:
            fp = eng.fingerprint(pi)
        takes.sync(S.dir, pi, q, fp, q.get("seed"), S._enq)

        def f(ui):
            ui["stale"].pop(str(pi), None)
            ui["heard"].pop(str(pi), None)
        _txn(S, f)
    eng.on_audio_done = done


# ---------------------------------------------------------------- state
def state(S, root, a=None):
    a = a or {}
    if S.dir:
        ensure_hook(S)
    base = {"open": bool(S.dir), "voices": _voice_list(S), "warm": _warm(S)}
    if not S.dir:
        base["sig"] = hashlib.sha1(json.dumps(base, sort_keys=True).encode()).hexdigest()[:12]
        return base
    eng = S.engine
    snap = eng.snapshot()
    with eng.lock:
        qs = [dict(q, flags=dict(q["flags"])) for q in eng.p["paragraphs"]]
        exp = [eng._expected_audio(q) for q in eng.p["paragraphs"]]
    with UI_LK:
        ui = SA._ui(S)
        changed = False
        errs = ui.setdefault("errors", {})
        tdata = takes.load_all(S.dir)
        for i, (q, sp) in enumerate(zip(qs, snap["paragraphs"])):              # settings or pronunciations changed: the engine threw the clip away (its fingerprint no longer matches) but left no stale mark; the old take proves it existed
            if not q.get("audio_file") and sp["audio"] not in ("running", "failed") and str(i) not in ui["stale"] and tdata.get(takes._key(i)):
                ts = takes.listing(S.dir, i)
                if ts:
                    with eng.lock:
                        fp_now = eng.fingerprint(i)
                    if ts[-1].get("fp") != fp_now:
                        ui["stale"][str(i)] = {"dur": ts[-1].get("duration"), "at": time.strftime("%H:%M"), "why": "settings"}
                        changed = True
        paras = []
        bad_set = set()
        for i, (q, sp) in enumerate(zip(qs, snap["paragraphs"])):
            done_ = bool(q.get("audio_file") and sp["audio"] == "done")
            cok, cdur, csr = _clip(S, q) if done_ else (False, 0.0, 0)
            bad = done_ and not cok                                                  # a zero-byte / garbage wav is a 'damaged' clip, never 'ready'
            if bad:
                bad_set.add(i)
            st = _status(S, i, q, sp, ui, bad)
            note = ""
            if done_ and cok:
                if q.get("duration") and abs(q["duration"] - cdur) > 0.3:
                    note = f"The file is {cdur:.1f} s long; the project said {q['duration']:.1f} s. The file wins."
                if csr and csr < 16000:
                    note = (note + " " if note else "") + f"Sample rate {csr / 1000:g} kHz is low for a voice clip."
            if st == "failed":
                if str(i) not in errs:                                           # the engine error is global: attach it to the paragraph that failed
                    raw = snap["error"] or "unknown error"
                    errs[str(i)] = {"raw": raw, "msg": human_error(raw)}
                    changed = True
            elif errs.pop(str(i), None) is not None:
                changed = True
            paras.append({"i": i, "text": q["text"], "status": st, "words": SA._words(q["text"]), "chars": len(SA.textprep_clean(q["text"])), "est_s": round(exp[i], 1),
                          "duration": round(cdur, 1) if (done_ and cok) else None, "note": note, "heard": ui["heard"].get(str(i)), "stale": ui["stale"].get(str(i)),
                          "error": errs.get(str(i)) if st == "failed" else None, "can_undo": str(i) in ui["undo"], "gen": round(sp["gen"], 3), "seed": q.get("seed"), "has_audio": done_ and cok,
                          "chars_over": len(q["text"]) > SA.MAX_CHARS})
        if changed:
            SA._save_ui(S, ui)
        sel = min(max(int(ui.get("selected") or 0), 0), len(paras) - 1)
        filt = ui.get("filter") if ui.get("filter") in FILTERS else "all"
    counts = steps.voice_counts(snap["paragraphs"], qs, ui["stale"], ui["heard"], bad_set)
    remaining = [p for p in paras if not p["has_audio"]]
    out = {**base, "video": {"title": S.project["title"], "channel": S.project["channel"], "number": S.project["number"], "voice": S.project.get("voice_id"), "path": os.path.basename(S.dir)},
           "paragraphs": paras, "selected": sel, "filter": filt,
           "engine": {"state": snap["state"], "overall": round(snap["overall"], 3), "current": (snap["current"] or {}).get("pi") if snap["current"] else None, "log": [x["msg"] for x in snap["log"][-3:]],
                      "eta_s": round(snap["eta_s"]) if (eng.calib.speed_factor and snap["state"] in ("running", "pausing")) else None,
                      "measured": bool(eng.calib.speed_factor), "stopping": bool(eng._stop_req), "error": snap["error"]},
           "queue": _queue(S, snap, qs), "counts": counts,
           "estimates": {"script_s": round(sum(p["duration"] or p["est_s"] for p in paras), 1), "remaining_n": len(remaining), "remaining_audio_s": round(sum(p["est_s"] for p in remaining), 1)},
           "settings": {"lock_seed": bool(S.project["settings"].get("lock_seed")), "pause": S.project["settings"].get("pause", 0.6), "steps": S.project["settings"].get("steps"), "cfg": S.project["settings"].get("cfg")}}
    out["detail"] = detail(S, root, sel)
    out["sig"] = hashlib.sha1(json.dumps({k: v for k, v in out.items() if k != "queue"} | {"q": [(r["id"], r["state"]) for r in out["queue"]["rows"]]}, sort_keys=True, default=str).encode()).hexdigest()[:12]
    if a.get("sig") and a.get("sig") == out["sig"] and a.get("slim"):
        return {"same": True, "sig": out["sig"], "engine": out["engine"], "queue": out["queue"], "warm": out["warm"], "counts": counts}
    return out


def detail(S, root, i):
    """The selected paragraph: peaks, how it will be read, hints, takes with URLs, the old clip that keeps playing while a new one is made."""
    eng = S.engine
    with eng.lock:
        q = dict(eng.p["paragraphs"][i])
        fp = eng.fingerprint(i)
        pron = eng._pron()
    spoken, hints = SA.reading(q["text"], pron, S.project["settings"].get("max_chunk_chars", store.DEFAULT_MAX_CHUNK_CHARS))
    if q.get("audio_file") and eng.st[i]["audio"] == "done":                           # the selected clip must have its take record (a kill between the clip and its record is repaired here; other clips are recorded when they are remade)
        try:
            takes.sync(S.dir, i, q, fp, q.get("seed"), S._enq)
        except OSError:
            pass
    cur = takes.current_id(S.dir, i, q)
    tl = []
    with eng.lock:
        expect = eng._expected_audio(q)
    for t in takes.listing(S.dir, i):
        usable = t.get("fp") == fp
        short = bool(usable and expect >= 2 and (t.get("duration") or 0) < 0.4 * expect)                 # 40 % is MY default, not from a source: the page says "Probably cut off" and shows the real seconds
        tl.append({"id": t["id"], "seed": t.get("seed"), "duration": t.get("duration"), "made": t.get("made"), "current": t["id"] == cur, "usable": usable, "pinned": bool(t.get("pinned")), "short": short, "url": _file_url(S, t["file"])})
    audio_url = _file_url(S, q["audio_file"]) if q.get("audio_file") and eng.st[i]["audio"] == "done" and _clip(S, q)[0] else None
    old = None
    if not audio_url and tl:                                                          # no current clip (being remade, or made from older text): the newest take still plays
        old = {"take": tl[-1]["id"], "url": tl[-1]["url"], "duration": tl[-1]["duration"], "same_text": bool(tl[-1]["usable"]), "peaks": _peaks_for(S, i, q, rel=tl[-1]["url"]["rel"], key=f"old{i}") if tl[-1]["url"] else None}
    ex = max(0, len(q["text"]) - 12000)
    drop = takes.overflow(S.dir, i, cur) if tl else []
    return {"i": i, "spoken": spoken, "hints": hints, "takes": tl, "limit": takes.MAX_UNPINNED, "drop_next": drop, "kept": sum(1 for t in tl if t["pinned"]), "expect_s": round(expect, 1), "peaks": _peaks_for(S, i, q) if audio_url else None, "audio": audio_url, "old": old,
            "pause": S.project["settings"].get("pause", 0.6), "truncated": ex > 0}


# ---------------------------------------------------------------- actions
def _check_i(S, i):
    return SA._check_i(S, i)


def _busy(S):
    return S.engine.state in ("running", "pausing")


def _offer(S, i):
    """Record the take of the clip that is about to be replaced (idempotent) so the old clip keeps playing and stays a take."""
    q = S.project["paragraphs"][i]
    if q.get("audio_file"):
        try:
            takes.sync(S.dir, i, q, S.engine.fingerprint(i), q.get("seed"), S._enq)
        except OSError:
            pass


def _overflow(S, idx):
    """[{i, takes:[{id}]}]: the unpinned takes a new clip for each paragraph would push out (the limit is takes.MAX_UNPINNED)."""
    out = []
    for i in idx:
        q = S.project["paragraphs"][i]
        ids = takes.overflow(S.dir, i, takes.current_id(S.dir, i, q) if q.get("audio_file") else None)
        if ids:
            out.append({"i": i, "takes": ids})
    return out


def _needs_trim(need):
    n = sum(len(x["takes"]) for x in need)
    return {"ok": False, "code": "needs_trim", "drops": need, "limit": takes.MAX_UNPINNED,
            "error": f"Making this clip deletes {n} older take{'' if n == 1 else 's'} to stay at {takes.MAX_UNPINNED} unpinned takes. Keep the ones you want first."}


def _trim(S, need):
    for x in need:
        takes.trim(S.dir, x["i"], x["takes"], S._enq)


def make(S, a):
    """Make ONE clip. Others without audio are switched off for this run (a single save), the queue starts, and the call returns: the model loads in the engine thread."""
    i = _check_i(S, a.get("i"))
    eng = S.engine
    if _busy(S):
        raise Bad("A clip is being made right now. Wait for it, or press Stop queue.")
    _offer(S, i)
    need = _overflow(S, [i])
    if need and not a.get("trim"):
        return _needs_trim(need)
    _trim(S, need)
    wanted = {k: (k == i) for k, q in enumerate(S.project["paragraphs"]) if k == i or not q.get("audio_file")}
    eng.set_flags(wanted)
    if S.project["paragraphs"][i].get("audio_file") or a.get("redo"):
        eng.redo(i, "audio")
    _txn(S, lambda ui: (ui["heard"].pop(str(i), None), ui["stale"].pop(str(i), None), ui.setdefault("errors", {}).pop(str(i), None)))
    eng.start()
    return {"ok": True}


def make_all(S, a):
    """Every paragraph that has no current audio (stale ones included). Switches on only those, in one save."""
    eng = S.engine
    if _busy(S):
        raise Bad("Clips are already being made.")
    todo = [i for i, q in enumerate(S.project["paragraphs"]) if not q.get("audio_file")]
    if not todo:
        raise Bad("Every paragraph already has audio.")
    need = _overflow(S, todo)
    if need and not a.get("trim"):
        return _needs_trim(need)
    _trim(S, need)
    eng.set_flags({i: (not q.get("audio_file")) for i, q in enumerate(S.project["paragraphs"])})
    _txn(S, lambda ui: [(ui["heard"].pop(str(i), None), ui.setdefault("errors", {}).pop(str(i), None)) for i in todo])      # stale marks stay until the NEW clip is finished (a stopped queue keeps them)
    eng.start()
    return {"ok": True, "n": len(todo)}


def make_stale(S, a):
    eng = S.engine
    if _busy(S):
        raise Bad("Clips are already being made.")
    state(S, S.root)                                               # a settings change may have thrown clips away since the last look: this marks them stale first
    ui = SA._ui(S)
    todo = sorted(int(k) for k in ui["stale"] if k.isdigit() and int(k) < len(S.project["paragraphs"]) and not S.project["paragraphs"][int(k)].get("audio_file"))
    if not todo:
        raise Bad("No clip is stale.")
    need = _overflow(S, todo)
    if need and not a.get("trim"):
        return _needs_trim(need)
    _trim(S, need)
    eng.set_flags({i: (i in todo) for i in range(len(S.project["paragraphs"]))})
    _txn(S, lambda ui: [ui["heard"].pop(str(i), None) for i in todo])
    eng.start()
    return {"ok": True, "n": len(todo)}


def stop(S, a):
    """Stop queue: finish the clip in progress, then stop. A second press (or now=True) cancels the clip in progress too."""
    eng = S.engine
    if not _busy(S):
        raise Bad("Nothing is being made.")
    eng.request_stop("now" if a.get("now") or eng._stop_req == "after" else "after")
    return {"ok": True}


def heard(S, a):
    i = _check_i(S, a.get("i"))
    mark = a.get("mark")
    if mark not in ("ok", "redo", None):
        raise Bad("unknown mark")
    q = S.project["paragraphs"][i]
    if not q.get("audio_file") or S.engine.st[i]["audio"] != "done":
        raise Bad("There is no audio to mark yet.")

    def f(ui):
        if mark is None:
            ui["heard"].pop(str(i), None)
        else:
            ui["heard"][str(i)] = mark
    _txn(S, f)
    return {"ok": True}


def select(S, a):
    i = _check_i(S, a.get("i"))
    _txn(S, lambda ui: ui.__setitem__("selected", i))
    return {"ok": True}


def set_filter(S, a):
    f = a.get("filter")
    if f not in FILTERS:
        raise Bad("unknown filter")
    _txn(S, lambda ui: ui.__setitem__("filter", f))
    return {"ok": True}


def edit(S, a):
    with UI_LK:
        r = SA.edit(S, a)
    return r


def undo(S, a):
    with UI_LK:
        return SA.undo(S, a)


def use_take(S, a):
    i = _check_i(S, a.get("i"))
    if _busy(S):
        raise Bad("A clip is being made right now. Wait for it, or press Stop queue.")
    eng = S.engine
    q = S.project["paragraphs"][i]
    with eng.lock:
        fp = eng.fingerprint(i)
    try:
        t, rel, dur = takes.use(S.dir, i, a.get("take"), q, fp, S._enq)
    except ValueError as e:
        raise Bad(str(e))
    eng.adopt_audio(i, rel, dur, t.get("seed"))
    _txn(S, lambda ui: (ui["heard"].pop(str(i), None), ui["stale"].pop(str(i), None)))
    return {"ok": True, "toast": {"kind": "ok", "text": f"Paragraph {i + 1} now uses take {t['id']}."}}


def pin_take(S, a):
    """Keep this take: a kept take is never removed by the app, only by the person's Delete."""
    i = _check_i(S, a.get("i"))
    try:
        t = takes.pin(S.dir, i, a.get("take"), bool(a.get("pinned", True)), S._enq)
    except ValueError as e:
        raise Bad(str(e))
    return {"ok": True, "toast": {"kind": "ok", "text": f"Take {t['id']} is kept." if t.get("pinned") else f"Take {t['id']} is no longer kept."}}


def delete_take(S, a):
    i = _check_i(S, a.get("i"))
    q = S.project["paragraphs"][i]
    cur = takes.current_id(S.dir, i, q)
    tid = a.get("take")
    if tid == cur and q.get("audio_file"):
        raise Bad("That take is the current clip. Use another take first.")
    try:
        takes.remove(S.dir, i, tid, S._enq)
    except ValueError as e:
        raise Bad(str(e))
    return {"ok": True}


def set_voice(S, a):
    """Another voice for this video. Refused while clips are being made; every clip made with the old voice becomes stale (the page asks first)."""
    vid = a.get("voice")
    if _busy(S):
        raise Bad("Clips are being made. Stop the queue before changing the voice.")
    if vid == S.project.get("voice_id"):
        return {"ok": True}
    try:
        v = voices.load_voice(S.shared, vid)
    except Exception:
        raise Bad("That voice was not found.")
    if v["needs_transcript"]:
        raise Bad("That voice has no confirmed transcript of its clip. Confirm it in Voices first, otherwise narration drifts between paragraphs.")
    had = [i for i, q in enumerate(S.project["paragraphs"]) if q.get("audio_file")]
    old_dur = {i: S.project["paragraphs"][i].get("duration") for i in had}
    for i in had:
        _offer(S, i)
    tts = S.models.tts_for(v) if getattr(S, "models", None) is not None else None
    S.engine.set_voice(vid, voices.signature(v), tts)
    gone = [i for i in had if not S.project["paragraphs"][i].get("audio_file")]

    def f(ui):
        for i in gone:
            ui["heard"].pop(str(i), None)
            ui["stale"][str(i)] = {"dur": round(old_dur[i], 1) if old_dur.get(i) else None, "at": time.strftime("%H:%M"), "why": "voice"}
    _txn(S, f)
    return {"ok": True, "stale": len(gone), "toast": {"kind": "ok", "text": f"Voice changed to {v.get('name') or vid}." + (f" {len(gone)} clip{'s' if len(gone) != 1 else ''} made with the old voice are stale." if gone else "")}}


def set_pause(S, a):
    """Pause after this paragraph, shown in the voice settings: the project-wide value (the Advanced panel sets the same key)."""
    v = a.get("value")
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 30:
        raise Bad("The pause must be a number between 0 and 30 seconds.")
    S.engine.set_setting("pause", float(v))
    return {"ok": True}


def peaks(S, a):
    """Peaks of the paragraph's clip, or of one of its takes (`take`): the main player shows a take when it is played from the list."""
    i = _check_i(S, a.get("i"))
    if a.get("take") is not None:
        t = next((x for x in takes.listing(S.dir, i) if x.get("id") == a.get("take")), None)
        if t is None:
            raise Bad("That take no longer exists.")
        return {"ok": True, "peaks": _peaks_for(S, i, S.project["paragraphs"][i], rel=t["file"], key=f"t{i}_{t['id']}")}
    return {"ok": True, "peaks": _peaks_for(S, i, S.project["paragraphs"][i])}


def voices_list(S, a):
    return {"ok": True, "voices": _voice_list(S)}


# ---------------------------------------------------------------- the new voice drawer (V3_04b): import or recording; checks use clipcheck / voicecheck
def check_clip(S, a):
    """Measure a clip the person recorded or picked (a path of a file the page uploaded). Returns the checks as rows (never a traceback)."""
    from . import clipcheck, voicecheck
    path = a.get("path")
    if not path or not os.path.isfile(path):
        raise Bad("The clip did not arrive. Record or pick it again.")
    try:
        x, sr = audio.read_wav(path)
    except Exception:
        raise Bad("That file is not a readable WAV clip. Record again, or pick a WAV file.")
    if not len(x):
        raise Bad("That clip is empty.")
    c = clipcheck.check_clip(x, sr)
    rows = clipcheck.rows(c, sr)
    return {"ok": True, "duration": c["duration"], "sr": sr, "rows": rows, "good": c["ok"], "issues": [m for _, m in c["issues"]]}


def _clip_seconds(path):
    x, sr = audio.read_wav(path)
    return len(x) / sr


def transcribe_clip(S, a):
    """Whisper's guess of the words of an uploaded clip (the new-voice drawer). Only a suggestion until the person accepts it."""
    from . import voices_api
    path = a.get("path")
    if not path or not os.path.isfile(path):
        raise Bad("The clip did not arrive. Record or pick it again.")
    chk = voices_api._checker(S)
    if chk is None:
        raise Bad("The speech checker (Whisper) is not available in this session. Type the words yourself.")
    try:
        t = chk(path).strip()
    except Exception as e:
        raise Bad(f"The speech checker could not read this clip: {e}")
    if not t:
        raise Bad("Whisper heard no words in this clip. Type them yourself.")
    return {"ok": True, "guess": t}


def check_words(S, a):
    """The words against the length of the clip (clipcheck.words_check: named constants, no source; the numbers are in the message)."""
    from . import clipcheck
    path = a.get("path")
    try:
        dur = _clip_seconds(path) if path and os.path.isfile(path) else float(a.get("duration") or 0)
    except Exception:
        dur = 0.0
    return {"ok": True, "check": clipcheck.words_check(a.get("text") or "", dur, a.get("guess")), "duration": round(dur, 1)}


def save_new_voice(S, a):
    """Save a checked clip into the library. The words must be confirmed (typed by the person) before the voice can be used, and a consent note is required (voices.save_voice)."""
    name = (a.get("name") or "").strip()
    note = (a.get("consent") or "").strip()
    text = (a.get("text") or "").strip()
    path = a.get("path")
    if not name:
        raise Bad("Give the voice a name.")
    if not note:
        raise Bad("Tick the box: this is your own voice, or you have permission to use it.")
    if not path or not os.path.isfile(path):
        raise Bad("The clip did not arrive. Record or pick it again.")
    if a.get("rights") is False:
        raise Bad("Tick the box: this is your own voice, or you have permission to use it.")
    vid = voices.voice_exists(S.shared, name)
    if vid and not a.get("replace"):                           # the same name REPLACES a voice (voices.save_voice): never silently
        used = voices.used_by(S.root).get(vid, [])
        return {"ok": False, "code": "exists", "id": vid, "used_in": len(used), "videos": used[:5], "existing": voices.load_voice(S.shared, vid).get("name") or vid, "error": f"A voice called '{voices.load_voice(S.shared, vid).get('name') or vid}' already uses this name" + (f" and {len(used)} video{'s use' if len(used) != 1 else ' uses'} it." if used else ".") + " Replace it, or pick another name."}
    if text and a.get("confirmed"):
        from . import clipcheck
        try:
            wc = clipcheck.words_check(text, _clip_seconds(path), a.get("guess"))
        except Exception:
            raise Bad("That file is not a readable WAV clip. Record again, or pick a WAV file.")
        if wc["level"] == "stop":
            raise Bad(wc["msg"])
    first = not voices.list_voices(S.shared)
    try:
        v = voices.save_voice(S.shared, name, path, prompt_text=text, consent_note=note)
        if text:
            v = voices.set_transcript(S.shared, v["id"], text, bool(a.get("confirmed")))
    except ValueError as e:
        raise Bad(str(e))
    if first and not voices.default_voice(S.shared):
        voices.set_default_voice(S.shared, v["id"])           # the first voice is the default until the person picks another
    return {"ok": True, "id": v["id"], "ready": bool(v.get("prompt_text") and v.get("prompt_text_confirmed")), "replaced": bool(vid), "voices": _voice_list(S)}


# ---------------------------------------------------------------- dispatcher
def act(S, root, a):
    op = (a or {}).get("op")
    try:
        if S.dir:
            ensure_hook(S)
        if op in ("state", "poll"):
            return {"ok": True, "state": state(S, root, a)}
        if op == "voices":
            return voices_list(S, a)
        if op in ("check_clip", "save_voice", "transcribe_clip", "check_words"):
            return {"check_clip": check_clip, "save_voice": save_new_voice, "transcribe_clip": transcribe_clip, "check_words": check_words}[op](S, a)
        if not S.dir:
            raise Bad("Open or create a video first.")
        fn = {"select": select, "filter": set_filter, "make": make, "make_all": make_all, "make_stale": make_stale, "stop": stop, "heard": heard, "edit": edit, "undo": undo, "use_take": use_take,
              "delete_take": delete_take, "pin_take": pin_take, "voice": set_voice, "pause": set_pause, "peaks": peaks}.get(op)
        if fn is None:
            raise Bad(f"unknown action {op!r}")
        r = fn(S, a)
        r["state"] = state(S, root)
        return r
    except Bad as e:
        return {"ok": False, "error": str(e)}
    except ValueError as e:                                      # engine and session messages are written for people
        return {"ok": False, "error": str(e)}
    except Exception as e:                                       # shown in the page, never a blank screen
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
