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


# ------------------------------------------------------------------ the left rail
def _chip_beats(S, states, plan):
    return ("✔", f"{len(states)} beats") if states else ("▲", "no script")


def _chip_plan(S, states, plan):
    if plan is None:
        return "○", "not yet"
    bad = sum(1 for v in states.values() if (v.state == st.STALE and "script text" in v.detail) or (v.state == st.BLOCKED and "no record" in v.detail))
    return ("▲", f"{bad} to fix") if bad else ("✔", "planned")


CHIPS = {"beats": _chip_beats, "plan": _chip_plan}              # later parts add "search", "picks", "compile"


def chips(S):
    """[(step, glyph, word)] for the steps built so far, derived from state only (word + glyph, never colour alone)."""
    if not S.dir:
        return [(s, "○", "open a video") for s in CHIPS]
    states, plan = S.beat_states(), S.sections.get("visual_plan")
    return [(s, *fn(S, states, plan)) for s, fn in CHIPS.items()]


def rail_choices(S):
    """[(label, value)] for the step selector."""
    return [(f"{STEPS.index(s) + 1}  {STEP_TITLES[s]}   {g} {w}", s) for s, g, w in chips(S)]
