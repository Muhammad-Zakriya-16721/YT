"""Home with archived videos: 0 / 1 / 100 stubs listed from manifests only (fast, no restore), unreachable Drive on open (honest error, nothing broken), and one set of numbers for an archived
video in Home row, frame switcher (shell_api.projects) and Files list (manifest)."""
import os, shutil, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import home_api as H, shell_api, storage, storage_api as A, store
from studio.jobs import Engine
from studio.session import Session

N = 0
def check(c, msg):
    global N
    N += 1
    if not c:
        print("FAIL:", msg); sys.exit(1)

T = tempfile.mkdtemp(); root, drive = os.path.join(T, "local"), os.path.join(T, "drive"); os.makedirs(root); os.makedirs(drive)
S = Session(root, lambda p, d: Engine(p, d, None, None, None)); S.drive_root = drive
act = lambda **a: shell_api.act(S, root, a)
check(H.state(S, root)["projects"] == [] and act(op="sto_state")["ok"], "0 videos: empty list, storage state fine")

def stub(i, summary=True):
    d = os.path.join(root, "channels", "Hist", f"EP{i:03d}_V{i}"); os.makedirs(d)
    steps = [{"key": k, "label": k.title(), "state": "done" if j < 2 else "todo", "unlocked": True, "count": "", "reason": "", "line": "x"} for j, k in enumerate(("script", "voice", "look", "scenes", "subtitles", "review", "render", "package"))]
    m = {"format": 1, "title": f"Video {i}", "channel": "Hist", "number": i, "paras": 3, "bytes": 1000 + i, "summary": {"steps": steps, "done_n": 2, "total": 8, "step": "look", "step_label": "Look", "status": "Look: x", "issues": 0, "finished": False, "attn": False} if summary else None,
         "files": [{"path": "project.json", "size": 10, "sha256": "0" * 64}, {"path": "audio/p0.wav", "size": 20, "sha256": "1" * 64}], "archived": True}
    store.atomic_write_json(os.path.join(d, "manifest.json"), m)
    return f"Hist/EP{i:03d}_V{i}"

v1 = stub(1)
st = H.state(S, root); r = st["projects"][0]
check(len(st["projects"]) == 1 and r["storage"] == "drive" and r["done_n"] == 2 and len(r["steps"]) == 8 and r["total"] == 8, f"1 archived video listed from its manifest: {r['storage']}")
for i in range(2, 101): stub(i)
t = time.time(); st = H.state(S, root); dt = time.time() - t
check(len(st["projects"]) == 100 and all(p["storage"] == "drive" for p in st["projects"]), "100 archived videos listed")
check(dt < 0.3, f"100 archived rows in {dt * 1000:.0f} ms (< 300 ms, no restore, no step derivation)")
check(not os.path.exists(os.path.join(root, "channels", "Hist", "EP001_V1", "project.json")), "listing restored nothing")
sw = {p["id"]: p for p in shell_api.projects(S, root)}[v1]
check(sw["done_n"] == r["done_n"] == 2 and sw["step"] == r["step"], "frame switcher and Home agree on an archived video")
f = act(op="sto_files", id=v1); check(f["ok"] and f["state"] == "drive" and [x["path"] for x in f["files"]] == ["project.json", "audio/p0.wav"], "Files list of an archived video comes from its manifest")
check(not act(op="sto_download", id=v1, path="project.json")["ok"], "download of an archived file is refused with a reason")
nosum = stub(101, summary=False); row = [p for p in H.state(S, root)["projects"] if p["id"] == nosum][0]
check(row["no_summary"] and "no step summary" in row["status"] and row["total"] == 8, "a manifest without a summary says so (no invented counts)")

# unreachable Drive
S.drive_root = os.path.join(T, "no_such_drive")
r = act(op="open", id=v1)
for _ in range(60):
    s_ = act(op="sto_restore_status", id=v1)["status"]
    if s_["state"] != "running": break
    time.sleep(0.05)
check(s_["state"] == "error" and "manifest" in s_["error"], f"Drive unreachable: restore ends in an honest error: {s_}")
check(storage.state_of(os.path.join(root, "channels", "Hist", "EP001_V1")) == "restoring" or storage.state_of(os.path.join(root, "channels", "Hist", "EP001_V1")) in ("drive", "restoring"), "the video is still listed, nothing deleted")
S.drive_root = None
r = act(op="open", id=v1); check(not r["ok"] and "no Drive folder" in r["error"], "no Drive at all: open says so")
check(not act(op="sto_archive_many", ids=[])["ok"] is False, "archive many with nothing is fine")
S.drive_root = drive; S.engine = Engine({"paragraphs": [{"text": "x"}]}, root, None, None, None); S.dir = root; S.project = {"channel": "H", "folder": "x", "paragraphs": []}; S.engine.state = "running"
check(not act(op="sto_archive_many", ids=["Hist/EP002_V2"])["ok"], "Archive all refused while a job runs")
shutil.rmtree(T)
print(f"test_storage_home: {N} checks passed")
