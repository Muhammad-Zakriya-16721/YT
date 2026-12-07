"""Subtitles step backend (v3-13, no Gradio): one act() for the Subtitles page (static/subtitle_page.js).

State on the server: the video's style = section `subtitle_style` (sections.json, what Render reads), which saved style it came from = `subtitle_choice.json`, word edits =
`subtitle_words.json` (subtitle_words.py), saved styles = <root>/styles/subtitles/ (subtitle_styles.py). The page keeps only its drawing state and the unsent draft.
Every answer comes at once; the only slow op is `frame` (one ffmpeg + libass run, the TRUE frame the final render would draw)."""
import hashlib
import json
import os
import re
import struct
import subprocess
import threading
import time

from . import ass, cards, looks as L, media_api as MA, media_ctl as MC, render, spec, steps, store, subtitle_styles as ST, subtitle_words as SW, subtitles
from .subtitles import Options, Word

DARK = "#171614"
MAX_FIND = 60


class Bad(ValueError):
    pass


def _need(S):
    if not S.dir:
        raise Bad("Open or create a video first.")


# ------------------------------------------------------------------ fonts: the files the render uses, and the numbers libass scales them by
_FONTS = None


def _u16(b, o):
    return struct.unpack(">H", b[o:o + 2])[0]


def font_info(path):
    """{family, bold, italic, upm, win_ascent, win_descent} read from the font file itself (head, OS/2, name tables). libass sizes a font so that winAscent + winDescent = the ASS font
    size (VSFilter rule), so the em size in pixels is size * upm / (winAscent + winDescent): the page's canvas needs exactly this to match the final render."""
    with open(path, "rb") as f:
        b = f.read()
    n = _u16(b, 4)
    tabs = {b[12 + 16 * i:16 + 16 * i].decode("latin1"): struct.unpack(">II", b[20 + 16 * i:28 + 16 * i]) for i in range(n)}
    upm = _u16(b, tabs["head"][0] + 18)
    o = tabs["OS/2"][0]
    wa, wd, sel = _u16(b, o + 74), _u16(b, o + 76), _u16(b, o + 62)
    fam = None
    o, ln = tabs["name"]
    cnt, so = _u16(b, o + 2), _u16(b, o + 4)
    best = None
    for i in range(cnt):
        r = o + 6 + 12 * i
        plat, enc, lang, nid, length, off = struct.unpack(">HHHHHH", b[r:r + 12])
        if nid in (1, 16) and plat in (1, 3):
            raw = b[o + so + off:o + so + off + length]
            txt = raw.decode("utf-16-be" if plat == 3 else "latin1", "replace")
            rank = (nid == 16) * 2 + (plat == 3)
            if best is None or rank > best[0]:
                best = (rank, txt)
    fam = best[1] if best else os.path.basename(path).split("-")[0]
    return {"family": fam, "bold": bool(sel & 0x20), "italic": bool(sel & 0x01), "upm": upm, "win_ascent": wa, "win_descent": wd}


def fonts():
    """{family: {"files": {"r"|"b"|"i"|"bi": {path, ...info}}}} of studio/fonts, read once."""
    global _FONTS
    if _FONTS is None:
        out = {}
        for fn in sorted(os.listdir(render.FONTS_DIR)):
            if fn.lower().endswith((".otf", ".ttf")):
                try:
                    inf = font_info(os.path.join(render.FONTS_DIR, fn))
                except (OSError, KeyError, struct.error):
                    continue
                k = ("b" if inf["bold"] else "r") if not inf["italic"] else ("bi" if inf["bold"] else "i")
                out.setdefault(inf["family"], {})[k] = {"path": os.path.join(render.FONTS_DIR, fn), **inf}
        _FONTS = out
    return _FONTS


def fonts_json():
    return {fam: {k: {"path": v["path"], "upm": v["upm"], "wa": v["win_ascent"], "wd": v["win_descent"]} for k, v in fs.items()} for fam, fs in fonts().items()}


# ------------------------------------------------------------------ words
def _settings(S):
    st = S.engine.p["settings"]
    return st.get("pause", 0.6), st.get("sub_shift", store.DEFAULT_SUB_SHIFT), st.get("sub_end_shift", 0.0)


def _audio_abs(S, pi):
    q = S.engine.p["paragraphs"][pi]
    return store.safe_join(S.dir, q["audio_file"]) if q.get("audio_file") else None


def _estimate(S, pi, start, dur):
    """Words from the script text when a clip has no alignment: the clip's time shared by characters. Display only; the final render has no captions for such a paragraph until it is aligned."""
    from . import textprep
    q = S.engine.p["paragraphs"][pi]
    try:
        toks = [t.display for part in textprep.prepare_paragraph(q["text"], S.engine._pron()) for t in part.tokens if t.align]
    except Exception:
        toks = q["text"].split()
    toks = [t for t in toks if t.strip()] or ["..."]
    tot = sum(len(t) for t in toks) or 1
    out, a = [], start
    for t in toks:
        b = a + dur * len(t) / tot
        out.append([t, a, b])
        a = b
    return out


