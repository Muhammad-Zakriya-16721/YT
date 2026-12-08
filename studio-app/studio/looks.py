"""Looks (IA v3, build session 7): the picture style of a video. Pure helpers + the files.
Saved looks   <shared>/styles/looks/<id>.json   (all videos; one file per look; atomic writes)
Video look    <video>/look.json                 (its own file: the engine rewrites project.json, a second writer would race; queued for Drive with S._enq, listed in the manifest)
  {"v":1, "era": false only for a video made before Look that was written to later (absent = true), "chosen": null | {"id","name","look":{working copy},"base":{saved version when chosen}|null,"at","rules":{tool: sha of the default template used}},
   "copies": {key: {"tool","sig","at"}}, "proposals": [look,...], "banner_done": bool}
The video keeps a SNAPSHOT (user decision 2026-12-06): editing or deleting a saved look never changes a video by itself. A video WITHOUT look.json is a video made before Look existed:
Look shows 'not chosen' and Scenes stays open (never auto-assigned). New videos get look.json at creation, so for them Scenes opens when a look is chosen and saved (steps.py).
Hidden preambles (R13): one template per tool (image, video, search) with the variables {look} {beat} {aspect}; a look may override one, else the global default (preambles.py image_ai / video_ai, SEARCH_RULES here).
build() is the ONE prompt builder (Look test now, Scenes copy later): it returns the clipboard text, the visible segments and the number of hidden lines."""
import hashlib
import json
import os
import re
import threading
import time

from . import preambles as pre_mod, store

LK = threading.RLock()
VERSION = 1
FILE = "look.json"
TOOLS = ("image", "video", "search")
TOOL_LABEL = {"image": "Image AI", "video": "Video AI", "search": "Search"}
MEDIUMS = {"engraving": "Engraving / etching", "oil": "Oil painting", "photo": "Archival photograph", "watercolour": "Watercolour / ink wash", "blueprint": "Technical drawing / blueprint",
           "fresco": "Fresco / mural", "illustration": "Flat illustration", "render3d": "3D render", "cinematic": "Cinematic still"}
MEDIUM_PHRASE = {"engraving": "fine engraving or etching with cross-hatching", "oil": "oil painting with visible brushwork", "photo": "archival black-and-white or sepia photograph",
                 "watercolour": "watercolour and ink wash", "blueprint": "technical drawing on blueprint paper, white linework", "fresco": "fresco or mural on plaster",
                 "illustration": "flat editorial illustration", "render3d": "clean 3D render", "cinematic": "cinematic still frame"}
LIGHTING = ("soft", "dramatic")
GRAIN = ("none", "low", "high")
DETAIL = ("low", "mid", "high")
FIELDS = ("name", "medium", "palette", "lighting", "grain", "detail", "avoid", "description", "preambles")
SEARCH_RULES = "Find real, licence-safe archival images for the narration below. Prefer museum, library and archive collections. Reply with search phrases that name concrete things (a place, an object, a person), not moods."
HEX = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
VAR = re.compile(r"\{(\w*)\}")
TOKEN = re.compile(r"(\{look\}|\{beat\}|\{aspect\})")

COLOURS = {"black": "#111111", "ink": "#1c1c24", "umber": "#3a3228", "bistre": "#4a3b2a", "brown": "#6b4a2f", "ochre": "#b5895b", "sienna": "#a0522d", "terracotta": "#c4694a", "rust": "#a4492b",
           "red": "#b03a2e", "crimson": "#8e1b2c", "orange": "#d98a3a", "gold": "#c9a227", "yellow": "#d8bd4a", "cream": "#d9c8a8", "ivory": "#ece3cc", "sand": "#cdb88a", "white": "#f2efe6",
           "grey": "#8a8a86", "slate": "#4b5560", "olive": "#6b6b3a", "green": "#4f7a4a", "sage": "#8fa58a", "teal": "#2f7a7a", "aqua": "#6fb3b0", "sky": "#8fb8d8", "blue": "#2f5f9e",
           "navy": "#1b2a4a", "indigo": "#2c2f6e", "violet": "#6a4a8a", "rose": "#c98a8a", "bone": "#e0d6bd"}


