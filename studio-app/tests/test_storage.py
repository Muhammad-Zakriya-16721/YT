"""Storage session: manifest, durable sync queue, archive verified against Drive, lazy restore, soft delete, stubs, duplicate, path-safe files. Fake slow/failing Drive; temp roots only."""
import json, os, shutil, sys, tempfile, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import storage, store

storage.ALLOW_SAME_DEVICE = True          # tests: their "Drive" is a temp folder on the same disk
SUM = {"steps": [{"key": "script", "label": "Script", "state": "done"}], "done_n": 1, "total": 8, "step": "script", "step_label": "Script"}
N = 0
def check(c, msg):
    global N
    N += 1
    if not c:
        print("FAIL:", msg); sys.exit(1)

def raises(fn, *a, **k):
    try:
        fn(*a, **k)
    except storage.StorageError as e:
        return str(e)
    return None

def raises_os(fn, *a):
    try:
        fn(*a)
    except OSError:
        return True
    return False

def make_video(root, ch="Hist", n=1, title="Rome", audio=True, hidden=False):
    d = store.video_dir(root, ch, n, title)
    os.makedirs(os.path.join(d, "audio")); os.makedirs(os.path.join(d, "media"))
    store.atomic_write_json(os.path.join(d, "project.json"), store.new_project(ch, n, title, ["One.", "Two."], "v1"))
    open(os.path.join(d, "audio", "p0.wav"), "wb").write(b"RIFF" + b"\0" * 5000)
    open(os.path.join(d, "media", "pic.png"), "wb").write(b"\x89PNG" + b"x" * 300)
    open(os.path.join(d, "subtitles.srt"), "w").write("1\n00:00:00,000 --> 00:00:01,000\nHi\n")
    if hidden:
        open(os.path.join(d, ".hidden"), "w").write("x")
    return d

T = tempfile.mkdtemp(); local, drive = os.path.join(T, "local"), os.path.join(T, "drive")
os.makedirs(local); os.makedirs(drive); storage.mark_drive(drive)
d = make_video(local, hidden=True); remote = storage.remote_dir_for(local, drive, d)

# ---- manifest
m = storage.write_manifest(d, summary=SUM)
paths = [f["path"] for f in m["files"]]
check(paths == ["audio/p0.wav", "media/pic.png", "project.json", "subtitles.srt"], f"manifest files {paths}")
check(all(len(f["sha256"]) == 64 and f["size"] > 0 for f in m["files"]) and m["title"] == "Rome" and m["thumbnail"] == "media/pic.png" and m["summary"] == SUM, "manifest fields")
check(".hidden" not in paths and "manifest.json" not in paths, "dot files and manifest excluded")
sha0 = m["files"][0]["sha256"]
m2 = storage.write_manifest(d)
check(m2["files"][0]["sha256"] == sha0 and m2["summary"] == SUM, "hash and summary reused")
open(os.path.join(d, "audio", "p0.wav"), "wb").write(b"RIFF" + b"\1" * 5000)
check(storage.write_manifest(d)["files"][0]["sha256"] != sha0, "changed content gets a new sha256")
bad = {"files": [{"path": "../x", "size": 1, "sha256": "a" * 64}]}
json.dump(bad, open(os.path.join(d, "manifest.json"), "w")); check(storage.read_manifest(d) is None, "manifest with a path escaping the folder refused")
open(os.path.join(d, "manifest.json"), "w").write("{not json"); check(storage.read_manifest(d) is None, "damaged manifest = None, no crash")
storage.write_manifest(d)

