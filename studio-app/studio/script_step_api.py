"""Backend of the v3 Script step page (static/script_step.js). No Gradio. One act(S, root, a) with a single JSON argument, like the other pages.

Two modes, decided by whether a video is open:
  NEW (no video open): the text lives in a draft file (<root>/drafts/script_draft.json, atomic, autosaved by the page). Start process validates, creates the video all-or-nothing
  (Session.new_video: staging folder + one rename) and deletes the draft. Nothing exists on disk as a video before that.
  OPEN (a video exists): paragraph text edits go through the same engine call the Voice page uses (script_api.edit); the paragraph COUNT is fixed (the engine has no insert or delete).
Honest saving (R20): every write answers with what really happened; the page shows Saving... / Saved hh:mm / Not saved: <reason> from that answer only."""
import difflib
import functools
import json
import os
import re
import threading
import time

from . import estimate, looks as looks_mod, modelload, script_api, script_settings, storage, store, textprep, voices
from .session import split_paragraphs

MAX_BYTES = 1024 * 1024                       # the whole script, UTF-8 (same cap as a file import)
MAX_PARAS = 2000
MAX_PARA_CHARS = script_api.MAX_CHARS         # 4000
DRAFT_FILE = "script_draft.json"
_lock = threading.Lock()                      # one create at a time; a second Start of the same draft is answered from `_done`
_done = {}                                    # nonce -> the answer of a finished create (a double click or a retry never makes a second video)


def os_reason(e):
    """A plain sentence for a failed write (never a raw errno text like 'File exists')."""
    import errno
    m = {errno.ENOSPC: "the disk is full", errno.EROFS: "the disk is read-only", errno.EACCES: "no permission to write there", errno.EPERM: "no permission to write there",
         errno.EEXIST: "a file with this name is in the way; try again", errno.ENAMETOOLONG: "a file or folder name is too long", errno.EDQUOT: "the storage quota is used up"}
    return m.get(getattr(e, "errno", None)) or (e.strerror or "the disk could not be written").lower()


class Bad(Exception):
    """A sentence for the person (shown inline)."""


class Conflict(Exception):
    def __init__(self, draft):
        self.draft = draft


# ---------------------------------------------------------------- draft
def draft_path(root):
    return os.path.join(root, "drafts", DRAFT_FILE)


def draft_get(root):
    try:
        with open(draft_path(root), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) and isinstance(d.get("text"), str) else None


def _int(v, lo, hi):
    return max(lo, min(hi, v)) if isinstance(v, int) and not isinstance(v, bool) else 0


def _str(a, k, n=200):
    v = a.get(k)
    return v[:n] if isinstance(v, str) else ""


def queue_draft(S, root):
    """Puts the draft file in the Drive sync queue of the storage layer (the drafts folder is a queue of its own, so the frame's 'N to copy' count includes it). No hub (no Drive) = nothing to do."""
    hub = getattr(S, "hub", None)
    if hub is None:
        return
    q = hub.queue_for(os.path.join(root, "drafts"))
    q.on_idle = None                                                 # a drafts folder is not a video: no manifest is written for it
    for rel in list(q.pending):                                      # entries for stash files that were trimmed away are not "to copy"
        if not os.path.exists(os.path.join(root, "drafts", rel)):
            q.pending.remove(rel)
    for f in os.listdir(os.path.join(root, "drafts")):
        if re.fullmatch(r"script_draft(\.\d+)?\.json", f):
            q.enqueue(f)


def draft_put(root, a, S=None):
    text = a.get("text")
    if not isinstance(text, str):
        raise Bad("The script text is missing.")
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise Bad("The script is over 1 MB, so it cannot be saved as a draft. Cut it down.")
    try:
        n = int(a.get("number") or 1)
    except (TypeError, ValueError):
        n = 1
    aspect = a.get("aspect") if a.get("aspect") in ("16:9", "9:16") else "16:9"
    cur = draft_get(root)
    base = a.get("base_ts")
    if cur and not a.get("force") and isinstance(base, (int, float)) and cur.get("saved_ts", 0) > base + 0.001 and cur.get("text") != text:
        raise Conflict(cur)                                          # another tab wrote a newer draft since this tab last read or wrote it: never overwrite it unseen
    d = {"schema": 1, "text": text, "title": _str(a, "title"), "channel": _str(a, "channel", 80), "number": max(1, min(999, n)), "aspect": aspect, "voice": _str(a, "voice", 120),
         "look": _str(a, "look", 80), "caret": _int(a.get("caret"), 0, MAX_BYTES), "scroll": _int(a.get("scroll"), 0, 10 ** 8), "saved_at": time.strftime("%H:%M"), "saved_ts": time.time()}
    try:
        store.atomic_write_json(draft_path(root), d)
    except OSError as e:
        raise Bad(os_reason(e))
    if S is not None:
        try:
            queue_draft(S, root)
        except Exception:
            pass                                                     # the local write succeeded; the Drive copy is retried by the hub and counted there
    return d["saved_at"], d["saved_ts"]


