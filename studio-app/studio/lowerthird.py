"""Lower third: a documentary name / place / date bar at the lower left. Drawn once as a PNG (PIL, bundled fonts), then slid in with an
ease-out and faded out by ffmpeg over the finished shot clip. It sits above the caption area so it never covers burned-in subtitles.
Idea from the title/caption overlays in heygen-com/hyperframes (Apache-2.0) and Remotion templates; no code copied."""
import os
import subprocess

from .render import FONTS_DIR

SLIDE = 0.45          # seconds: slide in
FADE = 0.35           # seconds: fade out


def bar_png(lt, W, H, path):
    """Returns (path, bar_width). Sizes follow the frame height so 480p drafts and 1440p finals look the same."""
    from PIL import Image, ImageDraw, ImageFont
    s = H / 1080
    title_f = ImageFont.truetype(os.path.join(FONTS_DIR, "SourceSerifPro-Bold.otf"), max(14, round(54 * s)))
    sub_f = ImageFont.truetype(os.path.join(FONTS_DIR, "Inter-Regular.otf"), max(10, round(28 * s)))
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tb = probe.textbbox((0, 0), lt["title"], font=title_f)
    sb = probe.textbbox((0, 0), lt["subtitle"], font=sub_f) if lt.get("subtitle") else (0, 0, 0, 0)
    pad, accent_w, gap = round(26 * s), max(3, round(8 * s)), round(10 * s)
    text_w = max(tb[2] - tb[0], sb[2] - sb[0])
    bw = min(round(W * 0.8), text_w + 2 * pad + accent_w)
    bh = (tb[3] - tb[1]) + (sb[3] - sb[1] + gap if lt.get("subtitle") else 0) + 2 * pad
    x0 = round(W * 0.06)
    y1 = round(H * 0.70)                                    # bottom edge: above two lines of 1080p captions at the default margins
    y0 = y1 - bh
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((x0, y0, x0 + bw, y1), fill=(14, 13, 12, 200))
    ac = tuple(int(lt["accent"][i:i + 2], 16) for i in (1, 3, 5))
    d.rectangle((x0, y0, x0 + accent_w, y1), fill=ac + (255,))
    tx = x0 + accent_w + pad
    d.text((tx - tb[0], y0 + pad - tb[1]), lt["title"], font=title_f, fill=(245, 241, 232, 255))
    if lt.get("subtitle"):
        d.text((tx - sb[0], y0 + pad + (tb[3] - tb[1]) + gap - sb[1]), lt["subtitle"], font=sub_f, fill=(205, 198, 186, 255))
    im.save(path)
    return path, x0 + bw


def filter_graph(a, b, reach, W):
    """[0:v] shot, [1:v] the full-frame bar PNG (looped). The PNG slides from `reach` px to the left of its place (ease-out cubic) and fades out at the end."""
    a, b = max(0.0, a), max(a + 0.5, b)
    fo = max(a + SLIDE, b - FADE)
    x = f"-{reach}*pow(1-min(1\\,max(0\\,(t-{a:.3f})/{SLIDE})),3)"
    return (f"[1:v]format=rgba,fade=t=in:st={a:.3f}:d={SLIDE * 0.6:.3f}:alpha=1,fade=t=out:st={fo:.3f}:d={FADE}:alpha=1[lt];"
            f"[0:v][lt]overlay=x='{x}':y=0:eval=frame:enable='between(t,{a:.3f},{b:.3f})':format=yuv420:shortest=1")


def apply(clip, lt, W, H, fps, clip_args):
    """Burns the lower third into a finished shot clip (replaces the file). lt: title, subtitle, accent, a, b (seconds local to the clip)."""
    png, out = clip + ".lt.png", clip + ".lt.mp4"
    try:
        _, reach = bar_png(lt, W, H, png)
        r = subprocess.run(["ffmpeg", "-y", "-nostdin", "-hide_banner", "-loglevel", "error", "-i", clip, "-loop", "1", "-framerate", str(fps), "-i", png,
                            "-filter_complex", filter_graph(lt["a"], lt["b"], reach, W), "-an", "-r", str(fps)] + clip_args + [out], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("could not draw the lower third: " + r.stderr[-400:])
        os.replace(out, clip)
    finally:
        for f in (png, out):
            if os.path.exists(f):
                os.remove(f)
