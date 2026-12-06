"""Section schema files (studio/schemas/*.json): the one source of the Inspector's Form, JSON check, Docs and AI text. Ties them to the pydantic models (no drift), checks the
mini validator, the generated docs/AI text and that every (i) docs id has a page."""
import sys, os, re, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import schematools as st, spec, preambles
from studio.visual.plan import Rec

NAMES = st.names()
assert {"voice", "subtitle_style", "beat", "render"} <= set(NAMES), NAMES
# acceptance 5 (python half): all schemas have the same envelope keys, so one component can render any of them
for n in NAMES:
    s = st.load(n)
    assert {"$id", "title", "type", "properties", "x-owner", "x-scopes", "x-task", "x-doc", "x-intro"} <= set(s), (n, set(s))
    assert s["$id"] == n and s["additionalProperties"] is False
    assert not st.check(s, st.defaults(s)) or n == "beat", (n, st.check(s, st.defaults(s)))     # defaults are valid (beat needs beat/sha/show)
    for k, p in s["properties"].items():
        assert p.get("x-label") and p.get("description"), (n, k)                                   # every field is labelled and documented
        if n != "beat" and k != "box":
            assert "default" in p, (n, k)


# ---- drift: schema files vs the pydantic models that enforce the values on the server
def flat(model):
    sc = model.model_json_schema(); defs = sc.get("$defs", {})
    def fix(p):
        if "$ref" in p: p = {**defs[p["$ref"].split("/")[-1]], **{k: v for k, v in p.items() if k != "$ref"}}
        if "anyOf" in p:
            x = [x for x in p["anyOf"] if x.get("type") != "null"][0]
            if "$ref" in x: x = defs[x["$ref"].split("/")[-1]]
            p = {**x, **{k: v for k, v in p.items() if k != "anyOf"}}
        return p
    out = {}
    def walk(s, path):
        for k, p in s.get("properties", {}).items():
            p = fix(p); out[path + k] = p
            if p.get("properties"): walk(p, path + k + ".")
    walk(sc, ""); return out


for name, model in (("subtitle_style", spec.SubtitleStyle), ("render", spec.Render), ("beat", Rec)):
    py = flat(model)
    fields = {r[0]: r for r in st.rows(st.load(name))}
    assert set(py) == set(fields), (name, set(py) ^ set(fields))
    def leaf(s, path=""):
        for k, p in s["properties"].items():
            yield path + k, p
            if p.get("properties"): yield from leaf(p, path + k + ".")
    for path, p in leaf(st.load(name)):
        q = py[path]
        for key in ("minimum", "maximum", "minLength", "maxLength", "pattern", "minItems", "maxItems", "enum"):
            want = spec.HEX.pattern if key == "pattern" and p.get("x-widget") == "colour" else q.get(key)      # colours are checked by a pydantic validator (not in its JSON schema): the schema file states the same pattern
            assert p.get(key) == want, (name, path, key, p.get(key), want)
        if q.get("type") != "object":
            assert p.get("type") == q.get("type"), (name, path, "type", p.get("type"), q.get("type"))
        if "default" in q and q["default"] is not None and q.get("type") != "object":
            assert p.get("default") == q["default"], (name, path, "default", p.get("default"), q["default"])
# the schema defaults build a valid real model
for name in ("subtitle_style", "render"):
    spec.validate(name, st.merge_defaults(st.load(name), {}))
# voice: bounds equal store._RANGES (the server-side range table)
from studio import store
v = st.load("voice")["properties"]
for k, (lo, hi, is_int) in store._RANGES.items():
    if k in v:
        assert (v[k]["minimum"], v[k]["maximum"]) == (lo, hi) and (v[k]["type"] == "integer") == is_int, k
assert set(v) - {"pronunciations"} == {"steps", "cfg", "pause", "chunk_gap", "max_chunk_chars", "lock_seed", "sub_shift", "sub_end_shift"}

