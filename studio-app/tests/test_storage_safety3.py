"""Round 4 (verifier round 3 on 8d300dd): nothing is ever deleted that is not verified on Drive (dot files, .part, .restore_conflict), only-copy guard without project.json, plain messages for unreadable
videos, wrong-sha restore is a final state (no futile Retry), duplicate never reuses a trashed name."""
import json, os, shutil, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import home_api as H, shell_api, storage, storage_api as A, store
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
def make_video(root, n=1, title="Rome", extra=2):
    d = store.video_dir(root, "Hist", n, title); os.makedirs(os.path.join(d, "audio")); os.makedirs(os.path.join(d, "media"))
    store.atomic_write_json(os.path.join(d, "project.json"), store.new_project("Hist", n, title, ["One.", "Two."], "v"))
    for i in range(extra):
        open(os.path.join(d, "audio", f"p{i}.wav"), "wb").write(b"RIFF" + bytes([i]) * 3000)
    return d
def everything(d):
    return {os.path.relpath(os.path.join(dp, f), d): open(os.path.join(dp, f), "rb").read() for dp, _, fs in os.walk(d) for f in fs}

# ================================================================ F1: archive never deletes a file that is not on Drive
UNKNOWN = {".mynotes": b"my notes", ".drafts/a.txt": b"draft", "media/clip.part": b"half a clip"}
for rel, data in UNKNOWN.items():
    T, root, drive = new_env(); d = make_video(root); os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True); open(os.path.join(d, rel), "wb").write(data)
    before = everything(d)
    e = raises(storage.archive_video, root, drive, d)
    check(e and rel.split("/")[-1] in e and everything(d) == before and os.path.isfile(os.path.join(d, "project.json")), f"archive with {rel}: refused, names the file, nothing deleted ({e})")
    shutil.rmtree(T)
# the verifier's repro: a differing local file in a stub folder -> restore moves it to .restore_conflict -> next archive must not delete it
T, root, drive = new_env(); d = make_video(root); storage.archive_video(root, drive, d)
os.makedirs(os.path.join(d, "audio"), exist_ok=True); open(os.path.join(d, "audio", "p0.wav"), "wb").write(b"MY STRAY FILE")
r = storage.restore_video(root, drive, d); check(r["conflicts"] == ["audio/p0.wav"], "restore kept the stray file aside")
e = raises(storage.archive_video, root, drive, d)
saved = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(d, ".restore_conflict")) for f in fs]
check(e and ".restore_conflict" in e and len(saved) == 1 and open(saved[0], "rb").read() == b"MY STRAY FILE", f"archive refuses while .restore_conflict holds a file that is on no Drive: {e}")
shutil.rmtree(os.path.join(d, ".restore_conflict")); check(storage.archive_video(root, drive, d)["files"] >= 3, "after the user clears it, archive works")
# our own noise is fine to remove
T2, root2, drive2 = new_env(); d2 = make_video(root2); open(os.path.join(d2, ".sync_pending.json"), "w").write("{}"); open(os.path.join(d2, "audio", ".tmp_p0.wav"), "wb").write(b"half copy")
check(storage.archive_video(root2, drive2, d2)["files"] >= 3 and sorted(os.listdir(d2)) == ["manifest.json"], "our own .sync_pending.json and .tmp_ copies do not block the archive and are removed")
# defence in depth: removal itself never deletes an unknown file even if the pre-check was bypassed
T3, root3, drive3 = new_env(); d3 = make_video(root3); open(os.path.join(d3, ".keep"), "wb").write(b"keep me")
m = storage.write_manifest(d3); storage._remove_local(root3, d3); check(os.path.isfile(os.path.join(d3, ".keep")) and not os.path.exists(os.path.join(d3, "project.json")), "_remove_local itself keeps files that are not in the manifest")
for t in (T, T2, T3): shutil.rmtree(t)

# a dot file / .part created WHILE the archive copies (after the first check) also aborts it
for late in (".late-note", "media/late.part"):
    T4, root4, drive4 = new_env(); d4 = make_video(root4)
    def add_late(src, dst, d4=d4, late=late):
        shutil.copy2(src, dst); os.makedirs(os.path.dirname(os.path.join(d4, late)), exist_ok=True); open(os.path.join(d4, late), "wb").write(b"made while archiving")
    e = raises(storage.archive_video, root4, drive4, d4, copy=add_late)
    check(e and os.path.isfile(os.path.join(d4, late)) and os.path.isfile(os.path.join(d4, "project.json")) and storage.state_of(d4) == "local", f"{late} created mid-archive: aborted, everything kept ({e})")
    shutil.rmtree(T4)