def nearest_name(hexv):
    h = norm_hex(hexv)
    if not h:
        return ""
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return min(COLOURS, key=lambda n: sum((a - c) ** 2 for a, c in zip((r, g, b), tuple(int(COLOURS[n][i:i + 2], 16) for i in (1, 3, 5)))))


def norm_hex(s):
    m = HEX.match(str(s or "").strip())
    if not m:
        return None
    v = m.group(1).lower()
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    return "#" + v


# ------------------------------------------------------------------ the look object
def starter_looks():
    return [
        {"id": "engraving-sepia", "name": "Engraved sepia", "medium": "engraving", "palette": ["#3a3228", "#d9c8a8", "#b5895b", "#1c1c24", "#4a3b2a"], "lighting": "soft", "grain": "low", "detail": "high",
         "avoid": ["text in the image", "logos", "modern objects", "people looking at the camera"], "description": "Fine cross-hatching on aged paper."},
        {"id": "marble-daylight", "name": "Marble daylight", "medium": "photo", "palette": ["#ece3cc", "#8fb8d8", "#cdb88a", "#8a8a86"], "lighting": "soft", "grain": "none", "detail": "mid",
         "avoid": ["text in the image", "logos", "modern objects"], "description": "Bright, even daylight on pale stone, calm and clear."},
        {"id": "blueprint", "name": "Blueprint", "medium": "blueprint", "palette": ["#1b2a4a", "#f2efe6", "#6fb3b0"], "lighting": "soft", "grain": "none", "detail": "high",
         "avoid": ["text in the image", "photographs", "people", "colour fills"], "description": "White linework and measurements on dark blue paper, orthographic views."},
        {"id": "torchlight-night", "name": "Torchlight night", "medium": "oil", "palette": ["#111111", "#3a3228", "#d98a3a", "#c9a227"], "lighting": "dramatic", "grain": "low", "detail": "mid",
         "avoid": ["text in the image", "logos", "modern objects", "bright daylight"], "description": "Deep shadow with warm firelight from one source."},
    ]


def blank_look():
    return {"name": "New look", "medium": "engraving", "palette": ["#3a3228", "#d9c8a8", "#b5895b"], "lighting": "soft", "grain": "low", "detail": "mid", "avoid": ["text in the image", "logos"], "description": "", "preambles": {}}


def check_template(tool, text):
    """[(path, msg)] for one preamble override: only {look} {beat} {aspect}; it must keep {beat}."""
    errs = []
    if not isinstance(text, str):
        return [(f"preambles.{tool}", "must be text")]
    if len(text) > 1500:
        errs.append((f"preambles.{tool}", "is longer than 1500 characters"))
    unknown = sorted({m for m in VAR.findall(text) if m not in ("look", "beat", "aspect")})
    if unknown:
        errs.append((f"preambles.{tool}", "uses unknown variable " + ", ".join("{" + u + "}" for u in unknown) + ". Only {look}, {beat} and {aspect} are allowed."))
    if "{beat}" not in text:
        errs.append((f"preambles.{tool}", "must contain {beat}, otherwise the beat text never reaches the AI"))
    return errs


