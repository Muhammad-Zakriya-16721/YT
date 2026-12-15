"""User-supplied media (pictures, GIFs, video clips made in ChatGPT / Google Flow or by the user): validate, store, normalise.

Files from the user are UNTRUSTED input to ffmpeg. Rules enforced here:
- ffprobe / ffmpeg run with `-protocol_whitelist file` (no network, no concat:/subfile: tricks), absolute paths only, no shell, no client file name in any path;
- size, duration, pixel, frame-rate and GIF-frame caps are checked BEFORE any frame is decoded (ffprobe reads headers only);
- only a short list of container/codec families is accepted (PNG, JPEG, WebP, GIF, MP4/MOV, WebM/MKV, AVI): anything else (ffconcat lists, playlists, audio, ...) is refused;
- the upload is copied to a temp name (with a byte cap while copying), validated AS A COPY, then renamed to a generated `<id>_<sha8>.<ext>`.

The ffmpeg chains in normalise_cmd are the ones tested in research/media_import_ux.md (VFR, 24->30 fps, portrait, rotation, GIF loop, HDR tone-map, VP9 alpha).
Registry: <video>/media.json (see Registry); files in <video>/media/."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
from fractions import Fraction

MAX_BYTES = 500 * 1024 * 1024
MAX_SECONDS = 120.0
MAX_PX = 4096
MAX_FPS = 60.0
MAX_GIF_FRAMES = 3600
PREVIEW_SECONDS = 60                    # the 480p preview mp4 covers at most the first minute
KINDS = ("image", "video", "gif")
ORIGINS = ("ai_chatgpt", "ai_flow", "ai_local", "own", "other")   # ai_local = made on the Colab GPU by the app itself (studio/broll.py)
AI_ORIGINS = ("ai_chatgpt", "ai_flow", "ai_local")
AI_CLASSES = ("photoreal", "stylised", "none")
HDR_TRANSFERS = ("smpte2084", "arib-std-b67")
SAFE = ["-protocol_whitelist", "file"]
FFPROBE, FFMPEG = "ffprobe", "ffmpeg"
CHAIN_VERSION = 1                       # bump when a filter chain below changes (render cache keys include it)

# container family (ffprobe format_name) -> (kind, extension). Stills come through ffprobe as image2 / *_pipe.
_FORMATS = {
    "png_pipe": ("image", ".png"), "jpeg_pipe": ("image", ".jpg"), "webp_pipe": ("image", ".webp"), "image2": ("image", None),
    "gif": ("gif", ".gif"),
    "mov,mp4,m4a,3gp,3g2,mj2": ("video", ".mp4"), "matroska,webm": ("video", None), "avi": ("video", ".avi"),
}
_STILL_CODECS = {"png": ".png", "mjpeg": ".jpg", "webp": ".webp"}


class MediaError(ValueError):
    """A refusal with a message a person can act on."""


# ------------------------------------------------------------------ probing and validation
def _run(cmd, timeout=120):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise MediaError("the file took too long to read: it was refused")
    except FileNotFoundError:
        raise MediaError("ffmpeg is not installed on this machine")


def _frac(s):
    try:
        f = Fraction(s)
        return float(f) if f.denominator else 0.0
    except (ValueError, ZeroDivisionError, TypeError):
        return 0.0


def probe(path, count_packets=False):
    """ffprobe summary of the first video stream: kind, codec, w, h (stored size), display_w/display_h (after rotation), rotation, fps (average), duration, frames,
    pix_fmt, color_transfer, hdr, alpha, size_bytes. Raises MediaError for anything that is not an accepted picture / GIF / video."""
    path = os.path.abspath(path)
    cmd = [FFPROBE, "-v", "error", *SAFE, "-probesize", "10000000", "-analyzeduration", "10000000", "-print_format", "json", "-show_format", "-show_streams"]
    if count_packets:
        cmd.append("-count_packets")
    r = _run(cmd + ["-i", path])
    if r.returncode != 0:
        raise MediaError("this file is not a readable picture, GIF or video")
    try:
        j = json.loads(r.stdout)
    except ValueError:
        raise MediaError("this file is not a readable picture, GIF or video")
    fmt = (j.get("format") or {}).get("format_name", "")
    if fmt not in _FORMATS:
        raise MediaError(f"this kind of file is not accepted ({fmt.split(',')[0] or 'unknown'}): use a PNG, JPEG, WebP, GIF, MP4/MOV, WebM or MKV file")
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")), None)
    if v is None:
        raise MediaError("this file has no video or picture stream")
    kind, ext = _FORMATS[fmt]
    codec = v.get("codec_name", "")
    if kind == "image":
        ext = ext or _STILL_CODECS.get(codec)
        if ext is None:
            raise MediaError(f"this kind of picture is not accepted ({codec}): use PNG, JPEG or WebP")
    elif fmt == "matroska,webm":
        ext = ".webm" if codec in ("vp8", "vp9", "av1") else ".mkv"
    w, h = int(v.get("width") or 0), int(v.get("height") or 0)
    rot = 0
    for sd in v.get("side_data_list") or []:
        if "rotation" in sd:
            rot = int(round(float(sd["rotation"])))
    if not rot and (v.get("tags") or {}).get("rotate"):
        try:
            rot = int(float(v["tags"]["rotate"]))
        except ValueError:
            pass
    rot %= 360
    swap = rot in (90, 270)
    dur = 0.0
    for src in ((j.get("format") or {}), v):
        try:
            dur = float(src.get("duration") or 0) or dur
        except ValueError:
            pass
    fps = _frac(v.get("avg_frame_rate")) or _frac(v.get("r_frame_rate"))     # r_frame_rate says 60 for a 37 fps average VFR clip: the AVERAGE is what plays
    try:
        frames = int(v.get("nb_read_packets") or v.get("nb_frames") or 0)
    except ValueError:
        frames = 0
    tr = v.get("color_transfer", "")
    pix = v.get("pix_fmt", "")
    tags = v.get("tags") or {}
    return {"kind": kind, "ext": ext, "format": fmt, "codec": codec, "w": w, "h": h, "display_w": h if swap else w, "display_h": w if swap else h, "rotation": rot,
            "fps": round(fps, 3), "duration": round(dur, 3), "frames": frames, "pix_fmt": pix, "color_transfer": tr, "hdr": tr in HDR_TRANSFERS,
            "alpha": pix.startswith(("yuva", "rgba", "bgra", "argb", "abgr", "gbrap", "pal8")) and kind != "gif" or str(tags.get("alpha_mode", "")) == "1"}


def check_limits(p, size_bytes, max_gif_frames=MAX_GIF_FRAMES):
    """Raises MediaError when probe p breaks a limit. HDR is allowed (flagged, tone-mapped later)."""
    if size_bytes > MAX_BYTES:
        raise MediaError(f"the file is {size_bytes / 1e6:.0f} MB, the limit is {MAX_BYTES // 1024 // 1024} MB")
    dw, dh = p["display_w"], p["display_h"]
    if dw <= 0 or dh <= 0:
        raise MediaError("this file has no readable picture size")
    if max(p["w"], p["h"]) > MAX_PX:
        raise MediaError(f"the picture is {p['w']}x{p['h']} px, the limit is {MAX_PX} px on either side")
    if p["kind"] != "image":
        if p["duration"] > MAX_SECONDS:
            raise MediaError(f"the clip is {p['duration']:.0f} s long, the limit is {MAX_SECONDS:.0f} s")
        if p["fps"] > MAX_FPS:
            raise MediaError(f"the clip runs at {p['fps']:.0f} frames per second, the limit is {MAX_FPS:.0f}")
        if p["kind"] == "gif" and p["frames"] > max_gif_frames:
            raise MediaError(f"the GIF has {p['frames']} frames, the limit is {max_gif_frames}")


def hdr_note(p):
    return "HDR clip: it will be converted to normal colours (SDR) when the video is rendered; check the colours in the preview" if p.get("hdr") else ""


# ------------------------------------------------------------------ the normalising chain (shared by the preview here and the renderer)
_TAIL = "setsar=1,fps={fps},scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
_HDR = "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
_DARK = "0x1e1c1a"                                                      # the app's dark card colour: transparent clips are flattened onto it


def normalise_cmd(src, out, p, W, H, fps=30, fit="fill", in_s=0.0, frames=None, speed=1.0, loop=False, seconds=None, extra_out=None):
    """ffmpeg argv that turns any accepted clip into exactly `frames` frames (or `seconds` of footage when frames is None) of W x H, constant `fps`, yuv420p, BT.709 tv range,
    audio dropped, metadata dropped. fit 'fill' = scale to cover then crop; 'fit' = whole picture centred on a dimmed, blurred copy of itself. speed<1 slows (setpts), loop repeats
    the source (GIF), frames pads by holding the last frame (tpad). Rotation metadata is honoured by ffmpeg itself (never -noautorotate). HDR is tone-mapped; VP9 alpha is flattened."""
    pre = []
    if p.get("alpha") and p.get("codec") in ("vp8", "vp9"):
        pre += ["-c:v", "libvpx-vp9" if p["codec"] == "vp9" else "libvpx"]          # the native decoder drops the alpha channel
    if loop:
        pre += ["-stream_loop", "-1"]                                   # repeat the source (a GIF, or a clip set to loop); `frames` / `seconds` ends the output
    if in_s:
        pre += ["-ss", f"{in_s:.3f}"]
    cmd = [FFMPEG, "-y", "-nostdin", "-hide_banner", "-loglevel", "error", *SAFE, *pre, "-i", os.path.abspath(src)]
    hdr = _HDR + "," if p.get("hdr") else ""
    slow = f"setpts={1 / speed:.5f}*PTS," if speed != 1.0 else ""
    cover = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"
    tail = _TAIL.format(fps=fps) + (",tpad=stop_mode=clone:stop_duration=60" if frames else "")
    if p.get("alpha"):
        vf = [f"[0:v]{hdr}{slow}scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,format=yuva420p[s]", f"color=c={_DARK}:s={W}x{H}:r={fps}[b]",
              f"[b][s]overlay=(W-w)/2:(H-h)/2:shortest=1:format=auto,{tail}"]
        graph = ["-filter_complex", ";".join(vf)]
    elif fit == "fit":
        bg = f"[a]{cover},scale=iw/8:ih/8,boxblur=6:2,scale={W}:{H},eq=brightness=-0.15[bg]"
        fg = f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg]"
        graph = ["-filter_complex", f"[0:v]{hdr}{slow}split[a][b];{bg};{fg};[bg][fg]overlay=(W-w)/2:(H-h)/2,{tail}"]
    else:
        graph = ["-vf", f"{hdr}{slow}{cover},{tail}"]
    lim = ["-frames:v", str(frames)] if frames else (["-t", f"{seconds:.3f}"] if seconds else [])
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
    return cmd + graph + ["-an", "-map_metadata", "-1", *lim, "-r", str(fps), *enc, *(extra_out or []), os.path.abspath(out)]


def _even(n):
    return max(2, int(n) // 2 * 2)


def preview_size(p, height=480):
    """Display size scaled to `height` rows, even numbers."""
    w, h = p["display_w"], p["display_h"]
    return _even(round(w * min(height, h) / h)), _even(min(height, h))


def make_poster(path, p, out, height=480):
    """One JPEG frame, `height` rows tall (never larger than the source), upright."""
    out = os.path.abspath(out)
    if p["kind"] == "image":
        from PIL import Image, ImageOps
        Image.MAX_IMAGE_PIXELS = MAX_PX * MAX_PX
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            im = im.convert("RGBA") if im.mode in ("P", "LA", "RGBA", "PA") else im.convert("RGB")
            if im.mode == "RGBA":
                bg = Image.new("RGB", im.size, (30, 28, 26))
                bg.paste(im, mask=im.split()[3])
                im = bg
            if im.height > height:
                im = im.resize((max(2, round(im.width * height / im.height)), height), Image.LANCZOS)
            im.save(out, "JPEG", quality=85)
        return out
    w, h = preview_size(p, height)
    t = min(1.0, p["duration"] / 2) if p["duration"] else 0
    tone = (_HDR + ",") if p.get("hdr") else ""
    r = _run([FFMPEG, "-y", "-nostdin", "-hide_banner", "-loglevel", "error", *SAFE, "-ss", f"{t:.2f}", "-i", os.path.abspath(path), "-frames:v", "1",
              "-vf", f"{tone}scale={w}:{h}:flags=lanczos,format=yuvj420p", "-q:v", "3", out])
    if r.returncode or not os.path.exists(out):
        raise MediaError("could not make a preview picture from this clip")
    return out


def make_preview(path, p, out, height=480):
    """480p mp4 made from the NORMALISED clip (constant 30 fps, BT.709, no audio; HDR tone-mapped, rotation honoured, GIF decoded), at most PREVIEW_SECONDS long. Atomic."""
    w, h = preview_size(p, height)
    secs = min(p["duration"] or PREVIEW_SECONDS, PREVIEW_SECONDS)
    part = out + ".part.mp4"
    cmd = normalise_cmd(path, part, p, w, h, fps=30, fit="fill", seconds=secs, extra_out=["-movflags", "+faststart"])
    cmd[cmd.index("-crf") + 1] = "26"
    r = _run(cmd, timeout=600)
    if r.returncode or not os.path.exists(part):
        if os.path.exists(part):
            os.remove(part)
        raise MediaError("could not make a preview clip from this file")
    os.replace(part, out)
    return out


# ------------------------------------------------------------------ shot-length policy
def shot_policy(src_s, shot_s, mode, kind):
    """What to do when a clip meets a shot of a different length (research/media_import_ux.md): footage left after the in-point `src_s`, shot length `shot_s`.
    -> {"speed": playback speed (<1 = slower), "loop": bool, "hold": freeze the last frame for the rest, "note": plain-text explanation ('' when it simply fits)}.
    Long enough: trim. A little short (<= 20 %), mode hold: slowed to fit (never below 0.8x). Else mode hold: last frame holds; loop: plays again (GIF default); slow: slowed down to 0.5x at most, then holds."""
    mode = mode or ("loop" if kind == "gif" else "hold")
    src_s = max(src_s, 0.04)
    if src_s >= shot_s - 0.02:
        return {"speed": 1.0, "loop": False, "hold": False, "note": ""}
    head = f"clip {src_s:.1f} s, shot {shot_s:.1f} s: "
    if mode == "loop":
        return {"speed": 1.0, "loop": True, "hold": False, "note": head + "it plays again from the start"}
    if mode == "slow":
        speed = max(src_s / shot_s, 0.5)
        hold = src_s / speed < shot_s - 0.02
        return {"speed": speed, "loop": False, "hold": hold, "note": head + f"slowed to {speed * 100:.0f}%" + (f", then the last frame holds for {shot_s - src_s / speed:.1f} s" if hold else "")}
    if src_s >= 0.8 * shot_s:
        speed = src_s / shot_s
        return {"speed": speed, "loop": False, "hold": False, "note": head + f"slowed to {speed * 100:.0f}% to fill the shot"}
    return {"speed": 1.0, "loop": False, "hold": True, "note": head + f"the last frame holds for {shot_s - src_s:.1f} s"}


def source_seconds(entry, in_s):
    """Footage available after the in-point for a registry entry (pictures count as endless)."""
    d = (entry.get("probe") or {}).get("duration") or 0.0
    return float("inf") if entry.get("kind") == "image" else max(d - float(in_s or 0), 0.0)


# ------------------------------------------------------------------ labels and entries
def default_label(kind, ai_class, origin=None):
    """On-screen tag for AI media: photoreal AI gets one by default (editable later); stylised / none get none."""
    if ai_class != "photoreal":
        return ""
    return "AI-generated video" if kind in ("video", "gif") else "AI illustration"


def clean_name(s, n=80):
    s = "".join(" " if c in "\r\n\t" else c for c in str(s or ""))
    s = "".join(c for c in s if c.isprintable())
    return " ".join(s.split())[:n]


def _check_fields(f):
    """Validates user-set fields in place (returns the cleaned dict). origin/ai_class may be None (not decided yet); origin 'other' needs a licence note."""
    out = dict(f)
    if out.get("origin") not in (None, *ORIGINS):
        raise MediaError(f"origin must be one of: {', '.join(ORIGINS)}")
    if out.get("ai_class") not in (None, *AI_CLASSES):
        raise MediaError(f"ai_class must be one of: {', '.join(AI_CLASSES)}")
    for k, n in (("tool_note", 200), ("prompt_text", 4000), ("label", 60), ("licence_note", 300)):
        if out.get(k) is not None:
            out[k] = clean_name(out[k], n) if k != "prompt_text" else " ".join(str(out[k] or "").split())[:n]
    return out


CREDIT_KEYS = (("licence", 40), ("author", 120), ("title", 160), ("url", 400), ("source", 200))


def clean_credit(c):
    """The structured credit of a file that came from the Library: {licence, author, title, url, source} (strings, trimmed). None when empty. Package prints it (Session.credit_entries)."""
    if not c:
        return None
    if not isinstance(c, dict) or set(c) - {k for k, _ in CREDIT_KEYS}:
        raise MediaError("credit holds only: " + ", ".join(k for k, _ in CREDIT_KEYS))
    out = {k: clean_name(c.get(k), n) for k, n in CREDIT_KEYS if c.get(k)}
    return out or None


def _need_licence(entry):
    if entry.get("origin") == "other" and not (entry.get("licence_note") or "").strip():
        raise MediaError("origin 'other' needs a licence note: say where the file comes from and why you may use it")


# ------------------------------------------------------------------ registry
class Registry:
    """<video>/media.json: {"next": n, "items": [entry, ...]} plus the files in <video>/media/. Entries:
    id (m1, m2, ... never reused), kind, file (relative to the video folder), poster, preview, probe, origin, tool_note, prompt_text, ai_class, label, licence_note, orig_name, sha8, added."""

    def __init__(self, video_dir, enq=None, lock=None):
        self.dir, self.enq, self.lock = video_dir, enq or (lambda rel: None), lock or threading.RLock()
        self.path = os.path.join(video_dir, "media.json")
        self.media_dir = os.path.join(video_dir, "media")

    # ---- persistence
    def _load(self):
        from . import store
        try:
            d = store.read_json(self.path, {"next": 1, "items": []}, sticky=True)           # damaged = refuse (B3): the old registry is never replaced by an empty one
        except store.DamagedFile as e:
            raise MediaError(f"Not saved: media list damaged. {e}")
        if not isinstance(d.get("items"), list):
            os.replace(self.path, self.path + ".damaged")
            raise MediaError("Not saved: media list damaged (no items list). The raw file was kept as media.json.damaged.")
        return d

    def _save(self, d):
        from . import store
        store.atomic_write_json(self.path, d)
        self.enq("media.json")

    def items(self):
        return self._load()["items"]

    def get(self, mid):
        return next((e for e in self.items() if e["id"] == mid), None)

    def abs(self, rel):
        from . import store
        return store.safe_join(self.dir, rel)

    # ---- import
    def import_file(self, src, orig_name="", origin=None, tool_note="", prompt_text="", ai_class=None, label=None, licence_note="", max_gif_frames=MAX_GIF_FRAMES, credit=None):
        """Copies the upload into <video>/media/ under a generated name, validates the COPY, makes the poster (and the preview for video / GIF), registers it. Returns the entry.
        Nothing is left behind when it is refused. origin / ai_class may still be empty (the card asks for them); origin 'other' needs licence_note."""
        fields = _check_fields({"origin": origin, "tool_note": tool_note, "prompt_text": prompt_text, "ai_class": ai_class, "label": label, "licence_note": licence_note})
        _need_licence(fields)
        credit = clean_credit(credit)
        if not os.path.isfile(src):
            raise MediaError("the uploaded file is gone: upload it again")
        size = os.path.getsize(src)
        if size > MAX_BYTES:
            raise MediaError(f"the file is {size / 1e6:.0f} MB, the limit is {MAX_BYTES // 1024 // 1024} MB")        # refused before a byte is read
        os.makedirs(self.media_dir, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.media_dir, prefix=".upload_", suffix=".part")
        made = [tmp]
        try:
            h, n = hashlib.sha256(), 0
            with os.fdopen(fd, "wb") as out, open(src, "rb") as inp:
                while True:
                    b = inp.read(1 << 20)
                    if not b:
                        break
                    n += len(b)
                    if n > MAX_BYTES:
                        raise MediaError(f"the file is larger than {MAX_BYTES // 1024 // 1024} MB")
                    h.update(b)
                    out.write(b)
                out.flush()
                os.fsync(out.fileno())
            p = probe(tmp)
            if p["kind"] == "gif":
                p = {**p, "frames": probe(tmp, count_packets=True)["frames"]}
            check_limits(p, n, max_gif_frames)
            sha8 = h.hexdigest()[:8]
            with self.lock:
                d = self._load()
                mid = f"m{d['next']}"
                base = f"{mid}_{sha8}"
                rel = f"media/{base}{p['ext']}"
                final = os.path.join(self.dir, rel)
                os.replace(tmp, final)
                made[:] = [final]
                poster_rel = f"media/{base}.poster.jpg"
                make_poster(final, p, os.path.join(self.dir, poster_rel))
                made.append(os.path.join(self.dir, poster_rel))
                preview_rel = None
                if p["kind"] != "image":
                    preview_rel = f"media/{base}.preview.mp4"
                    make_preview(final, p, os.path.join(self.dir, preview_rel))
                    made.append(os.path.join(self.dir, preview_rel))
                entry = {"id": mid, "kind": p["kind"], "file": rel, "poster": poster_rel, "preview": preview_rel, "probe": {k: v for k, v in p.items() if k != "ext"}, "sha8": sha8,
                         "orig_name": clean_name(orig_name), "added": _today(), **fields, **({"credit": credit} if credit else {})}
                if entry["label"] is None:
                    entry["label"] = default_label(p["kind"], entry["ai_class"], entry["origin"])
                d["items"].append(entry)
                d["next"] += 1
                self._save(d)
                made.clear()
            for r in (rel, poster_rel):
                self.enq(r)
            return entry
        except Exception:
            for f in made:
                try:
                    os.remove(f)
                except OSError:
                    pass
            raise

    # ---- edit / remove
    def update(self, mid, **fields):
        """Sets origin, ai_class, label, tool_note, prompt_text, licence_note. Re-validates. Changing ai_class refills an unedited default label."""
        f = _check_fields({k: v for k, v in fields.items() if k in ("origin", "ai_class", "label", "tool_note", "prompt_text", "licence_note")})
        with self.lock:
            d = self._load()
            e = next((x for x in d["items"] if x["id"] == mid), None)
            if e is None:
                raise MediaError(f"there is no media {mid}")
            was_default = e.get("label") == default_label(e["kind"], e.get("ai_class"), e.get("origin"))
            new = {**e, **f}
            _need_licence(new)
            if "ai_class" in f and "label" not in f and was_default:
                new["label"] = default_label(e["kind"], new.get("ai_class"), new.get("origin"))
            e.update(new)
            self._save(d)
            return dict(e)

    def remove(self, mid):
        """Deletes the entry and its files. (A beat that still uses it is blocked by check_ready until another is chosen.)"""
        with self.lock:
            d = self._load()
            e = next((x for x in d["items"] if x["id"] == mid), None)
            if e is None:
                raise MediaError(f"there is no media {mid}")
            d["items"] = [x for x in d["items"] if x["id"] != mid]
            self._save(d)
        for rel in (e["file"], e.get("poster"), e.get("preview")):
            if rel:
                try:
                    os.remove(os.path.join(self.dir, rel))
                except OSError:
                    pass
        return e

    def ensure_derived(self, mid):
        """Rebuilds a missing poster / preview from the original (after a restore from Drive they are not synced). Returns the entry."""
        e = self.get(mid)
        if e is None:
            raise MediaError(f"there is no media {mid}")
        src = os.path.join(self.dir, e["file"])
        if not os.path.exists(src):
            raise MediaError(f"the file of media {mid} is missing from the project")
        p = {**e["probe"], "ext": None}
        if not os.path.exists(os.path.join(self.dir, e["poster"])):
            make_poster(src, p, os.path.join(self.dir, e["poster"]))
        if e.get("preview") and not os.path.exists(os.path.join(self.dir, e["preview"])):
            make_preview(src, p, os.path.join(self.dir, e["preview"]))
        return e


def _today():
    import time
    return time.strftime("%Y-%m-%d")


def content_key(entry):
    """Stable identity of a media file for render cache keys: its sha8 + the chain version."""
    return f"{entry['sha8']}:{CHAIN_VERSION}"
