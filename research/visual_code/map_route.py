#!/usr/bin/env python3
"""Animated route-drawing map: Natural Earth land polygons (public domain) + matplotlib (blit) -> ffmpeg, 1080p30.
Usage: python3 map_route.py ne_50m_land.zip out.mp4   (needs: pip install matplotlib pyshp)
Route coords below are an ILLUSTRATIVE TEST ONLY (approximate city positions), not a historical claim."""
import sys, io, zipfile, tempfile, subprocess, time, os
import numpy as np, shapefile, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
W, H, FPS, DUR = 1920, 1080, 30, 10
BBOX = (-9.5, 29, 26.5, 45)      # lon0, lat0, lon1, lat1 (Mediterranean-ish; equirectangular, cos-lat corrected)
ROUTE = [("Carthage", 10.32, 36.85), ("Syracuse", 15.29, 37.07), ("Rome", 12.50, 41.90), ("Massalia", 5.37, 43.30)]

z = zipfile.ZipFile(sys.argv[1]); d = tempfile.mkdtemp(); z.extractall(d)
sf = shapefile.Reader(os.path.join(d, [n for n in os.listdir(d) if n.endswith(".shp")][0]))
fig = plt.figure(figsize=(W/100, H/100), dpi=100); ax = fig.add_axes([0, 0, 1, 1])
fig.patch.set_facecolor("#1b2a38"); ax.set_facecolor("#1b2a38")
for s in sf.shapes():
    parts = list(s.parts) + [len(s.points)]
    for a, b in zip(parts[:-1], parts[1:]):
        p = np.array(s.points[a:b])
        if p[:, 0].max() < BBOX[0]-2 or p[:, 0].min() > BBOX[2]+2 or p[:, 1].max() < BBOX[1]-2 or p[:, 1].min() > BBOX[3]+2: continue
        ax.add_patch(Polygon(p, closed=True, fc="#c9b48a", ec="#6b5a3a", lw=0.8))
ax.set_xlim(BBOX[0], BBOX[2]); ax.set_ylim(BBOX[1], BBOX[3]); ax.set_aspect(1/np.cos(np.radians(37)), adjustable="box"); ax.axis("off")
ax.set_xlim(BBOX[0], BBOX[2]); ax.set_ylim(BBOX[1], BBOX[3])
pts = np.array([(x, y) for _, x, y in ROUTE]); seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.r_[0, np.cumsum(seg)]
for n, x, y in ROUTE:
    ax.plot(x, y, "o", c="#f2efe6", ms=9, mec="#1b2a38", zorder=5)
    ax.text(x+0.25, y+0.35, n, color="#f2efe6", fontsize=22, weight="bold", zorder=6)
line, = ax.plot([], [], c="#b3261e", lw=6, solid_capstyle="round", zorder=4, animated=True)
dot, = ax.plot([], [], "o", c="#b3261e", ms=16, mec="white", mew=2, zorder=7, animated=True)
fig.canvas.draw(); bg = fig.canvas.copy_from_bbox(fig.bbox)
p = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgba","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
    "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",sys.argv[2]], stdin=subprocess.PIPE)
t0 = time.time(); N = FPS*DUR
for k in range(N):
    u = min(k/(N-1)*1.0, 1); u = u*u*(3-2*u); s = u*cum[-1]
    i = min(np.searchsorted(cum, s, side="right")-1, len(seg)-1); f = (s-cum[i])/seg[i]
    cur = pts[i] + (pts[i+1]-pts[i])*f
    xs = np.r_[pts[:i+1, 0], cur[0]]; ys = np.r_[pts[:i+1, 1], cur[1]]
    line.set_data(xs, ys); dot.set_data([cur[0]], [cur[1]])
    fig.canvas.restore_region(bg); ax.draw_artist(line); ax.draw_artist(dot); fig.canvas.blit(fig.bbox)
    p.stdin.write(bytes(fig.canvas.buffer_rgba()))
p.stdin.close(); p.wait(); print(f"rendered {DUR}s map in {time.time()-t0:.1f}s")
