"""Handlers for the Visuals tab: plain data in, plain data out, no Gradio. Every function takes the Session; failures come back as ui_text.Msg, never as a raised
exception (decision 13: busy states are messages). The Gradio layer (visuals_ui.py) only wires these to widgets."""
import json

from . import spec, ui_text as U
from .visual import state as st

STEPS = ("beats", "plan", "search", "picks", "compile")
STEP_TITLES = {"beats": "Beats", "plan": "Plan", "search": "Search", "picks": "Picks", "compile": "Compile"}


def fmt_time(s):
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def _guard(S, fn):
    """Runs fn(); returns (result, None) or (None, Msg)."""
    try:
        if not S.dir:
            return None, U.no_video()
        return fn(), None
    except Exception as e:                                         # shown as a banner, never swallowed
        return None, U.from_exception(e)


# ------------------------------------------------------------------ step 1: beats
BEAT_HEADERS = ["Beat", "Para", "Est. start", "State", "Text"]


def beats_rows(S, problems_only=False):
    """-> (rows, Msg or None). Times are estimates until the voice exists, shown with '~'."""
    rows, err = _guard(S, lambda: S.beats_view(problems_only))
    if err:
        return [], err
    return [[r["id"], r["paragraph"], "~" + fmt_time(r["start_est_s"]), f"{st.GLYPH[r['state']]} {r['state']}" + (f": {r['detail']}" if r["state"] != st.OK else ""), r["text"]] for r in rows], None


def plan_packet(S):
    text, err = _guard(S, S.plan_packet)
    return (text or ""), err


# ------------------------------------------------------------------ step 2: plan
def plan_text(S):
    """The current visual_plan as an envelope JSON, '' when none."""
    if not S.dir or "visual_plan" not in S.sections:
        return ""
    return json.dumps({"section": "visual_plan", "name": "", "data": S.sections["visual_plan"].model_dump()}, indent=2, ensure_ascii=False)


def apply_plan(S, text):
    """-> (Msg, error rows [[Beat, Field, Problem]], error list for the AI ''). Nothing is applied on any error."""
    if not S.dir:
        return U.no_video(), [], ""
    old = S.sections.get("visual_plan")
    try:
        if not (text or "").strip():
            return U.paste_empty(), [], ""
        S.apply_paste(text, default_section="visual_plan", strict_section=True)
    except spec.SpecError as e:
        msg, rows = U.paste_error(e, text)
        return msg, U.error_table(rows), (U.error_list_for_ai(rows) if rows else "")
    except Exception as e:
        return U.from_exception(e), [], ""
    return U.Msg("ok", U.plan_diff(old, S.sections["visual_plan"])), [], ""


def undo_plan(S):
    _, err = _guard(S, S.undo_visual_plan)
    return err or U.Msg("ok", "Undone: the plan from before the last Apply is back.")


# ------------------------------------------------------------------ step 3: search
SOURCE_HEADERS = ["Source", "State", "Detail"]


def search_view(S):
    """-> (progress text, source rows, [Msg notes], busy bool). Cheap: called by the 1 s timer."""
    if not S.dir:
        return "", [], [], False
    s = S.search_state()
    rows = [[U.SOURCE_NAMES.get(k, k), {"ok": "✔ ok", "rate_limited": "▲ rate limited", "failed": "✖ failed"}.get(v["state"], v["state"]), v["text"] if v["state"] != "ok" else ""]
            for k, v in sorted(s["status"].items())]
    notes = U.source_messages(s["status"]) if s["state"] != "running" else []
    if s["state"] in ("done", "cancelled", "failed", "interrupted") and not S.contact_set():
        notes.append(U.no_contact())
    stale = S.stale_search_beats() if s["state"] != "running" else []
    if stale:
        notes.append(U.Msg("warn", f"Search is stale for beat{'s' if len(stale) > 1 else ''} {', '.join(map(str, stale))}: the script text changed after they were searched.", "Re-search those beats."))
    return U.progress_text(s), rows, notes, s["state"] == "running"


