"""GIF studio engine (v3-12, no Gradio, no Session): settings, sources, the ffmpeg chains, the size estimate (model, then a measured sample), the content-addressed cache, the MP4 copy and a one-job runner.

Chain (TESTED in research/login_colab_gif.md section 4): lossless intermediate at the target size and fps -> palettegen -> paletteuse (bayer, diff_mode=rectangle) -> `-loop 0`. The intermediate is a file, so a 10 s clip
never sits in RAM (Colab has 12.7 GB). Every output is written as `<name>.part` and renamed, so a failed or cancelled encode leaves nothing half-written in exports/.
The estimate is two-stage: a model first (instant), then a real encode of two short samples at the exact settings; size = first frame + per-frame delta x frames. Both numbers are labelled by where they came from."""
import hashlib
import json
import math
import os
import shutil
import subprocess
import tempfile
import threading
import time

from . import media as M

FFMPEG = "ffmpeg"
CHAIN_VERSION = 3                       # bump when a chain below changes (cache keys include it)
MAX_SECONDS = 10.0
MAX_BYTES = 10 * 1024 * 1024            # the hard cap (USER, 2026-12-09: 10 MB; the combo target is editable, 1-10 MB)
WIDTHS, FPS, COLORS = (320, 480, 640), (8, 12, 15), (64, 128, 256)
DITHERS = {"none": ("None (flat, smallest)", "none"), "bayer": ("Bayer (small, patterned)", "bayer:bayer_scale=5"),
           "floyd": ("Floyd-Steinberg (smooth, bigger)", "floyd_steinberg"), "sierra": ("Sierra (smooth)", "sierra2_4a")}
PALETTES = {"clip": ("Per clip (best)", "diff"), "full": ("Whole clip, even weight", "full"), "frame": ("New palette per frame (biggest)", "single")}
MODES = ("loop", "pingpong", "reverse")
DEFAULTS = {"width": 480, "fps": 12, "colors": 256, "dither": "bayer", "palette": "clip", "loop": True, "mode": "loop"}
PRESETS = {"small": {"width": 320, "fps": 8, "colors": 128, "dither": "bayer", "palette": "clip"},
           "balanced": {"width": 480, "fps": 12, "colors": 256, "dither": "bayer", "palette": "clip"},
           "best": {"width": 640, "fps": 15, "colors": 256, "dither": "bayer", "palette": "clip"}}
DARK = "0x1e1c1a"


class GifError(ValueError):
    """A refusal or failure with a message a person can act on."""


class Cancelled(GifError):
    pass


# ------------------------------------------------------------------ settings
def clean_settings(d):
    """-> a complete, validated settings dict. Unknown values are refused with the allowed list (never silently replaced)."""
    s = dict(DEFAULTS)
    for k, v in (d or {}).items():
        if k in s:
            s[k] = v
    if s["width"] not in WIDTHS:
        raise GifError(f"Width must be one of {', '.join(map(str, WIDTHS))} px.")
    if s["fps"] not in FPS:
        raise GifError(f"Frame rate must be one of {', '.join(map(str, FPS))}.")
    if s["colors"] not in COLORS:
        raise GifError(f"Colours must be one of {', '.join(map(str, COLORS))}.")
    if s["dither"] not in DITHERS:
        raise GifError("Dither must be one of: " + ", ".join(DITHERS) + ".")
    if s["palette"] not in PALETTES:
        raise GifError("Palette must be one of: " + ", ".join(PALETTES) + ".")
    if s["mode"] not in MODES:
        raise GifError("Mode must be one of: " + ", ".join(MODES) + ".")
    s["loop"] = bool(s["loop"])
    return s


def clean_trim(start, length, avail):
    """-> (start, length) in seconds, validated against the footage available (avail = seconds the source has; None = unknown). length is capped at MAX_SECONDS and at what is left after `start`."""
    try:
        start, length = float(start), float(length)
    except (TypeError, ValueError):
        raise GifError("Start and length must be numbers of seconds.")
    if not (math.isfinite(start) and math.isfinite(length)):
        raise GifError("Start and length must be numbers of seconds.")
    if start < 0:
        raise GifError("Start cannot be before the beginning.")
    if length <= 0:
        raise GifError("Length must be more than 0 seconds.")
    if avail is not None and start >= avail - 0.02:
        raise GifError(f"Start ({start:.1f} s) is past the end of the source ({avail:.1f} s).")
    length = min(length, MAX_SECONDS)
    if avail is not None:
        length = min(length, avail - start)
    return round(start, 3), round(length, 3)


