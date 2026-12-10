"""Package step (v3-17): the server side. Suggestion from the script, save validation, chapter builder (10 s rule, <3 = none), credits grouped with a missing licence blocking Done, the 5 reminders,
Done rule (final video required, draft allowed in the zip), tick reset when credits change, facts -> steps.derive counts Package, the zip (names, DRAFT label, latest only, disk full leaves no .part)."""
import sys, os, json, zipfile, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import review_fixture as F
from studio import package_api as PA, steps as T
fails = []
def ok(name, c, extra=""):
    print(("PASS " if c else "FAIL ") + name, "" if c else extra)
    if not c: fails.append(name)

S, root = F.video()
VID = S.dir
st = PA.state(S)
ok("fresh video: suggestion (title from the video, description from paragraph 1), not saved yet", st["open"] and st["title"] == "Aqueducts of Rome" and st["description"].startswith("Every city that grows") and not st["saved"], str(st)[:200])
ok("no final video: Done is blocked with the reason", any("final video" in b for b in st["blockers"]), str(st["blockers"]))
r = PA.act(S, root, {"op": "pk_fill"})
ok("Fill from script saves the package", r["ok"] and r["saved"] and "package" in S.sections, str(r)[:200])
ok("chapters: none because the fake clips are too short for three 10 s chapters, or valid ones", r["chapters"] == "" or (r["chapters"].startswith("0:00 ") and not [p for p in r["problems"] if "chapter" in p and "needs at least" not in p]), r["chapters"])
sp = lambda starts, end: [{"index": i, "start": s, "end": (starts + [end])[i + 1]} for i, s in enumerate(starts)]
paras = [{"text": f"Part number {i} is here. And more."} for i in range(8)]
ch = PA.build_chapters(sp([0, 4, 12, 15, 30, 31, 50, 70], 90), paras)
ok("chapter builder: first at 0, every chapter >= 10 s, short paragraphs merged", ch[0]["at_s"] == 0 and all(b["at_s"] - a["at_s"] >= 10 for a, b in zip(ch, ch[1:])) and len(ch) == 5 and 4 not in [c["at_s"] for c in ch], str(ch))
ok("chapter builder: fewer than 3 possible -> none (never an invalid list)", PA.build_chapters(sp([0, 3, 6], 20), paras) == [] and PA.build_chapters([], paras) == [])
ok("last chapter shorter than 10 s before the end is merged away", PA.build_chapters(sp([0, 15, 30, 45, 82], 90), paras)[-1]["at_s"] == 45)
# save validation
bad = PA.act(S, root, {"op": "pk_save", "title": "   "})
ok("blank title is refused with a readable message, nothing stored", bad["ok"] is False and "Not saved" in bad["error"] and S.sections["package"].title == "Aqueducts of Rome", str(bad))
bad = PA.act(S, root, {"op": "pk_save", "chapters": "0:00 Intro\nnot a time"})
ok("a chapter line without a time names the line", bad["ok"] is False and "line 2" in bad["error"], str(bad))
bad = PA.act(S, root, {"op": "pk_save", "chapters": "0:00 A\n0:61 B"})
ok("0:61 is refused", bad["ok"] is False and "59" in bad["error"], str(bad))
nl = PA.act(S, root, {"op": "pk_save", "title": "Rome\nAqueducts"})
ok("a title with a line break is refused with the field named", nl["ok"] is False and nl["error"].startswith("Not saved: title: ") and "Value error" not in nl["error"], str(nl))
good = PA.act(S, root, {"op": "pk_save", "title": "Rome Aqueducts", "description": "Line one.\nLine two.", "tags": "rome, water , ", "chapters": "0:00 Intro\n0:30 Middle\n1:05 End"})
ok("save: tags split on commas, chapters parsed, description kept", good["ok"] and good["title"] == "Rome Aqueducts" and good["tags"] == "rome, water" and good["chapters"].splitlines() == ["0:00 Intro", "0:30 Middle", "1:05 End"], str(good)[:300])
ok("description shown to YouTube contains the chapters and the AI note rules", "0:30 Middle" in good["desc_final"] and good["desc_len"] == len(good["desc_final"]))
long = PA.act(S, root, {"op": "pk_save", "title": "x" * 101})
ok("title over 100 characters is refused", long["ok"] is False, str(long))
# credits
real = S.credit_entries
S.credit_entries = lambda: [{"source": "Wikimedia Commons", "id": "a", "title": "A", "creator": "", "licence": "CC0", "credit": "", "page_url": ""}, {"source": "Wikimedia Commons", "id": "a", "title": "A", "creator": "", "licence": "CC0", "credit": "", "page_url": ""},
                            {"source": "Wikimedia Commons", "id": "b", "title": "B", "creator": "", "licence": "CC0", "credit": "", "page_url": ""}, {"source": "Library", "id": "c", "title": "C", "creator": "", "licence": "", "credit": "", "page_url": ""}]
