import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio.align import *

VOCAB = {"<pad>": 0, "<s>": 1, "</s>": 2, "<unk>": 3, "|": 4}
for i, ch in enumerate("ETAONIHSRDLUMWCFGYPBVK'XJQZ"):
    VOCAB[ch] = 5 + i

def synth(words, fpc=3, gap=2, lead=6, tail=6, noise=0.3, seed=0, stride=0.02):
    """Fake CTC output for `words`: returns (log_probs, truth[(word,start_s,end_s)])."""
    rng = np.random.default_rng(seed)
    labels, truth = [0] * lead, []
    for wi, w in enumerate(words):
        if wi:
            labels += [VOCAB["|"]] * gap
        first = len(labels)
        prev = None
        for ch in w.upper():
            if ch == prev:
                labels.append(0)                        # CTC needs a blank between repeated letters
            labels += [VOCAB[ch]] * fpc
            prev = ch
        truth.append((w, first * stride, len(labels) * stride))
    labels += [0] * tail
    T, V = len(labels), len(VOCAB)
    logits = rng.normal(0, noise, (T, V))
    logits[np.arange(T), labels] += 6.0
    lp = logits - np.log(np.exp(logits).sum(axis=1, keepdims=True))
    return lp, truth

def close(a, b, tol): return abs(a - b) <= tol

# 1) recovers known timings within one frame (20 ms), including repeated letters ("hello" has "ll")
words = ["hello", "world", "it's", "a", "small", "caravan"]
lp, truth = synth(words)
res = align_words(lp, words, VOCAB)
for r, (w, s, e) in zip(res, truth):
    assert r.word == w
    assert close(r.start, s, 0.041) and close(r.end, e, 0.041), (w, r.start, r.end, s, e)
    assert r.confidence > 0.8, (w, r.confidence)
# 2) offset shifts everything exactly
res2 = align_words(lp, words, VOCAB, offset=10.0)
assert all(close(a.start, b.start + 10.0, 1e-9) for a, b in zip(res2, res))
# 3) order is monotonic and non-overlapping after enforce_order
enforce_order(res)
assert all(res[i].end <= res[i + 1].start + 1e-9 for i in range(len(res) - 1))
# 4) a word with no known characters (a digit string) gets an interpolated time between neighbours, confidence 0
w2 = ["rome", "123", "fell"]
lp2, _ = synth(["rome", "fell"])
r2 = align_words(lp2, w2, VOCAB)
assert r2[1].confidence == 0.0 and r2[0].end <= r2[1].start + 1e-9 and r2[1].end <= r2[2].start + 1e-9, r2
# 5) audio too short for the text raises a clear error
try:
    align_words(lp[:10], words, VOCAB); raise SystemExit("expected AlignmentError")
except AlignmentError as e:
    assert "too short" in str(e)
# 6) mismatched speech scores lower confidence than matching speech (this is what lets us flag a bad take)
lp3, _ = synth(["rome", "fell", "in", "four", "seventy", "six"])
good = align_words(lp3, ["rome", "fell", "in", "four", "seventy", "six"], VOCAB)
bad = align_words(lp3, ["rome", "fell", "in", "forty", "seven", "sax"], VOCAB)
mg = np.mean([w.confidence for w in good]); mb = np.mean([w.confidence for w in bad])
assert mg > 0.8 and mb < mg - 0.1, (mg, mb)
# 7) robust to emission noise, and long inputs run fast enough (60 s of speech, 150 words)
import time
long_words = (["caravans", "crossed", "the", "desert", "following", "oases", "rivers"] * 22)[:150]
lp4, truth4 = synth(long_words, fpc=2, noise=0.8, seed=3)
t0 = time.time(); r4 = align_words(lp4, long_words, VOCAB); dt = time.time() - t0
err = max(abs(r.start - t[1]) for r, t in zip(r4, truth4))
assert err < 0.08 and dt < 10, (err, dt)
print(f"align tests passed (max error {err*1000:.0f} ms on noisy 150 words; {lp4.shape[0]} frames in {dt:.2f}s)")

# 8) "peaky" emissions like real CTC models: one frame per letter, random blank frames between letters
def synth_peaky(words, seed=1, stride=0.02):
    rng = np.random.default_rng(seed); labels, truth = [0] * 5, []
    for wi, w in enumerate(words):
        if wi: labels += [0] * int(rng.integers(1, 4)) + [VOCAB["|"]] + [0] * int(rng.integers(1, 3))
        first = None
        for ci, ch in enumerate(w.upper()):
            if ci: labels += [0] * int(rng.integers(1, 3))
            if first is None: first = len(labels)
            labels.append(VOCAB[ch])
        truth.append((w, first * stride, len(labels) * stride))
    labels += [0] * 5
    T, V = len(labels), len(VOCAB); logits = rng.normal(0, 0.3, (T, V)); logits[np.arange(T), labels] += 7.0
    return logits - np.log(np.exp(logits).sum(axis=1, keepdims=True)), truth
pw = ["the", "han", "court", "wanted", "those", "horses", "badly"]
lpp, tp = synth_peaky(pw)
rp = align_words(lpp, pw, VOCAB)
assert all(close(r.start, t[1], 0.041) and close(r.end, t[2], 0.041) for r, t in zip(rp, tp)), [(r.word, r.start, t[1], r.end, t[2]) for r, t in zip(rp, tp)]
print("peaky-emission alignment passed")
