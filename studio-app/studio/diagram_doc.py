"""Diagram editor document (v3-11): nodes + links + reveal order. The editor, the saved designs and the JSON tab all use THIS document; compile() turns it into the existing element schema
(diagram_schema.Diagram) so the renderer, render cache, states() and every caller stay untouched. Pure data: nothing is evaluated. Units: 160 x 90 canvas, y grows down.
Format 1:
  {"v":1,"name":"","title":"","duration":0,"background":"paper","label":"...","step":1.0,
   "nodes":[{"id","kind","x","y","w","h","text","size","color","fill","level"}],
   "links":[{"id","from","to","kind","label","thickness","route","flow","head","pressure","bend"}],
   "reveal":[ids], "imported":{"elements","steps"} (only for a diagram in the OLD element format: kept as it is)}   (an id missing from 'reveal' is shown from the first frame; duration 0 = fit to the reveal)"""
import json
import math
import os
import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from . import diagram, diagram_schema as S

VERSION = 1
MAX_NODES, MAX_LINKS = 30, 30
KINDS = ("node", "tank", "valve", "label", "arch", "ground", "dimension")
LINK_KINDS = ("pipe", "arrow")
DEFAULT_LABEL = "Schematic, not to scale - not a historical record"
SIZE = {"node": (24, 10), "tank": (20, 14), "valve": (8, 8), "label": (20, 5), "arch": (30, 15), "ground": (60, 10), "dimension": (40, 0)}