def validate(d, strict=True):
    """(clean look, [{path, msg}]). Unknown fields are errors when strict. Nothing is changed when errors are returned."""
    errs, out = [], {}
    if not isinstance(d, dict):
        return None, [{"path": "", "msg": "A look must be a JSON object."}]
    if strict:
        for k in d:
            if k not in FIELDS and k not in ("id", "section", "v"):
                errs.append({"path": k, "msg": "is not a look field. Fields: " + ", ".join(FIELDS) + "."})
    b = blank_look()
    name = d.get("name", b["name"])
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 60:
        errs.append({"path": "name", "msg": "must be 1 to 60 characters"})
    out["name"] = str(name).strip()[:60] if isinstance(name, str) else b["name"]
    for k, allowed in (("medium", tuple(MEDIUMS)), ("lighting", LIGHTING), ("grain", GRAIN), ("detail", DETAIL)):
        v = d.get(k, b[k])
        if v not in allowed:
            errs.append({"path": k, "msg": f"must be one of {', '.join(allowed)} (got {json.dumps(v)[:40]})"})
            v = b[k]
        out[k] = v
    pal = d.get("palette", b["palette"])
    if not isinstance(pal, list) or not (3 <= len(pal) <= 6):
        errs.append({"path": "palette", "msg": "must be a list of 3 to 6 colours like #3a3228"})
        out["palette"] = b["palette"]
    else:
        cl = []
        for i, c in enumerate(pal):
            h = norm_hex(c)
            if h is None:
                errs.append({"path": f"palette[{i}]", "msg": f"{json.dumps(c)[:30]} is not a hex colour like #3a3228"})
            else:
                cl.append(h)
        out["palette"] = cl if len(cl) == len(pal) else b["palette"]
    av = d.get("avoid", [])
    if not isinstance(av, list) or len(av) > 12 or any(not isinstance(x, str) or not x.strip() or len(x) > 60 for x in av):
        errs.append({"path": "avoid", "msg": "must be a list of up to 12 short phrases (1 to 60 characters)"})
        av = []
    seen, out["avoid"] = set(), []
    for x in av:
        t = re.sub(r"\s+", " ", x).strip()
        if t and t.lower() not in seen:
            seen.add(t.lower())
            out["avoid"].append(t)
    ds = d.get("description", "")
    if not isinstance(ds, str) or len(ds) > 240:
        errs.append({"path": "description", "msg": "must be text of at most 240 characters"})
        ds = ""
    out["description"] = re.sub(r"\s+", " ", ds).strip()
    pr = d.get("preambles", {})
    out["preambles"] = {}
    if not isinstance(pr, dict):
        errs.append({"path": "preambles", "msg": "must be an object with image, video, search"})
    else:
        for k, v in pr.items():
            if k not in TOOLS:
                errs.append({"path": f"preambles.{k}", "msg": "is not a tool. Tools: " + ", ".join(TOOLS)})
            elif v in (None, ""):
                continue
            else:
                es = check_template(k, v)
                errs += [{"path": p, "msg": m} for p, m in es]
                if not es:
                    out["preambles"][k] = v.strip()
    return (None if errs else out), errs


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-")
    return s[:40] or "look"


# ------------------------------------------------------------------ prompt material
def look_block(look):
    """The visible look text that goes into every prompt."""
    pal = ", ".join(f"{nearest_name(c)} {c}" for c in look.get("palette", []))
    bits = [MEDIUM_PHRASE.get(look.get("medium"), look.get("medium", "")).capitalize() + ".", (look.get("description") or "").rstrip(".") + "." if look.get("description") else "",
            f"Palette: {pal}." if pal else "", f"{look.get('lighting', 'soft').capitalize()} lighting.",
            {"none": "No film grain.", "low": "Low film grain.", "high": "Heavy film grain."}.get(look.get("grain"), ""),
            {"low": "Low detail, simple shapes.", "mid": "Medium detail.", "high": "High detail."}.get(look.get("detail"), "")]
    if look.get("avoid"):
        bits.append("Avoid: " + ", ".join(look["avoid"]) + ".")
    return " ".join(b for b in bits if b)


def default_templates(shared=None):
    t = pre_mod.texts(shared)
    return {"image": "\n".join([t["image_ai"], "Aspect ratio: {aspect}.", "Look: {look}", "Subject: {beat}"]),
            "video": "\n".join([t["video_ai"], "Aspect ratio: {aspect}.", "Look: {look}", "Shot: {beat}"]),
            "search": "\n".join([SEARCH_RULES, "Period and look reference: {look}", "Aspect ratio wanted: {aspect}.", "Narration: {beat}"])}


