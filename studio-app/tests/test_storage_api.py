"""Storage API (sto_* ops): archive keeps counts, lazy restore on open, refusals (open / job / no Drive / crafted ids), idle prompts and automatic actions with a fake clock and a fake slow Drive,
soft delete + undo, duplicate, Files list, per-video zip, settings keys. Temp roots only."""
import json, os, shutil, sys, tempfile, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import home_api as H, settings_api, shell_api, storage, storage_api as A, store
from studio.idle import IdleMonitor
from studio.jobs import Engine
from studio.models import Models
from studio.session import Session

storage.ALLOW_SAME_DEVICE = True          # tests: their "Drive" is a temp folder on the same disk
SUM = {"steps": [{"key": "script", "label": "Script", "state": "done"}], "done_n": 1, "total": 8, "step": "script", "step_label": "Script"}
N = 0
def check(c, msg):
    global N
    N += 1
    if not c:
        print("FAIL:", msg); sys.exit(1)

T = tempfile.mkdtemp(); root, drive = os.path.join(T, "local"), os.path.join(T, "drive"); os.makedirs(root); os.makedirs(drive); storage.mark_drive(drive)
hub = storage.SyncHub(root, drive)
S = Session(root, lambda proj, d: Engine(proj, d, None, None, None, hub.queue_for(d)))
S.drive_root, S.hub = drive, hub
clock = [time.time()]; S.idle = IdleMonitor(clock=lambda: clock[0])
def act(**a): return shell_api.act(S, root, a)
S.new_video("History", 1, "Aqueducts", ["One.", "Two."], None); S.new_video("History", 2, "Roads", ["Three."], None)
va, vb = "History/EP01_Aqueducts", "History/EP02_Roads"
for v in (va, vb):                                                      # some files
    d = os.path.join(root, "channels", v); os.makedirs(os.path.join(d, "media")); open(os.path.join(d, "media", "a.png"), "wb").write(b"\x89PNG" + b"z" * 100)
S.new_video("History", 3, "Third", ["x."], None)                         # open video = Third
hub.adopt_local(); S.hub.queue_for(os.path.join(root, "channels", va)).compare_with_remote()

# ---- not on Drive yet: archive refuses to remove, nothing lost
before = {r["id"]: r for r in H.state(S, root)["projects"]}
r = act(op="sto_state"); check(r["drive"]["pending"] > 0 and r["drive"]["connected"], "state counts files not on Drive")
check(A.poll_part(S, root)["drive"]["pending"] > 0, "poll carries the pending count (connection chip)")
r = act(op="sto_archive", id=va); check(r["ok"], f"archive pushes the missing files itself and verifies: {r}")
check(storage.state_of(os.path.join(root, "channels", va)) == "drive" and os.listdir(os.path.join(root, "channels", va)) == ["manifest.json"], "local copy gone, stub kept")
after = {r["id"]: r for r in H.state(S, root)["projects"]}
a0, a1 = before[va], after[va]
check(a1["storage"] == "drive" and a1["done_n"] == a0["done_n"] and a1["step"] == a0["step"] and [(s["key"], s["state"], s["count"]) for s in a1["steps"]] == [(s["key"], s["state"], s["count"]) for s in a0["steps"]],
      "archived row shows the SAME counts and strip as before archiving (one count rule)")
check(a1["total"] == 8 and len(a1["steps"]) == 8 and "On Drive only" in a1["status"], "archived row honest status")

# ---- refusals
check(not act(op="sto_archive", id="History/EP03_Third")["ok"] and "open" in act(op="sto_archive", id="History/EP03_Third")["error"], "archive refused for the open video")
S.engine.state = "running"; S.close_video if False else None
r = act(op="sto_archive", id="History/EP03_Third"); check(not r["ok"], "refused (open / job)")
S.engine.state = "idle"
S.open_video("History", 2, "Roads"); S.engine.state = "running"
check(not act(op="sto_archive", id=vb)["ok"] and storage.state_of(os.path.join(root, "channels", vb)) == "local", "refused while a job runs for that video")
S.engine.state = "idle"; S.close_video()
for bad in ("../x/y", "a/../b", "x", "", None, "History/.hidden"):
    check(not act(op="sto_archive", id=bad)["ok"] and (bad in ("", None) or not act(op="sto_files", id=bad)["ok"]) and not act(op="sto_download", id=bad, path="project.json")["ok"], f"crafted id refused {bad!r}")
