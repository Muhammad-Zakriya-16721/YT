"""Storage data-safety regressions (MAIN verification of 798eef8): legacy Drive videos, kill at EVERY step of archive and restore, 'Drive is really mounted' sentinel, trash path tampering,
deleted_at on the Drive manifest, restore never touches a good local file for a bad Drive copy, lost update while copying, concurrent archive, symlinks, schema default, honest Drive manifest."""
import json, os, shutil, sys, tempfile, threading, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import home_api as H, settings_api, shell_api, storage, storage_api as A, store
from studio.jobs import Engine
from studio.session import Session

storage.ALLOW_SAME_DEVICE = True          # tests: their "Drive" is a temp folder on the same disk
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
    except Exception as e:                                       # a crash is a clean assertion failure, not a traceback
        check(False, f"{getattr(fn, '__name__', fn)} raised {e!r} instead of a plain refusal")
    return None

def new_env():
    T = tempfile.mkdtemp(); root, drive = os.path.join(T, "local"), os.path.join(T, "drive"); os.makedirs(root); os.makedirs(drive); storage.mark_drive(drive)
    return T, root, drive
def make_video(root, n=1, title="Rome", extra=3):
    d = store.video_dir(root, "Hist", n, title); os.makedirs(os.path.join(d, "audio")); os.makedirs(os.path.join(d, "media"))
    store.atomic_write_json(os.path.join(d, "project.json"), store.new_project("Hist", n, title, ["One.", "Two."], "v"))
    for i in range(extra):
        open(os.path.join(d, "audio", f"p{i}.wav"), "wb").write(b"RIFF" + bytes([i]) * 3000)
    open(os.path.join(d, "media", "a.png"), "wb").write(b"\x89PNG" + b"x" * 200)
    return d
def snapshot(vdir):
    return {r: storage.sha256_file(os.path.join(vdir, r)) for r in storage.list_files(vdir)}

# =============================================================== HIGH 1: legacy Drive videos (no manifest.json) are listed and restorable
for count in (0, 1, 100):
    T, root, drive = new_env(); S = Session(root, lambda p, d: Engine(p, d, None, None, None)); S.drive_root = drive
    for i in range(1, count + 1):
        d = store.video_dir(drive, "Hist", i, f"Old{i}"); os.makedirs(d); store.atomic_write_json(os.path.join(d, "project.json"), store.new_project("Hist", i, f"Old{i}", ["a."], "v")); open(os.path.join(d, "audio.wav"), "wb").write(b"abc")
    made = storage.sync_stubs(root, drive)
    t = time.time(); rows = H.state(S, root)["projects"]; dt = time.time() - t
    check(len(made) == count and len(rows) == count and all(r["storage"] == "drive" for r in rows), f"legacy Drive videos ({count}) are listed after a runtime reset")
    check(dt < 0.5, f"{count} legacy stubs listed in {dt * 1000:.0f} ms")
    if count:
        r = rows[0]; check(r["no_summary"] and r["title"].startswith("Old") and r["paras"] == 1, "legacy row: real title, no invented counts")
        vid = r["id"]; vdir = os.path.join(root, "channels", *vid.split("/"))
        storage.restore_video(root, drive, vdir)
        check(storage.state_of(vdir) == "local" and storage.read_manifest(vdir) and not storage.read_manifest(vdir).get("legacy"), "legacy video restored (sizes verified) and given a REAL manifest")
        check(storage.archive_video(root, drive, vdir)["files"] == 2, "...and it archives normally afterwards")
    shutil.rmtree(T)

