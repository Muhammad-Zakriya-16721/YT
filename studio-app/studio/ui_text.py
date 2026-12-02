"""Text for the Visuals tab, no Gradio: error catalogue (message + next action), per-beat mapping of paste errors, source-status messages, banner HTML,
and the copy-with-fallback pieces. Everything the UI shows as an error comes through here (decision 7 of BUILD_UI1.md)."""
import html
import json
import re
from typing import NamedTuple, Optional

from . import spec

SOURCE_NAMES = {"cleveland": "Cleveland", "aic": "Art Institute of Chicago", "wellcome": "Wellcome", "wikimedia": "Wikimedia", "own": "Own files"}


class Msg(NamedTuple):
    level: str                 # "error" | "warn" | "info" | "ok"
    text: str
    action: str = ""           # what to do next, one line
    details: str = ""          # raw text for a Details disclosure / Copy details


# ------------------------------------------------------------------ catalogue (spec section 5)
def no_video():            return Msg("error", "Open or create a video first.")
def paste_empty():         return Msg("error", "Paste the AI's JSON first.")
def no_plan():             return Msg("error", "No visual_plan yet: paste one in step 2.", "Go to step 2.")
def nothing_to_search():   return Msg("info", "All picture beats already have picks, or the plan has none.", "Re-search a beat, or change the plan.")
def no_contact():          return Msg("warn", "No contact email in settings: Wikimedia may refuse requests.", "Add wikimedia_contact in settings.json (Drive VoxCPM_Studio/settings.json).")
def nothing_applied():     return "Nothing was applied; your plan is unchanged."


def busy(what):
    """what = the Session's own text after 'busy: ' (or a render / voice message). Always a message, never a crash."""
    return Msg("warn", what if what.lower().startswith(("busy", "a render", "voice")) else f"busy: {what}", "Wait for it to finish, or cancel it.")


def from_exception(exc, code=None):
    """Any exception -> Msg. ValueError/SpecError texts are already written for a person; anything else gets a code and keeps the raw text in details."""
    if isinstance(exc, spec.SpecError):
        return Msg("error", "; ".join(f"{p}: {m}" for p, m in exc.errors)[:600], "Fix it and paste again.", nothing_applied())
    text = str(exc)
    if isinstance(exc, ValueError):
        if text.startswith("busy:") or text.startswith("a render is") or text.startswith("voice generation"):
            return busy(text)
        if "no video is open" in text:
            return no_video()
        if text.startswith("no visual_plan yet"):
            return no_plan()
        return Msg("error", text)
    if isinstance(exc, OSError):
        return Msg("error", f"Could not save: {exc}. Your change is not saved.", "Try again.", f"{type(exc).__name__}: {exc}")
    return Msg("error", f"Something went wrong (code {code or 'V-1'}). Your files were not changed.", "Use Copy details and send it.", f"{type(exc).__name__}: {exc}")


# ------------------------------------------------------------------ per-beat mapping of paste errors (decision 6)
_PATH = re.compile(r"^(?:\[(?P<item>\d+)\])?(?P<sec>[a-z_]+)\.(?P<rest>.*)$")
_IDX = re.compile(r"^beats\.(\d+)(?:\.(.*))?$")


def _records(text, section):
    """The record list of the pasted JSON (bare, envelope, or list of envelopes): {(item or None): [record, ...]}."""
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return {}
    items = obj if isinstance(obj, list) else [obj]
    out = {}
    for k, it in enumerate(items):
        data = it.get("data") if isinstance(it, dict) and "data" in it and "section" in it else it
        if isinstance(data, dict) and isinstance(data.get("beats"), list):
            out[str(k) if isinstance(obj, list) else None] = data["beats"]
    return out


class Row(NamedTuple):
    beat: Optional[int]        # beat number of the record, None when it cannot be told
    position: Optional[int]    # 1-based position in the pasted list
    field: str
    problem: str


def beat_errors(errors, text, section="visual_plan"):
    """SpecError.errors [(path, message)] -> [Row]. validation gives list POSITIONS ('beats.1.queries'); the pasted JSON is re-parsed to turn them into beat numbers."""
    recs = _records(text, section)
    rows = []
    for path, msg in errors:
        m = _PATH.match(path)
        beat = pos = None
        field = path
        if m:
            field = m.group("rest")
            mi = _IDX.match(m.group("rest"))
            if mi:
                pos = int(mi.group(1)) + 1
                field = mi.group(2) or "(whole record)"
                lst = recs.get(m.group("item"))
                if lst is not None and pos - 1 < len(lst) and isinstance(lst[pos - 1], dict) and isinstance(lst[pos - 1].get("beat"), int):
                    beat = lst[pos - 1]["beat"]
        rows.append(Row(beat, pos, field, msg.removeprefix("Value error, ")))
    return rows


def row_label(r):
    return f"Beat {r.beat}" if r.beat is not None else (f"Record {r.position}" if r.position is not None else "Whole paste")


def error_table(rows):
    return [[row_label(r), r.field, r.problem] for r in rows]