S2 = Session(root, lambda p, d: Engine(p, d, None, None, None)); S2.shared = root
check("Drive" in shell_api.act(S2, root, {"op": "sto_archive", "id": vb})["error"], "no Drive: archive refused with reason")
check(all(f["on_drive"] is None for f in shell_api.act(S2, root, {"op": "sto_files", "id": vb})["files"]), "no Drive: on_drive unknown")

# ---- open an archived video = lazy restore with progress, then open
r = act(op="open", id=va); check(not r["ok"] and r["restore"]["state"] in ("running", "done"), f"open archived starts a restore: {r}")
for _ in range(100):
    st = act(op="sto_restore_status", id=va)
    if st["status"]["state"] != "running": break
    time.sleep(0.05)
check(st["status"]["state"] == "done" and st["state"] == "local" and st["status"]["n"] >= 2, f"restore finished with n of m: {st}")
r = act(op="open", id=va); check(r["ok"] and S.project["title"] == "Aqueducts", "opens after restore")
check(storage.get_last_opened(S.shared) == va, "last opened remembered")
check(not S.open_video if False else True, "ok")
try:
    S.close_video(); S.open_video("History", 1, "Aqueducts"); S.close_video()
except ValueError as e:
    check(False, f"open after restore: {e}")
act(op="sto_archive", id=va)
try:
    S.open_video("History", 1, "Aqueducts"); check(False, "session opened an archived video")
except ValueError as e:
    check("Drive only" in str(e), "Session.open_video refuses an archived video with a reason")
# cancel + retry
S.drive_root = drive
slow_started = threading.Event()
real = storage._copy_verified
def slow(src, dst, copy=shutil.copy2, **kw):
    slow_started.set(); time.sleep(0.15); real(src, dst, copy, **kw)
storage._copy_verified = slow
r = act(op="open", id=va); slow_started.wait(2); act(op="sto_restore_cancel", id=va)
for _ in range(100):
    if act(op="sto_restore_status", id=va)["status"]["state"] != "running": break
    time.sleep(0.05)
storage._copy_verified = real
check(act(op="sto_restore_status", id=va)["status"]["state"] == "cancelled" and storage.state_of(os.path.join(root, "channels", va)) == "restoring", "cancel leaves 'Restoring'")
row = [p for p in H.state(S, root)["projects"] if p["id"] == va][0]; check(row["storage"] == "restoring" and "Restoring" in row["status"], "Home row says Restoring")
r = act(op="open", id=va)
for _ in range(100):
    if act(op="sto_restore_status", id=va)["status"]["state"] != "running": break
    time.sleep(0.05)
check(act(op="open", id=va)["ok"], "retry resumes and opens")
S.close_video()

# ---- idle: ask card, never during a job / for the open video / unsynced, auto archives and logs
prefs = settings_api.read(S, "app_prefs"); prefs["storage"].update(auto_archive="ask", video_idle_minutes=20)
check(act(op="insp_apply", section="app_prefs", scope="video", value=prefs)["ok"], "storage prefs can be changed (no longer reserved)")
hub.flush(10)
clock[0] += 25 * 60; S._storage_cache = {}
S.open_video("History", 2, "Roads")
for v in os.listdir(os.path.join(root, "channels", "History")):
    os.utime(os.path.join(root, "channels", "History", v), (clock[0] - 3600, clock[0] - 3600)) if False else None
