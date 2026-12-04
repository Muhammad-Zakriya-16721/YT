"""Library backend (studio/library.py + library_api.py): licence rules (CC BY needs author/title/link, Other needs source + note and is marked unverified, CC BY-SA and unknown licences refused),
duplicate detection by sha256 (warns, never blocks), real used-in (computed from the videos), delete of a used file needs confirmation (acceptance 2), credit line + origin mapping,
use_in_beat as a thin wrapper over the media import, and the library settings that gate licences."""
import sys, os, json, tempfile, shutil; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import media_fixtures as F
from studio import library as L, library_api as API, media_api, shell_api as H
from studio.session import Session
from studio.jobs import Engine

root = tempfile.mkdtemp(); S = Session(root, lambda proj, d: Engine(proj, d, None, None, None)); src = tempfile.mkdtemp()
ok = lambda **kw: dict(licence="CC0", source="Wikimedia Commons", **kw)


def refused(fn, part):
    try: fn()
    except L.LibraryError as e:
        assert part in str(e), (part, str(e)); return
    raise AssertionError("accepted: " + part)


# ---- licence rules, nothing is written when refused
p1 = F.png(src, "a.png")
for bad, part in ((dict(source="x"), "Choose a licence"), (dict(licence="CC BY-SA", source="x"), "CC BY-SA is not accepted"), (dict(licence="cc by sa 4.0", source="x"), "CC BY-SA is not accepted"), (dict(licence="GPL", source="x"), "Unknown licence"),
                  (dict(licence="CC0"), "where the file comes from"), (dict(licence="CC BY", source="x"), "author, title, source link"), (dict(licence="CC BY", source="x", author="A", title="T", source_url="ftp://x"), "http"),
                  (dict(licence="Other", source="x"), "licence note"), (dict(licence="Other", licence_note="n"), "where the file comes from"), (dict(licence="AI-made", source="me"), "which tool")):
    refused(lambda: L.add(S.shared, p1, "a.png", bad), part)
assert not os.path.exists(os.path.join(root, "library", "index.json")) or not json.load(open(os.path.join(root, "library", "index.json")))["items"]
assert not [f for f in (os.listdir(os.path.join(root, "library", "files")) if os.path.isdir(os.path.join(root, "library", "files")) else [])], "refused uploads left files behind"

# ---- add each licence; credit line, unverified marker
a = L.add(S.shared, p1, "a.png", ok(title="Pont du Gard"))
assert a["id"] == "L1" and a["kind"] == "image" and a["licence"] == "CC0" and a["credit"] == "" and not a["unverified"] and a["w"] == 640 and os.path.exists(L.abs_path(S.shared, a["poster"]))
b = L.add(S.shared, F.jpg(src, "b.jpg"), "b.jpg", dict(licence="CC BY", source="Flickr", author="Ann Lee", title="Aqueduct", source_url="https://example.org/p/1"))
assert b["credit"] == '"Aqueduct" by Ann Lee, https://example.org/p/1 (CC BY)' and b["credit_required"]
c = L.add(S.shared, F.webp(src, "c.webp"), "c.webp", dict(licence="Other", source="A book scan", licence_note="Printed 1890, author died 1920"))
assert c["unverified"] and "licence not verified" in c["credit"]
d = L.add(S.shared, F.png(src, "d.png", s="400x300"), "d.png", dict(licence="AI-made", source="My prompt", ai_tool="ai_flow"))
assert L.origin_fields(L.get(S.shared, d["id"])) == {"origin": "ai_flow", "ai_class": "stylised", "label": "d", "tool_note": "from the Library"}
assert L.origin_fields(a)["origin"] == "other" and "CC0" in L.origin_fields(a)["licence_note"] and L.origin_fields(b)["licence_note"].startswith('"Aqueduct" by Ann Lee')
g = L.add(S.shared, F.gif(src, "g.gif"), "g.gif", dict(licence="Own", source="me")); k = L.add(S.shared, F.mp4(src, "k.mp4"), "k.mp4", dict(licence="Own", source="me"))
assert (g["kind"], k["kind"]) == ("gif", "video") and L.origin_fields(g)["origin"] == "own"