def resolve(look, shared=None):
    """{tool: {"text", "from": 'look'|'default'}} : the look's own override or the global default."""
    d, out = default_templates(shared), {}
    ov = (look or {}).get("preambles") or {}
    for k in TOOLS:
        out[k] = {"text": ov[k], "from": "look"} if ov.get(k) else {"text": d[k], "from": "default"}
    return out


def _fill(template, look, beat, aspect):
    return template.replace("{look}", look_block(look)).replace("{beat}", beat).replace("{aspect}", aspect)


def build(look, tool, beat_text, aspect="16:9", shared=None, beat_n=None, templates=None):
    """The one prompt builder. -> {"tool", "clipboard" (everything, hidden preamble included), "segments": [{"kind": hidden|look|beat|aspect, "text"}], "visible", "hidden_lines", "hidden"}.
    `visible` never contains the template's own words (R13); the clipboard does."""
    if tool not in TOOLS:
        raise ValueError(f"unknown tool '{tool}'")
    tpl = (templates or resolve(look, shared))[tool]["text"]
    beat = re.sub(r"\s+", " ", str(beat_text or "")).strip()
    segs, hidden = [], []
    for part in TOKEN.split(tpl):
        if not part:
            continue
        if part == "{look}":
            segs.append({"kind": "look", "text": look_block(look)})
        elif part == "{beat}":
            segs.append({"kind": "beat", "text": beat, "n": beat_n})
        elif part == "{aspect}":
            segs.append({"kind": "aspect", "text": aspect})
        else:
            segs.append({"kind": "hidden", "text": part})
            hidden.append(part)
    clip = _fill(tpl, look, beat, aspect)
    vis = "\n".join(f"[{s['kind']}{' ' + str(s['n']) if s.get('n') else ''}] {s['text']}" for s in segs if s["kind"] != "hidden")
    hid = "".join(hidden)
    return {"tool": tool, "clipboard": clip, "segments": segs, "visible": vis, "hidden": hid, "hidden_lines": len([x for x in hid.splitlines() if x.strip()])}


def sig(look, tool, shared=None, templates=None):
    """What a copied prompt depends on: this look's block + this tool's resolved template. A change of either makes copies stale."""
    tpl = (templates or resolve(look, shared))[tool]["text"]
    return hashlib.sha1((look_block(look) + "\n" + tpl).encode("utf-8")).hexdigest()[:12]


# ------------------------------------------------------------------ saved looks
def looks_dir(shared):
    return os.path.join(shared, "styles", "looks")


def list_saved(shared):
    """-> (looks [{id, ...fields, "saved"}], bad [file names that could not be read]). One broken file never hides the others."""
    d, out, bad = looks_dir(shared), [], []
    for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not fn.endswith(".json") or fn.startswith("."):
            continue
        try:
            with open(os.path.join(d, fn), encoding="utf-8") as f:
                raw = json.load(f)
            clean, errs = validate(raw, strict=False)
            if clean is None:
                raise ValueError(errs[0]["msg"])
            out.append({"id": fn[:-5], **clean, "saved": os.path.getmtime(os.path.join(d, fn))})
        except (OSError, ValueError):
            bad.append(fn)
    out.sort(key=lambda x: (-x["saved"], x["name"].lower()))
    return out, bad


def get_saved(shared, lid):
    p = store.safe_join(looks_dir(shared), slug(lid) + ".json")
    with open(p, encoding="utf-8") as f:
        clean, errs = validate(json.load(f), strict=False)
    if clean is None:
        raise ValueError(errs[0]["msg"])
    return {"id": slug(lid), **clean}


def save_saved(shared, look, lid=None):
    clean, errs = validate(look)
    if clean is None:
        raise ValueError(f"{len(errs)} problem(s): {errs[0]['path'] or 'look'}: {errs[0]['msg']}")
    d = looks_dir(shared)
    with LK:
        if lid is None:
            base, n = slug(clean["name"]), 1
            lid = base
            while os.path.exists(os.path.join(d, lid + ".json")):
                n += 1
                lid = f"{base}-{n}"
        store.atomic_write_json(store.safe_join(d, lid + ".json"), clean)
    return lid


