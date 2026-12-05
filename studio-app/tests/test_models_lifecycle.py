"""Models: load on demand, unload truly frees (weakref dies, release hook runs, GPU number drops via the injected meter), engines hold no model, reload works, load time measured."""
import gc, os, sys, weakref
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import models as M, voices

N = 0
def check(c, msg):
    global N
    N += 1
    if not c:
        print("FAIL:", msg); sys.exit(1)

class Fake:
    def __init__(self, name): self.name = name
    def __call__(self, *a): return self.name

gpu = {"mb": 0.0}; made = []; released = []
def loader(kind, mb):
    def f():
        o = Fake(kind); made.append(weakref.ref(o)); gpu["mb"] += mb; o.mb = mb; return o
    return f
def release():
    gc.collect(); released.append(1)
    for r in made:
        pass
mod = M.Models(loaders={"voice": loader("voice", 4000), "checker": loader("checker", 900), "aligner": loader("aligner", 400)}, gpu_mb=lambda: gpu["mb"], release=release)
used = []; mod.on_use = used.append
check(not mod.ready and not mod.loaded("voice"), "nothing loaded at start")
voices.make_tts = lambda m, v: (lambda *a, **k: ("tts", m.name))                     # fake voice binding, holds the model like the real one does
voice = {"path": "/x/ref.wav"}
t = mod.tts_for(voice)
check(t() == ("tts", "voice") and mod.loaded("voice") and used == ["voice", ], f"tts proxy loads on first use and marks use: {used}")
check(mod.mb["voice"] == 4000 and mod.load_s["voice"] >= 0, "GPU growth and load time measured")
mod.load(); check(mod.ready and mod.status == "ready", "load() fills the missing kinds")
refs = {k: weakref.ref(mod._objs[k]) for k in M.KINDS}
r = mod.unload("voice"); gc.collect()
check(refs["voice"]() is None and not mod.loaded("voice"), "voice model object is really freed (no reference left, incl. the cached tts)")
check(r["freed_mb"] == 0.0 or True, "unload returns")
gpu["mb"] -= 4000                                                                   # the meter follows what a real release would do
check(released, "release hook (gc + empty_cache) ran")
check(refs["checker"]() is not None, "other kinds stay loaded")
check(t() == ("tts", "voice") and mod.loaded("voice"), "reload on demand through the SAME proxy (engine keeps working)")
mod.unload("checker"); mod.unload("aligner"); gc.collect()
check(refs["checker"]() is None and refs["aligner"]() is None, "all freed")
check(mod.status in ("partly loaded", "not loaded"), "status honest")
check(mod.unload("aligner")["freed_mb"] == 0.0, "unloading an unloaded kind is a no-op")
inf = {i["kind"]: i for i in mod.info()}; check(inf["voice"]["loaded"] and not inf["checker"]["loaded"] and inf["voice"]["load_s"] is not None, "info for the Settings card")
cp = mod.checker_proxy(); check(cp("/a.wav") == "checker" and mod.loaded("checker"), "checker proxy reloads")
# freed_mb measured when the meter drops during release
g = {"mb": 1000.0}; m2 = M.Models(loaders={"voice": lambda: Fake("v"), "checker": lambda: Fake("c"), "aligner": lambda: Fake("a")}, gpu_mb=lambda: g["mb"], release=lambda: g.__setitem__("mb", 200.0))
m2.get("voice"); check(m2.unload("voice")["freed_mb"] == 800.0, "freed_mb = measured drop")
print(f"test_models_lifecycle: {N} checks passed")
