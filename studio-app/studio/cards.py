"""Layered title cards (v3-10): the model, the strict validator, the Look-aware starting points, contrast / safe-zone checks and the PNG renderer. Pure: no Gradio, no Session.
The SAME document is drawn by static/card_page.js on a canvas (the editor) and by `render()` here (saved PNG, thumbnail, Render). Both use the same text engine so that they agree:
every character is placed with its own advance (font unit advance at 1000 px / 1000 * size + tracking), no kerning, lines wrap greedily, so no layout engine differs between Pillow and a browser.
Coordinates are PERCENT of the frame (x, y = centre of the layer; w, h = size), sizes are 'px at 1080 on the short side' (scaled by min(W, H) / 1080), so a card keeps its look at 16:9 and 9:16.
Fonts: only the faces that ship with the app (Inter, and Source Serif Pro, SIL OFL 1.1, for history titles) (render_mod.FONTS_DIR). Colours: #rrggbb."""
import json
import math
import os
import re

from PIL import Image, ImageDraw, ImageFont

from . import render as render_mod

VERSION = 1
FACES = {"regular": "Inter-Regular.otf", "bold": "Inter-Bold.otf", "italic": "Inter-Italic.otf", "bolditalic": "Inter-BoldItalic.otf",
         "serif": "SourceSerifPro-Regular.otf", "serifbold": "SourceSerifPro-Bold.otf"}
FACE_LABELS = {"regular": "Inter", "bold": "Inter Bold", "italic": "Inter Italic", "bolditalic": "Inter Bold Italic", "serif": "Source Serif", "serifbold": "Source Serif Bold"}
TYPES = ("background", "text", "image", "shape", "icon")
SHAPES = ("rect", "ellipse", "rule")
ALIGNS = ("left", "center", "right")
ANIM_IN = ("none", "fade", "rise")
MAX_LAYERS = 40
HEX = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
MEDIA_ID = re.compile(r"^m\d+$")
SS = 2                                                                  # supersampling of the PNG renderer
# Where Render draws the AI label (top-left) and the claim tag (top-right): render.tag_png = margin 3.5 % of the short side, height about 2 x 0.55 x 3 % of the height + text. Percent of the frame.
SAFE_ZONES = [{"name": "AI label", "x": 0, "y": 0, "w": 24, "h": 12}, {"name": "Claim tag", "x": 76, "y": 0, "w": 24, "h": 12}]
HERE = os.path.dirname(os.path.abspath(__file__))
DARK = "#171614"


def _load_icons():
    with open(os.path.join(HERE, "cards_icons.json"), encoding="utf-8") as f:
        return json.load(f)["icons"]


ICONS = _load_icons()

# per type: field -> (default, kind, lo, hi) ; kinds: num, int, str, bool, colour, colour?, enum:<a|b>, id
COMMON = {"id": ("", "id", 0, 16), "name": ("", "str", 0, 40), "hidden": (False, "bool", 0, 0), "locked": (False, "bool", 0, 0), "opacity": (100, "num", 0, 100)}
SPEC = {
    "background": {"fill": (DARK, "colour", 0, 0), "border_color": (None, "colour?", 0, 0), "border_w": (0, "num", 0, 40), "inset": (4, "num", 0, 20)},
    "text": {"text": ("", "str", 0, 400), "face": ("bold", "enum", FACES, 0), "size": (46, "num", 8, 300), "color": ("#ebe6dd", "colour", 0, 0), "align": ("center", "enum", ALIGNS, 0),
             "line": (1.15, "num", 0.8, 2.0), "track": (0, "num", -10, 50), "upper": (False, "bool", 0, 0), "shadow": (False, "bool", 0, 0), "fit": (True, "bool", 0, 0),
             "x": (50, "num", -50, 150), "y": (50, "num", -50, 150), "w": (80, "num", 2, 200), "h": (20, "num", 2, 200)},
    "image": {"media_id": ("", "str", 0, 20), "x": (50, "num", -50, 150), "y": (50, "num", -50, 150), "w": (40, "num", 2, 200), "h": (40, "num", 2, 200), "fit": ("cover", "enum", ("cover", "contain"), 0)},
    "shape": {"shape": ("rect", "enum", SHAPES, 0), "fill": ("#d08a5c", "colour?", 0, 0), "stroke": (None, "colour?", 0, 0), "stroke_w": (2, "num", 0, 40), "radius": (0, "num", 0, 200),
              "x": (50, "num", -50, 150), "y": (50, "num", -50, 150), "w": (30, "num", 0.2, 200), "h": (10, "num", 0.1, 200)},
    "icon": {"icon": ("star", "enum", tuple(ICONS), 0), "color": ("#d08a5c", "colour", 0, 0), "size": (80, "num", 8, 600), "x": (50, "num", -50, 150), "y": (50, "num", -50, 150)},
}
ANIM = {"in": ("fade", "enum", ANIM_IN, 0), "ms": (400, "num", 0, 3000), "hold": (4, "num", 0, 30)}


