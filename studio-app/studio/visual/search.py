"""The search step shared by Session.search_visuals and the CLI: plan queries -> numbered results + contact sheets."""
import json
import os
import time

from .. import assets, finder, net, store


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


def plan_todo(beats, plan, sources, ids=None, skip=()):
    """-> (todo [{"id","text","queries"}], usable sources, warnings). Picture records with no pick yet (a pick like '3.1' must keep its meaning, so records
    with picks are left alone) and whose sha still matches the script."""
    sources = [s for s in sources if s in assets.SEARCHERS]
    if not sources:
        raise ValueError("no source with a search is allowed (channel_look.sources)")
    cur, warnings = {b.id: b for b in beats}, []
    todo = [{"id": r.beat, "text": cur[r.beat].text, "queries": r.queries} for r in plan.beats
            if r.show == "picture" and not r.picks and r.beat in cur and cur[r.beat].sha == r.sha and (ids is None or r.beat in ids) and r.beat not in skip]
    stale = [r.beat for r in plan.beats if r.beat not in cur or cur[r.beat].sha != r.sha]
    if stale:
        warnings.append(f"skipped stale beats {stale} (the script changed): rewrite their records")
    return todo, sources, warnings


def merge_status(total, new):
    """Keeps the first non-ok outcome per source (a later success must not hide an earlier rate limit)."""
    for k, v in new.items():
        if total.get(k) in (None, "ok"):
            total[k] = v
    return total


def search_plan(beats, plan, sources, sheets_dir, contact=None):
    """Synchronous search used by the CLI. Returns (found {beat_id str: [candidate]}, searched ids, status, warnings)."""
    todo, sources, warnings = plan_todo(beats, plan, sources)
    if not contact:
        warnings.append("no wikimedia_contact in settings.json: Wikimedia gets a generic User-Agent and may refuse it")
    if not todo:
        return {}, [], {}, warnings
    os.makedirs(sheets_dir, exist_ok=True)
    client = net.Client(contact)                                    # one client: rate limits, retries and the circuit breaker cover searches and thumbnails
    found, status = finder.find(todo, tuple(sources), get=client)   # not finder.run: it writes its own candidates.json into the sheets folder
    for b in todo:
        finder.contact_sheet(b, found[b["id"]], os.path.join(sheets_dir, f"contact_{b['id']}.png"), get=client.get_raw)
    return {str(k): v for k, v in found.items()}, [t["id"] for t in todo], status, warnings


META_NAME = "search_meta.json"


def write_meta(path, sources, searched, beats, status, now=None):
    """Written when a search ends: when, which sources, and the sha of every searched beat's text (so a later script edit shows as stale). Merges with the previous file."""
    cur = {b.id: b.sha for b in beats}
    shas = {**((read_meta(path) or {}).get("beats", {})), **{str(n): cur[n] for n in searched if n in cur}}   # beats searched earlier keep their sha
    store.atomic_write_json(path, {"time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), "sources": list(sources), "beats": shas, "status": net.status_to_json(status)})


def read_meta(path):
    try:
        with open(path, encoding="utf-8") as f:
            m = json.load(f)
        return m if isinstance(m, dict) and isinstance(m.get("beats"), dict) else None
    except (OSError, ValueError):
        return None


def stale_beats(meta, beats):
    """Beat ids that were searched but whose text has changed since (or no longer exist). [] when there is no meta."""
    cur = {b.id: b.sha for b in beats}
    return sorted(int(n) for n, sha in (meta or {}).get("beats", {}).items() if cur.get(int(n)) != sha)