class _B(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _col(v):
    if v is not None and v not in S.PALETTE and not re.fullmatch(r"#[0-9a-fA-F]{6}", v):
        raise ValueError(f"colour '{v}' is neither a palette name {sorted(S.PALETTE)} nor '#rrggbb'")
    return v


def _id(v):
    if not S.ID_RE.match(v):
        raise ValueError(f"id '{v}' must match ^[a-z][a-z0-9_]{{0,31}}$ (lowercase, digits, underscore)")
    return v


class Node(_B):
    id: str
    kind: Literal["node", "tank", "valve", "label", "arch", "ground", "dimension"] = "node"
    x: Optional[float] = Field(None, description="Left edge; null = place automatically.")
    y: Optional[float] = None
    w: float = Field(0, ge=0, le=160)
    h: float = Field(0, ge=0, le=90)
    text: str = Field("", max_length=60)
    size: float = Field(3.5, ge=2.5, le=12)
    color: str = "ink"
    fill: Optional[str] = None
    level: float = Field(0.7, ge=0, le=1, description="tank only: water level 0..1 (the reveal fills it).")

    _i = field_validator("id")(lambda cls, v: _id(v))
    _c = field_validator("color", "fill")(lambda cls, v: _col(v))


class Link(_B):
    id: str
    from_: str = Field(..., alias="from")
    to: str
    kind: Literal["pipe", "arrow"] = "pipe"
    label: str = Field("", max_length=60)
    thickness: float = Field(3, ge=1, le=10)
    route: Literal["straight", "curve", "elbow"] = "straight"
    flow: bool = False
    head: Literal["none", "end", "both"] = "end"
    pressure: bool = False
    bend: Optional[list[float]] = Field(None, min_length=2, max_length=2)
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    _i = field_validator("id")(lambda cls, v: _id(v))


class Doc(_B):
    v: int = VERSION
    name: str = Field("", max_length=60)
    title: str = Field("", max_length=60)
    duration: float = Field(0, ge=0, le=S.MAX_SECONDS)
    background: str = "paper"
    label: str = Field(DEFAULT_LABEL, min_length=1, max_length=60)
    step: float = Field(1.0, ge=0.2, le=5)
    nodes: list[Node] = Field(default_factory=list, max_length=MAX_NODES)
    links: list[Link] = Field(default_factory=list, max_length=MAX_LINKS)
    reveal: list[str] = Field(default_factory=list, max_length=S.MAX_STEPS)
    imported: Optional[dict] = Field(None, description="Elements and steps of a diagram in the OLD element format, kept as they are (not editable here); the nodes and links are drawn on top.")

    _b = field_validator("background")(lambda cls, v: _col(v))


def _err(path, msg):
    return {"path": path, "msg": msg}


def looks_old(raw):
    """The OLD element schema (diagram_schema.Diagram): has 'elements' and no nodes/links."""
    return isinstance(raw, dict) and "elements" in raw and "nodes" not in raw


def validate(raw, strict=True):
    """-> (doc dict | None, errors [{path,msg}]). Never raises. strict=False tolerates dangling links (the editor shows them as error chips) but still needs a parseable document."""
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError as e:
            return None, [_err("", f"not valid JSON ({getattr(e, 'msg', e)} at line {getattr(e, 'lineno', '?')})")]
    if not isinstance(raw, dict):
        return None, [_err("", "the diagram must be one JSON object")]
    if looks_old(raw):
        raw, errs = from_elements(raw)
        if raw is None:
            return None, errs
    try:
        d = Doc.model_validate(raw)
    except ValidationError as e:
        return None, [_err(".".join(str(p) for p in er["loc"]), er["msg"]) for er in e.errors()][:12]
    if d.v != VERSION:
        return None, [_err("v", f"unknown diagram version {d.v} (this editor writes {VERSION})")]
    doc = d.model_dump(by_alias=True)
    if doc["imported"] is not None:
        doc["imported"], ierrs = _clean_imported(doc["imported"])
        if doc["imported"] is None:
            return None, ierrs
    errs = problems(doc)
    return (None if strict and errs else doc), errs


def problems(doc):
    """Content errors of a parsed document: duplicate ids, dangling / self links, unknown reveal ids, non-finite numbers. Each: {path, msg, id}."""
    errs, ids = [], {}
    for i, n in enumerate(doc["nodes"]):
        for k in ("x", "y", "w", "h", "size", "level"):
            v = n.get(k)
            if v is not None and not math.isfinite(v):
                errs.append({**_err(f"nodes.{i}.{k}", "must be a finite number"), "id": n["id"]})
        if n["id"] in ids:
            errs.append({**_err(f"nodes.{i}.id", f"duplicate id '{n['id']}'"), "id": n["id"]})
        ids[n["id"]] = "node"
    for e in (doc.get("imported") or {}).get("elements", []):
        if e["id"] in ids:
            errs.append({**_err("imported", f"imported element '{e['id']}' has the same id as a node or link"), "id": e["id"]})
    nid = set(ids)
    for i, l in enumerate(doc["links"]):
        if l["id"] in ids:
            errs.append({**_err(f"links.{i}.id", f"duplicate id '{l['id']}'"), "id": l["id"]})
        ids[l["id"]] = "link"
        for side in ("from", "to"):
            if l[side] not in nid:
                errs.append({**_err(f"links.{i}.{side}", f"link '{l['id']}' {side} '{l[side]}': no such node"), "id": l["id"]})
        if l["from"] == l["to"] and l["from"] in nid:
            errs.append({**_err(f"links.{i}", f"link '{l['id']}' joins node '{l['from']}' to itself"), "id": l["id"]})
        if l.get("bend") and not all(math.isfinite(c) for c in l["bend"]):
            errs.append({**_err(f"links.{i}.bend", "must be finite numbers"), "id": l["id"]})
    for j, r in enumerate(doc["reveal"]):
        if r not in ids:
            errs.append({**_err(f"reveal.{j}", f"reveal names '{r}', which is not a node or link"), "id": r})
    if len(set(doc["reveal"])) != len(doc["reveal"]):
        errs.append(_err("reveal", "an id appears twice in the reveal order"))
    return errs


def _clean_imported(imp):
    els, steps = (imp or {}).get("elements") or [], (imp or {}).get("steps") or []
    if not els:
        return None, [_err("imported.elements", "needs at least one element")]
    d, errs = S.parse({"title": "", "duration": S.MAX_SECONDS, "elements": els, "steps": steps})
    if d is None:
        return None, [_err("imported", m) for m in errs][:12]
    return {"elements": [e.model_dump(by_alias=True, exclude_none=True) for e in d.elements], "steps": [t.model_dump(exclude_none=True) for t in d.steps]}, []


def from_elements(raw):
    """OLD element format (diagram_schema.Diagram) -> (doc, []) or (None, errors). The elements and steps are kept as they are in `imported` (ids and timings unchanged, so a diagram that rendered before
    renders the same); title, duration, background and caption move to the top level. Nodes and links can then be added on top."""
    d, errs = S.parse(raw)
    if d is None:
        return None, [_err("", m) for m in errs][:12]
    return {"v": VERSION, "name": "", "title": d.title, "duration": d.duration, "background": d.background, "label": d.label, "step": 1.0, "nodes": [], "links": [], "reveal": [],
            "imported": {"elements": [e.model_dump(by_alias=True, exclude_none=True) for e in d.elements], "steps": [t.model_dump(exclude_none=True) for t in d.steps]}}, []


def counts(doc):
    return len(doc["nodes"]), len(doc["links"])


# ------------------------------------------------------------------ placement
def box(n):
    w, h = SIZE[n["kind"]]
    w = n["w"] or w
    h = n["h"] or h
    x = 0 if n["x"] is None else n["x"]
    y = 0 if n["y"] is None else n["y"]
    return x, y, w, h


def anchor(n, tx, ty):
    """Where the line from the node's centre towards (tx, ty) leaves its box."""
    x, y, w, h = box(n)
    cx, cy = x + w / 2, y + h / 2
    dx, dy = tx - cx, ty - cy
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return [cx, cy]
    s = min((w / 2) / abs(dx) if dx else 1e9, (h / 2) / abs(dy) if dy else 1e9)
    return [cx + dx * s, cy + dy * s]


def auto_layout(doc):
    """COMBO: place every node in columns by link distance from the sources (left to right), rows spread evenly. Moves only nodes whose x or y is null unless all=True is passed by the caller
    (the editor's 'Auto-layout' button lays out everything). Returns a new doc."""
    return _layout(doc, only_missing=True)


def layout_all(doc):
    return _layout(doc, only_missing=False)


def _layout(doc, only_missing):
    nodes = [dict(n) for n in doc["nodes"]]
    by = {n["id"]: n for n in nodes}
    out_, indeg = {n["id"]: [] for n in nodes}, {n["id"]: 0 for n in nodes}
    for l in doc["links"]:
        if l["from"] in by and l["to"] in by and l["from"] != l["to"]:
            out_[l["from"]].append(l["to"]); indeg[l["to"]] += 1
    col, queue, seen = {}, [i for i in by if indeg[i] == 0] or ([nodes[0]["id"]] if nodes else []), set()
    for i in queue:
        col[i] = 0
    while queue:
        i = queue.pop(0)
        if i in seen:
            continue
        seen.add(i)
        for j in out_[i]:
            if j not in seen:
                col[j] = max(col.get(j, 0), col[i] + 1)
                queue.append(j)
    for n in nodes:
        col.setdefault(n["id"], 0)
    ncol = max(col.values(), default=0) + 1
    groups = {}
    for n in nodes:
        groups.setdefault(col[n["id"]], []).append(n)
    for c, g in groups.items():
        for r, n in enumerate(g):
            w, h = box(n)[2:]
            cx = 12 + (S.CW - 24 - w) * (c / (ncol - 1) if ncol > 1 else 0.5)
            cy = 14 + (S.CH - 34) * ((r + 0.5) / len(g)) - h / 2
            if not only_missing or n["x"] is None:
                n["x"] = round(max(3, min(S.CW - 3 - w, cx)), 1)
            if not only_missing or n["y"] is None:
                n["y"] = round(max(10, min(S.CH - 8 - h, cy)), 1)
    return {**doc, "nodes": nodes}


# ------------------------------------------------------------------ compile to the element schema
def _el(**k):
    return k


def _route(l, a, b):
    """Polyline points for the link's route (a, b are anchor points)."""
    if l["route"] == "elbow":
        mx = (a[0] + b[0]) / 2
        return [a, [mx, a[1]], [mx, b[1]], b]
    if l["route"] == "curve":
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1
        c = l["bend"] or [mx - dy / ln * ln * 0.25, my + dx / ln * ln * 0.25]
        return [[(1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1]] for t in [i / 14 for i in range(15)]]
    return [a, l["bend"], b] if l["bend"] else [a, b]


def _head(p, q, size):
    """Arrow head polygon with the tip at q, pointing away from p."""
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    return [[q[0], q[1]], [q[0] - size * math.cos(ang - 0.45), q[1] - size * math.sin(ang - 0.45)], [q[0] - size * math.cos(ang + 0.45), q[1] - size * math.sin(ang + 0.45)]]


def _r(p):
    return [round(p[0], 2), round(p[1], 2)]


def _label_pos(pts, wd, text, boxes):
    """A spot beside the line (tried at 50/35/65/25/75 % along it, above then below) whose text box touches no node box; the first spot if none is free."""
    el = S.Text(type="text", id="t", x=0, y=0, text=text, size=3)
    first = None
    for f in (0.5, 0.35, 0.65, 0.25, 0.75):
        k = min(len(pts) - 1, int(f * (len(pts) - 1)) or 1)
        p0, p1 = pts[k - 1], pts[k]
        t = f * (len(pts) - 1) - (k - 1)
        mx, my = p0[0] + (p1[0] - p0[0]) * min(1, max(0, t)), p0[1] + (p1[1] - p0[1]) * min(1, max(0, t))
        slope = abs(p1[1] - p0[1]) / (abs(p1[0] - p0[0]) or 1e-6)
        half = diagram.text_box(el, text, 1.0)
        extra = min(30.0, (half[2] - half[0]) / 2 * min(slope, 8))
        for off in (-(wd / 2 + 2.6 + extra), wd / 2 + 2.6 + extra):
            el.x, el.y = round(mx, 2), round(my + off, 2)
            first = first or (el.x, el.y)
            b = diagram.text_box(el, text, 1.0)
            if not any(b[0] < x + w + 1 and b[2] > x - 1 and b[1] < y + h + 1 and b[3] > y - 1 for x, y, w, h in boxes):
                return el.x, el.y
    return first


def compile_doc(doc):
    """-> (spec dict for diagram.validate, groups {id: [element ids]}). Raises ValueError with the first problem. Dangling links are an error here."""
    errs = problems(doc)
    if errs:
        raise ValueError(errs[0]["path"] + ": " + errs[0]["msg"])
    by = {n["id"]: n for n in doc["nodes"]}
    imp = doc.get("imported") or {"elements": [], "steps": []}
    els, groups = [dict(e) for e in imp["elements"]], {}
    taken = {e["id"] for e in els}

    def add(owner, el):
        if el["id"] in taken:
            raise ValueError(f"'{el['id']}' is also an id inside the imported part: rename the node or link")
        taken.add(el["id"])
        els.append(el)
        groups.setdefault(owner, []).append(el["id"])

    for n in doc["nodes"]:
        i, (x, y, w, h) = n["id"], box(n)
        col, fill, k = n["color"], n["fill"], n["kind"]
        cx, cy = x + w / 2, y + h / 2
        if k in ("node", "tank"):
            add(i, _el(type="rect", id=i, x=x, y=y, w=w, h=h, color=col, fill=fill or (doc["background"] if k == "node" else None), width=0.6, layer=2))
            if k == "tank":
                add(i, _el(type="water", id=i + "_w", x=x, y=y, w=w, h=h, level=0.0, fill="water", color=col, width=0.6, layer=1))
        elif k == "valve":
            add(i, _el(type="polygon", id=i, points=[[x, y], [x + w, y + h], [x + w, y], [x, y + h]], color=col, fill=fill or "gold", width=0.5, layer=3))
        elif k == "arch":
            add(i, _el(type="arc", id=i, cx=cx, cy=y + h, r=w / 2, start=180, end=360, color=col, width=1.2, layer=2))
        elif k == "ground":
            add(i, _el(type="polygon", id=i, points=[[x, y], [x + w, y], [x + w, y + h], [x, y + h]], color="brown", fill=fill or "earth", width=0.5, layer=0))
        elif k == "dimension":
            add(i, _el(type="polyline", id=i, points=[[x, y], [x + w, y]], color=col, width=0.4, layer=3))
            add(i, _el(type="polyline", id=i + "_a", points=[[x, y - 1.2], [x, y + 1.2]], color=col, width=0.4, layer=3))
            add(i, _el(type="polyline", id=i + "_b", points=[[x + w, y - 1.2], [x + w, y + 1.2]], color=col, width=0.4, layer=3))
            if not n["text"]:
                n = {**n, "text": f"{w:g} units"}
        if n["text"] and k != "valve":
            ty = (y - 3 if k == "dimension" else y + h / 2 if k in ("node", "tank", "label") else y + h / 2)
            add(i, _el(type="text", id=i + "_t", x=cx, y=ty, text=n["text"], size=n["size"], color=col, layer=5))
        elif n["text"] and k == "valve":
            add(i, _el(type="text", id=i + "_t", x=cx, y=y - 3, text=n["text"], size=n["size"], color=col, layer=5))
    for l in doc["links"]:
        i, A, B = l["id"], by[l["from"]], by[l["to"]]
        ax, ay, aw, ah = box(A); bx, by_, bw, bh = box(B)
        a, b = anchor(A, bx + bw / 2, by_ + bh / 2), anchor(B, ax + aw / 2, ay + ah / 2)
        pts = [_r(p) for p in _route(l, a, b)]
        wd = l["thickness"] * 0.5 if l["kind"] == "pipe" else max(0.5, l["thickness"] * 0.25)
        add(i, _el(type="polyline", id=i, points=pts, color="ink", width=wd, layer=2))
        hs = 1.4 + l["thickness"] * 0.5
        if l["head"] in ("end", "both"):
            add(i, _el(type="polygon", id=i + "_h", points=[_r(p) for p in _head(pts[-2], pts[-1], hs)], color="ink", fill="ink", width=0.2, layer=3))
        if l["head"] == "both":
            add(i, _el(type="polygon", id=i + "_g", points=[_r(p) for p in _head(pts[1], pts[0], hs)], color="ink", fill="ink", width=0.2, layer=3))
        if l["flow"]:
            add(i, _el(type="polyline", id=i + "_f", points=pts, color="water", width=max(0.3, wd * 0.55), layer=4))
        if l["label"]:
            lx, ly = _label_pos(pts, wd, l["label"], [box(n) for n in doc["nodes"]])
            add(i, _el(type="text", id=i + "_t", x=lx, y=ly, text=l["label"], size=3, color="gray", layer=5))
    order = [r for r in doc["reveal"]]
    steps, t = [dict(x) for x in imp["steps"]], 0.0
    for rid in order:
        for eid in groups.get(rid, []):
            el = next(e for e in els if e["id"] == eid)
            el["visible"] = False
            if eid.endswith("_w"):
                steps.append({"id": eid, "action": "fade_in", "start": round(t, 2), "duration": 0.2})
                steps.append({"id": eid, "action": "fill", "start": round(t, 2), "duration": 0.8, "to": by[rid]["level"]})
            elif el["type"] == "polyline" and rid in {l["id"] for l in doc["links"]} and eid in (rid, rid + "_f"):
                d0 = doc["step"] * 0.8 * (0.5 if next(k for k in doc["links"] if k["id"] == rid)["pressure"] and eid.endswith("_f") else 1)
                steps.append({"id": eid, "action": "draw_on", "start": round(t + (d0 if eid.endswith("_f") else 0), 2), "duration": round(d0, 2)})
            else:
                steps.append({"id": eid, "action": "fade_in", "start": round(t, 2), "duration": 0.4})
        t += doc["step"]
    for rid, ids in groups.items():                              # not in the reveal: visible from the first frame (tank water at its level)
        if rid not in order:
            for eid in ids:
                el = next(e for e in els if e["id"] == eid)
                el["visible"] = True
                if eid.endswith("_w"):
                    el["level"] = by[rid]["level"]
    last = max([s["start"] + s["duration"] for s in steps] or [0])
    if not doc["nodes"] and not doc["links"]:
        last = max(last, 0)
    dur = doc["duration"] or round(min(S.MAX_SECONDS, max(3.0, last + 1.5)), 2)
    if dur < last:
        raise ValueError(f"duration {dur:g}s ends before the reveal does ({last:g}s): raise it or set 0 to fit")
    return {"title": doc["title"], "duration": dur, "background": doc["background"], "label": doc["label"], "elements": els or [_el(type="point", id="dot", x=80, y=45, visible=True)], "steps": steps}, groups


def compile_checked(doc):
    """-> (spec, errors [str], warnings [str]) after diagram.validate on the compiled spec (text overlap, canvas bounds, element and step limits)."""
    try:
        spec, _g = compile_doc(doc)
    except ValueError as e:
        return None, [str(e)], []
    _d, errs, warns = diagram.validate(spec)
    return (None if errs else spec), errs, warns


def starting_point(key="siphon", palette=None):
    return json.loads(json.dumps(STARTS[key]))


STARTS = {
    "siphon": {"v": 1, "name": "", "title": "Inverted siphon: water finds its level", "duration": 0, "background": "paper", "label": DEFAULT_LABEL, "step": 1.2,
               "nodes": [{"id": "source", "kind": "tank", "x": 12, "y": 20, "w": 26, "h": 14, "text": "Source", "size": 3.5, "color": "ink", "fill": None, "level": 0.8},
                         {"id": "valley", "kind": "valve", "x": 76, "y": 62, "w": 8, "h": 8, "text": "valley", "size": 3.5, "color": "ink", "fill": None, "level": 0.7},
                         {"id": "city", "kind": "tank", "x": 122, "y": 20, "w": 26, "h": 14, "text": "City", "size": 3.5, "color": "ink", "fill": None, "level": 0.8}],
               "links": [{"id": "down", "from": "source", "to": "valley", "kind": "pipe", "label": "", "thickness": 3, "route": "straight", "flow": True, "head": "none", "pressure": False, "bend": None},
                         {"id": "up", "from": "valley", "to": "city", "kind": "pipe", "label": "pressure pushes up", "thickness": 3, "route": "straight", "flow": True, "head": "end", "pressure": True, "bend": None}],
               "reveal": ["source", "down", "valley", "up", "city"]},
    "flow": {"v": 1, "name": "", "title": "", "duration": 0, "background": "paper", "label": DEFAULT_LABEL, "step": 1.0,
             "nodes": [{"id": "a", "kind": "node", "x": 14, "y": 38, "w": 30, "h": 14, "text": "Spring", "size": 3.5, "color": "ink", "fill": None, "level": 0.7},
                       {"id": "b", "kind": "node", "x": 116, "y": 38, "w": 30, "h": 14, "text": "Town", "size": 3.5, "color": "ink", "fill": None, "level": 0.7}],
             "links": [{"id": "pipe", "from": "a", "to": "b", "kind": "pipe", "label": "aqueduct", "thickness": 3, "route": "straight", "flow": True, "head": "end", "pressure": False, "bend": None}],
             "reveal": ["a", "pipe", "b"]},
}


# ------------------------------------------------------------------ starting points from files, Look colours, reveal order from the text, pre-Done check
DIAGRAMS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams")
LIBRARY = ("slope", "recipe_arch", "recipe_road", "recipe_timeline", "recipe_beam_vs_arch")      # element-format files shipped in studio/diagrams/, opened through the import path


def library_starts():
    """{key: doc} for the shipped element-format diagrams (slope + the four diagram_lab recipes), imported as they are."""
    out = {}
    for k in LIBRARY:
        try:
            with open(os.path.join(DIAGRAMS_DIR, k + ".json"), encoding="utf-8") as f:
                d, e = validate(json.load(f))
            if d is not None:
                out[k] = d
        except (OSError, ValueError):
            continue
    return out


def _hex(c):
    return S.PALETTE.get(c, c)


def recolour(doc, palette):
    """The video's Look on a diagram. The lightest Look colour becomes the paper (background and node fill). The ink becomes the darkest Look colour when the two read against each other (contrast >= 4.5);
    otherwise the diagram keeps its own dark ink if THAT reads on the new paper; if nothing reads, the diagram is left as it is. Named colours 'paper', 'white' and 'ink' in nodes and imported elements
    follow; everything else keeps its colour. Returns (new doc, changed bool)."""
    from . import cards
    cols = [c.lower() for c in (palette or []) if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c)]
    if len(cols) < 2:
        return doc, False
    light, dark = max(cols, key=cards.lum), min(cols, key=cards.lum)
    if cards.lum(light) < 0.35:                                     # the paper has to be a light colour
        return doc, False
    if cards.ratio(light, dark) >= 4.5:
        ink = dark
    elif cards.ratio(light, S.PALETTE["ink"]) >= 4.5:
        ink = S.PALETTE["ink"]
    else:
        return doc, False
    m = {"paper": light, "white": light}
    if ink != S.PALETTE["ink"]:
        m["ink"] = ink
    new = json.loads(json.dumps(doc))
    new["background"] = light if new["background"] in ("paper", "white") else m.get(new["background"], new["background"])
    for n in new["nodes"]:
        n["color"] = m.get(n["color"], n["color"]); n["fill"] = m.get(n["fill"], n["fill"]) if n["fill"] else None
    for e in (new.get("imported") or {}).get("elements", []):
        e["color"] = m.get(e.get("color"), e.get("color")); e["fill"] = m.get(e["fill"], e["fill"]) if e.get("fill") else e.get("fill")
    return new, new != doc