def gather(S):
    """-> (words [[text, start, end, pi, k]], paras [..], amber {"pi:k": {...}}). k = index in the paragraph's current list (-1 = timing estimated from the script)."""
    eng = S.engine
    cur = {sp["index"]: sp for sp in eng.paragraph_spans()}
    data = SW.read_quiet(S.dir) or {"paragraphs": {}}
    words, paras, amber = [], [], {}
    for pi, q in enumerate(eng.p["paragraphs"]):
        sp = cur.get(pi)
        st = eng.st[pi]
        row = {"pi": pi, "n": 0, "state": "no_audio", "edited": False, "subs": st["subs"], "start": None, "end": None, "text": q["text"][:90]}
        if sp is not None:
            ws = sp["words"]
            row.update(start=sp["start"], end=sp["end"], state="aligned" if ws else "estimate")
            if not ws and q.get("duration"):
                est = _estimate(S, pi, sp["start"], q["duration"])
                for t, a, b in est:
                    words.append([t, round(a, 3), round(b, 3), pi, -1])
                row["n"] = len(est)
            else:
                rec = (data.get("paragraphs") or {}).get(str(pi))
                edited = bool(rec) and SW.audio_hash(_audio_abs(S, pi)) == rec.get("audio")
                row["edited"] = edited
                if edited:
                    cur_l, raw_l = current_local(S, pi)
                    for k, x in enumerate(SW.diff_against(raw_l, cur_l)):
                        if x:
                            amber[f"{pi}:{k}"] = x
                for k, (t, a, b) in enumerate(ws):
                    words.append([t, round(a, 3), round(b, 3), pi, k])
                row["n"] = len(ws)
        paras.append(row)
    return words, paras, amber


def current_local(S, pi):
    """(current local list, raw aligned local list) of a paragraph. The current list is the user's edit when it is valid for the clip, else the aligned words."""
    q = S.engine.p["paragraphs"][pi]
    raw = [[str(t), float(s), float(e)] for t, s, e in (q.get("words") or [])]
    ab = _audio_abs(S, pi)
    cur = SW.override_for(S.dir, pi, ab) if ab else None
    return (cur if cur is not None else [list(w) for w in raw]), raw


def to_local(S, pi, disp_start, disp_end):
    """Times the page shows (final timeline) -> local times in the paragraph's clip."""
    gap, shift, end_shift = _settings(S)
    off = S.engine._offsets().get(pi)
    if off is None:
        raise Bad("This paragraph has no audio yet.")
    return disp_start - off + shift, disp_end - off + end_shift


def beats(S):
    """[{id, paragraph, text, start, end, kind, claim, ai}] with times on the final timeline (word times, so a beat starts where its first word is said)."""
    cs, err = MC.cards(S)
    if err:
        return [], err.text
    spans = {sp["index"]: sp for sp in S.engine.paragraph_spans()}
    bs = {b.id: b for b in S.beats()}
    out = []
    for c in cs:
        b = bs.get(c["beat"])
        pi = c["paragraph"] - 1
        sp = spans.get(pi)
        t0 = t1 = None
        if sp is not None and b is not None:
            ws = sp["words"]
            if ws:
                i0 = min(b.tok0, len(ws) - 1)
                i1 = min(max(b.tok0 + b.n_tok - 1, i0), len(ws) - 1)
                t0, t1 = ws[i0][1], ws[i1][2]
            else:
                t0, t1 = sp["start"], sp["end"]
        m = c.get("media")
        out.append({"id": c["beat"], "paragraph": c["paragraph"], "text": c["text"][:140], "start": None if t0 is None else round(t0, 2), "end": None if t1 is None else round(t1, 2), "kind": c["kind"],
                    "claim": bool(c.get("claim")), "ai": bool(m and m.get("ai_class")), "has_card": bool(c.get("card") or c.get("diagram"))})
    return out, None


def beat_pic(S, beat):
    """{kind, path} of the picture to draw under the caption for one beat: image/clip poster, or the drawn card/diagram frame. None = the dark card."""
    cs, err = MC.cards(S)
    if err:
        return None
    c = next((x for x in cs if x["beat"] == beat), None)
    if c is None:
        return None
    out = MA.card_json(S, c)
    p = out.get("poster") or out.get("frame")
    return {"kind": c["kind"], "path": p, "card": c.get("card"), "diagram": bool(c.get("diagram"))} if p and os.path.exists(p) else {"kind": c["kind"], "path": None, "card": c.get("card"), "diagram": bool(c.get("diagram"))}


# ------------------------------------------------------------------ cues, flags, stats
def options_of(style):
    return ass.options_from_style(style)


def _model(style):
    try:
        return spec.validate("subtitle_style", style)
    except spec.SpecError as e:
        raise Bad("The style is not valid: " + "; ".join(f"{p}: {m}" for p, m in e.errors[:3]))


_CUE_CACHE = {}


def build(words, style):
    """words [[text,s,e,...]] + a style model -> (cues, problems). Cached by content (a slider that does not change pacing costs nothing)."""
    o = options_of(style)
    key = (hashlib.sha1(json.dumps([[w[0], w[1], w[2]] for w in words]).encode()).hexdigest(), o.max_chars, o.max_lines, o.max_cps, o.min_dur, o.max_dur, o.break_gap)
    hit = _CUE_CACHE.get(key)
    if hit:
        return hit
    ws = [Word(w[0], w[1], w[2]) for w in words]
    cues = subtitles.build_cues(ws, o)
    probs = subtitles.validate_cues(cues, o)
    if len(_CUE_CACHE) > 16:
        _CUE_CACHE.clear()
    _CUE_CACHE[key] = (cues, probs)
    return cues, probs


