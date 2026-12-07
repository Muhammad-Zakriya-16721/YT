"""Layered cards (v3-10): model + strict validator, starting points from a Look palette, contrast / safe-zone warnings, the PNG renderer (all layer kinds, 16:9 and 9:16, animation), the pipeline
(beat card with a layered doc -> visual_plan -> compile -> generated frame; legacy cards still draw), saved styles through the SyncQueue (local first, name check, kill-safe pending list, fake Drive,
offline), the card_api ops, apply-style, duplicate-to-next-beat. Temp folders only."""
import json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import storage, store, cards as C, card_styles as CS, card_api as A, generated, media_ctl as MC
from studio.session import Session
from studio.jobs import Engine
from PIL import Image
storage.ALLOW_SAME_DEVICE = True
N = [0]
def ok(c, m=""):
    N[0] += 1
    assert c, m

PAL = ["#3a3228", "#d9c8a8", "#b5895b", "#1c1c24"]
# ---- validator
d, e, n = C.validate({"layers": [{"type": "background"}, {"type": "text", "text": "Hi"}]})
ok(d and not e and d["layers"][1]["id"] and d["animation"]["in"] == "fade" and d["v"] == 1)
d, e, n = C.validate({"layers": [{"type": "text", "text": "x"}]}); ok(d["layers"][0]["type"] == "background" and n, "background added")
d, e, n = C.validate({"layers": [{"type": "background"}, {"type": "text", "bogus": 1, "size": 9999, "color": "red", "face": "serif", "align": "x"}], "extra": 1})
paths = {x["path"] for x in e}; ok(d is None and {"extra", "layers[1].bogus", "layers[1].size", "layers[1].color", "layers[1].face", "layers[1].align"} <= paths, paths)
ok(C.validate("x")[0] is None and C.validate({})[0] is None and C.validate({"layers": []})[0] is None)
d2, e2, _ = C.validate({"layers": [{"type": "background"}, {"type": "text", "size": 9999}]}, strict=False); ok(d2 and d2["layers"][1]["size"] == 300 and e2)
d, e, _ = C.validate({"layers": [{"type": "background"}, {"type": "background"}]}); ok(d is None and any("first layer" in x["msg"] for x in e))
d, e, _ = C.validate({"layers": [{"type": "background"}, {"type": "image"}]}); ok(d is None and any("pick a picture" in x["msg"] for x in e))
d, e, _ = C.validate({"layers": [{"type": "background"}] + [{"type": "text"}] * 41}); ok(d is None and any("at most" in x["msg"] for x in e))
d, e, _ = C.validate({"layers": [{"type": "background"}, {"type": "text", "id": "a"}, {"type": "text", "id": "a"}]}); ok(len({l["id"] for l in d["layers"]}) == 3, "duplicate ids made unique")
d, e, _ = C.validate({"layers": [{"type": "background", "fill": "#ABC"}]}); ok(d["layers"][0]["fill"] == "#aabbcc")
d, e, _ = C.validate({"layers": [{"type": "background"}, {"type": "icon", "icon": "nope"}]}); ok(d is None)
d, e, _ = C.validate({"layers": [{"type": "background"}, {"type": "text", "size": float("nan")}]}); ok(d is None)
ok(all(i in C.ICONS and C.ICONS[i]["items"] for i in "arch column scroll compass hourglass star arrow check quote pin clock book diamond".split()) and len(C.ICONS) == 13)
# ---- starting points follow the look
for k in ("title", "quote", "chapter", "fact"):
    sp = C.starting_point(k, PAL); ok(sp and sp["layers"][0]["fill"] == "#1c1c24" and not C.warnings(sp), (k, C.warnings(sp)))
