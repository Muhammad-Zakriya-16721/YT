"""Candidate ranking, applied BEFORE numbering so '3.2' means the same image after the search ends.
1. rank_candidates: order one beat's results by how many of the beat's query words appear in title / creator / date (stable: ties keep the source interleave).
2. demote_repeats: a result that shows up for 3 or more different beats (a museum's generic statue or bottle) goes to the end of the beats searched now. Beats that already have picks are never reordered.
Both add fields to the result dict (ignored by spec.Asset): matches = the query words found, demoted = True for a repeat."""
import re

STOP = frozenset("the a an of in on at and or to for from with by de la le les der die das el near".split())
MIN_BEATS = 3
_WORD = re.compile(r"[^\W_]{3,}", re.UNICODE)


def _stem(w):
    w = w.lower()
    return w[:-1] if len(w) > 3 and w.endswith("s") else w


def query_words(queries):
    """Distinct meaningful words of the queries, in order, as written (first spelling kept)."""
    seen, out = set(), []
    for q in queries:
        for w in _WORD.findall(q):
            if w.lower() not in STOP and _stem(w) not in seen:
                seen.add(_stem(w))
                out.append(w)
    return out


def matches(cand, words):
    text = " ".join(str(cand.get(k) or "") for k in ("title", "creator", "date"))
    have = {_stem(w) for w in _WORD.findall(text)}
    return [w for w in words if _stem(w) in have]


def rank_candidates(cands, queries):
    """New list, best match first; ties keep their order. Every item gets matches (list) and demoted False."""
    words = query_words(queries)
    scored = [({**c, "matches": matches(c, words), "demoted": False}) for c in cands]
    return sorted(scored, key=lambda c: -len(c["matches"]))           # sorted() is stable


def _key(c):
    return (c.get("source"), c.get("id"))


def demote_repeats(all_cands, beat_ids, pinned=(), min_beats=MIN_BEATS):
    """all_cands {beat str: [cand]} (every beat's stored results). Returns {beat str: new list} for the beats in beat_ids that changed.
    A result present in >= min_beats different beats moves to the end of each beat in beat_ids that has no pick (pinned), keeping the relative order, and is marked demoted."""
    seen = {}
    for b, lst in all_cands.items():
        for k in {_key(c) for c in lst}:
            seen.setdefault(k, set()).add(b)
    repeat = {k for k, bs in seen.items() if len(bs) >= min_beats}
    out = {}
    for b in map(str, beat_ids):
        if int(b) in set(pinned) or b not in all_cands:
            continue
        lst = all_cands[b]
        good = [{**c, "demoted": False} for c in lst if _key(c) not in repeat]
        bad = [{**c, "demoted": True} for c in lst if _key(c) in repeat]
        new = good + bad
        sig = lambda x: [(_key(c), bool(c.get("demoted"))) for c in x]
        if sig(new) != sig(lst):
            out[b] = new
    return out