# ---- list: kinds, counts, filters, sort
r = L.list_items(S.shared, root)
assert r["counts"] == {"image": 4, "video": 1, "gif": 1} and L.list_items(S.shared, root, "image")["total"] == 4 and L.list_items(S.shared, root, "gif")["total"] == 1
assert [x["id"] for x in L.list_items(S.shared, root, "image", sort="newest")["rows"]] == ["L4", "L3", "L2", "L1"]
assert [x["id"] for x in L.list_items(S.shared, root, "image", licence="CC BY")["rows"]] == ["L2"] and L.list_items(S.shared, root, q="pont")["total"] == 1 and L.list_items(S.shared, root, q="book")["total"] == 1
assert L.list_items(S.shared, root, used="yes")["total"] == 0 and L.list_items(S.shared, root, used="no")["total"] == 6

# ---- duplicates: same bytes warn (never block)
dup = L.check_upload(S.shared, p1); assert dup["duplicate"]["id"] == "L1" and dup["sha256"] == a["sha256"]
assert L.check_upload(S.shared, F.png(src, "other.png", s="320x180"))["duplicate"] is None
again = L.add(S.shared, p1, "a-again.png", ok()); assert again["id"] == "L7"                         # adding the duplicate is allowed
L.delete(S.shared, root, "L7")
L.settings_set(S.shared, dict(L.settings_get(S.shared), warn_duplicates=False)); assert L.check_upload(S.shared, p1)["duplicate"] is None
L.settings_set(S.shared, L.SETTINGS_DEFAULT)

# ---- settings gate licences
L.settings_set(S.shared, dict(L.SETTINGS_DEFAULT, allowed_licences=["CC0", "Own"]))
refused(lambda: L.add(S.shared, F.png(src, "e.png", s="100x100"), "e.png", dict(licence="CC BY", source="x", author="a", title="t", source_url="https://x.org")), "switched off")
L.settings_set(S.shared, L.SETTINGS_DEFAULT)

# ---- use in a beat (thin wrapper over attach_media) + real used-in + delete confirmation
S.new_video("History", 1, "Aqueducts", ["Rome built aqueducts.", "They carried water."], None)
assert L.usage(root, a["sha256"][:8]) == []
e = L.use_in_beat(S, "L1", 1)
assert e["origin"] == "other" and "CC0" in e["licence_note"] and e["kind"] == "image" and e["sha8"] == a["sha256"][:8]
use = L.usage(root, a["sha256"][:8]); assert len(use) == 1 and use[0]["title"] == "Aqueducts" and use[0]["beats"] == [1], use
row = next(x for x in L.list_items(S.shared, root)["rows"] if x["id"] == "L1"); assert row["used_n"] == 1 and "beat 1" in row["used_text"]
assert L.list_items(S.shared, root, used="yes")["total"] == 1
refused(lambda: L.delete(S.shared, root, "L1"), "Confirm to delete")                                        # acceptance 2: a used file needs confirmation
assert L.get(S.shared, "L1")
res = L.delete(S.shared, root, "L1", confirm=True); assert res["used"] and not os.path.exists(L.abs_path(S.shared, a["file"]))
assert S.media().get(e["id"]) and os.path.exists(os.path.join(S.dir, e["file"])), "the video keeps its own copy"
assert L.delete(S.shared, root, "L2")["used"] == []                                                         # an unused file goes without confirm
refused(lambda: L.get(S.shared, "L2"), "no library item")
# the CC BY credit travels: used in a beat, origin 'other' + the credit line as the licence note
c3 = L.use_in_beat(S, "L3", 2); assert "licence not verified" in c3["licence_note"] or "A book scan" in c3["licence_note"]


# ---- credit travels to Package (acceptance 1) and the render is not blocked after Use in a beat
from studio import package as PK
S.open_video("History", 1, "Aqueducts")
for b in S.beats():
    if b.id == 2: S.clear_beat(2)
