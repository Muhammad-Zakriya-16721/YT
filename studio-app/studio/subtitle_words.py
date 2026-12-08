"""Word edits for the Subtitles step (v3-13): <video>/subtitle_words.json.

The aligner's words stay in project.json (`q["words"]`, times inside the paragraph's own clip). A word edit never touches them. It writes a COMPLETE replacement word list for that
paragraph here, in the same local time basis, together with the hash of the clip it was made for. `Engine.paragraph_spans` uses the replacement when its hash still matches the clip
on disk, so preview, SRT/VTT, words.json and the final render all see the edit (acceptance 3). When a paragraph's audio is remade the hash no longer matches: `reconcile` drops that
paragraph's edits and keeps a notice the page shows (USER-approved rule, ORCHESTRATION_V3 section 8.5).

Every function works on LOCAL word lists [[text, start, end], ...]; the API converts from and to the times the page shows (paragraph offset and the start/end shifts).
Words never contain whitespace (ass.py counts words with str.split), so splitting a word at a space creates two words and merging joins without a space.
"""
import hashlib
import os
import re
import threading

from . import store

FILE = "subtitle_words.json"
MIN_LEN = 0.02
MAX_WORD = 60
_CTRL = re.compile(r"[\x00-\x1f\x7f-\x9f  ​-‏‪-‮⁠-⁤﻿]")
_lock = threading.Lock()
_hash_cache = {}
_file_cache = {}


class Bad(ValueError):
    pass


def path(d):
    return os.path.join(d, FILE)