def order_by_text(doc, text):
    """Reveal order = the order the beat text mentions things: nodes by the first position of their text in the narration (nodes the text does not mention keep their list order, after the mentioned ones);
    a link is revealed as soon as both of its ends are. Returns (new doc, how many nodes the text mentioned)."""
    low = (text or "").lower()
    pos = {}
    for n in doc["nodes"]:
        words = [w for w in re.findall(r"[^\W_]+", (n["text"] or "").lower()) if len(w) >= 3]
        hits = [low.find(w) for w in words if low.find(w) >= 0]
        pos[n["id"]] = min(hits) if hits else None
    seen = sorted((i for i in pos if pos[i] is not None), key=lambda i: pos[i])
    rest = [n["id"] for n in doc["nodes"] if pos[n["id"]] is None]
    order, shown = [], set()
    pending = list(doc["links"])
    for i in seen + rest:
        order.append(i); shown.add(i)
        for l in list(pending):
            if l["from"] in shown and l["to"] in shown:
                order.append(l["id"]); pending.remove(l)
    order += [l["id"] for l in pending]
    return {**doc, "reveal": order}, len(seen)


MIN_TEXT_PX_480 = 16          # a text must be at least this many pixels high on a 854 x 480 frame (3.0 units); MAIN-decided, overrulable
PX_PER_UNIT_480 = 854 / S.CW