def norm_colour(s):
    if isinstance(s, str) and HEX.match(s):
        s = s.lower()
        return "#" + "".join(c * 2 for c in s[1:]) if len(s) == 4 else s
    return None


def rgb(h):
    h = norm_colour(h) or "#000000"
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def lum(h):
    c = [v / 255 for v in rgb(h)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ------------------------------------------------------------------ validation
def _field(d, k, spec, path, errs, out):
    dflt, kind, lo, hi = spec
    if k not in d:
        out[k] = dflt
        return
    v = d[k]
    if kind in ("colour", "colour?"):
        if v is None and kind == "colour?":
            out[k] = None
        elif norm_colour(v):
            out[k] = norm_colour(v)
        else:
            errs.append({"path": path + k, "msg": f"{json.dumps(v)[:30]} is not a colour like #d08a5c"})
            out[k] = dflt
    elif kind == "num":
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or abs(v) == float("inf"):
            errs.append({"path": path + k, "msg": "must be a number"})
            out[k] = dflt
        elif v < lo or v > hi:
            errs.append({"path": path + k, "msg": f"must be between {lo} and {hi}"})
            out[k] = min(max(v, lo), hi) if isinstance(v, (int, float)) and v == v else dflt
        else:
            out[k] = round(float(v), 2) if not float(v).is_integer() else int(v)
    elif kind == "bool":
        if isinstance(v, bool):
            out[k] = v
        else:
            errs.append({"path": path + k, "msg": "must be true or false"})
            out[k] = dflt
    elif kind == "enum":
        if v in lo:
            out[k] = v
        else:
            errs.append({"path": path + k, "msg": "must be one of " + ", ".join(lo)})
            out[k] = dflt
    elif kind == "id":
        out[k] = v if isinstance(v, str) and re.match(r"^[A-Za-z0-9_-]{1,16}$", v) else ""
        if v and not out[k]:
            errs.append({"path": path + k, "msg": "an id is 1-16 letters, digits, - or _"})
    else:                                                               # str
        if isinstance(v, str) and len(v) <= hi:
            out[k] = v
        else:
            errs.append({"path": path + k, "msg": "must be text" + (f" of at most {hi} characters" if isinstance(v, str) else "")})
            out[k] = v[:hi] if isinstance(v, str) else dflt


def blank_layer(typ, **kw):
    d = {"type": typ}
    for k, (dflt, *_r) in {**COMMON, **SPEC[typ]}.items():
        d[k] = dflt
    d.update(kw)
    return d


def validate(doc, strict=True, media_ids=None):
    """-> (clean doc or None, errors [{path, msg}], notes [str]). strict: None when anything is wrong (the canvas then stays as it was). Not strict: the best effort, used when reading saved files.
    A missing background is added (note). media_ids: the ids that exist in the video (a missing one is a warning on the layer, not an error: the card stays editable)."""
    errs, notes = [], []
    if not isinstance(doc, dict):
        return None, [{"path": "", "msg": "a card is a JSON object like {\"layers\": [...]}"}], notes
    for k in doc:
        if k not in ("v", "name", "layers", "animation", "style"):
            errs.append({"path": k, "msg": "unknown field"})
    if doc.get("v", VERSION) != VERSION:
        errs.append({"path": "v", "msg": f"this app reads card format {VERSION}"})
    name = doc.get("name", "")
    if not isinstance(name, str) or len(name) > 60:
        errs.append({"path": "name", "msg": "a name is text of at most 60 characters"})
        name = ""
    layers_in = doc.get("layers")
    if not isinstance(layers_in, list) or not layers_in:
        errs.append({"path": "layers", "msg": "a card needs a list of layers"})
        layers_in = []
    if len(layers_in) > MAX_LAYERS:
        errs.append({"path": "layers", "msg": f"at most {MAX_LAYERS} layers"})
        layers_in = layers_in[:MAX_LAYERS]
    out, seen = [], set()
    for i, L in enumerate(layers_in):
        p = f"layers[{i}]."
        if not isinstance(L, dict) or L.get("type") not in TYPES:
            errs.append({"path": f"layers[{i}]", "msg": "each layer is an object with type " + ", ".join(TYPES)})
            continue
        t = L["type"]
        o = {"type": t}
        for k in L:
            if k != "type" and k not in COMMON and k not in SPEC[t]:
                errs.append({"path": p + k, "msg": f"unknown field for a {t} layer"})
        for k, s in {**COMMON, **SPEC[t]}.items():
            _field(L, k, s, p, errs, o)
        if t == "background" and i != 0:
            errs.append({"path": f"layers[{i}]", "msg": "the background is always the first layer, and there is one"})
            continue
        if t == "image" and o["media_id"] and not MEDIA_ID.match(o["media_id"]):
            errs.append({"path": p + "media_id", "msg": "an image layer takes a media id like m3 (a picture added to this video)"})
        if t == "image" and not o["media_id"]:
            errs.append({"path": p + "media_id", "msg": "pick a picture for this image layer"})
        if not o["id"] or o["id"] in seen:
            n = 1
            while f"l{n}" in seen or any(f"l{n}" == (x.get("id") if isinstance(x, dict) else None) for x in layers_in[i + 1:]):
                n += 1
            o["id"] = f"l{n}"
        seen.add(o["id"])
        out.append(o)
    if not out or out[0]["type"] != "background":
        bg = blank_layer("background", id="bg")
        n = 1
        while bg["id"] in seen:
            bg["id"] = f"bg{n}"
            n += 1
        out.insert(0, bg)
        notes.append("There was no background layer: a dark one was added.")
    anim_in = doc.get("animation", {})
    an = {}
    if not isinstance(anim_in, dict):
        errs.append({"path": "animation", "msg": "animation is an object like {\"in\": \"fade\", \"ms\": 400, \"hold\": 4}"})
        anim_in = {}
    for k in anim_in:
        if k not in ANIM:
            errs.append({"path": "animation." + k, "msg": "unknown field"})
    for k, s in ANIM.items():
        _field(anim_in, k, s, "animation.", errs, an)
    style = doc.get("style", "")
    if not isinstance(style, str) or len(style) > 80:
        errs.append({"path": "style", "msg": "style is the id of a saved card style"})
        style = ""
    clean = {"v": VERSION, "name": name, "style": style, "layers": out, "animation": an}
    if errs and strict:
        return None, errs, notes
    return clean, errs, notes


def missing_media(doc, media_ids):
    """[layer ids] of image layers whose picture is not in the video any more (shown as a placeholder; the card cannot count as done)."""
    return [L["id"] for L in doc["layers"] if L["type"] == "image" and L["media_id"] not in media_ids]


def media_ids(doc):
    return sorted({L["media_id"] for L in doc["layers"] if L["type"] == "image" and L["media_id"]})


def blank():
    return validate({"layers": [{"type": "background"}]})[0]


def title_text(doc):
    """(title, text) for the old two-field card record: the first two non-empty text layers."""
    ts = [L["text"].strip() for L in doc["layers"] if L["type"] == "text" and L["text"].strip() and not L["hidden"]]
    return (ts[0] if ts else "Card")[:60], (ts[1] if len(ts) > 1 else "")[:120]


def from_title_text(title, text=""):
    """A legacy title card (title + small line) as a layered card: the old look, now editable."""
    L = [{"type": "background"}, {"type": "text", "id": "title", "name": "Title", "text": title, "size": 97, "y": 46, "w": 90, "h": 16, "color": "#ebe6dd"}]
    if text:
        L.append({"type": "text", "id": "sub", "name": "Subtitle", "text": text, "face": "regular", "size": 43, "y": 60, "w": 90, "h": 8, "color": "#d08a5c"})
    return validate({"layers": L})[0]


# ------------------------------------------------------------------ starting points (the Look's palette)
def palette_roles(palette):
    """-> (dark, light, accent) from a look palette: darkest and lightest colours, the most saturated of the rest."""
    pal = [norm_colour(c) for c in (palette or []) if norm_colour(c)] or ["#3a3228", "#d9c8a8", "#b5895b"]
    s = sorted(pal, key=lum)
    dark, light = s[0], s[-1]
    rest = [c for c in pal if c not in (dark, light)] or [light]
    sat = lambda c: (max(rgb(c)) - min(rgb(c)))
    accent = max(rest, key=sat)
    if ratio(dark, light) < 4.5:                                         # a washed-out palette: keep the card readable
        dark, light = "#171614", "#ebe6dd"
    return dark, light, accent


def starting_point(kind, palette=None, text=None):
    dark, light, accent = palette_roles(palette)
    bg = {"type": "background", "id": "bg", "name": "Background", "fill": dark}
    T = lambda **k: {"type": "text", **k}
    if kind == "quote":
        ls = [bg, {"type": "icon", "id": "mark", "name": "Quote marks", "icon": "quote", "color": accent, "size": 120, "y": 26}, T(id="quote", name="Quote", text=text or "A short line worth reading aloud.", face="italic", size=54, color=light, y=50, w=76, h=30),
              T(id="by", name="Source", text="Author, year", face="regular", size=26, color=accent, y=76, w=60, h=7)]
    elif kind == "chapter":
        ls = [bg, T(id="n", name="Chapter number", text="II", face="bold", size=150, color=accent, y=38, w=40, h=26), {"type": "shape", "id": "rule", "name": "Rule", "shape": "rule", "fill": accent, "y": 56, "w": 12, "h": 0.5},
              T(id="title", name="Chapter title", text=text or "The Water Arrives", face="serifbold", size=62, color=light, y=68, w=80, h=14)]
    elif kind == "fact":
        ls = [bg, T(id="num", name="Figure", text="45 km", face="bold", size=170, color=accent, y=40, w=80, h=30), T(id="cap", name="Caption", text=text or "length of the longest channel", face="regular", size=36, color=light, y=66, w=70, h=12)]
    else:
        ls = [bg, T(id="title", name="Title", text=text or "The Inverted Siphon", face="serifbold", size=88, color=light, y=45, w=84, h=22), {"type": "shape", "id": "rule", "name": "Rule", "shape": "rule", "fill": accent, "y": 58, "w": 14, "h": 0.5},
              T(id="sub", name="Subtitle", text="Pressure pushes water back up", face="regular", size=36, color=accent, y=65, w=70, h=9)]
    return validate({"layers": ls})[0]


# ------------------------------------------------------------------ checks
def _under(doc, L):
    """The colour a text layer sits on: the top-most visible filled shape under its centre, else the background."""
    col = doc["layers"][0]["fill"]
    for M in doc["layers"][1:]:
        if M is L:
            break
        if M["type"] == "shape" and not M["hidden"] and M["fill"] and M["opacity"] >= 60 and M["shape"] != "rule":
            if abs(L["x"] - M["x"]) <= M["w"] / 2 and abs(L["y"] - M["y"]) <= M["h"] / 2:
                col = M["fill"]
    return col


def warnings(doc, media_ids_present=None):
    """[{layer, kind, msg}]: hard-to-read text (contrast below 3:1, the limit WCAG gives for large text), text in a corner Render writes the AI label / claim tag in, missing pictures, nothing visible."""
    out = []
    for L in doc["layers"]:
        if L["hidden"]:
            continue
        nm = L["name"] or L["type"]
        if L["type"] == "text" and L["text"].strip():
            r = ratio(L["color"], _under(doc, L))
            if r < 3 or L["opacity"] < 40:
                out.append({"layer": L["id"], "kind": "contrast", "msg": f"{nm}: hard to read ({r:.1f}:1; aim for 3:1 or more)" if r < 3 else f"{nm}: very faint"})
        if L["type"] in ("text", "image"):
            w, h = L["w"], L["h"]
            if L["y"] - h / 2 < 12 and (L["x"] - w / 2 < 24 or L["x"] + w / 2 > 76):
                out.append({"layer": L["id"], "kind": "zone", "msg": f"{nm}: reaches a top corner where Render may draw the AI label or claim tag"})
        if L["type"] == "image" and media_ids_present is not None and L["media_id"] not in media_ids_present:
            out.append({"layer": L["id"], "kind": "missing", "msg": f"{nm}: the picture is no longer in this video"})
    if not any(not L["hidden"] and L["type"] in ("text", "image", "icon", "shape") for L in doc["layers"]):
        out.append({"layer": "", "kind": "empty", "msg": "Nothing is visible on this card"})
    return out


# ------------------------------------------------------------------ the text engine (mirrored in card_page.js)
_fonts, _adv = {}, {}


def font(face, px):
    k = (face, round(px * 8) / 8)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(os.path.join(render_mod.FONTS_DIR, FACES[face]), max(round(px), 1), layout_engine=ImageFont.Layout.BASIC)
    return _fonts[k]


def adv(face, ch):
    """Advance of one character in em (font units at 1000 px / 1000): the same number the browser's measureText gives at 1000 px."""
    k = (face, ch)
    if k not in _adv:
        _adv[k] = font(face, 1000).getlength(ch) / 1000
    return _adv[k]


def width_of(face, s, size, track):
    return sum(adv(face, c) * size + track * size / 100 for c in s) - (track * size / 100 if s else 0)


def wrap(face, text, size, track, box_w):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split(" "):
            t = word if not cur else cur + " " + word
            if cur and width_of(face, t, size, track) > box_w:
                lines.append(cur)
                cur = word
            else:
                cur = t
        lines.append(cur)
    return lines


def layout_text(L, W, H):
    """-> (size_px, lines, line_h, ascent, descent) in frame pixels (no supersampling). Auto-fit shrinks the size by 4 % steps until the lines fit the box (or 8 px)."""
    unit = min(W, H) / 1080
    size = L["size"] * unit
    txt = L["text"].upper() if L["upper"] else L["text"]
    bw, bh = L["w"] / 100 * W, L["h"] / 100 * H
    while True:
        lines = wrap(L["face"], txt, size, L["track"], bw)
        fits = len(lines) * size * L["line"] <= bh + 0.5 and max((width_of(L["face"], s, size, L["track"]) for s in lines), default=0) <= bw + 0.5
        if not L["fit"] or fits or size <= 8 * unit:
            break
        size *= 0.96
    f = font(L["face"], 1000)
    asc, desc = (m / 1000 * size for m in f.getmetrics())
    return size, lines, size * L["line"], asc, desc


def _anim(doc, t):
    """(alpha 0..1, dy in % of the height) of the whole card at time t seconds (None = finished)."""
    a = doc["animation"]
    if t is None or a["in"] == "none" or a["ms"] <= 0:
        return 1.0, 0.0
    p = min(max(t * 1000 / a["ms"], 0.0), 1.0)
    e = p * p * (3 - 2 * p)
    return (e, 0.0) if a["in"] == "fade" else (e, (1 - e) * 4)


# ------------------------------------------------------------------ the PNG renderer
def _layer_img(W, H):
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def _fit_box(im, bw, bh, mode):
    iw, ih = im.size
    k = max(bw / iw, bh / ih) if mode == "cover" else min(bw / iw, bh / ih)
    return im.resize((max(1, round(iw * k)), max(1, round(ih * k))), Image.LANCZOS)


def render(doc, W, H, t=None, media_paths=None):
    """The card as a PIL RGB image at W x H. t = seconds into the animation (None = the finished card). media_paths = {media id: file path} for image layers
    (a missing one draws a hatched placeholder, so a card never silently loses a picture)."""
    S, unit = SS, min(W, H) / 1080
    w, h = W * S, H * S
    alpha, dy = _anim(doc, t)
    base = Image.new("RGBA", (w, h), rgb(doc["layers"][0]["fill"]) + (255,))
    bgL = doc["layers"][0]
    if bgL["border_color"] and bgL["border_w"] > 0:
        d = ImageDraw.Draw(base)
        ins = bgL["inset"] / 100 * min(W, H) * S
        d.rectangle((ins, ins, w - 1 - ins, h - 1 - ins), outline=rgb(bgL["border_color"]), width=max(1, round(bgL["border_w"] * unit * S)))
    for L in doc["layers"][1:]:
        if L["hidden"] or L["opacity"] <= 0:
            continue
        im = _layer_img(w, h)
        d = ImageDraw.Draw(im)
        cx, cy = L["x"] / 100 * w, (L["y"] + dy) / 100 * h
        ty = L["type"]
        if ty == "text":
            size, lines, lh, asc, desc = layout_text(L, W, H)
            size, lh, asc, desc = size * S, lh * S, asc * S, desc * S
            bw = L["w"] / 100 * w
            top = cy - len(lines) * lh / 2
            col = rgb(L["color"])
            for pass_ in ((("shadow",) if L["shadow"] else ()) + ("main",)):
                off = size * 0.05 if pass_ == "shadow" else 0
                for i, line in enumerate(lines):
                    lw = width_of(L["face"], line, size, L["track"])
                    x = cx - bw / 2 if L["align"] == "left" else cx + bw / 2 - lw if L["align"] == "right" else cx - lw / 2
                    base_y = top + i * lh + lh / 2 + (asc - desc) / 2
                    f = font(L["face"], size)
                    fill = (0, 0, 0, 115) if pass_ == "shadow" else col + (255,)
                    for ch in line:
                        if ch != " ":
                            d.text((x + off, base_y + off), ch, font=f, fill=fill, anchor="ls")
                        x += adv(L["face"], ch) * size + L["track"] * size / 100
        elif ty == "shape":
            bw, bh = L["w"] / 100 * w, L["h"] / 100 * h
            box = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
            fill = rgb(L["fill"]) + (255,) if L["fill"] else None
            line = rgb(L["stroke"]) + (255,) if L["stroke"] else None
            sw = round(L["stroke_w"] * unit * S) if line else 0
            if L["shape"] == "ellipse":
                d.ellipse(box, fill=fill, outline=line, width=sw)
            else:
                r = min(L["radius"] * unit * S, bw / 2, bh / 2) if L["shape"] == "rect" else 0
                (d.rounded_rectangle if r > 0 else d.rectangle)(box, **({"radius": r} if r > 0 else {}), fill=fill, outline=line, width=sw)
        elif ty == "icon":
            sz = L["size"] * unit * S
            col = rgb(L["color"]) + (255,)
            pt = lambda p: (cx - sz / 2 + p[0] / 100 * sz, cy - sz / 2 + p[1] / 100 * sz)
            for it in ICONS[L["icon"]]["items"]:
                if "poly" in it:
                    d.polygon([pt(p) for p in it["poly"]], fill=col)
                elif "circle" in it:
                    x0, y0 = pt(it["circle"][:2])
                    r = it["circle"][2] / 100 * sz
                    d.ellipse((x0 - r, y0 - r, x0 + r, y0 + r), fill=col)
                elif "ring" in it:
                    x0, y0 = pt(it["ring"][:2])
                    r = it["ring"][2] / 100 * sz
                    d.ellipse((x0 - r, y0 - r, x0 + r, y0 + r), outline=col, width=max(1, round(it["ring"][3] / 100 * sz)))
        elif ty == "image":
            bw, bh = round(L["w"] / 100 * w), round(L["h"] / 100 * h)
            path = (media_paths or {}).get(L["media_id"])
            src = None
            if path and os.path.exists(path):
                try:
                    src = Image.open(path)
                    src.load()
                    src = src.convert("RGBA")
                except Exception:
                    src = None
            if src is None:                                              # placeholder: hatched grey box
                src = Image.new("RGBA", (max(bw, 1), max(bh, 1)), (60, 58, 54, 255))
                sd = ImageDraw.Draw(src)
                for k in range(-bh, bw, 24 * S):
                    sd.line((k, bh, k + bh, 0), fill=(110, 104, 96, 255), width=2 * S)
                L = {**L, "fit": "cover"}
            fi = _fit_box(src, bw, bh, L["fit"])
            if L["fit"] == "cover":
                l, tp = (fi.width - bw) // 2, (fi.height - bh) // 2
                fi = fi.crop((l, tp, l + bw, tp + bh))
            im.paste(fi, (round(cx - fi.width / 2), round(cy - fi.height / 2)), fi)
        k = L["opacity"] / 100 * alpha if ty != "background" else 1
        if k < 1:
            a = im.getchannel("A").point(lambda v: round(v * k))
            im.putalpha(a)
        base.alpha_composite(im)
    out = base.convert("RGB").resize((W, H), Image.LANCZOS)
    return out


def schema_text():
    """Plain-text reference of the card JSON (what 'Copy AI instructions' gives, with the video topic added by the caller)."""
    lines = ["CARD JSON (format 1). Reply with ONE JSON object, nothing else.", "{ \"layers\": [ ...layer objects, first one is the background... ], \"animation\": {\"in\": \"fade\", \"ms\": 400, \"hold\": 4} }",
             "Positions are PERCENT of the frame: x, y = the CENTRE of the layer, w, h = its size. Sizes (size, stroke_w, radius) are pixels on a 1080 px short side.",
             f"Fonts (only these ship with the app): face = {', '.join(FACES)} (all Inter). Colours are #rrggbb. At most {MAX_LAYERS} layers. Unknown fields are refused.", "Layer types and fields (default in brackets):"]
    for t in TYPES:
        fs = {**COMMON, **SPEC[t]}
        lines.append(f"- {t}: " + ", ".join(f"{k}" + (f" [{json.dumps(v[0])}]" if v[0] not in ("", None) else "") + (f" one of {'/'.join(v[2])}" if v[1] == "enum" else f" {v[2]}..{v[3]}" if v[1] == "num" else "") for k, v in fs.items() if k not in ("id", "name")))
    lines += ["background: always the first layer; fill = colour; border_color/border_w/inset draw an optional frame line.", "shape: shape = rect, ellipse or rule (a thin line: use a small h like 0.5). image: media_id of a picture already added to the video (the app gives the ids).",
              "icon: icon = " + ", ".join(ICONS) + ". animation.in = " + ", ".join(ANIM_IN) + " (ms = length, hold = seconds the card stays).", "Keep text short (a title 2-6 words). Make sure text colour and its background differ strongly."]
    return "\n".join(lines)
