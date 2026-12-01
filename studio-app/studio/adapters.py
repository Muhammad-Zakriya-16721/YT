"""Glue between the engine and the real models. Unit-tested with fakes (tests/test_adapters.py) and run on the user's real Colab GPU
(T4 and L4) in the acceptance/consistency notebooks (2026-11-27..29, see the notes file). Each factory returns a plain function the engine calls.

VoxCPM2 facts used (official docs, read 2026-11-27): generate() takes one text; reuse the same reference_wav_path for
every segment to keep one voice; normalize=False is required when phoneme braces are used; generate() has no seed
argument in the released 2.0.3 package; torch.compile (optimize) must stay OFF here because it was measured slower on
the T4 and the docs warn that running inference from a background thread with compile on raises an AssertionError.
"""
import random
import threading

import numpy as np

from . import align as alignmod
from . import audio
from . import textprep
from .progress_hook import hook_tqdm


def _seed_all(seed):
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
    except Exception:                                   # noqa: BLE001 - torch is optional for tests
        pass


_TTS_LOCK = threading.Lock()


def make_voxcpm_tts(model, reference_wav, loop_module=None, normalize=False, prompt_text=None):
    """Returns tts(text, steps, cfg, seed, on_iter, should_cancel) -> (samples, sample_rate).
    prompt_text = the exact words spoken in `reference_wav`. With it the model continues from the clip ("ultimate cloning" in the
    VoxCPM docs), which should pin pace and style as well as timbre; without it only the timbre is copied."""
    if loop_module is None:
        import voxcpm.model.voxcpm2 as loop_module      # the module whose `tqdm` drives the generation loop

    # The prompt text must match the WORDS SPOKEN in the clip, so "1453" becomes "fourteen fifty-three" like the narration text does.
    spoken_prompt = " ".join(p.tts_text for p in textprep.prepare_paragraph(prompt_text)) if prompt_text else None

    def tts(text, steps, cfg, seed, on_iter, should_cancel):
        kw = {"prompt_wav_path": reference_wav, "prompt_text": spoken_prompt} if spoken_prompt else {}
        with _TTS_LOCK:                                  # the tqdm hook patches a module global and torch calls are not documented thread-safe
            _seed_all(seed)                              # best effort: not guaranteed to reproduce identical audio
            with hook_tqdm(loop_module, on_iter, should_cancel):
                wav = model.generate(text=text, reference_wav_path=reference_wav, cfg_value=float(cfg),
                                     inference_timesteps=int(steps), normalize=normalize, **kw)
        x = np.squeeze(np.asarray(wav, dtype=np.float32))
        if x.ndim != 1 or x.size == 0:
            raise ValueError(f"model returned unusable audio of shape {np.shape(wav)}")
        return x, model.tts_model.sample_rate
    return tts


def make_whisper_checker(asr):
    """`asr` is a transformers automatic-speech-recognition pipeline (e.g. openai/whisper-small.en, dtype=float16).
    Returns check(path) -> heard text."""
    def check(path):
        x, sr = audio.read_wav(path)
        out = asr({"raw": audio.resample(x, sr, 16000), "sampling_rate": 16000}, chunk_length_s=30)
        return out["text"] if isinstance(out, dict) else str(out)
    return check


class CTCAligner:
    """Forced alignment of known words with a character CTC model.
    `emissions(x16) -> log_probs (T, V)` and `vocab` are injected so the logic is testable without a GPU."""

    def __init__(self, emissions, vocab, blank=None):
        self.emissions, self.vocab, self.blank = emissions, vocab, blank

    def __call__(self, path, words):
        x, sr = audio.read_wav(path)
        x16 = audio.resample(x, sr, 16000)
        lp = self.emissions(x16)
        stride = (len(x16) / 16000.0) / lp.shape[0]      # exact seconds per frame for this clip
        return alignmod.align_words(lp, words, self.vocab, stride=stride, blank=self.blank)


def load_wav2vec2_aligner(model_id="facebook/wav2vec2-base-960h", device="cuda"):
    """Loads the model named in the official card (Apache-2.0, 16 kHz). Reads the vocabulary from the tokenizer."""
    import torch
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
    proc = Wav2Vec2Processor.from_pretrained(model_id)
    net = Wav2Vec2ForCTC.from_pretrained(model_id).to(device).eval()

    def emissions(x16):
        inputs = proc(x16, sampling_rate=16000, return_tensors="pt").input_values.to(device)
        with torch.no_grad():
            logits = net(inputs).logits[0]
        return torch.log_softmax(logits.float(), dim=-1).cpu().numpy()
    return CTCAligner(emissions, proc.tokenizer.get_vocab())


def warm_up(tts, text="This is a short warm up sentence."):
    """One throwaway generation so the first real paragraph is not slow (measured 4.2x vs about 2x on a cold T4)."""
    tts(text, 4, 2.0, 0, lambda n: None, lambda: False)
