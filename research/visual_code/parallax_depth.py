#!/usr/bin/env python3
"""2.5D parallax from one image: Depth-Anything-V2-SMALL (Apache-2.0) depth + backward-warp (cv2.remap) -> 1080p mp4.
Usage: python3 parallax_depth.py image.jpg out.mp4 [depth_preview.png]   (pip install torch transformers opencv-python-headless)
Only the Small checkpoint is used: Base/Large/Giant are CC-BY-NC-4.0 (see report)."""
import sys, time, subprocess, numpy as np, cv2, torch
from PIL import Image
from transformers import pipeline
W, H, FPS, DUR = 1920, 1080, 30, 10
img = Image.open(sys.argv[1]).convert("RGB")
t = time.time(); pipe = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf", device=0 if torch.cuda.is_available() else -1)
d = np.array(pipe(img)["depth"].resize(img.size), np.float32); d = (d - d.min()) / (d.max() - d.min())   # 1 = near
print(f"depth model load+inference: {time.time()-t:.1f}s on {'GPU' if torch.cuda.is_available() else 'CPU'}")
if len(sys.argv) > 3: Image.fromarray((d*255).astype(np.uint8)).save(sys.argv[3])
src = np.asarray(img.resize((W, H), Image.LANCZOS)); dep = cv2.GaussianBlur(cv2.resize(d, (W, H)), (0, 0), 3)  # blur depth: fewer tearing artefacts
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
p = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
    "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",sys.argv[2]], stdin=subprocess.PIPE)
t = time.time(); N = FPS*DUR; AMP = 28                  # max horizontal shift of nearest layer, px
for k in range(N):
    a = float(np.sin(2*np.pi*k/N))                             # camera sways left-right once; also slight dolly-in
    z = 1.04 + 0.04*k/N
    mx = ((xx - W/2)/z + W/2 + a*AMP*(dep-0.5)*2).astype(np.float32); my = ((yy - H/2)/z + H/2).astype(np.float32)
    p.stdin.write(cv2.remap(src, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).tobytes())
p.stdin.close(); p.wait(); print(f"parallax render {DUR}s: {time.time()-t:.1f}s")