def draft_stash(root):
    """New video on top of a non-empty draft: the draft is kept as drafts/script_draft.<time>.json (newest 5 kept) so nothing typed is ever lost silently. -> the stashed draft or None."""
    cur = draft_get(root)
    if not cur or not cur["text"].strip():
        return None
    name = f"script_draft.{int(time.time() * 1000)}.json"
    try:
        os.replace(draft_path(root), os.path.join(root, "drafts", name))
    except OSError as e:
        raise Bad(os_reason(e))
    old = sorted(f for f in os.listdir(os.path.join(root, "drafts")) if re.fullmatch(r"script_draft\.\d+\.json", f))
    for f in old[:-5]:
        try:
            os.unlink(os.path.join(root, "drafts", f))
        except OSError:
            pass
    return cur


def stash_latest(root):
    try:
        names = sorted(f for f in os.listdir(os.path.join(root, "drafts")) if re.fullmatch(r"script_draft\.\d+\.json", f))
    except OSError:
        return None
    for n in reversed(names):
        try:
            with open(os.path.join(root, "drafts", n), encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict) and isinstance(d.get("text"), str):
                return d
        except (OSError, ValueError):
            continue
    return None


def draft_clear(root):
    try:
        os.unlink(draft_path(root))
    except FileNotFoundError:
        pass
    except OSError as e:
        raise Bad(e.strerror or "disk error")


# ---------------------------------------------------------------- reading aids
def _pron(S):
    return (S.project.get("pronunciations") if S and S.dir else None) or {}


_NAMES = {}


def _plain(t):
    return re.sub(r"\s+", " ", script_api.textprep_clean(t)).strip()


def _change(a_words, b_words):
    """Differences between the written words and the spoken words (compared case-insensitively, shown as written)."""
    s = difflib.SequenceMatcher(None, [w.lower() for w in a_words], [w.lower() for w in b_words], autojunk=False)
    return [(" ".join(a_words[i1:i2]), " ".join(b_words[j1:j2])) for tag, i1, i2, j1, j2 in s.get_opcodes() if tag != "equal"]


@functools.lru_cache(maxsize=4096)
def _analyse_one(text, pron_key, chunk):
    """(words, seconds, read_hint or None, hints[]) for one paragraph. Cached by text: typing in one paragraph re-analyses only that one."""
    pron = dict(pron_key)
    parts = textprep.prepare_paragraph(text, pron)
    spoken = " ".join(pt.tts_text for pt in parts)
    chars = sum(len(pt.tts_text) for pt in parts)
    pause = sum(pt.pause_after for pt in parts) + textprep.lead_pause(text)
    secs = estimate.estimate_audio_seconds(chars, None, pause)
    plain = _plain(text)
    fw = lambda x: [w for w in re.sub(r"[^\w\s']", " ", x).split() if w]
    read = None
    if re.sub(r"[^\w]+", "", plain).lower() != re.sub(r"[^\w]+", "", spoken).lower():
        ch = _change(fw(plain), fw(spoken))
        if len(ch) == 1:
            read = {"from": ch[0][0][:40], "to": ch[0][1][:60], "n": 1}
        elif ch:
            read = {"from": ch[0][0][:40], "to": ch[0][1][:60], "n": len(ch)}
    risky = sorted({c for c in text if c in script_api.RISKY})
    hints = []
    if risky:
        hints.append({"kind": "chars", "text": "The voice may stumble on " + " ".join(risky) + ". Consider writing it out in words."})
    if "  " in text:
        hints.append({"kind": "spaces", "text": "There are double spaces. The voice ignores them but they look untidy; Clean quotes & spaces removes them."})
    if len(text) > chunk:
        hints.append({"kind": "chunks", "text": f"Long paragraph ({len(text):,} characters): it is read in {-(-len(text) // chunk)} chunks, so the pacing may change part-way."})
    return script_api._words(text), round(secs, 1), read, hints


