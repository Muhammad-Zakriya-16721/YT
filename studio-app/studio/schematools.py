"""Section schemas (studio/schemas/<section>.json): the ONE source for the Inspector's Form, JSON check, Docs and AI instructions.
Format = a small JSON Schema subset (type, enum, minimum/maximum, minLength/maxLength, pattern, minItems/maxItems, items, properties, required, additionalProperties) plus
`x-` keys for people: x-label, x-help, x-group, x-example, x-unit, x-widget, x-when, x-readonly, x-owner, x-presets, x-scopes, x-task, x-doc, x-intro.
The same subset is checked in the browser by static/inspector.js (live, offline) and here (apply, AI answers, tests). Adding a section = adding a schema file.
spec.py's pydantic models stay the enforcement for server-side semantics; tests/test_schemas.py ties the schema files to them so they cannot drift."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "schemas")
MAX_TEXT = 2_000_000


# v3-14 (Styles page): the four saved-style sections reuse the schema of the thing they hold (one source of truth, no drifting copies). Only the identity, scopes and wording change.
ALIASES = {"style_subtitle": ("subtitle_style", "Subtitle style", "A saved caption style: font, size, colours, highlight, position and pacing. Videos keep their own copy of the style they use."),
           "style_look": ("look", "Look style", "A saved look: medium, palette and the hidden prompt text copied with every prompt. Videos keep their own copy of the look they use."),
           "style_card": ("card", "Card style", "A saved card style: background, layers and animation. A style never keeps a picture. Videos keep their own copy of the cards they made."),
           "style_diagram": ("diagram", "Diagram design", "A saved diagram design: nodes, links and the reveal order. Videos keep their own copy of the diagrams they made.")}


def names():
    return sorted([f[:-5] for f in os.listdir(DIR) if f.endswith(".json")] + list(ALIASES))


_cache = {}


def load(name):
    if not re.fullmatch(r"[a-z_]+", name or ""):
        raise ValueError(f"unknown section '{name}'")
    if name not in _cache:
        if name in ALIASES:
            import copy
            base, title, intro = ALIASES[name]
            sc = copy.deepcopy(load(base))
            sc.update({"$id": name, "title": title, "x-owner": "Styles", "x-presets": False, "x-scopes": ["video"], "x-doc": "styles-page", "x-intro": intro,
                       "x-task": sc.get("x-task", "").replace('for the video "{video}"', "for the style library").replace("of this video", "of the style")})
            _cache[name] = sc
            return sc
        p = os.path.join(DIR, name + ".json")
        if not os.path.exists(p):
            raise ValueError(f"unknown section '{name}'. Known: {', '.join(names())}")
        with open(p, encoding="utf-8") as f:
            _cache[name] = json.load(f)
    return _cache[name]


def all_schemas():
    return {n: load(n) for n in names()}


def defaults(schema):
    """The default value of an object schema: every property that has a default (recursively); required ones without default are left out."""
    out = {}
    for k, p in schema.get("properties", {}).items():
        if "default" in p:
            out[k] = json.loads(json.dumps(p["default"]))
        elif p.get("type") == "object" and "properties" in p:
            out[k] = defaults(p)
    return out


def _tname(v):
    return "null" if v is None else "true or false" if isinstance(v, bool) else "a whole number" if isinstance(v, int) else "a number" if isinstance(v, float) else "text" if isinstance(v, str) else "a list" if isinstance(v, list) else "an object"


def _type_ok(t, v):
    if t == "null":
        return v is None
    if t == "boolean":
        return isinstance(v, bool)
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool) or isinstance(v, float) and v.is_integer()
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if t == "string":
        return isinstance(v, str)
    if t == "array":
        return isinstance(v, list)
    if t == "object":
        return isinstance(v, dict)
    return True


def _fmt(x):
    return str(int(x)) if isinstance(x, float) and x.is_integer() else str(x)


def check(schema, value, path=""):
    """-> list of {path, msg, fix?}. fix = {"value": ...} a suggestion the JSON tab offers as 'Fix to <value>'."""
    errs = []

    def add(p, msg, fix=None):
        e = {"path": p, "msg": msg}
        if fix is not None:
            e["fix"] = {"value": fix}
        errs.append(e)

    def walk(sc, v, p):
        label = p or "value"
        if v is None and sc.get("x-nullable"):
            return
        t = sc.get("type")
        if t and not _type_ok(t, v):
            add(p, f"{label} must be {({'integer': 'a whole number', 'number': 'a number', 'string': 'text', 'boolean': 'true or false', 'array': 'a list', 'object': 'an object'}).get(t, t)}, got {_tname(v)}" + (f' "{v}"' if isinstance(v, str) else ""),
                sc.get("default") if "default" in sc else None)
            return
        if "enum" in sc and v not in sc["enum"]:
            add(p, f"{label} must be one of {', '.join(json.dumps(x) for x in sc['enum'])}, got {json.dumps(v)}", sc.get("default", sc["enum"][0]))
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            lo, hi = sc.get("minimum"), sc.get("maximum")
            if lo is not None and v < lo:
                add(p, f"{label} must be at least {_fmt(lo)}, got {_fmt(v)}", lo)
            elif hi is not None and v > hi:
                add(p, f"{label} must be at most {_fmt(hi)}, got {_fmt(v)}", hi)
        if isinstance(v, str):
            if "minLength" in sc and len(v) < sc["minLength"]:
                add(p, f"{label} needs at least {sc['minLength']} characters")
            if "maxLength" in sc and len(v) > sc["maxLength"]:
                add(p, f"{label} is longer than {sc['maxLength']} characters", v[:sc["maxLength"]])
            if "pattern" in sc and not re.search(sc["pattern"], v):
                add(p, f"{label} does not match the allowed pattern {sc['pattern']}")
        if isinstance(v, list):
            if "minItems" in sc and len(v) < sc["minItems"]:
                add(p, f"{label} needs at least {sc['minItems']} items")
            if "maxItems" in sc and len(v) > sc["maxItems"]:
                add(p, f"{label} has more than {sc['maxItems']} items", v[:sc["maxItems"]])
            for i, x in enumerate(v):
                if "items" in sc:
                    walk(sc["items"], x, f"{p}[{i}]")
        if isinstance(v, dict):
            props, ap = sc.get("properties", {}), sc.get("additionalProperties", True)
            for k in sc.get("required", []):
                if k not in v:
                    add(f"{p}.{k}" if p else k, f"{k} is required")
            for k, x in v.items():
                kp = f"{p}.{k}" if p else k
                if k in props:
                    walk(props[k], x, kp)
                elif isinstance(ap, dict):
                    walk(ap, x, kp)
                elif ap is False:
                    add(kp, f"unknown field '{k}'. It is not part of this section", "__remove__")
    walk(schema, value, path)
    return errs


def parse_text(name, text, allow_envelope=True):
    """Parse JSON text of one section: bare data, or {"section", "name", "data"}. -> {ok, data, preset_name, errors}. Never raises."""
    if len(text or "") > MAX_TEXT:
        return {"ok": False, "errors": [{"path": "", "msg": f"text is longer than {MAX_TEXT:,} characters"}]}
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as e:
        return {"ok": False, "errors": [{"path": "", "msg": f"not valid JSON: {e.msg}", "line": e.lineno, "col": e.colno}]}
    pname = ""
    if allow_envelope and isinstance(obj, dict) and "data" in obj and set(obj) <= {"section", "name", "data"}:
        if obj.get("section") not in (None, name):
            return {"ok": False, "errors": [{"path": "section", "msg": f"this is the {name} section; the answer is for '{obj.get('section')}'"}]}
        pname, obj = obj.get("name", "") or "", obj["data"]
    errs = check(load(name), obj)
    return {"ok": not errs, "data": obj if not errs else None, "preset_name": pname, "errors": errs}


def merge_defaults(schema, value):
    """value with every missing default filled in (what a saved section looks like)."""
    out = defaults(schema)
    for k, v in (value or {}).items():
        out[k] = merge_defaults(schema["properties"][k], v) if isinstance(v, dict) and schema.get("properties", {}).get(k, {}).get("properties") else v
    return out


def diff(a, b, path=""):
    """-> [{path, saved, now}] leaf differences between two JSON values (a = saved, b = now)."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            out += diff(a.get(k), b.get(k), f"{path}.{k}" if path else k)
    elif a != b:
        out.append({"path": path, "saved": a, "now": b})
    return out


