"""Backup zip (studio/backup.py): default categories, checkboxes change the size estimate, manifest.json lists every file with path/size/sha256 + app version + date and the hashes are right,
settings.json / Wikimedia contact / voice reference clips / UI prefs are NEVER inside, audio and renders only when ticked, one build at a time, the zip opens."""
import sys, os, json, tempfile, time, zipfile, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import backup as B

root = tempfile.mkdtemp(); shared = os.path.join(root, "shared"); SECRET = "throwaway-contact@example.invalid"
def w(p, data=b"x", base=root):
    p = os.path.join(base, p); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(data if isinstance(data, bytes) else data.encode()); return p
v = "channels/History/EP01_Aqueducts/"
w(v + "project.json", '{"schema":1,"title":"Aqueducts"}'); w(v + "sections.json", "{}"); w(v + "media.json", '{"items":[]}'); w(v + "words.json", "[]"); w(v + "subs.srt", "1")
w(v + "media/m1_ab12cd34.png", b"P" * 1000); w(v + "media/m1_ab12cd34.poster.jpg", b"derived"); w(v + "media/m2_x.preview.mp4", b"derived")
w(v + "audio/p1.wav", b"A" * 5000); w(v + "final.mp4", b"V" * 9000); w(v + "draft.mp4", b"V" * 100); w(v + "inspector/history/voice.json", "[]")
w(v + "cache/clip.mp4", b"cache"); w(v + ".tmp_x.json", "{}")
w("channels/History/notes.txt", "no project here")                                                     # a loose file in the channel folder: not a video
w("exports/old.zip", b"Z")                                                                             # never backed up (would grow with every export)
w("library/index.json", '{"items":[]}', shared); w("library/files/L1_aa.png", b"L" * 700, shared); w("presets/subtitle_style/bold.json", "{}", shared); w("defaults/voice.json", "{}", shared)
w("pronunciations.json", "{}", shared); w("library/.trash/L9/item.json", '{"deleted": true}', shared); w("library/prefs.json", '{"allowed_licences":[]}', shared)
w(v + "settings.json", json.dumps({"wikimedia_contact": SECRET}))                                     # a stray settings.json inside a video folder must still be refused
w("settings.json", json.dumps({"wikimedia_contact": SECRET}), shared); w("voices/narrator_v2/ref.wav", b"R" * 300, shared); w("ui_prefs.json", "{}", shared); w("cache/cmudict.dict", "x", shared)
w("settings.json", json.dumps({"wikimedia_contact": SECRET}), root)                                      # also at the root

e = B.estimate(root, shared)
assert set(e["cats"]) == set(B.CATS) and e["cats"]["project"]["on"] and e["cats"]["media"]["on"] and e["cats"]["library"]["on"] and not e["cats"]["audio"]["on"] and not e["cats"]["renders"]["on"], e["cats"]
assert e["cats"]["audio"]["bytes"] == 5000 and e["cats"]["renders"]["bytes"] == 9100 and e["cats"]["media"]["bytes"] == 1000 and e["cats"]["media"]["files"] == 1, e["cats"]   # derived posters/previews are not counted
assert e["bytes"] == e["cats"]["project"]["bytes"] + 1000 + e["cats"]["library"]["bytes"]
assert B.estimate(root, shared, {"audio": True, "renders": True})["bytes"] == e["bytes"] + 14100
assert B.estimate(root, shared, {"project": False})["cats"]["project"]["on"], "project files are always on"
assert B.estimate(root, shared, {"media": False})["bytes"] == e["bytes"] - 1000


def build(opts=None):
    t = B.start(root, shared, opts, now=time.time()); t.join(30); s = B.status(); assert s["state"] == "done", s; return s


s = build(); z = zipfile.ZipFile(s["file"]); names = z.namelist()
assert z.testzip() is None and "manifest.json" in names and s["name"].startswith("voice-studio-backup-") and s["bytes"] == os.path.getsize(s["file"])
man = json.loads(z.read("manifest.json")); assert man["app"] == "Voice Studio" and man["app_version"] and man["format"] == 1 and len(man["date"]) == 19 and man["date"][4] == "-" and man["date"][10] == "T"
assert man["included"] == ["project", "media", "library"]
assert [f["path"] for f in man["files"]] == [n for n in names if n != "manifest.json"] or sorted(f["path"] for f in man["files"]) == sorted(n for n in names if n != "manifest.json")
for f in man["files"]:
    data = z.read(f["path"]); assert len(data) == f["size"] and hashlib.sha256(data).hexdigest() == f["sha256"], f
blob = b"".join(z.read(n) for n in names)
for bad in (SECRET.encode(), b"R" * 300, b"derived", b"cache", b"Z"):
    assert bad not in blob, bad
for n in names:
    assert not n.endswith("settings.json") and "voices/" not in n and "ui_prefs" not in n and "exports/" not in n and "/cache/" not in n and not n.endswith((".wav", ".mp4")) and "/." not in n, n