def delete_saved(shared, lid):
    p = store.safe_join(looks_dir(shared), slug(lid) + ".json")
    with LK:
        if os.path.exists(p):
            os.unlink(p)


def video_dirs(root):
    base = os.path.join(root, "channels")
    for ch in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        cd = os.path.join(base, ch)
        for v in sorted(os.listdir(cd)) if os.path.isdir(cd) else []:
            d = os.path.join(cd, v)
            if os.path.exists(os.path.join(d, FILE)):
                yield d


def used_counts(root):
    """{look id: number of videos that chose it}. Reads only the small look.json of each video."""
    out = {}
    for d in video_dirs(root):
        try:
            with open(os.path.join(d, FILE), encoding="utf-8") as f:
                c = (json.load(f).get("chosen") or {}).get("id")
        except (OSError, ValueError, AttributeError):
            c = None
        if c:
            out[c] = out.get(c, 0) + 1
    return out


# ------------------------------------------------------------------ the video's look.json
def _path(vdir):
    return os.path.join(vdir, FILE)


def read_video(vdir):
    """-> {"era": bool (this video has look.json), "damaged": bool, "data": {...}}. A damaged file is reported, never overwritten silently."""
    p = _path(vdir)
    blank = {"v": VERSION, "chosen": None, "copies": {}, "proposals": [], "banner_done": False}
    if not os.path.exists(p):
        return {"era": False, "damaged": False, "data": {**blank, "era": False}}          # a video made before Look: the first write keeps era False (it must not start gating Scenes)
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        if not isinstance(d, dict):
            raise ValueError("not an object")
        ch = d.get("chosen")
        if ch is not None and not (isinstance(ch, dict) and isinstance(ch.get("look"), dict)):
            raise ValueError("chosen is broken")
        return {"era": bool(d.get("era", True)), "damaged": False, "data": {**blank, **d}}
    except (OSError, ValueError):
        return {"era": True, "damaged": True, "data": blank}


def video_facts(vdir):
    """Facts for steps.py from files only: gate (Scenes waits for the look), chosen (saved look on the video), name."""
    r = read_video(vdir)
    ch = r["data"].get("chosen") if not r["damaged"] else None
    return {"look_gate": r["era"], "look_chosen": bool(ch and ch.get("id")), "look_name": (ch or {}).get("name", ""), "look_unsaved": bool(ch and not ch.get("id"))}          # unsaved = filled in (pasted / new) but not saved yet: the footer says "Press Use this look first"


def init_video(S):
    """New videos start in the Look era: Scenes waits for a look. Called when a video is created."""
    if not os.path.exists(_path(S.dir)):
        store.atomic_write_json(_path(S.dir), {"v": VERSION, "chosen": None, "copies": {}, "proposals": [], "banner_done": False})
        S._enq(FILE)


def _write(S, data):
    store.atomic_write_json(_path(S.dir), data)
    S._enq(FILE)


def txn(S, fn):
    """Read-modify-write of look.json under one lock. Refuses a damaged file."""
    with LK:
        r = read_video(S.dir)
        if r["damaged"]:
            raise ValueError("look.json is damaged. Choose a saved look to start over (the damaged file is kept as look.json.damaged).")
        d = r["data"]
        out = fn(d)
        d["v"] = VERSION
        _write(S, d)
        return out


def keep_damaged(S):
    p = _path(S.dir)
    with LK:
        if os.path.exists(p):
            os.replace(p, p + ".damaged")


def snapshot(S):
    return read_video(S.dir)["data"].get("chosen")


