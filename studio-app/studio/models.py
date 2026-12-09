"""Loads the real models (GPU/Colab only; cannot run in the CPU sandbox, so the real loaders are covered by the Colab checklist, the lifecycle by tests/test_models_lifecycle.py with fake loaders).
Recipe copied from the integration notebook that passed on a T4: VoxCPM2 (no denoiser, no optimize), whisper-small.en in fp16, wav2vec2 aligner.

Storage session (v3-19): each kind can be UNLOADED (references dropped, gc, torch.cuda.empty_cache) and reloads on demand. Engines never hold a model: they hold small proxies
that call `get(kind)` on every use, so unloading really frees the memory (a held reference would keep it)."""
import gc
import threading
import time

from . import adapters, voices

KINDS = ("voice", "checker", "aligner")


def _gpu_mb():
    """Allocated GPU memory in MB, or None when torch/CUDA is not there (CPU sandbox)."""
    try:
        import torch
        if torch.cuda.is_available():
            return round(torch.cuda.memory_allocated() / 1048576, 1)
    except Exception:
        pass
    return None


def _release():
    """After references are dropped: collect Python garbage, then give cached CUDA blocks back (PyTorch docs: empty_cache frees only blocks no tensor uses)."""
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass
    try:                                      # measured on a Colab T4 (2026-12-09): without this each unload left 1-2 GB of the 12.7 GB RAM behind and reloads grew (1.2 -> 2.3 -> 4.5 GB); with it RAM returns to 0.9 GB every time
        import ctypes
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:                          # not Linux/glibc: nothing to do
        pass


class Models:
    def __init__(self, loaders=None, gpu_mb=_gpu_mb, release=_release, clock=time.time):
        self._objs = {k: None for k in KINDS}
        self.real = loaders is None            # the real GPU loaders (not a test fake)
        self.loaders = loaders or {"voice": self._load_voice, "checker": self._load_checker, "aligner": self._load_aligner}
        self.gpu_mb, self.release, self.clock = gpu_mb, release, clock
        self.lock = threading.RLock()
        self.status = "not loaded"
        self.load_seconds = None
        self.load_s = {}                       # kind -> measured load time (seconds), shown honestly in 'Loading voice model…'
        self.mb = {}                           # kind -> GPU MB measured as the growth of allocated memory around the load (None without a GPU)
        self.loading = None                    # kind being loaded right now
        self.loading_t0 = None                 # when that load started (the Voice page shows the seconds so far)
        self.last_used = {}
        self._tts = {}                         # (voice path, signature) -> tts callable, dropped on unload('voice')
        self.on_use = None                     # callback(kind): the idle monitor's touch

    # -- compatibility attributes (older code reads models.model / .checker / .aligner)
    model = property(lambda s: s._objs["voice"])
    checker = property(lambda s: s.get("checker") if s._objs["checker"] is not None else None)
    aligner = property(lambda s: s._objs["aligner"])

    @property
    def ready(self):
        return all(self._objs[k] is not None for k in KINDS)

    def loaded(self, kind):
        return self._objs[kind] is not None

    def get(self, kind):
        """The model of this kind, loading it first when it is not loaded (reload on demand). Marks it as used."""
        with self.lock:
            if self._objs[kind] is None:
                self._load_kind(kind)
            self.last_used[kind] = self.clock()
            if self.on_use:
                self.on_use(kind)
            return self._objs[kind]

    def _load_kind(self, kind):
        t0, g0 = time.time(), self.gpu_mb()
        self.loading, self.status, self.loading_t0 = kind, f"loading {kind}", t0
        try:
            self._objs[kind] = self.loaders[kind]()
        finally:
            self.loading = None
        g1 = self.gpu_mb()
        self.load_s[kind] = round(time.time() - t0, 1)
        self.mb[kind] = round(g1 - g0, 1) if (g0 is not None and g1 is not None) else None
        self.last_used[kind] = self.clock()
        self.status = "ready" if self.ready else "partly loaded"

    def load(self, kinds=KINDS):
        """Load what is missing (the startup preload and 'load now')."""
        with self.lock:
            t0 = time.time()
            for k in kinds:
                if self._objs[k] is None:
                    self._load_kind(k)
            self.load_seconds = round(time.time() - t0, 1)

    def unload(self, kind):
        """Drop the model and free its memory. Returns {'freed_mb': measured drop or None}."""
        with self.lock:
            if self._objs[kind] is None:
                return {"freed_mb": 0.0}
            g0 = self.gpu_mb()
            self._objs[kind] = None
            if kind == "voice":
                self._tts.clear()
            self.release()
            g1 = self.gpu_mb()
            self.mb.pop(kind, None)
            self.status = "partly loaded" if any(self._objs.values()) else "not loaded"
            return {"freed_mb": round(g0 - g1, 1) if (g0 is not None and g1 is not None) else None}

    def info(self):
        return [{"kind": k, "loaded": self._objs[k] is not None, "mb": self.mb.get(k), "load_s": self.load_s.get(k), "last_used": self.last_used.get(k), "loading": self.loading == k} for k in KINDS]

    # -- the real loaders
    def _load_voice(self):
        from voxcpm import VoxCPM
        return VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False)

    def _load_checker(self):
        import torch
        from transformers import pipeline
        asr, last = None, None
        for kw in ({"dtype": torch.float16}, {"torch_dtype": torch.float16}):
            try:
                asr = pipeline("automatic-speech-recognition", model="openai/whisper-small.en", device=0, **kw)
                break
            except TypeError as e:
                last = e
        if asr is None:
            raise last
        return adapters.make_whisper_checker(asr)

    def _load_aligner(self):
        return adapters.load_wav2vec2_aligner(device="cuda")

    # -- proxies handed to engines
    def tts_for(self, voice):
        """A tts callable bound to a voice that fetches the (re)loaded voice model on every call."""
        def tts(*a, **k):
            m = self.get("voice")
            key = (voice["path"], voices.signature(voice) if "clip_hash" in voice else None)
            f = self._tts.get(key)
            if f is None:
                f = self._tts[key] = voices.make_tts(m, voice)
            return f(*a, **k)
        return tts

    def checker_proxy(self):
        return lambda path: self.get("checker")(path)

    def aligner_proxy(self):
        return lambda path, words: self.get("aligner")(path, words)

    def engine_factory(self, shared_root, sync_factory=None):
        """make_engine(project, dir) for Session: binds the project's voice to the shared model through proxies (nothing here holds a model)."""
        from . import jobs

        def make(proj, d):
            self.get("voice")                                           # opening a video needs the voice model ready (reloads it when it was unloaded)
            try:
                voice = voices.load_voice(shared_root, proj["voice_id"])
            except (OSError, KeyError, ValueError):                       # deleted (moved to voices/_trash), renamed folder or damaged voice.json: say what to do, never a raw path error
                raise ValueError(f"This video's voice '{proj['voice_id']}' is not in the voice library any more (deleted, or its file is damaged). Restore it in Voices > Recently deleted, then open the video again.")
            voices.make_tts(self.get("voice"), voice)                   # validates the voice (confirmed transcript) now, like before
            return jobs.Engine(proj, d, self.tts_for(voice), self.checker_proxy(), self.aligner_proxy(), sync_factory(d) if sync_factory else None)
        return make