assert {"channels/History/EP01_Aqueducts/project.json", "channels/History/EP01_Aqueducts/media/m1_ab12cd34.png", "shared/library/files/L1_aa.png", "shared/presets/subtitle_style/bold.json", "shared/defaults/voice.json", "shared/pronunciations.json", "shared/library/prefs.json"} <= set(names)
assert "channels/History/EP01_Aqueducts/inspector/history/voice.json" in names
assert not any(".trash" in n for n in names), "deleted library items (trash) must not be backed up"

# audio + renders only when ticked; manifest lists them with their category
s2 = build({"audio": True, "renders": True}); z2 = zipfile.ZipFile(s2["file"]); n2 = z2.namelist(); m2 = json.loads(z2.read("manifest.json"))
assert v + "audio/p1.wav" in n2 and v + "final.mp4" in n2 and v + "draft.mp4" in n2 and m2["included"] == list(B.CATS) and {f["category"] for f in m2["files"]} == set(B.CATS), m2["included"]
assert not os.path.exists(s["file"]) or s["file"] == s2["file"], "the older export is removed"
s3 = build({"media": False}); assert not any("/media/" in n for n in zipfile.ZipFile(s3["file"]).namelist())

# ---- a video with missing files still backs up (media.json names a file that is gone; no audio folder); round trip: unzip -> the project opens with the same script, settings and sections
w("channels/History/EP02_Missing/project.json", '{"schema":1,"title":"Missing"}'); w("channels/History/EP02_Missing/media.json", json.dumps({"next": 2, "items": [{"id": "m1", "file": "media/gone.png"}]}))
s5 = build(); assert s5["state"] == "done" and not any("gone.png" in n for n in zipfile.ZipFile(s5["file"]).namelist())
# ---- warnings before trusting a backup: unreadable project.json, missing clip audio, damaged library index; an empty root has 0 files
w("channels/History/EP03_Broken/project.json", "{not json"); w("channels/History/EP04_NoAudio/project.json", json.dumps({"schema": 1, "title": "NoAudio", "paragraphs": [{"text": "a", "audio_file": "audio/p1.wav"}, {"text": "b"}]}))
wr = B.estimate(root, shared)["warnings"]; assert any("EP03_Broken" in x and "cannot be read" in x for x in wr) and any("EP04_NoAudio" in x and "audio file is missing" in x for x in wr) and not any("library index" in x for x in wr), wr
w("library/index.json", '{"items": [', shared); assert any("library index file is damaged" in x for x in B.estimate(root, shared)["warnings"]); w("library/index.json", '{"items":[]}', shared)
em = tempfile.mkdtemp(); ee = B.estimate(em, em); assert ee["files"] == 0 and ee["videos"] == 0 and ee["warnings"] == [] and B.estimate(root, shared)["videos"] >= 2
# one at a time + errors are readable
B.STATE["state"] = "running"
try: B.start(root, shared); raise AssertionError("second build started")
except ValueError as e: assert "already" in str(e)
B.STATE["state"] = "idle"
empty = tempfile.mkdtemp(); t = B.start(empty, empty); t.join(10); s = B.status(); assert s["state"] == "done"; zz = zipfile.ZipFile(s["file"]); assert zz.namelist() == ["manifest.json"] and json.loads(zz.read("manifest.json"))["files"] == []
# ---- round trip with a REAL video: backup -> extract into an empty root -> Session opens it with identical project.json and sections
from studio.session import Session
from studio.jobs import Engine
real = tempfile.mkdtemp(); S1 = Session(real, lambda p, d: Engine(p, d, None, None, None)); S1.new_video("History", 7, "Round trip", ["Rome built roads.", "They lasted."], None)
for b in S1.beats(): S1.set_beat_card(b.id, "Card", "text")
open(os.path.join(S1.dir, "media.json"), "w").write('{"next": 1, "items": []}')
t = B.start(real, real, {}, now=time.time()); t.join(30); sr = B.status(); assert sr["state"] == "done", sr
out = tempfile.mkdtemp(); zipfile.ZipFile(sr["file"]).extractall(out)
S2 = Session(os.path.join(out, "x"), lambda p, d: Engine(p, d, None, None, None)); os.rename(os.path.join(out, "channels"), os.path.join(out, "x", "channels")) if os.path.isdir(os.path.join(out, "x")) else (os.makedirs(os.path.join(out, "x")), os.rename(os.path.join(out, "channels"), os.path.join(out, "x", "channels")))
S2.open_video("History", 7, "Round trip")
assert S2.project["paragraphs"][0]["text"] == "Rome built roads." and S2.project["title"] == "Round trip" and S2.project["settings"] == S1.project["settings"]
assert {k: v.model_dump() for k, v in S2.sections.items()} == {k: v.model_dump() for k, v in S1.sections.items()}, "sections differ after restore"
print("test_backup OK")