# ================================================================ F2: the only-copy guard does not depend on project.json
T, root, drive = new_env(); sh = os.path.join(T, "sh"); os.makedirs(sh)
d = make_video(root); vid = "Hist/" + os.path.basename(d); os.remove(os.path.join(d, "project.json"))          # an interrupted archive / half-restored folder: real files, no project.json
storage.soft_delete(root, sh, vid, now=1000.0, drive_root=drive)
rp = storage.purge_report(root, sh, vid, drive); check(rp["files"] == 2 and rp["only_copy"], f"files without project.json still count: {rp}")
e = raises(storage.purge, root, sh, vid, "DELETE", now=1000.0 + 31 * 86400, drive_root=drive); check(e and "ONLY copy" in e, f"purge of a folder with real files but no project.json is BLOCKED: {e}")
d2 = make_video(root, 2, "Dots"); open(os.path.join(d2, ".mynotes"), "wb").write(b"n"); os.remove(os.path.join(d2, "project.json")); os.remove(os.path.join(d2, "audio", "p0.wav")); os.remove(os.path.join(d2, "audio", "p1.wav"))
v2 = "Hist/" + os.path.basename(d2); storage.soft_delete(root, sh, v2, now=1000.0, drive_root=drive); rp = storage.purge_report(root, sh, v2, drive)
check(rp["files"] == 1 and rp["only_copy"] and rp["unverified"] == [".mynotes"], f"a dot file alone is a file that would be lost: {rp}")
z = os.path.join(T, "z.zip"); import zipfile; storage.export_trash_zip(root, sh, v2, z); check(".mynotes" in zipfile.ZipFile(z).namelist(), "'Export a zip first' includes dot files")
shutil.rmtree(T)

# ================================================================ F8: unreadable video: plain sentences
T, root, drive = new_env(); sh = os.path.join(T, "sh"); os.makedirs(sh); d = make_video(root); open(os.path.join(d, "project.json"), "w").write("{broken")
e = raises(storage.archive_video, root, drive, d); check(e and "JSON" not in e and "Expecting" not in e and "cannot be read" in e and os.path.isfile(os.path.join(d, "project.json")), f"archive of an unreadable video: plain sentence, nothing removed: {e}")
e = raises(storage.duplicate_blank, root, "Hist/" + os.path.basename(d), None, sh); check(e and "JSON" not in e and "Expecting" not in e and "cannot be read" in e, f"duplicate of an unreadable video: plain sentence: {e}")
S = Session(root, lambda p, dd: Engine(p, dd, None, None, None)); S.drive_root, S.shared = drive, sh
r = shell_api.act(S, root, {"op": "sto_archive", "id": "Hist/" + os.path.basename(d)}); check(not r["ok"] and "Expecting" not in r["error"] and "cannot be read" in r["error"], "op sto_archive: same sentence")
rows = {v["id"]: v for v in A.video_rows(S, root)}; check(rows["Hist/" + os.path.basename(d)].get("broken") is True, "storage rows flag the unreadable video (the card disables Archive)")
shutil.rmtree(T)

# ================================================================ F9: a Drive copy that does not match its manifest is a FINAL state
T, root, drive = new_env(); d = make_video(root); storage.archive_video(root, drive, d); rem = storage.remote_dir_for(root, drive, d)
open(os.path.join(rem, "audio", "p1.wav"), "ab").write(b"x")
try:
    storage.restore_video(root, drive, d); check(False, "restore of a damaged Drive copy succeeded")
except storage.StorageDamaged as e:
    check("does not match" in str(e) and "Retry" not in str(e) and "cannot be restored" in str(e), f"honest final message, no 'Retry': {e}")
except storage.StorageError as e:
    check(False, f"damaged Drive copy raised the plain StorageError (retry is offered): {e}")
S = Session(root, lambda p, dd: Engine(p, dd, None, None, None)); S.drive_root = drive
rows = {p["id"]: p for p in H.state(S, root)["projects"]}; row = rows["Hist/" + os.path.basename(d)]
check(row["storage"] == "damaged" and "Drive copy" in row["status"] and "audio/p1.wav" in row["status"], f"Home row says the Drive copy is damaged (not 'Restoring'): {row['status']}")
J = storage.RestoreJobs(); j = J.start("x", lambda p, c: storage.restore_video(root, drive, d, p, c))
for _ in range(60):
    if J.status("x")["state"] != "running": break
    time.sleep(0.05)
check(J.status("x")["state"] == "error" and J.status("x").get("fatal") is True, f"job status carries fatal=True (UI hides Retry): {J.status('x')}")
check(open(os.path.join(rem, "audio", "p1.wav"), "rb").read().endswith(b"x") and not storage.verify_files(rem, storage.read_manifest(rem)) is None, "Drive untouched")
shutil.rmtree(T)

# ================================================================ F10: duplicate never reuses a trashed name
T, root, drive = new_env(); sh = os.path.join(T, "sh"); os.makedirs(sh); d = make_video(root, 1, "Rome"); vid = "Hist/" + os.path.basename(d)
p1 = storage.duplicate_blank(root, vid, None, sh); f1 = "Hist/" + p1["folder"]; storage.soft_delete(root, sh, f1, now=1000.0, drive_root=drive)
p2 = storage.duplicate_blank(root, vid, None, sh)
check(p2["folder"] != p1["folder"] and p2["number"] != p1["number"], f"second duplicate does not reuse the trashed name: {p1['folder']} vs {p2['folder']}")
storage.undo_delete(root, sh, f1, drive_root=drive); check(os.path.isdir(os.path.join(root, "channels", "Hist", p1["folder"])), "Undo of the first delete works (no name clash)")
p3 = storage.duplicate_blank(root, vid, "Same title", sh); p4 = storage.duplicate_blank(root, vid, "Same title", sh); check(p3["folder"] != p4["folder"], "explicit equal titles get different numbers")
shutil.rmtree(T)
print(f"test_storage_safety3: {N} checks passed")
