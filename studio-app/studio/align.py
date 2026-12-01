"""CTC forced alignment of a KNOWN script to speech-model output (numpy only).

Input: log-probabilities from a character CTC model (for example wav2vec2-base-960h, one row per 20 ms frame)
and the words the audio was generated from. Output: start/end seconds per word and a confidence score.

Why our own: torchaudio's forced_align is documented as maintenance-phase and batch-size-1 only, and the popular
alignment packages bring install and licence risk on Colab. The algorithm is small and testable on CPU.
The model's vocabulary is read from the model at run time (never hard-coded here).
"""
import re
from dataclasses import dataclass

import numpy as np

from .textprep import fold

NEG = -1e30


class AlignmentError(Exception):
    pass


@dataclass
class WordTime:
    word: str
    start: float | None
    end: float | None
    confidence: float = 0.0      # mean probability of the word's characters on its frames, 0..1


def ctc_viterbi(log_probs, tokens, blank=0):
    """Best CTC path. Returns an array of length T holding the extended-state index per frame
    (odd state 2k+1 = token k, even state = blank)."""
    lp = np.asarray(log_probs, dtype=np.float64)
    T = lp.shape[0]
    L = len(tokens)
    if L == 0:
        raise AlignmentError("no tokens to align")
    S = 2 * L + 1
    ext = np.full(S, blank, dtype=np.int64)
    ext[1::2] = tokens
    repeats = sum(1 for k in range(1, L) if tokens[k] == tokens[k - 1])
    if T < L + repeats:
        raise AlignmentError(f"audio too short: {T} frames for {L} tokens ({repeats} repeats need blanks)")
    em = lp[:, ext]                                  # (T, S) emission score per state
    dp = np.full((T, S), NEG)
    bp = np.zeros((T, S), dtype=np.int8)
    dp[0, 0] = em[0, 0]
    dp[0, 1] = em[0, 1]
    can_skip = np.zeros(S, dtype=bool)               # s-2 -> s allowed for token states whose label differs from s-2
    for s in range(3, S, 2):
        can_skip[s] = ext[s] != ext[s - 2]
    for t in range(1, T):
        prev = dp[t - 1]
        stay = prev
        step = np.concatenate(([NEG], prev[:-1]))
        skip = np.concatenate(([NEG, NEG], prev[:-2]))
        skip = np.where(can_skip, skip, NEG)
        stack = np.stack((stay, step, skip))
        choice = stack.argmax(axis=0)
        dp[t] = stack[choice, np.arange(S)] + em[t]
        bp[t] = choice
    s = S - 1 if dp[T - 1, S - 1] >= dp[T - 1, S - 2] else S - 2
    if dp[T - 1, s] <= NEG / 2:
        raise AlignmentError("no valid path (audio does not fit the text)")
    path = np.empty(T, dtype=np.int64)
    for t in range(T - 1, -1, -1):
        path[t] = s
        s -= int(bp[t, s])
    return path


def _word_tokens(word, vocab):
    ids = []
    for ch in word.upper():
        if ch in vocab:
            ids.append(vocab[ch])
    return ids


def align_words(log_probs, words, vocab, stride=0.02, offset=0.0, blank=None, delimiter="|"):
    """Align lowercase `words` to `log_probs`. Words with no usable characters get interpolated times (confidence 0).
    `vocab` maps token string -> id (take it from the model's tokenizer). `blank` defaults to the id of '<pad>'."""
    lp = np.asarray(log_probs, dtype=np.float64)
    if blank is None:
        blank = vocab.get("<pad>", 0)
    delim_id = vocab.get(delimiter)
    flat, owner = [], []                                # token ids, and which word each belongs to (-1 = delimiter)
    usable = []
    for wi, w in enumerate(words):
        ids = _word_tokens(w, vocab)
        if not ids:
            usable.append(False)
            continue
        usable.append(True)
        if flat and delim_id is not None:
            flat.append(delim_id)
            owner.append(-1)
        flat.extend(ids)
        owner.extend([wi] * len(ids))
    if not flat:
        raise AlignmentError("none of the words contain characters the model knows")
    path = ctc_viterbi(lp, flat, blank)
    starts, ends, probs = {}, {}, {}
    for t, s in enumerate(path):
        if s % 2 == 1:
            k = (s - 1) // 2
            wi = owner[k]
            if wi >= 0:
                starts.setdefault(wi, t)
                ends[wi] = t + 1
                probs.setdefault(wi, []).append(float(np.exp(lp[t, flat[k]])))
    result = []
    for wi, w in enumerate(words):
        if wi in starts:
            result.append(WordTime(w, offset + starts[wi] * stride, offset + ends[wi] * stride, float(np.mean(probs[wi]))))
        else:
            result.append(WordTime(w, None, None, 0.0))
    return _fill_gaps(result)


def _fill_gaps(words):
    """Words the model could not align get a time slice between their neighbours."""
    n = len(words)
    i = 0
    while i < n:
        if words[i].start is None:
            j = i
            while j < n and words[j].start is None:
                j += 1
            left = words[i - 1].end if i > 0 else (words[j].start if j < n else 0.0)
            right = words[j].start if j < n else left
            span = max(right - left, 0.0)
            for k in range(i, j):
                a = left + span * (k - i) / (j - i)
                b = left + span * (k - i + 1) / (j - i)
                words[k].start, words[k].end = a, b
            i = j
        else:
            i += 1
    return words


def enforce_order(words, min_len=0.02):
    """Make sure times never run backwards or overlap, without moving anything by more than the overlap."""
    last_end = 0.0
    for w in words:
        if w.start < last_end:
            w.start = last_end
        if w.end < w.start + min_len:
            w.end = w.start + min_len
        last_end = w.end
    return words


def shift(words, seconds):
    for w in words:
        w.start += seconds
        w.end += seconds
    return words


def normalize_script_words(text):
    """Lowercase words with only letters and apostrophes, for matching what a model heard against the script."""
    return [w for w in re.sub(r"[^a-z' ]", " ", fold(text).lower().replace("-", " ")).split() if w]