def precheck(doc, spec=None):
    """-> (errors [str], warnings [str]) for the Done button: errors block, warnings ask. Errors: dangling or self links, compile / renderer errors. Warnings: a node inside the corner where Render writes
    the AI label or the claim tag (cards.SAFE_ZONES, percent of the frame), text smaller than MIN_TEXT_PX_480 pixels at 480p."""
    from . import cards
    errs = [e["msg"] for e in problems(doc)]
    if not errs:
        sp, cerrs, warns = compile_checked(doc) if spec is None else (spec, [], [])
        errs += cerrs
    warns = []
    for z in cards.SAFE_ZONES:
        zx0, zy0, zx1, zy1 = z["x"] / 100 * S.CW, z["y"] / 100 * S.CH, (z["x"] + z["w"]) / 100 * S.CW, (z["y"] + z["h"]) / 100 * S.CH
        for n in doc["nodes"]:
            x, y, w, h = box(n)
            if x < zx1 and x + w > zx0 and y < zy1 and y + h > zy0:
                warns.append(f"'{n['text'] or n['id']}' is inside the {z['name'].lower()} corner: Render may write over it")
    for n in doc["nodes"]:
        if n["text"] and n["size"] * PX_PER_UNIT_480 < MIN_TEXT_PX_480:
            warns.append(f"'{n['text'][:24]}' will be only {n['size'] * PX_PER_UNIT_480:.0f} px high at 480p (aim for {MIN_TEXT_PX_480} or more: size {MIN_TEXT_PX_480 / PX_PER_UNIT_480:.1f})")
    for e in (doc.get("imported") or {}).get("elements", []):
        if e["type"] in ("text", "counter") and e.get("size", 3.5) * PX_PER_UNIT_480 < MIN_TEXT_PX_480:
            warns.append(f"imported text '{e['id']}' will be only {e.get('size', 3.5) * PX_PER_UNIT_480:.0f} px high at 480p")
    return errs, warns


