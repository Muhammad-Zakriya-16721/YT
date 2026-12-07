import sys, os, time, threading, tempfile
sys.path.insert(0, "/home/user/YT/studio-app")
from studio import app as A, shell_api, script_api, voices, audio, models as M, store, storage_api
import numpy as np
root = tempfile.mkdtemp()
class FakeVoiceModel: pass
def slow_voice(): time.sleep(8); return object()
loaders = {"voice": slow_voice, "checker": lambda: (lambda p: ""), "aligner": lambda: (lambda p, w: [])}
m = M.Models(loaders=loaders, gpu_mb=lambda: None, release=lambda: None)
m.load()
# patch voices.make_tts so fake model works
voices.make_tts = lambda model, voice: (lambda *a, **k: (np.zeros(2400, "float32"), 24000))
S, demo = A.launch(root, m.engine_factory(root), models=m, prevent_thread_lock=True, server_port=7992, quiet=True)
clip = os.path.join(root, "c.wav"); audio.write_wav(clip, (0.1*np.sin(np.linspace(0,900,24000*12))).astype(np.float32), 24000)
v = voices.save_voice(S.shared, "narrator_v2", clip, prompt_text="Hello there test.", consent_note="mine"); voices.set_transcript(S.shared, v["id"], "Hello there test.", True)
r = script_api.act(S, root, {"op":"create","channel":"H","number":1,"title":"A","text":"One.\n\nTwo.","voice":"narrator_v2"}); print("create", r.get("ok"), r.get("error"))
r = script_api.act(S, root, {"op":"create","channel":"H","number":2,"title":"B","text":"One.\n\nTwo.","voice":"narrator_v2"}); print("create2", r.get("ok"), r.get("error"))
print("unload all:", shell_api.act(S, root, {"op":"sto_unload_all"}))
print("models loaded:", [i["loaded"] for i in m.info()])
res = {}
def opener():
    t=time.time()
    try: res["open"] = shell_api.act(S, root, {"op":"open","id":"H/EP01_A"}) 
    except Exception as e: res["open"] = repr(e)
    res["open_s"] = round(time.time()-t,1)
th = threading.Thread(target=opener); th.start(); time.sleep(1)
for name, a in [("poll", {"op":"poll"}), ("state", {"op":"state"}), ("projects", {"op":"projects"}), ("sto_state", {"op":"sto_state"})]:
    t=time.time(); 
    try: r = shell_api.act(S, root, a); ok = str(r)[:80]
    except Exception as e: ok = repr(e)
    print(name, "took", round(time.time()-t,1), "s", ok[:100])
th.join(); print(res.get("open_s"), str(res.get("open"))[:150])