def audio_hash(abs_path):
    """First 12 hex digits of the sha1 of the clip; cached by (size, mtime) so asking for every paragraph on every call costs one stat."""
    try:
        st = os.stat(abs_path)
    except OSError:
        return None
    key = (abs_path, st.st_size, st.st_mtime_ns)
    hit = _hash_cache.get(key)
    if hit:
        return hit
    h = hashlib.sha1()
    with open(abs_path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    for k in [k for k in _hash_cache if k[0] == abs_path]:
        _hash_cache.pop(k, None)
    _hash_cache[key] = h.hexdigest()[:12]
    return _hash_cache[key]


def empty():
    return {"schema": 1, "paragraphs": {}, "notices": []}


def read(d):
    """-> dict. Missing file -> empty. Damaged -> moved aside and DamagedFile raised (the caller refuses the operation)."""
    r = store.read_json(path(d), None)
    if r is None:
        return empty()
    r.setdefault("paragraphs", {})
    r.setdefault("notices", [])
    if not isinstance(r["paragraphs"], dict) or not isinstance(r["notices"], list):
        raise store.DamagedFile(f"{FILE} has the wrong shape; nothing was changed.")
    return r


def read_quiet(d):
    """For the engine hook: a missing or damaged file means 'no edits' (the operation that edits refuses on damage; the page shows the damaged banner)."""
    p = path(d)
    try:
        st = os.stat(p)
    except OSError:
        return None
    key = (st.st_size, st.st_mtime_ns)
    hit = _file_cache.get(p)
    if hit and hit[0] == key:
        return hit[1]
    try:
        with open(p, encoding="utf-8") as f:
            import json
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(data.get("paragraphs"), dict):
            data = None
    except (OSError, ValueError):
        data = None
    _file_cache[p] = (key, data)
    return data


def write(d, data):
    store.atomic_write_json(path(d), data)
    _file_cache.pop(path(d), None)


def override_for(d, pi, abs_audio):
    """The replacement word list of paragraph `pi` when it is still valid for the clip on disk, else None. Used by Engine.paragraph_spans."""
    data = read_quiet(d)
    rec = (data or {}).get("paragraphs", {}).get(str(pi))
    if not rec or not abs_audio:
        return None
    h = audio_hash(abs_audio)
    if not h or rec.get("audio") != h:
        return None
    try:
        return [[str(t), float(s), float(e)] for t, s, e in rec["words"]]
    except (TypeError, ValueError, KeyError):
        return None


# ------------------------------------------------------------------ cleaning
def clean_text(t):
    """One word: control and zero-width characters removed, no whitespace inside, 1..MAX_WORD characters."""
    t = _CTRL.sub("", str(t or ""))
    t = t.strip()
    return t


def split_text(t):
    t = _CTRL.sub(" ", str(t or ""))
    return [w for w in t.split() if w]


def _check_word_text(w):
    if not w:
        raise Bad("A word cannot be empty. Use Delete word to remove it.")
    if len(w) > MAX_WORD:
        raise Bad(f"A word can have at most {MAX_WORD} characters.")
    return w


# ------------------------------------------------------------------ edits on one paragraph's local list
def _num(v, what):
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise Bad(f"{what} must be a number of seconds.")
    if x != x or x in (float("inf"), float("-inf")):
        raise Bad(f"{what} must be a number of seconds.")
    return x


def edit_text(words, idx, text):
    """Replace word idx by the words in `text` (a space makes two words; the time is shared by characters). -> new list."""
    _idx(words, idx)
    parts = [_check_word_text(p) for p in split_text(text)]
    if not parts:
        raise Bad("A word cannot be empty. Use Delete word to remove it.")
    t0, s, e = words[idx]
    if len(parts) == 1:
        return words[:idx] + [[parts[0], s, e]] + words[idx + 1:], 1
    tot = sum(len(p) for p in parts)
    out, a = [], s
    for k, p in enumerate(parts):
        b = e if k == len(parts) - 1 else a + (e - s) * len(p) / tot
        out.append([p, a, b])
        a = b
    return words[:idx] + out + words[idx + 1:], len(parts)


def _idx(words, idx):
    if not isinstance(idx, int) or not 0 <= idx < len(words):
        raise Bad("That word is not there any more. Reload the page.")


def set_times(words, idx, start, end, limit):
    """Set the start and end of word idx (local seconds). The word stays between its neighbours and inside [0, limit]. -> (new list, clamped?)."""
    _idx(words, idx)
    s, e = _num(start, "Start"), _num(end, "End")
    if s < 0 or e < 0:
        raise Bad("Times cannot be negative.")
    if e <= s:
        raise Bad("The end must be after the start.")
    lo = words[idx - 1][2] if idx > 0 else 0.0
    hi = words[idx + 1][1] if idx + 1 < len(words) else limit
    cl = False
    if s < lo:
        s, cl = lo, True
    if e > hi:
        e, cl = hi, True
    if e - s < MIN_LEN:
        raise Bad("There is no room for the word between its neighbours (at least 0.02 s). Move the neighbour first.")
    out = [list(w) for w in words]
    out[idx][1], out[idx][2] = round(s, 3), round(e, 3)
    return out, cl


def nudge(words, idx, dt, limit, which="both"):
    """Move the start, the end or both of word idx by dt seconds, stopping at the neighbours. -> (new list, clamped?)."""
    _idx(words, idx)
    dt = _num(dt, "The nudge")
    t, s, e = words[idx]
    lo = words[idx - 1][2] if idx > 0 else 0.0
    hi = words[idx + 1][1] if idx + 1 < len(words) else limit
    if which == "start":
        ns, ne = min(max(s + dt, lo), e - MIN_LEN), e
    elif which == "end":
        ns, ne = s, max(min(e + dt, hi), s + MIN_LEN)
    else:
        w = e - s
        ns = min(max(s + dt, lo), max(lo, hi - w))
        ne = ns + w
        if ne > hi:
            ns, ne = max(lo, hi - w), hi
    cl = abs(((ne - e) if which == "end" else (ns - s)) - dt) > 1e-6
    out = [list(w) for w in words]
    out[idx][1], out[idx][2] = round(ns, 3), round(ne, 3)
    return out, cl


def delete(words, idx):
    _idx(words, idx)
    if len(words) == 1:
        raise Bad("A paragraph keeps at least one word. Reset the paragraph to undo your edits instead.")
    return words[:idx] + words[idx + 1:]


def merge(words, idx):
    """Join word idx with the next one (no space: 'Aque' + 'duct' -> 'Aqueduct'); times run from the first start to the second end."""
    _idx(words, idx)
    if idx + 1 >= len(words):
        raise Bad("There is no next word to merge with.")
    a, b = words[idx], words[idx + 1]
    txt = _check_word_text(a[0] + b[0])
    return words[:idx] + [[txt, a[1], b[2]]] + words[idx + 2:]


def check_list(words, limit=None):
    """Invariants of a stored list: >= 1 word, text valid, 0 <= start < end, no overlap. Raises Bad. Used before every write."""
    if not words:
        raise Bad("A paragraph keeps at least one word.")
    last = 0.0
    for t, s, e in words:
        _check_word_text(t)
        if s < -1e-9 or e - s < MIN_LEN - 1e-9:
            raise Bad("A word needs a start of 0 or more and an end after it.")
        if s < last - 1e-9:
            raise Bad("Words may not overlap.")
        last = e
    return words


# ------------------------------------------------------------------ amber (differs from the audio alignment)
_core = lambda t: re.sub(r"^[^\w']+|[^\w']+$", "", t).lower()


def diff_against(orig, cur, tol=0.005):
    """For each word of `cur`: None when it equals an aligned word (same text, start and end within `tol`), else {"d": start difference in seconds or None, "text": changed text?}.
    The reference word is the one at the same index when both lists have the same length, else the nearest aligned word with the same core text."""
    out = []
    same_len = len(orig) == len(cur)
    for j, (t, s, e) in enumerate(cur):
        if any(o[0] == t and abs(o[1] - s) <= tol and abs(o[2] - e) <= tol for o in orig):
            out.append(None)
            continue
        ref = orig[j] if same_len else None
        if ref is None:
            c = [o for o in orig if _core(o[0]) == _core(t)]
            ref = min(c, key=lambda o: abs(o[1] - s)) if c else None
        out.append({"d": round(s - ref[1], 3) if ref else None, "text": bool(ref and _core(ref[0]) != _core(t)), "ref": [ref[0], ref[1], ref[2]] if ref else None})
    return out


def accept_word(orig, cur, j):
    """Put word j of cur back to the aligner's word: its text AND times (the aligned word at the same index when the lists have the same length, else the nearest with the same core text).
    -> new list or raises Bad."""
    if len(orig) == len(cur):
        ref = orig[j]
    else:
        c = [o for o in orig if _core(o[0]) == _core(cur[j][0])]
        ref = min(c, key=lambda o: abs(o[1] - cur[j][1])) if c else None
    if ref is None:
        raise Bad("This word has no aligned original (it was split or typed new). Reset the paragraph, or set the times by hand.")
    out = [list(w) for w in cur]
    out[j] = [ref[0], ref[1], ref[2]]
    return check_list(sorted_ok(out))


def sorted_ok(words):
    """Accepting audio times for one word can overlap a neighbour that was moved: pull the neighbour apart instead of refusing (a word at its audio time wins)."""
    out = [list(w) for w in words]
    for k in range(1, len(out)):
        if out[k][1] < out[k - 1][2]:
            out[k][1] = round(out[k - 1][2], 3)
            if out[k][2] < out[k][1] + MIN_LEN:
                out[k][2] = round(out[k][1] + MIN_LEN, 3)
    return out


# ------------------------------------------------------------------ whole file
def set_paragraph(data, pi, h, words):
    data["paragraphs"][str(pi)] = {"audio": h, "words": [[w[0], round(w[1], 3), round(w[2], 3)] for w in words]}


def drop_paragraph(data, pi):
    return data["paragraphs"].pop(str(pi), None)


def add_notice(data, pi, kind, text, n=0):
    import time
    data["notices"] = ([x for x in data["notices"] if not (x.get("pi") == pi and x.get("kind") == kind)] + [{"pi": pi, "kind": kind, "text": text, "n": n, "at": int(time.time())}])[-20:]


def edit_count(raw, words):
    """How many words of a stored list differ from the aligner's words (the number the user sees as 'edits')."""
    return sum(1 for x in diff_against(raw, words) if x) if raw else len(words)


def reconcile(d, paragraphs, raws=None):
    """Drop the edits of paragraphs whose clip changed (or went away). paragraphs: [(index, abs_audio_path or None)]; raws: {index: aligner words} to count real edits.
    -> list of dropped indexes (a notice is written for each)."""
    data = read(d)
    gone = []
    cur = {str(i): p for i, p in paragraphs}
    for k in list(data["paragraphs"]):
        rec = data["paragraphs"][k]
        p = cur.get(k)
        if p is None or audio_hash(p) != rec.get("audio"):
            n = edit_count((raws or {}).get(int(k)) if k.isdigit() else None, rec.get("words") or [])
            data["paragraphs"].pop(k)
            gone.append(int(k) if k.isdigit() else k)
            add_notice(data, int(k) if k.isdigit() else -1, "remade",
                       f"Paragraph {int(k) + 1 if k.isdigit() else '?'}: its audio was remade, so your {n} word edit{'s' if n != 1 else ''} there {'were' if n != 1 else 'was'} removed. The new alignment is used.", n)
    if gone:
        write(d, data)
    return gone
