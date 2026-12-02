"""Pick-time checks: pure functions over the plan, the search results and the frame size. Warn level only (nothing here blocks a compile).
Each result carries a stable code so the UI and the packets can group or hide them without reading text."""
from typing import NamedTuple, Optional

from .. import package

LOW_RES_FRACTION = 0.8        # judgement value: a picture under 80% of the frame width gets upscaled and looks soft with a slow zoom (same rule as Session.fetch_images)
LOW_RES, DUPLICATE_PICK = "low_res", "duplicate_pick"


class PickWarning(NamedTuple):
    code: str
    text: str
    beat: Optional[int] = None


def is_low_res(cand, frame, fraction=LOW_RES_FRACTION):
    """cand: search result with width/height (either may be None = unknown -> not judged). frame: (w, h) of the output.
    A vertical frame is filled by the picture's height, so its SHORT side is judged against the frame height."""
    w, h = cand.get("width"), cand.get("height")
    if not isinstance(w, (int, float)) or not isinstance(h, (int, float)) or w <= 0 or h <= 0:
        return False
    fw, fh = frame
    vertical = fh > fw
    return (min(w, h) if vertical else max(w, h)) < fraction * (fh if vertical else fw)


def pick_warnings(plan, candidates, frame):
    """plan: VisualPlan. candidates: {beat_id (str): [cand, ...]}. Picks that do not resolve are skipped (compile_plan reports those as blocks)."""
    out, first_use = [], {}
    for r in plan.beats:
        if r.show != "picture":
            continue
        for pick in dict.fromkeys(r.picks):
            try:
                pb, pn = pick.split(".")
                c = (candidates.get(pb) or [])[int(pn) - 1]
                if int(pn) < 1:
                    continue
            except (ValueError, IndexError):
                continue
            if is_low_res(c, frame):
                out.append(PickWarning(LOW_RES, f"beat {r.beat}: pick {pick} is {int(c['width'])}x{int(c['height'])} px, under {int(LOW_RES_FRACTION * 100)}% of the frame: it will look soft", r.beat))
            key = (c.get("source"), c.get("id"))
            if key in first_use and first_use[key] != r.beat:
                out.append(PickWarning(DUPLICATE_PICK, f"beat {r.beat}: pick {pick} is the same image as the pick of beat {first_use[key]}", r.beat))
            first_use.setdefault(key, r.beat)
    return out


def credit_lines(scene_plan):
    """Credit lines (as they will appear in the description) for the CC-BY pictures of a compiled scene_plan (dict or model)."""
    sp = scene_plan.model_dump() if hasattr(scene_plan, "model_dump") else scene_plan
    keys = ("source", "id", "title", "creator", "licence", "credit", "page_url")
    entries = [{k: sc["asset"].get(k) for k in keys} for sc in sp.get("scenes", []) if sc.get("asset") and sc["asset"].get("licence") == "CC-BY"]
    return package.credits_text(entries).splitlines()[1:]
