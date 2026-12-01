"""Validator + Pillow renderer for schema.Diagram. CLI:  python diagram.py spec.json --size 1920x1080 --out DIR [--fps 30] [--ss 2] [--png 1.0,3.0]
Exit code 2 and a list of errors if the spec is invalid; nothing is rendered then."""
import argparse, json, math, os, sys, time

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schema as S

FONTS = "/home/user/voice-studio-core/studio/fonts"      # Inter (OFL) shipped with the app
sys.path.insert(0, "/home/user/voice-studio-core")
_f = {}
PX = 12.0                                                 # px per unit at the 1080p reference used for text measuring


def font(px, bold):
    k = (round(px), bold)
    if k not in _f:
        _f[k] = ImageFont.truetype(os.path.join(FONTS, "Inter-Bold.otf" if bold else "Inter-Regular.otf"), max(int(round(px)), 6))
    return _f[k]


def rgb(c):
    c = S.PALETTE.get(c, c)
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def arc_pts(a):
    n = max(2, int(abs(a.end - a.start) / 2) + 1)
    return [[a.cx + a.r * math.cos(math.radians(a.start + (a.end - a.start) * i / (n - 1))),
             a.cy + a.r * math.sin(math.radians(a.start + (a.end - a.start) * i / (n - 1)))] for i in range(n)]


def counter_text(el, v):
    return f"{el.prefix}{v:,.{el.decimals}f}{el.suffix}"


def text_box(el, text, ts):
    size = el.size * ts
    w = font(size * PX, getattr(el, "bold", True)).getlength(text) / PX
    x0 = el.x if el.align == "left" else el.x - w / 2 if el.align == "center" else el.x - w
    return (x0, el.y - size * 0.6, x0 + w, el.y + size * 0.6)


def geom(el):
    """Points that must lie on the canvas (before any move)."""
    t = el.type
    if t in ("rect", "grid", "water"):
        return [[el.x, el.y], [el.x + el.w, el.y + el.h]]
    if t in ("polygon", "polyline"):
        return el.points
    if t == "arc":
        return arc_pts(el)
    if t == "arrow":
        return [el.from_, el.to]
    if t == "point":
        return [[el.x - el.r, el.y - el.r], [el.x + el.r, el.y + el.r]]
    return []


