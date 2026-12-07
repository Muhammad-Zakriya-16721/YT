"""Captions as an ASS file (burned in by ffmpeg/libass), styled by a SubtitleStyle from spec.py.

Word highlight uses ASS karaoke: text starts in SecondaryColour (not yet spoken) and flips to PrimaryColour at each word's start (mode "word", tag \\k, verified with a libass frame:
spoken words STAY highlighted until the cue ends). Mode "karaoke" uses \\kf: the same, but the colour fills each word left to right over its time slot.
"""
from .subtitles import Options, Word, build_cues


def options_from_style(st):
    return Options(max_chars=st.max_chars, max_lines=st.max_lines, max_cps=st.max_cps,
                   min_dur=st.min_dur, max_dur=st.max_dur, break_gap=st.break_gap)


def _bgr(hex_, alpha=0):
    h = hex_.lstrip("#")
    return f"&H{alpha:02X}{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def _ts(t):
    cs = int(round(max(t, 0.0) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _clean(s):
    return s.replace("{", "(").replace("}", ")").replace("\\", "/")


def build_ass(words, st, width=1920, height=1080):
    """words: list of subtitles.Word. Returns the .ass text. Burn in with: ffmpeg -vf "ass=file.ass"."""
    cues = build_cues(words, options_from_style(st))
    scale = min(width, height) / 1080                  # vertical 1080x1920 keeps 1080-wide sizes (text would be 1.8x too big if scaled by height)
    num = lambda v: f"{v * scale:g}"
    tag = "kf" if st.highlight_mode == "karaoke" else "k"
    hl = st.highlight_mode in ("word", "karaoke")
    box = st.box.enabled
    if box:
        outline_c, outline_w = _bgr(st.box.color, int(round((1 - st.box.opacity) * 255))), st.box.padding * scale
        border = 3
    else:
        outline_c, outline_w, border = _bgr(st.outline_color), st.outline_width * scale, 1
    primary, secondary = ((_bgr(st.highlight_color), _bgr(st.text_color)) if st.highlight_mode == "word"
                          else (_bgr(st.text_color), _bgr(st.text_color)))
    align = {"bottom": 2, "middle": 5, "top": 8}[st.position]
    style = (f"Style: Main,{st.font},{num(st.size)},{primary},{secondary},{outline_c},{_bgr('#000000', 90)},"
             f"{-1 if st.bold else 0},{-1 if st.italic else 0},0,0,100,100,0,0,{border},{outline_w:g},{st.shadow * scale:g},"
             f"{align},{int(st.margin_h * scale)},{int(st.margin_h * scale)},{int(st.margin_v * scale)},1")
    head = ("[Script Info]\nScriptType: v4.00+\nWrapStyle: 2\nScaledBorderAndShadow: yes\n"
            f"PlayResX: {width}\nPlayResY: {height}\n\n[V4+ Styles]\n"
            "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,"
            "ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
            f"{style}\n\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    lines, k = [], 0
    for c in cues:
        n = len(c.flat.split())
        cw, k = words[k:k + n], k + n
        if len(cw) != n:                                   # cannot happen when build_cues keeps every word; stay safe
            cw = [Word(t, c.start, c.end) for t in c.flat.split()]
        start, end = c.start + st.shift, c.end + st.shift
        parts, wi = [], 0
        for ln in c.lines:
            toks = []
            for tok in ln.split():
                w = cw[wi]
                wi += 1
                nxt = cw[wi].start if wi < len(cw) else end - st.shift
                txt = _clean(tok.upper() if st.uppercase else tok)
                if hl:
                    dur = max(1, int(round((nxt - w.start) * 100)))      # until the next word begins, so there is no dead time
                    toks.append(f"{{\\{tag}{dur}}}{txt}")
                else:
                    toks.append(txt)
            parts.append(" ".join(toks))
        text = "\\N".join(parts)
        if hl and cw:
            lead = int(round((cw[0].start - c.start) * 100))
            if lead > 0:
                text = f"{{\\k{lead}}}" + text
        fade = f"{{\\fad({st.fade_ms},{st.fade_ms})}}" if st.fade_ms else ""
        lines.append(f"Dialogue: 0,{_ts(start)},{_ts(end)},Main,,0,0,0,,{fade}{text}")
    return head + "\n".join(lines) + "\n"
