"""v3-22 server pieces: notebook link (validation, stored next to the other settings without touching them, damaged file refused), diag_dump (read-only, no secrets), colab_smoke framework,
zip contents. Temp roots only; the fake settings.json uses a made-up key, never a real contact."""
import json, os, sys, tempfile, shutil, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import diag, settings_api as SA, shell_api, store, vidguard
from studio.jobs import Engine
from studio.models import Models
from studio.session import Session
import make_zip

N = 0
def check(c, msg):
    global N
    N += 1
    if not c:
        print("FAIL:", msg); sys.exit(1)

T = tempfile.mkdtemp(); root = os.path.join(T, "local"); os.makedirs(root)
S = Session(root, lambda p, d: Engine(p, d, None, None, None))
def act(**a): return shell_api.act(S, root, a)
OK = "https://colab.research.google.com/drive/1AbC_dEf-123?usp=sharing"
# ---- validation
check(SA.clean_notebook_url("  " + OK + " ") == OK, "trimmed https colab link accepted")
check(SA.clean_notebook_url("") == "" and SA.clean_notebook_url(None) == "", "empty clears")
for bad in ("http://colab.research.google.com/drive/x", "https://evil.example/colab.research.google.com", "https://colab.research.google.com.evil.example/x", "https://user:pw@colab.research.google.com/x", "https://colab.research.google.com:8443/x",
            "javascript:alert(1)", "colab.research.google.com/drive/x", OK + " extra", "https://colab.research.google.com/" + "a" * 600, "https://colab.research.google.com/a\nb"):
    try:
        SA.clean_notebook_url(bad); check(False, f"refused: {bad[:40]!r}")
    except ValueError as e:
        check("https://colab.research.google.com/" in str(e), f"refusal tells what to paste: {bad[:30]!r}")
# ---- stored next to other keys, which stay exactly as they are
p = os.path.join(S.shared, "settings.json")
json.dump({"other_key": "keep-me", "n": 3}, open(p, "w"))
check(SA.notebook_get(S) == "", "none saved yet")
r = act(op="set_notebook", url=OK); check(r["ok"] and r["notebook"] == OK, str(r))
d = json.load(open(p)); check(d == {"other_key": "keep-me", "n": 3, "notebook_url": OK}, "other keys untouched")
check(act(op="set_connection")["notebook"] == OK and SA.connection(S)["notebook"] == OK, "Connection card data carries the link")
r = act(op="set_notebook", url="https://example.com/x"); check(not r["ok"] and "colab.research.google.com" in r["error"] and json.load(open(p))["notebook_url"] == OK, "a bad link is refused and the saved one stays")
r = act(op="set_notebook", url=""); check(r["ok"] and r["notebook"] == "" and json.load(open(p)) == {"other_key": "keep-me", "n": 3}, "Remove deletes only that key")
open(p, "w").write("{ not json")
r = act(op="set_notebook", url=OK); check(not r["ok"] and "damaged" in r["error"] and os.path.exists(p + ".damaged") and "{ not json" == open(p + ".damaged").read(), f"damaged settings.json: refused, raw kept: {r}")
check(SA.notebook_get(S) == "", "a damaged file reads as no link, no crash")
os.remove(p + ".damaged")
os.remove(p) if os.path.exists(p) else None
# a hand-edited bad value in the file is never used
json.dump({"notebook_url": "javascript:alert(1)"}, open(p, "w")); check(SA.notebook_get(S) == "", "a bad value on disk is ignored")
check(vidguard.READ_OPS >= {"model_status", "set_connection", "diag_dump"}, "new reads are in READ_OPS (a stale tab can still read)")
# the link and contact never appear in logs of the dump
json.dump({"notebook_url": OK, "wikimedia_contact": "someone@example.invalid"}, open(p, "w"))
# ---- diag_dump
M = Models(loaders={k: (lambda: object()) for k in ("voice", "checker", "aligner")}); M.load(); S.models = M
import logging, logging.handlers
lf = os.path.join(T, "studio.log"); h = logging.FileHandler(lf); logging.getLogger("studio").addHandler(h)
with open(lf, "w") as f:
    f.write("ok line\nlogin password=abc123 attempt\ncontact someone@example.invalid failed\n" + "".join(f"line {i}\n" for i in range(500)))
before = json.dumps(sorted(os.listdir(root)))
r = act(op="diag_dump", pip=False); dg = r["diag"]
check(r["ok"] and dg["models"][0]["kind"] == "voice" and dg["code"]["files"] > 50 and dg["open_video"] is None and "python" in dg, "diag has models, code fingerprint, no open video")
txt = json.dumps(dg)
check("someone@example.invalid" not in txt and "abc123" not in txt and "wikimedia" not in txt.lower() and OK not in txt, "no contact, no password line, no settings.json content")
check(len(dg["log"]["lines"]) == 200 and dg["log"]["lines"][-1] == "line 499", "last 200 log lines")
check(json.dumps(sorted(os.listdir(root))) == before, "read-only: nothing written")
logging.getLogger("studio").removeHandler(h)
S.new_video("History", 1, "Roads", ["One.", "Two."], None)
dg = act(op="diag_dump")["diag"]; check(dg["open_video"]["paragraphs"] == 2 and dg["open_video"]["id"].endswith("EP01_Roads"), "open video id and paragraphs")
# ---- smoke framework
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import colab_smoke as CS
out = []
import io, contextlib
buf = io.StringIO()
drv = os.path.join(T, "drive"); os.makedirs(drv)
env = {"ROOT": drv, "models": M, "mount": drv}
steps = (("drive", CS.step_drive), ("models", CS.step_models), ("boom", lambda e: 1 / 0), ("video", lambda e: {"ok": True, "skipped": "no voice"}))
with contextlib.redirect_stdout(buf):
    res = CS.run(env, steps=steps)
line = [l for l in buf.getvalue().splitlines() if l.startswith("SMOKE ")]
check(len(line) == 1 and json.loads(line[0][6:])["steps"]["drive"]["sha256_same"], "one SMOKE line with the drive step result")
check(res["steps"]["boom"]["ok"] is False and "ZeroDivisionError" in res["steps"]["boom"]["error"] and res["ok"] is False, "a failing step is a result, not a crash, and makes ok false")
check(res["skipped"] == ["video"] and set(res["steps"]["models"]["models"]) == {"voice", "checker", "aligner"}, "skipped steps are listed; models step reports all three")
f = os.path.join(drv, f"smoke_{res['date']}.json"); check(os.path.exists(f) and json.load(open(f))["steps"]["models"]["ok"], "result file written next to the Drive folder")
check(not os.path.exists(os.path.join(drv, ".smoke_tmp")), "the drive step cleans its temp file")
# ---- zip carries colab_smoke.py
names = {os.path.relpath(x, make_zip.HERE) for x in make_zip.files()}
check("colab_smoke.py" in names and any(n.startswith("studio/diag.py") for n in names), "zip contains colab_smoke.py and studio/diag.py")
shutil.rmtree(T, ignore_errors=True)
print(f"test_colab_honesty: {N} checks passed")
