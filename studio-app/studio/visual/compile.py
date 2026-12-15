"""visual_plan + beats + search results -> scene_plan dict. Pure and deterministic. Nothing the AI wrote becomes an Asset: pictures are copied from the search results."""
from typing import NamedTuple, Optional

from pydantic import ValidationError

from .. import assets, spec
from .beats import anchor_at

class Problem(NamedTuple):
    level: str                    # "block" | "warn"
    text: str
    beat: Optional[int] = None    # beat id the problem belongs to, None when it concerns the whole plan


GAP_NOTE = "DRAFT: no image picked for"
ASSET_KEYS = ("source", "id", "url", "page_url", "title", "creator", "licence", "credit")


def _asset(cand, look):
    """-> (asset dict, error text). Built from an explicit key list; spec.Asset enforces host, licence and credit."""
    try:
        a = spec.Asset.model_validate({k: (assets.clean_text(cand[k], assets.CAPS[k]) if k in assets.CAPS else cand[k]) for k in ASSET_KEYS if cand.get(k) is not None})
    except (ValidationError, KeyError, TypeError) as e:
        return None, (e.errors()[0]["msg"] if isinstance(e, ValidationError) else f"incomplete search result ({e!r})")
    if a.source not in look.sources:
        return None, f"source '{a.source}' is not allowed by channel_look.sources"
    if a.licence not in look.licences:
        return None, f"licence '{a.licence}' is not allowed by channel_look.licences"
    return a.model_dump(), None


def candidate_problem(cand, look):
    """Why compile_plan would refuse this search result as a picture, or None when it is fine (spec.Asset rules, allowed source, allowed licence).
    Used at pick time so a bad pick is refused with its reason instead of failing later at compile."""
    return _asset(cand, look)[1]


def compile_plan(plan, beats, words_by_paragraph, candidates, look, allow_gaps=False, media=None):
    """plan: VisualPlan. beats: split_beats() result. words_by_paragraph: {paragraph (1-based): [[text, start, end], ...]}.
    candidates: {beat_id (str): [candidate dict, ...]} as written by finder.run. look: ChannelLook.
    media: {media id: registry entry} of the user's uploads (a 'media' record whose id is not in it blocks). allow_gaps: DRAFT mode. A picture beat without a pick becomes a scene with no asset (the app's flagged placeholder, note starts with GAP_NOTE) plus a warn,
    instead of a block. A pick that is wrong (other beat, out of range, not allowed) still blocks. Strict (False) is the default and the only mode a Final render accepts.
    Returns (scene_plan dict, problems [Problem(level, text, beat)]). Any 'block' problem means the dict must not be used."""
    problems, scenes = [], []
    recs = {r.beat: r for r in plan.beats}
    ids = {b.id for b in beats}
    for n in sorted(set(recs) - ids):
        problems.append(Problem("block", f"visual_plan has a record for beat {n}, but the script now has only {len(beats)} beats", n))
    cursor = {}                                                         # paragraph -> where timeline.resolve will search next
    for b in beats:
        r, tag = recs.get(b.id), f"beat {b.id}"
        if r is None:
            problems.append(Problem("block", f"{tag}: no record in the visual_plan", b.id))
            continue
        if r.sha != b.sha:
            problems.append(Problem("block", f"{tag}: stale, the script text changed (sha {r.sha} != {b.sha}); rewrite this record", b.id))
            continue
        shows = []                                                      # (generated or asset, note) per scene of this beat
        if r.show == "picture":
            if not r.picks and allow_gaps:
                problems.append(Problem("warn", f"{tag}: no pick yet, left as a placeholder (draft)", b.id))
                shows.append({"note": f"{GAP_NOTE} beat {b.id}"})
            elif not r.picks:
                problems.append(Problem("block", f"{tag}: show 'picture' but no pick yet", b.id))
                continue
            ok = True
            for pick in dict.fromkeys(r.picks):
                pb, pn = pick.split(".")
                pool = candidates.get(pb) or []
                if int(pb) != b.id:
                    problems.append(Problem("block", f"{tag}: pick {pick} belongs to beat {pb}", b.id))
                elif not 1 <= int(pn) <= len(pool):
                    problems.append(Problem("block", f"{tag}: pick {pick} is out of range (beat {pb} has {len(pool)} results)", b.id))
                else:
                    a, err = _asset(pool[int(pn) - 1], look)
                    if err:
                        problems.append(Problem("block", f"{tag}: pick {pick}: {err}", b.id))
                    else:
                        shows.append({"asset": a})
                        continue
                ok = False
            if not ok:
                continue
        elif r.show == "media":
            if r.media_id not in (media or {}):
                problems.append(Problem("block", f"{tag}: media {r.media_id} does not exist (it was removed, or the id is wrong)", b.id))
                continue
            shows.append({"media": {"id": r.media_id, "in_s": r.media_in_s, "mode": r.media_mode, "fit": r.media_fit}})
        elif r.show == "diagram":
            shows.append({"generated": {"kind": "diagram", "spec": r.diagram}})
        else:
            g = {"kind": "text_card", "title": r.card.title, "text": r.card.text}
            if r.card.doc is not None:
                from .. import cards
                g["card"] = r.card.doc
                paths = {m: media[m]["abs"] for m in cards.media_ids(r.card.doc) if m in (media or {}) and (media[m] or {}).get("abs")}
                if paths:
                    g["card_media"] = paths
            shows.append({"generated": g})
        words = words_by_paragraph.get(b.paragraph) or []
        if b.n_tok and len(words) < b.tok0 + b.n_tok:
            problems.append(Problem("block", f"{tag}: the word list of paragraph {b.paragraph} ({len(words)} words) does not match the script", b.id))
            continue
        first, last, m = not any(s["paragraph"] == b.paragraph for s in scenes), -1, len(shows)
        for j, show in enumerate(shows):
            idx = b.tok0 + j * b.n_tok // m
            if first and j == 0:
                phrase = ""
            else:
                phrase, idx = anchor_at(words, idx, cursor.get(b.paragraph, 0))
                if phrase is None or idx <= last:
                    if j == 0:                                          # no unique phrase: the scene is spaced evenly by timeline.resolve instead
                        problems.append(Problem("warn", f"{tag}: no unique starting phrase in paragraph {b.paragraph}, timing of this scene is approximate", b.id))
                        phrase, idx = "", b.tok0
                    else:
                        problems.append(Problem("warn", f"{tag}: extra pick {j + 1} could not be placed and was left out", b.id))
                        continue
                else:
                    cursor[b.paragraph] = idx + 1
            last = idx
            scenes.append({"paragraph": b.paragraph, "starts_at": phrase, "beat": b.id, "note": r.note, "claim": r.claim, **show,
                           **({"lower_third": r.lower_third.model_dump()} if r.lower_third and j == 0 else {})})       # the bar shows once, on the beat's first scene
    if any(p.level == "block" for p in problems):
        return None, problems
    try:
        return spec.validate("scene_plan", {"scenes": scenes}).model_dump(), problems
    except spec.SpecError as e:
        return None, problems + [Problem("block", str(e))]
