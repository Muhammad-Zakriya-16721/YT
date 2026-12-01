#!/usr/bin/env python3
"""Multi-shot detail-crop sequence from ONE image -> 1080p mp4 (Pillow float-box resample piped to ffmpeg).

Each shot moves a virtual camera from region A to region B (normalized x0,y0,x1,y1 of the source image),
with smoothstep ease and log-space zoom interpolation (constant perceived zoom speed). Because every
frame is resampled from the full-res source with a *float* crop box, there is no integer-rounding jitter
(the known zoompan problem). Shots are joined by a hard cut or a short dissolve.

Usage:  python3 detail_crops.py image.jpg out.mp4 [--demo]
or:     from detail_crops import render; render(img, out, shots, fade=0.4)
shots = [dict(a=(x0,y0,x1,y1), b=(x0,y0,x1,y1), dur=3.0)]   # b optional (static if omitted)
"""
import subprocess, sys, math
import numpy as np
from PIL import Image

W, H, FPS = 1920, 1080, 30
AR = W / H

def fit(r, img_w, img_h):
    """normalized region -> (cx, cy, w) in source px, expanded to 16:9 and clamped inside the image."""
    x0, y0, x1, y1 = r
    cx, cy = (x0 + x1) / 2 * img_w, (y0 + y1) / 2 * img_h
    w, h = (x1 - x0) * img_w, (y1 - y0) * img_h
    w = max(w, h * AR)
    w = min(w, img_w, img_h * AR)
    return cx, cy, w

def box_at(a, b, u, img_w, img_h):
    s = u * u * (3 - 2 * u)                       # smoothstep ease in/out
    ax, ay, aw = a; bx, by, bw = b
    w = math.exp(math.log(aw) + (math.log(bw) - math.log(aw)) * s)   # geometric zoom
    cx, cy = ax + (bx - ax) * s, ay + (by - ay) * s
    h = w / AR
    x0 = min(max(cx - w / 2, 0), img_w - w); y0 = min(max(cy - h / 2, 0), img_h - h)
    return (x0, y0, x0 + w, y0 + h)           # floats, sub-pixel

def frame(img, box):
    return np.asarray(img.resize((W, H), Image.BICUBIC, box=box))

def render(img_path, out, shots, fade=0.4, crf=18, preset="veryfast"):
    img = Image.open(img_path).convert("RGB"); iw, ih = img.size
    paths = []
    for s in shots:
        a = fit(s["a"], iw, ih); b = fit(s.get("b", s["a"]), iw, ih)
        paths.append((a, b, int(round(s["dur"] * FPS))))
    nf = int(round(fade * FPS))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i, (a, b, n) in enumerate(paths):
        # shot i shows n frames; its first nf frames are dissolved over the frozen last frame of shot i-1
        prev_last = frame(img, box_at(*paths[i-1][:2], 1.0, iw, ih)).astype(np.float32) if i and nf else None
        for k in range(n):
            f = frame(img, box_at(a, b, k / max(n - 1, 1), iw, ih))
            if prev_last is not None and k < nf:
                al = (k + 1) / (nf + 1)
                f = (prev_last * (1 - al) + f.astype(np.float32) * al).astype(np.uint8)
            p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
    return sum(n for *_, n in paths) / FPS

if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    demo = [  # 10 s: full -> push to detail -> pan across -> pull back to full
        dict(a=(0, 0, 1, 1), b=(0.30, 0.25, 0.55, 0.55), dur=3.0),
        dict(a=(0.30, 0.25, 0.55, 0.55), b=(0.60, 0.30, 0.85, 0.60), dur=3.0),
        dict(a=(0.05, 0.55, 0.30, 0.85), b=(0.05, 0.55, 0.30, 0.85), dur=1.5),   # static hold on a 3rd detail
        dict(a=(0.05, 0.55, 0.30, 0.85), b=(0, 0, 1, 1), dur=2.5),
    ]
    import time; t = time.time(); d = render(src, out, demo)
    print(f"rendered {d:.1f}s video in {time.time()-t:.1f}s wall")
