"""Home screen data: project list with stage flags, newest first; opening only known projects."""
import sys, os, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import json, time
from studio import home_api as H
from studio.session import Session
from studio.jobs import Engine
root = tempfile.mkdtemp()
assert H.list_projects(root) == []
S = Session(root, lambda proj, d: Engine(proj, d, None, None, None))
assert H.state(S, root) == {"open": False, "current": None, "title": None, "projects": [], "stages": H.STAGES}
S.new_video("History", 1, "First video", ["One.", "Two."], None)
time.sleep(0.05)
S.new_video("History", 2, "Second video", ["Three."], None)
st = H.state(S, root)
assert st["open"] and st["title"] == "Second video" and st["current"] == "History/EP02_Second_video", st
ids = [p["id"] for p in st["projects"]]
assert ids == ["History/EP02_Second_video", "History/EP01_First_video"], ids               # newest first
p = st["projects"][1]
assert p["flags"] == [True, False, False, False, False] and p["next"] == "Voice" and p["paras"] == 2 and p["edited"].startswith("Today")
# stage flags follow the files: a scene plan section marks Visuals, final.mp4 marks Render
d = os.path.join(root, "channels", "History", "EP01_First_video")
json.dump({"scene_plan": {}, "package": {}}, open(os.path.join(d, "sections.json"), "w")); open(os.path.join(d, "final.mp4"), "w").close()
p = [x for x in H.list_projects(root) if x["id"].endswith("EP01_First_video")][0]
assert p["flags"] == [True, False, True, True, True] and p["next"] == "Voice", p
# a broken project file is listed as unreadable, not a crash
bad = os.path.join(root, "channels", "History", "EP03_Broken"); os.makedirs(bad); open(os.path.join(bad, "project.json"), "w").write("{nope")
assert any(x.get("broken") for x in H.list_projects(root))
# opening: only ids from the list are accepted (no path tricks)
assert H.open_project(S, root, "../../etc") == {"ok": False, "error": "unknown project"}
assert H.open_project(S, root, "History/EP01_First_video") == {"ok": True} and S.project["title"] == "First video"
print("test_home_api OK")