def analyze(S, texts, max_words=120):
    """Per-paragraph numbers and hints for the editor. Errors (a paragraph the app refuses) are flagged, hints are never errors."""
    chunk = (S.project["settings"].get("max_chunk_chars") if S and S.dir else None) or store.DEFAULT_MAX_CHUNK_CHARS
    pk = tuple(sorted(_pron(S).items()))
    out = []
    for t in texts:
        if not isinstance(t, str):
            raise Bad("paragraphs must be text")
        w, s, read, hints = _analyse_one(t, pk, chunk)
        out.append({"w": w, "s": s, "read": read, "hints": hints, "long": w > max_words, "chars": len(t), "too_long": len(t) > MAX_PARA_CHARS})
    return out


# ---------------------------------------------------------------- clean and split
_CATS = (("smart quotes", "[‘’“”]"), ("odd spaces", "[   \t]"), ("hidden characters", "[​‌‍﻿]"), ("double spaces", " {2,}"), ("line endings", "\r"))


def clean(text):
    """The cleaned text and what changed, by kind (so the page can say 'Cleaned 3 smart quotes, 2 double spaces')."""
    if not isinstance(text, str):
        raise Bad("The script text is missing.")
    out = script_api.clean_text(text)
    changes = []
    for label, rx in _CATS:
        n = len(re.findall(rx, text))
        if n:
            changes.append({"label": label, "n": n})
    return {"text": out, "changed": out != text, "changes": changes}


def split_suggest(text, max_words):
    """[{index (paragraph position, 0-based), words, parts[], one_sentence}] for paragraphs longer than max_words. Never applied here."""
    from . import splitter
    paras = split_paragraphs(text)
    out = []
    for i, p in enumerate(paras):
        parts = splitter.suggest_cuts(re.sub(r"[ \t]*\n[ \t]*", " ", p), max_words)
        if parts is None:
            continue
        out.append({"index": i, "words": splitter.words(p), "parts": parts, "one_sentence": len(parts) < 2})
    return out


# ---------------------------------------------------------------- create
def _check_new(S, root, a):
    """Everything that can refuse a new video, BEFORE anything is written. -> (errors{}, paragraphs[], voice or None, aspect)."""
    errs = {}
    text = a.get("text")
    text = text if isinstance(text, str) else ""
    if len(text.encode("utf-8")) > MAX_BYTES:
        errs["text"] = "The script is over 1 MB. Cut it down or split it into two videos."
    ch = (a.get("channel") or "").strip() if isinstance(a.get("channel"), str) else ""
    title = (a.get("title") or "").strip() if isinstance(a.get("title"), str) else ""
    settings = script_settings.read(S.shared)
    cleaned = 0
    if a.get("clean") or settings["clean_on_start"]:
        c = clean(text)
        cleaned = sum(x["n"] for x in c["changes"]) if c["changed"] else 0
        text = c["text"]
    paras = split_paragraphs(text)
    if not ch:
        errs["channel"] = "Choose a channel or type a new one."
    elif any(c in ch for c in "/\\") or ch.startswith("."):
        errs["channel"] = "Use letters, numbers and spaces only."
    elif not store.slug(ch):
        errs["channel"] = "A channel name needs at least one letter or digit."
    n = None
    try:
        from .session import whole_number
        n = whole_number(a.get("number"), "Number", 1, 999)
    except (ValueError, TypeError, OverflowError):
        errs["number"] = "The number must be a whole number from 1 to 999."
    if not title:
        errs["title"] = "Give the video a title."
    elif len(store.slug(title)) > 90:
        errs["title"] = "The title is too long for the video's folder name: at most about 90 letters and digits count. Shorten it."
    if ch and not errs.get("channel") and len(store.slug(ch)) > 60:
        errs["channel"] = "The channel name is too long for a folder name (at most about 60 letters and digits)."
    if "text" not in errs:
        if not paras:
            errs["text"] = "Paste the script: a blank line starts a new paragraph."
        elif len(paras) > MAX_PARAS:
            errs["text"] = f"At most {MAX_PARAS:,} paragraphs. This script has {len(paras):,}."
        else:
            for i, p in enumerate(paras):
                if len(p) > MAX_PARA_CHARS:
                    errs["text"] = f"Paragraph {i + 1} has {len(p):,} characters; the limit is {MAX_PARA_CHARS:,}. Split it with a blank line."
                    errs["para"] = i
                    break
    vid = a.get("voice") or None
    voice = None
    if vid:
        try:
            voice = voices.load_voice(S.shared, vid)
        except Exception:
            errs["voice"] = "That voice was not found."
    aspect = a.get("aspect") if a.get("aspect") in ("16:9", "9:16") else "16:9"
    if not errs.get("title") and ch and n and not errs.get("channel") and not errs.get("number"):
        try:
            why = storage.name_taken(S.root, S.shared, S.drive_root, ch, n, title)
            if why:
                errs["title"] = why
        except ValueError as e:
            errs["channel"] = str(e)
    return errs, paras, voice, aspect, ch, n, title, vid, cleaned


