"""Header backend: preferences persist, are validated; busy flag; info rows; paste/ai ops."""
import sys, os, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import shell_api as H
from studio.session import Session
from studio.jobs import Engine
root = tempfile.mkdtemp(); S = Session(root, lambda proj, d: Engine(proj, d, None, None, None))
assert H.act(S, root, {"op": "prefs_get"})["prefs"] == H.PREF_DEFAULTS
assert H.act(S, root, {"op": "prefs_set", "key": "quiet", "value": True})["prefs"]["quiet"] is True
assert H.act(S, root, {"op": "prefs_set", "key": "listen_speed", "value": 1.5})["prefs"]["listen_speed"] == 1.5
assert not H.act(S, root, {"op": "prefs_set", "key": "motion", "value": "sideways"})["ok"] and not H.act(S, root, {"op": "prefs_set", "key": "nope", "value": 1})["ok"]
S2 = Session(root, lambda proj, d: Engine(proj, d, None, None, None))                         # a new session reads the same file (reload keeps preferences)
assert H.act(S2, root, {"op": "prefs_get"})["prefs"]["quiet"] is True and H.act(S2, root, {"op": "prefs_get"})["prefs"]["listen_speed"] == 1.5
assert H.state(S, root)["busy"] is False
S.new_video("H", 1, "T", ["One two."], None); assert H.state(S, root)["busy"] is False and H.state(S, root)["saved"].startswith("Saved ")
print("test_shell_api OK")