def error_list_for_ai(rows, section="visual_plan"):
    """Text to hand the AI: what is wrong, and to send the complete corrected JSON."""
    lines = [f"{section} errors, fix and send the complete corrected JSON:"]
    lines += [f"- {row_label(r).lower()} {r.field}: {r.problem}" for r in rows]
    return "\n".join(lines)


def paste_error(exc, text, section="visual_plan"):
    """The whole Plan-box failure: Msg + rows. Too big and not-JSON have their own wording (spec section 5)."""
    if not (text or "").strip() and len(text or "") <= spec.MAX_PASTE:
        return paste_empty(), []
    if not isinstance(exc, spec.SpecError):
        return from_exception(exc), []
    rows = beat_errors(exc.errors, text, section)
    first = exc.errors[0][1] if exc.errors else ""
    if first.startswith("paste is "):
        return Msg("error", first[0].upper() + first[1:] + ".", "You probably pasted the packet or a page; paste only the JSON.", nothing_applied()), rows
    if first.startswith("not valid JSON"):
        return Msg("error", "Not valid JSON" + first[len("not valid JSON"):] + ".", "Ask the AI: reply with JSON only.", nothing_applied()), rows
    if "this box takes" in first:
        return Msg("error", first[0].upper() + first[1:] + ".", "Use the global paste for other sections.", nothing_applied()), rows
    n = len({(r.beat, r.position) for r in rows})
    return Msg("error", f"{len(rows)} problem{'s' if len(rows) != 1 else ''} in {n} record{'s' if n != 1 else ''}.",
               f"Fix these records and paste again, or ask the AI to fix: Copy error list for the AI.", nothing_applied()), rows


# ------------------------------------------------------------------ compile problems -> next action
_ACTIONS = (
    ("no record", "Copy plan packet and ask the AI to add this beat."),
    ("stale", "Copy plan packet and ask the AI to redo this beat."),
    ("has a record for beat", "Delete that record or re-plan."),
    ("no pick yet", "Drop a picture, GIF or clip on this beat (Visuals), or compile as a draft."),
    ("out of range", "Choose a number that exists in the beat's results."),
    ("belongs to beat", "Fix the pick: it must come from this beat's results."),
    ("not allowed by channel_look", "Change the pick, or change channel_look."),
    ("word list", "The script changed after the voice was made: generate the voice again."),
    ("no unique starting phrase", "Informational: timing of this scene is approximate."),
    ("could not be placed", "Informational: that extra picture was left out."),
    ("soft", "Informational: choose a larger picture if you can."),
    ("same image", "Informational: use different pictures if the repeat is not intended."),
)


def next_action(problem):
    """Compile/pick Problem (level, text, beat) -> one line of what to do. '' when nothing fits."""
    t = problem.text.lower()
    return next((a for key, a in _ACTIONS if key in t), "")


def problem_rows(problems):
    """-> [[glyph + word, beat, text, next action]] for the problems table (the word and glyph carry the level; a dataframe cell cannot be coloured)."""
    return [[("✖ BLOCK" if p.level == "block" else "▲ warn"), p.beat if p.beat is not None else "", p.text, next_action(p)] for p in problems]


def compile_summary(result):
    """Headline for a compile result dict (Session.compile_visuals)."""
    pr = result["problems"]
    blocks, warns = sum(p.level == "block" for p in pr), sum(p.level == "warn" for p in pr)
    if not result["written"]:
        return Msg("error", f"Not compiled: {blocks} problem{'s' if blocks != 1 else ''}. scene_plan is unchanged.", "See the table for what to do.")
    head = f"Compiled {result['scenes']} scenes" + (f" with {warns} warning{'s' if warns != 1 else ''}." if warns else ".")
    if result.get("draft"):
        return Msg("warn", "DRAFT: " + head + f" {len(result['gaps'])} beat(s) have no image yet: a Final render will be refused.", "Add a visual to every beat marked 'needs media', then compile again without 'allow gaps'.")
    return Msg("ok", head)


# ------------------------------------------------------------------ search status messages
def source_messages(status):
    """search_state()['status'] {source: {state, text, retry_after}} -> [Msg] for sources that are not ok. Other sources' results are always kept."""
    out = []
    for s, v in sorted(status.items()):
        name = SOURCE_NAMES.get(s, s)
        st = v.get("state") if isinstance(v, dict) else "ok"
        if st == "ok":
            continue
        text = v.get("text", "") if isinstance(v, dict) else str(v)
        if st == "rate_limited":
            ra = v.get("retry_after")
            wait = f"Wait {int(ra)} seconds" if ra else "Wait 5 minutes"
            out.append(Msg("warn", f"{name} is rate-limiting us (429). Its results are missing for the beats searched after that.", f"{wait} and press Search again (it only searches beats without results)."))
        elif "stopped after" in text:
            out.append(Msg("warn", f"{name} stopped after 3 failures in a row.", "Wait and press Search again; other sources' results are kept."))
        else:
            out.append(Msg("warn", f"{name} did not answer: {text.split(': ', 1)[-1][:120]}.", "Try again later, or untick it in channel_look."))
    return out


_HOSTS = (("wikimedia.org", "wikimedia"), ("wikipedia.org", "wikimedia"), ("artic.edu", "aic"), ("clevelandart.org", "cleveland"), ("wellcomecollection.org", "wellcome"))


