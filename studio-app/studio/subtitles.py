"""Subtitle cues from word timings, plus SRT and WebVTT writers.

Sourced rules (Netflix English timed-text guide, read 2026-11-27): 42 characters per line, maximum two lines,
adult reading speed up to 20 characters per second; break after punctuation and before conjunctions and
prepositions; do not separate a first name from a last name, an article from its noun, etc.
YouTube accepts SRT and WebVTT; SRT must be plain UTF-8 without markup.
NOT from a source (my own defaults, all configurable): min cue 0.8 s, max cue 7 s, min gap 0.04 s,
force a new cue when the speaker pauses 0.5 s or more.
"""
import re
from dataclasses import dataclass, field

ARTICLES = {"a", "an", "the", "this", "that", "these", "those", "his", "her", "its", "their", "my", "your", "our", "some", "any"}
PREPS = {"of", "to", "in", "on", "at", "by", "for", "with", "from", "into", "onto", "over", "under", "about", "after",
         "before", "between", "through", "during", "against", "among", "across", "without", "within", "toward", "towards"}
CONJ = {"and", "but", "or", "nor", "so", "yet", "because", "although", "while", "when", "where", "which", "who", "whose",
        "that", "if", "than", "as", "until", "unless", "though"}
NO_END = ARTICLES | PREPS | CONJ | {"is", "was", "were", "are", "be", "been", "had", "has", "have", "not", "no", "to"}
GOOD_BEFORE = CONJ | PREPS


@dataclass
class Word:
    text: str
    start: float
    end: float


@dataclass
class Cue:
    start: float
    end: float
    lines: list = field(default_factory=list)

    @property
    def text(self):
        return "\n".join(self.lines)

    @property
    def flat(self):
        return " ".join(self.lines)


@dataclass
class Options:
    max_chars: int = 42
    max_lines: int = 2
    max_cps: float = 20.0
    min_dur: float = 0.8
    max_dur: float = 7.0
    min_gap: float = 0.04
    break_gap: float = 0.5


def _core(w):
    return re.sub(r"^[^\w']+|[^\w']+$", "", w).lower()


_TITLES = {"mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "mt", "vs", "c", "ca", "fig", "vol", "ch", "pp", "p", "approx",
           "gen", "col", "capt", "lt", "sgt", "rev", "hon", "gov", "sen", "rep", "cf", "viz"}     # never end a sentence


def _is_sentence_end(w):
    if re.fullmatch(r"[\"'“‘(\[]*([A-Za-z]+)\.", w) and re.fullmatch(r"[\"'“‘(\[]*([A-Za-z]+)\.", w).group(1).lower() in _TITLES:
        return False
    return bool(re.search(r"[.!?…][\"'”’)\]]*$", w))


def _is_clause_end(w):
    return bool(re.search(r"[,;:—–][\"'”’)\]]*$", w)) or _is_sentence_end(w)


def _cap(w):
    c = re.sub(r"^[^\w]+", "", w)
    return bool(c) and c[0].isupper()


def _split_lines(words, o):
    """Best split of a cue's words into <= max_lines lines. Returns (lines, cost) or None if it cannot fit."""
    texts = [w for w in words]
    one = " ".join(texts)
    if len(one) <= o.max_chars:
        return [one], 0.0
    if o.max_lines < 2 or len(texts) < 2:
        return None
    best = None
    for k in range(1, len(texts)):
        a, b = " ".join(texts[:k]), " ".join(texts[k:])
        if len(a) > o.max_chars or len(b) > o.max_chars:
            continue
        cost = abs(len(a) - len(b)) * 0.15 + 6.0                   # prefer balanced lines; two lines cost a little
        last, nxt = _core(texts[k - 1]), _core(texts[k])
        if _is_clause_end(texts[k - 1]):
            cost -= 4.0
        if last in NO_END:
            cost += 25.0
        if nxt in GOOD_BEFORE:
            cost -= 3.0
        if _cap(texts[k - 1]) and _cap(texts[k]) and k - 1 > 0 and not _is_sentence_end(texts[k - 1]):
            cost += 30.0                                           # do not split a name
        if best is None or cost < best[1]:
            best = ([a, b], cost)
    return best


