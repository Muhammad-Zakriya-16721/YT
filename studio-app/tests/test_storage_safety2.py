"""Round 3 of the data-safety review (MAIN verifier on 97fbc3b): purge of the ONLY copy, open/save during archive, garbage manifests/trash, restore conflicts, stub manifest never rewritten,
same-device Drive, undo over an existing video, schema block default."""
import json, os, shutil, sys, tempfile, threading, time, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import home_api as H, settings_api, shell_api, storage, storage_api as A, store
from studio.jobs import Engine
from studio.session import Session
storage.ALLOW_SAME_DEVICE = True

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
    except Exception as e:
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
OC = "DELETE ONLY COPY"; LATE = 1000.0 + 31 * 86400

# ================================================================ N1: purge of the only copy
T, root, drive = new_env(); sh = os.path.join(T, "sh"); os.makedirs(sh)
def trashed(n, title, synced):
    d = make_video(root, n, title); vid = f"Hist/{os.path.basename(d)}"
    if synced:
        m = storage.write_manifest(d); storage.push_to_drive(d, storage.remote_dir_for(root, drive, d), m); store.atomic_write_json(os.path.join(storage.remote_dir_for(root, drive, d), "manifest.json"), m)
    storage.soft_delete(root, sh, vid, now=1000.0, drive_root=drive); return vid
v_syn, v_uns, v_part = trashed(1, "Synced", True), trashed(2, "Unsynced", False), trashed(3, "Partial", True)
rp = storage.purge_report(root, sh, v_syn, drive); check(rp["files"] == 5 and rp["verified"] == 5 and not rp["only_copy"] and rp["drive_ok"], f"synced: every file verified, not the only copy: {rp}")
rp = storage.purge_report(root, sh, v_uns, drive); check(rp["verified"] == 0 and rp["only_copy"] and len(rp["unverified"]) == 5, f"unsynced: nothing verified, the only copy: {rp}")
t3 = os.path.join(root, ".trash", [i for i in storage.trash_list(sh) if i["id"] == v_part][0]["local"]); r3 = os.path.join(drive, "channels", "Hist", os.path.basename(t3).split("__")[1])
os.remove(os.path.join(r3, "audio", "p1.wav")); open(os.path.join(r3, "audio", "p2.wav"), "ab").write(b"x")
rp = storage.purge_report(root, sh, v_part, drive); check(rp["verified"] == 3 and sorted(rp["unverified"]) == ["audio/p1.wav", "audio/p2.wav"] and rp["only_copy"], f"partly synced: 2 of 5 unverified (missing file, changed file): {rp}")
e = raises(storage.purge, root, sh, v_uns, "DELETE", now=LATE, drive_root=drive); check(e and "ONLY copy" in e and "5 of 5" in e and os.path.isdir(os.path.join(root, ".trash", [i for i in storage.trash_list(sh) if i["id"] == v_uns][0]["local"])), f"unsynced purge BLOCKED with the reason: {e}")
check(raises(storage.purge, root, sh, v_uns, "DELETE", now=LATE, drive_root=drive, only_copy_confirm="delete only copy") and raises(storage.purge, root, sh, v_uns, "DELETE", now=LATE, drive_root=drive, only_copy_confirm="DELETE"), "only the exact phrase DELETE ONLY COPY overrides")
check(raises(storage.purge, root, sh, v_syn, "DELETE", now=LATE, drive_root=None) and "ONLY copy" in raises(storage.purge, root, sh, v_syn, "DELETE", now=LATE, drive_root=os.path.join(T, "gone")), "Drive unreachable: even a synced video counts as the only copy")
storage.purge(root, sh, v_syn, "DELETE", now=LATE, drive_root=drive); check(v_syn not in [i["id"] for i in storage.trash_list(sh)] and os.path.isdir(os.path.join(drive, "channels", "Hist", "EP01_Synced")), "synced: plain typed DELETE works, Drive untouched")
rp = storage.sync_trash(root, sh, v_part, drive); check(rp["verified"] == rp["files"] and not rp["only_copy"], f"'Sync to Drive first' repairs the partly synced one: {rp}")
check(storage.read_manifest(r3).get("deleted_at"), "...and the Drive manifest keeps its deleted mark")
rp = storage.sync_trash(root, sh, v_uns, drive); check(not rp["only_copy"], "'Sync to Drive first' for the unsynced one")
z = os.path.join(T, "ex.zip"); storage.export_trash_zip(root, sh, v_uns, z); check("project.json" in zipfile.ZipFile(z).namelist() and "manifest.json" in zipfile.ZipFile(z).namelist(), "'Export a zip first' makes a zip of the trashed copy")
storage.purge(root, sh, v_uns, "DELETE", now=LATE, drive_root=drive); check(v_uns not in [i["id"] for i in storage.trash_list(sh)], "after syncing, the plain typed word is enough")
v_new = trashed(4, "Unsynced2", False); storage.purge(root, sh, v_new, "DELETE", now=LATE, drive_root=drive, only_copy_confirm=OC); check(v_new not in [i["id"] for i in storage.trash_list(sh)], "the override phrase destroys the only copy on purpose")
S = Session(root, lambda p, d: Engine(p, d, None, None, None)); S.drive_root, S.shared = drive, sh
d5 = make_video(root, 5, "Honest"); r = shell_api.act(S, root, {"op": "sto_delete", "ids": ["Hist/" + os.path.basename(d5)]}); check(r["ok"] and r["items"][0]["only_copy"] is True, "sto_delete tells the UI whether the local copy is the only copy (soft-delete text)")
r = shell_api.act(S, root, {"op": "sto_purge_check", "id": "Hist/" + os.path.basename(d5)}); check(r["ok"] and r["only_copy"] and r["files"] == 5, "sto_purge_check op")
shutil.rmtree(T)