# ------------------------------------------------------------------ docs + AI text (generated from the schema)
def rows(schema, path=""):
    """[(path, type, range, default, label, effect, example, group)] for every field, nested ones included."""
    out = []
    for k, p in schema.get("properties", {}).items():
        full = f"{path}{k}"
        t = p.get("type", "")
        if "enum" in p:
            t = "one of " + " | ".join(json.dumps(x) for x in p["enum"])
        elif t == "array":
            t = "list of " + (p.get("items", {}).get("type") or "values")
        elif t == "object" and not p.get("properties"):
            t = "map text to text" if p.get("additionalProperties") else "object"
        lim = [f"{n} {_fmt(p[a])}" for a, n in (("minimum", "min"), ("maximum", "max"), ("minLength", "min length"), ("maxLength", "max length"), ("minItems", "min items"), ("maxItems", "max items")) if a in p]
        d = p.get("default", "(required)" if k in schema.get("required", []) else None)
        out.append((full, t, ", ".join(lim), d, p.get("x-label", k), p.get("description", ""), p.get("x-example", ""), p.get("x-group", "")))
        if p.get("type") == "object" and p.get("properties"):
            out += rows(p, full + ".")
    return out


def docs_text(name):
    s = load(name)
    lines = [f"# Section: {name} ({s.get('title', name)})", s.get("x-intro", ""), "", "FIELDS (path | type | limits | default | meaning | example)"]
    for path, t, lim, d, label, desc, ex, g in rows(s):
        lines.append(f"- {path} | {t} | {lim or '-'} | default {json.dumps(d) if d != '(required)' else '(required)'} | {desc}" + (f" | example: {ex}" if ex else ""))
    return "\n".join(lines)