def cues_json(words, style):
    """Everything the page needs to draw captions and its flags: cues [[start, end, [lines], first word index, word count]] (times WITHOUT the style's shift: the page adds it), flags, stats."""
    cues, probs = build(words, style)
    out, k = [], 0
    for c in cues:
        n = len(c.flat.split())
        out.append([round(c.start, 3), round(c.end, 3), c.lines, k, n])
        k += n
    flags = {}
    for cn, msg in probs:
        flags.setdefault(cn - 1, []).append(msg)
    longest = max((len(ln) for c in cues for ln in c.lines), default=0)
    cps = max(((len(c.flat) / (c.end - c.start)) for c in cues if c.end > c.start), default=0.0)
    return {"cues": out, "flags": {str(k): v for k, v in flags.items()}, "stats": {"cues": len(cues), "flagged": len(flags), "longest": longest, "max_lines": max((len(c.lines) for c in cues), default=0), "cps": round(cps, 1)}}


# ------------------------------------------------------------------ style JSON: per-field errors with the line of the key
def _line_of(text, path):
    seg = (path or "").split(".")[-1] if path else ""
    if not seg or seg == "json":
        return None
    m = re.search(r'"' + re.escape(seg) + r'"\s*:', text)
    return text.count("\n", 0, m.start()) + 1 if m else None


def check_json(text):
    """{"valid", "errors": [{path, msg, line}], "warnings": [str], "style": dict|None}. Never applies anything."""
    text = text if isinstance(text, str) else ""
    if not text.strip():
        return {"valid": False, "errors": [{"path": "", "msg": "Paste the style as JSON.", "line": None}], "warnings": [], "style": None}
    try:
        items = spec.parse_paste(text, "subtitle_style", strict_section=True)
    except spec.SpecError as e:
        errs = []
        for p, m in e.errors:
            ln = None
            mm = re.search(r"line (\d+) column (\d+)", m)
            if mm:
                ln = int(mm.group(1))
            elif p not in ("json", "root", ""):
                ln = _line_of(text, p)
            if "Extra inputs are not permitted" in m:
                m = f"Unknown field \"{p.split('.')[-1]}\". Allowed fields are listed in the Docs tab."
            errs.append({"path": re.sub(r"^subtitle_style\.?", "", p), "msg": m, "line": ln})
        return {"valid": False, "errors": errs[:12], "warnings": [], "style": None}
    if len(items) != 1:
        return {"valid": False, "errors": [{"path": "", "msg": "Paste exactly one style.", "line": 1}], "warnings": [], "style": None}
    style = items[0][2].model_dump()
    warns = []
    if style["font"] not in fonts():
        warns.append(f"Font \"{style['font']}\" is not installed, so captions fall back to another font. Installed: {', '.join(sorted(fonts())) or 'none'}.")
    return {"valid": True, "errors": [], "warnings": warns, "style": style}


# ------------------------------------------------------------------ the true frame (libass, the renderer of the final video)
def true_frame(S, style, beat, t, aspect, width=1280):
    """PNG path of the beat picture (or the dark card) with the captions the final render would draw at time `t` (seconds on the video timeline). One ffmpeg run."""
    _need(S)
    m = _model(style)
    words, _p, _a = gather(S)
    if not words:
        raise Bad("There are no words yet: finish the Voice step first.")
    vert = aspect == "9:16"
    W, H = (width, round(width * 16 / 9)) if vert else (width, round(width * 9 / 16))
    W, H = W - W % 2, H - H % 2
    sel = [w for w in words if w[2] >= t - 25 and w[1] <= t + 25]
    if not sel:
        sel = words[:40]
    t0 = max(0.0, t - 2.0)
    shifted = [Word(w[0], w[1] - t0, w[2] - t0) for w in sel]
    pic = beat_pic(S, beat) if beat else None
    key = hashlib.sha1(json.dumps([m.model_dump(), [[w.text, round(w.start, 2), round(w.end, 2)] for w in shifted], W, H, (pic or {}).get("path"), os.path.getmtime(pic["path"]) if pic and pic["path"] else 0, round(t - t0, 2)], sort_keys=True).encode()).hexdigest()[:16]
    d = os.path.join(S.dir, "subtitles_frames")
    out = os.path.join(d, key + ".png")
    if os.path.exists(out):
        return out
    os.makedirs(d, exist_ok=True)
    assy = os.path.join(d, key + ".ass")
    with open(assy, "w", encoding="utf-8") as f:
        f.write(ass.build_ass(shifted, m, W, H))
    if pic and pic["path"]:
        src = ["-loop", "1", "-framerate", "25", "-i", pic["path"]]
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
    else:
        src = ["-f", "lavfi", "-i", f"color=c=0x{DARK[1:]}:s={W}x{H}:r=25"]
        vf = ""
    vf += render.ass_filter(assy)
    tmp = out + ".part.png"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *src, "-vf", vf, "-ss", f"{t - t0:.2f}", "-frames:v", "1", tmp], capture_output=True, text=True, timeout=60)
    if r.returncode or not os.path.exists(tmp):
        raise Bad("The frame could not be drawn: " + r.stderr[-300:])
    os.replace(tmp, out)
    os.unlink(assy)
    _trim(d)
    return out


def _trim(d, keep=24):
    try:
        fs = sorted((os.path.getmtime(os.path.join(d, f)), f) for f in os.listdir(d) if f.endswith(".png"))
        for _t, f in fs[:-keep]:
            os.unlink(os.path.join(d, f))
    except OSError:
        pass


