import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio.subtitles import *

def mk(text, start=1.0, per=0.32, gaps=None):
    """Words at a steady pace; gaps = {index_after_which: seconds_of_silence}."""
    out, t = [], start
    for i, w in enumerate(text.split()):
        out.append(Word(w, t, t + per * 0.85))
        t += per + (gaps or {}).get(i, 0)
    return out

o = Options()
# 1) short sentence = one cue, one line
c = build_cues(mk("Caravans did not cross the desert."))
assert len(c) == 1 and c[0].lines == ["Caravans did not cross the desert."], c
# 2) every word survives, in order, whatever the segmentation
s = ("In the second century BCE, a Chinese envoy named Zhang Qian rode west into lands no emperor had ever mapped. "
     "He was captured twice, and he returned thirteen years later with news of cities, horses and a kingdom called Ferghana. "
     "The Han court wanted those horses badly enough to go to war for them, and silk became the currency of that ambition.")
ws = mk(s)
cues = build_cues(ws)
assert " ".join(x.flat for x in cues).split() == s.split(), "words lost or reordered"
# 3) limits respected
assert validate_cues(cues, o) == [], validate_cues(cues, o)
assert all(len(l) <= 42 for x in cues for l in x.lines) and all(len(x.lines) <= 2 for x in cues)
# 4) never ends a cue or a line on an article/preposition/conjunction (unless the sentence ends there)
def bad_end(t): return _core(t.split()[-1]) in NO_END and not _is_sentence_end(t.split()[-1])
from studio.subtitles import _core, _is_sentence_end
assert not any(bad_end(l) for x in cues for l in x.lines), [x.lines for x in cues]
# 5) proper names are not split across lines or cues
names = build_cues(mk("Then the envoy Zhang Qian rode west into lands no emperor had ever mapped before him."))
assert not any(l.endswith("Zhang") or l.startswith("Qian") for x in names for l in x.lines), [x.lines for x in names]
# 6) sentence ends are cue boundaries
two = build_cues(mk("Rome fell. Constantinople survived for another thousand years."))
assert len(two) == 2 and two[0].lines == ["Rome fell."]
# 7) a pause of 0.5 s or more forces a new cue even mid-sentence
paused = build_cues(mk("The caravan stopped at the oasis and rested", gaps={3: 0.9}))
assert len(paused) == 2, [x.lines for x in paused]
# 8) timing: no overlaps, positive durations, min duration honoured when the silence after allows it
short = build_cues(mk("Yes.", per=0.2) + mk("The long answer is that nobody really knows what happened there.", start=6.0))
assert short[0].end - short[0].start >= o.min_dur - 1e-9 and short[0].end <= short[1].start, short[0]
assert all(a.end <= b.start for a, b in zip(short, short[1:]))
# 9) fast speech: cue is lengthened to meet reading speed when possible; a dense cue with no room is reported, not hidden
fast = build_cues(mk("Thirteen years later he returned home.", per=0.12))
assert fast[0].end - fast[0].start >= len(fast[0].flat) / 20.0 - 1e-6
jam = [Cue(0.0, 0.5, ["x" * 38]), Cue(0.54, 1.0, ["y"])]
assert any("characters per second" in m for _, m in validate_cues(jam, o))
# 10) writers
cs = [Cue(1.5, 3.25, ["Hello & <welcome>", "to the studio."]), Cue(3661.001, 3663.9, ["Late cue."])]
assert to_srt(cs) == ("1\n00:00:01,500 --> 00:00:03,250\nHello & <welcome>\nto the studio.\n\n"
                      "2\n01:01:01,001 --> 01:01:03,900\nLate cue.\n"), repr(to_srt(cs))
assert to_vtt(cs) == ("WEBVTT\n\n00:00:01.500 --> 00:00:03.250\nHello &amp; &lt;welcome&gt;\nto the studio.\n\n"
                      "01:01:01.001 --> 01:01:03.900\nLate cue.\n"), repr(to_vtt(cs))
assert "-->" not in to_srt([Cue(0, 1, ["a --> b"])]).split("\n")[2]
assert to_srt(cs).encode("utf-8")                                      # plain UTF-8
# 11) a very long unbreakable word is kept, not dropped
huge = build_cues([Word("x" * 80, 0, 2), Word("ok.", 2.1, 2.5)])
assert "x" * 80 in " ".join(c.flat for c in huge)
# 12) other options: 32 characters per line gives more cues than 60
a = build_cues(mk(s), Options(max_chars=32)); b = build_cues(mk(s), Options(max_chars=60))
assert len(a) > len(b) and validate_cues(a, Options(max_chars=32)) == [] and validate_cues(b, Options(max_chars=60)) == []
print(f"subtitle tests passed ({len(cues)} cues for the sample; 32-char gives {len(a)}, 60-char gives {len(b)})")
for x in cues[:6]: print("   ", x.lines)

# --- audit: two words 20 ms apart used to give overlapping cues (a short first word right before a new cue)
cs = build_cues([Word("No.", 0.40, 0.42), Word("Never", 0.42, 0.9), Word("again.", 0.95, 1.4)])
assert not [m for _, m in validate_cues(cs) if "overlaps" in m], (validate_cues(cs), [(c.start, c.end) for c in cs])
assert all(c.end > c.start for c in cs) and " ".join(c.flat for c in cs).split() == ["No.", "Never", "again."]
print("subtitle overlap fix ok")
