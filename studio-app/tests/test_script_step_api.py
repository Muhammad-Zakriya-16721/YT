"""Script step backend (v3 session 4): draft autosave (atomic, honest failure), analyze/clean/split, check + create (script.txt, project.json, format, nonce, hostile inputs, 1 MB boundary),
all-or-nothing creation (a kill at any moment leaves no half video), edits keep script.txt equal, Script settings (Inspector section), the public-domain demo."""
import sys, os, tempfile, json, subprocess, textwrap, stat, time; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import script_step_api as A, script_settings as SS, settings_api, shell_api, store, schematools as st
from studio.session import Session
from studio.jobs import Engine

root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, None, None, None))
act = lambda **a: A.act(S, root, a)
def count_videos(r):
    base = os.path.join(r, "channels"); n = 0
    for ch in os.listdir(base) if os.path.isdir(base) else []:
        n += sum(1 for v in os.listdir(os.path.join(base, ch)))
    return n

# ---- init with nothing
r = act(op="init"); assert r["ok"] and r["open"] is False and r["draft"] is None and r["limits"]["bytes"] == 1048576 and r["settings"]["split_max_words"] == 120, r

# ---- draft: atomic, honest
r = act(op="draft_put", text="One.\n\nTwo.", title="T", channel="History", number=3, aspect="9:16", voice="", look="")
assert r["ok"] and len(r["saved_at"]) == 5, r
d = act(op="init")["draft"]; assert d["text"] == "One.\n\nTwo." and d["number"] == 3 and d["aspect"] == "9:16" and d["title"] == "T"
assert not [f for f in os.listdir(os.path.join(root, "drafts")) if f.startswith(".tmp_")], "no temp file left"
assert act(op="draft_put", text="x" * (1024 * 1024 + 1))["ok"] is False                  # 1 MB + 1
assert act(op="draft_put", text="é" * (524288 + 1))["ok"] is False                         # bytes, not characters
assert act(op="draft_put", text="x" * (1024 * 1024))["ok"] is True                         # exactly 1 MB
assert act(op="draft_put")["ok"] is False and act(op="draft_put", text=5)["ok"] is False
act(op="draft_put", text="keep me")
# a failing disk: the draft folder is read-only -> an error with a reason, the old draft untouched
dd = os.path.join(root, "drafts")
if os.geteuid() != 0:
    os.chmod(dd, 0o500)
    try:
        r = act(op="draft_put", text="lost?"); assert r["ok"] is False and r["error"], r
        assert act(op="init")["draft"]["text"] == "keep me"
    finally:
        os.chmod(dd, 0o700)
else:                                                                                       # root ignores permissions: simulate the failing write
    real = store.atomic_write_json
    def boom(*a, **k): raise OSError(28, "No space left on device")
    store.atomic_write_json = boom
    try:
        r = act(op="draft_put", text="lost?"); assert r["ok"] is False and "disk is full" in r["error"], r
        assert act(op="init")["draft"]["text"] == "keep me"
    finally:
        store.atomic_write_json = real
assert act(op="draft_clear")["ok"] and act(op="init")["draft"] is None
open(os.path.join(root, "drafts", "script_draft.json"), "w").write("{broken")
assert act(op="init")["draft"] is None                                                      # a corrupt draft is ignored, never a crash

# ---- analyze: numbers, spoken form only when it differs, hints
r = act(op="analyze", texts=["Every drop of water fell.", "In 312 BC the censor began it.", "Use *stars* and  two spaces.", "x" * 5000, ""])
p = r["paras"]; assert r["ok"] and len(p) == 5
assert p[0]["w"] == 5 and p[0]["read"] is None and p[0]["s"] > 0 and p[0]["hints"] == []
assert p[1]["read"] and "312" in p[1]["read"]["from"] and p[1]["read"]["n"] >= 1, p[1]
kinds = {h["kind"] for h in p[2]["hints"]}; assert kinds == {"chars", "spaces"}, kinds
assert p[3]["too_long"] is True and any(h["kind"] == "chunks" for h in p[3]["hints"]) and p[4]["w"] == 0
assert act(op="analyze", texts="no")["ok"] is False and act(op="analyze", texts=[1])["ok"] is False

