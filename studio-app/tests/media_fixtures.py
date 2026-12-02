"""lavfi-made media files for the media tests (no downloads). Every function writes into `d` and returns the path."""
import os, struct, subprocess, zlib

def ff(*args):
    r = subprocess.run(["ffmpeg", "-y", "-nostdin", "-hide_banner", "-loglevel", "error", *args], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-400:]

def png(d, name="pic.png", s="640x360"): ff("-f", "lavfi", "-i", f"testsrc2=s={s}", "-frames:v", "1", os.path.join(d, name)); return os.path.join(d, name)
def jpg(d, name="pic.jpg", s="640x360"): ff("-f", "lavfi", "-i", f"testsrc2=s={s}", "-frames:v", "1", "-q:v", "3", os.path.join(d, name)); return os.path.join(d, name)
def webp(d, name="pic.webp", s="320x180"): ff("-f", "lavfi", "-i", f"testsrc2=s={s}", "-frames:v", "1", os.path.join(d, name)); return os.path.join(d, name)
def mp4(d, name="clip.mp4", s="320x240", r=25, t=2, extra=(), vf=None):
    a = ["-f", "lavfi", "-i", f"testsrc2=s={s}:r={r}:d={t}", *(["-vf", vf] if vf else []), "-c:v", "libx264", "-pix_fmt", "yuv420p", *extra, os.path.join(d, name)]
    ff(*a); return os.path.join(d, name)
def mp4_audio(d, name="av.mp4"):
    ff("-f", "lavfi", "-i", "testsrc2=s=160x120:r=25:d=1", "-f", "lavfi", "-i", "sine=f=440:d=1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", os.path.join(d, name)); return os.path.join(d, name)
def gif(d, name="anim.gif", s="160x120", r=10, t=2):
    ff("-f", "lavfi", "-i", f"testsrc2=s={s}:r={r}:d={t}", os.path.join(d, name)); return os.path.join(d, name)
def wav(d, name="sound.wav"): ff("-f", "lavfi", "-i", "sine=f=440:d=1", os.path.join(d, name)); return os.path.join(d, name)
def rotated(d, name="rot.mp4"):
    """A 320x180 clip whose display matrix says 90 degrees: it plays as 180x320 (portrait)."""
    ff("-f", "lavfi", "-i", "testsrc2=s=320x180:r=25:d=2", "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(d, "_r.mp4"))
    ff("-display_rotation", "90", "-i", os.path.join(d, "_r.mp4"), "-c", "copy", os.path.join(d, name)); return os.path.join(d, name)
def vfr(d, name="vfr.mp4"):
    ff("-f", "lavfi", "-i", "testsrc2=s=160x120:r=60:d=3", "-vf", "select='not(mod(n,3))+not(mod(n,7))'", "-fps_mode", "vfr", "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(d, name)); return os.path.join(d, name)
def hdr(d, name="hdr.mp4"):
    ff("-f", "lavfi", "-i", "testsrc2=s=160x120:r=25:d=1", "-vf", "format=yuv420p10le", "-c:v", "libx265", "-x265-params", "log-level=none", "-pix_fmt", "yuv420p10le", "-colorspace", "bt2020nc",
       "-color_primaries", "bt2020", "-color_trc", "smpte2084", os.path.join(d, name)); return os.path.join(d, name)
def webm_alpha(d, name="alpha.webm"):
    ff("-f", "lavfi", "-i", "color=c=red@0.0:s=160x120:r=25:d=1,format=yuva420p", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", os.path.join(d, name)); return os.path.join(d, name)
def text_as(d, name, body="hello, this is not an image"):
    p = os.path.join(d, name); open(p, "w").write(body); return p
def huge_png_header(d, name="huge.png", w=100000, h=100000):
    """A PNG whose header claims w x h but has no real pixel data: a decompression bomb candidate. Must be refused from the header alone."""
    def chunk(t, b): return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xffffffff)
    p = os.path.join(d, name)
    open(p, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"\x00" * 64)) + chunk(b"IEND", b"")); return p