os.remove(os.path.join(d, ".hidden"))                                  # a dot file is not part of the video: archive would refuse to delete it (test_storage_safety3), so the rest of this file archives a clean folder
# ---- durable pending list
q = store.SyncQueue(d, remote, copy=lambda s, t: (_ for _ in ()).throw(OSError("drive down")))
q.enqueue("project.json"); q.enqueue("subtitles.srt")
check(os.path.exists(os.path.join(d, ".sync_pending.json")), "pending list written to disk")
q.run_once(); check(len(q.pending) == 2 and q.failed, "failed copies stay queued")
q2 = store.SyncQueue(d, remote)                                              # 'restart'
check(sorted(q2.pending) == ["project.json", "subtitles.srt"], "pending list survives restart")
q2.run_once(); check(not q2.pending and not os.path.exists(os.path.join(d, ".sync_pending.json")), "copied after restart, pending file removed")
check(os.path.getsize(os.path.join(remote, "project.json")) == os.path.getsize(os.path.join(d, "project.json")), "file on drive")
json.dump({"pending": ["../../etc/passwd", "audio/p0.wav"]}, open(os.path.join(d, ".sync_pending.json"), "w"))
check(store.SyncQueue(d, remote).pending == ["audio/p0.wav"], "tampered pending entry dropped")
open(os.path.join(d, ".sync_pending.json"), "w").write("garbage"); check(store.SyncQueue(d, remote).pending == [], "damaged pending file ignored")
os.remove(os.path.join(d, ".sync_pending.json"))
q3 = store.SyncQueue(d, remote)
found = q3.compare_with_remote()
check(sorted(found) == ["audio/p0.wav", "manifest.json", "media/pic.png"] or sorted(found) == ["audio/p0.wav", "media/pic.png"] or "audio/p0.wav" in found, f"compare finds files missing on drive: {found}")
check("project.json" not in found, "identical-size file not re-queued")
calls = []
q4 = store.SyncQueue(d, remote, on_idle=lambda dd: calls.append(dd)); q4.enqueue("project.json"); q4.run_once()
check(calls == [d], "on_idle (manifest writer) called once when the queue drains")
q4.enqueue("manifest.json"); q4.run_once(); check(calls == [d], "manifest.json itself does not re-trigger the writer")

# ---- _copy_verified itself rejects a same-size different copy (not only the later read-back)
open(os.path.join(T, "src.bin"), "wb").write(b"abcdef")
def flip2(src, dst):
    open(dst, "wb").write(b"abcdeX")
check(raises_os(storage._copy_verified, os.path.join(T, "src.bin"), os.path.join(T, "dst.bin"), flip2) and not os.path.exists(os.path.join(T, "dst.bin")), "copy with the same size but other content is refused and leaves no file")

# ---- archive refusals
shutil.rmtree(remote, ignore_errors=True)
check("open" in raises(storage.archive_video, local, drive, d, is_open=True), "refused while open")
check("job" in raises(storage.archive_video, local, drive, d, busy=True), "refused while a job runs")
check("Drive" in raises(storage.archive_video, local, None, d), "refused without Drive")
check(os.path.isfile(os.path.join(d, "project.json")), "nothing removed after refusals")
def short(src, dst):                                                            # a Drive that truncates every copy
    open(dst, "wb").write(open(src, "rb").read()[:10])
e = raises(storage.archive_video, local, drive, d, copy=short)
check(e and "Nothing was removed" in e and os.path.isfile(os.path.join(d, "project.json")), f"size mismatch refuses, local intact: {e}")
def flip(src, dst):                                                             # same size, other content
    b = bytearray(open(src, "rb").read()); b[-1] ^= 0xFF; open(dst, "wb").write(bytes(b))
e = raises(storage.archive_video, local, drive, d, copy=flip)
check(e and os.path.isfile(os.path.join(d, "project.json")), f"content mismatch refuses: {e}")
real = storage._copy_verified
def lying(src, dst, copy=shutil.copy2, **kw):                                         # copy 'succeeds' but Drive ends up different (buffering, bad mount)
    real(src, dst, copy, **kw); b = bytearray(open(dst, "rb").read()); b[0] ^= 1; open(dst, "wb").write(bytes(b))
storage._copy_verified = lying
e = raises(storage.archive_video, local, drive, d)
storage._copy_verified = real
check(e and "exact copy" in e and os.path.isfile(os.path.join(d, "project.json")) and os.path.isfile(os.path.join(d, "audio", "p0.wav")), f"read-back from Drive catches a lying copy: {e}")
shutil.rmtree(remote, ignore_errors=True)