def validate(spec, text_scale=1.0):
    """-> (Diagram | None, errors, warnings). Errors block rendering."""
    d, errs = S.parse(spec)
    if d is None:
        return None, errs, []
    warns = []
    ids = {}
    for i, e in enumerate(d.elements):
        if e.id in ids:
            errs.append(f"elements[{i}]: duplicate id '{e.id}' (also elements[{ids[e.id]}])")
        ids[e.id] = i
    if len(d.elements) > S.MAX_ELEMENTS:
        errs.append(f"too many elements: {len(d.elements)} > {S.MAX_ELEMENTS}")
    if len(d.steps) > S.MAX_STEPS:
        errs.append(f"too many steps: {len(d.steps)} > {S.MAX_STEPS}")
    by = {e.id: e for e in d.elements}
    move = {k: [0.0, 0.0] for k in by}
    shown, end_vis = {}, {}
    for i, s in enumerate(d.steps):
        w = f"steps[{i}] ({s.action} '{s.id}' at {s.start:g}s)"
        el = by.get(s.id)
        if el is None:
            near = __import__('difflib').get_close_matches(s.id, list(by), 3)
            errs.append(f"{w}: unknown element id '{s.id}'" + (f"; did you mean {near}?" if near else f"; known ids: {sorted(by)[:8]}"))
            continue
        ok = S.ACTIONS[s.action]
        if ok != "any" and el.type not in ok:
            errs.append(f"{w}: action '{s.action}' does not work on type '{el.type}' (works on: {', '.join(ok)})")
        if s.start + s.duration > d.duration + 1e-9:
            errs.append(f"{w}: ends at {s.start + s.duration:g}s, after the shot ends at {d.duration:g}s")
        if s.action == "move":
            move[s.id][0] += s.dx; move[s.id][1] += s.dy
        if s.action in ("appear", "fade_in", "draw_on", "grow"):
            shown[s.id] = min(shown.get(s.id, 1e9), s.start)
        if s.action == "fade_out":
            end_vis[s.id] = max(end_vis.get(s.id, 0), s.start + s.duration)
    iv = {}
    for e in d.elements:
        a = 0.0 if e.visible else shown.get(e.id)
        if a is None:
            warns.append(f"element '{e.id}' is hidden and no step shows it: it will never appear")
            continue
        iv[e.id] = (a, end_vis.get(e.id, 1e9))
        for x, y in geom(e):
            X, Y = x + move[e.id][0], y + move[e.id][1]
            if not (0 <= X <= S.CW and 0 <= Y <= S.CH):
                errs.append(f"element '{e.id}' ({e.type}): point ({X:g}, {Y:g}) is outside the {S.CW:g}x{S.CH:g} canvas"
                            + (" after its move steps" if move[e.id] != [0, 0] else ""))
                break
    texts = []   # (name, box, interval)
    if d.title:
        texts.append(("title", text_box(S.Text(type="text", id="t", x=80, y=4.5, text=d.title, size=4.5, bold=True), d.title, 1.0), (0, 1e9)))
    texts.append(("caption", text_box(S.Text(type="text", id="c", x=80, y=87.5, text=d.label, size=2.6), d.label, 1.0), (0, 1e9)))
    for e in d.elements:
        if e.id not in iv or e.type not in ("text", "counter"):
            continue
        if e.type == "text":
            strs = [e.text]
        else:
            vals = [e.value] + [s.to for s in d.steps if s.id == e.id and s.action == "count"]
            strs = [counter_text(e, v) for v in vals]
        box = None
        for st in strs:
            b = text_box(e, st, text_scale)
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
        mx, my = move[e.id]
        box = (box[0] + min(0, mx), box[1] + min(0, my), box[2] + max(0, mx), box[3] + max(0, my))
        if box[0] < 1 or box[2] > S.CW - 1 or box[1] < 0 or box[3] > S.CH:
            errs.append(f"{e.type} '{e.id}' ('{strs[0][:24]}'): needs x {box[0]:.1f}..{box[2]:.1f}, y {box[1]:.1f}..{box[3]:.1f} but the canvas is {S.CW:g}x{S.CH:g}; shorten the text, lower 'size' or move it")
        texts.append((e.id, box, iv[e.id]))
    for i, (na, ba, ia) in enumerate(texts):
        for nb, bb, ib in texts[i + 1:]:
            if ia[0] < ib[1] and ib[0] < ia[1] and ba[0] < bb[2] and bb[0] < ba[2] and ba[1] < bb[3] and bb[1] < ba[3]:
                errs.append(f"text '{na}' overlaps text '{nb}' (boxes ({ba[0]:.0f},{ba[1]:.0f})-({ba[2]:.0f},{ba[3]:.0f}) and ({bb[0]:.0f},{bb[1]:.0f})-({bb[2]:.0f},{bb[3]:.0f})) while both are on screen")
    return d, errs, warns


# ---------------------------------------------------------------- rendering
def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def states(d, t):
    st = {}
    for e in d.elements:
        s = dict(a=1.0 if e.visible else 0.0, p=1.0, dx=0.0, dy=0.0, lv=getattr(e, "level", 0.0), v=getattr(e, "value", 0.0))
        for k in sorted((k for k in d.steps if k.id == e.id), key=lambda k: k.start):
            if t < k.start:
                break
            u = 1.0 if k.duration <= 0 or t >= k.start + k.duration else ease((t - k.start) / k.duration)
            if k.action == "appear": s["a"] = 1.0
            elif k.action == "fade_in": s["a"] = max(s["a"], u) if u >= 1 else u
            elif k.action == "fade_out": s["a"] = s["a"] * (1 - u) if u < 1 else 0.0
            elif k.action in ("draw_on", "grow"): s["a"], s["p"] = 1.0, u
            elif k.action == "move":
                s["dx"] += k.dx * u if u < 1 else k.dx; s["dy"] += k.dy * u if u < 1 else k.dy
            elif k.action == "fill": s["lv"] = k.to if u >= 1 else s["lv"] + (k.to - s["lv"]) * u
            elif k.action == "count": s["v"] = k.to if u >= 1 else s["v"] + (k.to - s["v"]) * u
        st[e.id] = s
    return st


