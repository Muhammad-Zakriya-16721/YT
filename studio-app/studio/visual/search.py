"""The search step shared by Session.search_visuals and the CLI: plan queries -> numbered results + contact sheets."""
import json

from .. import assets, finder


def read_contact(*paths):
    """wikimedia_contact from the first settings.json that has one (never logged, never returned to callers' output)."""
    for path in paths:
        try:
            with open(path, encoding="utf-8") as f:
                c = (json.load(f).get("wikimedia_contact") or "").strip()
        except (OSError, ValueError, AttributeError):
            continue
        if c and not any(ch in c for ch in "\r\n()"):
            return c
    return None


def search_plan(beats, plan, sources, sheets_dir, contact=None):
    """Searches the plan's picture records that have no pick yet (a pick like '3.1' must keep its meaning, so records with picks are left alone)
    and whose sha still matches. Returns (found {beat_id str: [candidate]}, searched ids, status, warnings)."""
    sources = [s for s in sources if s in assets.SEARCHERS]
    if not sources:
        raise ValueError("no source with a search is allowed (channel_look.sources)")
    cur, warnings = {b.id: b for b in beats}, []
    todo = [{"id": r.beat, "text": cur[r.beat].text, "queries": r.queries} for r in plan.beats
            if r.show == "picture" and not r.picks and r.beat in cur and cur[r.beat].sha == r.sha]
    stale = [r.beat for r in plan.beats if r.beat not in cur or cur[r.beat].sha != r.sha]
    if stale:
        warnings.append(f"skipped stale beats {stale} (the script changed): rewrite their records")
    if not contact:
        warnings.append("no wikimedia_contact in settings.json: Wikimedia gets a generic User-Agent and may refuse it")
    if not todo:
        return {}, [], {}, warnings
    found, status = finder.run(todo, sheets_dir, tuple(sources), contact=contact)
    return {str(k): v for k, v in found.items()}, [t["id"] for t in todo], status, warnings