# ---- archive ok, stub, state
r = storage.archive_video(local, drive, d, summary=SUM)
check(r["files"] == 4 and storage.state_of(d) == "drive", "archived: state drive")
check(sorted(os.listdir(d)) == ["manifest.json"], f"local keeps only the manifest: {os.listdir(d)}")
mm = storage.read_manifest(d); check(mm["archived"] and mm["summary"] == SUM, "stub keeps summary")
check(not storage.verify_files(remote, storage.read_manifest(remote)), "drive verified")
check("already" in raises(storage.archive_video, local, drive, d), "archiving twice refused")

# ---- restore: cancel, error, resume, success
ev = threading.Event(); seen = []
def prog(i, n, rel):
    seen.append((i, n, rel))
    if i == 2: ev.set()
try:
    storage.restore_video(local, drive, d, prog, ev); check(False, "cancel not raised")
except storage.RestoreCancelled:
    pass
check(storage.state_of(d) == "restoring" and len(seen) == 2 and seen[-1][1] == 4, f"cancelled: restoring marker, progress n of m {seen}")
os.remove(os.path.join(remote, "subtitles.srt"))
e = raises(storage.restore_video, local, drive, d)
check(e and "missing subtitles.srt" in e.replace("Drive is ", "") and storage.state_of(d) == "restoring", f"missing file on Drive: honest error: {e}")
shutil.copy2(os.path.join(local, "channels") if False else os.path.join(remote, "project.json"), os.path.join(T, "keep.json"))
# re-create the missing drive file from the manifest content, then resume
src_txt = "1\n00:00:00,000 --> 00:00:01,000\nHi\n"; open(os.path.join(remote, "subtitles.srt"), "w").write(src_txt)
copied = []
def counting(s, t): copied.append(os.path.basename(s)); shutil.copy2(s, t)
r = storage.restore_video(local, drive, d, copy=counting)
check(storage.state_of(d) == "local" and not os.path.exists(os.path.join(d, ".restoring")), "restored: local again")
check("p0.wav" not in copied, f"resume keeps verified files, copied only {copied}")
check(not storage.verify_files(d, storage.read_manifest(d)) and not storage.read_manifest(d).get("archived"), "restored files verified, manifest no longer archived")
# drive file changed after the manifest
storage.archive_video(local, drive, d)
open(os.path.join(remote, "project.json"), "ab").write(b" ")
e = raises(storage.restore_video, local, drive, d); check(e and "project.json" in e, f"changed Drive file refused: {e}")
check(not os.path.exists(os.path.join(d, "project.json")), "mismatching file not kept")
os.remove(os.path.join(remote, "manifest.json")); os.remove(os.path.join(remote, "project.json")); check("manifest" in raises(storage.restore_video, local, drive, d), "no manifest and no project.json on Drive: refused")
shutil.rmtree(remote); shutil.rmtree(d)

# ---- restore job (thread) + stubs after a runtime reset
d = make_video(local); remote = storage.remote_dir_for(local, drive, d); storage.archive_video(local, drive, d)
shutil.rmtree(os.path.join(local, "channels"))
made = storage.sync_stubs(local, drive)
check(made == [f"Hist/{os.path.basename(d)}"] and storage.state_of(d) == "drive", f"stub created from Drive manifest: {made}")
check(os.listdir(d) == ["manifest.json"], "stub holds only the manifest")
check(storage.sync_stubs(local, drive) == [], "stubs not recreated")
J = storage.RestoreJobs(); j = J.start("a", lambda p, c: storage.restore_video(local, drive, d, p, c))
for _ in range(100):
    if J.status("a")["state"] != "running": break
    time.sleep(0.05)
check(J.status("a")["state"] == "done" and J.status("a")["n"] == 4 and storage.state_of(d) == "local", "background restore done")

