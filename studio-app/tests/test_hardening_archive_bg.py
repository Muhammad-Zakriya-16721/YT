"""v3-20 B5: archive as a background job. The start call returns at once with a running job; polling ends with done/failed lists; a refused video is listed and the others continue;
a second job is refused while one runs; the local copy is only removed after the Drive copy verified (same archive() as before). Plain script."""
import sys, os, tempfile, time, threading; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import numpy as np
from studio import storage, storage_api as SA
from studio.jobs import Engine
from studio.session import Session

root, drive = tempfile.mkdtemp(), tempfile.mkdtemp(); storage.ALLOW_SAME_DEVICE = True; storage.mark_drive(drive)
hub = storage.SyncHub(root, drive)
S = Session(root, lambda p, d: Engine(p, d, None, None, None, sync=hub.queue_for(d))); S.drive_root, S.hub = drive, hub
S.new_video("H", 1, "One", ["a one."], None); v1 = "H/" + os.path.basename(S.dir)
S.new_video("H", 2, "Two", ["a two."], None); v2 = "H/" + os.path.basename(S.dir)
S.new_video("H", 3, "Three", ["a three."], None); v3 = "H/" + os.path.basename(S.dir)      # stays open
for _ in range(8): hub.run_once()
gate = threading.Event(); real = storage.archive_video
def slow(*a, **k):
    gate.wait(10); return real(*a, **k)
storage.archive_video = slow
t0 = time.time(); r = SA.archive_bg(S, root, [v1, v2, v3, "H/EP99_missing"]); assert time.time() - t0 < 2, "start must return at once"
assert r["status"]["state"] == "running", r
try: SA.archive_bg(S, root, [v1]); raise SystemExit("second job accepted while one runs")
except storage.StorageError as e: assert "already running" in str(e), e
assert not os.path.exists(os.path.join(root, "channels", v1, ".archived")) and storage.state_of(os.path.join(root, "channels", v1)) == "local"      # nothing removed before the copy ran
gate.set()
for _ in range(100):
    p = SA.archive_poll(S)
    if p["status"]["state"] != "running": break
    time.sleep(0.1)
assert p["status"]["state"] == "done", p
assert sorted(p["done"]) == sorted([v1, v2]) and sorted(f["id"] for f in p["failed"]) == sorted([v3, "H/EP99_missing"]), p          # open video and unknown id refused, the rest went through
assert storage.state_of(os.path.join(root, "channels", v1)) == "drive" and storage.state_of(os.path.join(root, "channels", v3)) == "local"
assert p["bytes"] > 0 and p["asked"] == 4
# the shell op names work and an empty list is refused clearly
from studio import shell_api
assert shell_api.act(S, root, {"op": "sto_archive_poll"})["ok"]
r = shell_api.act(S, root, {"op": "sto_archive_bg", "ids": []}); assert r["ok"] is False and "Nothing" in r["error"], r
print("hardening archive_bg OK")
