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
CAND_HEADERS = ["#", "Title", "Creator", "Date", "Licence", "Size", "Why shown", "Source page"]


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


def _why(c):
    """Rank reason (visual/rank.py): the query words this result matched, or that it was moved to the end because it repeats across beats."""
    if c.get("demoted"):
        return "repeat: also found for other beats, moved to the end"
    return "matches: " + ", ".join(c["matches"]) if c.get("matches") else ""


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
        rows = [[f"{beat}.{n}", c.get("title") or "(untitled)", c.get("creator") or "unknown", c.get("date") or "?", c.get("licence") or "?", _size(c), _why(c), _link(c)] for n, c in enumerate(cands, 1)]
        return path, rows, head
    r, err = _guard(S, run)
    return (r + (None,)) if r else (None, [], "", err)


def candidate_html(S, beat, n):
    """The SELECTED result of a beat as HTML: its own picture (the candidate's thumb URL, https only, loaded by the browser) with title, creator and licence. '' when there is no such result."""
    import html
    if not S.dir:
        return ""
    cands = S._candidates().get(str(beat)) or []
    if not 1 <= int(n or 0) <= len(cands):
        return ""
    c = cands[int(n) - 1]
    url = c.get("thumb") or c.get("url") or ""
    url = url if url.startswith("https://") and not any(ch in url for ch in "\"'<>\\ \r\n") else ""
    e = lambda x: html.escape(str(x or ""))
    cap = f"<b>{beat}.{int(n)}</b>  {e(c.get('title') or '(untitled)')} · {e(c.get('creator') or 'unknown')} · {e(c.get('licence'))}"
    return f'<div class="vs-sel" role="group" aria-label="Selected result">{cap}<br>' + (f'<img src="{e(url)}" alt="{e(c.get("title"))}" referrerpolicy="no-referrer" style="max-width:100%;max-height:300px;margin-top:6px">' if url else "<i>(no picture address for this result)</i>") + "</div>"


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


# ------------------------------------------------------------------ step 5: compile
PROBLEM_HEADERS = ["Level", "Beat", "Problem", "What to do"]
TIMELINE_HEADERS = ["Start", "End", "Para", "Scene", "Image", "Motion"]


def compile_run(S, allow_gaps=False):
    """-> (Msg, problem rows, credits text). Blocks nothing in the Session when it fails: scene_plan stays as it was."""
    res, err = _guard(S, lambda: S.compile_visuals(allow_gaps=bool(allow_gaps)))
    if err:
        return err, [], ""
    return U.compile_summary(res), U.problem_rows(res["problems"]), "\n".join(res["credits"])


def timeline_view(S):
    """-> (rows, warnings text, Msg or None)"""
    r, err = _guard(S, S.timeline)
    if err:
        return [], "", err
    segs, warns = r
    return [[f"{g.start:.1f}", f"{g.end:.1f}", g.paragraph, g.scene or "-", (g.asset or {}).get("title") or (f"media {g.media['id']}" if g.media else None) or "(none)", g.motion] for g in segs], "\n".join(warns), None


def restore_scene(S):
    _, err = _guard(S, S.restore_scene_plan)
    return err or U.Msg("ok", "The scene plan from before the last compile is back.")


# ------------------------------------------------------------------ checklist (Script tab) and Visuals info card
def checklist(S):
    """The 9 ticks of the video-1 checklist, derived from state only (no mtime logic, nothing stored).
    -> [(n, name, 'done' | 'not yet', detail, tab)]. Draft/Final say 'done' only for a render finished in this session (the render state is not kept across restarts)."""
    if not S.dir:
        return [(i, n, "not yet", "open or create a video first", t) for i, (n, t) in enumerate(CHECK_STEPS, 1)]
    snap = S.engine.snapshot()["paragraphs"]
    states = S.beat_states()
    plan = S.sections.get("visual_plan")
    picture_ids = {r.beat for r in plan.beats if r.show == "picture"} if plan else set()
    rs = S.render_state
    try:
        pk_ok = "package" in S.sections and not S.package_text()["problems"]
    except Exception:
        pk_ok = False
    voice_ok = bool(snap) and all(p["audio"] == "done" for p in snap)
    rows = [
        (bool(snap), f"{len(snap)} paragraph{'s' if len(snap) != 1 else ''}"),
        (voice_ok, f"{sum(p['audio'] == 'done' for p in snap)} of {len(snap)} paragraphs have audio"),
        (plan is not None and not any(v.state == st.STALE and "script text" in v.detail or v.state == st.BLOCKED and "no record" in v.detail for v in states.values()), "visual_plan, no missing or stale records" if plan else "no visual_plan yet"),
        (plan is not None and not any(v.state in (st.NEEDS_SEARCH, st.STALE) for b, v in states.items() if b in picture_ids), "every picture beat has current results" if plan else "needs a plan"),
        (plan is not None and bool(states) and all(v.state == st.OK for v in states.values()), f"{sum(v.state == st.OK for v in states.values())} of {len(states)} beats are ready" if plan else "needs a plan"),
        ("scene_plan" in S.sections and not any(p.level == "block" for p in S.plan_problems(allow_gaps=True)) and not any(sc.asset is None and sc.generated is None and sc.media is None for sc in S.sections["scene_plan"].scenes),
         ("draft with gaps: some beats have no image" if any(sc.asset is None and sc.generated is None and sc.media is None for sc in S.sections["scene_plan"].scenes) else "scene plan compiled and matches the plan") if "scene_plan" in S.sections else "not compiled yet"),
        (rs.get("kind") == "draft" and rs.get("state") == "done", "draft render finished (this session)" if rs.get("kind") == "draft" and rs.get("state") == "done" else "no draft render yet"),
        (rs.get("kind") == "final" and rs.get("state") == "done", "final render finished (this session)" if rs.get("kind") == "final" and rs.get("state") == "done" else "no final render yet"),
        (pk_ok, "package complete" if pk_ok else "package missing or has problems"),
    ]
    return [(i, CHECK_STEPS[i - 1][0], "done" if ok else "not yet", detail, CHECK_STEPS[i - 1][1]) for i, (ok, detail) in enumerate(rows, 1)]