def search_start(S, beat_ids=None):
    """Search button: only beats without results. beat_ids: re-search these (their picks must be cleared first, see research_beat)."""
    _, err = _guard(S, lambda: S.start_search(beat_ids=beat_ids, only_missing=beat_ids is None))
    if err:
        return err
    s = S.search_state()
    if s["total"] == 0:
        return U.nothing_to_search()
    return U.Msg("info", f"Searching {s['total']} beat{'s' if s['total'] != 1 else ''}...", "You can leave this tab; the search keeps running.")


def search_cancel(S):
    ok, err = _guard(S, S.cancel_search)
    return err or (U.Msg("info", "Cancelling: the beat in progress stops at the next wait; finished beats are kept.") if ok else U.Msg("info", "No search is running."))


def research_beat(S, beat, confirmed):
    """Re-search one beat. A beat that has picks needs confirmed=True (its picks are cleared first). -> (Msg, needs_confirm)"""
    def run():
        plan = S.sections.get("visual_plan")
        rec = next((r for r in plan.beats if r.beat == beat), None) if plan else None
        if rec is None:
            raise ValueError(f"beat {beat} has no record in the visual_plan")
        if rec.picks and not confirmed:
            return rec.picks
        if rec.picks:
            S.set_picks(beat, [])
        S.start_search(beat_ids=[beat])
        return None
    picks, err = _guard(S, run)
    if err:
        return err, False
    if picks:
        return U.Msg("warn", f"Beat {beat} already has {'picks' if len(picks) > 1 else 'a pick'} ({', '.join(picks)}). Searching again replaces its results, so the picks are cleared first.",
                     "Press 'Yes, clear and search again' to continue."), True
    return U.Msg("info", f"Searching beat {beat}...", "You can leave this tab; the search keeps running."), False


# ------------------------------------------------------------------ step 4: picks
PICK_HEADERS = ["Beat", "State", "Picks", "Text"]
CAND_HEADERS = ["#", "Title", "Creator", "Date", "Licence", "Size", "Source page"]


def picks_rows(S, only_picture=True):
    rows, err = _guard(S, S.beats_view)
    if err:
        return [], err
    plan = S.sections.get("visual_plan")
    recs = {r.beat: r for r in plan.beats} if plan else {}
    out = []
    for r in rows:
        rec = recs.get(r["id"])
        if only_picture and (rec is None or rec.show != "picture") and r["state"] == st.OK:
            continue
        out.append([r["id"], f"{st.GLYPH[r['state']]} {r['state']}" + (f": {r['detail']}" if r["state"] != st.OK else ""), ", ".join(rec.picks) if rec else "", r["text"][:90]])
    return out, None


def _size(c):
    w, h = c.get("width"), c.get("height")
    return f"{int(w)}x{int(h)}" if isinstance(w, (int, float)) and isinstance(h, (int, float)) else "?"


def _link(c):
    u = c.get("page_url") or ""
    return f"[open]({u})" if u.startswith("https://") and not any(ch in u for ch in "()[] \n") else ""


def viewer(S, beat):
    """The result sheet of one beat. -> (sheet path or None, candidate rows, header text, Msg or None). The sheet is rebuilt when its file is missing (decision 12)."""
    def run():
        beats = {b.id: b for b in S.beats()}
        if beat not in beats:
            raise ValueError(f"the script has {len(beats)} beats; there is no beat {beat}")
        cands = S._candidates().get(str(beat)) or []
        state = S.beat_states()[beat]
        rec = next((r for r in S.sections["visual_plan"].beats if r.beat == beat), None) if "visual_plan" in S.sections else None
        head = f"**Beat {beat}**  ·  {st.GLYPH[state.state]} {state.state}" + (f" ({state.detail})" if state.detail else "") + f"\n\n{beats[beat].text}"
        if rec and rec.picks:
            head += f"\n\nPicked: {', '.join(rec.picks)}"
        path = S.ensure_sheet(beat) if cands else None
        rows = [[f"{beat}.{n}", c.get("title") or "(untitled)", c.get("creator") or "unknown", c.get("date") or "?", c.get("licence") or "?", _size(c), _link(c)] for n, c in enumerate(cands, 1)]
        return path, rows, head
    r, err = _guard(S, run)
    return (r + (None,)) if r else (None, [], "", err)


