#!/usr/bin/env python3
"""Animated inverted-siphon cross-section (water fills pipe, then both basins level to same height). 1080p30 via matplotlib blit.
Schematic only: dimensions are not those of any real structure. Usage: python3 siphon_diagram.py out.mp4"""
import sys, subprocess, time, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
W, H, FPS, DUR = 1920, 1080, 30, 10
x = np.linspace(0, 100, 400); ground = 38 - 30*np.exp(-((x-50)/17)**2)      # valley profile
fig = plt.figure(figsize=(W/100, H/100), dpi=100); ax = fig.add_axes([0.03, 0.05, 0.94, 0.9]); fig.patch.set_facecolor("#f4efe4"); ax.set_facecolor("#f4efe4")
ax.fill_between(x, 0, ground, color="#b9a07a"); ax.plot(x, ground, c="#6b5a3a", lw=3)
ax.set_xlim(0, 100); ax.set_ylim(0, 60); ax.axis("off")
pipe_x = x[(x > 18) & (x < 82)]; pipe_y = np.interp(pipe_x, x, ground) + 1.2         # pipe hugs the valley
ax.plot(pipe_x, pipe_y, c="#444", lw=22, solid_capstyle="butt", zorder=3); ax.plot(pipe_x, pipe_y, c="#f4efe4", lw=15, solid_capstyle="butt", zorder=3)
ax.fill([0, 18, 18, 0], [0, 0, 44, 44], c="#f4efe4", zorder=0); ax.fill([0, 18, 18, 0], [0, 0, 50, 50], zorder=0, c="none")
ax.text(9, 55, "inlet", fontsize=26, ha="center"); ax.text(91, 55, "outlet", fontsize=26, ha="center")
ax.text(50, 56.5, "inverted siphon (schematic)", fontsize=30, ha="center", weight="bold")
ax.axhline(48, xmin=0.02, xmax=0.2, c="#1f6fb2", lw=0, zorder=1)
water, = ax.plot([], [], c="#2e86c8", lw=15, solid_capstyle="butt", zorder=4, animated=True)
inlet, = ax.plot([], [], c="#2e86c8", lw=10, animated=True, zorder=4); outlet, = ax.plot([], [], c="#2e86c8", lw=10, animated=True, zorder=4)
gl, = ax.plot([], [], "--", c="#1f6fb2", lw=2.5, animated=True, zorder=2)
fig.canvas.draw(); bg = fig.canvas.copy_from_bbox(fig.bbox)
seglen = np.r_[0, np.cumsum(np.hypot(np.diff(pipe_x), np.diff(pipe_y)))]
p = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgba","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
    "-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",sys.argv[1]], stdin=subprocess.PIPE)
t0 = time.time(); N = FPS*DUR
for k in range(N):
    u = k/(N-1); fill = np.clip(u/0.6, 0, 1); rise = np.clip((u-0.6)/0.4, 0, 1)
    n = np.searchsorted(seglen, fill*seglen[-1]); water.set_data(pipe_x[:n], pipe_y[:n])
    lvl = 44 - 0*fill; top = 44*(1-0) ; outlet_top = pipe_y[-1] + rise*(lvl-pipe_y[-1]) if rise > 0 else pipe_y[-1]
    inlet.set_data([9, 9], [pipe_y[0], 44]); inlet.set_linewidth(10)
    outlet.set_data([91, 91], [pipe_y[-1], outlet_top]) if fill >= 1 else outlet.set_data([], [])
    gl.set_data([0, 100], [44, 44]) if rise > 0.3 else gl.set_data([], [])
    fig.canvas.restore_region(bg)
    for a in (water, inlet, outlet, gl): ax.draw_artist(a)
    fig.canvas.blit(fig.bbox); p.stdin.write(bytes(fig.canvas.buffer_rgba()))
p.stdin.close(); p.wait(); print(f"rendered {DUR}s diagram in {time.time()-t0:.1f}s")