def _cue_cost(words, i, j, sent_start, o, times):
    seg = [w.text for w in words[i:j]]
    split = _split_lines(seg, o)
    if split is None:
        return None
    lines, cost = split
    dur = words[j - 1].end - words[i].start
    if dur > o.max_dur:
        return None
    cost += 14.0                                                   # every extra cue has a cost
    last = seg[-1]
    if not _is_sentence_end(last):
        if _core(last) in NO_END:
            cost += 50.0                                           # never end a cue on an article, preposition or conjunction
        if j < len(words) and _cap(words[j - 1].text) and _cap(words[j].text) and j - 1 > i:
            cost += 40.0
        if j < len(words) and _core(words[j].text) in GOOD_BEFORE:
            cost -= 4.0
        if _is_clause_end(last):
            cost -= 5.0
    if dur < o.min_dur and not _is_sentence_end(last):
        cost += 12.0
    return lines, cost


def _segments(words, o):
    """Hard boundaries: sentence ends and long pauses. DP runs inside each segment."""
    segs, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        nxt = words[k + 1] if k + 1 < len(words) else None
        if nxt is None or _is_sentence_end(w.text) or (nxt.start - w.end) >= o.break_gap:
            segs.append(cur)
            cur = []
    return segs


def build_cues(words, options=None):
    o = options or Options()
    cues = []
    for seg in _segments(words, o):
        n = len(seg)
        INF = float("inf")
        best = [INF] * (n + 1)
        back = [None] * (n + 1)
        best[0] = 0.0
        for j in range(1, n + 1):
            for i in range(max(0, j - 30), j):
                if best[i] == INF:
                    continue
                c = _cue_cost(seg, i, j, i == 0, o, None)
                if c is None:
                    continue
                if best[i] + c[1] < best[j]:
                    best[j] = best[i] + c[1]
                    back[j] = (i, c[0])
        if best[n] == INF:                                         # a single huge word: emit it alone rather than lose it
            for w in seg:
                cues.append(Cue(w.start, w.end, [w.text]))
            continue
        j, chosen = n, []
        while j > 0:
            i, lines = back[j]
            chosen.append((i, j, lines))
            j = i
        for i, j, lines in reversed(chosen):
            cues.append(Cue(seg[i].start, seg[j - 1].end, lines))
    return _retime(cues, o)


def _retime(cues, o):
    """Lengthen cues that are too short or too fast into the silence after them, never overlapping the next cue."""
    for k, c in enumerate(cues):
        limit = (cues[k + 1].start - o.min_gap) if k + 1 < len(cues) else c.end + 2.0
        chars = len(c.flat)
        want = max(o.min_dur, chars / o.max_cps) if o.max_cps else o.min_dur
        target_end = c.start + min(want, o.max_dur)
        if target_end > c.end:
            c.end = max(c.end, min(target_end, limit))
        if c.end <= c.start:
            c.end = c.start + 0.1
        if k + 1 < len(cues) and c.end > cues[k + 1].start - o.min_gap:
            c.end = max(c.start + 0.05, cues[k + 1].start - o.min_gap)
            if c.end > cues[k + 1].start - o.min_gap:                     # two cues start almost together: the next one starts a hair later instead of overlapping
                cues[k + 1].start = min(c.end + o.min_gap, cues[k + 1].end - 0.05)
    return cues


def validate_cues(cues, options=None):
    """Problems the UI can show. Returns a list of (cue_number, message)."""
    o = options or Options()
    out = []
    for k, c in enumerate(cues, 1):
        if len(c.lines) > o.max_lines:
            out.append((k, f"{len(c.lines)} lines"))
        for ln in c.lines:
            if len(ln) > o.max_chars:
                out.append((k, f"line of {len(ln)} characters"))
        d = c.end - c.start
        if d <= 0:
            out.append((k, "zero or negative duration"))
        elif len(c.flat) / d > o.max_cps + 1e-6:
            out.append((k, f"{len(c.flat) / d:.1f} characters per second"))
        if d > o.max_dur + 1e-6:
            out.append((k, f"{d:.1f} s long"))
        if k < len(cues) and c.end > cues[k].start + 1e-9:
            out.append((k, "overlaps the next cue"))
    return out


def _ts(t, sep):
    ms = int(round(max(t, 0.0) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def to_srt(cues):
    """Plain UTF-8 SRT, numbered from 1, comma before milliseconds, no markup."""
    blocks = []
    for k, c in enumerate(cues, 1):
        text = c.text.replace("-->", "- >")
        blocks.append(f"{k}\n{_ts(c.start, ',')} --> {_ts(c.end, ',')}\n{text}\n")
    return "\n".join(blocks)


def to_vtt(cues):
    """WebVTT: 'WEBVTT' header, period before milliseconds, & and < escaped."""
    def esc(s):
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("-->", "- >")
    blocks = ["WEBVTT\n"]
    for c in cues:
        blocks.append(f"{_ts(c.start, '.')} --> {_ts(c.end, '.')}\n{esc(c.text)}\n")
    return "\n".join(blocks)