def check(S, root, a):
    errs, paras, *_ = _check_new(S, root, a)
    if errs:
        return {"ok": False, "errors": errs}
    return {"ok": True, "paragraphs": len(paras)}


def create(S, root, a):
    nonce = a.get("nonce") if isinstance(a.get("nonce"), str) else None
    with _lock:
        if nonce and nonce in _done:
            return {**_done[nonce], "again": True}
    ld = modelload.ensure(S)                                                     # reload outside every lock; the page waits on `loading` and repeats this call
    if ld:
        return {"ok": False, "loading": ld}
    with _lock:
        if nonce and nonce in _done:
            return {**_done[nonce], "again": True}
        errs, paras, voice, aspect, ch, n, title, vid, cleaned = _check_new(S, root, a)
        if errs:
            return {"ok": False, "errors": errs}
        lid = a.get("look") if isinstance(a.get("look"), str) and a.get("look") else None
        if lid:                                                                  # UX-02: a saved look picked at create; checked BEFORE anything is made
            try:
                looks_mod.get_saved(S.shared, lid)
            except (OSError, ValueError, KeyError):
                return {"ok": False, "errors": {"look": "That look was not found. Pick another or choose one later in the Look step."}}
        try:
            S.new_video(ch, n, title, paras, vid, voice_sig=voices.signature(voice) if voice else None, aspect=aspect)
        except ValueError as e:
            return {"ok": False, "errors": {"title": str(e)}}
        note = None
        if lid:                                                                  # sets project.look (look.json `chosen`), the same as choosing it on the Look page; the gate for Scenes is then satisfied
            try:
                looks_mod.choose(S, lid=lid)
                store.save_default(S.shared, "last_look", {"id": lid})
            except (OSError, ValueError, KeyError) as e:
                note = f"The video was created, but the starting look could not be set ({e}). Choose it in the Look step."
        try:
            draft_clear(root)
        except Bad:
            pass
        r = {"ok": True, "paragraphs": len(paras), "title": title, "note": note, "cleaned": cleaned}
        if nonce:
            _done[nonce] = r
            if len(_done) > 50:
                _done.pop(next(iter(_done)))
        return r


# ---------------------------------------------------------------- demo (first-run guide)
DEMO_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_script_text.json")


def demo_text():
    with open(DEMO_FILE, encoding="utf-8") as f:
        return json.load(f)


def create_demo(S, root, a):
    """A normal video made from a short public-domain text (Vitruvius, Ten Books on Architecture, book 8 chapter 6, Morgan translation 1914). Starts with 'Demo' in the title so it is easy to find and delete."""
    d = demo_text()
    ch = None
    chans = script_api._channels(root)
    ch = chans[0]["name"] if chans else "Demo"
    n = next((c["next"] for c in chans if c["name"] == ch), 1)
    return create(S, root, {"channel": ch, "number": n, "title": d["title"], "text": "\n\n".join(d["paragraphs"]), "aspect": "16:9", "voice": "", "nonce": a.get("nonce")})


# ---------------------------------------------------------------- state
def last_look(shared):
    """The saved look the user started their last new video with (UX-02), or None when it is gone. Stored as a channel default, so it follows the Drive folder."""
    d = store.load_default(shared, "last_look")
    lid = d.get("id") if isinstance(d, dict) else None
    try:
        return lid if lid and looks_mod.get_saved(shared, lid) else None
    except (OSError, ValueError, KeyError):
        return None


def init(S, root):
    """Everything the page needs at once."""
    out = {"open": bool(S.dir), "channels": script_api._channels(root), "voices": script_api._voices(S), "default_voice": voices.default_voice(S.shared), "settings": script_settings.read(S.shared),
           "looks": [{"id": x["id"], "name": x["name"]} for x in looks_mod.list_saved(S.shared)[0]], "last_look": last_look(S.shared),
           "limits": {"bytes": MAX_BYTES, "paras": MAX_PARAS, "para_chars": MAX_PARA_CHARS}}
    if S.dir:
        out["video"] = video(S)
    else:
        out["draft"] = draft_get(root)
        try:
            queue_draft(S, root)
        except Exception:
            pass
    return out