def host_name(host):
    """'commons.wikimedia.org' -> 'Wikimedia' (unknown hosts are shown as they are)."""
    h = (host or "").lower()
    return next((SOURCE_NAMES[src] for suf, src in _HOSTS if h == suf or h.endswith("." + suf)), host or "a source")


def _plural(n, one, many):
    return f"{n} {one if n == 1 else many}"


def progress_text(state):
    """What the search is doing RIGHT NOW, from search_state(): the beat, thumbnails, a rate-limit wait with its countdown, how many beats are skipped and why, a cancel in progress."""
    s, total, done = state.get("state"), state.get("total") or 0, state.get("done") or 0
    if s == "running":
        if state.get("cancelling"):
            return f"Cancelling: finishing the current request ({done} of {total} beats done; finished beats are kept). A request already sent can take up to 30 s."
        a, skipped, picks = state.get("activity"), state.get("skipped") or 0, state.get("with_picks") or 0
        if a and a.get("kind") == "rate_limited":
            head = f"Waiting for {host_name(a.get('host'))} (rate limited), retry in {int(-(-a.get('left', 0) // 1))} s. {done} of {total} done."
        elif a and a.get("kind") == "thumbnails":
            head = (f"Downloading thumbnails: beat {a['beat']} ({a['index']} of {a['total']})." if a.get("index") else f"Beat {a['beat']}: downloading thumbnails. {done} of {total} done.")
        elif a and a.get("kind") == "searching":
            head = f"Searching beat {a['beat']} ({a['index']} of {a['total']}). {done} done."
        else:
            head = f"Searching: {min(done + 1, total)} of {total} ({done} done)."
        if skipped:
            head += f" {_plural(skipped, 'other beat already has results and is', 'other beats already have results and are')} skipped."
        if picks:
            head += f" {_plural(picks, 'beat with a pick is', 'beats with picks are')} not searched (clear a pick to search it again)."
        return head
    return {"done": f"Search finished: {done} of {total} beats.", "cancelled": f"Search cancelled after {done} of {total} beats; finished beats were kept.",
            "failed": f"Search failed after {done} of {total} beats: {state.get('error')}", "interrupted": f"Search was interrupted after {done} of {total} beats: search again (finished beats were kept)."}.get(s, "")


# ------------------------------------------------------------------ banner and copy
GLYPH = {"error": "✖", "warn": "▲", "info": "ℹ", "ok": "✔"}


def banner_html(msg):
    """One Msg as an accessible banner (role alert for errors, status otherwise). Everything is escaped. Details in a <details> element."""
    role = "alert" if msg.level == "error" else "status"
    h = f'<div class="vs-banner vs-{msg.level}" role="{role}"><span class="vs-glyph" aria-hidden="true">{GLYPH.get(msg.level, "")}</span> <b>{html.escape(msg.text)}</b>'
    if msg.action:
        h += f'<div class="vs-action">{html.escape(msg.action)}</div>'
    if msg.details:
        h += f"<details><summary>Details</summary><pre>{html.escape(msg.details)}</pre></details>"
    return h + "</div>"


def copied_label(text):
    """Button label after a copy: 'Copied (12,431 characters)'."""
    return f"Copied ({len(text):,} characters)"


COPY_FAILED = "Could not copy automatically: the text is selected, press Ctrl+C."

# Gradio js= handler: (text, elem_id) -> copies via the clipboard API; when that is blocked (Colab iframe) it selects the text in the readonly box with that elem_id
# and returns the failure line. Returns the status line. Browser behaviour is checked by the Playwright pass (A8), not by the unit tests.
COPY_JS = """async (text, elem_id) => {
  try { await navigator.clipboard.writeText(text); return "%s".replace("%%s", text.length.toLocaleString()); }
  catch (e) {
    const el = document.querySelector('#' + elem_id + ' textarea, #' + elem_id + ' input');
    if (el) { el.focus(); el.select(); }
    return %s;
  }
}""" % ("Copied (%s characters)", json.dumps(COPY_FAILED))


# ------------------------------------------------------------------ what an Apply changed
def plan_diff(old, new):
    """visual_plan models (old may be None) -> one line: which beats changed, were added or removed. A safeguard before Undo."""
    n = {r.beat: r for r in new.beats}
    if old is None:
        return f"{len(n)} records applied (there was no plan before)."
    o = {r.beat: r for r in old.beats}
    changed = sorted(b for b in n if b in o and n[b] != o[b])
    added, removed = sorted(set(n) - set(o)), sorted(set(o) - set(n))
    if not (changed or added or removed):
        return f"{len(n)} records applied: identical to the plan before."

    def lst(x):
        return ", ".join(map(str, x[:12])) + (f" and {len(x) - 12} more" if len(x) > 12 else "")
    parts = [f"{len(n)} records applied"]
    for label, x in (("changed", changed), ("added", added), ("removed", removed)):
        if x:
            parts.append(f"beats {lst(x)} {label}")
    return ": ".join([parts[0], "; ".join(parts[1:])]) + "."
