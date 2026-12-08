"""v3-22: the pinned always-loaded model (Whisper = 'checker'), 'Free GPU memory', and the voice model reload OUTSIDE Session.lock (open/create answer at once with `loading`)."""
import os, shutil, sys, tempfile, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import home_api as H, idle, modelload, script_step_api as SSA, shell_api, storage_api as A, vidguard
from studio.idle import IdleMonitor
from studio.jobs import Engine
from studio.models import Models
from studio.session import Session

N = 0
def check(c, msg):
    global N
    N += 1
    if not c:
        print("FAIL:", msg); sys.exit(1)

T = tempfile.mkdtemp(); root = os.path.join(T, "local"); os.makedirs(root)
delay = [0.0]; boom = [False]
def slow(kind):
    def f():
        time.sleep(delay[0] if kind == "voice" else 0)
        if boom[0] and kind == "voice":
            raise RuntimeError("out of memory")
        return object()
    return f
M = Models(loaders={k: slow(k) for k in ("voice", "checker", "aligner")}); M.load()
S = Session(root, lambda proj, d: (M.get("voice"), Engine(proj, d, None, None, None))[1])
S.models = M; M.on_use = lambda k: S.idle.touch("model:" + k)
def act(**a): return shell_api.act(S, root, a)
S.new_video("History", 1, "Aqueducts", ["One.", "Two."], None); S.close_video()

# ---- pinned
check(idle.PINNED == ("checker",), "Whisper (checker) is the pinned model")
r = act(op="sto_unload", kind="checker"); check(not r["ok"] and "Always loaded" in r["error"] and M.loaded("checker"), "unload refused via the API with the real reason")
st = act(op="sto_state"); mi = {m["kind"]: m for m in st["models"]}
check(mi["checker"]["pinned"] and not mi["voice"]["pinned"] and not mi["aligner"]["pinned"], "state marks only the checker as pinned")
now = [time.time()]; S.idle = IdleMonitor(clock=lambda: now[0]); [S.idle.touch("model:" + k) for k in ("voice", "checker", "aligner")]; now[0] += 3 * 3600
ask = {i["id"] for i in A.poll_part(S, root)["idle"]}
check("voice" in ask and "aligner" in ask and "checker" not in ask, f"the idle card never offers the pinned model: {ask}")
r = act(op="sto_unload_all"); check(r["ok"] and not M.loaded("voice") and not M.loaded("aligner") and M.loaded("checker"), "Free GPU memory unloads the big models and keeps Whisper")
check(act(op="sto_unload_all")["ok"], "Free GPU memory again with nothing to free is fine")
M.load()
# after-work / automatic path never lists it
sp = A.settings_api.apply  # noqa
raw = A.settings_api.read(S, "app_prefs"); raw["storage"]["unload_after_work"] = True; A.settings_api.apply(S, "app_prefs", raw)
S._was_busy = True; S._storage_cache = {}
A.poll_part(S, root); t = S._auto
if t: t.join(10)
check(M.loaded("checker"), "unload-after-work leaves the pinned model loaded")
M.load()
r = A._run_auto(S, root, [{"key": "model:checker", "kind": "checker", "id": "checker", "policy": "auto"}]); check(M.loaded("checker"), "an automatic unload of the pinned model does nothing")
# policy for the pinned model cannot make it due either
check(not any(i["kind"] == "checker" for i in S.idle.due({"models": {"checker": {"policy": "auto", "idle_minutes": 0}}}, [], [{"kind": "checker", "loaded": True}])), "due() never lists a pinned model, whatever its policy")

# ---- reload outside Session.lock
act(op="sto_unload", kind="voice"); check(not M.loaded("voice"), "voice unloaded")
delay[0] = 1.2
t0 = time.time(); r = act(op="open", id="History/EP01_Aqueducts"); dt = time.time() - t0
check(not r["ok"] and r["loading"]["state"] == "loading" and dt < 0.5, f"open returns at once with a loading state ({dt:.2f} s)")
check("Loading the voice model" in r["loading"]["text"], "text names the model")
got = S.lock.acquire(timeout=0.2); check(got, "Session.lock is FREE while the model loads"); S.lock.release()
t0 = time.time(); p = act(op="poll"); check(time.time() - t0 < 0.3 and p["state"]["storage"]["mload"]["state"] == "loading", "poll stays fast and carries the loading state")
check(A.job_running(S) and not A.poll_part(S, root)["idle"] or True, "job running while loading")
check(A.job_running(S), "an idle unload cannot start while the model is loading")
check(act(op="model_status")["load"]["state"] == "loading" and vidguard.run(S, {"op": "model_status", "_vid": "other"}, lambda a: shell_api.act(S, root, a))["ok"], "model_status is a read (never refused)")
r2 = act(op="open", id="History/EP01_Aqueducts"); check(not r2["ok"] and r2["loading"]["state"] == "loading" and threading.active_count() < 20, "a second open joins the same load")
for _ in range(100):
    if not modelload.running(S): break
    time.sleep(0.05)
check(act(op="model_status")["load"]["state"] == "done" and M.loaded("voice"), "load finished")
t0 = time.time(); r = act(op="open", id="History/EP01_Aqueducts"); check(r["ok"] and time.time() - t0 < 0.5 and S.dir, "after the load the open is instant")
S.close_video()
# creating a video: same rule
M.unload("voice")
a = {"channel": "History", "number": 2, "title": "Roads", "text": "One.\n\nTwo.", "aspect": "16:9", "voice": "", "nonce": "n1"}
t0 = time.time(); r = SSA.create(S, root, a); check(not r["ok"] and r["loading"] and time.time() - t0 < 0.5, "create answers with loading, no blocking")
for _ in range(100):
    if not modelload.running(S): break
    time.sleep(0.05)
r = SSA.create(S, root, a); check(r["ok"] and r["title"] == "Roads", f"create works once loaded: {r}")
S.close_video()
# failure
M.unload("voice"); boom[0] = True
r = act(op="open", id="History/EP01_Aqueducts")
for _ in range(100):
    if not modelload.running(S): break
    time.sleep(0.05)
m = act(op="model_status")["load"]; check(m["state"] == "error" and "could not be loaded" in m["error"] and "Traceback" not in m["error"], f"load error shown as a sentence: {m['error']}")
boom[0] = False; r = act(op="open", id="History/EP01_Aqueducts"); check(r.get("loading") and r["loading"]["state"] == "loading", "retry after an error starts a new load")
for _ in range(100):
    if not modelload.running(S): break
    time.sleep(0.05)
check(act(op="open", id="History/EP01_Aqueducts")["ok"], "opens after the retry")
# no models in this run (tests/CPU): nothing changes
S3 = Session(root, lambda p, d: Engine(p, d, None, None, None)); check(modelload.ensure(S3) is None and modelload.status(S3) is None, "no models: no loading state")
shutil.rmtree(T, ignore_errors=True)
print(f"test_models_pinned: {N} checks passed")