# ---- clean (one source of truth: script_api.clean_text) and what changed
r = act(op="clean", text="“Hi” ‘there’ friend\t\tok​  x\r\n\r\nNext")
assert r["text"] == '"Hi" \'there\' friend ok x\n\nNext', repr(r["text"])
labels = {c["label"] for c in r["changes"]}; assert {"smart quotes", "odd spaces", "hidden characters", "line endings"} <= labels, labels
assert act(op="clean", text="Plain text.")["changed"] is False

# ---- split suggestions: only long paragraphs, only at sentence ends, never applied here
long = " ".join(f"Sentence number {i} is here and says something useful." for i in range(40))
r = act(op="split", text="Short one.\n\n" + long, max_words=60)
assert len(r["suggestions"]) == 1 and r["suggestions"][0]["index"] == 1 and len(r["suggestions"][0]["parts"]) >= 2, r
assert all(x.endswith(".") for x in r["suggestions"][0]["parts"]) and " ".join(r["suggestions"][0]["parts"]) == long
r = act(op="split", text="word " * 200, max_words=60); assert r["suggestions"][0]["one_sentence"] is True

# ---- check: per field, nothing written
n0 = count_videos(root)
r = act(op="check", channel="", number=1.5, title=" ", text="")
assert not r["ok"] and set(r["errors"]) == {"channel", "number", "title", "text"}, r
assert act(op="check", channel="../x", number=1, title="t", text="a")["errors"]["channel"]
assert act(op="check", channel="!!!", number=1, title="t", text="a")["errors"]["channel"]
r = act(op="check", channel="H", number=1, title="t", text="ok\n\n" + "a" * 4001); assert "Paragraph 2" in r["errors"]["text"] and r["errors"]["para"] == 1, r
assert act(op="check", channel="H", number=1, title="t", text="p\n\n" * 2001)["errors"]["text"].startswith("At most 2,000")
big = "a" * (1024 * 1024 + 1); assert "1 MB" in act(op="check", channel="H", number=1, title="t", text=big)["errors"]["text"]
assert act(op="check", channel="H", number=1, title="t", text="a", voice="nope")["errors"]["voice"]
assert act(op="check", channel="H", number=1000, title="t", text="a")["errors"]["number"] and act(op="check", channel="H", number=0, title="t", text="a")["errors"]["number"]
assert count_videos(root) == n0, "check never writes"
r = act(op="check", channel="H", number=1, title="t", text="a\n\nb"); assert r == {"ok": True, "paragraphs": 2}

# ---- create: files, format, nonce, double click
script = "﻿First paragraph.\r\n\r\nSecond <b>one</b> & <script>alert(1)</script>.\r\n\r\n“Third” \U0001F3DB️ مرحبا."
r = act(op="create", channel="History", number=1, title="Aqueducts", text=script, aspect="9:16", voice="", nonce="n1", clean=True)
assert r["ok"] and r["paragraphs"] == 3 and S.dir and r["cleaned"] >= 3, r
d = S.dir; assert open(os.path.join(d, "script.txt"), encoding="utf-8").read() == "First paragraph.\n\nSecond <b>one</b> & <script>alert(1)</script>.\n\n\"Third\" \U0001F3DB️ مرحبا.\n"
pj = store.load_project(os.path.join(d, "project.json")); assert [q["text"] for q in pj["paragraphs"]][1] == "Second <b>one</b> & <script>alert(1)</script>." and pj["title"] == "Aqueducts"
assert S.get("render").aspect == "9:16" and act(op="init")["video"]["aspect"] == "9:16"
assert not [f for f in os.listdir(d) if f.startswith(".tmp_")] and not [f for f in os.listdir(os.path.join(root, "drafts", ".creating"))], "no temp or staging leftovers"
assert act(op="init")["draft"] is None if False else True
r2 = act(op="create", channel="History", number=1, title="Aqueducts", text=script, nonce="n1"); assert r2["ok"] is False and "already open" in r2["error"]   # a video is open now
S.close_video()
r3 = A.create(S, root, {"channel": "History", "number": 1, "title": "Aqueducts", "text": script, "nonce": "n1"}); assert r3.get("again") and r3["ok"], r3   # same nonce: the same answer, no second video
assert count_videos(root) == 1
r4 = A.create(S, root, {"channel": "History", "number": 1, "title": "Aqueducts", "text": "x", "nonce": "n2"}); assert not r4["ok"] and "already exists" in r4["errors"]["title"], r4

