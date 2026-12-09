"""Idle monitor with a fake clock: defaults 20/10 min, editable limits, snooze, never during a job / open video / file not on Drive, policy off, no threads."""
import os, sys, threading
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio.idle import IdleMonitor

N = 0
def check(c, msg):
    global N
    N += 1
    if not c:
        print("FAIL:", msg); sys.exit(1)

now = [1000.0]; im = IdleMonitor(clock=lambda: now[0])
P = {"auto_archive": "ask", "video_idle_minutes": 20, "models": {"voice": {"idle_minutes": 10, "policy": "ask"}, "checker": {"idle_minutes": 10, "policy": "ask"}, "aligner": {"idle_minutes": 10, "policy": "off"}}}
V = [{"id": "H/a", "title": "Ep1", "mtime": 1000.0, "on_drive_ok": True, "size": 5}, {"id": "H/b", "title": "Ep2", "mtime": 1000.0, "on_drive_ok": True, "size": 7}]
M = [{"kind": k, "loaded": True} for k in ("voice", "checker", "aligner")]
def due(**kw): return {d["key"]: d for d in im.due(P, kw.pop("videos", V), kw.pop("models", M), **kw)}
threads = threading.active_count()
check(due() == {}, "nothing due at t0")
now[0] += 19 * 60; check(not any(k.startswith("video:") for k in due()), "video not due at 19 min")
now[0] += 60; d = due(); check("video:H/a" in d and d["video:H/a"]["policy"] == "ask", "video due at 20 min")
check("model:voice" in d and "model:checker" not in d and "model:aligner" not in d, "voice due at 10 min; the pinned checker is never listed; aligner policy off never")
check(threading.active_count() == threads, "no thread started")
check("video:H/a" not in due(open_id="H/a") and "video:H/b" in due(open_id="H/a"), "never the open video")
check(not any(k.startswith("model:") for k in due(job_running=True)), "no model unload while any job runs")
check(not any(k.startswith("model:") for k in due(busy=True)), "no model unload while the open video is busy")
V2 = [dict(V[0], on_drive_ok=False), V[1]]; check("video:H/a" not in due(videos=V2) and "video:H/b" in due(videos=V2), "never a video with files not on Drive")
im.touch("video:H/a"); check("video:H/a" not in due(), "touch (opened/worked on) resets the idle time")
im.snooze("model:voice", 10); check("model:voice" not in due(), "snoozed model quiet")
now[0] += 9 * 60; check("model:voice" not in due(), "still snoozed")
now[0] += 61; check("model:voice" in due(), "snooze over, due again")
P["models"]["voice"]["idle_minutes"] = 60; check("model:voice" not in due(), "limit editable per kind")
P["auto_archive"] = "off"; check(not any(k.startswith("video:") for k in due()), "video policy Manual (off): never due")
P["auto_archive"] = "auto"; P["video_idle_minutes"] = 1; check(due()["video:H/b"]["policy"] == "auto", "auto policy reported as auto")
check("video:H/b" not in due(videos=[dict(V[1], local=False)]), "archived videos are not loaded")
check(not any(k.startswith("model:") for k in due(models=[dict(m, loaded=False) for m in M])), "unloaded models never due")
# never_auto (USER 2026-12-09): the real voice model is never offered for auto-unload; other kinds still are
im2 = IdleMonitor(clock=lambda: now[0], never_auto=("voice",)); [im2.touch("model:" + k) for k in ("voice", "aligner")]; now[0] += 3 * 3600
P2 = {"auto_archive": "off", "models": {"voice": {"idle_minutes": 10, "policy": "ask"}, "aligner": {"idle_minutes": 10, "policy": "ask"}}}
d2 = {x["key"] for x in im2.due(P2, [], [{"kind": "voice", "loaded": True}, {"kind": "aligner", "loaded": True}])}
check("model:voice" not in d2 and "model:aligner" in d2, f"never_auto keeps the voice model out of the idle list: {d2}")
print(f"test_idle: {N} checks passed")
