"""v3-20 UX-02: the Script start form can pick a SAVED look; create sets the video's look (look.json `chosen`), remembers it as the next default; a missing look is refused before anything
is made; with no look the video is created as before (Look still to choose). The Look pre-gate: a chosen look satisfies the Scenes gate and the Look step reads done. Plain script."""
import sys, os, tempfile, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import script_step_api as A, looks, steps as T, store
from studio.session import Session
from studio.jobs import Engine
root = tempfile.mkdtemp(); S = Session(root, lambda p, d: Engine(p, d, None, None, None))
act = lambda **a: A.act(S, root, a)
lk = looks.starter_looks()[0]; lid = looks.save_saved(root, lk)
i = act(op="init"); assert i["ok"] and [x["id"] for x in i["looks"]] == [lid] and i["looks"][0]["name"] == lk["name"] and i["last_look"] is None, (i.get("looks"), i.get("last_look"))
base = dict(channel="History", number=1, title="With look", text="One paragraph here.", voice="")
# a look that does not exist: refused, no video made
r = act(op="create", **base, look="no-such-look"); assert r["ok"] is False and "look" in r["errors"], r
assert not os.path.exists(os.path.join(root, "channels")) or not os.listdir(os.path.join(root, "channels")), "a video was made for a refused look"
# with a saved look: video made, look chosen
r = act(op="create", **base, look=lid); assert r["ok"] and not r.get("note"), r
d = looks.read_video(S.dir)["data"]; assert d["chosen"] and d["chosen"]["id"] == lid and d["chosen"]["name"] == lk["name"], d["chosen"]
facts = T.facts_open(S); assert facts["look_chosen"] and facts["look_name"] == lk["name"] and facts["look_gate"], facts          # the Scenes gate is satisfied; the Look step itself stays locked until Voice is done (step order), then shows this look
assert act(op="init")["last_look"] == lid                                                         # next new video starts with this look
# without a look: as before (chosen stays empty, Scenes waits for a look)
S.close_video(); r = act(op="create", **dict(base, number=2, title="No look")); assert r["ok"], r
d = looks.read_video(S.dir)["data"]; assert d["chosen"] is None and d["era"] if "era" in d else d["chosen"] is None
# last_look pointing at a deleted look is not offered
store.save_default(root, "last_look", {"id": "gone"}); assert act(op="init")["last_look"] is None
print("hardening look OK")
