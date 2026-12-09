"""B2 (v3-20) also covers the GIF studio (v3-12): its server function goes through vidguard, its page through Studio.guard, and a write from a tab that shows another video is refused."""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio")
ui = open(os.path.join(H, "gif_ui.py"), encoding="utf-8").read()
js = open(os.path.join(H, "static", "gif_page.js"), encoding="utf-8").read()
assert "vidguard.run(S, a," in ui, "gif_ui.act is not wrapped by vidguard"
assert "Studio.guard('gif'" in js, "gif_page.js call() does not use Studio.guard"
import numpy as np
from studio import vidguard, gif_api
from studio.jobs import Engine
from studio.session import Session
root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, lambda *a, **k: (np.zeros(10, np.float32), 24000), None, None))
S.new_video("History", 1, "V1", ["One paragraph of text here."], "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
stale = vidguard.run(S, {"op": "set", "settings": {"width": 320}, "_vid": "channels/History/Other"}, lambda a: gif_api.act(S, root, a))
assert stale["ok"] is False and stale["stale"] is True, stale
assert gif_api.read_cfg(S)["settings"]["width"] == 480                     # nothing was written
fresh = vidguard.run(S, {"op": "set", "settings": {"width": 320}, "_vid": vidguard.vid(S)}, lambda a: gif_api.act(S, root, a))
assert fresh["ok"] and gif_api.read_cfg(S)["settings"]["width"] == 320
read = vidguard.run(S, {"op": "state", "_vid": "channels/History/Other"}, lambda a: gif_api.act(S, root, a))
assert read["ok"] and read["vid"] == vidguard.vid(S)                        # reads are never refused and say which video they show
print("hardening vidguard gif OK")
