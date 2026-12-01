import sys, os, tempfile, types; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import audio, voices, store
sr = 24000; t = np.arange(sr * 8) / sr
clip = os.path.join(tempfile.mkdtemp(), "mine.wav"); audio.write_wav(clip, (0.3 * np.sin(2 * np.pi * 120 * t * (1 + 0.03 * np.sin(t)))).astype(np.float32), sr)
root = tempfile.mkdtemp()
try: voices.save_voice(root, "Narrator", clip, consent_note=" "); raise SystemExit("consent not enforced")
except ValueError: pass
try: voices.save_voice(root, "!!!", clip, consent_note="mine"); raise SystemExit("empty name accepted")
except ValueError: pass
v = voices.save_voice(root, "My Narrator", clip, prompt_text="In 1453 a 21-year-old sultan came.", consent_note="my own voice")
assert v["id"] == "My_Narrator" and os.path.exists(os.path.join(root, "voices", "My_Narrator", "ref.wav"))
lv = voices.load_voice(root, "My_Narrator")
assert lv["needs_transcript"] is True, "transcript must be confirmed before it counts"
sig0 = voices.signature(lv)
lv = voices.set_transcript(root, "My_Narrator", "In 1453 a 21-year-old sultan came.", True)
assert lv["needs_transcript"] is False and lv["profile"]["f0_med"] and abs(lv["profile"]["f0_med"] - 120) < 15
assert voices.signature(lv) == sig0, "same clip + same words = same signature"
lv = voices.set_transcript(root, "My_Narrator", "Different words entirely.", True)
assert voices.signature(lv) != sig0
assert [x["id"] for x in voices.list_voices(root)] == ["My_Narrator"]
# make_tts passes the transcript only when confirmed (spoken form is produced by the adapter)
seen = {}
class M:
    tts_model = types.SimpleNamespace(sample_rate=48000)
    def generate(s, **kw): seen.update(kw); return np.zeros(480, dtype=np.float32)
loop = types.SimpleNamespace(tqdm=lambda it, *a, **k: it)
voices.make_tts(M(), lv, loop_module=loop)("hi", 10, 2.0, 1, lambda n: None, lambda: False)
assert seen["prompt_text"] == "Different words entirely." and seen["prompt_wav_path"].endswith("ref.wav")
seen.clear(); un = dict(lv, needs_transcript=True)
try: voices.make_tts(M(), un, loop_module=loop); raise SystemExit("unconfirmed transcript must be refused")
except ValueError: pass
voices.make_tts(M(), un, allow_unconfirmed=True, loop_module=loop)("hi", 10, 2.0, 1, lambda n: None, lambda: False)
assert "prompt_text" not in seen
assert voices.suggest_transcript(lv, lambda p: " some words ") == "some words"
print("voices tests passed")