# ================================================================ N2: open / save / new files during archive
T, root, drive = new_env(); d = make_video(root); vid = "Hist/" + os.path.basename(d)
S = Session(root, lambda p, dd: Engine(p, dd, None, None, None)); S.drive_root = drive
gate, release, res = threading.Event(), threading.Event(), {}
def slow(src, dst):
    gate.set(); release.wait(5); shutil.copy2(src, dst)
def arch():
    try:
        res["r"] = storage.archive_video(root, drive, d, copy=slow)
    except storage.StorageError as e:
        res["r"] = str(e)
t = threading.Thread(target=arch); t.start(); gate.wait(5)
try:
    S.open_video("Hist", 1, "Rome"); check(False, "open succeeded during archive")
except ValueError as e:
    check("being archived or restored" in str(e), f"opening a video while it is archived is refused with a plain sentence: {e}")
except Exception as e:
    check(False, f"opening during an archive raised {e!r} instead of a plain refusal")
release.set(); t.join(10); check(isinstance(res["r"], dict) and storage.state_of(d) == "drive", "the archive itself completed")
# a file created mid-archive: archive aborts, nothing deleted
shutil.rmtree(T); T, root, drive = new_env(); d = make_video(root)
def add_file(src, dst):
    shutil.copy2(src, dst); open(os.path.join(d, "audio", "NEW.wav"), "wb").write(b"made while archiving")
e = raises(storage.archive_video, root, drive, d, copy=add_file)
check(e and "changed while" in e and os.path.isfile(os.path.join(d, "audio", "NEW.wav")) and os.path.isfile(os.path.join(d, "project.json")) and storage.state_of(d) == "local", f"file created mid-archive: aborted, everything still local: {e}")
check(not storage.read_manifest(d).get("archived"), "...and no stub flag was left behind")
def edit_file(src, dst):
    shutil.copy2(src, dst); open(os.path.join(d, "audio", "p0.wav"), "ab").write(b"edit")
e = raises(storage.archive_video, root, drive, d, copy=edit_file); check(e and "changed while" in e and open(os.path.join(d, "audio", "p0.wav"), "rb").read().endswith(b"edit"), f"file edited mid-archive: aborted, the edit is kept: {e}")
flag = {"open": False}
e = raises(storage.archive_video, root, drive, d, still_closed=lambda: False); check(e and "opened while" in e and storage.state_of(d) == "local", f"video opened in the window: archive aborts right before deleting ({e})")
# save into a stub / restoring folder is refused
storage.archive_video(root, drive, d)
S2 = Session(root, lambda p, dd: Engine(p, dd, None, None, None)); S2.drive_root = drive; S2.dir = d; S2.project = {"channel": "Hist", "folder": os.path.basename(d), "paragraphs": []}; S2.sections = {}
try:
    S2._need(); check(False, "a stub folder accepted a save")