def out_size(src_w, src_h, width):
    """Output size: `width` px (never larger than the source), height by aspect, both even."""
    w = min(width, max(2, int(src_w) // 2 * 2))
    h = max(2, int(round(w * src_h / max(src_w, 1))) // 2 * 2)
    return w, h


def frame_count(length, fps, mode="loop"):
    n = max(1, int(round(length * fps)))
    return n + max(n - 2, 0) if mode == "pingpong" else n


# ------------------------------------------------------------------ sources
class FileSource:
    """A video / GIF / picture file (already validated by media.probe). `kind` picture = one still held for the trim."""
    def __init__(self, path, probe=None, label=""):
        self.path = os.path.abspath(path)
        self.p = probe or M.probe(self.path)
        self.label = label
        self.w, self.h = self.p["display_w"], self.p["display_h"]
        self.avail = None if self.p["kind"] == "image" else (self.p["duration"] or None)
        self.natural = self.avail if self.avail else 3.0

    def fingerprint(self):
        st = os.stat(self.path)
        return ["file", self.path, st.st_size, int(st.st_mtime)]


class FrameSource:
    """Frames drawn in code: fn(t, W, H) -> PIL image. aspect = (w, h). natural = seconds the animation lasts."""
    def __init__(self, fn, aspect, natural, ident, label="", still=False):
        self.fn, self.natural, self.ident, self.label, self.still = fn, natural, ident, label, still
        self.w, self.h = aspect
        self.avail, self.p = natural, {"kind": "frames"}

    def fingerprint(self):
        return ["frames", self.ident]


def pictures_source(paths, seconds_each, fit=(1920, 1080), label="Pictures"):
    """Pictures in order, `seconds_each` each, cropped to fill `fit` (so mixed sizes still make one GIF)."""
    from PIL import Image, ImageOps
    if not paths:
        raise GifError("Choose at least one picture.")
    if not (0.2 <= seconds_each <= MAX_SECONDS):
        raise GifError("Seconds per picture must be between 0.2 and 10.")
    cache = {}

    def fn(t, W, H):
        i = min(int(t / seconds_each), len(paths) - 1)
        if (i, W, H) not in cache:
            cache.clear()
            with Image.open(paths[i]) as im:
                im = ImageOps.exif_transpose(im)
                im = im.convert("RGBA")
                bg = Image.new("RGB", im.size, (30, 28, 26))
                bg.paste(im, mask=im.split()[3])
                cache[(i, W, H)] = ImageOps.fit(bg, (W, H), Image.LANCZOS)
        return cache[(i, W, H)]
    ident = ["pictures", seconds_each] + [[p, os.path.getsize(p), int(os.path.getmtime(p))] for p in paths]
    return FrameSource(fn, fit, seconds_each * len(paths), ident, label)


# ------------------------------------------------------------------ ffmpeg plumbing
def _cache_key(src, start, length, s, extra=""):
    blob = json.dumps([src.fingerprint(), round(start, 3), round(length, 3), s, CHAIN_VERSION, extra], sort_keys=True, default=str)
    return hashlib.sha1(blob.encode()).hexdigest()[:20]


def _run(cmd, work, total=None, on_progress=None, cancel=None, timeout=900, stdin_frames=None, expect_frames=None):
    """Runs ffmpeg with -progress; raises GifError(log excerpt) on failure, Cancelled on cancel. stdin_frames = iterable of raw bytes piped in."""
    log = os.path.join(work, "ffmpeg.log")
    full = [cmd[0], "-hide_banner", *(["-nostdin"] if stdin_frames is None else []), "-loglevel", "error", "-progress", "pipe:1", "-nostats"] + cmd[1:]
    with open(log, "wb") as lf:
        try:
            p = subprocess.Popen(full, stdout=subprocess.PIPE, stderr=lf, stdin=subprocess.PIPE if stdin_frames is not None else subprocess.DEVNULL)
        except FileNotFoundError:
            raise GifError("ffmpeg is not installed on this machine.")
        killed = {"x": False}

        def watch():
            t0 = time.monotonic()
            while p.poll() is None:
                if (cancel and cancel()) or time.monotonic() - t0 > timeout:
                    killed["x"] = True
                    p.kill()
                    return
                time.sleep(0.1)
        w = threading.Thread(target=watch, daemon=True)
        w.start()
        pump = None
        if stdin_frames is not None:
            def feed():
                try:
                    n = 0
                    for raw in stdin_frames:
                        if killed["x"]:
                            break
                        p.stdin.write(raw)
                        n += 1
                        if on_progress and total:
                            on_progress(min(n / total, 1.0))
                except (OSError, ValueError):
                    pass
                finally:
                    try:
                        p.stdin.close()
                    except OSError:
                        pass
            pump = threading.Thread(target=feed, daemon=True)
            pump.start()
        for line in p.stdout:
            if stdin_frames is None and line.startswith(b"frame=") and on_progress and total:
                try:
                    on_progress(min(int(line[6:]) / total, 1.0))
                except ValueError:
                    pass
        p.wait()
        if pump:
            pump.join(5)
    if cancel and cancel():
        raise Cancelled("Cancelled.")
    if killed["x"]:
        raise GifError("The encoder took too long and was stopped.")
    if p.returncode != 0:
        try:
            with open(log, "rb") as f:
                txt = f.read()[-600:].decode(errors="replace").strip()
        except OSError:
            txt = ""
        raise GifError("The encoder failed: " + (txt or f"exit code {p.returncode}"))


def _src_filter(src, start, length, W, H, fps):
    """-> (input args, -vf string) turning a FileSource into scaled, constant-fps frames."""
    p = src.p
    pre = []
    if p.get("alpha") and p.get("codec") in ("vp8", "vp9"):
        pre += ["-c:v", "libvpx-vp9" if p["codec"] == "vp9" else "libvpx"]
    if p["kind"] == "image":
        pre += ["-loop", "1"]
    elif src.avail and start + length > src.avail + 0.02:
        pre += ["-stream_loop", "-1"]
    if start and p["kind"] != "image":
        pre += ["-ss", f"{start:.3f}"]
    hdr = M._HDR.rsplit(",format=yuv420p", 1)[0] + "," if p.get("hdr") else ""
    scale = f"scale={W}:{H}:flags=lanczos"
    if p.get("alpha") or p["kind"] == "image":
        vf = f"[0:v]{hdr}fps={fps},{scale},format=rgba[s];color=c={DARK}:s={W}x{H}:r={fps}[b];[b][s]overlay=shortest=1:format=auto,format=bgr0"
        return pre, ("fc", vf)
    return pre, ("vf", f"{hdr}fps={fps},{scale},setsar=1,format=bgr0")


def _intermediate(src, start, length, s, W, H, work, on_progress, cancel):
    """Stage A: lossless frames at the target size/fps. Returns (path, frame count)."""
    fps = s["fps"]
    n = max(1, int(round(length * fps)))
    out = os.path.join(work, "inter.mkv")
    enc = ["-c:v", "ffv1", "-pix_fmt", "bgr0", "-an", "-map_metadata", "-1"]
    if isinstance(src, FileSource):
        pre, (how, vf) = _src_filter(src, start, length, W, H, fps)
        cmd = [FFMPEG, "-y", *M.SAFE, *pre, "-i", src.path, *(["-filter_complex", vf] if how == "fc" else ["-vf", vf]), "-frames:v", str(n), *enc, out]
        _run(cmd, work, total=n, on_progress=on_progress, cancel=cancel)
        return out, n

    def raw():
        held = None
        for i in range(n):
            if cancel and cancel():
                raise Cancelled("Cancelled.")
            t = min(start + i / fps, src.natural)
            if src.still and held is not None:
                yield held
                continue
            im = src.fn(t, W, H).convert("RGB")
            if im.size != (W, H):
                im = im.resize((W, H))
            held = im.tobytes()
            yield held
    cmd = [FFMPEG, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", *enc, out]
    _run(cmd, work, total=n, on_progress=on_progress, cancel=cancel, stdin_frames=raw())
    return out, n


def _mode_pass(inter, n, mode, work, cancel):
    if mode == "loop" or n < 2:
        return inter, n
    out = os.path.join(work, "inter2.mkv")
    if mode == "reverse":
        fc, m = "[0:v]reverse[v]", n
    else:
        m = n + max(n - 2, 0)
        fc = f"[0:v]split[f][r];[r]reverse,trim=start_frame=1:end_frame={max(n - 1, 1)},setpts=PTS-STARTPTS[rr];[f][rr]concat=n=2:v=1[v]" if n > 2 else "[0:v]null[v]"
    _run([FFMPEG, "-y", "-i", inter, "-filter_complex", fc, "-map", "[v]", "-c:v", "ffv1", "-pix_fmt", "bgr0", out], work, cancel=cancel)
    return out, m


def _gif_pass(inter, n, s, out, work, on_progress, cancel):
    mode = PALETTES[s["palette"]][1]
    if mode == "single":                                                    # one palette per frame: a numbered picture sequence, paletteuse new=1
        pal_in = ["-framerate", str(s["fps"]), "-i", os.path.join(work, "pal_%05d.png")]
        _run([FFMPEG, "-y", "-i", inter, "-vf", f"palettegen=max_colors={s['colors']}:stats_mode=single", "-f", "image2", os.path.join(work, "pal_%05d.png")], work, cancel=cancel)
        pu = f"paletteuse=dither={DITHERS[s['dither']][1]}:diff_mode=rectangle:new=1"
    else:
        pal = os.path.join(work, "pal.png")
        _run([FFMPEG, "-y", "-i", inter, "-vf", f"palettegen=max_colors={s['colors']}:stats_mode={mode}", "-update", "1", pal], work, cancel=cancel)
        pal_in = ["-i", pal]
        pu = f"paletteuse=dither={DITHERS[s['dither']][1]}:diff_mode=rectangle"
    _run([FFMPEG, "-y", "-i", inter, *pal_in, "-filter_complex", f"[0:v][1:v]{pu}", "-loop", "0" if s["loop"] else "-1", "-f", "gif", out], work, total=n, on_progress=on_progress, cancel=cancel)


def encode(src, start, length, s, out, work_root, on_progress=None, cancel=None):
    """The whole chain. Writes `out` atomically (via out + '.part'); returns {'bytes','frames','w','h'}. Raises GifError / Cancelled; nothing is left at `out` on failure."""
    s = clean_settings(s)
    W, H = out_size(src.w, src.h, s["width"])
    os.makedirs(work_root, exist_ok=True)
    work = tempfile.mkdtemp(dir=work_root, prefix="job_")
    part = out + ".part"
    prog = (lambda a, b: (lambda x: on_progress and on_progress(a + (b - a) * x)))
    try:
        inter, n = _intermediate(src, start, length, s, W, H, work, prog(0.0, 0.5), cancel)
        inter, n2 = _mode_pass(inter, n, s["mode"], work, cancel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        _gif_pass(inter, n2, s, part, work, prog(0.5, 0.97), cancel)
        size = os.path.getsize(part)
        if size == 0:
            raise GifError("The encoder made an empty file.")
        os.replace(part, out)
        if on_progress:
            on_progress(1.0)
        return {"bytes": size, "frames": n2, "w": W, "h": H}
    except OSError as e:
        raise GifError(f"Could not write the GIF ({e.strerror or e}). Check the free disk space.")
    finally:
        for f in (part,):
            try:
                os.remove(f)
            except OSError:
                pass
        shutil.rmtree(work, ignore_errors=True)


# ------------------------------------------------------------------ estimate: model, then measured samples
_COL = {64: 0.78, 128: 0.89, 256: 1.0}
_DIT = {"none": 0.7, "bayer": 1.0, "floyd": 1.4, "sierra": 1.3}
_PAL = {"clip": 1.0, "full": 1.0, "frame": 1.25}


def model_bytes(s, w, h, frames, factor=1.0):
    """Instant guess (UNMEASURED constants from research/login_colab_gif.md section 4, then scaled by `factor` = measured/model on a sample)."""
    px = w * h
    per = px * 0.085 * _COL[s["colors"]] * _DIT[s["dither"]] * _PAL[s["palette"]]
    first = px * 0.30 * _COL[s["colors"]]
    return int((first + per * max(frames - 1, 0)) * factor + 800 + (768 if s["palette"] != "frame" else 768 * frames))


def sample_estimate(src, start, length, s, work_root, cancel=None):
    """Real encode of two short samples (about 4 frames and about 1 s) taken from the middle of the range at the exact settings. -> {'first','delta','overhead'} bytes;
    size = first + delta x (frames - 1). Cached by the caller."""
    s = clean_settings(s)
    s = {**s, "mode": "loop"}
    W, H = out_size(src.w, src.h, s["width"])
    total = max(1, int(round(length * s["fps"])))
    big = min(total, max(6, s["fps"]))
    small = max(1, min(3, big - 1)) if big > 1 else 1
    mid = start + max(0.0, (length - big / s["fps"]) / 2)
    sizes = []
    for k in (small, big):
        out = os.path.join(work_root, f".est_{os.getpid()}_{threading.get_ident()}_{k}.gif")
        try:
            r = encode(src, mid, k / s["fps"], s, out, work_root, cancel=cancel)
            sizes.append((r["frames"], r["bytes"]))
        finally:
            try:
                os.remove(out)
            except OSError:
                pass
    (n1, b1), (n2, b2) = sizes
    if n2 > n1 and b2 > b1:
        delta = (b2 - b1) / (n2 - n1)
        first = max(b1 - delta * (n1 - 1), delta)
    else:
        delta, first = b2 / max(n2, 1), b2 / max(n2, 1)
    return {"first": first, "delta": delta, "n_big": n2, "b_big": b2}


def estimate_from_sample(sm, frames):
    return int(sm["first"] + sm["delta"] * max(frames - 1, 0))


def candidates(target_bytes, base, w_src, h_src, frames_for, factor):
    """Settings ordered from best quality to smallest whose MODEL size (x factor) fits target_bytes. frames_for(fps) -> frames. Returns the list (best first)."""
    out = []
    for width in sorted(WIDTHS, reverse=True):
        for fps in sorted(FPS, reverse=True):
            for col in sorted(COLORS, reverse=True):
                c = {**base, "width": width, "fps": fps, "colors": col}
                w, h = out_size(w_src, h_src, width)
                out.append((model_bytes(c, w, h, frames_for(fps), factor), c))
    # quality order: width first, then fps, then colours (the loops above), keeping only those that fit
    return [c for b, c in out if b <= target_bytes]


def make_strip(src, total, n, out, work_root):
    """One PNG, n small pictures side by side (44 px tall), spread over `total` seconds of the source. Atomic."""
    from PIL import Image
    os.makedirs(work_root, exist_ok=True)
    work = tempfile.mkdtemp(dir=work_root, prefix="strip_")
    H = 44
    W = max(2, int(round(H * src.w / max(src.h, 1))) // 2 * 2)
    part = out + ".part.png"
    try:
        sheet = Image.new("RGB", (W * n, H), (24, 22, 20))
        for i in range(n):
            t = min((i + 0.5) * total / n, max(total - 0.05, 0))
            if isinstance(src, FrameSource):
                im = src.fn(min(t, src.natural), W, H).convert("RGB")
            else:
                p = os.path.join(work, f"f{i}.png")
                pre = ["-loop", "1"] if src.p["kind"] == "image" else (["-ss", f"{min(t, (src.avail or t)):.3f}"] if t else [])
                _run([FFMPEG, "-y", *M.SAFE, *pre, "-i", src.path, "-frames:v", "1", "-vf", f"scale={W}:{H}:flags=fast_bilinear", p], work)
                im = Image.open(p).convert("RGB")
            sheet.paste(im.resize((W, H)), (i * W, 0))
        sheet.save(part, "PNG")
        os.replace(part, out)
        return out
    except OSError as e:
        raise GifError(f"Could not write the strip ({e.strerror or e}).")
    finally:
        try:
            os.remove(part)
        except OSError:
            pass
        shutil.rmtree(work, ignore_errors=True)


# ------------------------------------------------------------------ MP4 copy (YouTube takes MP4, not GIF)
def mp4_from_gif(gif, out, work_root, loops=1):
    """Even-sized yuv420p H.264 copy of the GIF (research/login_colab_gif.md: TESTED with -stream_loop). Atomic."""
    os.makedirs(work_root, exist_ok=True)
    work = tempfile.mkdtemp(dir=work_root, prefix="mp4_")
    part = out + ".part"
    try:
        cmd = [FFMPEG, "-y", *(["-stream_loop", str(loops - 1)] if loops > 1 else []), "-i", os.path.abspath(gif), "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2:flags=neighbor,setsar=1,format=yuv420p",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", "-f", "mp4", part]
        _run(cmd, work)
        os.replace(part, out)
        return out
    except OSError as e:
        raise GifError(f"Could not write the MP4 copy ({e.strerror or e}).")
    finally:
        try:
            os.remove(part)
        except OSError:
            pass
        shutil.rmtree(work, ignore_errors=True)


# ------------------------------------------------------------------ cache
class Cache:
    """<video>/exports/.cache: finished GIFs and preview files by key. Oldest are dropped beyond `limit` bytes (a dot folder: not listed, not synced, not exported)."""
    def __init__(self, folder, limit=300 * 1024 * 1024):
        self.dir, self.limit = folder, limit

    def path(self, key, ext="gif"):
        return os.path.join(self.dir, f"{key}.{ext}")

    def has(self, key, ext="gif"):
        p = self.path(key, ext)
        return p if os.path.isfile(p) and os.path.getsize(p) > 0 else None

    def trim(self):
        try:
            files = [os.path.join(self.dir, f) for f in os.listdir(self.dir) if os.path.isfile(os.path.join(self.dir, f)) and not f.endswith(".part")]
        except OSError:
            return
        files.sort(key=lambda p: os.path.getmtime(p))
        total = sum(os.path.getsize(p) for p in files)
        while files and total > self.limit:
            p = files.pop(0)
            total -= os.path.getsize(p)
            try:
                os.remove(p)
            except OSError:
                pass


# ------------------------------------------------------------------ one job at a time
class Jobs:
    """One background encode per video. start(key, fn) refuses a second job (a double click of the same settings returns the running one). fn(progress, cancel) -> result dict."""
    def __init__(self):
        self.lock = threading.Lock()
        self.cancel_ev = threading.Event()
        self.state = {"state": "idle"}
        self.thread = None

    def running(self):
        return self.state.get("state") == "running"

    def start(self, key, fn, meta=None):
        with self.lock:
            if self.running():
                if self.state.get("key") == key:
                    return self.snapshot(), False
                raise GifError("A GIF is already being made. Wait for it or cancel it.")
            self.cancel_ev.clear()
            self.state = {"state": "running", "key": key, "progress": 0.0, "t0": time.time(), "result": None, "error": None, "meta": meta or {}, "stage": "Encoding"}

            def run():
                def prog(x):
                    self.state["progress"] = round(x, 3)
                try:
                    r = fn(prog, self.cancel_ev.is_set)
                    self.state.update(state="done", result=r, progress=1.0)
                except Cancelled:
                    self.state.update(state="cancelled", error="Cancelled. Nothing was saved.")
                except GifError as e:
                    self.state.update(state="failed", error=str(e))
                except Exception as e:                                  # never lose a job to an unexpected error: it becomes a message
                    self.state.update(state="failed", error=f"Unexpected error: {e}")
                self.state["t1"] = time.time()
            self.thread = threading.Thread(target=run, daemon=True)
            self.thread.start()
        return self.snapshot(), True

    def cancel(self):
        self.cancel_ev.set()

    def snapshot(self):
        s = dict(self.state)
        if s.get("state") == "running":
            s["elapsed"] = round(time.time() - s["t0"], 1)
        elif "t1" in s:
            s["elapsed"] = round(s["t1"] - s["t0"], 1)
        return s

    def join(self, timeout=60):
        if self.thread:
            self.thread.join(timeout)