CHECK_STEPS = [("Script", "Script"), ("Voice", "Script"), ("Plan", "Visuals, step 2"), ("Search", "Visuals, step 3"), ("Picks", "Visuals, step 4"),
               ("Compile", "Visuals, step 5"), ("Draft render", "Preview"), ("Final render", "Preview"), ("Package", "Package")]


def checklist_markdown(S):
    rows = checklist(S)
    lines = ["| | Step | State | Detail | Where |", "|---|---|---|---|---|"]
    lines += [f"| {'✔' if st_ == 'done' else '○'} | {i}. {name} | {st_} | {detail} | {tab} |" for i, name, st_, detail, tab in rows]
    nxt = next((r for r in rows if r[2] != "done"), None)
    return "\n".join(lines) + (f"\n\n**Next:** {nxt[0]}. {nxt[1]} ({nxt[4]}): {nxt[3]}" if nxt else "\n\n**Everything is done.**")


def visuals_info(S):
    """Markdown for the Visuals Info card: what Session.info() has plus visual stats. No GPU, timing or model rows (decision 8)."""
    if not S.dir:
        return "Open or create a video first."
    i = S.info()
    plan = S.sections.get("visual_plan")
    states = S.beat_states()
    n = st.summary(states)
    shows = {k: sum(1 for r in plan.beats if r.show == k) for k in ("picture", "diagram", "card")} if plan else {}
    sp = S.sections.get("scene_plan")
    j = S.search_state()
    rows = [("Video", i["video"]), ("Voice", i["voice"]), ("Paragraphs", f"{i['paragraphs']} ({i['audio_done']} with audio)"), ("Beats", len(states)),
            ("Records", ", ".join(f"{v} {k}" for k, v in shows.items()) if plan else "no visual_plan yet"),
            ("Beat states", ", ".join(f"{v} {k}" for k, v in n.items() if v) or "none"),
            ("Search", U.progress_text(j) or "not run yet"), ("Scenes", len(sp.scenes) if sp else "no scene plan yet"),
            ("Wikimedia contact", "set" if S.contact_set() else "missing: add wikimedia_contact in settings.json"),
            ("Drive copy", f"{i['drive_sync']} ({i['drive_pending']} files waiting)" if i.get("drive_sync") else "off")]
    return "\n".join(["| Item | Value |", "|---|---|"] + [f"| **{k}** | {v} |" for k, v in rows])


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
    pics = [r.beat for r in plan.beats if r.show == "picture" and r.beat in states]
    blocked = sum(1 for b in pics if states[b].state == st.BLOCKED)
    if blocked:                                                              # a pick compile would refuse is never 'picked'
        return "✖", f"{blocked} blocked"
    need = sum(1 for b in pics if states[b].state == st.NEEDS_PICK)
    done = sum(1 for b in pics if states[b].state == st.OK)
    return ("▲", f"{need} need a pick") if need else (("✔", "all picked") if pics and done == len(pics) else ("○", f"{done} of {len(pics)} picked"))


def _chip_compile(S, states, plan):
    sp = S.sections.get("scene_plan")
    if plan is None:
        return "○", "needs a plan"
    if sp is None:
        return "○", "not yet"
    if any(p.level == "block" for p in S.plan_problems(allow_gaps=True)):          # a draft's gaps are not 'out of date'; stale, missing or wrong picks are
        return "▲", "out of date"
    gaps = sum(1 for sc in sp.scenes if sc.asset is None and sc.generated is None and sc.media is None)
    return ("▲", f"draft, {gaps} gap{'s' if gaps != 1 else ''}") if gaps else ("✔", f"{len(sp.scenes)} scenes")


CHIPS = {"beats": _chip_beats, "plan": _chip_plan, "search": _chip_search, "picks": _chip_picks, "compile": _chip_compile}


def chips(S):
    """[(step, glyph, word)] for the steps built so far, derived from state only (word + glyph, never colour alone)."""
    if not S.dir:
        return [(s, "○", "open a video") for s in CHIPS]
    states, plan = S.beat_states(), S.sections.get("visual_plan")
    return [(s, *fn(S, states, plan)) for s, fn in CHIPS.items()]


def rail_choices(S):
    """[(label, value)] for the step selector."""
    return [(f"{STEPS.index(s) + 1}  {STEP_TITLES[s]}   {g} {w}", s) for s, g, w in chips(S)]