except ValueError as e:
    check("Not saved" in str(e), f"a Session pointing at a stub folder refuses to save (R20 'Not saved: ...'): {e}")
shutil.rmtree(T)

# ================================================================ N5: garbage everywhere
T, root, drive = new_env(); sh = os.path.join(T, "sh"); os.makedirs(sh); S = Session(root, lambda p, dd: Engine(p, dd, None, None, None)); S.drive_root, S.shared = drive, sh
def stub_with(i, mutate):
    dd = os.path.join(root, "channels", "Hist", f"EP{i:03d}_V{i}"); os.makedirs(dd)
    m = {"format": 1, "title": f"V{i}", "channel": "Hist", "number": i, "paras": 1, "bytes": 3, "summary": None, "written": "2026-01-01T00:00:00", "files": [{"path": "project.json", "size": 3, "sha256": "0" * 64}], "archived": True}
    mutate(m); json.dump(m, open(os.path.join(dd, "manifest.json"), "w")); return dd
for i, mut in enumerate((lambda m: m.update(summary="garbage"), lambda m: m.update(summary={"steps": "x"}), lambda m: m.update(summary=[1, 2]), lambda m: m.update(title=5), lambda m: m.update(files="nope"),
                          lambda m: m.update(files=[{"path": 3}]), lambda m: m.update(bytes="many"), lambda m: m.update(written=12)), start=1):
    stub_with(i, mut)
try:
    rows = H.state(S, root)["projects"]; check(len(rows) == 8, f"a Home list with 8 garbage manifests still renders 8 rows ({len(rows)})")
    sw = shell_api.projects(S, root); check(len(sw) == 8, "and so does the switcher")
except Exception as e:
    check(False, f"garbage manifest crashed the list: {e!r}")
check(all(r["storage"] in ("drive", "damaged") for r in rows) and any(r["storage"] == "damaged" for r in rows), "unusable manifests are listed as 'damaged', never dropped")
dm = [r for r in rows if r["storage"] == "damaged"][0]; check("Manifest damaged" in dm["status"], "damaged row says 'Manifest damaged'")
json.dump({"items": [{"id": 5}, "x", {"id": "a/b", "title": 7, "deleted_at": "soon", "purge_after": [], "local": 9}, {"id": "a/b/c"}, None]}, open(os.path.join(sh, "trash.json"), "w"))
try:
    ti = storage.trash_list(sh); di = storage.deleted_items(root, sh, drive); st = A.state(S, root); st2 = H.state(S, root)
    check(len(ti) == 1 and ti[0]["title"] == "a/b" and ti[0]["deleted_at"] == 0.0 and ti[0]["local"] == "", "trash.json with garbage field types is sanitised (one valid item kept, defaults filled)")
except Exception as e:
    check(False, f"garbage trash.json crashed a listing: {e!r}")
# restore: a corrupt Drive manifest is NEVER restored by size only
d = make_video(root, 20, "Corrupt"); storage.archive_video(root, drive, d); rm = os.path.join(storage.remote_dir_for(root, drive, d), "manifest.json"); open(rm, "w").write("{not json")
e = raises(storage.restore_video, root, drive, d); check(e and "damaged" in e and storage.state_of(d) in ("drive", "damaged"), f"corrupt Drive manifest: restore refuses (not a silent size-only restore): {e}")
check(not os.path.exists(os.path.join(d, "project.json")), "...and copied nothing")
rr = storage.sync_stubs(root, drive); check(storage.state_of(d) in ("drive", "damaged"), "stub of a damaged Drive manifest is listed honestly")
shutil.rmtree(T)

# ================================================================ N6: a stray local file is moved aside, not overwritten
T, root, drive = new_env(); d = make_video(root); storage.archive_video(root, drive, d); os.makedirs(os.path.join(d, "audio"), exist_ok=True); open(os.path.join(d, "audio", "p0.wav"), "wb").write(b"STRAY LOCAL FILE")
r = storage.restore_video(root, drive, d)
ca = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(d, ".restore_conflict")) for f in fs]
check(r["conflicts"] == ["audio/p0.wav"] and len(ca) == 1 and open(ca[0], "rb").read() == b"STRAY LOCAL FILE" and not open(os.path.join(d, "audio", "p0.wav"), "rb").read().startswith(b"STRAY"), "the differing local file is kept in .restore_conflict, the Drive file restored")
check(".restore_conflict" not in " ".join(storage.list_files(d)), "...and the aside folder is not part of the video's files")
shutil.rmtree(T)

