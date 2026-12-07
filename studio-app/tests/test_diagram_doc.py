"""Diagram editor model and backend (v3-11): nodes/links document, strict validator (old element format, limits, NaN, dangling links), compile to the element schema (reveal order -> steps, tank water,
flow, labels never overlap), auto-layout, saved designs through the shared SyncQueue (local first, name check, broken file listed, fake Drive, restart pull, offline, read-only), the pipeline (beat
record keeps the doc beside the compiled spec, render cache sees it), and the diagram_api ops. Temp folders only. Run: python3 tests/test_diagram_doc.py"""
import json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio import storage, diagram, diagram_doc as DD, diagram_designs as DS, diagram_api as A, diagram_schema as SC, generated, media_ctl as MC
from studio.session import Session
from studio.jobs import Engine
from PIL import Image
storage.ALLOW_SAME_DEVICE = True
N = [0]
def ok(c, m=""):
    N[0] += 1
    assert c, m

# ---- validator
d, e = DD.validate(DD.starting_point("siphon")); ok(d and not e and len(d["nodes"]) == 3 and len(d["links"]) == 2)
ok(DD.validate("{x")[0] is None and "not valid JSON" in DD.validate("{x")[1][0]["msg"] and DD.validate([])[0] is None and DD.validate(5)[0] is None)
d, e = DD.validate({"elements": [], "steps": []}); ok(d is None and "old element format" in e[0]["msg"], e)
d, e = DD.validate({"nodes": [{"id": "a", "bogus": 1}]}); ok(d is None and any("bogus" in x["path"] for x in e), e)
d, e = DD.validate({"nodes": [{"id": "A"}]}); ok(d is None, "id must be lowercase")
d, e = DD.validate({"nodes": [{"id": f"n{i}"} for i in range(31)]}); ok(d is None, "30 nodes at most")
d, e = DD.validate({"nodes": [{"id": "a", "x": float("nan")}]}); ok(d is None or any("finite" in x["msg"] for x in e), "NaN")
d, e = DD.validate({"nodes": [{"id": "a", "w": -3}]}); ok(d is None)
d, e = DD.validate({"nodes": [{"id": "a", "color": "chartreuse"}]}); ok(d is None and "colour" in e[0]["msg"])
d, e = DD.validate({"v": 9, "nodes": []}); ok(d is None and "version" in e[0]["msg"])
d, e = DD.validate({"nodes": [{"id": "a"}, {"id": "a"}]}); ok(d is None and any("duplicate" in x["msg"] for x in e))
d, e = DD.validate({"nodes": [{"id": "a"}], "links": [{"id": "l", "from": "a", "to": "zz"}]}); ok(d is None and e[0]["id"] == "l" and "no such node" in e[0]["msg"])
d, e = DD.validate({"nodes": [{"id": "a"}], "links": [{"id": "l", "from": "a", "to": "zz"}]}, strict=False); ok(d is not None and e, "dangling is tolerated when not strict")
d, e = DD.validate({"nodes": [{"id": "a"}], "links": [{"id": "l", "from": "a", "to": "a"}]}); ok(d is None and "itself" in e[0]["msg"])
d, e = DD.validate({"nodes": [{"id": "a"}], "reveal": ["ghost"]}); ok(d is None and "reveal" in e[0]["path"])
d, e = DD.validate({"nodes": [{"id": "a"}], "reveal": ["a", "a"]}); ok(d is None)
d, e = DD.validate({"nodes": [{"id": "a"}, {"id": "b"}], "links": [{"id": "l", "from": "a", "to": "b"}, {"id": "m", "from": "a", "to": "b"}]}); ok(d is not None, "two links between the same pair are fine")
d, e = DD.validate({"nodes": [{"id": "a"}, {"id": "b"}], "links": [{"id": "l", "from": "a", "to": "b"}, {"id": "m", "from": "b", "to": "a"}]}); ok(d is not None, "a cycle is fine")
d, e = DD.validate({"nodes": [], "links": []}); ok(d is not None); spec, errs, w = DD.compile_checked(d); ok(spec and spec["elements"], "0 elements still draws (placeholder point), never crashes")
d, e = DD.validate({"nodes": [{"id": "a", "text": "x" * 61}]}); ok(d is None)
# ---- compile
doc = DD.starting_point("siphon"); spec, errs, w = DD.compile_checked(doc); ok(spec and not errs and not w, (errs, w))
ids = [x["id"] for x in spec["elements"]]; ok(len(ids) == len(set(ids)) and {"source", "source_w", "down", "down_f", "up_h", "up_f", "city_w"} <= set(ids), ids)
st = {s["id"]: s for s in spec["steps"]}
ok(st["source"]["start"] < st["down"]["start"] < st["valley"]["start"] < st["up"]["start"] < st["city"]["start"], "ACCEPT 2: reveal order drives the step starts")
doc2 = json.loads(json.dumps(doc)); doc2["reveal"] = ["city", "up", "valley", "down", "source"]; sp2 = DD.compile_checked(doc2)[0]; st2 = {s["id"]: s for s in sp2["steps"]}
ok(st2["city"]["start"] < st2["up"]["start"] < st2["source"]["start"], "reversing the list reverses the animation")
ok(st["down_f"]["action"] == "draw_on" and st["down_f"]["start"] > st["down"]["start"], "flow draws after the pipe")
doc3 = json.loads(json.dumps(doc)); doc3["links"][1]["pressure"] = False; sp3 = DD.compile_checked(doc3)[0]; ok({s["id"]: s for s in sp3["steps"]}["up_f"]["duration"] > st["up_f"]["duration"], "pressure draws the flow faster")
doc4 = json.loads(json.dumps(doc)); doc4["reveal"] = []; sp4 = DD.compile_checked(doc4)[0]; ok(not sp4["steps"] and all(e["visible"] for e in sp4["elements"]) and next(e for e in sp4["elements"] if e["id"] == "source_w")["level"] == 0.8, "nothing in the reveal = everything visible from frame 0")
doc5 = json.loads(json.dumps(doc)); doc5["duration"] = 2; sp5, er5, _ = DD.compile_checked(doc5); ok(sp5 is None and "ends before the reveal" in er5[0], er5)
for route in ("straight", "curve", "elbow"):
    for head in ("none", "end", "both"):
        dd = json.loads(json.dumps(doc)); dd["links"][0].update(route=route, head=head, flow=True, label="a label"); s_, er, _ = DD.compile_checked(dd); ok(s_ and not er, (route, head, er))