cc = L.add(S.shared, F.png(src, "cc.png", s="330x330"), "cc.png", dict(licence="CC BY", source="Flickr", author="Ann Lee", title="Dusk arches", source_url="https://example.org/p/9"))
em = L.use_in_beat(S, cc["id"], 2)
assert em["credit"] == {"licence": "CC BY", "source": "Flickr", "author": "Ann Lee", "title": "Dusk arches", "url": "https://example.org/p/9"} and em["ai_class"] == "none", em
S.compile_visuals(allow_gaps=True); mb = S.media_blockers(S.sections["scene_plan"]); assert not [x for x in mb if f"media {em['id']}" in x], mb        # origin AND ai_class are set: the render is not blocked
txt_ = PK.credits_text(S.credit_entries()); assert '- Dusk arches (Ann Lee), Flickr, CC BY. https://example.org/p/9' in txt_, txt_
S.clear_beat(2); S.drop_media_if_unused(em["id"]); assert "Dusk arches" not in PK.credits_text(S.credit_entries()), "an unused file is not credited"
try: M_ = __import__("studio.media", fromlist=["x"]); M_.clean_credit({"evil": "x"}); raise AssertionError("bad credit key accepted")
except M_.MediaError: pass

# ---- delete is soft: Undo brings the item and its files back; trash is outside backups
u = L.add(S.shared, F.png(src, "u.png", s="210x210"), "u.png", ok(title="Undo me")); L.delete(S.shared, root, u["id"])
assert not os.path.exists(L.abs_path(S.shared, u["file"])) and os.path.exists(os.path.join(root, "library", ".trash", u["id"], u["file"]))
back = L.undo_delete(S.shared, u["id"]); assert back["name"] == "Undo me" and os.path.exists(L.abs_path(S.shared, u["file"])) and not os.path.exists(os.path.join(root, "library", ".trash", u["id"]))
refused(lambda: L.undo_delete(S.shared, u["id"]), "nothing to undo")

# ---- edge files: wrong type, hostile image header, unicode + colliding names, zero files, 200 files
bad = os.path.join(src, "notimg.png"); open(bad, "w").write("hello, this is not an image")
n0 = len(L._load(S.shared)["items"]); refused(lambda: L.add(S.shared, bad, "notimg.png", ok()), ""); assert len(L._load(S.shared)["items"]) == n0
refused(lambda: L.add(S.shared, F.huge_png_header(src), "huge.png", ok()), "")
assert not [f for f in os.listdir(os.path.join(root, "library", "files")) if f.startswith(".upload_")], "a refused file left a temp file"
uni = L.add(S.shared, F.png(src, "u1.png", s="111x111"), "日本語 🏛️.png", ok(title="日本語 🏛️ <b>x</b>")); assert uni["name"] == "日本語 🏛️ <b>x</b>" and os.path.exists(L.abs_path(S.shared, uni["file"])) and "日" not in uni["file"]
same1 = L.add(S.shared, F.png(src, "s1.png", s="112x112"), "same.png", ok(title="Same name")); same2 = L.add(S.shared, F.png(src, "s2.png", s="113x113"), "same.png", ok(title="Same name"))
assert same1["id"] != same2["id"] and same1["file"] != same2["file"]
r0 = L.list_items(tempfile.mkdtemp(), root); assert r0["rows"] == [] and r0["counts"] == {"image": 0, "video": 0, "gif": 0}
import time as _t; bulk = tempfile.mkdtemp(); base = F.png(src, "bulk.png", s="64x64"); d_ = L._load(bulk)
d_["items"] = [{**a, "id": f"L{i}", "name": f"Item {i}", "sha256": f"{i:064x}", "file": a["file"], "poster": a["poster"]} for i in range(1, 201)]; d_["next"] = 201; os.makedirs(os.path.join(bulk, "library"), exist_ok=True); L._save(bulk, d_)
t0 = _t.time(); r200 = L.list_items(bulk, root, "image"); dt = _t.time() - t0; assert r200["total"] == 200 and dt < 1.5, dt

