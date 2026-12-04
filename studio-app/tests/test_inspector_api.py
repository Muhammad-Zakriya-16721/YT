"""Inspector server side: read/apply per section (voice, subtitle style, render, beat), history (max 20), presets (save/rename/duplicate/delete/import), channel defaults + the
'overrides default' flag, AI instruction text (hidden preamble first, not in the preview), and refusal of invalid values even when a client sends them."""
import sys, os, json, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import inspector_api as IA, shell_api as H, schematools as st, preambles, store
from studio.session import Session
from studio.jobs import Engine

root = tempfile.mkdtemp(); S = Session(root, lambda proj, d: Engine(proj, d, None, None, None))
r = H.act(S, root, {"op": "insp_get", "section": "voice"}); assert r["ok"] is False and "Open or create a video" in r["error"], r      # needs a video
S.new_video("H", 1, "Aqueducts", ["Roman aqueducts moved water.", "They ran underground."], None)
act = lambda **a: H.act(S, root, a)

# ---- voice: read, apply, stale clips, pronunciations, history
g = act(op="insp_get", section="voice"); assert g["ok"] and g["value"]["steps"] == 10 and g["value"]["cfg"] == 2.0 and g["value"]["pronunciations"] == {} and g["history"] == [], g
assert g["can_default"] and g["channel_default"] is None and not g["overrides_default"]
v = dict(g["value"], steps=20, cfg=1.6, pause=1.2, pronunciations={"Appius": "AP-ee-us"})
a = act(op="insp_apply", section="voice", scope="video", value=v, label="Solemn"); assert a["ok"], a
assert S.project["settings"]["steps"] == 20 and S.project["settings"]["cfg"] == 1.6 and S.project["settings"]["pause"] == 1.2 and S.project["pronunciations"] == {"Appius": "AP-ee-us"}
assert a["value"]["cfg"] == 1.6 and len(a["history"]) == 1 and a["history"][0]["label"] == "Solemn"
assert json.load(open(os.path.join(S.dir, "project.json")))["settings"]["steps"] == 20                       # saved to disk
bad = act(op="insp_apply", section="voice", scope="video", value=dict(v, steps=99)); assert bad["ok"] is False and "at most 50" in bad["error"] and S.project["settings"]["steps"] == 20   # a client cannot bypass the schema
bad = act(op="insp_apply", section="voice", scope="video", value=dict(v, volume=3)); assert bad["ok"] is False and "unknown field" in bad["error"]
# changing cfg makes finished audio stale (the engine's own rule); steps alone does not
S.engine.p["paragraphs"][0].update(audio_file="x.wav", fingerprint=S.engine.fingerprint(0), duration=1.0)
act(op="insp_apply", section="voice", scope="video", value=dict(v, steps=12))
assert S.engine.p["paragraphs"][0]["audio_file"] == "x.wav", "steps must not make clips stale"
act(op="insp_apply", section="voice", scope="video", value=dict(v, steps=12, cfg=2.4))
assert S.engine.p["paragraphs"][0]["audio_file"] is None, "cfg change must queue the clip again"
for i in range(25): act(op="insp_apply", section="voice", scope="video", value=dict(v, pause=0.1 + i * 0.1), label=f"v{i}")
h = act(op="insp_get", section="voice")["history"]; assert len(h) == 20 and h[-1]["label"] == "v24", len(h)           # last 20 versions only

# ---- channel default (scope Default): stored, used by videos without their own value, flag 'overrides default'
d = act(op="insp_apply", section="voice", scope="default", value=dict(g["value"], steps=14, pronunciations={"x": "y"})); assert d["ok"] and d["scope"] == "default" and d["channel_default"]["steps"] == 14
assert store.load_default(S.shared, "voice") == {k: g["value"][k] for k in g["value"] if k != "pronunciations"} | {"steps": 14}, "default leaves pronunciations out (they belong to one video)"
assert act(op="insp_get", section="voice")["overrides_default"] is True                                        # this video has steps 12 / pause 2.5 != default
S.new_video("H", 2, "Pantheon", ["One."], None); assert S.project["settings"]["steps"] == 14, "new video starts from the channel default"
S.open_video("H", 1, "Aqueducts")
sub = act(op="insp_get", section="subtitle_style")["value"]
assert act(op="insp_apply", section="subtitle_style", scope="default", value=dict(sub, size=80))["ok"]
assert S.get("subtitle_style").size == 80, "a video without its own subtitle style uses the channel default"
a = act(op="insp_apply", section="subtitle_style", scope="video", value=dict(sub, size=50, box={"enabled": True, "color": "#101010", "opacity": 0.5, "padding": 12}))
assert a["ok"] and S.get("subtitle_style").size == 50 and S.get("subtitle_style").box.enabled and a["overrides_default"]
assert not act(op="insp_apply", section="subtitle_style", scope="video", value=dict(sub, text_color="red"))["ok"]
bv = act(op="insp_get", section="beat", ctx={"beat": 1})["value"]; r = act(op="insp_apply", section="beat", ctx={"beat": 1}, scope="default", value=bv); assert not r["ok"] and "no 'default' scope" in r["error"], "beat has no default scope (even with a valid value)"
assert act(op="insp_default_clear", section="voice")["ok"] and store.load_default(S.shared, "voice") is None