# ------------------------------------------------------------------ checks that need the picture
def block_rect(style, lines, aspect):
    """Percent-of-frame rectangle the caption block covers (an estimate from the style: chars per line x 0.55 em wide, size px high per line)."""
    W, H = (1080, 1920) if aspect == "9:16" else (1920, 1080)
    scale = min(W, H) / 1080
    size = style["size"] * scale
    wid = min(max(len(ln) for ln in lines) * size * 0.55 + 2 * (style["box"]["padding"] * scale if style["box"]["enabled"] else style["outline_width"] * scale), W - 2 * style["margin_h"] * scale)
    hh = size * len(lines) + 2 * (style["box"]["padding"] * scale if style["box"]["enabled"] else 0)
    mv = style["margin_v"] * scale
    y1 = H - mv - hh if style["position"] == "bottom" else (mv if style["position"] == "top" else (H - hh) / 2)
    x1 = (W - wid) / 2
    return (100 * x1 / W, 100 * y1 / H, 100 * (x1 + wid) / W, 100 * (y1 + hh) / H)


def _hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def overlaps(S, style, cuej, aspect):
    """Caption blocks that cover a card's text or picture layer (during the beat), and caption blocks in the AI-label / claim-tag corners. -> list of {cue, beat, what}."""
    bs, _e = beats(S)
    cs, err = MC.cards(S)
    if err:
        return []
    bycard = {c["beat"]: c for c in cs}
    out = []
    for ci, cue in enumerate(cuej["cues"]):
        a, b, lines = cue[0] + style["shift"], cue[1] + style["shift"], cue[2]
        rect = block_rect(style, lines, aspect)
        for bt in bs:
            if bt["start"] is None or bt["end"] is None or bt["end"] <= a or bt["start"] >= b:
                continue
            c = bycard.get(bt["id"])
            doc = (c.get("card") or {}).get("doc") if c else None
            if doc:
                for lay in doc.get("layers", []):
                    if lay.get("hidden") or lay["type"] not in ("text", "image") or lay.get("w") is None:
                        continue
                    r = (lay["x"] - lay["w"] / 2, lay["y"] - lay["h"] / 2, lay["x"] + lay["w"] / 2, lay["y"] + lay["h"] / 2)
                    if _hit(rect, r):
                        out.append({"cue": ci, "beat": bt["id"], "what": f"covers the {lay['type']} layer \"{lay.get('name') or lay['type']}\" of the title card on beat {bt['id']}"})
                        break
            zones = [z for z in cards.SAFE_ZONES if (z["name"] == "Claim tag" and bt["claim"]) or (z["name"] == "AI label" and bt["ai"])]
            for z in zones:
                if _hit(rect, (z["x"], z["y"], z["x"] + z["w"], z["y"] + z["h"])):
                    out.append({"cue": ci, "beat": bt["id"], "what": f"covers the {z['name']} zone on beat {bt['id']}"})
    return out[:60]


def contrast(S, style, beat, aspect, lines):
    """Text colour against the real picture under the caption block (mean colour of that region). -> {ratio, fine, region, advice}. With a box, the box colour decides."""
    from PIL import Image
    m = style
    if m["box"]["enabled"] and m["box"]["opacity"] >= 0.5:
        return {"ratio": round(cards.ratio(m["text_color"], m["box"]["color"]), 1), "fine": cards.ratio(m["text_color"], m["box"]["color"]) >= 4.5, "region": m["box"]["color"], "box": True}
    pic = beat_pic(S, beat)
    if not pic or not pic["path"]:
        bg = DARK
    else:
        with Image.open(pic["path"]) as im:
            im = im.convert("RGB")
            W, H = im.size
            r = block_rect(m, lines or ["x" * 30], aspect)
            if (W > H) != (aspect != "9:16"):                     # the picture is cropped to the frame (cover): approximate with the middle region of matching shape
                pass
            box = (int(W * r[0] / 100), int(H * r[1] / 100), max(int(W * r[2] / 100), int(W * r[0] / 100) + 2), max(int(H * r[3] / 100), int(H * r[1] / 100) + 2))
            reg = im.crop(box).resize((1, 1), Image.BOX)
            bg = "#%02x%02x%02x" % reg.getpixel((0, 0))
    ratio = cards.ratio(m["text_color"], bg)
    ol = cards.ratio(m["outline_color"], bg) if m["outline_width"] >= 2 else 1.0
    fine = ratio >= 4.5 or (m["outline_width"] >= 2 and cards.ratio(m["text_color"], m["outline_color"]) >= 4.5 and ol >= 1.5)
    return {"ratio": round(ratio, 1), "fine": bool(fine), "region": bg, "box": False}


# ------------------------------------------------------------------ pacing combo and derived styles
def _wrap_flags(probs):
    return [m for _c, m in probs if "lines" in m or "line of" in m or "long" in m]


