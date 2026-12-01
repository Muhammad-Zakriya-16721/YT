"""Frame renderer for shots that carry annotations (box, ellipse, arrow, highlight, spotlight, check, cross, label, number).

Why not ffmpeg filters: the cues must stay glued to the picture while it zooms and pans, and must animate (stroke on, fade, pop).
So the camera (the same push/pull/pan/none as render.py) and the drawing are computed together per frame in Pillow, and the shot is
written as a short clip that render.py then treats like any other shot. Only annotated shots take this slower path.
Rules applied are in spec.Annotation and the research notes (annotation_research.md): colour-blind-safe palette, dark casing for contrast on
archival images, 6-7 px strokes at 1080p, 0.35 s draw-on, 0.3 s fade-out. Most numbers are judgement, not measured effects.
"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from . import render, spec

SS = 2                      # overlay supersampling for smooth lines
IN_S, OUT_S = 0.45, 0.30    # draw-on and fade-out seconds (research: draw-on 400-600 ms, fade 250-400 ms; judgement values)
_FONT = os.path.join(render.FONTS_DIR, "Inter-Bold.otf")


def _rgb(c):
    c = spec.PALETTE.get(c, c).lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def camera(region, motion, p):
    """Visible box (x0, y0, x1, y1) in source pixels at progress p (0..1). Same moves as render._motion."""
    rx, ry, rw, rh = region
    z = {"push": 1 + 0.12 * p, "pull": 1.12 - 0.12 * p, "pan": 1.1}.get(motion, 1.0)
    w, h = rw / z, rh / z
    x0 = rx + (rw - w) * p if motion == "pan" else rx + (rw - w) / 2
    y0 = ry + (rh - h) / 2
    return x0, y0, x0 + w, y0 + h


def _partial(points, frac):
    """First `frac` of the length of a polyline."""
    if frac >= 0.999:
        return points
    segs = [math.dist(a, b) for a, b in zip(points, points[1:])]
    goal, out = sum(segs) * max(frac, 0.0), [points[0]]
    for (a, b), L in zip(zip(points, points[1:]), segs):
        if goal >= L:
            out.append(b)
            goal -= L
        else:
            t = goal / L if L else 0
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            break
    return out


def _stroke(d, pts, rgb, width, alpha):
    if len(pts) < 2:
        return
    a = int(255 * alpha)
    d.line(pts, fill=(15, 15, 15, int(a * 0.75)), width=int(width * 1.45), joint="curve")         # dark casing: 45% of the stroke, so it scales with resolution
    d.line(pts, fill=rgb + (a,), width=int(width), joint="curve")
    for p in (pts[0], pts[-1]):
        r = width / 2
        d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=rgb + (a,))


def draw_cues(frame, anns, t, to_px, W, H, font_cache={}):
    """Draws every visible annotation on frame (RGB PIL image) at absolute shot time t. to_px(fx, fy) -> output pixel."""
    ss = 2 if W < 2200 else 1                                  # supersample the overlay for smooth lines; 1x at 1440p (cost grows with pixels)
    vis = [a for a in anns if a["t0"] <= t < a["t1"] + 1e-6]
    if not vis:
        return frame
    sc = H / 1080
    lw = 6.5 * sc * ss
    for a in vis:                                          # spotlights first: they dim the frame, other cues sit on top
        if a["kind"] != "spotlight":
            continue
        k = min((t - a["t0"]) / IN_S, 1.0)
        fade = min((a["t1"] - t) / OUT_S, 1.0)
        x0, y0 = to_px(a["x"], a["y"]); x1, y1 = to_px(a["x"] + a["w"], a["y"] + a["h"])
        mask = Image.new("L", (W, H), int(255 * 0.62 * _ease(k) * max(fade, 0)))
        ImageDraw.Draw(mask).rounded_rectangle((x0, y0, x1, y1), radius=int(14 * sc), fill=0)
        mask = mask.filter(ImageFilter.GaussianBlur(10 * sc))
        frame = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), frame, mask)
    ov = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for a in vis:
        if a["kind"] == "spotlight":
            continue
        rgb = _rgb(a["color"])
        k = _ease((t - a["t0"]) / IN_S)
        fade = max(min((a["t1"] - t) / OUT_S, 1.0), 0.0)
        alpha = fade * (k if a["anim"] != "draw" else 1.0)
        frac = k if a["anim"] == "draw" else 1.0
        P = lambda fx, fy: tuple(v * ss for v in to_px(fx, fy))
        kind = a["kind"]
        if kind in ("box", "ellipse", "highlight"):
            (x0, y0), (x1, y1) = P(a["x"], a["y"]), P(a["x"] + a["w"], a["y"] + a["h"])
            if a["anim"] == "pop":
                cx, cy, s = (x0 + x1) / 2, (y0 + y1) / 2, 0.85 + 0.15 * k
                x0, x1, y0, y1 = cx + (x0 - cx) * s, cx + (x1 - cx) * s, cy + (y0 - cy) * s, cy + (y1 - cy) * s
            if kind == "box":
                _stroke(d, _partial([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], frac), rgb, lw, alpha)
            elif kind == "ellipse":
                cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 * 1.08, (y1 - y0) / 2 * 1.08
                pts = [(cx + rx * math.cos(-math.pi / 2 + 2 * math.pi * i / 90), cy + ry * math.sin(-math.pi / 2 + 2 * math.pi * i / 90)) for i in range(91)]
                _stroke(d, _partial(pts, frac), rgb, lw, alpha)
            else:                                           # highlight: translucent marker that wipes in left to right
                d.rectangle((x0, y0, x0 + (x1 - x0) * frac, y1), fill=rgb + (int(255 * 0.38 * alpha),))
        elif kind == "arrow":
            (x0, y0), (x1, y1) = P(a["x"], a["y"]), P(a["x2"], a["y2"])
            ex, ey = x0 + (x1 - x0) * frac, y0 + (y1 - y0) * frac
            _stroke(d, [(x0, y0), (ex, ey)], rgb, lw, alpha)
            if frac > 0.7:
                ang, hl = math.atan2(y1 - y0, x1 - x0), 26 * sc * ss * min((frac - 0.7) / 0.3, 1)
                head = [(ex, ey), (ex - hl * math.cos(ang - 0.45), ey - hl * math.sin(ang - 0.45)), (ex - hl * math.cos(ang + 0.45), ey - hl * math.sin(ang + 0.45))]
                d.polygon(head, fill=rgb + (int(255 * alpha),), outline=(15, 15, 15, int(190 * alpha)))
        elif kind in ("check", "cross", "number"):
            cx, cy = P(a["x"], a["y"])
            s = 0.055 * W * ss * (0.8 + 0.2 * k if a["anim"] == "pop" else 1.0)
            if kind == "check":
                _stroke(d, _partial([(cx - 0.5 * s, cy), (cx - 0.15 * s, cy + 0.4 * s), (cx + 0.55 * s, cy - 0.45 * s)], frac), rgb, lw * 1.4, alpha)
            elif kind == "cross":
                _stroke(d, _partial([(cx - 0.4 * s, cy - 0.4 * s), (cx + 0.4 * s, cy + 0.4 * s)], min(frac * 2, 1)), rgb, lw * 1.4, alpha)
                if frac > 0.5:
                    _stroke(d, _partial([(cx + 0.4 * s, cy - 0.4 * s), (cx - 0.4 * s, cy + 0.4 * s)], (frac - 0.5) * 2), rgb, lw * 1.4, alpha)
            else:
                r = s * 0.5
                d.ellipse((cx - r - 3 * ss, cy - r - 3 * ss, cx + r + 3 * ss, cy + r + 3 * ss), fill=(15, 15, 15, int(190 * alpha)))
                d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=rgb + (int(255 * alpha),))
                f = _font(int(r * 1.15), font_cache)
                d.text((cx, cy), str(a["n"]), font=f, fill=(15, 15, 15, int(255 * alpha)), anchor="mm")
        elif kind == "label":
            cx, cy = P(a["x"], a["y"])
            size, txt = 60 * sc * ss, a["text"]                # research rulebook: label text about 64 px at 1080p, min 56, for phone screens
            vertical = H > W
            for _ in range(6):                                   # fit inside the frame: wrap to two lines first, then shrink
                f = _font(int(size), font_cache)
                lines = [txt]
                if d.textlength(txt, font=f) > 0.8 * W * ss and " " in txt:
                    ws_ = txt.split()
                    k = min(range(1, len(ws_)), key=lambda i: max(d.textlength(" ".join(ws_[:i]), font=f), d.textlength(" ".join(ws_[i:]), font=f)))
                    lines = [" ".join(ws_[:k]), " ".join(ws_[k:])]
                if max(d.textlength(x, font=f) for x in lines) <= 0.8 * W * ss - 32 * sc * ss:
                    break
                size *= 0.85
            body = "\n".join(lines)
            l, tp, r_, b = d.multiline_textbbox((0, 0), body, font=f, align="center")
            pad = 16 * sc * ss
            w, h = r_ - l + 2 * pad, b - tp + 1.4 * pad
            if a["anim"] == "pop":
                cy += (1 - k) * 12 * sc * ss
            right, bottom = (0.84, 0.70) if vertical else (0.95, 0.86)                     # Shorts: keep labels off the buttons (right) and the title area (bottom); YouTube publishes no
            x0 = min(max(cx - w / 2, 0.05 * W * ss), right * W * ss - w)                   # pixel numbers, so these are cautious judgement values to check on a phone
            y0 = min(max(cy - h / 2, 0.05 * H * ss), bottom * H * ss - h)
            d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=min(h / 2, 40 * sc * ss), fill=(18, 18, 18, int(215 * alpha)), outline=rgb + (int(255 * alpha),), width=int(3 * ss))
            d.multiline_text((x0 + w / 2, y0 + h / 2), body, font=f, fill=(255, 255, 255, int(255 * alpha)), anchor="mm", align="center")
    ov = ov.resize((W, H), Image.LANCZOS)
    return Image.alpha_composite(frame.convert("RGBA"), ov).convert("RGB")


def _font(size, cache):
    if size not in cache:
        cache[size] = ImageFont.truetype(_FONT, max(size, 8))
    return cache[size]


def render_clip(seg, image_path, W, H, fps, out, ffmpeg="ffmpeg", cancel=None):
    """Renders one annotated shot to `out` (video only, near-lossless, exact frame count). seg is a timeline.Seg with annotations."""
    src = Image.open(image_path).convert("RGB")
    iw, ih = src.size
    region = render.region_px(seg.crop, iw, ih, W / H)
    k = min(1.0, 2.2 * W / (region[2] / 1.12))                              # work on a copy no bigger than needed (keeps the transform fast and alias-free)
    if k < 1.0:
        src = src.resize((max(2, int(iw * k)), max(2, int(ih * k))), Image.LANCZOS)
    frames = max(1, round(seg.end * fps) - round(seg.start * fps))

    def raw_frames():
        for f in range(frames):
            pr = f / frames
            x0, y0, x1, y1 = camera(region, seg.motion, pr)
            fr = src.transform((W, H), Image.EXTENT, (x0 * k, y0 * k, x1 * k, y1 * k), Image.BICUBIC)
            to_px = lambda fx, fy, x0=x0, y0=y0, x1=x1, y1=y1: ((fx * iw - x0) / (x1 - x0) * W, (fy * ih - y0) / (y1 - y0) * H)
            yield draw_cues(fr, seg.annotations, seg.start + f / fps, to_px, W, H).tobytes()
    return render.pipe_frames(out, W, H, fps, raw_frames(), 12, cancel, ffmpeg)