# ---- render
rd = act(op="insp_get", section="render")["value"]; assert rd["loudness_lufs"] == -14.0 and rd["crf"] == 20
assert act(op="insp_apply", section="render", scope="video", value=dict(rd, crf=18, loudness_lufs=None))["ok"] and S.get("render").crf == 18 and S.get("render").loudness_lufs is None

# ---- presets: save / list / used-in count / rename / duplicate / delete (returns the removed one) / import / export-parse
p = act(op="insp_preset", section="subtitle_style", action="save", name="Warm serif", value=dict(sub, size=70)); assert [x["name"] for x in p["presets"]] == ["Warm serif"] and p["presets"][0]["used"] == 0
a = act(op="insp_apply", section="subtitle_style", scope="video", value=dict(sub, size=70), preset="Warm serif"); assert a["applied_preset"] == "Warm serif" and a["presets"][0]["used"] == 1
p = act(op="insp_preset", section="subtitle_style", action="duplicate", name="Warm serif", new_name="Warm copy"); assert sorted(x["name"] for x in p["presets"]) == ["Warm copy", "Warm serif"]
p = act(op="insp_preset", section="subtitle_style", action="rename", name="Warm copy", new_name="Cool"); assert sorted(x["name"] for x in p["presets"]) == ["Cool", "Warm serif"]
assert not act(op="insp_preset", section="subtitle_style", action="rename", name="Cool", new_name="Warm serif")["ok"], "rename onto an existing name is refused"
dl = act(op="insp_preset", section="subtitle_style", action="delete", name="Cool"); assert dl["removed"]["name"] == "Cool" and [x["name"] for x in dl["presets"]] == ["Warm serif"]
assert act(op="insp_preset", section="subtitle_style", action="save", name="Cool", value=dl["removed"]["value"])["ok"], "undo of a delete = save again"
im = act(op="insp_preset", section="render", action="import", text=json.dumps({"section": "render", "name": "Fast", "data": {"crf": 24}})); assert im["ok"] and im["presets"][0]["name"] == "Fast"
assert not act(op="insp_preset", section="render", action="import", text=json.dumps({"crf": 99}))["ok"]
bp = act(op="insp_preset", section="beat", action="save", name="x", value=bv); assert not bp["ok"] and "no presets" in bp["error"], "beat has no presets (even with a valid value)"
assert not act(op="insp_preset", section="render", action="save", name="", value=rd)["ok"]

# ---- beat: stale sha refused, a valid edit changes the record
b = act(op="insp_get", section="beat", ctx={"beat": 1}); assert b["ok"] and b["value"]["show"] == "picture" and b["extra"]["beat"] == 1 and len(b["extra"]["beats"]) == 2, b
rec = dict(b["value"], show="card", card={"title": "Aqueducts", "text": ""}); rec.pop("queries", None)
a = act(op="insp_apply", section="beat", ctx={"beat": 1}, scope="video", value=rec); assert a["ok"], a
r0 = [r for r in S.sections["visual_plan"].beats if r.beat == 1][0]; assert r0.show == "card" and r0.card.title == "Aqueducts"
assert not act(op="insp_apply", section="beat", ctx={"beat": 1}, scope="video", value=dict(rec, sha="00000000"))["ok"], "a changed script text makes the record stale"
assert not act(op="insp_apply", section="beat", ctx={"beat": 2}, scope="video", value=rec)["ok"], "record of beat 1 cannot be written to beat 2"
assert act(op="insp_get", section="beat", ctx={"beat": 1})["history"][-1]["value"]["show"] == "card" and act(op="insp_get", section="beat", ctx={"beat": 2})["history"] == [], "history is per beat"
assert not act(op="insp_get", section="beat", ctx={"beat": 99})["ok"]

# ---- Ask AI: hidden preamble first; the preview hides it; answer round-trips
x = act(op="insp_ai", section="render", ctx={}, parts=["schema", "task", "preamble:strict_json", "preamble:image_ai"]); P = preambles.texts()
assert x["ok"] and x["text"].startswith(P["strict_json"]) and P["image_ai"] in x["text"] and "# Section: render" in x["text"] and "Aqueducts" in x["text"]
assert P["strict_json"] not in x["preview"] and x["preview"].startswith("// [hidden preamble: 2 variants") and "# Section: render" in x["preview"] and x["tokens"] > 100
assert "preamble" not in act(op="insp_ai", section="render", ctx={}, parts=["schema"])["preview"].lower().split("fields")[0], "no placeholder when none is chosen"
ex = json.loads(x["text"][x["text"].index("EXAMPLE (all defaults)") + 22:]); assert act(op="insp_ai_answer", section="render", text=json.dumps(ex))["parsed"]["ok"]
assert not act(op="insp_ai_answer", section="render", text='{"crf": "x"}')["parsed"]["ok"]
assert not act(op="insp_ai", section="render", ctx={}, parts=["preamble:zzz"])["ok"]
# an override file changes a preamble; an unreadable one falls back
open(os.path.join(S.shared, "preambles.json"), "w").write(json.dumps({"review": "Be brief."})); assert preambles.texts(S.shared)["review"] == "Be brief."
open(os.path.join(S.shared, "preambles.json"), "w").write("{oops"); assert preambles.texts(S.shared)["review"] == preambles.DEFAULTS["review"]["text"]
print("test_inspector_api OK")
