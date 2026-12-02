"""Per-beat state, derived (never stored) from the plan, the search results and compile_plan's own problems. Pure.
States: ok | needs pick | needs search | stale | blocked. 'blocked' comes from compile_plan's block problems for that beat: there is no second implementation of the rules."""
from collections import defaultdict
from typing import NamedTuple

OK, NEEDS_PICK, NEEDS_SEARCH, STALE, BLOCKED = "ok", "needs pick", "needs search", "stale", "blocked"
ORDER = (OK, NEEDS_PICK, NEEDS_SEARCH, STALE, BLOCKED)
GLYPH = {OK: "✔", NEEDS_PICK: "○", NEEDS_SEARCH: "○", STALE: "▲", BLOCKED: "✖"}


class BeatState(NamedTuple):
    state: str
    detail: str = ""


def derive(beats, plan, candidates, stale_search, problems):
    """beats: split_beats(). plan: VisualPlan or None. candidates: {beat str: [cand]}. stale_search: set of beat ids searched for older text.
    problems: compile_plan problems (strict). -> {beat id: BeatState}"""
    if plan is None:
        return {b.id: BeatState(BLOCKED, "no plan yet") for b in beats}
    recs = {r.beat: r for r in plan.beats}
    blocks = defaultdict(list)
    for p in problems:
        if p.level == "block" and p.beat is not None:
            blocks[p.beat].append(p.text)
    out = {}
    for b in beats:
        r = recs.get(b.id)
        if r is None:
            out[b.id] = BeatState(BLOCKED, "no record in the visual_plan")
        elif r.sha != b.sha:
            out[b.id] = BeatState(STALE, "the script text changed after this record was made")
        elif r.show == "picture" and not r.picks:
            pool = candidates.get(str(b.id)) or []
            if not pool:
                out[b.id] = BeatState(NEEDS_SEARCH, "no results yet" if str(b.id) not in candidates else "0 results: change the queries and search again")
            elif b.id in stale_search:
                out[b.id] = BeatState(STALE, "results were found for older text: search again")
            else:
                out[b.id] = BeatState(NEEDS_PICK, f"{len(pool)} results to choose from")
        elif r.show == "picture" and b.id in stale_search:
            out[b.id] = BeatState(STALE, "results were found for older text: the picks may be wrong, search again")
        elif blocks.get(b.id):
            out[b.id] = BeatState(BLOCKED, blocks[b.id][0].split(": ", 1)[-1])
        else:
            out[b.id] = BeatState(OK, {"picture": "picture picked", "diagram": "diagram", "card": "text card", "media": "your media"}[r.show])
    return out


def summary(states):
    """{state: count}"""
    n = {s: 0 for s in ORDER}
    for v in states.values():
        n[v.state] += 1
    return n