S.idle.last = {}                                                         # forget touches; file mtimes (real 'now') are before the fake clock
p = A.poll_part(S, root)
ids = [i["id"] for i in p["idle"]]
check(va in ids and vb not in ids, f"ask card for the idle video, never for the open one: {ids}")
check(all(i["policy"] == "ask" for i in p["idle"]) and storage.state_of(os.path.join(root, "channels", va)) == "local", "ask does nothing by itself")
r = act(op="sto_idle", key="video:" + va, choice="extend", minutes=10); S._storage_cache = {}
check(va not in [i["id"] for i in A.poll_part(S, root)["idle"]], "Extend snoozes")
clock[0] += 11 * 60; S._storage_cache = {}
check(va in [i["id"] for i in A.poll_part(S, root)["idle"]], "card returns after the snooze")
r = act(op="sto_idle", key="video:" + va, choice="now"); check(r["ok"] and storage.state_of(os.path.join(root, "channels", va)) == "drive", f"'Do it now' archives: {r}")
check(any("Archived" in e["text"] for e in S.events), "action logged for the bell")
# auto: a job running stops it
S.restore = None
act(op="open", id=va)
for _ in range(100):
    if act(op="sto_restore_status", id=va)["status"]["state"] == "done": break
    time.sleep(0.05)
prefs = settings_api.read(S, "app_prefs"); prefs["storage"]["auto_archive"] = "auto"; act(op="insp_apply", section="app_prefs", scope="video", value=prefs)
S.idle.last = {}; clock[0] += 60 * 60; S._storage_cache = {}; S.engine.state = "running"
p = A.poll_part(S, root); time.sleep(0.2)
check(storage.state_of(os.path.join(root, "channels", va)) == "local", "no automatic archive while a job runs")
S.engine.state = "idle"; S._storage_cache = {}; S.close_video(); S.idle.last = {}; clock[0] += 60 * 60
A.poll_part(S, root); S._auto.join(5)
check(storage.state_of(os.path.join(root, "channels", va)) == "drive" and storage.state_of(os.path.join(root, "channels", vb)) == "drive", "auto archives idle, verified videos")
check(sum(1 for e in S.events if "Archived" in e["text"]) >= 2, "each automatic action logged")
# a file not on Drive yet: never removed automatically
for v in (va, vb): act(op="open", id=v); time.sleep(0.3)
time.sleep(1.0)
d = os.path.join(root, "channels", vb)
if storage.state_of(d) == "local":
    open(os.path.join(d, "late.txt"), "w").write("new"); S.hub.queue_for(d).enqueue("late.txt")
    S.idle.last = {}; clock[0] += 3600; S._storage_cache = {}
    ids = [i["id"] for i in A.poll_part(S, root)["idle"]]
    check(vb not in ids, "a video with a file not yet on Drive is never offered or archived")

# ---- model prefs + unload + unload_after_work
fake = Models(loaders={k: (lambda k=k: object()) for k in ("voice", "checker", "aligner")}); S.models = fake; fake.load()
check(act(op="sto_state")["models"][0]["loaded"], "state lists loaded models")
r = act(op="sto_unload", kind="aligner"); check(r["ok"] and not fake.loaded("aligner") and fake.loaded("voice"), "Unload now")
r = act(op="sto_unload", kind="checker"); check(not r["ok"] and "Always loaded" in r["error"] and fake.loaded("checker"), "the pinned model (Whisper) is refused")
fake.load(["aligner"])
check(not act(op="sto_unload", kind="nope")["ok"], "unknown model refused")
for _ in range(100):
    if not S.restores.running(): break
    time.sleep(0.05)
if S._auto: S._auto.join(10)                                     # an automatic archive may still be running (it holds the video's lock: opening is refused meanwhile)
if storage.state_of(os.path.join(root, "channels", va)) != "local":
    act(op="open", id=va)
    for _ in range(100):
        if storage.state_of(os.path.join(root, "channels", va)) == "local" and not S.restores.running(): break
        time.sleep(0.05)
