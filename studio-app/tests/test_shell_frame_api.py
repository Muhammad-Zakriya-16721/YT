"""Server side of the v3 frame (shell_api): poll (derived steps + job states, no gr.Timer), projects (switcher rows), new (ALWAYS blank), format (new short = 9:16), close_video rules."""
import sys, os, tempfile, json, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import shell_api as SA, steps as T
from studio.session import Session
from studio.jobs import Engine
root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, None, None, None))
a = lambda op, **k: SA.act(S, root, {"op": op, **k})
# nothing open: poll still answers, steps all locked after Script, hint for Script, no jobs
r = a("poll"); st = r["state"]
assert r["ok"] and st["open"] is False and st["current"] is None and st["steps"]["current"] == "script" and st["render"]["state"] == "idle" and st["search"]["state"] == "idle" and len(st["sig"]) == 12, st
assert [s["key"] for s in st["steps"]["steps"]] == list(T.STEPS)
S.new_video("History", 1, "First video", ["One two.", "Three four."], None)
S.new_video("History", 2, "Second video", ["Five six."], None)
r = a("poll")["state"]
assert r["open"] and r["current"] == "History/EP02_Second_video" and r["title"] == "Second video" and r["steps"]["done_n"] == 1 and r["steps"]["steps"][1]["state"] == "todo", r["steps"]["steps"][:2]
sig1 = r["sig"]; assert a("poll")["state"]["sig"] == sig1                              # unchanged state = same signature (the page redraws only on a change)
# a render in memory shows in the poll, belongs to the open video only
S.render_state.update(state="running", progress=0.25, kind="draft")
r = a("poll")["state"]; assert r["render"]["state"] == "running" and r["render"]["progress"] == 0.25 and r["busy"] is True and r["sig"] != sig1
S.render_state.update(state="idle", progress=0.0, kind=None)
# switcher rows: every video, current marked, step + state + issues
rows = a("projects")["projects"]
assert [x["title"] for x in rows] == ["Second video", "First video"] and rows[0]["current"] and not rows[1]["current"] and all(x["step"] == "voice" and x["state"] == "todo" and x["issues"] == 0 for x in rows), rows
# format: a new short is 9:16 (the frame sets it after Start process)
assert a("format", aspect="9:16")["ok"] and S.get("render").aspect == "9:16" and a("format", aspect="4:3")["ok"] is False
# new: ALWAYS blank. Nothing of the open video is kept, nothing on disk changes, the next poll says so.
before = sorted(os.listdir(os.path.join(root, "channels", "History")))
r = a("new"); assert r["ok"] and r["state"]["open"] is False and r["state"]["current"] is None and S.dir is None and S.project is None and S.engine is None
assert sorted(os.listdir(os.path.join(root, "channels", "History"))) == before and a("format", aspect="16:9")["ok"] is False
assert a("poll")["state"]["steps"]["steps"][0]["state"] == "todo"
# open after new works and the state carries the poll too
r = a("open", id="History/EP01_First_video"); assert r["ok"] and r["state"]["open"] and r["state"]["title"] == "First video" and "steps" in r["state"] and "projects" in r["state"]
# a render of a previous video never shows on the next one
S.render_state.update(state="done", progress=1.0, out="x.mp4"); S.open_video("History", 2, "Second video"); assert a("poll")["state"]["render"]["state"] == "idle"
# close_video refuses while a render runs (same rule as switching), and leaves the video open
S.render_state.update(state="running"); S._rt = type("T", (), {"is_alive": lambda self: True})()
r = a("new"); assert r["ok"] is False and "render is running" in r["error"] and S.dir is not None, r
S._rt = None; S.render_state.update(state="idle")
assert a("voices")["n"] == 0
assert a("nope")["ok"] is False
print("test_shell_frame_api OK")