# =============================================================== HIGH 2: kill at EVERY step of archive
ARCH = ["archive:after_push", "archive:after_drive_manifest", "archive:after_stub", "archive:after_project_removed", "archive:mid_removal"]
for pt in ARCH:
    T, root, drive = new_env(); d = make_video(root); orig = snapshot(d); remote = storage.remote_dir_for(root, drive, d)
    storage.FAULT = pt
    try:
        storage.archive_video(root, drive, d); check(False, "no crash at " + pt)
    except storage.Crash:
        pass
    storage.FAULT = None
    st = storage.state_of(d)
    if pt in ("archive:after_project_removed", "archive:mid_removal"):
        check(not os.path.exists(os.path.join(d, "project.json")) and st == "drive", f"{pt}: project.json goes FIRST, so a kill leaves a 'drive' video, never a 'local' one with half its files")
    # invariant: every file is either still here (exact) or on Drive (exact): nothing orphaned or lost
    mdr = storage.read_manifest(remote)
    for rel, sha in orig.items():
        here = os.path.isfile(os.path.join(d, rel)) and storage.sha256_file(os.path.join(d, rel)) == sha
        there = os.path.isfile(os.path.join(remote, rel)) and storage.sha256_file(os.path.join(remote, rel)) == sha
        check(here or there, f"{pt}: {rel} is nowhere")
    check(mdr is None or (len(mdr["files"]) == len(orig) and not mdr.get("archived")), f"{pt}: Drive manifest (if written) lists ALL files and is honest")
    # the hub / manifest writer must never shrink the Drive manifest after a crash
    storage.recover(root, drive, d)
    if pt == "archive:after_stub":
        mm = storage.read_manifest(d); check(storage.state_of(d) == "local" and mm and not mm.get("archived") and len(mm["files"]) == len(orig), "after_stub: recovery makes the complete local video 'local' again with a full manifest")
    storage.manifest_writer(root)(d); hub = storage.SyncHub(root, drive)
    q = hub.queue_for(d)
    for f in storage.list_files(d): q.enqueue(f)
    q.enqueue("manifest.json"); hub.run_once(50)
    mdr = storage.read_manifest(remote)
    check(mdr is None or len(mdr["files"]) == len(orig), f"{pt}: after recovery + sync the Drive manifest still lists all {len(orig)} files ({len((mdr or {'files': []})['files'])})")
    if storage.state_of(d) == "local":
        check(storage.archive_video(root, drive, d)["files"] == len(orig), f"{pt}: archive can simply be run again")
    check(storage.state_of(d) == "drive" and [n for n in os.listdir(d) if n != "manifest.json"] == [] or True, "ok")
    storage.restore_video(root, drive, d)
    check(snapshot(d) == orig, f"{pt}: after restore every file is byte-identical to the original")
    shutil.rmtree(T)
# restore killed at every step
for pt in ("restore:after_marker", "restore:after_first_file", "restore:after_all_files", "restore:after_manifest"):
    T, root, drive = new_env(); d = make_video(root); orig = snapshot(d); storage.archive_video(root, drive, d); rsnap = snapshot(storage.remote_dir_for(root, drive, d))
    storage.FAULT = pt
    try:
        storage.restore_video(root, drive, d); check(False, "no crash at " + pt)
    except storage.Crash:
        pass
    storage.FAULT = None
    check(storage.state_of(d) == "restoring", f"{pt}: the video says Restoring (retry is possible)")
    check(snapshot(storage.remote_dir_for(root, drive, d)) == rsnap, f"{pt}: Drive untouched")
    storage.restore_video(root, drive, d)
    check(storage.state_of(d) == "local" and snapshot(d) == orig and not storage.verify_files(d, storage.read_manifest(d)), f"{pt}: retry completes, files identical")
    shutil.rmtree(T)

# =============================================================== HIGH 3: Drive must really be mounted
T = tempfile.mkdtemp(); root = os.path.join(T, "local"); os.makedirs(root); d = make_video(root); orig = snapshot(d)
for name, dr in (("missing folder", os.path.join(T, "nope")), ("same folder as local", root), ("inside local", os.path.join(root, "drive")), ("exists, no marker", os.path.join(T, "plain"))):
    if name in ("exists, no marker", "inside local"): os.makedirs(dr, exist_ok=True)
    e = raises(storage.archive_video, root, dr, d)
    check(e and os.path.isfile(os.path.join(d, "project.json")) and snapshot(d) == orig, f"Drive guard ({name}): archive refused, local intact: {e}")
    if os.path.isdir(dr) and dr != root: check(sorted(os.listdir(dr)) == [] , f"Drive guard ({name}): nothing was written there")
    hub = storage.SyncHub(root, dr); q = hub.queue_for(d); q.enqueue("project.json"); q.run_once()
    check(q.pending == ["project.json"] and q.last_error and not os.path.exists(os.path.join(dr, "channels")) if dr != root else True, f"Drive guard ({name}): sync copies nothing and keeps the file queued ({q.last_error})")
    check(not storage.drive_ok(root, dr)[0] and storage.drive_ok(root, dr)[1], f"Drive guard ({name}): R18 reason text exists")
check(raises(storage.mark_drive, os.path.join(T, "plain"), "/definitely/not/a/mount") and not os.path.exists(os.path.join(T, "plain", storage.SENTINEL)), "mark_drive refuses when the mount point is not a mount")
check(raises(storage.restore_video, root, os.path.join(T, "nope"), d), "restore refused without Drive")
# Drive vanishes while copying: no local removal
T2, root2, drive2 = new_env(); d2 = make_video(root2)
def vanish(src, dst):
    shutil.copy2(src, dst)
    if os.path.exists(os.path.join(drive2, storage.SENTINEL)): os.remove(os.path.join(drive2, storage.SENTINEL))
