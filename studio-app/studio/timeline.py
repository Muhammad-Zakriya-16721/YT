"""Turns a scene_plan + word timings into a gap-free timeline of image segments.

Rules: scenes of a paragraph start at the paragraph start, then at the words named in `starts_at` (else evenly spaced).
The timeline is contiguous from 0 to the end of the audio, so there is never a black gap.
"""
import re
from dataclasses import dataclass, field


@dataclass
class Seg:
    start: float
    end: float
    paragraph: int                 # 1-based
    scene: int                     # 1-based index in the plan, 0 = filler for a paragraph with no scene
    asset: dict | None = None
    motion: str = "push_pull"
    note: str = ""
    crop: dict | None = None       # {"x","y","w","h"} fractions of the image; None = whole image
    fit: bool = False              # show the whole picture over blurred bars instead of filling the frame
    generated: dict | None = None  # spec.Generated fields: a drawn schematic/text card instead of an image
    auto: bool = False             # True when the app invented this shot by splitting a long scene
    annotations: list = field(default_factory=list)   # drawn cues with absolute times: spec.Annotation fields + t0, t1
    media: dict | None = None      # spec.MediaRef fields: the user's own picture / GIF / clip (looked up in the media registry at render time)
    claim: str | None = None       # legend | disputed | speculation | documented: the first three draw a small tag in the corner
    lower_third: dict | None = None  # spec.LowerThird fields + absolute t0, t1 (the same dict on every shot of the scene)
    dip: tuple | None = None       # (seconds of fade from black at the start, seconds of fade to black at the end); set by render.mark_dips

    @property
    def dur(self):
        return self.end - self.start


def _norm(s):
    return re.sub(r"[^a-z0-9 ]+", "", s.lower().replace("-", " ")).split()


def find_phrase(words, phrase, after=0):
    """Index of the first word of `phrase` in words ([text,start,end]) at or after index `after`, or None."""
    want = _norm(phrase)
    if not want:
        return None
    toks = []
    for i, w in enumerate(words):
        for t in _norm(w[0]):
            toks.append((t, i))
    for k in range(len(toks) - len(want) + 1):
        if toks[k][1] >= after and all(toks[k + j][0] == want[j] for j in range(len(want))):
            return toks[k][1]
    return None


_AUTO = [(0, 0, .62, .62), (.38, .38, .62, .62), (.19, .19, .62, .62), (.38, 0, .62, .62), (0, .38, .62, .62)]   # sub-regions of the base view
_AUTO_MOTION = ["push", "pan", "pull"]


def _split(sg, look):
    """Split one long segment into equal shots with different crops of the same image. Returns the list (just [sg] when no split is needed)."""
    if not (look.auto_split and sg.asset and sg.dur > look.shot_max_s):
        return [sg]
    n = max(2, round(sg.dur / look.shot_target_s))
    base = sg.crop or {"x": 0, "y": 0, "w": 1, "h": 1}
    out = []
    for k in range(n):
        a, b = sg.start + sg.dur * k / n, sg.start + sg.dur * (k + 1) / n
        if k == 0:
            c = sg.crop
        else:
            fx, fy, fw, fh = _AUTO[(k - 1) % len(_AUTO)]
            c = {"x": base["x"] + base["w"] * fx, "y": base["y"] + base["h"] * fy, "w": base["w"] * fw, "h": base["h"] * fh}
        out.append(Seg(a, b, sg.paragraph, sg.scene, sg.asset, _AUTO_MOTION[k % 3], sg.note, c, auto=k > 0, claim=sg.claim, lower_third=sg.lower_third))   # claim tag and lower third stay on every re-crop
    return out