# ---- soft delete
sh = os.path.join(T, "shared"); os.makedirs(sh)
vid = f"Hist/{os.path.basename(d)}"
check("open" in raises(storage.soft_delete, local, sh, vid, is_open=True), "delete refused while open")
check(raises(storage.soft_delete, local, sh, "../x/y") and raises(storage.soft_delete, local, sh, "a/../b"), "crafted id refused")
it = storage.soft_delete(local, sh, vid, now=1000.0)
check(not os.path.exists(d) and os.path.isdir(os.path.join(local, ".trash", it["local"])) and os.path.isdir(remote), "local moved to .trash, Drive folder untouched")
check(storage.trash_list(sh)[0]["purge_after"] == 1000.0 + 30 * 86400, "kept 30 days")
check(not os.path.exists(os.path.join(local, "channels", "Hist", os.path.basename(d))), "no longer listed")
check("30 days" in raises(storage.purge, local, sh, vid, "DELETE", now=2000.0), "purge refused before 30 days")
check("Type DELETE" in raises(storage.purge, local, sh, vid, False, now=1e10) and "Type DELETE" in raises(storage.purge, local, sh, vid, "delete me", now=1e10), "purge needs the typed word")
storage.undo_delete(local, sh, vid); check(storage.state_of(d) == "local" and not storage.trash_list(sh), "undo puts it back")
it = storage.soft_delete(local, sh, vid, now=1000.0); storage.purge(local, sh, vid, "DELETE", now=1000.0 + 31 * 86400, drive_root=drive)
check(not os.listdir(os.path.join(local, ".trash")) and os.path.isdir(remote) and not storage.trash_list(sh), "purge removes local trash only; Drive folder kept")
check("not in" in raises(storage.undo_delete, local, sh, vid), "undo of an unknown item refused")

# ---- duplicate
d = make_video(local, title="Fall of Rome", n=2)
p = storage.duplicate_blank(local, f"Hist/{os.path.basename(d)}")
nd = store.video_dir(local, "Hist", p["number"], p["title"])
check(p["number"] == 3 and p["title"] == "Copy of Fall of Rome" and sorted(os.listdir(nd)) == ["look.json", "project.json"], f"duplicate: next number, text only, no media: {os.listdir(nd)}")
check([q["text"] for q in p["paragraphs"]] == ["One.", "Two."] and all(q["audio_file"] is None for q in p["paragraphs"]), "duplicate keeps text, drops audio")

# ---- Files list and path-safe download
rows = storage.file_rows(d, storage.remote_dir_for(local, drive, d))
check({r["path"] for r in rows} == {"audio/p0.wav", "media/pic.png", "project.json", "subtitles.srt"} and all(r["on_drive"] is False for r in rows), "files list: not on drive yet")
check(all(r["on_drive"] is None for r in storage.file_rows(d, None)), "no Drive: on_drive unknown (None)")
for bad in ("../project.json", "/etc/passwd", "audio/../../x", ".hidden", "nope.txt", "", "a\x00b", "..\\x"):
    check(raises(storage.file_path, d, bad) is not None, f"download refused: {bad!r}")
check(storage.file_path(d, "subtitles.srt").endswith("subtitles.srt"), "valid download path")
z = os.path.join(T, "x.zip"); r = storage.export_zip(d, z)
import zipfile
zn = zipfile.ZipFile(z).namelist(); check("project.json" in zn and "manifest.json" in zn and "audio/p0.wav" not in zn, f"export zip default: {zn}")
r = storage.export_zip(d, z, include=["audio", "media"]); zn = zipfile.ZipFile(z).namelist(); check("audio/p0.wav" in zn and "media/pic.png" in zn, "export zip with extras")
zm = json.loads(zipfile.ZipFile(z).read("manifest.json")); check({f["path"] for f in zm["files"]} == set(zn) - {"manifest.json"}, "zip manifest lists exactly its files")

# ---- hub
hub = storage.SyncHub(local, drive); hub.adopt_local()
st = hub.status(); check(st["pending"] > 0 and st["per_video"], f"hub counts files not on drive: {st}")
check(hub.flush(10) and hub.pending_total() == 0, "hub flush copies all")
check(hub.adopt_local() == [], "nothing differs after copy")
os.remove(os.path.join(remote := storage.remote_dir_for(local, drive, d), "subtitles.srt"))
check(hub.adopt_local() == ["subtitles.srt"], "reconnect comparison re-queues a file lost on Drive")
check(storage.get_last_opened(sh) is None, "no last opened"); storage.set_last_opened(sh, "Hist/x"); check(storage.get_last_opened(sh) == "Hist/x", "last opened stored")
shutil.rmtree(T)
print(f"test_storage: {N} checks passed")