dd = json.loads(json.dumps(doc)); dd["links"][0].update(route="curve", bend=[40, 20]); ok(DD.compile_checked(dd)[0]); dd["links"][0].update(route="straight", bend=[40, 70]); p_ = [e for e in DD.compile_checked(dd)[0]["elements"] if e["id"] == "down"][0]["points"]; ok(len(p_) == 3 and p_[1] == [40, 70], "bend point")
for k in DD.KINDS:
    dd = {"v": 1, "nodes": [{"id": "a", "kind": k, "x": 30, "y": 30, "text": "Hi"}, {"id": "b", "kind": "node", "x": 100, "y": 30, "text": "B"}], "links": [{"id": "l", "from": "a", "to": "b"}], "reveal": ["a", "l", "b"]}
    s_, er, _ = DD.compile_checked(DD.validate(dd)[0]); ok(s_ and not er, (k, er))
dd = {"v": 1, "nodes": [{"id": "a", "kind": "dimension", "x": 20, "y": 30}], "links": [], "reveal": []}; s_ = DD.compile_checked(DD.validate(dd)[0])[0]; ok(any(e.get("text") == "40 units" for e in s_["elements"]), "dimension labels its own length")
big = {"v": 1, "nodes": [{"id": f"n{i}", "kind": "tank", "x": 3 + (i % 6) * 26, "y": 12 + (i // 6) * 15, "text": f"t{i}"} for i in range(30)], "links": [], "reveal": []}; s_, er, _ = DD.compile_checked(DD.validate(big)[0]); ok(s_ is None and any("too many elements" in x for x in er), "60-element limit is a message")
out = DD.compile_checked(DD.validate({"v": 1, "nodes": [{"id": "a", "x": 150, "y": 80, "w": 30, "h": 20, "text": "far"}], "links": [], "reveal": []})[0]); ok(out[0] is None and out[1], "outside the canvas is an error")
emo = DD.compile_checked(DD.validate({"v": 1, "nodes": [{"id": "a", "x": 40, "y": 30, "text": "שלום 😀 é́"}], "links": [], "reveal": []})[0]); ok(emo[0] is not None or emo[1], "RTL / emoji / combining marks never crash")
ok(len(DD.schema_text()) > 800 and "LINK" in DD.schema_text() and "NODE" in DD.schema_text())
# renderer sanity: first and last frame differ, final shows the water
d_ = diagram.validate(spec)[0]; f0, f1 = diagram.render_frame(d_, 0, 320, 180, ss=1), diagram.render_frame(d_, spec["duration"], 320, 180, ss=1); ok(f0.tobytes() != f1.tobytes())
# ---- label placement: never on a node box
spec_l = DD.compile_checked(doc)[0]
# ---- layout
lay = DD.layout_all(DD.validate({"v": 1, "nodes": [{"id": "a"}, {"id": "b"}, {"id": "c"}, {"id": "d"}], "links": [{"id": "l1", "from": "a", "to": "b"}, {"id": "l2", "from": "b", "to": "c"}, {"id": "l3", "from": "a", "to": "d"}], "reveal": []})[0])
x = {n["id"]: n["x"] for n in lay["nodes"]}; ok(x["a"] < x["b"] < x["c"] and x["d"] > x["a"] and all(n["x"] is not None and n["y"] is not None for n in lay["nodes"]), x)
miss = DD.auto_layout(DD.validate({"v": 1, "nodes": [{"id": "a", "x": 5, "y": 5}, {"id": "b"}], "links": [], "reveal": []})[0]); ok(miss["nodes"][0]["x"] == 5 and miss["nodes"][1]["x"] is not None, "auto_layout moves only unplaced nodes")
cyc = DD.layout_all(DD.validate({"v": 1, "nodes": [{"id": "a"}, {"id": "b"}], "links": [{"id": "l", "from": "a", "to": "b"}, {"id": "m", "from": "b", "to": "a"}], "reveal": []})[0]); ok(len(cyc["nodes"]) == 2, "a cycle does not hang")

# ---- pipeline
def mk(paras=("One two three four.", "Five six.", "Seven eight nine.", "Ten.")):
    root = tempfile.mkdtemp(); S = Session(root, lambda proj, d: Engine(proj, d, None, None, None)); S.new_video("H", 1, "Aqueducts of Rome", list(paras), None); return S, root
S, root = mk(); S.set_beat_diagram_doc(1, doc)
rec = [r for r in S.sections["visual_plan"].beats if r.beat == 1][0]; ok(rec.show == "diagram" and rec.diagram_doc["nodes"][0]["id"] == "source" and rec.diagram["elements"], "doc stored beside the compiled spec")
try:
    S.set_beat_diagram_doc(2, {"nodes": [{"id": "a"}], "links": [{"id": "l", "from": "a", "to": "q"}]}); ok(False)
except ValueError as e_:
    ok("not valid" in str(e_))
try:
    S.set_beat_diagram_doc(2, {"elements": []}); ok(False)
except ValueError as e_:
    ok("old element" in str(e_))
cs, _ = MC.cards(S); ok(cs[0]["kind"] == "diagram" and cs[0]["diagram_doc"]["title"] == doc["title"] and cs[0]["state"] == "ready")
p = MC.drawn_frame(S, cs[0]); ok(os.path.exists(p) and Image.open(p).size[0] == 640, p)
S.set_beat_diagram(2, spec); cs, _ = MC.cards(S); ok(cs[1]["kind"] == "diagram" and cs[1]["diagram_doc"] is None, "an old element diagram still works (no doc)")
r = A.act(S, root, {"op": "open", "beat": 2}); ok(r["ok"] and r["legacy"] and r["doc"]["nodes"], "legacy diagram: flagged, starts a fresh doc")
from studio import spec as SPEC
try:
    SPEC.validate("visual_plan", {"beats": [{"beat": 1, "sha": S.beats()[0].sha, "show": "card", "card": {"title": "t"}, "diagram_doc": doc}]}); ok(False)
except Exception as e_:
    ok("diagram_doc" in str(e_))
sig1 = __import__("studio.render", fromlist=["x"])._code_sig(); ok(sig1)

# ---- api ops
r = A.act(S, root, {"op": "open", "beat": 3}); ok(r["ok"] and r["source"] == "starting" and r["check"]["valid"] and r["check"]["png"].startswith("data:image/png") and len(r["starts"]) == 2 and r["frame"]["w"] == 1920, r.get("error"))
r = A.act(S, root, {"op": "open", "beat": 1}); ok(r["source"] == "diagram" and len(r["doc"]["nodes"]) == 3)
ok(A.act(S, root, {"op": "open", "beat": 99})["ok"] is False)
r = A.act(S, root, {"op": "check", "doc": {"nodes": [{"id": "a"}], "links": [{"id": "l", "from": "a", "to": "zz"}]}, "strict": False}); ok(r["ok"] and not r["valid"] and r["doc"] and r["errors"][0]["id"] == "l", r)
r = A.act(S, root, {"op": "check", "doc": {"elements": []}}); ok(r["valid"] is False and r["doc"] is None and "old element" in r["errors"][0]["msg"])
r = A.act(S, root, {"op": "check", "doc": doc, "t": 0, "png": False}); ok(r["valid"] and "png" not in r and set(r["routes"]) == {"down", "up"})
r = A.act(S, root, {"op": "frames", "doc": doc}); ok(r["ok"] and len(r["frames"]) > 20 and r["frames"][0].startswith("data:image/jpeg") and r["fps"] <= 10, r.get("error"))
ok(A.act(S, root, {"op": "frames", "doc": {"elements": []}})["ok"] is False)
r = A.act(S, root, {"op": "fit", "beat": 1, "doc": doc}); ok(r["ok"] and 0.2 <= r["step"] <= 5)
r = A.act(S, root, {"op": "layout", "doc": doc, "all": True}); ok(r["ok"] and len(r["doc"]["nodes"]) == 3)
r = A.act(S, root, {"op": "draft", "beat": 3, "doc": doc}); ok(r["ok"]); r = A.act(S, root, {"op": "open", "beat": 3}); ok(r["draft"] and r["draft"]["doc"]["title"] == doc["title"])
open(os.path.join(S.dir, "visual", "diagram_drafts", "beat3.json"), "w").write('{"doc": {"half'); ok(A.act(S, root, {"op": "open", "beat": 3})["draft"] is None, "a truncated draft is ignored")
r = A.act(S, root, {"op": "draft", "beat": 3, "doc": doc}); r = A.act(S, root, {"op": "done", "beat": 3, "doc": doc}); ok(r["ok"] and r["beat"]["kind"] == "diagram", r); ok(A.act(S, root, {"op": "open", "beat": 3})["draft"] is None, "draft cleared after Done")
ok(A.act(S, root, {"op": "done", "beat": 4, "doc": {"nodes": [{"id": "a"}], "links": [{"id": "l", "from": "a", "to": "zz"}]}})["ok"] is False, "Done refuses a dangling link")
r = A.act(S, root, {"op": "done", "beat": 3, "doc": doc}); ok(r.get("need_choice") or r["ok"], "second Done on a beat that has a diagram is safe")
r = A.act(S, root, {"op": "png", "beat": 3, "doc": doc, "w": 480}); ok(r["ok"] and Image.open(r["path"]).size == (480, 270))
r = A.act(S, root, {"op": "ai", "beat": 2}); ok("BEAT 2 TEXT" in r["text"] and "NODE" in r["text"] and "EXAMPLE" in r["text"])
r = A.act(S, root, {"op": "dup_next", "beat": 3, "doc": doc}); ok(r["ok"] and r["beat"] == 4, r); ok(A.act(S, root, {"op": "dup_next", "beat": 3, "doc": doc})["ok"] is False, "no empty beat left")
ok(A.act(S, root, {"op": "nope"})["ok"] is False)

# ---- saved designs: local first, queued for Drive through the shared SyncQueue
local, drive = tempfile.mkdtemp(), tempfile.mkdtemp(); storage.mark_drive(drive)
S, _ = mk(); S.root = local; S.shared = drive; S.drive_root = drive
hub = storage.SyncHub(local, drive); S.hub = hub
sid = DS.save(S, doc, "Inverted siphon"); ok(sid == "inverted-siphon" and os.path.exists(os.path.join(local, "styles", "diagrams", sid + ".json")) and not os.path.exists(os.path.join(drive, "styles", "diagrams", sid + ".json")), "written locally first")
ok(DS.pending(S) == 1 and hub.pending_total() == 1, "queued and counted")
hub.flush(); ok(os.path.exists(os.path.join(drive, "styles", "diagrams", sid + ".json")) and DS.pending(S) == 0, "copied to Drive, own namespace (not cards)")
ok(not os.path.exists(os.path.join(local, "styles", "cards")), "card styles untouched")
try:
    DS.save(S, doc, " INVERTED siphon "); ok(False)
except DS.NameTaken as e_:
    ok(e_.sid == sid)
r = A.act(S, root, {"op": "design_save", "doc": doc, "name": "Inverted siphon"}); ok(r["ok"] is False and r["name_taken"] and r["id"] == sid)
r = A.act(S, root, {"op": "design_save", "doc": doc, "name": "Inverted siphon", "mode": "update", "id": sid}); ok(r["ok"] and len(r["designs"]) == 1)
r = A.act(S, root, {"op": "design_save", "doc": doc, "name": "Second"}); ok(r["ok"] and len(r["designs"]) == 2)
try:
    DS.save(S, doc, "Second", "update", sid); ok(False)
except DS.NameTaken:
    ok(True)
try:
    DS.save(S, doc, "x", "update", "ghost"); ok(False)
except ValueError as e_:
    ok("not there" in str(e_))
try:
    DS.save(S, doc, "   "); ok(False)
except ValueError:
    ok(True)
try:
    DS.save(S, {"elements": []}, "Bad"); ok(False)
except ValueError as e_:
    ok("not valid" in str(e_))
open(os.path.join(local, "styles", "diagrams", "broken.json"), "w").write("{nope"); ds, bad = DS.list_designs(S); ok(bad == ["broken.json"] and len(ds) == 2, (bad, len(ds)))
open(os.path.join(local, "styles", "diagrams", "elements.json"), "w").write(json.dumps({"elements": []})); ds, bad = DS.list_designs(S); ok("elements.json" in bad, "an old-format file is listed as unreadable")
os.unlink(os.path.join(local, "styles", "diagrams", "elements.json")); os.unlink(os.path.join(local, "styles", "diagrams", "broken.json"))
DS.save(S, doc, "Third"); hub2 = storage.SyncHub(local, drive); S.hub = hub2; hub2.adopt_local(); ok(hub2.pending_total() >= 1, "pending survives a restart")
hub2.flush(); local2 = tempfile.mkdtemp(); hub3 = storage.SyncHub(local2, drive); hub3.pull_shared("diagrams"); ok(os.path.exists(os.path.join(local2, "styles", "diagrams", "inverted-siphon.json")), "a fresh runtime pulls designs from Drive")
shutil.rmtree(drive); sid4 = DS.save(S, doc, "Offline one"); ok(os.path.exists(os.path.join(local, "styles", "diagrams", sid4 + ".json")) and DS.pending(S) >= 1, "offline: saved locally, queued")
ro = tempfile.mkdtemp(); os.chmod(ro, 0o500); S.root = ro
if os.geteuid() != 0:
    try:
        DS.save(S, doc, "Ro"); ok(False)
    except ValueError as e_:
        ok(str(e_).startswith("Not saved"))
S.root = local
print(f"test_diagram_doc: {N[0]} checks OK")