def _media_warnings(n, sc, seg, media):
    """Plain-text notes about a media scene: missing file, crop on a clip, how a clip of a different length is handled."""
    from . import media as media_mod
    e = (media or {}).get(sc.media.id)
    if e is None:
        return [f"scene {n}: media {sc.media.id} is not in this video's media list"]
    out = []
    if e["kind"] != "image":
        if sc.crop:
            out.append(f"scene {n}: a crop is ignored on a video or GIF clip")
        pol = media_mod.shot_policy(media_mod.source_seconds(e, sc.media.in_s), seg.dur, sc.media.mode, e["kind"])
        if pol["note"]:
            out.append(f"scene {n}: {pol['note']}")
    return out


MIN_GAP = 0.5      # seconds between two phrase anchors in one paragraph
MIN_SCENE = 0.2    # shortest scene the spreading step will create


def _spread(starts, t0, t1):
    """Fill unmatched starts (None) evenly between known neighbours, then force strictly increasing starts that all lie inside [t0, t1)."""
    n = len(starts)
    k = 1
    while k < n:
        if starts[k] is not None:
            k += 1
            continue
        j = k
        while j < n and starts[j] is None:
            j += 1
        lo, hi = starts[k - 1], (starts[j] if j < n else t1)
        for m in range(k, j):
            starts[m] = lo + (hi - lo) * (m - k + 1) / (j - k + 1)
        k = j
    room = max(t1 - t0, 0.0)
    step = min(MIN_SCENE, room / n) if n else 0
    for k in range(1, n):                                              # never earlier than the previous start + step
        starts[k] = max(starts[k], starts[k - 1] + step)
    for k in range(n - 1, 0, -1):                                      # and never so late that later scenes run past the paragraph
        starts[k] = min(starts[k], t1 - step * (n - k))
    return starts


