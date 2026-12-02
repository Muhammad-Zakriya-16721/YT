"""Beats: 1-2 sentences of narration, the unit an AI chooses a visual for. Pure functions of the script text (no audio needed)."""
import hashlib
from dataclasses import dataclass

from .. import splitter, textprep, timeline

CPS = 13.6        # characters per second of speech (project measurement, one voice)
MIN_S = 2.5       # a sentence shorter than this joins its neighbour
MAX_ANCHOR = 6    # words in a starts_at phrase before it is extended


@dataclass
class Beat:
    id: int          # 1..N in current order (not persistent in slice 1)
    paragraph: int   # 1-based
    text: str        # narration, pause markers removed
    sha: str         # 8 hex of the normalised aligned words: changes only when the spoken words change
    tok0: int        # aligned tokens before this beat in its paragraph = index of its first word in the stored word list
    n_tok: int       # aligned tokens in this beat
    est_s: float


def _clean(s):
    return " ".join(textprep._PAUSE.sub(" ", s).split())


def _toks(text, pron):
    """Aligned tokens as tuples of align words (tokens without align are merged into the previous word, see jobs.py)."""
    return [tuple(t.align) for p in textprep.prepare_paragraph(text, pron) for t in p.tokens if t.align]


def words_of(text, pron=None):
    """The paragraph's stored word list without timings: [[display, 0.0, 0.0], ...], built exactly like jobs.Engine._subs_stage."""
    disp = []
    for p in textprep.prepare_paragraph(text, pron):
        for t in p.tokens:
            if t.align:
                disp.append([t.display, 0.0, 0.0])
            elif disp:
                disp[-1][0] += " " + t.display
    return disp


def _groups(text, pron):
    """[[sentence, ...], ...] one list per beat; falls back to the whole paragraph when sentence-wise tokens do not add up."""
    sents = []
    for s in splitter.sentences(text):                                  # a sentence with no spoken word (a lone pause marker, "12:30.") joins its neighbour
        if _toks(s, pron):
            sents.append(s)
        elif sents:
            sents[-1] += " " + s
        else:
            sents.append(s)
    if len(sents) > 1 and not _toks(sents[0], pron):
        sents[1] = sents[0] + " " + sents[1]
        del sents[0]
    est = [len(_clean(s)) / CPS for s in sents]
    groups, i = [], 0
    while i < len(sents):
        if est[i] < MIN_S and i + 1 < len(sents):
            groups.append([sents[i], sents[i + 1]]); i += 2
        elif est[i] < MIN_S and groups and len(groups[-1]) == 1:
            groups[-1].append(sents[i]); i += 1
        else:
            groups.append([sents[i]]); i += 1
    whole = _toks(text, pron)
    if sum((_toks(" ".join(g), pron) for g in groups), []) != whole:
        return [[text]]
    return groups


def split_beats(paragraph_texts, pron=None):
    out = []
    for pi, text in enumerate(paragraph_texts, 1):
        tok0 = 0
        for g in _groups(text, pron):
            joined = " ".join(g)
            toks = _toks(joined, pron)
            t = _clean(joined)
            out.append(Beat(len(out) + 1, pi, t, hashlib.sha1(" ".join(w for tk in toks for w in tk).encode()).hexdigest()[:8],
                            tok0, len(toks), round(len(t) / CPS, 1)))
            tok0 += len(toks)
    return out


def anchor_at(words, idx, after=0):
    """(phrase, idx) so that timeline.find_phrase(words, phrase, after) returns exactly idx: the first <=6 display words from idx, extended until unique.
    A word that normalises to nothing (e.g. '&') cannot be matched, so idx moves to the next word. (None, None) when no phrase works."""
    while idx < len(words) and not timeline._norm(words[idx][0]):
        idx += 1
    rest = len(words) - idx
    for k in range(min(MAX_ANCHOR, rest), rest + 1):
        phrase = " ".join(w[0] for w in words[idx:idx + k])
        if k and timeline.find_phrase(words, phrase, after) == idx:
            return phrase, idx
    return None, None


def anchor(beat, words, prev_idx=0):
    """starts_at phrase for this beat, searched from prev_idx like timeline.resolve does; None if it cannot be placed."""
    return anchor_at(words, beat.tok0, prev_idx)[0]


def table(beats):
    """Plain text an AI copies beat numbers and shas from."""
    return "\n".join(["id | paragraph | sha | est_s | text"] + [f"{b.id} | {b.paragraph} | {b.sha} | {b.est_s} | {b.text}" for b in beats])