def fix_pacing(style, words):
    """Clear the flags that wrapping can clear: too many lines, a line longer than the limit, a cue longer than the maximum. The smallest single change wins (one more line, wider lines, longer
    cue); if no single change is enough, the three are combined step by step. A reading speed that is too high cannot be fixed by wrapping (it follows how fast the voice speaks): it is
    reported, never hidden by raising max_cps. -> {"style", "changes": [str], "before": n flagged cues, "after": n, "left": [messages]}."""
    base = json.loads(json.dumps(style))
    _c, probs0 = build(words, _model(base))
    n0 = len({c for c, _m in probs0})
    ladders = [("max_lines", [v for v in range(base["max_lines"] + 1, 4)]), ("max_chars", [v for v in range(base["max_chars"] + 2, 71, 2)]),
               ("max_dur", [round(base["max_dur"] + k * 0.5, 1) for k in range(1, 2 * int(12 - base["max_dur"]) + 1)])]
    cur = json.loads(json.dumps(base))

    def clears(st):
        return not _wrap_flags(build(words, _model(st))[1])
    if _wrap_flags(probs0):
        done = False
        for key, vals in ladders:
            for v in vals:
                t = {**base, key: v}
                if clears(t):
                    cur, done = t, True
                    break
            if done:
                break
        if not done:                                                     # combine: more lines first, then wider, then longer cues
            t = dict(base)
            for key, vals in ladders:
                for v in vals:
                    t[key] = v
                    if clears(t):
                        done = True
                        break
                if done:
                    break
            cur = t if done else {**base, **{k: (v[-1] if v else base[k]) for k, v in ladders}}
    changes = [f"{k} {base[k]} -> {cur[k]}" for k in ("max_lines", "max_chars", "max_dur") if cur[k] != base[k]]
    _c, probs1 = build(words, _model(cur))
    left = sorted({m for _c2, m in probs1})
    return {"style": cur, "changes": changes, "before": n0, "after": len({c for c, _m in probs1}), "left": left[:6]}


def derive_short(style):
    """A Shorts (9:16) style from a 16:9 one: bigger text, middle of the frame, one short line (the mockup's 'Shorts big')."""
    s = json.loads(json.dumps(style))
    s.update(size=min(140, int(round(s["size"] * 1.35))), position="middle", max_lines=1, max_chars=24, margin_h=60, bold=True)
    s["outline_width"] = max(s["outline_width"], 4.0)
    return _model(s).model_dump()


# ------------------------------------------------------------------ the combined audio (episode.wav) and its waveform
def episode_audio(S, n=700):
    """{have, path, v, duration, peaks, stale}. Peaks are cached by file size + mtime in <video>/subtitles_peaks.json."""
    p = os.path.join(S.dir, "episode.wav")
    if not os.path.isfile(p):
        return {"have": False, "why": "The combined audio (episode.wav) is made when the Voice step finishes. Finish Voice to play along."}
    stt = os.stat(p)
    clips = [os.path.getmtime(store.safe_join(S.dir, q["audio_file"])) for q in S.engine.p["paragraphs"] if q.get("audio_file") and os.path.exists(store.safe_join(S.dir, q["audio_file"]))]
    stale = bool(clips) and max(clips) > stt.st_mtime + 1
    cf = os.path.join(S.dir, "subtitles_peaks.json")
    try:
        with open(cf, encoding="utf-8") as f:
            c = json.load(f)
        if c.get("size") == stt.st_size and c.get("m") == stt.st_mtime and c.get("n") == n:
            return {"have": True, "path": p, "v": int(stt.st_mtime), "duration": c["dur"], "peaks": c["p"], "stale": stale}
    except (OSError, ValueError, AttributeError):
        pass
    from . import audio
    import numpy as np
    x, sr = audio.read_wav(p)
    dur = len(x) / sr if sr else 0.0
    if not len(x):
        return {"have": False, "why": "The combined audio is empty."}
    k = max(1, len(x) // n)
    a = np.abs(x[:k * n]).reshape(-1, k).max(axis=1) if len(x) >= n else np.abs(x)
    top = float(a.max()) or 1.0
    peaks = [round(float(v) / top, 3) for v in a]
    try:
        store.atomic_write_json(cf, {"size": stt.st_size, "m": stt.st_mtime, "n": n, "dur": round(dur, 3), "p": peaks})
    except OSError:
        pass
    return {"have": True, "path": p, "v": int(stt.st_mtime), "duration": round(dur, 3), "peaks": peaks, "stale": stale}


def field_docs():
    from . import schematools as st
    sch = st.load("subtitle_style")
    out = []
    for k, p in sch["properties"].items():
        out.append({"key": k, "label": p.get("x-label") or k, "help": p.get("description") or "", "group": p.get("x-group") or "", "example": p.get("x-example") or "", "type": p.get("type") or "object"})
    return out


# ------------------------------------------------------------------ state
def _sig(S):
    parts = []
    for p in (os.path.join(S.dir, "sections.json"), os.path.join(S.dir, ST.CHOICE), os.path.join(S.dir, SW.FILE), os.path.join(S.dir, "project.json"), ST.dir_of(S), ST._old_dir(S)):
        try:
            parts.append(f"{os.path.getmtime(p)}:{os.path.getsize(p) if os.path.isfile(p) else len(os.listdir(p))}")
        except OSError:
            parts.append("-")
    parts.append(str(S.engine.p["settings"].get("sub_shift")) + str(S.engine.p["settings"].get("pause")))
    parts.append(",".join(f"{st['audio']}{st['subs']}" for st in S.engine.st))
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:10]


def _row(s, used, chosen_id, cur):
    d = s["data"]
    return {"id": s["id"], "name": s["name"], "font": d["font"], "size": d["size"], "mode": d["highlight_mode"], "position": d["position"], "used": used.get(s["id"], 0),
            "chosen": s["id"] == chosen_id, "edited": s["id"] == chosen_id and cur != d, "data": d}


