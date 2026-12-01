"""Regression tests for bugs found by the independent code review (2026-11-29). Each fails without its fix."""
import sys, os, tempfile, threading; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import store, audio, textprep, subtitles, splitter, adapters
from studio.jobs import Engine
from studio.align import WordTime, AlignmentError

class TTS:
    def __init__(s): s.calls = []; s.before = None
    def __call__(s, text, steps, cfg, seed, on_iter, cancel):
        s.calls.append(text)
        if s.before: s.before(len(s.calls))
        n = int(24000 * len(text) / 13); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def al(path, words): return [WordTime(w, 0.2 + 0.3 * i, 0.45 + 0.3 * i, .9) for i, w in enumerate(words)]
def mk(texts, tts=None, aligner=al):
    p = store.new_project("H", 1, "T", texts, "v", settings={"steps": 10, "pause": 0.6}); d = tempfile.mkdtemp()
    return Engine(p, d, tts or TTS(), None, aligner), d

# 1) text edited while its paragraph is generating: the old audio is discarded and the new text is generated
t = TTS(); e, d = mk(["Alpha beta gamma."], t)
t.before = lambda n: e.update_text(0, "Completely different text now.") if n == 1 else None
e.start(); e.join()
assert t.calls == ["Alpha beta gamma.", "Completely different text now."] and e.state == "done", (t.calls, e.state)
# 2) leading pause is kept; a marker-only paragraph is silence, not a crash
e, d = mk(["[pause 2s] Hello there."]); e.start(); e.join()
assert abs(e.p["paragraphs"][0]["duration"] - (2.0 + len("Hello there.") / 13)) < 0.02
e, d = mk(["[pause 2s]", "Next."]); e.start(); e.join()
assert e.state == "done" and abs(e.p["paragraphs"][0]["duration"] - 2.0) < 0.01, (e.state, e.error)
# 3) a paragraph with nothing to align, or one that fails to align, does not stop the episode
def al_bad(path, words):
    if words == ["bad"]: raise AlignmentError("boom")
    return al(path, words)
e, d = mk(["Fine words here.", "12:30", "bad"], aligner=al_bad); e.start(); e.join()
sn = e.snapshot()
assert e.state == "done" and os.path.exists(os.path.join(d, "episode.wav")), (e.state, e.error)
assert [p["subs"] for p in sn["paragraphs"]] == ["done", "done", "failed"], sn["paragraphs"]
# 4) edits made while idle reach disk
e, d = mk(["Hello world."]); e.update_text(0, "Changed text."); e.set_flag(0, "check", False)
on_disk = store.load_project(os.path.join(d, "project.json"))["paragraphs"][0]
assert on_disk["text"] == "Changed text." and on_disk["flags"]["check"] is False
# 5) redo audio uses a new seed
q = e.p["paragraphs"][0]; before = q.get("seed") or 1000; e.redo(0, "audio"); assert q["seed"] != before
# 6) progress uses spoken characters: "1453" is 20 spoken chars, not 4
e, d = mk(["In 1453 the city fell.", "In the year x the city fell."])
assert e._expected_audio(e.p["paragraphs"][0]) > e._expected_audio(e.p["paragraphs"][1]) - 0.5
e, d = mk(["Hello there."]); a0 = e._expected_audio(e.p["paragraphs"][0]); e.update_text(0, "[pause 3s] Hello there."); assert abs(e._expected_audio(e.p["paragraphs"][0]) - a0 - 3.0) < 1e-6
# text prep
sp = lambda x: " ".join(p.tts_text for p in textprep.prepare_paragraph(x))
assert sp("Louis XIV and Henry VIII's court") == "Louis the fourteenth and Henry the eighth's court"
assert sp("World War II began") == "World War two began" and sp("I saw X and MIX") == "I saw X and MIX"
assert sp("(c. 500) and etc.), then") == "(circa five hundred) and et cetera), then"
assert sp("Fleet St. is near St. Paul's") == "Fleet Street is near Saint Paul's"
assert sp("in 250 ships, after 120 days") == "in two hundred fifty ships, after one hundred twenty days"
assert sp("between 500—450 BCE") == "between five hundred to four fifty B C E"
assert sp("a 1,000-year empire and a 21-year-old sultan") == "a one thousand-year empire and a twenty-one-year-old sultan"
assert textprep.int_to_words(10 ** 13).startswith("one zero") and sp("[pause .5] Hi") == "Hi" and textprep.lead_pause("[pause .5] Hi") == 0.5
al_words = lambda x: [w for p in textprep.prepare_paragraph(x) for w in p.align_words]
assert al_words("Nāgārjuna don’t Ægyptus Dvořák") == ["nagarjuna", "don't", "aegyptus", "dvorak"]
# subtitles never break after a title abbreviation; splitter does not cut after "p."
ws = [subtitles.Word(t, 0.4 * i, 0.4 * i + 0.35) for i, t in enumerate("He met Dr. Smith near Mt. Etna today at noon.".split())]
cues = subtitles.build_cues(ws, subtitles.Options())
ends = [c.lines[-1].split()[-1] for c in cues]
assert "Dr." not in ends and "Mt." not in ends, ends
assert splitter.sentences("See p. 5. Then he left.") == ["See p. 5.", "Then he left."]
# audio safety
try: audio.write_wav(os.path.join(tempfile.mkdtemp(), "x.wav"), np.array([0.1, np.nan]), 24000); raise SystemExit("NaN accepted")
except ValueError: pass
assert store.slug("日本語") not in ("", "voice") and store.slug("日本語") == store.slug("日本語") and store.slug("Ægyptus") == "AEgyptus" and store.slug("!!!") == ""
# adapter: 2-D output squeezed, empty output rejected
import types
loop = types.SimpleNamespace(tqdm=lambda it, *a, **k: it)
class M2:
    tts_model = types.SimpleNamespace(sample_rate=48000)
    def __init__(s, out): s.out = out
    def generate(s, **kw): return s.out
x, _ = adapters.make_voxcpm_tts(M2(np.zeros((1, 100))), "r.wav", loop_module=loop)("a", 10, 2.0, 1, lambda n: None, lambda: False); assert x.shape == (100,)
try: adapters.make_voxcpm_tts(M2(np.zeros(0)), "r.wav", loop_module=loop)("a", 10, 2.0, 1, lambda n: None, lambda: False); raise SystemExit("empty accepted")
except ValueError: pass
# default chunk size is the tested 380 and chunks never exceed it when sentences allow
t = TTS(); e, d = mk([("In the second century the Han court sent an envoy west. " * 12).strip()], t); e.start(); e.join()
assert store.DEFAULT_MAX_CHUNK_CHARS == 380 and len(t.calls) >= 2 and all(len(c) <= 380 for c in t.calls), [len(c) for c in t.calls]
print("review-fix regression tests passed")