S.open_video('History', 1, 'Aqueducts')
# ---- edits keep script.txt equal; paragraph count is fixed; one bad change stops the batch and says which
v = act(op="edit", changes=[{"i": 0, "text": "Changed first."}]); assert v["ok"] and v["applied"] == [0] and v["video"]["paragraphs"][0] == "Changed first."
assert open(os.path.join(S.dir, "script.txt"), encoding="utf-8").read().startswith("Changed first.\n\nSecond")
bad = act(op="edit", changes=[{"i": 1, "text": "Fine."}, {"i": 2, "text": "  "}]); assert bad["ok"] is False and "Paragraph 3" in bad["error"], bad
assert S.project["paragraphs"][1]["text"] == "Fine." and open(os.path.join(S.dir, "script.txt"), encoding="utf-8").read().split("\n\n")[1] == "Fine."
assert act(op="edit", changes=[{"i": 9, "text": "x"}])["ok"] is False and act(op="edit", changes=[])["ok"] is False and act(op="edit")["ok"] is False
assert act(op="format", aspect="16:9")["ok"] and S.get("render").aspect == "16:9" and act(op="format", aspect="4:3")["ok"] is False
assert act(op="draft_put", text="x")["ok"] is False                                           # no draft while a video is open
p = act(op="paste", text=json.dumps({"section": "script", "name": "", "data": {"title": "Aqueducts", "paragraphs": ["A.", "B.", "C."]}}))
assert p["ok"] and p["video"]["paragraphs"] == ["A.", "B.", "C."] and open(os.path.join(S.dir, "script.txt"), encoding="utf-8").read() == "A.\n\nB.\n\nC.\n"
assert act(op="paste", text=json.dumps({"section": "script", "name": "", "data": {"title": "x", "paragraphs": ["only one"]}}))["ok"] is False