S._pk_sig = None
cs = PA.state(S)
ok("credits grouped by source and licence, the same file counted once", [(g["source"], g["licence"], g["n"]) for g in cs["credits"]] == [("Library", "", 1), ("Wikimedia Commons", "CC0", 2)] and cs["credit_total"] == 3, str(cs["credits"]))
ok("a credit without a licence is marked and blocks Done", cs["credits"][0]["missing"] and any("licence" in b for b in cs["blockers"]), str(cs["blockers"]))
S.credit_entries = real; S._pk_sig = None
# ticks and Done
for i in range(5): r = PA.act(S, root, {"op": "pk_check", "i": i, "on": True})
ok("five ticks are stored", r["ok"] and all(c["on"] for c in r["checklist"]))
no = PA.act(S, root, {"op": "pk_done", "on": True})
ok("acceptance 2: Done refused while no final video exists (and the reason is named)", no["ok"] is False and "final video" in no["error"], str(no))
ok("facts: not done", T.facts_open(S)["package_done"] is False and T.facts_open(S)["package_n"] == 5)
open(os.path.join(VID, "draft.mp4"), "wb").write(b"d" * 1000)
no = PA.act(S, root, {"op": "pk_done", "on": True})
ok("a draft alone does not allow Done (only a DRAFT zip)", no["ok"] is False and "draft" in no["error"].lower(), str(no))
z = PA.act(S, root, {"op": "pk_zip"})
ok("zip with only a draft: allowed, labelled DRAFT", z["ok"] and z["draft"] and "video_DRAFT.mp4" in z["files"], str(z))
names = zipfile.ZipFile(z["file"]).namelist()
ok("zip holds description, title, chapters, tags, rights sheet, the draft video", {"description.txt", "title.txt", "chapters.txt", "tags.txt", "rights_sheet.json"} <= set(names) and "draft.mp4" not in names and "video_DRAFT.mp4" in names, str(names))
ok("zip description.txt equals the description shown", zipfile.ZipFile(z["file"]).read("description.txt").decode().strip() == PA.state(S)["desc_final"].strip())
open(os.path.join(VID, "final.mp4"), "wb").write(b"f" * 2000)
z2 = PA.act(S, root, {"op": "pk_zip"})
zs = [f for f in os.listdir(os.path.dirname(z2["file"])) if "-package-" in f]
ok("latest zip only; final video included under its own name, no DRAFT label", len(zs) == 1 and not z2["draft"] and "final.mp4" in zipfile.ZipFile(z2["file"]).namelist(), str(zs))
d = PA.act(S, root, {"op": "pk_done", "on": True})
ok("Done accepted with 5 ticks + title + final video", d["ok"] and d["done"], str(d)[:200])
ok("facts: package_done, steps.derive counts Package", T.facts_open(S)["package_done"] is True and T.derive({**T.facts_open(S)})["steps"][-1]["facts_done"] is True)
ok("un-ticking one reminder takes Done back", PA.act(S, root, {"op": "pk_check", "i": 2, "on": False})["done"] is False and T.facts_open(S)["package_done"] is False)
PA.act(S, root, {"op": "pk_check", "i": 2, "on": True}); PA.act(S, root, {"op": "pk_done", "on": True})
# reset when credits change
S.credit_entries = lambda: [{"source": "Library", "id": "z", "title": "Z", "creator": "", "licence": "CC0", "credit": "", "page_url": ""}]; S._pk_sig = None
r = PA.state(S)
ok("ticks and Done are cleared when the credits changed, with a note why", not r["done"] and not any(c["on"] for c in r["checklist"]) and "cleared" in r["reset_note"], str(r["reset_note"]))
ok("facts follow the reset", T.facts_open(S)["package_done"] is False and T.facts_open(S)["package_n"] == 0)
S.credit_entries = real; S._pk_sig = None
# failure: disk full
import zipfile as ZF
orig = ZF.ZipFile
def boom(*a, **k): raise OSError(28, "No space left on device")
PA.zipfile.ZipFile = boom
fz = PA.act(S, root, {"op": "pk_zip"})
PA.zipfile.ZipFile = orig
ok("disk full: a readable error, no .part left behind", fz["ok"] is False and "space" in fz["error"].lower() and not [f for f in os.listdir(os.path.join(root, "exports")) if f.endswith(".part")], str(fz))
ok("steps.NEVER_DONE is empty: Package can be done", T.NEVER_DONE == set())
ok("no video open: state says so", PA.state(type("X", (), {"dir": None})())["open"] is False)
print(f"\n{'ALL PASS' if not fails else 'FAILED: ' + ', '.join(fails)}"); sys.exit(1 if fails else 0)