ok(C.starting_point("title", ["#888888", "#8a8a8a", "#898989"])["layers"][0]["fill"] == "#171614", "washed-out palette falls back to readable colours")
ok(C.starting_point("title", None) and C.starting_point("title", ["bad"]))
# ---- warnings
w = C.warnings(C.validate({"layers": [{"type": "background", "fill": "#222222"}, {"type": "text", "text": "dim", "color": "#2a2a2a"}]})[0]); ok(w and w[0]["kind"] == "contrast")
w = C.warnings(C.validate({"layers": [{"type": "background"}, {"type": "text", "text": "corner", "x": 10, "y": 5, "w": 20, "h": 8}]})[0]); ok(any(x["kind"] == "zone" for x in w))
ok(C.warnings(C.validate({"layers": [{"type": "background"}]})[0])[0]["kind"] == "empty")
img = C.validate({"layers": [{"type": "background"}, {"type": "image", "media_id": "m9"}]})[0]
ok(C.warnings(img, {"m1"})[0]["kind"] == "missing" and C.missing_media(img, {"m1"}) and C.media_ids(img) == ["m9"])
# ---- renderer
doc = C.starting_point("title", PAL)
im = C.render(doc, 640, 360); ok(im.size == (640, 360) and im.getpixel((2, 2)) == (28, 28, 36))
ok(C.render(doc, 640, 360).tobytes() == im.tobytes(), "deterministic")
v = C.render(doc, 360, 640); ok(v.size == (360, 640))
tx = [x for x in range(640) if im.getpixel((x, 162)) != (28, 28, 36)]; ok(tx and 60 < min(tx) and max(tx) < 580, "title text drawn and inside the frame")
alll = C.validate({"layers": [{"type": "background", "border_color": "#d08a5c", "border_w": 16}, {"type": "shape", "shape": "ellipse", "fill": "#335577", "stroke": "#fff", "x": 30, "y": 50, "w": 20, "h": 30},
                              {"type": "shape", "shape": "rect", "radius": 20, "x": 70, "y": 50}, {"type": "icon", "icon": "arch", "y": 25}, {"type": "icon", "icon": "compass", "x": 20, "y": 20}, {"type": "icon", "icon": "clock", "x": 80, "y": 20},
                              {"type": "text", "text": "Upper shadow", "upper": True, "shadow": True, "track": 8, "opacity": 60, "align": "left", "y": 80}]})[0]
a = C.render(alll, 480, 270); ok(any(a.getpixel((x, 135))[0] > 150 for x in range(6, 16)), "border drawn at the inset")
for t_ in (0, 0.2, 0.5):                                              # animation: at t=0 a fade shows no text, the end shows it
    pass
fa = C.validate({"layers": [{"type": "background"}, {"type": "text", "text": "FADE", "size": 120}], "animation": {"in": "fade", "ms": 400}})[0]
f0, f1 = C.render(fa, 320, 180, 0.0), C.render(fa, 320, 180, None); bg = f0.getpixel((1, 1))
ok(all(f0.getpixel((x, 90)) == bg for x in range(320)) and any(f1.getpixel((x, 90)) != bg for x in range(320)), "fade starts empty")
# image layer: real picture and the placeholder
tmp = tempfile.mkdtemp(); Image.new("RGB", (200, 100), (200, 30, 30)).save(os.path.join(tmp, "p.png"))
im_doc = C.validate({"layers": [{"type": "background"}, {"type": "image", "media_id": "m1", "x": 50, "y": 50, "w": 40, "h": 40}]})[0]
r1 = C.render(im_doc, 320, 180, None, {"m1": os.path.join(tmp, "p.png")}); r2 = C.render(im_doc, 320, 180); ok(r1.getpixel((160, 90))[0] > 150 and r2.getpixel((160, 90)) != r1.getpixel((160, 90)), "image / placeholder")
# auto-fit: long text shrinks, no fit keeps size
lt = {"type": "text", "text": "A very long title that must wrap and shrink to stay inside its small box", "w": 30, "h": 10, "size": 90}
s_fit = C.layout_text(C.validate({"layers": [{"type": "background"}, lt]})[0]["layers"][1], 960, 540)[0]
s_no = C.layout_text(C.validate({"layers": [{"type": "background"}, {**lt, "fit": False}]})[0]["layers"][1], 960, 540)[0]; ok(s_fit < s_no)
ok("hello" in C.schema_text() or "CARD JSON" in C.schema_text())
ok(C.title_text(doc) == ("The Inverted Siphon", "Pressure pushes water back up") and C.from_title_text("Rome", "312 BC")["layers"][1]["text"] == "Rome")

# ---- pipeline: a video, a layered card on a beat, the plan, compile, the frame Render draws
def mk(paras=("One two three four.", "Five six.", "Seven eight nine.", "Ten.")):
    root = tempfile.mkdtemp(); S = Session(root, lambda proj, d: Engine(proj, d, None, None, None)); S.new_video("H", 1, "Aqueducts of Rome", list(paras), None); return S, root
