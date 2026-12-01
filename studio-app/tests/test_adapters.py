import sys, os, tempfile, types; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import audio, adapters
from studio.progress_hook import Cancelled
sys.path.insert(0, os.path.dirname(__file__))
from test_align import synth, VOCAB                      # reuses the synthetic CTC emissions (runs that file's checks once)

# --- VoxCPM adapter: hook counts iterations, cancel propagates, original loop restored, args passed as documented
calls = {}
loop = types.SimpleNamespace(tqdm=lambda it, *a, **k: it)
class FakeModel:
    tts_model = types.SimpleNamespace(sample_rate=48000)
    def generate(self, text, reference_wav_path, cfg_value, inference_timesteps, normalize, prompt_wav_path=None, prompt_text=None):
        calls.update(prompt=(prompt_wav_path, prompt_text), text=text, ref=reference_wav_path, cfg=cfg_value, steps=inference_timesteps, norm=normalize)
        for _ in loop.tqdm(range(7)): pass
        return np.zeros(4800, dtype=np.float32)
tts = adapters.make_voxcpm_tts(FakeModel(), "ref.wav", loop_module=loop)
seen = []; x, sr = tts("Hello there.", 10, 2.0, 5, seen.append, lambda: False)
assert seen == list(range(1, 8)) and sr == 48000 and len(x) == 4800 and x.dtype == np.float32
assert calls.pop('prompt') == (None, None)
assert calls == dict(text="Hello there.", ref="ref.wav", cfg=2.0, steps=10, norm=False), calls
_o = loop.tqdm
try: tts("x", 10, 2.0, 5, seen.append, lambda: True); raise SystemExit("expected Cancelled")
except Cancelled: assert loop.tqdm is _o, "tqdm must be restored after Cancelled"
tp = adapters.make_voxcpm_tts(FakeModel(), 'ref.wav', loop_module=loop, prompt_text='Rome fell.'); tp('z', 10, 2.0, 1, lambda n: None, lambda: False)
assert calls['prompt'] == ('ref.wav', 'Rome fell.')
td = adapters.make_voxcpm_tts(FakeModel(), 'ref.wav', loop_module=loop, prompt_text='In 1453 a 21-year-old sultan came.'); td('z', 10, 2.0, 1, lambda n: None, lambda: False)
assert calls['prompt'][1] == 'In fourteen fifty-three a twenty-one-year-old sultan came.', calls['prompt']
orig = loop.tqdm; tts("y", 10, 2.0, 1, lambda n: None, lambda: False); assert loop.tqdm is orig
# --- Whisper adapter: resamples to 16 kHz and returns the text
tmp = tempfile.mkdtemp(); p = os.path.join(tmp, "a.wav"); audio.write_wav(p, np.sin(np.linspace(0, 300, 48000)).astype(np.float32) * 0.1, 48000)
got = {}
def fake_asr(inp, chunk_length_s): got.update(sr=inp["sampling_rate"], n=len(inp["raw"]), chunk=chunk_length_s); return {"text": " rome fell"}
assert adapters.make_whisper_checker(fake_asr)(p) == " rome fell" and got["sr"] == 16000 and abs(got["n"] - 16000) <= 2 and got["chunk"] == 30
# --- CTC adapter: stride is measured from the clip, words get times, vocab comes from the model
words = ["the", "han", "court", "wanted", "horses"]
lp, truth = synth(words, stride=0.02)
T = lp.shape[0]; dur = T * 0.02
wavp = os.path.join(tmp, "b.wav"); audio.write_wav(wavp, np.zeros(int(dur * 24000), dtype=np.float32), 24000)
al = adapters.CTCAligner(lambda x16: lp, VOCAB)
res = al(wavp, words)
assert all(abs(r.start - t[1]) < 0.045 and abs(r.end - t[2]) < 0.045 for r, t in zip(res, truth)), [(r.word, r.start, t[1]) for r, t in zip(res, truth)]
# warm-up runs one throwaway generation
n = []; adapters.warm_up(lambda *a: n.append(a) or (np.zeros(10, dtype=np.float32), 24000)); assert len(n) == 1
print("adapter tests passed")
