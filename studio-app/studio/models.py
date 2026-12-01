"""Loads the real models once (GPU/Colab only; cannot run in the CPU sandbox, so it is covered by colab_app_test.ipynb, not by unit tests).
Recipe copied from the integration notebook that passed on a T4: VoxCPM2 (no denoiser, no optimize), whisper-small.en in fp16, wav2vec2 aligner."""
import threading
import time

from . import adapters, voices


class Models:
    def __init__(self):
        self.model = self.checker = self.aligner = None
        self.lock = threading.Lock()
        self.status = "not loaded"
        self.load_seconds = None

    @property
    def ready(self):
        return self.model is not None

    def load(self):
        with self.lock:
            if self.ready:
                return
            t0 = time.time()
            import torch
            from transformers import pipeline
            from voxcpm import VoxCPM
            self.status = "loading voice model"
            self.model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False)
            self.status = "loading speech check"
            asr, last = None, None
            for kw in ({"dtype": torch.float16}, {"torch_dtype": torch.float16}):
                try:
                    asr = pipeline("automatic-speech-recognition", model="openai/whisper-small.en", device=0, **kw)
                    break
                except TypeError as e:
                    last = e
            if asr is None:
                raise last
            self.checker = adapters.make_whisper_checker(asr)
            self.aligner = adapters.load_wav2vec2_aligner(device="cuda")
            self.load_seconds = round(time.time() - t0, 1)
            self.status = "ready"

    def engine_factory(self, shared_root, sync_factory=None):
        """make_engine(project, dir) for Session: binds the project's voice to the shared model."""
        from . import jobs
        def make(proj, d):
            self.load()
            voice = voices.load_voice(shared_root, proj["voice_id"])
            tts = voices.make_tts(self.model, voice)
            return jobs.Engine(proj, d, tts, self.checker, self.aligner, sync_factory(d) if sync_factory else None)
        return make