# ---- validator
s = st.load("subtitle_style")
ok = lambda d: not st.check(s, d)
assert ok({}) and ok({"size": 64, "box": {"enabled": True}})
e = st.check(s, {"size": 500}); assert e[0]["path"] == "size" and e[0]["fix"]["value"] == 140 and "at most 140" in e[0]["msg"], e
e = st.check(s, {"size": "big"}); assert "whole number" in e[0]["msg"] and e[0]["fix"]["value"] == 64, e
e = st.check(s, {"sise": 5}); assert e[0]["fix"]["value"] == "__remove__" and "unknown field" in e[0]["msg"], e
e = st.check(s, {"highlight_mode": "wavy"}); assert "one of" in e[0]["msg"] and e[0]["fix"]["value"] == "word", e
e = st.check(s, {"box": {"opacity": 2}}); assert e[0]["path"] == "box.opacity", e
e = st.check(s, {"text_color": "red"}); assert e and e[0]["path"] == "text_color", e
assert not st.check(s, {"text_color": "#aabbcc"})
assert st.check(s, {"size": True})                                                        # a boolean is not a number
assert not st.check(st.load("render"), {"loudness_lufs": None}) and st.check(st.load("render"), {"loudness_lufs": -2})
assert not st.check(st.load("render"), {"fps": 24}) and st.check(st.load("render"), {"fps": 60})
r = st.parse_text("render", "{bad"); assert not r["ok"] and r["errors"][0]["line"] == 1
r = st.parse_text("render", json.dumps({"section": "subtitle_style", "name": "x", "data": {}})); assert not r["ok"] and "subtitle_style" in r["errors"][0]["msg"]
assert st.parse_text("render", '{"crf": 18}')["ok"] and st.parse_text("render", '{"section":"render","name":"fast","data":{"crf": 22}}')["preset_name"] == "fast"
assert st.diff({"a": 1, "b": {"c": 2}}, {"a": 1, "b": {"c": 3}}) == [{"path": "b.c", "saved": 2, "now": 3}]

# ---- generated docs / AI text (acceptance 3): hidden preamble FIRST, then task, then schema docs; the answer parses back
P = preambles.texts(); txt = st.ai_text("render", ["preamble:strict_json", "task", "schema"], {"video": "Aqueducts"}, P)
i1, i2, i3 = txt.index(P["strict_json"]), txt.index("TASK"), txt.index("# Section: render")
assert i1 == 0 and i1 < i2 < i3, (i1, i2, i3)
assert 'Aqueducts' in txt and all(f"- {k} |" in txt for k in st.load("render")["properties"])
ans = json.loads(txt[txt.index("EXAMPLE (all defaults)") + len("EXAMPLE (all defaults)"):].strip())            # the example in the instructions is itself a valid answer
assert st.parse_text("render", json.dumps(ans))["ok"]
assert all(P[k] not in st.docs_text(n) and P[k] not in json.dumps(st.load(n)) for k in P for n in NAMES)  # R13: preambles live only in preambles.py / the Ask AI preamble view
try: st.ai_text("render", ["preamble:nope"], {}, P); raise SystemExit("unknown preamble accepted")
except ValueError: pass

# ---- every (i) Read docs id has a page; every page is well-formed
used = set()
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio")
for dp, _, fs in os.walk(root):
    for f in fs:
        if f.endswith((".js", ".py")):
            t = open(os.path.join(dp, f), encoding="utf-8").read()
            used |= set(re.findall(r'data-doc="([a-z0-9-]+)"', t)) | set(re.findall(r"infoBtn\([^)]*?'([a-z0-9-]+)'\)", t))
used.discard("id"); used |= {"step-" + k for k in ("script", "voice", "look", "scenes", "subtitles", "review", "render", "package")}
docs = st.load_docs(); missing = sorted(used - set(docs) - {st.load(n)["x-doc"] for n in NAMES}); assert not missing, missing
assert {st.load(n)["x-doc"] for n in NAMES} <= set(docs), "each section has a doc page"
for k, d in docs.items(): assert d["title"] and len(d["body"]) > 40 and ("section" not in d or not d["section"] or d["section"] in NAMES), k
print("test_schemas OK", len(NAMES), "sections", len(docs), "docs")