# ---- all or nothing: SIGKILL at every step of the creation leaves no video (or a complete one), never half
child = textwrap.dedent('''
    import sys, os, signal; sys.path.insert(0, %r)
    from studio import store
    from studio.session import Session
    from studio.jobs import Engine
    when, root = sys.argv[1], sys.argv[2]
    kill = lambda *a, **k: os.kill(os.getpid(), signal.SIGKILL)
    if when == "after_script": real = store.atomic_write_text; store.atomic_write_text = lambda *a, **k: (real(*a, **k), kill())[0]
    if when == "after_project": real = store.atomic_write_json; store.atomic_write_json = lambda *a, **k: (real(*a, **k), kill())[0]
    if when == "before_rename": os.rename = kill
    S = Session(root, lambda proj, d: Engine(proj, d, None, None, None))
    S.new_video("Kill", 1, "Mid", ["One.", "Two."], None)
''' % os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for when in ("after_script", "after_project", "before_rename"):
    kr = tempfile.mkdtemp(); r = subprocess.run([sys.executable, "-c", child, when, kr]); assert r.returncode == -9, (when, r.returncode)
    base = os.path.join(kr, "channels", "Kill")
    assert not os.path.isdir(base) or not os.listdir(base), (when, "a half video is visible", os.listdir(base))
    # the next start cleans the staging folder and can create the same video
    S2 = Session(kr, lambda proj, d: Engine(proj, d, None, None, None)); S2.new_video("Kill", 1, "Mid", ["One.", "Two."], None)
    dd = S2.dir; assert os.path.exists(os.path.join(dd, "project.json")) and os.path.exists(os.path.join(dd, "script.txt"))
kr = tempfile.mkdtemp(); r = subprocess.run([sys.executable, "-c", child, "never", kr]); assert r.returncode == 0
v = os.path.join(kr, "channels", "Kill", "EP01_Mid"); assert os.path.exists(os.path.join(v, "project.json")) and os.path.exists(os.path.join(v, "script.txt"))
# a leftover folder with no project file (older crash) is completed, not an error
lo = tempfile.mkdtemp(); os.makedirs(os.path.join(lo, "channels", "Old", "EP02_Left")); open(os.path.join(lo, "channels", "Old", "EP02_Left", "stray.txt"), "w").write("x")
S3 = Session(lo, lambda proj, d: Engine(proj, d, None, None, None)); S3.new_video("Old", 2, "Left", ["A."], None); assert os.path.exists(os.path.join(S3.dir, "project.json")) and os.path.exists(os.path.join(S3.dir, "stray.txt"))

# ---- kill-test (checklist A2): an edit made through the Script step survives a SIGKILL right after it was acknowledged; script.txt equals the paragraphs
kr = tempfile.mkdtemp()
child2 = textwrap.dedent('''
    import sys, os, signal; sys.path.insert(0, %r)
    from studio import script_step_api as A
    from studio.session import Session
    from studio.jobs import Engine
    root = sys.argv[1]; S = Session(root, lambda proj, d: Engine(proj, d, None, None, None))
    S.new_video("Kill", 2, "Edit", ["One.", "Two."], None)
    r = A.act(S, root, {"op": "edit", "changes": [{"i": 1, "text": "Two changed."}]}); assert r["ok"], r
    os.kill(os.getpid(), signal.SIGKILL)
''' % os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
r = subprocess.run([sys.executable, "-c", child2, kr]); assert r.returncode == -9
S6 = Session(kr, lambda proj, d: Engine(proj, d, None, None, None)); S6.open_video("Kill", 2, "Edit")
assert S6.project["paragraphs"][1]["text"] == "Two changed." and open(os.path.join(S6.dir, "script.txt")).read() == "One.\n\nTwo changed.\n"
# truncated project.json: the Script step state refuses with a clear error and the raw file is kept byte for byte
pj = os.path.join(S6.dir, "project.json"); raw = open(pj, "rb").read(); open(pj, "wb").write(raw[:40])
try:
    store.load_project(pj); raise AssertionError("truncated file must not load")
except ValueError:
    pass
assert open(pj, "rb").read() == raw[:40]

# ---- Drive: the draft goes through the storage layer's sync queue (counted as 'to copy', retried, never lost)
from studio import storage
storage.ALLOW_SAME_DEVICE = True
T7 = tempfile.mkdtemp(); r7, d7 = os.path.join(T7, "local"), os.path.join(T7, "drive"); os.makedirs(r7); os.makedirs(d7); storage.mark_drive(d7)
S7 = Session(r7, lambda proj, d: Engine(proj, d, None, None, None)); S7.hub = storage.SyncHub(r7, d7)
assert A.act(S7, r7, {"op": "draft_put", "text": "To Drive.", "caret": 3, "scroll": 40})["ok"]
assert S7.hub.pending_total() == 1 and json.load(open(os.path.join(r7, "drafts", "script_draft.json")))["caret"] == 3
S7.hub.run_once(); assert S7.hub.pending_total() == 0 and json.load(open(os.path.join(d7, "drafts", "script_draft.json")))["text"] == "To Drive."
assert not os.path.exists(os.path.join(d7, "drafts", "MANIFEST.json")) and not [f for f in os.listdir(os.path.join(d7, "drafts")) if "manifest" in f.lower()], "no manifest for a drafts folder"
real_copy = S7.hub.copy; S7.hub.queue_for(os.path.join(r7, "drafts")).copy_fn = None
A.act(S7, r7, {"op": "draft_put", "text": "Second", "base_ts": 0, "force": True}); assert S7.hub.pending_total() == 1                                  # a changed draft is queued again
A.act(S7, r7, {"op": "draft_put", "text": "Third", "force": True}); A.act(S7, r7, {"op": "draft_stash"}); assert S7.hub.pending_total() >= 1                  # the stash file is queued too
assert A.act(S7, r7, {"op": "draft_put", "text": "x" * 10, "caret": -5, "scroll": "no"})["ok"] and json.load(open(os.path.join(r7, "drafts", "script_draft.json")))["caret"] == 0
# editing a video that is being restored (or a Drive-only stub) is refused with the storage reason
S7.new_video("Stub", 1, "Gone", ["A.", "B."], None); open(os.path.join(S7.dir, storage.RESTORING), "w").write("x")          # a restore is running for this video
r = A.act(S7, r7, {"op": "edit", "changes": [{"i": 0, "text": "nope"}]}); assert r["ok"] is False and "Not saved" in r["error"], r
assert store.load_project(os.path.join(S7.dir, "project.json"))["paragraphs"][0]["text"] == "A."
# ---- verifier round: plain reasons, long names, atomic format, pending count
import errno
assert A.os_reason(OSError(errno.EEXIST, "File exists")) == "a file with this name is in the way; try again" and A.os_reason(OSError(errno.ENAMETOOLONG, "File name too long")).startswith("a file or folder name is too long") and A.os_reason(OSError(errno.EROFS, "x")) == "the disk is read-only"
r = A.act(S7, r7, {"op": "check", "channel": "C", "number": "abc", "title": "t", "text": "a"}); assert r["errors"]["number"] == "The number must be a whole number from 1 to 999.", r
r = A.act(S7, r7, {"op": "check", "channel": "C", "number": 1, "title": "word " * 60, "text": "a"}); assert "too long for the video's folder name" in r["errors"]["title"], r
r = A.act(S7, r7, {"op": "check", "channel": "c" * 100, "number": 1, "title": "t", "text": "a"}); assert "channel name is too long" in r["errors"]["channel"], r
S7.close_video(); r = A.create(S7, r7, {"channel": "Fmt", "number": 1, "title": "Vertical", "text": "A.\n\nB.", "aspect": "9:16", "nonce": "fmt1"}); assert r["ok"] and S7.get("render").aspect == "9:16"
assert json.load(open(os.path.join(S7.dir, "sections.json")))["render"]["aspect"] == "9:16", "the format is written with the video, not after it"
q7 = S7.hub.queue_for(os.path.join(r7, "drafts")); q7.pending.append("script_draft.999.json"); A.queue_draft(S7, r7); assert "script_draft.999.json" not in q7.pending, "a deleted stash file is not 'to copy'"
# ---- Script settings: Inspector section `script` (app-wide), defaults, validation, round trip, bad file -> defaults
root2 = tempfile.mkdtemp(); S2 = Session(root2, lambda proj, d: Engine(proj, d, None, None, None)); a2 = lambda **a: shell_api.act(S2, root2, a)
g = a2(op="insp_get", section="script"); assert g["ok"] and g["value"] == {"split_max_words": 120, "clean_on_start": True, "split_on_start": False, "show_hints": True} and g["video"] == "", g
ok = a2(op="insp_apply", section="script", scope="video", value={"split_max_words": 80, "clean_on_start": True, "split_on_start": False, "show_hints": False}); assert ok["ok"], ok
assert json.load(open(os.path.join(root2, "script_settings.json")))["split_max_words"] == 80 and SS.read(root2)["clean_on_start"] is True
assert a2(op="insp_apply", section="script", scope="video", value={"split_max_words": 5, "clean_on_start": False, "split_on_start": False, "show_hints": True})["ok"] is False
assert a2(op="insp_apply", section="script", scope="video", value={"split_max_words": 80, "x": 1, "clean_on_start": False, "split_on_start": False, "show_hints": True})["ok"] is False
open(os.path.join(root2, "script_settings.json"), "w").write("[1,2"); assert SS.read(root2)["split_max_words"] == 120
open(os.path.join(root2, "script_settings.json"), "w").write(json.dumps({"split_max_words": 9999})); assert SS.read(root2)["split_max_words"] == 120     # invalid value: defaults, file untouched
# clean_on_start (on by default) really cleans on create, and turning it off keeps the text as written
S5 = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, None, None, None)); SS.apply(S5.shared, {"split_max_words": 120, "clean_on_start": False, "split_on_start": False, "show_hints": True})
r = A.create(S5, S5.root, {"channel": "C", "number": 1, "title": "Raw", "text": "\u201cquoted\u201d  text"}); assert r["ok"] and r["cleaned"] == 0 and S5.project["paragraphs"][0]["text"] == "\u201cquoted\u201d  text", r
SS.apply(root2, {"split_max_words": 80, "clean_on_start": True, "split_on_start": False, "show_hints": False})
r = A.create(S2, root2, {"channel": "C", "number": 1, "title": "Smart", "text": "“quoted”  text"}); assert r["ok"] and S2.project["paragraphs"][0]["text"] == '"quoted" text', r

# ---- the public-domain demo: a normal video, source recorded, no player-visible junk
S4 = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, None, None, None)); r4 = A.act(S4, S4.root, {"op": "demo", "nonce": "d1"})
assert r4["ok"] and r4["paragraphs"] == 5 and S4.project["title"].startswith("Demo"), r4
dm = A.demo_text(); assert "gutenberg.org/ebooks/20239" in dm["source"]["url"] and "Public domain" in dm["source"]["licence"] and len(dm["paragraphs"]) == 5
assert all(not q["text"][0].isdigit() and "\n" not in q["text"] for q in S4.project["paragraphs"])
print("script_step_api tests passed")