def choose(S, lid=None, look=None, name=None):
    """Choose a saved look (or a given look object, unsaved: lid None) for this video. The video gets its own copy."""
    if lid:
        saved = get_saved(S.shared, lid)
        sl = {k: saved[k] for k in FIELDS}
        base = dict(sl)
        name = saved["name"]
    else:
        sl, errs = validate(look)
        if sl is None:
            raise ValueError(f"{len(errs)} problem(s): {errs[0]['path'] or 'look'}: {errs[0]['msg']}")
        base, name = None, sl["name"]
    rules = {k: hashlib.sha1(v["text"].encode()).hexdigest()[:10] for k, v in resolve(sl, S.shared).items() if v["from"] == "default"}

    def f(d):
        d["chosen"] = {"id": lid, "name": name, "look": sl, "base": base, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "rules": rules}
    txn(S, f)
    return snapshot(S)


def set_working(S, look):
    ch = snapshot(S)
    if ch is None:
        raise ValueError("Choose or create a look first.")
    clean, errs = validate(look)
    if clean is None:
        raise ValueError(f"{len(errs)} problem(s): {errs[0]['path'] or 'look'}: {errs[0]['msg']}")
    clean["preambles"] = {k: v for k, v in clean["preambles"].items() if v}

    def f(d):
        d["chosen"]["look"] = clean
        d["chosen"]["name"] = clean["name"] if not d["chosen"].get("id") else d["chosen"]["name"]
    txn(S, f)
    return snapshot(S)


def reset_working(S):
    ch = snapshot(S)
    if not ch or not ch.get("base"):
        raise ValueError("There is no saved version to return to.")

    def f(d):
        d["chosen"]["look"] = dict(d["chosen"]["base"])
    txn(S, f)


def save_working_as_new(S, name=None):
    ch = snapshot(S)
    if ch is None:
        raise ValueError("Choose or create a look first.")
    lk = dict(ch["look"])
    if name:
        lk["name"] = name
    elif ch.get("id"):
        lk["name"] = lk["name"] + " (copy)" if lk["name"] == ch["name"] else lk["name"]
    lid = save_saved(S.shared, lk)
    saved = get_saved(S.shared, lid)
    sl = {k: saved[k] for k in FIELDS}

    def f(d):
        d["chosen"].update({"id": lid, "name": saved["name"], "look": sl, "base": dict(sl)})
    txn(S, f)
    return lid


def saved_changed(S):
    """The 'look changed' notice: the saved look differs from the version this video copied. -> {"state": 'same'|'changed'|'deleted'|'unsaved', "diff": [{field, before, after}]}"""
    ch = snapshot(S)
    if not ch or not ch.get("id"):
        return {"state": "unsaved", "diff": []}
    try:
        cur = get_saved(S.shared, ch["id"])
    except (OSError, ValueError):
        return {"state": "deleted", "diff": []}
    base = ch.get("base") or {}
    diff = [{"field": k, "before": base.get(k), "after": cur[k]} for k in FIELDS if base.get(k) != cur.get(k)]
    return {"state": "changed" if diff else "same", "diff": diff}


def working_diff(S):
    ch = snapshot(S)
    if not ch or not ch.get("base"):
        return []
    return [{"field": k, "before": ch["base"].get(k), "after": ch["look"].get(k)} for k in FIELDS if ch["base"].get(k) != ch["look"].get(k)]


def update_from_saved(S):
    ch = snapshot(S)
    if not ch or not ch.get("id"):
        raise ValueError("This video's look is not a saved look.")
    saved = get_saved(S.shared, ch["id"])
    sl = {k: saved[k] for k in FIELDS}

    def f(d):
        d["chosen"].update({"look": sl, "base": dict(sl), "name": saved["name"], "at": time.strftime("%Y-%m-%dT%H:%M:%S")})
    txn(S, f)


def rules_changed(S):
    """Tools whose GLOBAL default template changed since this look was chosen (a look override is not affected)."""
    ch = snapshot(S)
    if not ch:
        return []
    now = {k: hashlib.sha1(v["text"].encode()).hexdigest()[:10] for k, v in resolve(ch["look"], S.shared).items() if v["from"] == "default"}
    return [k for k, v in now.items() if (ch.get("rules") or {}).get(k) not in (None, v)]