# ================================================================ N7: the late manifest writer never touches a stub
T, root, drive = new_env(); d = make_video(root); storage.archive_video(root, drive, d); before = open(os.path.join(d, "manifest.json")).read()
storage.manifest_writer(root)(d); check(open(os.path.join(d, "manifest.json")).read() == before and storage.read_manifest(d)["archived"], "a late manifest write leaves the archived stub exactly as it was")
d2 = make_video(root, 2, "Crash"); storage.FAULT = "archive:after_stub"
try:
    storage.archive_video(root, drive, d2)
except storage.Crash:
    pass
storage.FAULT = None; b2 = open(os.path.join(d2, "manifest.json")).read()
storage.manifest_writer(root)(d2); check(open(os.path.join(d2, "manifest.json")).read() == b2, "a folder killed right after the stub write is not rewritten blindly by the writer either")
shutil.rmtree(T)

# duplicate of an archived (stub) video explains itself
T, root, drive = new_env(); d = make_video(root, 1, "Stubbed"); storage.archive_video(root, drive, d)
e = raises(storage.duplicate_blank, root, "Hist/" + os.path.basename(d)); check(e and "Drive only" in e, f"duplicate of a Drive-only video says why: {e}")
shutil.rmtree(T)

# ================================================================ same device, undo over existing, clean messages
T = tempfile.mkdtemp(); root = os.path.join(T, "local"); os.makedirs(root); dr = os.path.join(T, "fakedrive"); os.makedirs(dr); d = make_video(root)
storage.ALLOW_SAME_DEVICE = False
storage.mark_drive(dr)                                                                # marker without a real mount
ok, why = storage.drive_ok(root, dr); check(not ok and "same disk" in why, f"same device without a real mount is refused: {why}")
e = raises(storage.archive_video, root, dr, d); check(e and "same disk" in e and os.path.isfile(os.path.join(d, "project.json")) and not os.path.exists(os.path.join(dr, "channels")), "archive refused, nothing written")
hub = storage.SyncHub(root, dr); q = hub.queue_for(d); q.enqueue("project.json"); q.run_once(); check(q.pending == ["project.json"] and not os.path.exists(os.path.join(dr, "channels")), "sync refused the same way")
json.dump({"note": "x", "mount_point": os.path.join(T, "not_a_mount")}, open(os.path.join(dr, storage.SENTINEL), "w")); check(not storage.drive_ok(root, dr)[0], "a sentinel that claims a mount that is not one does not help")
check(raises(storage.mark_drive, dr, os.path.join(T, "still_not_a_mount")), "mark_drive refuses a mount point that is not a mount")
storage.ALLOW_SAME_DEVICE = True
ok, why = storage.drive_ok(root, os.path.join(T, "nodrive")); check(not ok and "not there" in why, f"missing Drive folder says 'not there': {why}")
shutil.rmtree(T)
T, root, drive = new_env(); sh = os.path.join(T, "sh"); os.makedirs(sh); d = make_video(root, 1, "Twin"); vid = "Hist/" + os.path.basename(d)
storage.soft_delete(root, sh, vid, now=1000.0, drive_root=drive); d_new = make_video(root, 1, "Twin"); newsnap = {f: open(os.path.join(d_new, f), "rb").read() for f in storage.list_files(d_new)}
e = raises(storage.undo_delete, root, sh, vid, drive_root=drive); check(e and "already exists" in e and {f: open(os.path.join(d_new, f), "rb").read() for f in storage.list_files(d_new)} == newsnap and storage.trash_list(sh), f"undo over an existing video refused, both kept: {e}")
shutil.rmtree(T)

# ================================================================ schema block default equals the real default
sch = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studio", "schemas", "app_prefs.json")))["properties"]["storage"]
check(sch["default"] == settings_api.STORAGE_DEFAULT, f"the storage block default in the schema equals STORAGE_DEFAULT: {sch['default']}")
print(f"test_storage_safety2: {N} checks passed")