def _cut(pts, frac):
    if frac >= 1:
        return pts
    tot = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    want, out = tot * frac, [pts[0]]
    for a, b in zip(pts, pts[1:]):
        l = math.dist(a, b)
        if want <= l:
            f = want / l if l else 0
            out.append([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]); return out
        out.append(b); want -= l
    return out


def _dashes(pts, on=2.4, off=1.6):
    out, draw, left = [], True, on
    cur = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        l, pos = math.dist(a, b), 0.0
        while l - pos > 1e-9:
            step = min(left, l - pos)
            pos += step; left -= step
            f = pos / l if l else 0
            q = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]
            if draw: cur.append(q)
            if left <= 1e-9:
                if draw: out.append(cur)
                draw = not draw; left = on if draw else off; cur = [q]
    if draw and len(cur) > 1: out.append(cur)
    return out


def render_frame(d, t, W, H, ss=2, text_scale=None, _st=None):
    portrait = H > W
    ts = text_scale if text_scale is not None else (1.3 if portrait else 1.0)
    iw = W
    ih = int(round(W * 9 / 16 / 2)) * 2 if portrait else H
    k = iw / S.CW * ss
    bg = rgb(d.background)
    full = Image.new("RGB", (iw * ss, ih * ss), bg)
    dr = ImageDraw.Draw(full, "RGBA")
    P = lambda p, o=(0, 0): (( p[0] + o[0]) * k, (p[1] + o[1]) * k)
    st = _st or states(d, t)
    order = sorted(range(len(d.elements)), key=lambda i: (d.elements[i].layer, i))

    def line(pts, col, w, dash=False, cap=True):
        for seg in (_dashes(pts) if dash else [pts]):
            if len(seg) > 1:
                dr.line(seg, fill=col, width=max(1, int(w * k)), joint="curve")
        if cap and not dash and w * k > 4:       # round caps + round joins: Pillow's wide polylines leave notches at vertices
            for q in pts:
                r = w * k / 2; dr.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=col)

    def txt(x, y, s, size, col, bold, align):
        f = font(size * ts * k, bold)
        dr.text((x * k, y * k), s, font=f, fill=col, anchor={"left": "lm", "center": "mm", "right": "rm"}[align])

    for i in order:
        e, s = d.elements[i], st[d.elements[i].id]
        if s["a"] <= 0.001:
            continue
        al = int(255 * min(s["a"], 1.0))
        col = rgb(e.color) + (al,)
        fil = rgb(e.fill) + (al,) if e.fill else None
        o = (s["dx"], s["dy"])
        w = e.width
        if e.type == "rect":
            h = e.h * s["p"]
            a, b = P([e.x, e.y + e.h - h], o), P([e.x + e.w, e.y + e.h], o)
            if h > 0.01:
                dr.rectangle((*a, *b), fill=fil, outline=col if w else None, width=max(1, int(w * k)))
        elif e.type == "polygon":
            dr.polygon([P(p, o) for p in e.points], fill=fil, outline=col, width=max(1, int(w * k)))
            if not fil: line([P(p, o) for p in e.points + [e.points[0]]], col, w, cap=False)
        elif e.type in ("polyline", "arc", "arrow"):
            pts = arc_pts(e) if e.type == "arc" else e.points if e.type == "polyline" else [e.from_, e.to]
            pts = _cut(pts, s["p"])
            pp = [P(p, o) for p in pts]
            if len(pp) > 1:
                line(pp, col, w, e.dash)
                if e.type == "arrow":
                    (x0, y0), (x1, y1) = pp[-2], pp[-1]
                    ang, hl = math.atan2(y1 - y0, x1 - x0), max(2.6, w * 4.5) * k
                    if math.dist(pp[0], pp[-1]) > hl * 0.8:
                        dr.polygon([(x1, y1), (x1 - hl * math.cos(ang - .4), y1 - hl * math.sin(ang - .4)), (x1 - hl * math.cos(ang + .4), y1 - hl * math.sin(ang + .4))], fill=col)
        elif e.type == "point":
            a = P([e.x - e.r, e.y - e.r], o); b = P([e.x + e.r, e.y + e.r], o)
            dr.ellipse((*a, *b), fill=fil or col, outline=col, width=max(1, int(w * k)))
        elif e.type == "grid":
            for gx in [e.x + j * e.step for j in range(int(e.w / e.step) + 1)]:
                dr.line([P([gx, e.y], o), P([gx, e.y + e.h], o)], fill=col[:3] + (int(al * .45),), width=max(1, int(w * k)))
            for gy in [e.y + j * e.step for j in range(int(e.h / e.step) + 1)]:
                dr.line([P([e.x, gy], o), P([e.x + e.w, gy], o)], fill=col[:3] + (int(al * .45),), width=max(1, int(w * k)))
        elif e.type == "water":
            a, b = P([e.x, e.y], o), P([e.x + e.w, e.y + e.h], o)
            top = b[1] - (b[1] - a[1]) * min(max(s["lv"], 0), 1)
            if s["lv"] > 0:
                dr.rectangle((a[0], top, b[0], b[1]), fill=(rgb(e.fill or "water") + (int(al * .85),)))
                dr.line([(a[0], top), (b[0], top)], fill=(255, 255, 255, int(al * .7)), width=max(1, int(.3 * k)))
            dr.rectangle((*a, *b), outline=col, width=max(1, int(w * k)))
        elif e.type == "text":
            txt(e.x + o[0], e.y + o[1], e.text, e.size, col, e.bold, e.align)
        elif e.type == "counter":
            txt(e.x + o[0], e.y + o[1], counter_text(e, s["v"]), e.size, col, True, e.align)
    if d.title:
        txt(80, 4.5, d.title, 4.5, rgb("ink") + (255,), True, "center")
    txt(80, 87.5, d.label, 2.6, rgb("gray") + (255,), False, "center")
    img = full.reduce(ss) if ss > 1 else full
    if portrait:
        canvas = Image.new("RGB", (W, H), bg)
        canvas.paste(img, (0, (H - ih) // 2))
        return canvas
    return img


def render_video(d, out, W, H, fps=30, ss=2):
    from studio.render import pipe_frames
    n = max(1, round(d.duration * fps))

    def gen():
        last_key, last = None, None
        for f in range(n):
            t = f / fps
            st = states(d, t)
            key = repr(sorted((k, tuple(round(x, 4) for x in v.values())) for k, v in st.items()))
            if key != last_key:
                last, last_key = render_frame(d, t, W, H, ss, _st=st).tobytes(), key
            yield last
    pipe_frames(out, W, H, fps, gen(), 18)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("--size", default="1920x1080"); ap.add_argument("--out", required=True)
    ap.add_argument("--fps", type=int, default=30); ap.add_argument("--ss", type=int, default=2); ap.add_argument("--png", default="")
    a = ap.parse_args()
    W, H = map(int, a.size.split("x"))
    spec = json.load(open(a.spec))
    ts = 1.3 if H > W else 1.0
    d, errs, warns = validate(spec, ts)
    for w in warns: print("WARNING:", w)
    if errs:
        print(f"INVALID ({len(errs)} error{'s' * (len(errs) > 1)}):"); [print("  -", e) for e in errs]; sys.exit(2)
    os.makedirs(a.out, exist_ok=True)
    name = os.path.splitext(os.path.basename(a.spec))[0] + ("_9x16" if H > W else "")
    for tt in filter(None, a.png.split(",")):
        render_frame(d, float(tt), W, H, a.ss).save(os.path.join(a.out, f"{name}_t{float(tt):g}.png"))
    t0 = time.time()
    render_video(d, os.path.join(a.out, name + ".mp4"), W, H, a.fps, a.ss)
    el = time.time() - t0
    print(f"{name}: {W}x{H} {d.duration:g}s @{a.fps}fps ss={a.ss} rendered in {el:.2f}s = {el / d.duration:.2f}s per video-second")


if __name__ == "__main__":
    main()