def choose(S, beat, n, add=False):
    """Pick result n of this beat (replaces the current pick unless add). -> Msg"""
    def run():
        plan = S.sections.get("visual_plan")
        rec = next((r for r in plan.beats if r.beat == beat), None) if plan else None
        cur = list(rec.picks) if (rec and add) else []
        pick = f"{beat}.{int(n)}"
        if len(cur) >= 4 and pick not in cur:
            raise ValueError("a beat takes up to 4 picks")
        S.set_picks(beat, cur + [pick])
    _, err = _guard(S, run)
    return err or U.Msg("ok", f"Beat {beat}: picked {beat}.{int(n)}.")


def unpick(S, beat):
    _, err = _guard(S, lambda: S.set_picks(beat, []))
    return err or U.Msg("info", f"Beat {beat}: pick cleared.")


def pick_warnings(S):
    """Warn-level pick checks as Markdown lines ('' when none)."""
    w, err = _guard(S, S.pick_checks)
    return "" if err or not w else "\n".join(f"- ▲ {x.text}" for x in w)


def next_needing_pick(S, current=0):
    """Next beat id after `current` (wrapping) whose state needs a pick; None when none does."""
    st_, err = _guard(S, S.beat_states)
    if err:
        return None
    ids = sorted(b for b, v in st_.items() if v.state == st.NEEDS_PICK)
    return next((b for b in ids if b > (current or 0)), ids[0] if ids else None)


def picks_packet(S):
    text, err = _guard(S, S.picks_packet)
    return (text or ""), err


# ------------------------------------------------------------------ the left rail
def _chip_beats(S, states, plan):
    return ("✔", f"{len(states)} beats") if states else ("▲", "no script")


def _chip_plan(S, states, plan):
    if plan is None:
        return "○", "not yet"
    bad = sum(1 for v in states.values() if (v.state == st.STALE and "script text" in v.detail) or (v.state == st.BLOCKED and "no record" in v.detail))
    return ("▲", f"{bad} to fix") if bad else ("✔", "planned")


def _chip_search(S, states, plan):
    j = S.search_state()
    if j["state"] == "running":
        return "…", f"searching {j['done']}/{j['total']}"
    if plan is None:
        return "○", "needs a plan"
    n = sum(1 for v in states.values() if v.state == st.NEEDS_SEARCH)
    stale = sum(1 for v in states.values() if v.state == st.STALE and "older text" in v.detail)
    if j["state"] in ("failed", "interrupted"):
        return "▲", j["state"]
    if n or stale:
        return "▲", f"{n + stale} to search"
    return ("✔", "done") if any(v.state in (st.NEEDS_PICK, st.OK) for v in states.values()) else ("○", "not yet")


def _chip_picks(S, states, plan):
    if plan is None:
        return "○", "needs a plan"
    pics = [b for b, v in states.items() if v.state in (st.NEEDS_PICK, st.OK, st.NEEDS_SEARCH) and any(r.beat == b and r.show == "picture" for r in plan.beats)]
    need = sum(1 for v in states.values() if v.state == st.NEEDS_PICK)
    done = sum(1 for b in pics if states[b].state == st.OK)
    return ("▲", f"{need} need a pick") if need else (("✔", "all picked") if pics and done == len(pics) else ("○", f"{done} of {len(pics)} picked"))


CHIPS = {"beats": _chip_beats, "plan": _chip_plan, "search": _chip_search, "picks": _chip_picks}              # compile is added with step 5


def chips(S):
    """[(step, glyph, word)] for the steps built so far, derived from state only (word + glyph, never colour alone)."""
    if not S.dir:
        return [(s, "○", "open a video") for s in CHIPS]
    states, plan = S.beat_states(), S.sections.get("visual_plan")
    return [(s, *fn(S, states, plan)) for s, fn in CHIPS.items()]


def rail_choices(S):
    """[(label, value)] for the step selector."""
    return [(f"{STEPS.index(s) + 1}  {STEP_TITLES[s]}   {g} {w}", s) for s, g, w in chips(S)]