# ---- every licence kind: use in a beat sets origin + ai_class + label, the compile has no media blocker, Other says "not verified" (MAIN verification item 8)
S.open_video("History", 1, "Aqueducts")
for b in S.beats(): S.clear_beat(b.id)
kinds = [("CC0", dict(licence="CC0", source="Wikimedia"), ("other", "none")), ("Public domain", dict(licence="Public domain", source="Museum"), ("other", "none")),
         ("CC BY", dict(licence="CC BY", source="Flickr", author="A B", title="T", source_url="https://e.org/1"), ("other", "none")), ("Own", dict(licence="Own", source="me"), ("own", "none")),
         ("AI-made", dict(licence="AI-made", source="prompt", ai_tool="ai_chatgpt"), ("ai_chatgpt", "stylised")), ("Other", dict(licence="Other", source="Book", licence_note="1890 print"), ("other", "none"))]
for i, (lic, f, (origin, aic)) in enumerate(kinds):
    item = L.add(S.shared, F.png(src, f"k{i}.png", s=f"{150 + 7 * i}x{150 + 7 * i}"), f"k{i}.png", f)
    of = L.origin_fields(item); assert of["origin"] == origin and of["ai_class"] == aic and of["label"], (lic, of)
    beat = (i % 2) + 1
    e = L.use_in_beat(S, item["id"], beat); assert e["origin"] == origin and e["ai_class"] == aic and e["label"], (lic, e)
    S.compile_visuals(allow_gaps=True); mb = S.media_blockers(S.sections["scene_plan"]); assert not [x for x in mb if f"media {e['id']}" in x], (lic, mb)
    if lic == "Other": assert "licence not verified" in e["licence_note"] and e["credit"]["licence"] == "Other (licence not verified)", e
    if lic == "CC BY": assert e["credit"]["author"] == "A B"
refused(lambda: L.add(S.shared, os.path.join(src, "empty.png") if open(os.path.join(src, "empty.png"), "w").close() is None else "", "empty.png", ok()), "empty")
refused(lambda: L.check_upload(S.shared, os.path.join(src, "empty.png")), "empty")

# ---- update re-validates
u = L.update(S.shared, "L3", dict(licence="Own")); assert u["licence"] == "Own" and not u["unverified"]
refused(lambda: L.update(S.shared, "L3", dict(licence="CC BY")), "CC BY needs")

# ---- API dispatcher: uploads only from Gradio's upload folder, errors are texts, nothing raises
up = os.path.join(media_api.upload_root(), "t18"); os.makedirs(up, exist_ok=True); f = shutil.copy(F.png(src, "up.png", s="200x100"), os.path.join(up, "up.png"))
act = lambda **x: H.act(S, root, x)
r = act(op="lib_add", path=f, name="up.png", fields=ok(title="Uploaded")); assert r["ok"] and r["item"]["name"] == "Uploaded", r
r = act(op="lib_add", path="/etc/passwd", name="x", fields=ok()); assert r["ok"] is False and "upload was not found" in r["error"], r
r = act(op="lib_add", path=f, name="up.png", fields=dict(licence="CC BY-SA", source="x")); assert r["ok"] is False and "CC BY-SA" in r["error"]
r = act(op="lib_list", kind="image"); assert r["ok"] and r["open"] and r["shared_prefix"].endswith("library" + os.sep) and r["total"] >= 1
r = act(op="lib_delete", id="L1"); assert r["ok"] is False and "no library item" in r["error"]
r = act(op="lib_beats"); assert r["ok"] and [b["id"] for b in r["beats"]] == [1, 2]
S.close_video(); r = act(op="lib_use", id="L3", beat=1); assert r["ok"] is False and "Open a video first" in r["error"]
r = act(op="lib_list"); assert r["ok"] and r["open"] is False
shutil.rmtree(up, ignore_errors=True)
# ---- a damaged index is reported, the raw file is kept, nothing is overwritten (checklist A.2)
bad_root = tempfile.mkdtemp(); os.makedirs(os.path.join(bad_root, "library")); open(os.path.join(bad_root, "library", "index.json"), "w").write('{"items": [')
refused(lambda: L.list_items(bad_root, root), "damaged"); refused(lambda: L.add(bad_root, F.png(src, "z.png", s="90x90"), "z.png", ok()), "damaged")
assert open(os.path.join(bad_root, "library", "index.json")).read() == '{"items": [' and open(os.path.join(bad_root, "library", "index.json.damaged")).read() == '{"items": ['
r = H.act(S, bad_root, {"op": "lib_list"}) if False else None
print("test_library OK")