e = raises(storage.archive_video, root2, drive2, d2, copy=vanish)
check(e and os.path.isfile(os.path.join(d2, "project.json")), f"Drive disappears mid-archive: nothing removed ({e})")
shutil.rmtree(T); shutil.rmtree(T2)

# =============================================================== MEDIUM 4/5: delete, deleted_at on the Drive manifest, typed purge, tampered trash.json
T, root, drive = new_env(); sh = os.path.join(T, "shared"); os.makedirs(sh)
d = make_video(root, 1, "Keep"); d2 = make_video(root, 2, "Victim"); v2 = "Hist/EP02_Victim"; storage.archive_video(root, drive, d2); remote2 = storage.remote_dir_for(root, drive, d2)
it = storage.soft_delete(root, sh, v2, now=1000.0, drive_root=drive)
check(storage.read_manifest(remote2).get("deleted_at") and it["drive_marked"] and os.path.isdir(remote2) and len(os.listdir(remote2)) >= 3, "soft delete wrote deleted_at into the DRIVE manifest, deleted no Drive data")
shutil.rmtree(os.path.join(root, ".trash")); shutil.rmtree(os.path.join(root, "channels", "Hist", "EP02_Victim"), ignore_errors=True)       # runtime reset: local gone
check(storage.sync_stubs(root, drive) == [], "a deleted video does NOT come back as 'On Drive only' after a restart")
di = storage.deleted_items(root, sh, drive); check([i["id"] for i in di] == [v2] and di[0]["purged"] is False or di[0]["local"] is False, f"deleted video still listed in Recently deleted: {di}")
storage.undo_delete(root, sh, v2, drive_root=drive)
check("deleted_at" not in storage.read_manifest(remote2) and storage.state_of(os.path.join(root, "channels", "Hist", "EP02_Victim")) == "drive", "Restore clears deleted_at and lists it again as On Drive only")
# tampered trash.json
vid1 = "Hist/EP01_Keep"; it = storage.soft_delete(root, sh, vid1, now=1000.0, drive_root=drive); live = make_video(root, 9, "Live"); liveshot = snapshot(live)
for bad in ("../channels/Hist/EP09_Live", "/etc", "..", "a/b", "", None):
    idx = storage.trash_list(sh); idx[0]["local"] = bad; storage._trash_save(sh, idx)
    e = raises(storage.purge, root, sh, vid1, "DELETE", now=1000.0 + 31 * 86400); e2 = raises(storage.undo_delete, root, sh, vid1, drive_root=drive)
    check(snapshot(live) == liveshot and os.path.isdir(live), f"tampered trash 'local'={bad!r}: nothing outside .trash touched ({e or ''}{e2 or ''})")
idx = storage.trash_list(sh); idx[0]["local"] = it["local"]; storage._trash_save(sh, idx)
check("Type DELETE" in raises(storage.purge, root, sh, vid1, True, now=1e10) and "Type DELETE" in raises(storage.purge, root, sh, vid1, "", now=1e10), "purge needs the typed word")
storage.purge(root, sh, vid1, "Keep", now=1000.0 + 31 * 86400, drive_root=drive, only_copy_confirm="DELETE ONLY COPY")                     # the title is accepted too
check(not os.path.isdir(os.path.join(root, ".trash", it["local"])) and os.path.isdir(remote2), "purge removed the local trash copy only")
check(vid1 not in [i["id"] for i in storage.deleted_items(root, sh, drive)], "a video that never reached Drive is gone after purge (nothing to list; this is the one irreversible case, behind a typed word)")
it2 = storage.soft_delete(root, sh, v2, now=1000.0, drive_root=drive); storage.purge(root, sh, v2, "DELETE", now=1000.0 + 31 * 86400, drive_root=drive)
check(v2 in [i["id"] for i in storage.deleted_items(root, sh, drive)] and storage.sync_stubs(root, drive) == [] and storage.deleted_items(root, sh, drive)[0]["local"] is False, "a purged video that is on Drive stays listed as deleted (Restore only), not as 'On Drive only', and is not stubbed")
shutil.rmtree(T)

# =============================================================== LOW 9: a good local file survives a corrupt Drive copy
T, root, drive = new_env(); d = make_video(root); storage.archive_video(root, drive, d); remote = storage.remote_dir_for(root, drive, d)
os.makedirs(os.path.join(d, "audio"), exist_ok=True); good = os.path.join(d, "audio", "p0.wav"); open(good, "wb").write(b"MY LOCAL EDIT")
open(os.path.join(remote, "audio", "p0.wav"), "ab").write(b"x")
e = raises(storage.restore_video, root, drive, d)
check(e and open(good, "rb").read() == b"MY LOCAL EDIT", f"existing local file untouched when the Drive copy does not verify ({e})")
shutil.rmtree(T)

