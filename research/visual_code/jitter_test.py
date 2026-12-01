#!/usr/bin/env python3
"""Compare slow-pan smoothness: ffmpeg zoompan (naive / pre-upscaled) vs Pillow float-box (detail_crops.py).
Metric: sub-pixel phase-correlation shift between consecutive frames; jitter = std of residual from a smooth
polynomial fit of the shift curve (px/frame). Usage: python3 jitter_test.py chart.png"""
import subprocess, sys, time, os, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__)); import detail_crops as dc
src = sys.argv[1]; iw, ih = Image.open(src).size
ZOOM, PAN, DUR, FPS = 1.3, 400, 10, 30     # pan 400 source px over 10 s at 1.3x
N = DUR * FPS
def ff(args, out):
    t = time.time(); subprocess.run(["ffmpeg","-y","-loglevel","error"]+args+["-c:v","libx264","-crf","14","-preset","veryfast","-pix_fmt","yuv420p",out],check=True); return time.time()-t
zp = f"zoompan=z={ZOOM}:x='on*{PAN}/{N}':y='ih/2-ih/zoom/2':d={N}:s=1920x1080:fps={FPS}"
res = {}
res["zoompan_naive"] = ff(["-loop","1","-i",src,"-vf",zp,"-frames:v",str(N)], "zp_naive.mp4")
res["zoompan_upscale4x"] = ff(["-loop","1","-i",src,"-vf",f"scale=8000:-1:flags=lanczos,zoompan=z={ZOOM}:x='on*{PAN*8000/iw}/{N}':y='ih/2-ih/zoom/2':d={N}:s=1920x1080:fps={FPS}","-frames:v",str(N)], "zp_up.mp4")
w = iw / ZOOM; h = w / dc.AR
cy = 0.5; y0 = (ih - h) / 2 / ih
t = time.time()
# linear (no ease) pan expressed through render(): ease is smoothstep so compare residual-from-fit, which is ease-agnostic
dc.render(src, "pil.mp4", [dict(a=(0, y0, w / iw, y0 + h / ih), b=(PAN / iw, y0, (w + PAN) / iw, y0 + h / ih), dur=DUR)], fade=0, crf=14)
res["pillow_floatbox"] = time.time() - t

def frames(p):
    r = subprocess.run(["ffmpeg","-loglevel","error","-i",p,"-vf","crop=512:512:700:300,format=gray","-f","rawvideo","-"],capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, 512, 512).astype(np.float32)
def shift(a, b):
    win = np.hanning(512)[:, None] * np.hanning(512)[None]
    A, B = np.fft.fft2((a - a.mean()) * win), np.fft.fft2((b - b.mean()) * win)
    R = A * B.conj(); R /= np.abs(R) + 1e-9; c = np.fft.fftshift(np.abs(np.fft.ifft2(R)))
    y, x = np.unravel_index(c.argmax(), c.shape)
    def par(m, z, p): return 0.5 * (m - p) / (m - 2 * z + p + 1e-9)  # parabola sub-pixel
    return (x - 256 + par(c[y, x-1], c[y, x], c[y, x+1]))
print(f"{'method':22s} render_s  mean_px/frame  jitter_std_px")
for name, p in [("zoompan_naive","zp_naive.mp4"),("zoompan_upscale4x","zp_up.mp4"),("pillow_floatbox","pil.mp4")]:
    F = frames(p); s = np.array([shift(F[i], F[i+1]) for i in range(len(F)-1)])
    k = np.arange(len(s)); fit = np.polyval(np.polyfit(k, s, 5), k)
    print(f"{name:22s} {res[name]:7.1f}  {s.mean():12.3f}  {np.std(s-fit):12.4f}")
