"""v3-20: B6 unique Drive temp names, B7 locked `failed`, B16 schema type, B17 bad preset skipped, B12 launch refuses a public link without a login. Plain script."""
import sys, os, tempfile, json, threading; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import store, storage, app as appmod
# B6: two copies to the same Drive target never use the same temp name (archive and the sync thread)
d = tempfile.mkdtemp(); src = os.path.join(d, "a.txt"); open(src, "w").write("hello"); seen = []
def spy(s, t): seen.append(t); import shutil; shutil.copy2(s, t)
dst = os.path.join(d, "drive", "a.txt")
storage._copy_verified(src, dst, copy=spy); storage._copy_verified(src, dst, copy=spy)
assert len(seen) == 2 and seen[0] != seen[1] and all(os.path.basename(t).startswith(".tmp_") for t in seen), seen
q = store.SyncQueue(d, os.path.join(d, "r2")); names = []
q._copy = lambda s, t: (names.append(t), __import__("shutil").copy2(s, t)); q.enqueue("a.txt"); q.run_once(); q.enqueue("a.txt"); q.run_once()
assert len(names) == 2 and names[0] != names[1], names
# B7: the failure counters are read under the queue lock
class Spy(dict):
    def values(self):
        assert q._lk._is_owned(), "failed read without the lock"
        return super().values()
q.failed = Spy({"x": 3})
assert q.failed_counts() == [3]
hub = storage.SyncHub(d, None); hub.queues = {d: q}
assert hub.status()["failing"] == 1
# B16: a text schema is a ValueError (callers catch ValueError), not a TypeError
p = os.path.join(d, "p.json"); json.dump({"schema": "1"}, open(p, "w"))
try: store.load_project(p); raise SystemExit("schema '1' accepted")
except ValueError: pass
json.dump({"schema": 1, "x": 1}, open(p, "w")); assert store.load_project(p)["x"] == 1
# B17: one damaged preset does not break the list
store.save_preset(d, "voice", "Good", {"a": 1}); store.save_preset(d, "voice", "Other", {"a": 2})
open(os.path.join(d, "presets", "voice", "broken.json"), "w").write("{nope")
json.dump([1], open(os.path.join(d, "presets", "voice", "list.json"), "w"))
assert store.list_presets(d, "voice") == ["Good", "Other"], store.list_presets(d, "voice")
# B12: share without a real login is refused before anything starts
for bad in (None, ("", "x"), ("u", ""), ("u", "  "), ("u",), 5):
    try: appmod.launch(tempfile.mkdtemp(), None, share=True, login=bad); raise SystemExit(f"share=True accepted login={bad!r}")
    except ValueError as e: assert "login" in str(e), e
# C8: a Drive listing error in one channel is reported and skipped; the other channels are still listed (the app starts)
r2, d2 = tempfile.mkdtemp(), tempfile.mkdtemp(); storage.ALLOW_SAME_DEVICE = True; storage.mark_drive(d2)
os.makedirs(d2 + "/channels/Good/EP01_A"); os.makedirs(d2 + "/channels/Bad")
json.dump({"format": storage.FORMAT, "title": "A", "channel": "Good", "files": []}, open(d2 + "/channels/Good/EP01_A/manifest.json", "w"))
_ld = os.listdir
def _flaky(p):
    if str(p).endswith("Bad"): raise OSError(5, "Input/output error")
    return _ld(p)
os.listdir = _flaky
try: errs = []; made = storage.sync_stubs(r2, d2, errors=errs)
finally: os.listdir = _ld
assert made == ["Good/EP01_A"] and errs == ["Bad: Input/output error"], (made, errs)
print("hardening misc OK")