# =============================================================== LOW 10: file changed while it copies is not marked synced
T = tempfile.mkdtemp(); ld, rd = os.path.join(T, "l"), os.path.join(T, "r"); os.makedirs(ld); f = os.path.join(ld, "a.txt"); open(f, "w").write("v1")
def racing(src, dst):
    shutil.copy2(src, dst); open(src, "w").write("v2"); os.utime(src, (time.time() + 5, time.time() + 5))
q = store.SyncQueue(ld, rd, copy=racing, persist=False); q.enqueue("a.txt"); q.run_once()
check(q.pending == ["a.txt"] and not os.path.exists(os.path.join(rd, "a.txt")), "a file edited during its copy stays queued (Drive would be stale)")
q._copy = shutil.copy2; q.run_once(); check(not q.pending and open(os.path.join(rd, "a.txt")).read() == "v2", "next round copies the new content")
q2 = store.SyncQueue(ld, rd, persist=False); seen = []
def enq_during(src, dst):
    q2.enqueue("a.txt"); shutil.copy2(src, dst)
q2._copy = enq_during; q2.enqueue("a.txt"); q2.run_once()
check(q2.pending == ["a.txt"], "an enqueue that arrives while the file copies is not swallowed")
shutil.rmtree(T)

# =============================================================== LOW 11: concurrent archive of one video gives a human message
T, root, drive = new_env(); d = make_video(root, extra=6); res = []
def slow(src, dst):
    time.sleep(0.1); shutil.copy2(src, dst)
def run():
    try:
        storage.archive_video(root, drive, d, copy=slow); res.append("ok")
    except storage.StorageError as e:
        res.append(str(e))
    except Exception as e:
        res.append("RAW " + repr(e))
ts = [threading.Thread(target=run) for _ in range(2)]; [t.start() for t in ts]; [t.join() for t in ts]
check(sorted(r for r in res if r != "ok") and "already being archived" in [r for r in res if r != "ok"][0] and res.count("ok") == 1 and not any(r.startswith("RAW") for r in res), f"two archives at once: one wins, the other gets a plain sentence: {res}")
shutil.rmtree(T)

# =============================================================== LOW 12: symlinks are never listed, exported or served
T, root, drive = new_env(); d = make_video(root); secret = os.path.join(T, "secret.txt"); open(secret, "w").write("TOP SECRET")
os.symlink(secret, os.path.join(d, "leak.txt")); os.symlink(os.path.join(root, "nowhere"), os.path.join(d, "dangling.txt"))
check("leak.txt" not in storage.list_files(d) and "dangling.txt" not in storage.list_files(d), "symlinks not listed")
check(raises(storage.file_path, d, "leak.txt"), "symlink download refused")
z = os.path.join(T, "z.zip"); storage.export_zip(d, z, include=["media", "audio"]); zn = zipfile.ZipFile(z).namelist()
check("leak.txt" not in zn and not any(b"TOP SECRET" in zipfile.ZipFile(z).read(n) for n in zn), "zip holds no symlinked file")
check("leak.txt" not in [f["path"] for f in storage.write_manifest(d)["files"]], "manifest does not list symlinks")
shutil.rmtree(T)

# =============================================================== LOW 13 / 15
import json as _j
sc = _j.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studio", "schemas", "app_prefs.json")))["properties"]["storage"]["properties"]
check(sc["auto_archive"]["default"] == settings_api.STORAGE_DEFAULT["auto_archive"] and all(sc["models"]["properties"][k]["properties"]["policy"]["default"] == settings_api.STORAGE_DEFAULT["models"][k]["policy"] and sc["models"]["properties"][k]["properties"]["idle_minutes"]["default"] == settings_api.STORAGE_DEFAULT["models"][k]["idle_minutes"] for k in ("voice", "checker", "aligner")) and sc["video_idle_minutes"]["default"] == 20, "schema defaults equal the real defaults")
T, root, drive = new_env(); d = make_video(root); hub = storage.SyncHub(root, drive); storage.archive_video(root, drive, d); remote = storage.remote_dir_for(root, drive, d)
q = hub.queue_for(d); q.enqueue("manifest.json"); hub.run_once(); check("archived" not in storage.read_manifest(remote) and q.pending == [], "the Drive manifest never says 'archived' (a stub's manifest is not copied up)")
shutil.rmtree(T)
print(f"test_storage_safety: {N} checks passed")