def state(S, root):
    _need(S)
    ch = None
    damaged = None
    try:
        ch = ST.read_choice(S.dir)
    except store.DamagedFile as e:
        damaged = str(e)
    cur = S.get("subtitle_style").model_dump()
    applied = "subtitle_style" in S.sections
    saved, bad = ST.list_styles(S)
    used = ST.used_counts(S)
    chosen_id = (ch or {}).get("id")
    rows = [_row(s, used, chosen_id, cur) for s in saved]
    words, paras, amber = gather(S)
    bs, berr = beats(S)
    asp = S.get("render").aspect
    cj = cues_json(words, _model(cur)) if words else {"cues": [], "flags": {}, "stats": {"cues": 0, "flagged": 0, "longest": 0, "max_lines": 0, "cps": 0}}
    wdata = {}
    try:
        wdata = SW.read(S.dir)
    except store.DamagedFile as e:
        damaged = damaged or str(e)
    fd = steps.derive(steps.facts_open(S))
    st = next(s for s in fd["steps"] if s["key"] == "subtitles")
    palette = []
    try:
        lk = ((L.read_video(S.dir)["data"].get("chosen") or {}).get("look") or {}).get("palette") or []
        palette = [h for h in lk if isinstance(h, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", h)][:6]
    except (OSError, ValueError, store.DamagedFile):
        pass
    eng = S.engine
    n_amber = len(amber)
    return {"ok": True, "open": True, "title": S.project["title"], "aspect": asp, "style": cur, "applied": applied, "choice": ch, "saved": rows, "bad_files": bad, "damaged": damaged,
            "words": words, "paras": paras, "amber": amber, "n_amber": n_amber, "notices": wdata.get("notices") or [], "beats": bs, "beats_error": berr, "cues": cj["cues"], "flags": cj["flags"], "stats": cj["stats"],
            "fonts": fonts_json(), "palette": palette, "done": applied, "step": {"state": st["state"], "unlocked": st["unlocked"], "reason": st["reason"]}, "pending": ST.pending(S), "sig": _sig(S),
            "align": {"running": any(s["subs"] == "running" for s in eng.st), "failed": [i for i, s in enumerate(eng.st) if s["subs"] == "failed"]},
            "limits": {"name": 60, "word": SW.MAX_WORD, "find": MAX_FIND, "styles": ST.MAX_STYLES}}


# ------------------------------------------------------------------ writes
_files_timer = {}
_files_lock = threading.Lock()


def flush_files(S):
    """Write subtitles.srt/.vtt, words.json and preview.html from the current words (the same function the aligner stage uses)."""
    S.engine.write_subtitle_files()


def _later_files(S):
    key = S.dir
    with _files_lock:
        t = _files_timer.pop(key, None)
        if t:
            t.cancel()
        t = threading.Timer(0.8, lambda: _safe(lambda: flush_files(S)))
        t.daemon = True
        _files_timer[key] = t
        t.start()


def _safe(fn):
    try:
        fn()
    except Exception:
        pass


def _apply_style(S, data, sid=None, name=None):
    m = _model(data)
    S.set_section("subtitle_style", m)
    ch = None
    try:
        ch = ST.read_choice(S.dir)
    except store.DamagedFile:
        pass
    if sid is not None:
        ST.write_choice(S, sid, name or "", m.model_dump())
    elif ch is None:
        ST.write_choice(S, None, "Made for this video", m.model_dump())
    return m


def _para(S, a):
    pi = a.get("pi")
    if not isinstance(pi, int) or not 0 <= pi < len(S.engine.p["paragraphs"]):
        raise Bad("That paragraph is not there any more. Reload the page.")
    if not S.engine.p["paragraphs"][pi].get("words") or not S.engine.p["paragraphs"][pi].get("audio_file"):
        raise Bad("This paragraph has no aligned words yet. Use Re-align, then edit.")
    return pi


def _commit(S, pi, new, raw):
    SW.check_list(new)
    data = SW.read(S.dir)
    ab = _audio_abs(S, pi)
    h = SW.audio_hash(ab)
    if not h:
        raise Bad("The audio file of this paragraph is missing.")
    r3 = lambda l: [[w[0], round(w[1], 3), round(w[2], 3)] for w in l]
    if r3(new) == r3(raw):
        SW.drop_paragraph(data, pi)                                  # back to the aligned words: no edit to keep
    else:
        SW.set_paragraph(data, pi, h, new)
    SW.write(S.dir, data)
    S._enq(SW.FILE)
    _later_files(S)


def _limit(S, pi):
    return float(S.engine.p["paragraphs"][pi].get("duration") or 0) or 1e9


def reconcile(S):
    paras = [(i, _audio_abs(S, i) if S.engine.p["paragraphs"][i].get("audio_file") else None) for i in range(len(S.engine.p["paragraphs"]))]
    raws = {i: [[str(t), float(a), float(b)] for t, a, b in (q.get("words") or [])] for i, q in enumerate(S.engine.p["paragraphs"])}
    try:
        return SW.reconcile(S.dir, paras, raws)
    except store.DamagedFile:
        return []


def _ok(S, root, **extra):
    return {"ok": True, **state(S, root), **extra}


def act(S, root, a):
    op = (a or {}).get("op")
    try:
        if op == "state":
            _need(S)
            if a.get("sig") and a["sig"] == _sig(S) and not a.get("force"):
                return {"ok": True, "same": True}
            reconcile(S)
            return state(S, root)
        _need(S)
        if op == "choose":
            s = ST.get(S, a.get("id"))
            if s is None:
                raise Bad("That style is not there any more.")
            _apply_style(S, s["data"], s["id"], s["name"])
            return _ok(S, root)
        if op == "apply":
            m = _apply_style(S, a.get("style") or {})
            cur = m.model_dump()
            ch = ST.read_choice(S.dir)
            used = ST.used_counts(S)
            words = gather(S)[0]
            return {"ok": True, "sig": _sig(S), "style": cur, "choice": ch, "applied": True, "saved": [_row(s, used, (ch or {}).get("id"), cur) for s in ST.list_styles(S)[0]],
                    **(cues_json(words, m) if words else {})}
        if op == "check_json":
            return {"ok": True, **check_json(a.get("text"))}
        if op == "save_new":
            name = (a.get("name") or "").strip()
            m = _model(a.get("style") or {})
            try:
                sid = ST.save(S, m.model_dump(), name, "new")
            except ST.NameTaken as e:
                return {"ok": False, "name_taken": True, "id": e.sid, "error": f"A style called \"{e.name}\" already exists. Update it, or pick another name."}
            _apply_style(S, m.model_dump(), sid, name)
            if a.get("scope") == "channel":
                store.save_default(S.shared, "subtitle_style", m.model_dump())
            return _ok(S, root, saved_id=sid, scope=a.get("scope") or "video")
        if op == "update":
            sid = a.get("id")
            old = ST.get(S, sid)
            if old is None:
                raise Bad("That style is not there any more: save it as a new style.")
            m = _model(a.get("style") or {})
            others = ST.used_by(S, sid, S.dir)
            if others and not a.get("confirm"):
                mine = (ST.read_choice(S.dir) or {}).get("id") == sid
                n = len(others) + (1 if mine else 0)
                return {"ok": False, "need_confirm": True, "used": n, "error": f"Used in {n} video{'s' if n != 1 else ''}{', this one included' if mine else ''}. Update changes it in all of them (a video where you edited the style by hand keeps its edit). Update anyway?"}
            name = (a.get("name") or old["name"]).strip()
            try:
                ST.save(S, m.model_dump(), name, "update", sid)
            except ST.NameTaken as e:
                return {"ok": False, "name_taken": True, "id": e.sid, "error": f"A style called \"{e.name}\" already exists. Pick another name."}
            _apply_style(S, m.model_dump(), sid, name)
            up, kept, bad = ST.push_update(S, sid, old["data"], m.model_dump())
            return _ok(S, root, updated=len(up), kept=len(kept), failed=len(bad))
        if op == "channel_default":
            store.save_default(S.shared, "subtitle_style", _model(a.get("style") or {}).model_dump())
            return {"ok": True}
        if op == "cues":
            words = gather(S)[0]
            m = _model(a.get("style") or {})
            return {"ok": True, **cues_json(words, m)} if words else {"ok": True, "cues": [], "flags": {}, "stats": {"cues": 0, "flagged": 0, "longest": 0, "max_lines": 0, "cps": 0}}
        if op == "frame":
            t = float(a.get("t") or 0)
            p = true_frame(S, a.get("style") or {}, int(a.get("beat") or 0), t, a.get("aspect") or "16:9", int(a.get("w") or 1280))
            return {"ok": True, "path": p, "t": t}
        if op == "beat_pic":
            bp = beat_pic(S, int(a.get("beat") or 0))
            return {"ok": True, "pic": bp}
        if op == "overlaps":
            m = _model(a.get("style") or {})
            words = gather(S)[0]
            return {"ok": True, "items": overlaps(S, m.model_dump(), cues_json(words, m), a.get("aspect") or "16:9") if words else []}
        if op == "contrast":
            m = _model(a.get("style") or {})
            return {"ok": True, **contrast(S, m.model_dump(), int(a.get("beat") or 0), a.get("aspect") or "16:9", a.get("lines") or [])}
        if op == "fix_pacing":
            words = gather(S)[0]
            return {"ok": True, **fix_pacing(_model(a.get("style") or {}).model_dump(), words)}
        if op == "derive_short":
            return {"ok": True, "style": derive_short(_model(a.get("style") or {}).model_dump())}
        if op == "export":
            return _export(S, a)
        if op == "audio":
            return {"ok": True, **episode_audio(S)}
        if op == "docs":
            return {"ok": True, "fields": field_docs()}
        if op == "ai":
            return {"ok": True, "text": S.docs("subtitle_style") + "\n\nCURRENT STYLE OF THIS VIDEO (flat JSON, keep this shape)\n" + json.dumps(S.get("subtitle_style").model_dump(), indent=2)}
        if op == "dismiss_notice":
            d = SW.read(S.dir)
            d["notices"] = [n for n in d["notices"] if n.get("at") != a.get("at")]
            SW.write(S.dir, d)
            return {"ok": True}
        if op == "realign":
            pi = a.get("pi")
            if not isinstance(pi, int) or not 0 <= pi < len(S.engine.p["paragraphs"]):
                raise Bad("That paragraph is not there any more.")
            if S.engine.st[pi]["audio"] != "done":
                raise Bad("This paragraph has no audio yet.")
            if S.engine.aligner is None:
                raise Bad("The aligner is not loaded in this session, so words cannot be timed now.")
            d = SW.read(S.dir)
            gone = SW.drop_paragraph(d, pi)
            if gone:
                n_ = SW.edit_count(current_local(S, pi)[1], gone.get("words") or [])
                SW.add_notice(d, pi, "realigned", f"Paragraph {pi + 1} was aligned again, so your {n_} word edit{'s' if n_ != 1 else ''} there {'were' if n_ != 1 else 'was'} replaced.", n_)
                SW.write(S.dir, d)
            S.engine.redo(pi, "subs")
            S.engine.start()
            return _ok(S, root, started=True)
        if op.startswith("word_"):
            return _word_op(S, root, op, a)
        if op == "find_replace":
            return _find_replace(S, root, a)
        raise Bad(f"unknown action {op!r}")
    except Bad as e:
        return {"ok": False, "error": str(e)}
    except spec.SpecError as e:
        return {"ok": False, "error": "The style is not valid: " + "; ".join(f"{p}: {m}" for p, m in e.errors[:3])}
    except store.DamagedFile as e:
        return {"ok": False, "error": str(e), "damaged": True}
    except (ValueError, OSError) as e:
        return {"ok": False, "error": human(e)}


def human(e):
    r = str(e).lower()
    if any(k in r for k in ("no space left", "errno 28", "read-only file system", "errno 30", "permission denied")):
        return "Not saved: the disk is full or not writable. Free some space, then retry. Nothing was changed."
    return str(e) if isinstance(e, ValueError) else f"{type(e).__name__}: {e}"


def _word_op(S, root, op, a):
    if op == "word_reset":
        pi = a.get("pi")
        d = SW.read(S.dir)
        if SW.drop_paragraph(d, pi) is not None:
            SW.write(S.dir, d)
            S._enq(SW.FILE)
            _later_files(S)
        return _ok(S, root)
    if op == "word_accept_all":
        d = SW.read(S.dir)
        n = len(d["paragraphs"])
        d["paragraphs"] = {}
        SW.write(S.dir, d)
        _later_files(S)
        return _ok(S, root, accepted=n)
    if op == "word_accept_line":
        by = {}
        for pj, k in (a.get("words") or []):
            if not isinstance(pj, int) or not isinstance(k, int):
                raise Bad("Bad word list.")
            by.setdefault(pj, []).append(k)
        for pj, ks in by.items():
            _para(S, {"pi": pj})
            c2, r2 = current_local(S, pj)
            for k in sorted(ks):
                try:
                    c2 = SW.accept_word(r2, c2, k)
                except SW.Bad:
                    pass
            _commit(S, pj, c2, r2)
        return _ok(S, root)
    pi = _para(S, a)
    cur, raw = current_local(S, pi)
    idx = a.get("idx")
    lim = _limit(S, pi)
    note = ""
    if op == "word_text":
        new, n = SW.edit_text(cur, idx, a.get("text"))
        note = "split" if n > 1 else ""
    elif op == "word_times":
        ls, le = to_local(S, pi, SW._num(a.get("start"), "Start"), SW._num(a.get("end"), "End"))
        new, cl = SW.set_times(cur, idx, ls, le, lim)
        note = "clamped" if cl else ""
    elif op == "word_nudge":
        new, cl = SW.nudge(cur, idx, a.get("dt"), lim, a.get("which") or "both")
        note = "clamped" if cl else ""
    elif op == "word_delete":
        new = SW.delete(cur, idx)
    elif op == "word_merge":
        new = SW.merge(cur, idx)
    elif op == "word_accept":
        new = SW.accept_word(raw, cur, idx)
    elif op == "word_accept_para":
        new = [list(w) for w in raw]
    else:
        raise Bad(f"unknown action {op!r}")
    _commit(S, pi, new, raw)
    return _ok(S, root, note=note)


def _find_replace(S, root, a):
    find, repl = (a.get("find") or "").strip(), (a.get("repl") or "").strip()
    if not find or re.search(r"\s", find) or re.search(r"\s", repl):
        raise Bad("Find and replace work on one word at a time (no spaces). Text only: the audio and the times do not change.")
    if len(find) > MAX_FIND or len(repl) > SW.MAX_WORD:
        raise Bad("That word is too long.")
    repl = SW.clean_text(repl)
    if not repl:
        raise Bad("The replacement cannot be empty.")
    case = bool(a.get("case"))
    hits = []
    plan = {}
    for pi, q in enumerate(S.engine.p["paragraphs"]):
        if not q.get("words") or not q.get("audio_file"):
            continue
        cur, raw = current_local(S, pi)
        new, n = [list(w) for w in cur], 0
        for k, w in enumerate(cur):
            m = re.match(r"^([^\w']*)(.*?)([^\w']*)$", w[0])
            core = m.group(2)
            if (core == find) if case else (core.lower() == find.lower()):
                new[k][0] = m.group(1) + repl + m.group(3)
                n += 1
        if n:
            hits.append({"pi": pi, "n": n})
            plan[pi] = (new, raw)
    if a.get("preview"):
        return {"ok": True, "hits": hits, "total": sum(h["n"] for h in hits)}
    for pi, (new, raw) in plan.items():
        _commit(S, pi, new, raw)
    return _ok(S, root, replaced=sum(h["n"] for h in hits))


def _export(S, a):
    kind = a.get("kind")
    if kind not in ("srt", "vtt", "ass"):
        raise Bad("Unknown file type.")
    m = _model(a.get("style") or S.get("subtitle_style").model_dump())
    words = gather(S)[0]
    if not words:
        raise Bad("There are no words yet: finish the Voice step first.")
    ws = [Word(w[0], w[1], w[2]) for w in words]
    cues, _p = build(words, m)
    if kind == "ass":
        asp = S.get("render").aspect
        W, H = render.frame_size(S.get("render"))
        text = ass.build_ass(ws, m, W, H)
    elif kind == "srt":
        text = subtitles.to_srt(cues)
    else:
        text = subtitles.to_vtt(cues)
    folder = re.sub(r"[^A-Za-z0-9._-]+", "_", S.project["folder"])[:80] or "video"
    return {"ok": True, "name": f"{folder}-subtitles.{kind}", "text": text, "cues": len(cues)}
