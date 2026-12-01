"""Honest generated visuals for shots where no real picture exists: animated schematics and text cards, drawn in code (no AI imagery).
Kinds: 'siphon' (inverted-siphon cross-section, schematic only), 'slope' (channel falling gently, not to scale), 'text_card' (title + small text).
Each draws a frame for shot progress p in 0..1; the animation completes by p = 0.75 and then holds, so a long shot is never a moving blur.
Schematics carry a '(schematic)' / 'not to scale' label so they cannot be mistaken for a historical record.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import render

SS = 2
PARCH, GROUND, GROUND_LINE, WATER, INK, DARK = (244, 239, 228), (185, 160, 122), (107, 90, 58), (46, 134, 200), (40, 36, 30), (23, 22, 20)
_fonts = {}


def _font(size, bold=True):
    k = (int(size), bold)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(os.path.join(render.FONTS_DIR, "Inter-Bold.otf" if bold else "Inter-Regular.otf"), max(int(size), 8))
    return _fonts[k]


def _ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def _anim(p):
    return min(max(p / 0.75, 0.0), 1.0)


def _ground(x):
    return 38 - 30 * math.exp(-((x - 50) / 17) ** 2)


def _siphon(g, W, H, u, phase, title, ts=1.0):
    sc = H / 1080 * SS
    w, h = W * SS, H * SS
    img = Image.new("RGB", (w, h), PARCH)
    d = ImageDraw.Draw(img)
    X = lambda x: 0.03 * w + x / 100 * 0.94 * w
    Y = lambda y: h - (0.05 * h + y / 60 * 0.9 * h)
    xs = [i * 100 / 400 for i in range(401)]
    d.polygon([(X(0), Y(0))] + [(X(x), Y(_ground(x))) for x in xs] + [(X(100), Y(0))], fill=GROUND)
    d.line([(X(x), Y(_ground(x))) for x in xs], fill=GROUND_LINE, width=int(3 * sc), joint="curve")
    px = [x for x in xs if 18 < x < 82]
    pipe = [(X(x), Y(_ground(x) + 1.2)) for x in px]
    d.line(pipe, fill=(68, 68, 68), width=int(24 * sc), joint="curve")
    d.line(pipe, fill=PARCH, width=int(16 * sc), joint="curve")
    fill = 1.0 if phase == "rise" else min(u / (0.6 if phase == "all" else 1.0), 1.0)
    rise = 0.0 if phase == "fill" else (_ease(u) if phase == "rise" else _ease((u - 0.6) / 0.4))
    seg = [0.0]
    for a, b in zip(pipe, pipe[1:]):
        seg.append(seg[-1] + math.dist(a, b))
    n = int(np.searchsorted(seg, fill * seg[-1])) if fill > 0 else 0
    if n > 1:
        d.line(pipe[:n], fill=WATER, width=int(16 * sc), joint="curve")
    d.line([(X(9), Y(_ground(18) + 1.2)), (X(9), Y(44))], fill=WATER, width=int(10 * sc))
    d.line([(X(9), Y(_ground(18) + 1.2)), pipe[0]], fill=WATER, width=int(10 * sc))              # inlet basin feeds the pipe
    if fill >= 0.999:
        top = _ground(82) + 1.2 + rise * (44 - (_ground(82) + 1.2))
        d.line([pipe[-1], (X(91), Y(_ground(82) + 1.2))], fill=WATER, width=int(10 * sc))
        d.line([(X(91), Y(_ground(82) + 1.2)), (X(91), Y(top))], fill=WATER, width=int(10 * sc))
    if phase != "fill" and rise > 0.3:
        for xx in range(0, 100, 4):
            d.line([(X(xx * 0.9 + 1), Y(44)), (X(xx * 0.9 + 3), Y(44))], fill=(31, 111, 178), width=int(2.5 * sc))
    f, fb = _font(26 * sc * ts, False), _font(32 * sc * ts)
    d.text((X(9), Y(55)), "inlet", font=f, fill=INK, anchor="mm")
    d.text((X(91), Y(55)), "outlet", font=f, fill=INK, anchor="mm")
    d.text((X(50), Y(56.5)), title or "inverted siphon (schematic)", font=fb, fill=INK, anchor="mm")
    return img.resize((W, H), Image.LANCZOS)


def _slope(g, W, H, u, title, ts=1.0):
    sc = H / 1080 * SS
    w, h = W * SS, H * SS
    img = Image.new("RGB", (w, h), PARCH)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0.40 * h, w, h), fill=GROUND)
    d.line([(0, 0.40 * h), (w, 0.40 * h)], fill=GROUND_LINE, width=int(3 * sc))
    x0, x1, y0, drop = 0.06 * w, 0.94 * w, 0.52 * h, 0.07 * h          # channel falls `drop` over its length (exaggerated, labelled not to scale)
    top = [(x0, y0), (x1, y0 + drop)]
    for off, col, wd in ((0, (68, 68, 68), 34), (0, GROUND, 24)):
        d.line([(top[0][0], top[0][1] + off), (top[1][0], top[1][1] + off)], fill=col, width=int(wd * sc))
    reach = x0 + (x1 - x0) * u
    yy = lambda x: y0 + drop * (x - x0) / (x1 - x0)
    d.line([(x0, yy(x0)), (reach, yy(reach))], fill=WATER, width=int(14 * sc))
    for xx in range(int(x0), int(x1), int(28 * sc)):                    # dashed level line from the inlet height
        d.line([(xx, y0 - 34 * sc), (xx + 14 * sc, y0 - 34 * sc)], fill=(31, 111, 178), width=int(2.5 * sc))
    d.text((x0, y0 - 62 * sc), "level", font=_font(24 * sc * ts, False), fill=INK, anchor="lm")
    d.text((w / 2, 0.16 * h), title or "underground channel: a gentle, constant slope", font=_font(34 * sc * ts), fill=INK, anchor="mm")
    d.text((w / 2, 0.25 * h), "schematic, not to scale; the fall is exaggerated", font=_font(24 * sc * ts, False), fill=(90, 80, 66), anchor="mm")
    return img.resize((W, H), Image.LANCZOS)


def _card(g, W, H, p, title, text):
    img = Image.new("RGB", (W, H), DARK)
    d = ImageDraw.Draw(img)
    a = _ease(p / 0.25)
    col = lambda c: tuple(int(DARK[i] + (c[i] - DARK[i]) * a) for i in range(3))
    def fit(txt, size, bold):                                           # shrink until the line fits 90% of the width (long titles used to run off the frame)
        while size > 12 and d.textlength(txt, font=_font(size, bold)) > 0.9 * W:
            size *= 0.9
        return _font(size, bold)
    d.text((W / 2, H * 0.46), title, font=fit(title, H * 0.09, True), fill=col((235, 230, 221)), anchor="mm")
    if text:
        d.text((W / 2, H * 0.60), text, font=fit(text, H * 0.04, False), fill=col((208, 138, 92)), anchor="mm")
    return img


def frame(gen, p, W, H, ts=1.0):
    """gen: dict from spec.Generated. p: shot progress 0..1. Diagrams are drawn 16:9; in a vertical frame they sit centred on the same parchment colour."""
    if H > W and gen["kind"] != "text_card":
        inner = frame(gen, p, W, int(W * 9 / 16) // 2 * 2, ts=1.7)               # bigger text: a phone screen is small
        canvas = Image.new("RGB", (W, H), PARCH)
        canvas.paste(inner, (0, (H - inner.height) // 2))
        return canvas
    u = _anim(p)
    if gen["kind"] == "siphon":
        return _siphon(gen, W, H, u, gen.get("phase", "all"), gen.get("title", ""), ts)
    if gen["kind"] == "slope":
        return _slope(gen, W, H, _ease(u), gen.get("title", ""), ts)
    return _card(gen, W, H, p, gen.get("title", ""), gen.get("text", ""))


def render_clip(seg, W, H, fps, out, ffmpeg="ffmpeg", cancel=None):
    frames = max(1, round(seg.end * fps) - round(seg.start * fps))
    anim_end = 0.25 if seg.generated["kind"] == "text_card" else 0.75     # after this the picture no longer changes: draw it once, repeat the bytes

    def raw_frames():
        held = None
        for f in range(frames):
            pr = f / max(frames - 1, 1)
            if pr >= anim_end and held is not None:
                yield held
                continue
            raw = frame(seg.generated, pr, W, H).tobytes()
            if pr >= anim_end:
                held = raw
            yield raw
    return render.pipe_frames(out, W, H, fps, raw_frames(), 14, cancel, ffmpeg)