def schema_text():
    """Plain text to paste into an AI chat (generated from the live models)."""
    def f(m, skip=()):
        return "\n".join(f"    {(x.alias or n)} ({'required' if x.is_required() else 'default ' + repr(x.default)}){': ' + x.description if x.description else ''}" for n, x in m.model_fields.items() if n not in skip)
    return "\n".join([
        "You write a JSON diagram made of NODES and LINKS with a reveal order. Output ONLY one JSON object. Unknown keys are rejected.",
        f"Canvas {S.CW:g} x {S.CH:g} units, origin top-left, y grows down. Keep everything 3 units inside the edges; top 9 units = title, bottom 5 = caption. Max {MAX_NODES} nodes, {MAX_LINKS} links.",
        "", "TOP LEVEL", f(Doc), "", f"NODE (kind: {', '.join(KINDS)}; x,y = top-left; w,h = size, 0 = default)", f(Node), "",
        f"LINK (kind: {', '.join(LINK_KINDS)}; route: straight|curve|elbow; head: none|end|both; flow = water drawn flowing; 'from' and 'to' are node ids)", f(Link),
        "", f"Colours: one of {sorted(S.PALETTE)} or '#rrggbb'.",
        "REVEAL: list of node/link ids in the order they appear, one every 'step' seconds; an id not listed is visible from the first frame. A link is drawn from its 'from' node to its 'to' node.",
        "RULES: ids unique; every link joins two different existing nodes; no two texts on screen at the same time may overlap; text <= 60 characters.",
        "STYLE: one idea, 3-10 nodes, schematic only (no people, faces, realistic scenes)."])