def video(S):
    p = S.project
    paras = [q["text"] for q in p["paragraphs"]]
    try:
        aspect = S.get("render").aspect
    except Exception:
        aspect = "16:9"
    return {"title": p["title"], "channel": p["channel"], "number": p["number"], "voice": p.get("voice_id") or "", "aspect": aspect, "paragraphs": paras,
            "audio": [bool(q.get("audio_file")) for q in p["paragraphs"]], "id": f"{p['channel']}/{p['folder']}"}


def edit_many(S, a):
    """Autosave of an open video: {changes: [{i, text}]}. Applied in order; stops at the first problem and says which paragraph. Returns what was applied."""
    ch = a.get("changes")
    if not isinstance(ch, list) or not ch:
        raise Bad("Nothing to save.")
    S._need()                                                          # storage guard: never edit a video that is a Drive-only stub or being archived/restored (answered as Not saved: <reason>)
    applied = []
    for c in ch:
        if not isinstance(c, dict):
            raise Bad("Bad change.")
        try:
            script_api.edit(S, {"i": c.get("i"), "text": c.get("text")})
        except (script_api.Bad, ValueError) as e:
            raise Bad(f"Paragraph {c.get('i') + 1 if isinstance(c.get('i'), int) else '?'}: {e}")
        applied.append(c.get("i"))
    return {"applied": applied}


# ---------------------------------------------------------------- dispatcher
def act(S, root, a):
    op = (a or {}).get("op")
    try:
        if op == "init":
            return {"ok": True, **init(S, root)}
        if op == "draft_put":
            if S.dir:
                raise Bad("A video is open: its text is saved in the video, not as a draft.")
            try:
                at, ts = draft_put(root, a, S)
            except Conflict as c:
                return {"ok": False, "conflict": True, "draft": c.draft, "error": "This draft was changed in another tab."}
            return {"ok": True, "saved_at": at, "saved_ts": ts}
        if op == "draft_stash":
            st = draft_stash(root)
            if st:
                try:
                    queue_draft(S, root)
                except Exception:
                    pass
            return {"ok": True, "stash": st}
        if op == "draft_clear":
            draft_clear(root)
            return {"ok": True}
        if op == "analyze":
            ts = a.get("texts")
            if not isinstance(ts, list) or len(ts) > MAX_PARAS + 5:
                raise Bad("Too many paragraphs to analyse.")
            mw = a.get("max_words") if isinstance(a.get("max_words"), int) else script_settings.read(S.shared)["split_max_words"]
            return {"ok": True, "paras": analyze(S, ts, mw)}
        if op == "clean":
            return {"ok": True, **clean(a.get("text"))}
        if op == "split":
            mw = a.get("max_words") if isinstance(a.get("max_words"), int) else script_settings.read(S.shared)["split_max_words"]
            return {"ok": True, "suggestions": split_suggest(a.get("text") or "", mw), "max_words": mw}
        if op == "check":
            return check(S, root, a)
        if op == "create":
            if S.dir:
                raise Bad("A video is already open. Use New video to start a blank script.")
            return create(S, root, a)
        if op == "demo":
            if S.dir:
                raise Bad("A video is already open.")
            return create_demo(S, root, a)
        if not S.dir:
            raise Bad("Open or create a video first.")
        if op == "edit":
            r = edit_many(S, a)
            S.write_script_txt()
            return {"ok": True, "saved_at": time.strftime("%H:%M"), **r, "video": video(S)}
        if op == "format":
            fmt = a.get("aspect")
            if fmt not in ("16:9", "9:16"):
                raise Bad("unknown format")
            rs = S.get("render")
            S.set_section("render", rs.model_copy(update={"aspect": fmt}))
            return {"ok": True, "saved_at": time.strftime("%H:%M")}
        if op == "paste":
            r = script_api.paste(S, a)
            return {"ok": True, "toast": r.get("toast"), "video": video(S), "saved_at": time.strftime("%H:%M")}
        raise Bad(f"unknown action {op!r}")
    except Bad as e:
        return {"ok": False, "error": str(e)}
    except script_api.Bad as e:
        return {"ok": False, "error": str(e)}
    except ValueError as e:                                      # engine and session messages are written for people
        return {"ok": False, "error": str(e)}
    except OSError as e:
        return {"ok": False, "error": f"Not saved: {os_reason(e)}"}
    except Exception as e:                                       # shown in the page, never a blank screen
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
