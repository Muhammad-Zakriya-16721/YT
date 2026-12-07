"""Honest generated visuals for shots where no real picture exists, drawn in code (no AI imagery): JSON diagrams (studio/diagram.py; 'siphon' and
'slope' are shipped presets in studio/diagrams/*.json) and text cards. Every diagram carries a 'schematic' caption so it cannot pass as a historical record."""
import json
import os

from PIL import Image, ImageDraw, ImageFont

from . import render

DARK = (23, 22, 20)
_fonts = {}


def _font(size, bold=True):
    k = (int(size), bold)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(os.path.join(render.FONTS_DIR, "Inter-Bold.otf" if bold else "Inter-Regular.otf"), max(int(size), 8))
    return _fonts[k]


def _ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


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


def spec_of(gen):
    """The diagram JSON behind a generated visual (a pasted 'diagram' spec, or the shipped siphon/slope preset); None for a text card."""
    if gen["kind"] == "diagram":
        return gen["spec"]
    if gen["kind"] in ("siphon", "slope"):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams", gen["kind"] + ".json")) as f:
            spec = json.load(f)
        if gen.get("title"):
            spec["title"] = gen["title"]
        return spec
    return None


def frame(gen, p, W, H, t=None):
    """Text card at shot progress p (0..1). A layered card (gen['card'], studio/cards.py) is drawn at t seconds (None = the finished card)."""
    if gen.get("card"):
        from . import cards
        return cards.render(gen["card"], W, H, t, gen.get("card_media"))
    return _card(gen, W, H, p, gen.get("title", ""), gen.get("text", ""))


def _diagram_clip(seg, W, H, fps, out, frames, ffmpeg, cancel):
    from . import diagram
    d, errs, _ = diagram.validate(spec_of(seg.generated), 1.3 if H > W else 1.0)
    if errs:
        raise ValueError("diagram spec: " + "; ".join(errs[:6]))

    def raw_frames():
        last_key, last = None, None
        for f in range(frames):
            st = diagram.states(d, f / fps)
            key = repr(sorted((k, tuple(round(x, 4) for x in v.values())) for k, v in st.items()))
            if key != last_key:                                              # nothing moved: reuse the bytes (long still holds are cheap)
                last, last_key = diagram.render_frame(d, f / fps, W, H, _st=st).tobytes(), key
            yield last
    return render.pipe_frames(out, W, H, fps, raw_frames(), 14, cancel, ffmpeg)


def render_clip(seg, W, H, fps, out, ffmpeg="ffmpeg", cancel=None):
    frames = max(1, round(seg.end * fps) - round(seg.start * fps))
    if seg.generated["kind"] != "text_card":
        return _diagram_clip(seg, W, H, fps, out, frames, ffmpeg, cancel)
    if seg.generated.get("card"):                                         # layered card: animates for its 'ms', then holds (draw once, repeat the bytes)
        ms = seg.generated["card"]["animation"]["ms"] / 1000 if seg.generated["card"]["animation"]["in"] != "none" else 0

        def raw_layered():
            held = None
            for f in range(frames):
                tt = f / fps
                if tt >= ms and held is not None:
                    yield held
                    continue
                raw = frame(seg.generated, 0, W, H, tt if tt < ms else None).tobytes()
                if tt >= ms:
                    held = raw
                yield raw
        return render.pipe_frames(out, W, H, fps, raw_layered(), 14, cancel, ffmpeg)
    anim_end = 0.25                                                       # after this the card no longer changes: draw it once, repeat the bytes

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