def accept_rules(S):
    ch = snapshot(S)
    if ch:
        rules = {k: hashlib.sha1(v["text"].encode()).hexdigest()[:10] for k, v in resolve(ch["look"], S.shared).items() if v["from"] == "default"}

        def f(d):
            d["chosen"]["rules"] = rules
        txn(S, f)


# ------------------------------------------------------------------ prompts for a beat, copies, stale
def prompt_for(S, tool, beat_text, aspect, beat_n=None):
    ch = snapshot(S)
    if not ch:
        raise ValueError("Choose a look first.")
    return build(ch["look"], tool, beat_text, aspect, S.shared, beat_n)


def note_copied(S, tool, key):
    """Called when a prompt was copied (Look test now, Scenes later). Remembers which look material it carried so a later change can mark it stale."""
    ch = snapshot(S)
    if not ch:
        return None
    s = sig(ch["look"], tool, S.shared)

    def f(d):
        d["copies"][str(key)] = {"tool": tool, "sig": s, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if len(d["copies"]) > 2000:
            for k in list(d["copies"])[:len(d["copies"]) - 2000]:
                d["copies"].pop(k)
    txn(S, f)
    return s


def stale_copies(S):
    """Keys of copied prompts whose look material changed since the copy. Scenes (session 8) shows the chip + 'Copy again' from this."""
    r = read_video(S.dir)
    ch = r["data"].get("chosen")
    if not ch:
        return []
    cache = {}
    out = []
    for k, c in r["data"].get("copies", {}).items():
        t = c.get("tool")
        if t not in TOOLS:
            continue
        cache.setdefault(t, sig(ch["look"], t, S.shared))
        if c.get("sig") != cache[t]:
            out.append(k)
    return out


# ------------------------------------------------------------------ paste in: JSON or a plain description
_MEDIUM_WORDS = {"engraving": ("engraving", "etching", "woodcut", "cross-hatch", "copperplate"), "oil": ("oil paint", "oil-paint", "painterly", "baroque", "chiaroscuro", "canvas"),
                 "photo": ("photograph", "photo", "daguerreotype", "archival"), "watercolour": ("watercolour", "watercolor", "ink wash", "wash"), "blueprint": ("blueprint", "technical drawing", "schematic", "linework"),
                 "fresco": ("fresco", "mural", "plaster"), "illustration": ("flat illustration", "vector", "editorial illustration", "illustration"), "render3d": ("3d", "render"),
                 "cinematic": ("cinematic", "film still", "movie")}


def parse_text(text):
    """Pasted text -> {"looks": [look...], "errors": [{path,msg}], "notes": [..]}. JSON (one look, a list, or {"data":...}/{"looks":[...]}) is validated strictly; a plain description is read for medium,
    colours (hex or names), lighting, grain, detail and 'no ...'/'avoid ...' phrases. Nothing is applied here: the caller applies a result only when it has no errors."""
    t = (text or "").strip()
    if not t:
        return {"looks": [], "errors": [{"path": "", "msg": "Nothing was pasted."}], "notes": []}
    if len(t) > 60000:
        return {"looks": [], "errors": [{"path": "", "msg": "That is too long (over 60 000 characters)."}], "notes": []}
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    j = (m.group(1) if m else t).strip()
    if j[:1] in "{[":
        try:
            obj = json.loads(j)
        except ValueError as e:
            return {"looks": [], "errors": [{"path": "", "msg": f"The JSON is not valid: {str(e)[:90]}"}], "notes": []}
        items = obj if isinstance(obj, list) else (obj.get("looks") if isinstance(obj, dict) and isinstance(obj.get("looks"), list) else [obj.get("data") if isinstance(obj, dict) and isinstance(obj.get("data"), dict) else obj])
        looks, errs = [], []
        for i, it in enumerate(items[:6]):
            if isinstance(it, dict) and isinstance(it.get("data"), dict) and "name" not in it:
                it = it["data"]
            clean, es = validate(it)
            pre = f"look {i + 1}: " if len(items) > 1 else ""
            errs += [{"path": (f"[{i}]." if len(items) > 1 else "") + e["path"], "msg": pre + e["msg"]} for e in es]
            if clean:
                looks.append(clean)
        return {"looks": [] if errs else looks, "errors": errs, "notes": [], "kind": "json"}
    low = t.lower()
    notes, look = [], blank_look()
    med = next((k for k, ws in _MEDIUM_WORDS.items() if any(w in low for w in ws)), None)
    if med:
        look["medium"] = med
    else:
        notes.append("No picture medium was recognised: kept 'Engraving / etching'.")
    pal = []
    for h in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", t):
        n = norm_hex(h)
        if n and n not in pal:
            pal.append(n)
    for w in re.findall(r"[a-z]+", low):
        if w in COLOURS and COLOURS[w] not in pal:
            pal.append(COLOURS[w])
    if len(pal) >= 3:
        look["palette"] = pal[:6]
    else:
        notes.append("Fewer than 3 colours were found: kept the default palette.")
    look["lighting"] = "dramatic" if re.search(r"dramatic|chiaroscuro|torch|candle|firelight|harsh|moody", low) else "soft" if re.search(r"soft|even|diffuse|daylight|overcast", low) else look["lighting"]
    look["grain"] = "none" if re.search(r"no (film )?grain|grain.?free|clean", low) else "high" if re.search(r"(heavy|high|strong|rough) (film )?grain|gritty", low) else "low" if "grain" in low else look["grain"]
    look["detail"] = "high" if re.search(r"high detail|highly detailed|intricate|fine detail|detailed", low) else "low" if re.search(r"simple shapes|low detail|minimal", low) else look["detail"]
    av = []
    for m2 in re.finditer(r"(?:avoid|without|never show|no)\s+([a-z][a-z \-]{2,40}?)(?:[.,;\n]|$| and )", low):
        p = m2.group(1).strip()
        if p not in ("grain", "film grain") and p not in av:
            av.append(p)
    if av:
        look["avoid"] = av[:12]
    first = re.split(r"[.\n:;]", t.strip(), 1)[0].strip()
    look["name"] = (first[:40].strip() or "Pasted look") if len(first.split()) <= 6 else "Pasted look"
    look["description"] = re.sub(r"\s+", " ", t)[:240]
    clean, errs = validate(look)
    if not (med or len(pal) >= 3):
        return {"looks": [], "errors": [{"path": "", "msg": "Could not find a picture medium or at least 3 colours in this description. Name a medium (engraving, oil painting, photograph, blueprint...) and 3 to 6 colours, or paste JSON."}], "notes": notes, "kind": "text"}
    return {"looks": [clean] if clean else [], "errors": errs, "notes": notes, "kind": "text"}


def ai_instructions(S, count=1, shared_pre=None):
    """The text 'Copy AI instructions' / 'Ask AI for 3 more' puts on the clipboard: hidden strict-JSON preamble first, then the task with the script topic, the schema docs and an example."""
    from . import schematools as st
    p = (S.project or {}) if S.dir else {}
    paras = [q["text"] for q in (p.get("paragraphs") or [])]
    topic = (p.get("title") or "this video") + ((". Opening of the script: " + " ".join(paras[:2])[:500]) if paras else "")
    pre = pre_mod.texts(S.shared)["strict_json"]
    task = (f"Write {count} picture look{'s' if count != 1 else ''} for a faceless history/engineering YouTube video. Topic and era: {topic}\n"
            + ("Reply with a JSON array of exactly 3 looks that differ clearly from each other (different medium or palette), each using the fields below. " if count == 3 else "Reply with one JSON object using the fields below. ")
            + "Pick a style that suits the era; keep the palette to 3 to 6 hex colours; the avoid list names things the pictures must not contain.")
    body = st.docs_text("look")
    ex = json.dumps([blank_look()] if count == 3 else blank_look(), indent=2, ensure_ascii=False)
    return "\n\n".join([pre, "TASK\n" + task, body, "EXAMPLE\n" + ex])