def resolve(plan, paras, look=None, total=None, media=None):
    """plan: validated ScenePlan. paras: [{"start","end","words":[[text,s,e],...]}] on the global timeline.
    media: {media id: registry entry} so clip lengths and missing files can be reported. Returns (segments, warnings). Never raises on content problems: they come back as warnings the UI shows."""
    from .spec import ChannelLook
    look = look or ChannelLook()
    warn_s = look.shot_warn_s
    default_motion = look.motion
    warnings, segs = [], []
    by_p = {}
    for n, sc in enumerate(plan.scenes, 1):
        by_p.setdefault(sc.paragraph, []).append((n, sc))
    nums = [P["index"] + 1 if "index" in P else k for k, P in enumerate(paras, 1)]
    for pi, scenes in by_p.items():
        if pi not in nums:
            warnings.append(f"scene {scenes[0][0]}: paragraph {pi} does not exist or has no finished audio yet")
    flip = 0
    for pi, P in zip(nums, paras):
        scenes = by_p.get(pi, [])
        t0, t1 = P["start"], P["end"]
        if not scenes:
            warnings.append(f"paragraph {pi} has no scene: shows a placeholder")
            segs.append(Seg(t0, t1, pi, 0, None, "none"))
            continue
        starts, cursor, last = [t0], 0, t0
        for k, (n, sc) in enumerate(scenes[1:], 1):
            idx = find_phrase(P["words"], sc.starts_at, cursor) if sc.starts_at else None
            if idx is not None:
                last = max(P["words"][idx][1], last + MIN_GAP)                  # anchors are at least MIN_GAP apart
                starts.append(last)
                cursor = idx + 1
            else:
                if sc.starts_at:
                    warnings.append(f"scene {n}: '{sc.starts_at}' not found in paragraph {pi}, spaced evenly instead")
                starts.append(None)
        starts = _spread(starts, t0, t1)
        for k, (n, sc) in enumerate(scenes):
            s = starts[k]
            e = starts[k + 1] if k + 1 < len(scenes) else t1
            mo = sc.motion or default_motion
            if mo == "push_pull":
                mo, flip = ("push" if flip % 2 == 0 else "pull"), flip + 1
            seg = Seg(s, e, pi, n, sc.asset.model_dump() if sc.asset else None, mo, sc.note, sc.crop.model_dump() if sc.crop else None,
                      generated=sc.generated.model_dump() if sc.generated else None, fit=sc.fit,
                      media=sc.media.model_dump() if sc.media else None, claim=sc.claim)
            if sc.lower_third:
                lt0 = min(s + sc.lower_third.start_s, max(s, e - 1.0))
                seg.lower_third = {**sc.lower_third.model_dump(), "t0": round(lt0, 3), "t1": round(min(lt0 + sc.lower_third.duration_s, e), 3)}
            i0 = next((i for i, w in enumerate(P["words"]) if w[1] >= s - 0.05), 0)         # an `at` phrase is looked for from the start of THIS scene
            for an in sc.annotations:
                ta = None
                if an.at:
                    idx = find_phrase(P["words"], an.at, i0)
                    ta = P["words"][idx][1] if idx is not None and P["words"][idx][1] < e else None
                    if ta is None:
                        warnings.append(f"scene {n}: annotation phrase '{an.at}' not found in this scene, used start_s {an.start_s}")
                if ta is None:
                    ta = s + an.start_s
                ta = min(max(ta, s), e - 0.3)
                d = an.model_dump()
                d.update(t0=ta, t1=min(ta + an.duration_s, e))
                seg.annotations.append(d)
                if not sc.asset and not (sc.media and (media or {}).get(sc.media.id, {}).get("kind", "image") == "image"):
                    warnings.append(f"scene {n}: annotation needs an image (it is drawn on the image)" if not sc.media else f"scene {n}: annotations are not supported on video or GIF clips and are ignored")
            parts = [seg] if seg.annotations else _split(seg, look)
            if len(parts) > 1:
                warnings.append(f"scene {n} ({seg.dur:.0f}s) was split into {len(parts)} shots automatically; the extra crops are generic, so "
                                "add your own scenes or crops for important moments")
            segs.extend(parts)
            if sc.asset is None and sc.generated is None and sc.media is None:
                warnings.append(f"scene {n}: no image yet (placeholder)")
            if sc.media is not None:
                warnings.extend(_media_warnings(n, sc, seg, media))
            if sc.generated is not None and sc.generated.kind != "text_card":
                from .generated import spec_of
                run = spec_of(sc.generated.model_dump())["duration"]
                if run > seg.dur + 0.05:
                    warnings.append(f"scene {n}: the diagram runs {run:g}s but its shot lasts {seg.dur:.1f}s, so the end is cut off; "
                                    "shorten the diagram or give the scene more narration")
    seen = {}
    for sg in segs:                                                    # the same picture twice with the same framing looks like a mistake
        if sg.asset or sg.media:
            key = (sg.asset["source"], sg.asset["id"], tuple(sorted((sg.crop or {}).items()))) if sg.asset else ("media", sg.media["id"], sg.media["in_s"], tuple(sorted((sg.crop or {}).items())))
            if key in seen and sg.scene != seen[key]:
                warnings.append(f"scene {sg.scene} repeats the image of scene {seen[key]} with the same framing; use a different crop or image")
            seen.setdefault(key, sg.scene)
    for sg in segs:                                                    # research: at most 2 cues at once (3 hard cap) or comprehension drops
        ev = sorted(a["t0"] for a in sg.annotations) + sorted(a["t1"] for a in sg.annotations)
        peak = max((sum(1 for a in sg.annotations if a["t0"] <= t < a["t1"]) for t in ev), default=0)
        if peak > 2:
            warnings.append(f"scene {sg.scene}: {peak} annotations visible at once; more than 2 tends to clutter, stagger them")
    if segs and total is not None and segs[-1].end < total:
        segs[-1].end = total
    for sg in segs:
        if sg.dur > warn_s:
            warnings.append(f"scene {sg.scene or 'filler'} (paragraph {sg.paragraph}) stays {sg.dur:.1f}s, over the {warn_s:g}s warning")
    return segs, warnings