def example(name):
    s = load(name)
    return defaults(s)


def ai_text(name, parts, ctx=None, preambles=None, task_template=None):
    """The text 'Copy AI instructions' puts on the clipboard. parts = subset of {'preamble:<id>' ..., 'task', 'schema'}; hidden preambles come FIRST and are not shown in the UI."""
    s, ctx = load(name), ctx or {}
    out = []
    for p in parts:
        if p.startswith("preamble:"):
            pid = p.split(":", 1)[1]
            if preambles is None or pid not in preambles:
                raise ValueError(f"unknown preamble '{pid}'")
            out.append(preambles[pid].strip())
    out = out[:]
    if "task" in parts:
        t = task_template or s.get("x-task", "Write the settings. Return only JSON.")
        out.append("TASK\n" + t.replace("{video}", str(ctx.get("video", "this video"))).replace("{beat}", str(ctx.get("beat", "?"))))
    if "schema" in parts:
        out.append("\n".join([docs_text(name), "", "REPLY FORMAT", f'{{"section": "{name}", "name": "<short preset name>", "data": {{ ... }}}}',
                              "Use only the fields listed. Unknown fields are rejected. Leave out fields you are unsure about; they keep their default.",
                              "", "EXAMPLE (all defaults)", json.dumps({"section": name, "name": "example", "data": example(name)}, indent=2, ensure_ascii=False)]))
    return "\n\n".join(out)


def tokens(text):
    """Rough estimate: 1 token per 4 characters (not exact; labelled as an estimate in the UI)."""
    return max(1, round(len(text) / 4))


def blank_template(name):
    return json.dumps({"section": name, "name": "", "data": example(name)}, indent=2, ensure_ascii=False)


# ------------------------------------------------------------------ plain-text docs (studio/docs/<id>.md, optional header lines "title:" and "section:")
DOCS_DIR = os.path.join(HERE, "docs")


def load_docs():
    out = {}
    for f in sorted(os.listdir(DOCS_DIR)) if os.path.isdir(DOCS_DIR) else []:
        if not f.endswith(".md"):
            continue
        with open(os.path.join(DOCS_DIR, f), encoding="utf-8") as fh:
            lines = fh.read().split("\n")
        meta, i = {}, 0
        while i < len(lines) and re.match(r"^(title|section):\s", lines[i]):
            k, v = lines[i].split(":", 1)
            meta[k] = v.strip()
            i += 1
        out[f[:-3]] = {"title": meta.get("title", f[:-3]), "section": meta.get("section", ""), "body": "\n".join(lines[i:]).strip()}
    return out
