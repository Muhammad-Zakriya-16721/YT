"""Video render: every shot becomes its own clip (slow zoom on a still, annotated shot, drawn diagram or placeholder), a few at a time, then one final\nffmpeg pass joins the clips, burns the ASS captions, normalises loudness and attaches the narration.\nWhy not one big filter graph: memory grew with the number of shots (measured about 80 MB per shot at 1080p, 130 MB at 1440p) and a crash lost everything.\nClips can be cached, so a crash resumes and a small edit re-renders only the changed shots.\n"""
import math
import os
import re
import subprocess

FONTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")   # Inter (OFL) ships with the app: Colab has none
UPSCALE = 4          # zoompan works on integer source pixels; a 4x upscaled source keeps slow moves smooth (agent test: naive 0.67 px jitter, 8000 px source 0.15)
SIZES = {"480p": (854, 480), "720p": (1280, 720), "1080p": (1920, 1080), "1440p": (2560, 1440)}


def _size(path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size


def frame_size(settings):
    """Output (width, height). 'aspect' 9:16 turns the 16:9 size around: 1080p is 1920x1080 landscape or 1080x1920 vertical (a Short)."""
    W, H = SIZES[settings.resolution]
    return (H, W) if getattr(settings, "aspect", "16:9") == "9:16" else (W, H)


def fit_for(iw, ih, W, H, limit=0.62):
    """The needs_fit rule on a plain width x height (also used for clips, whose size comes from ffprobe)."""
    a, t = iw / ih, W / H
    if t < 1 and a > 1.2:
        return False
    return (a / t if a < t else t / a) < limit


def needs_fit(path, W, H, limit=0.62):
    """True when a forced cover-crop to the video shape would throw away more than (1 - limit) of the image (portraits, panoramas).
    Exception: in a vertical video a landscape picture is FILLED (a centred, full-height window that drifts and zooms) because a small picture
    on blurred bars looks weak on a phone; ask for the bars per scene with `fit`."""
    return fit_for(*_size(path), W, H, limit)


def _extent(a):
    if a["kind"] == "arrow":
        return min(a["x"], a["x2"]), min(a["y"], a["y2"]), max(a["x"], a["x2"]), max(a["y"], a["y2"])
    if a.get("w"):
        return a["x"], a["y"], a["x"] + a["w"], a["y"] + a["h"]
    return a["x"] - 0.04, a["y"] - 0.04, a["x"] + 0.04, a["y"] + 0.04            # point-like cues: check, cross, number, label


def annotation_focus(sg, margin=0.35, min_size=0.3):
    """Crop (fractions) around all of a shot's annotations, grown by `margin` and never smaller than `min_size`, so cues on a landscape picture
    are inside the narrow vertical window without zooming into a few pixels."""
    ex = [_extent(a) for a in sg.annotations]
    x0, y0, x1, y1 = min(e[0] for e in ex), min(e[1] for e in ex), max(e[2] for e in ex), max(e[3] for e in ex)
    cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, max((x1 - x0) * (1 + 2 * margin), min_size), max((y1 - y0) * (1 + 2 * margin), min_size)
    w, h = min(w, 1.0), min(h, 1.0)
    return {"x": min(max(cx - w / 2, 0.0), 1 - w), "y": min(max(cy - h / 2, 0.0), 1 - h), "w": w, "h": h}


def cues_inside(sg, iw, ih, aspect, pad=0.02):
    """True when every annotation fits inside the window the video will show (the window region_px gives for sg.crop, as fractions)."""
    x, y, w, h = region_px(sg.crop, iw, ih, aspect)
    wx0, wy0, wx1, wy1 = x / iw - 1e-6, y / ih - 1e-6, (x + w) / iw + 1e-6, (y + h) / ih + 1e-6
    return all(e[0] >= wx0 + pad * (wx1 - wx0) and e[2] <= wx1 - pad * (wx1 - wx0) and e[1] >= wy0 and e[3] <= wy1
               for e in map(_extent, sg.annotations))


def make_fit(path, W, H, out):
    """16:9 (or 9:16) still of an awkwardly shaped picture: the whole picture, centred, over a dark blurred copy of itself.
    The background is cropped to the canvas shape BEFORE it is resized and blurred at quarter size, so huge or extreme pictures stay cheap."""
    from PIL import Image, ImageFilter
    im = Image.open(path).convert("RGB")
    CW, CH = W * 2, H * 2
    cw, ch = (im.width, int(im.width * CH / CW)) if im.width * CH >= im.height * CW else (int(im.height * CW / CH), im.height)       # cover box in picture pixels
    cw, ch = min(cw, im.width), min(ch, im.height)
    left, top = (im.width - cw) // 2, (im.height - ch) // 2
    small = im.crop((left, top, left + cw, top + ch)).resize((max(2, CW // 4), max(2, CH // 4)), Image.BILINEAR)
    bg = small.filter(ImageFilter.GaussianBlur(10)).resize((CW, CH), Image.BILINEAR)
    bg = Image.eval(bg, lambda v: int(v * 0.5))
    f = min(0.94 * CW / im.width, 0.94 * CH / im.height)
    fg = im.resize((max(2, int(im.width * f)), max(2, int(im.height * f))), Image.LANCZOS)
    bg.paste(fg, ((CW - fg.width) // 2, (CH - fg.height) // 2))
    bg.save(out, quality=93)
    return out


SAFE = __import__("re").compile(r"^[A-Za-z0-9_./+-]+$")


def ass_filter(ass_path, fonts_dir=None):
    """The ffmpeg ass filter argument, pointing libass at the bundled fonts so captions never fall back to a random system font.
    Both paths must be 'safe' (letters, digits, _ . / + -): ffmpeg's two-level filter quoting is easy to get wrong (a path with = ' or , broke
    the final pass), so the render copies them to a safe place first (safe_copy)."""
    fonts_dir = fonts_dir or FONTS_DIR
    for pth in (ass_path, fonts_dir):
        if not SAFE.match(pth):
            raise ValueError(f"unsafe path for the ass filter: {pth!r}")
    return f"ass={ass_path}:fontsdir={fonts_dir}"


def safe_copy(path, work, name):
    """`path` itself when it is already safe for a filter argument, else a copy (file or folder) inside `work` with a safe name."""
    import shutil
    if SAFE.match(path):
        return path
    dst = os.path.join(work, name)
    (shutil.copytree if os.path.isdir(path) else shutil.copy2)(path, dst)
    return dst


def region_px(crop, iw, ih, aspect=16 / 9):
    """Pixel box (x, y, w, h) for a crop given as fractions: grown to the video's shape around its centre, kept inside the image."""
    x, y, w, h = (crop["x"] * iw, crop["y"] * ih, crop["w"] * iw, crop["h"] * ih) if crop else (0, 0, iw, ih)
    cx, cy = x + w / 2, y + h / 2
    if w / h < aspect:
        w = h * aspect
    else:
        h = w / aspect
    k = min(1.0, iw / w, ih / h)                       # shrink to fit the image if growing overshot it
    w, h = w * k, h * k
    x, y = min(max(cx - w / 2, 0), iw - w), min(max(cy - h / 2, 0), ih - h)
    return int(round(x)), int(round(y)), max(2, int(w) // 2 * 2), max(2, int(h) // 2 * 2)


def _motion(mo, frames, W, H):
    """zoompan z/x/y expressions. d=frames, so progress = on/frames."""
    p = f"on/{max(frames, 1)}"
    if mo == "push":
        z, x, y = f"1+0.12*{p}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif mo == "pull":
        z, x, y = f"1.12-0.12*{p}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif mo == "pan":
        z, x, y = "1.1", f"(iw-iw/zoom)*{p}", "ih/2-(ih/zoom/2)"
    else:
        z, x, y = "1", "0", "0"
    return f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps=FPS"


BT709 = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"      # RGB/JPEG pictures to video with the BT.709 matrix (ffmpeg's default would be BT.601)
TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]   # YouTube recommends BT.709; players assume it for HD
CLIP_ARGS = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p"] + TAGS    # near-lossless intermediate; the final pass sets the real quality


def shot_frames(sg, fps):
    return round(sg.end * fps) - round(sg.start * fps)                           # cumulative rounding: no drift against the audio over many shots (0 = too short to show)


def shot_cmd(sg, path, W, H, fps, out, ffmpeg="ffmpeg"):
    """ffmpeg command for ONE shot that is a plain still (or an empty placeholder card). Annotated and generated shots use their own Python renderers."""
    frames = shot_frames(sg, fps)
    base = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    if path:
        iw, ih = _size(path)
        rx, ry, rw, rh = region_px(sg.crop, iw, ih, W / H)
        vf = (f"crop={rw}:{rh}:{rx}:{ry},scale={W * UPSCALE}:{H * UPSCALE}:flags=lanczos," + _motion(sg.motion, frames, W, H).replace("FPS", str(fps))
              + ",setsar=1," + BT709)
        src = ["-i", path]                                                      # ONE frame in; zoompan makes `frames` frames from it
    else:
        vf, src = "setsar=1," + BT709, ["-f", "lavfi", "-i", f"color=c=0x1e1c1a:s={W}x{H}:r={fps}"]
    return base + src + ["-vf", vf, "-frames:v", str(frames), "-r", str(fps)] + CLIP_ARGS + [out]


def _code_sig():
    import hashlib
    h = hashlib.sha1()
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ("annotate.py", "generated.py", "cards.py", "cards_icons.json", "images.py", "diagram.py", "diagram_schema.py", "media.py"):                 # editing a drawing routine must not reuse old clips
        with open(os.path.join(here, name), "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:12]


CODE_SIG = _code_sig()


def media_chain():
    from . import media as M
    return M.CHAIN_VERSION


def clip_key(sg, path, W, H, fps, fitted=False, extra=None):
    """Cache name for a shot's clip: changes when anything that affects its pixels changes (an edited neighbour does not invalidate it)."""
    import hashlib
    import json
    st = os.stat(path) if path else None
    blob = json.dumps([shot_frames(sg, fps), sg.motion, sg.crop, sg.media, sg.claim, sg.annotations, sg.generated, round(sg.start, 3) if sg.annotations else None, bool(sg.asset),
                       path and os.path.basename(path), st and (st.st_size, int(st.st_mtime)), W, H, fps, UPSCALE, fitted, CODE_SIG, 8, extra], sort_keys=True, default=str)
    return hashlib.sha1(blob.encode()).hexdigest()[:20]


def pipe_frames(out, W, H, fps, frames, crf, cancel=None, ffmpeg="ffmpeg"):
    """Encode raw RGB frames (an iterable of bytes) into a clip file. Shared by the annotated-shot and drawn-diagram renderers.
    If ffmpeg dies at startup the error is ffmpeg's own message (not a BrokenPipeError), and the child never outlives this call."""
    p = subprocess.Popen([ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                          "-vf", BT709, "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", *TAGS, out],
                         stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for raw in frames:
            if cancel and cancel():
                raise RuntimeError("render cancelled")
            try:
                p.stdin.write(raw)
            except OSError:                                              # BrokenPipeError: ffmpeg is gone; its stderr says why
                break
        try:
            p.stdin.close()
        except OSError:
            pass
        err = p.stderr.read().decode(errors="replace")
        if p.wait() != 0:
            raise RuntimeError("clip encoder failed: " + err[-500:])
    finally:
        if p.poll() is None:
            p.kill()
        p.wait()
    return out


CLAIM_TAGS = {"legend": "Legend", "disputed": "Disputed", "speculation": "Reconstruction"}


def mark_dips(segs, settings, fps):
    """Sets sg.dip on the shots either side of a paragraph (or scene) change when settings.transition asks for a dip through black. Nothing moves in time:
    the old shot fades out over its last half-dip, the new one fades in over its first. A shot too short for the fade keeps a cut on that side."""
    for sg in segs:
        sg.dip = None
    mode = getattr(settings, "transition", "cut")
    if mode == "cut":
        return segs
    half = settings.dip_s / 2
    shown = [sg for sg in segs if shot_frames(sg, fps) > 0]
    for a, b in zip(shown, shown[1:]):
        change = a.paragraph != b.paragraph if mode == "dip_paragraph" else (a.paragraph != b.paragraph or (a.scene != b.scene and not b.auto))
        if not change or a.dur < 2.5 * half or b.dur < 2.5 * half:
            continue
        a.dip = ((a.dip or (0.0, 0.0))[0], round(half, 3))
        b.dip = (round(half, 3), (b.dip or (0.0, 0.0))[1])
    return segs


def apply_dip(clip, dip, frames, fps, clip_args):
    """Fades a finished shot clip from black at its start and/or to black at its end (replaces the file)."""
    a, b = dip
    dur = frames / fps
    vf = ",".join(([f"fade=t=in:st=0:d={a:g}"] if a else []) + ([f"fade=t=out:st={max(0.0, dur - b):.3f}:d={b:g}"] if b else []))
    out = clip + ".dip.mp4"
    try:
        r = subprocess.run(["ffmpeg", "-y", "-nostdin", "-hide_banner", "-loglevel", "error", "-i", clip, "-vf", vf, "-an", "-r", str(fps)] + clip_args + [out], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("could not fade the shot: " + r.stderr[-400:])
        os.replace(out, clip)
    finally:
        if os.path.exists(out):
            os.remove(out)


def shot_tags(sg, media):
    """{'tl': AI label, 'tr': claim tag} text for a shot (None = nothing). The AI label belongs to the media (editable in the media card), the claim tag to the scene."""
    info = (media or {}).get(sg.media["id"]) if sg.media else None
    lt = None
    if sg.lower_third and sg.lower_third["t1"] > sg.start and sg.lower_third["t0"] < sg.end:     # only the shots it overlaps; times local to this shot
        lt = {**{k: sg.lower_third[k] for k in ("title", "subtitle", "accent")}, "a": round(sg.lower_third["t0"] - sg.start, 3), "b": round(sg.lower_third["t1"] - sg.start, 3)}
    tags = {"tl": (info or {}).get("label") or None, "tr": CLAIM_TAGS.get(sg.claim), "lt": lt}
    if getattr(sg, "dip", None):
        tags["dip"] = list(sg.dip)                                           # only when set, so clips cached before transitions existed keep their names
    return tags


def tag_png(tags, W, H, path):
    """A transparent full-frame PNG with small rounded tags in the top corners (AI label left, claim tag right). Size follows the frame height."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    size = max(14, round(H * 0.030))
    font = ImageFont.truetype(os.path.join(FONTS_DIR, "Inter-Bold.otf"), size)
    pad, margin = round(size * 0.55), round(min(W, H) * 0.035)
    for pos in ("tl", "tr"):
        text = tags.get(pos)
        if not text:
            continue
        l, t, r, b = d.textbbox((0, 0), text, font=font)
        w, h = r - l + 2 * pad, b - t + 2 * pad
        x = margin if pos == "tl" else W - margin - w
        d.rounded_rectangle((x, margin, x + w, margin + h), radius=round(h * 0.28), fill=(18, 17, 15, 190))
        d.text((x + pad - l, margin + pad - t), text, font=font, fill=(240, 236, 228, 255))
    im.save(path)
    return path


def apply_tags(clip, tags, W, H, fps):
    """Burns the corner tags into a finished clip (one extra near-lossless pass, only for shots that have a tag). Replaces the file."""
    png, out = clip + ".tag.png", clip + ".tagged.mp4"
    try:
        tag_png(tags, W, H, png)
        r = subprocess.run(["ffmpeg", "-y", "-nostdin", "-hide_banner", "-loglevel", "error", "-i", clip, "-i", png, "-filter_complex", "[0:v][1:v]overlay=0:0:format=yuv420",
                            "-an", "-r", str(fps)] + CLIP_ARGS + [out], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("could not draw the on-screen tag: " + r.stderr[-400:])
        os.replace(out, clip)
    finally:
        for f in (png, out):
            if os.path.exists(f):
                os.remove(f)


def media_clip(sg, info, W, H, fps, out):
    """One shot of the user's video / GIF clip: trimmed from the in-point, slowed / held / looped by media.shot_policy, filled or fitted, at exactly the shot's frame count."""
    from . import media as M
    frames = shot_frames(sg, fps)
    p = info["probe"]
    pol = M.shot_policy(M.source_seconds({"kind": info["kind"], "probe": p}, sg.media["in_s"]), frames / fps, sg.media.get("mode"), info["kind"])
    fit = {"fit": True, "fill": False}.get(sg.media.get("fit"), None)
    if fit is None:
        fit = fit_for(p["display_w"], p["display_h"], W, H)
    cmd = M.normalise_cmd(info["path"], out, p, W, H, fps, "fit" if fit else "fill", sg.media["in_s"], frames=frames, speed=pol["speed"], loop=pol["loop"])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("ffmpeg failed on a media clip: " + r.stderr[-800:])


def render_shot(sg, path, W, H, fps, out, cancel=None, media=None):
    """Renders one shot to `out` (atomic: a half-written clip is never left behind). Dispatches to the right renderer."""
    import threading
    part = out[:-4] + f".{os.getpid()}.{threading.get_ident()}.part.mp4"         # two workers must never share a half-written file
    info = (media or {}).get(sg.media["id"]) if sg.media else None
    try:
        if sg.media and (info is None or not os.path.exists(info["path"])):
            raise RuntimeError(f"media {sg.media['id']} is missing: upload it again")
        if sg.generated:
            from . import generated
            generated.render_clip(sg, W, H, fps, part, cancel=cancel)
        elif sg.media and info["kind"] != "image":
            media_clip(sg, info, W, H, fps, part)
        elif sg.annotations and path:
            from . import annotate
            annotate.render_clip(sg, path, W, H, fps, part, cancel=cancel)
        else:
            r = subprocess.run(shot_cmd(sg, path, W, H, fps, part), capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError("ffmpeg failed on a shot: " + r.stderr[-800:])
        tags = shot_tags(sg, media)
        if tags.get("tl") or tags.get("tr"):
            apply_tags(part, tags, W, H, fps)
        if tags.get("lt"):
            from . import lowerthird
            lowerthird.apply(part, tags["lt"], W, H, fps, CLIP_ARGS)
        if tags.get("dip"):
            apply_dip(part, tags["dip"], shot_frames(sg, fps), fps, CLIP_ARGS)
        os.replace(part, out)
    finally:
        if os.path.exists(part):
            os.remove(part)
    return out


def measure_loudness(audio, settings, ffmpeg="ffmpeg"):
    """First pass of two-pass loudness normalisation: ffmpeg's loudnorm measures the narration. Returns the measured dict, or None
    (silence, very short audio or a parse problem: the final pass then falls back to one-pass loudnorm, as before)."""
    import json as _json
    if settings.loudness_lufs is None:
        return None
    r = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-i", audio, "-af", f"loudnorm=I={settings.loudness_lufs:g}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    if r.returncode or not m:
        return None
    try:
        d = _json.loads(m.group(0))
        vals = {k: float(d[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}
    except (KeyError, ValueError):
        return None
    if not all(math.isfinite(v) for v in vals.values()) or vals["input_i"] < -70:
        return None
    return vals


def loudnorm_filter(settings, measured=None):
    if settings.loudness_lufs is None:
        return ""
    base = f"loudnorm=I={settings.loudness_lufs:g}:TP=-1.5:LRA=11"
    if measured:                                                        # second pass: linear gain from the measurement, so speech is not pumped by the dynamic mode
        base += (f":measured_I={measured['input_i']:.2f}:measured_TP={measured['input_tp']:.2f}:measured_LRA={measured['input_lra']:.2f}"
                 f":measured_thresh={measured['input_thresh']:.2f}:offset={measured['target_offset']:.2f}:linear=true")
    return base + ","


FILM_LOOKS = {                                                          # idea: the "grade" pass of OpenMontage / cinecode style pipelines; plain ffmpeg filters, no code copied
    "soft": "vignette=angle=PI/12,noise=alls=6:allf=t",                # measured on mid grey at 480p CRF 20: corners about 13 % darker, grain survives the encoder
    "film": "eq=contrast=1.05:saturation=0.92,vignette=angle=PI/9,noise=alls=10:allf=t",      # corners about 23 % darker (the ffmpeg default PI/5 darkens them about 60 %)
}


def build_final_command(list_path, audio, ass, out, settings, total, fps=None, ffmpeg="ffmpeg", fonts_dir=None, sound_files=None, loudness=None):
    """Final pass: join the shot clips (concat list), burn captions, normalise and attach the narration. Memory stays flat however many shots there are.
    sound_files ({"music", "sfx"} from soundtrack.prepare): when either is set, music and effects are mixed under the narration (soundtrack.mix_args)."""
    fps = fps or settings.fps
    af = loudnorm_filter(settings, loudness) + "apad"      # apad: silence for the outro; -t trims
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-progress", "pipe:1", "-nostats", "-f", "concat", "-safe", "0", "-i", list_path, "-i", audio]
    if sound_files and (sound_files.get("music") or sound_files.get("sfx")):
        from . import soundtrack
        extra, graph = soundtrack.mix_args(settings.soundtrack, sound_files, total, af, 2)
        cmd += extra + ["-filter_complex", graph, "-map", "0:v", "-map", "[aout]"]
    else:
        cmd += ["-map", "0:v", "-map", "1:a", "-af", af]
    grade = FILM_LOOKS.get(settings.film_look, "")                     # before the captions, so the captions stay clean
    if ass and settings.burn_captions:                                  # libass converts colours with BT.601 on video frames (measured: red 200,30,30 came out 214,45,27),
        cmd += ["-vf", (grade + "," if grade else "") + f"scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24,{ass_filter(ass, fonts_dir)},{BT709}"]    # so draw the captions on RGB frames and convert once
    elif grade:
        cmd += ["-vf", grade]
    return cmd + ["-c:v", "libx264", "-preset", settings.x264_preset, "-crf", str(settings.crf), "-pix_fmt", "yuv420p", "-r", str(fps)] + TAGS + [
                  "-c:a", "aac", "-ar", "48000", "-b:a", f"{settings.audio_kbps}k", "-movflags", "+faststart", "-t", f"{total:.3f}", out]


def render(segs, audio, ass, out, settings, image_paths, on_progress=None, cancel=None, fps=None, cache_dir=None, workers=None, media=None):
    """Renders the video. Each shot becomes its own clip (a few at a time), then one final pass joins them. on_progress(0..1); cancel() -> True stops.
    cache_dir keeps the clips: a crash resumes from the finished shots, and a small edit re-renders only the shots that changed.
    Raises RuntimeError with ffmpeg's message on failure."""
    import shutil
    import tempfile
    work = tempfile.mkdtemp(prefix="render_", dir=os.path.dirname(os.path.abspath(out)))
    try:
        return _render(segs, audio, ass, out, settings, image_paths, on_progress, cancel, fps or settings.fps, cache_dir or os.path.join(work, "clips"), workers, work, media)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _render(segs, audio, ass, out, settings, image_paths, on_progress, cancel, fps, cache, workers, work, media=None):
    import threading
    import time
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from . import images
    total = max(segs[-1].end, 0.1)
    tmp = out + ".part.mp4"
    W, H = frame_size(settings)
    os.makedirs(cache, exist_ok=True)
    media = media or {}
    for sg in segs:
        if sg.media and sg.media["id"] not in media:
            raise RuntimeError(f"media {sg.media['id']} is missing: upload it again")
    still = lambda sg: bool(sg.media and media[sg.media["id"]]["kind"] == "image")          # a picture from the user: drawn like an archive picture (zoom, crop, cues)
    imgs = {**image_paths, **{sg.scene: media[sg.media["id"]]["path"] for sg in segs if still(sg)}}
    clean = {k: images.normalized_copy(v, cache) for k, v in imgs.items()}              # upright 8-bit RGB (EXIF, 16-bit, alpha handled); a no-op for normal JPEGs. Video is never opened with PIL
    fit_files = {}
    mark_dips(segs, settings, fps)
    shots = []                                                                          # (segment, picture to use, clip path), in playing order
    for sg in segs:
        if shot_frames(sg, fps) <= 0:
            continue                                                                    # shorter than one frame: it occupies no frame, so it is left out
        orig = imgs.get(sg.scene) if (sg.asset or still(sg)) else None
        pth, fit = (clean.get(sg.scene) if orig else None), False
        if pth and not sg.generated:
            landscape = _size(pth)[0] > _size(pth)[1]
            if sg.annotations and W < H and landscape and (not sg.crop or not cues_inside(sg, *_size(pth), W / H)):
                sg.crop = annotation_focus(sg)                                          # vertical video: keep ALL cues inside the visible window (also when the author's crop would cut one off)
            mfit = sg.media.get("fit") if sg.media else None
            wants_fit = True if mfit == "fit" else False if mfit == "fill" else (sg.fit or needs_fit(pth, W, H))
            if sg.auto and wants_fit:
                sg.crop = None                                                          # sub-crops of a picture shown on bars would show only the bars
            if wants_fit and not sg.crop and not sg.annotations:
                if pth not in fit_files:
                    fit_files[pth] = make_fit(pth, W, H, os.path.join(work, f"fit{len(fit_files)}.jpg"))
                pth, fit = fit_files[pth], True
        ident = {"media": media[sg.media["id"]]["sha8"], "chain": media_chain(), "tags": shot_tags(sg, media)} if sg.media else {"tags": shot_tags(sg, media)}
        shots.append((sg, pth, os.path.join(cache, clip_key(sg, orig, W, H, fps, fit, ident) + ".mp4")))
    if not shots:
        raise ValueError("nothing to render: every shot is shorter than one frame")
    todo, seen = [], set()
    for sg, pth, outp in shots:
        if outp not in seen and not os.path.exists(outp):                               # identical shots share one clip, rendered once
            todo.append((sg, pth, outp))
        seen.add(outp)
    done_s, lock = [sum(sg.dur for sg, _, outp in shots if os.path.exists(outp))], threading.Lock()
    CLIPS = 0.6                                                                         # share of the progress bar for the clip stage
    if on_progress:
        on_progress(CLIPS * done_s[0] / total)
    cancelled = lambda: bool(cancel and cancel())
    n_workers = workers or max(1, min(4, (os.cpu_count() or 2) // 2))
    with ThreadPoolExecutor(n_workers) as ex:
        extra = {"media": media} if media else {}                                         # (only passed when there is media: keeps simple wrappers of render_shot working)
        futs = {ex.submit(render_shot, sg, pth, W, H, fps, outp, cancelled, **extra): sg for sg, pth, outp in todo}
        try:
            for f in as_completed(futs):
                f.result()
                with lock:
                    done_s[0] += futs[f].dur
                    if on_progress:
                        on_progress(min(CLIPS, CLIPS * done_s[0] / total))
                if cancelled():
                    raise RuntimeError("render cancelled")
        except BaseException:
            for f in futs:
                f.cancel()
            raise
    lst = os.path.join(work, "clips.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for _, _, outp in shots:
            f.write("file '" + outp.replace("'", "'\\''") + "'\n")
    ass_safe = safe_copy(ass, work, "captions.ass") if ass and settings.burn_captions else None
    sound = None
    st = getattr(settings, "soundtrack", None)
    if st is not None and st.active:                                    # music bed / effects: written into the work folder, mixed in the final pass
        from . import soundtrack
        sound = soundtrack.prepare(segs, total, st, work, os.path.dirname(os.path.abspath(audio)))
    cmd = build_final_command(lst, audio, ass_safe, tmp, settings, total, fps, fonts_dir=safe_copy(FONTS_DIR, work, "fonts"), sound_files=sound,
                              loudness=measure_loudness(audio, settings))
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    err = []
    t = threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True)
    t.start()
    for line in p.stdout:
        if cancelled():
            p.kill()
            break
        m = re.match(r"out_time_us=(\d+)", line)
        if m and on_progress:
            on_progress(min(1.0, CLIPS + (1 - CLIPS) * int(m.group(1)) / 1e6 / total))
    p.wait()
    t.join(2)
    if cancelled():
        if os.path.exists(tmp):
            os.remove(tmp)
        raise RuntimeError("render cancelled")
    if p.returncode != 0:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise RuntimeError("ffmpeg failed: " + (err[0] if err else "")[-1500:])
    os.replace(tmp, out)
    keep = {os.path.basename(outp) for _, _, outp in shots}
    for name in os.listdir(cache):                                      # tidy up: clips nothing uses AND untouched for a day (draft and final renders share the cache)
        fp = os.path.join(cache, name)
        if name.endswith(".mp4") and name not in keep and time.time() - os.path.getmtime(fp) > 86400:
            try:
                os.remove(fp)
            except OSError:
                pass
    if on_progress:
        on_progress(1.0)
    return out


def probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip())
