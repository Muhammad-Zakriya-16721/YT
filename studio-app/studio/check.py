"""Compare what a speech model heard with the script, without false alarms.

Both sides are put through the same text preparation (numbers, BCE/CE, pronunciation list) so "BCE" heard by Whisper
matches "B C E" in our spoken form. Differences are split into:
- hard: different words (a real miss, a skipped or invented phrase) -> the paragraph gets a warning
- soft: spelling variants of the same sound, typically names ("Fergana" vs "Ferghana") -> listed as notes, not a warning
"""
import difflib
import re

from . import align, textprep

SOFT_RATIO = 0.8

# ---- numbers: "fifteen hundred", "one thousand five hundred" and "1,500" are the same number said differently, not an error
_U = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_T = {w: 10 * i for i, w in enumerate("_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()) if w != "_"}
_SCALE = {"thousand": 1000, "million": 10 ** 6, "billion": 10 ** 9}
NUMWORDS = set(_U) | set(_T) | set(_SCALE) | {"hundred", "oh"}


def _below100(ws):
    if len(ws) == 1 and (ws[0] in _U or ws[0] in _T):
        return _U.get(ws[0], _T.get(ws[0]))
    if len(ws) == 2 and ws[0] in _T and ws[1] in _U and 0 < _U[ws[1]] < 10:
        return _T[ws[0]] + _U[ws[1]]
    return None


def _below1000(ws):
    if "hundred" in ws:
        i = ws.index("hundred"); a = _below100(ws[:i]); rest = ws[i + 1:]
        b = 0 if not rest else _below100(rest)
        return None if a is None or b is None or a == 0 else a * 100 + b
    return _below100(ws)


def _cardinal(ws):
    for name, mult in (("billion", 10 ** 9), ("million", 10 ** 6), ("thousand", 1000)):
        if name in ws:
            i = ws.index(name); hi = _cardinal(ws[:i]); rest = ws[i + 1:]; lo = 0 if not rest else _cardinal(rest)
            return None if hi is None or lo is None else hi * mult + lo
    return _below1000(ws) if ws else None


def number_values(ws):
    """All integers a run of spoken number words can mean: as a plain number, or read as a year ("nineteen fifty three" = 1953)."""
    vals = set()
    c = _cardinal(list(ws))
    if c is not None:
        vals.add(c)
    for k in range(1, len(ws)):
        a = _below100(list(ws[:k]))
        rest = list(ws[k:])
        b = _below100(rest[1:]) if rest[:1] == ["oh"] and len(rest) == 2 else _below100(rest)
        if a is not None and b is not None and a > 0:
            vals.add(a * 100 + b)
    return vals


def _same_number(expected, heard, a0, a1, b0, b1):
    """True if the differing stretch is the same number read two ways. Neighbouring equal number words (the 'hundred' in
    'fifteen hundred' vs 'one thousand five hundred') are pulled into the comparison first."""
    while a0 > 0 and b0 > 0 and expected[a0 - 1] in NUMWORDS and heard[b0 - 1] in NUMWORDS:
        a0 -= 1; b0 -= 1
    while a1 < len(expected) and b1 < len(heard) and expected[a1] in NUMWORDS and heard[b1] in NUMWORDS:
        a1 += 1; b1 += 1
    e, h = expected[a0:a1], heard[b0:b1]
    if not e or not h or not all(w in NUMWORDS for w in e + h):
        return False
    return bool(number_values(e) & number_values(h))


def heard_words(text, pronunciations=None):
    toks = textprep.prepare_text(text, pronunciations)
    return [w for t in toks for w in t.align]


def compare(expected_words, heard_text, pronunciations=None, soft_ratio=SOFT_RATIO):
    heard = heard_words(heard_text, pronunciations)
    sm = difflib.SequenceMatcher(a=expected_words, b=heard, autojunk=False)
    hard, soft = [], []
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag == "equal":
            continue
        if _same_number(expected_words, heard, a0, a1, b0, b1):
            continue
        e, h = " ".join(expected_words[a0:a1]), " ".join(heard[b0:b1])
        close = bool(e) and bool(h) and difflib.SequenceMatcher(None, e.replace(" ", ""), h.replace(" ", "")).ratio() >= soft_ratio
        (soft if close else hard).append([e, h])
    return {"ok": not hard, "ratio": round(sm.ratio(), 4), "hard": hard, "soft": soft}