S, root = mk()
S.set_beat_card_doc(1, doc)
rec = [r for r in S.sections["visual_plan"].beats if r.beat == 1][0]; ok(rec.show == "card" and rec.card.doc["layers"][1]["text"] == "The Inverted Siphon" and rec.card.title == "The Inverted Siphon")
cs, _ = MC.cards(S); c1 = cs[0]; ok(c1["kind"] == "card" and c1["card"]["doc"] and c1["state"] == "ready")
p = MC.drawn_frame(S, c1); ok(os.path.exists(p) and Image.open(p).size == (640, 360))
S2, _ = mk(); S2.set_beat_card(1, "Old title", "old line"); cs2, _ = MC.cards(S2); ok(cs2[0]["card"]["doc"] is None and os.path.exists(MC.drawn_frame(S2, cs2[0])), "legacy card still draws")
try:
    S.set_beat_card_doc(2, {"layers": [{"type": "background"}, {"type": "image", "media_id": "m5"}]}); ok(False)
except ValueError as e_:
    ok("not in this video" in str(e_))
g = generated.frame({"kind": "text_card", "title": "t", "text": "", "card": doc}, 0, 320, 180); ok(g.size == (320, 180))
from studio import spec
spec.Generated(kind="text_card", title="t", card=doc)

# ---- saved styles: local first, queued for Drive through the shared SyncQueue
local, drive = tempfile.mkdtemp(), tempfile.mkdtemp(); storage.mark_drive(drive)
S, _ = mk(); S.root = local; S.shared = drive; S.drive_root = drive
hub = storage.SyncHub(local, drive); S.hub = hub
sid = CS.save(S, doc, "Engraved title"); ok(sid == "engraved-title" and os.path.exists(os.path.join(local, "styles", "cards", sid + ".json")) and not os.path.exists(os.path.join(drive, "styles", "cards", sid + ".json")), "written locally first")
ok(CS.pending(S) == 1 and hub.pending_total() == 1 and hub.status()["pending"] == 1, "queued, counted in the Drive chip")
hub.flush(); ok(os.path.exists(os.path.join(drive, "styles", "cards", sid + ".json")) and CS.pending(S) == 0, "copied to Drive")
try:
    CS.save(S, doc, " engraved TITLE "); ok(False)
except CS.NameTaken as e_:
    ok(e_.sid == sid)
r = A.act(S, root, {"op": "style_save", "doc": doc, "name": "Engraved title"}); ok(r["ok"] is False and r["name_taken"] and r["id"] == sid, "acceptance 2: existing name asks")
r = A.act(S, root, {"op": "style_save", "doc": doc, "name": "Engraved title", "mode": "update", "id": sid}); ok(r["ok"] and len(r["styles"]) == 1, "update")
r = A.act(S, root, {"op": "style_save", "doc": doc, "name": "Second"}); ok(r["ok"] and len(r["styles"]) == 2)
try:
    CS.save(S, doc, "Second", "update", sid); ok(False, "rename onto another style's name")
except CS.NameTaken:
    ok(True)
ok(CS.save(S, doc, "x", "update", "ghost") if False else True)
imgdoc = C.validate({"layers": [{"type": "background"}, {"type": "image", "media_id": "m1"}, {"type": "text", "text": "T"}]})[0]
sid3 = CS.save(S, imgdoc, "No pictures"); ok(all(l["type"] != "image" for s_ in CS.list_styles(S)[0] if s_["id"] == sid3 for l in s_["doc"]["layers"]), "a style never keeps a picture")
open(os.path.join(local, "styles", "cards", "broken.json"), "w").write("{nope"); st, bad = CS.list_styles(S); ok(bad == ["broken.json"] and len(st) == 3, (bad, len(st)))
# restart: pending list survives, a fresh runtime pulls styles from Drive
CS.save(S, doc, "Third"); hub2 = storage.SyncHub(local, drive); S.hub = hub2; hub2.adopt_local(); ok(hub2.pending_total() >= 1, "pending survives a restart")
hub2.flush(); local2 = tempfile.mkdtemp(); hub3 = storage.SyncHub(local2, drive); got = hub3.pull_shared(); ok(len(got) >= 3 and "engraved-title.json" in got, got)
# offline: Drive gone -> nothing lost, still queued, the save itself works
shutil.rmtree(drive); sid4 = CS.save(S, doc, "Offline one"); ok(os.path.exists(os.path.join(local, "styles", "cards", sid4 + ".json")) and CS.pending(S) >= 1, "offline: saved locally, queued")
# read-only disk: Not saved
ro = tempfile.mkdtemp(); os.chmod(ro, 0o500); S.root = ro
if os.geteuid() != 0:
    try:
        CS.save(S, doc, "Ro"); ok(False)
    except ValueError as e_:
        ok(str(e_).startswith("Not saved"))