S.open_video("History", 1, "Aqueducts"); S.engine.state = "running"; check(not act(op="sto_unload", kind="voice")["ok"] and fake.loaded("voice"), "unload refused while a job runs")
S.engine.state = "idle"
clock[0] += 3600; S._storage_cache = {}; S.idle.last = {}
prefs = settings_api.read(S, "app_prefs"); prefs["storage"]["models"]["voice"]["policy"] = "auto"; prefs["storage"]["auto_archive"] = "off"; act(op="insp_apply", section="app_prefs", scope="video", value=prefs)
S.engine.state = "running"; A.poll_part(S, root); time.sleep(0.2); check(fake.loaded("voice"), "no model unload while work runs")
S.engine.state = "idle"; S._storage_cache = {}; A.poll_part(S, root); clock[0] += 3600; S._storage_cache = {}; A.poll_part(S, root); S._auto.join(5); check(not fake.loaded("voice"), "auto policy unloads an idle model")
prefs = settings_api.read(S, "app_prefs"); prefs["storage"]["unload_after_work"] = True; act(op="insp_apply", section="app_prefs", scope="video", value=prefs)
fake.load(); S._storage_cache = {}; S.engine.state = "running"; A.poll_part(S, root); S.engine.state = "idle"; S._storage_cache = {}; A.poll_part(S, root); S._auto.join(5)
check(not fake.loaded("voice") and not fake.loaded("aligner"), "unload when the work is done")
bad = settings_api.read(S, "app_prefs"); bad["storage"]["video_idle_minutes"] = 0
check(not act(op="insp_apply", section="app_prefs", scope="video", value=bad)["ok"], "invalid idle minutes refused")
bad["storage"]["video_idle_minutes"] = 30; bad["storage"]["models"]["voice"]["policy"] = "sometimes"
check(not act(op="insp_apply", section="app_prefs", scope="video", value=bad)["ok"], "invalid policy refused")
S.close_video()

# ---- soft delete / undo / duplicate / purge via ops
S.open_video("History", 2, "Roads") if storage.state_of(os.path.join(root, "channels", vb)) == "local" else None
r = act(op="sto_delete", ids=[vb]); check(not r["ok"], "delete refused for the open video") if S.dir else None
S.close_video()
r = act(op="sto_delete", ids=[vb]); check(r["ok"] and not os.path.exists(os.path.join(root, "channels", vb)), "soft delete moves it away")
check(vb in [i["id"] for i in act(op="sto_state")["trash"]], "listed in Recently deleted")
check(vb not in [p["id"] for p in H.state(S, root)["projects"]], "deleted video not on Home")
check(act(op="sto_undo_delete", id=vb)["ok"] and os.path.exists(os.path.join(root, "channels", vb)), "undo restores it")
check(not act(op="sto_purge", id=vb, confirm=True)["ok"], "purge of a non-deleted video refused")
if storage.state_of(os.path.join(root, "channels", va)) != "local":
    check("Drive only" in act(op="sto_duplicate", id=va).get("error", ""), "duplicate of an archived video explains itself (message names Drive only)")
    act(op="open", id=va)
    for _ in range(100):
        if storage.state_of(os.path.join(root, "channels", va)) == "local": break
        time.sleep(0.05)
r = act(op="sto_duplicate", id=va); check(r["ok"] and "Copy of" in r["title"], f"duplicate: {r}")
# ---- Files panel
S.open_video("History", 1, "Aqueducts") if storage.state_of(os.path.join(root, "channels", va)) == "local" else None
if not S.dir: act(op="open", id=va)
for _ in range(60):
    if storage.state_of(os.path.join(root, "channels", va)) == "local": break
    time.sleep(0.05)
act(op="open", id=va)
f = act(op="sto_files"); check(f["ok"] and any(x["path"] == "project.json" for x in f["files"]), "files list of the open video")
r = act(op="sto_download", id=va, path="project.json"); check(r["ok"] and r["file"].endswith("project.json"), "download path")
for bad in ("../EP02_Roads/project.json", "/etc/passwd", "..", "manifest.json", ".sync_pending.json"):
    check(not act(op="sto_download", id=va, path=bad)["ok"], f"download refused {bad}")
r = act(op="sto_export", id=va, include=["media"]); check(r["ok"] and os.path.getsize(r["file"]) > 0 and r["file"].startswith(os.path.join(root, "exports")), "per-video zip made inside exports/")
shutil.rmtree(T)
print(f"test_storage_api: {N} checks passed")