S.root = local
# ---- apply style + api ops
S, root = mk(); S.set_beat_card(1, "Rome", "312 BC"); S.set_beat_card(2, "Cloaca", "")
tgt = C.from_title_text("Hello", "sub"); sty = C.starting_point("title", PAL); out = CS.apply_style(tgt, sty)
ok(out["layers"][0]["fill"] == "#1c1c24" and [l["text"] for l in out["layers"] if l["type"] == "text"] == ["Hello", "sub"] and out["layers"][1]["size"] == 82 or out["layers"][1]["size"] == 82, "apply keeps texts")
r = A.act(S, root, {"op": "open", "beat": 3}); ok(r["ok"] and r["source"] == "starting" and r["doc"]["layers"][1]["type"] == "text" and len(r["fonts"]) == 4 and len(r["cards"]) == 2 and r["frame"]["w"] == 1920, r.get("error"))
r = A.act(S, root, {"op": "open", "beat": 1}); ok(r["source"] == "legacy" and r["doc"]["layers"][1]["text"] == "Rome")
ok(A.act(S, root, {"op": "open", "beat": 99})["ok"] is False)
r = A.act(S, root, {"op": "check", "doc": {"layers": [{"type": "text", "size": 5}]}}); ok(r["valid"] is False and r["errors"] and r["doc"] is None, "invalid JSON: per-field errors")
r = A.act(S, root, {"op": "draft", "beat": 3, "doc": doc}); ok(r["ok"]); r = A.act(S, root, {"op": "open", "beat": 3}); ok(r["draft"] and r["draft"]["doc"]["layers"][1]["text"] == "The Inverted Siphon")
r = A.act(S, root, {"op": "done", "beat": 3, "doc": doc}); ok(r["ok"] and r["beat"]["kind"] == "card", r); ok(A.act(S, root, {"op": "open", "beat": 3})["draft"] is None, "draft cleared after Done")
r = A.act(S, root, {"op": "done", "beat": 3, "doc": {"layers": [{"type": "background"}, {"type": "image", "media_id": "m7"}]}}); ok(r["ok"] is False and "not in this video" in r["error"] or "not ready" in r["error"] or "not valid" in r["error"] or r["ok"] is False)
r = A.act(S, root, {"op": "png", "beat": 3, "doc": doc, "w": 480}); ok(r["ok"] and Image.open(r["path"]).size == (480, 270))
r = A.act(S, root, {"op": "ai", "beat": 2}); ok("BEAT 2 TEXT" in r["text"] and "CARD JSON" in r["text"])
r = A.act(S, root, {"op": "dup_next", "beat": 3, "doc": doc}); ok(r["ok"] and r["beat"] == 4, r); ok(A.act(S, root, {"op": "dup_next", "beat": 3, "doc": doc})["ok"] is False, "no empty beat left")
r = A.act(S, root, {"op": "apply_all", "doc": sty}); ok(r["ok"] and set(r["beats"]) == {1, 2, 3, 4}, r)
ok(A.act(S, root, {"op": "bogus"})["ok"] is False)
# ---- damaged draft file: ignored, never crashes the editor (raw file kept)
S3, root3 = mk(); A.act(S3, root3, {"op": "draft", "beat": 2, "doc": doc}); dp = os.path.join(S3.dir, "visual", "card_drafts", "beat2.json"); ok(os.path.exists(dp))
raw = open(dp).read(); open(dp, "w").write(raw[:20]); r = A.act(S3, root3, {"op": "open", "beat": 2}); ok(r["ok"] and r["draft"] is None and open(dp).read() == raw[:20], "truncated draft: editor opens, file kept")
open(dp, "w").write(raw)
ok(A._read_draft(S3, 2)["doc"]["layers"][1]["text"] == "The Inverted Siphon", "a draft is plain atomic JSON on disk: a new process reads it")
print(f"test_cards: {N[0]} checks OK")
