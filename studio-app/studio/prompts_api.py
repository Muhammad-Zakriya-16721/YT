"""Prompt builder backend (v3-09, no Gradio): one act() for the page static/prompts_page.js ("Scenes - Prompt builder").
Reuses looks.build / resolve (what is copied), scenes_api (own-prompt override storage, bulk copy, prefs) and media_ctl.cards (beat states). Nothing here is a second prompt builder.
R13: the hidden preamble only ever leaves this module inside a clipboard text (brief, export); the preview and the table carry its LINE COUNT, never its words.
Paste-in (a chat AI's answer): tolerant parse (code fences / chatter around the JSON), strict check per entry, a dry run (`check`) stores nothing, `apply` re-parses the text itself and writes ONE batch through scenes_api.set_overrides."""
import json
import re

from . import looks as L, media_ctl as MC, scenes_api as SA, ui_text as U

Bad = SA.Bad
TOOLS = SA.TOOLS2                       # image | video (search stays on hold)
P_MIN, P_MAX = SA.OVR_MIN, SA.OVR_MAX
KIND_WORD = {"look": "look", "beat": "beat text", "aspect": "aspect ratio"}
OUTPUT = {"image": "one still per beat", "video": "one short clip per beat"}
MAX_PASTE = 600_000                     # characters: 200 beats x 2 tools x 4000 plus JSON
BATCH_SIZES = (5, 10, 15, 0)            # 0 = all in one part
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _short(t, n=90):
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def _copies(S):
    try:
        return L.read_video(S.dir)["data"].get("copies", {}) or {}
    except Exception:
        return {}


def _look(S):
    ch = L.snapshot(S)
    return ch if ch and ch.get("look") else None


# ------------------------------------------------------------------ state
def _templates(S, look):
    look = look or L.blank_look()
    res = L.resolve(look, S.shared)
    rows = []
    for t in TOOLS:
        b = L.build(look, t, "x", S.get("render").aspect, S.shared)
        kinds = []
        for s in b["segments"]:
            if s["kind"] != "hidden" and s["kind"] not in kinds:
                kinds.append(s["kind"])
        rows.append({"tool": t, "label": L.TOOL_LABEL[t], "shape": " + ".join(KIND_WORD[k] for k in kinds), "hidden_lines": b["hidden_lines"], "from": res[t]["from"], "output": OUTPUT[t]})
    return rows


def state(S, root):
    SA._need(S)
    cs, err = MC.cards(S)
    if err:
        return {"ok": True, "open": True, "error": err.text, "beats": [], "sig": SA._sig(S)}
    ch = _look(S)
    pf = SA._prefs(S)
    ovr = pf.get("overrides") or {}
    copies = _copies(S)
    stale = {t: SA._stale(S, t) for t in TOOLS}
    beats = []
    for c in cs:
        n = c["beat"]
        beats.append({"beat": n, "text": _short(c["text"]), "state": c["state"], "need": c["state"] == MC.NEEDS,
                      "own": [t for t in TOOLS if f"{n}:{t}" in ovr], "copied": [t for t in TOOLS if f"scene:{n}:{t}" in copies], "stale": [t for t in TOOLS if n in stale[t]]})
    look = None
    if ch:
        lk = ch["look"]
        look = {"name": ch.get("name") or lk.get("name") or "", "description": lk.get("description") or "", "palette": list(lk.get("palette") or [])[:8], "avoid": list(lk.get("avoid") or []),
                "medium": L.MEDIUMS.get(lk.get("medium"), lk.get("medium") or "")}
    tool = pf.get("tool") if pf.get("tool") in TOOLS else "image"
    last = pf.get("pb_last") if isinstance(pf.get("pb_last"), dict) else None
    return {"ok": True, "open": True, "title": S.project["title"], "sig": SA._sig(S), "look": look, "templates": _templates(S, ch["look"] if ch else None), "beats": beats, "tool": tool,
            "aspect": S.get("render").aspect, "need": sum(1 for b in beats if b["need"]),
            "prefs": {"beat": int(pf.get("beat") or 0), "variant": pf.get("pb_variant") if pf.get("pb_variant") in ("image", "video", "both") else "image",
                      "scope": pf.get("pb_scope") if pf.get("pb_scope") in ("missing", "all", "list") else "missing", "size": pf.get("pb_size") if pf.get("pb_size") in BATCH_SIZES else 10, "list": str(pf.get("pb_list") or "")[:80]},
            "last": last, "limits": {"min": P_MIN, "max": P_MAX}}


# ------------------------------------------------------------------ preview (visible parts only)
def op_preview(S, a):
    beat, tool = int(a.get("beat") or 0), SA._tool(a)
    cs, c = SA._row(S, beat)
    ov, ost = SA._ov(S, c, tool)
    out = {"ok": True, "beat": beat, "tool": tool, "chosen": bool(_look(S)), "text": c["text"]}
    if ov:
        return dict(out, override=ov, override_stale=ost, segments=[], hidden_lines=0, chars=len(ov))
    ch = _look(S)
    if not ch:
        return dict(out, override="", segments=[], hidden_lines=0, chars=0)
    b = L.build(ch["look"], tool, c["text"], S.get("render").aspect, S.shared, beat)
    return dict(out, override="", segments=[x for x in b["segments"] if x["kind"] != "hidden"], hidden_lines=b["hidden_lines"], chars=len(b["clipboard"]), look=ch.get("name") or "")


# ------------------------------------------------------------------ beat sets, batches
def parse_list(text, total):
    """'3, 5-8, 12' -> [3,5,6,7,8,12] (only beats that exist). Raises Bad on nonsense."""
    out = []
    for part in re.split(r"[,\s;]+", str(text or "").strip()):
        if not part:
            continue
        m = re.fullmatch(r"(\d{1,4})(?:\s*[-–]\s*(\d{1,4}))?", part)
        if not m:
            raise Bad(f"'{part}' is not a beat number. Write numbers and ranges like 3, 5-8.")
        lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
        if hi < lo:
            raise Bad(f"'{part}' goes backwards.")
        out += [n for n in range(lo, hi + 1) if 1 <= n <= total and n not in out]
    if not out:
        raise Bad("No beat of this video matches that list.")
    return out


def _pick(S, a, cs):
    scope, tools = a.get("scope"), _tools(a)
    if scope == "all":
        return [c["beat"] for c in cs]
    if scope == "list":
        return parse_list(a.get("list"), len(cs))
    own = {(int(k.split(":")[0]), k.split(":")[1]) for k in (SA._prefs(S).get("overrides") or {}) if re.fullmatch(r"\d+:(image|video)", k)}
    return [c["beat"] for c in cs if c["state"] == MC.NEEDS and not all((c["beat"], t) in own for t in tools)]


def _tools(a):
    v = a.get("variant")
    return list(TOOLS) if v == "both" else [v if v in TOOLS else "image"]


def _parts(beats, size):
    size = size if size in BATCH_SIZES and size else len(beats)
    return [beats[i:i + size] for i in range(0, len(beats), size)] or [[]]


def plan(S, a):
    """The parts of a brief: {parts: [[beats]], tools}. The page shows 'Part 1 of 3' chips from this and remembers it (pb_last) so the paste check knows what was asked."""
    cs, err = MC.cards(S)
    if err:
        raise Bad(err.text)
    beats = _pick(S, a, cs)
    if not beats:
        raise Bad("There are no beats to write prompts for. Every beat has media or its own prompt; choose 'All beats' or a list.")
    size = int(a.get("size") if a.get("size") is not None else 10)
    return cs, _tools(a), _parts(beats, size)


def _remember(S, a, tools, parts):
    SA._set_prefs(S, pb_variant=a.get("variant") if a.get("variant") in ("image", "video", "both") else "image", pb_scope=a.get("scope") if a.get("scope") in ("missing", "all", "list") else "missing",
                  pb_size=int(a.get("size")) if a.get("size") in BATCH_SIZES else 10, pb_list=str(a.get("list") or "")[:80], pb_last={"tools": tools, "parts": parts})


def op_plan(S, a):
    cs, tools, parts = plan(S, a)
    _remember(S, a, tools, parts)
    return {"ok": True, "tools": tools, "parts": parts}


EXAMPLE = '{"prompts": [{"beat": %d, "tool": "%s", "prompt": "…the prompt text…"}, {"beat": %d, "tool": "%s", "skip": true, "reason": "…why no prompt is needed…"}]}'


def brief_text(S, cs, tools, beats, k, n_parts, ch):
    """ONE clipboard text for a chat AI: task, the look, the (hidden) rules per tool, the numbered beats, the exact JSON it must return. The hidden rules are in this text only."""
    look = ch["look"]
    words = " and ".join(("an image AI" if t == "image" else "a video AI") for t in tools)
    lines = [f"You write prompts for {words}. Write one prompt for each numbered beat below, for each tool listed.", ""]
    if n_parts > 1:
        lines += [f"This is Part {k} of {n_parts}. Answer only for the beats in this part ({beats[0]} to {beats[-1]}).", ""]
    lines += ["LOOK (every prompt must follow it):", f"Name: {ch.get('name') or look.get('name') or ''}", L.look_block(look), f"Aspect ratio: {S.get('render').aspect}.", ""]
    for t in tools:
        b = L.build(look, t, "BEAT TEXT", S.get("render").aspect, S.shared)
        rules = "\n".join(x for x in b["hidden"].splitlines() if x.strip())
        lines += [f"RULES FOR {L.TOOL_LABEL[t].upper()} PROMPTS:", rules, ""]
    by = {c["beat"]: c for c in cs}
    lines += ["BEATS:"] + [f"{i}. Beat {n}: {re.sub(chr(10) + '+', ' ', by[n]['text']).strip()}" for i, n in enumerate(beats, 1)] + [""]
    lines += [f"Each prompt is plain text, {P_MIN} to {P_MAX} characters, and states the look in its own words. Do not name real living people.", "",
              "REPLY WITH JSON ONLY. No introduction, no code fences, no comments. Exactly this shape:", EXAMPLE % (beats[0], tools[0], beats[-1] if len(beats) > 1 else beats[0], tools[-1]),
              '"beat" is the beat number above, "tool" is "image" or "video". Give one entry for every beat and tool in this part. If a beat truly needs no prompt, write {"beat": N, "tool": "image", "skip": true, "reason": "..."} instead.']
    n_entries = len(beats) * len(tools)
    lines.append(f"This part needs {n_entries} entr{'y' if n_entries == 1 else 'ies'}.")
    return "\n".join(lines)


def op_brief(S, a):
    ch = _look(S)
    if not ch:
        raise Bad("Choose a look in the Look step first: the brief is built from it.")
    cs, tools, parts = plan(S, a)
    k = int(a.get("part") or 1)
    if not 1 <= k <= len(parts):
        raise Bad(f"There is no part {k}.")
    _remember(S, a, tools, parts)
    beats = parts[k - 1]
    for t in tools:
        for n in beats:
            L.note_copied(S, t, f"brief:{n}:{t}")
    return {"ok": True, "text": brief_text(S, cs, tools, beats, k, len(parts), ch), "part": k, "parts": len(parts), "beats": beats, "tools": tools, "n": len(beats) * len(tools)}


# ------------------------------------------------------------------ paste in: tolerant extraction, strict entries
def extract_json(text):
    """The first complete JSON object or array in `text` (code fences and chatter around it are ignored). -> (value, None) or (None, why)."""
    t = str(text or "")
    if not t.strip():
        return None, "Paste the answer of the chat AI first."
    dec = json.JSONDecoder()
    first_err = None
    for m in re.finditer(r"[\[{]", t):
        try:
            v, _ = dec.raw_decode(t, m.start())
        except ValueError as e:
            if first_err is None:
                line = t.count("\n", 0, m.start()) + 1
                first_err = f"The JSON starting at line {line} is not valid ({e.msg}, line {line + t[m.start():m.start() + getattr(e, 'pos', 0)].count(chr(10))}). Ask the AI to reply again with JSON only."
            continue
        if isinstance(v, list) or (isinstance(v, dict) and ("prompts" in v or "beat" in v)):
            return v, None
    return None, first_err or "No JSON found. Ask the AI to reply with JSON only, in the shape of the brief."


def _entry(e, i, total):
    """-> row dict (without existing-prompt status). errors are plain sentences that name the entry and the beat."""
    row = {"i": i, "beat": None, "tool": None, "status": "new", "errors": [], "warns": [], "chars": 0, "prompt": "", "reason": ""}
    lab = f"Entry {i}"
    if not isinstance(e, dict):
        row["errors"].append(f"{lab} is not an object like {{\"beat\": 3, \"tool\": \"image\", \"prompt\": \"…\"}}.")
        row["status"] = "error"
        return row
    b = e.get("beat")
    if isinstance(b, str) and b.strip().isdigit():
        b = int(b.strip())
    if isinstance(b, bool) or not isinstance(b, int):
        row["errors"].append(f"{lab}: \"beat\" must be a number.")
    elif not 1 <= b <= total:
        row["errors"].append(f"{lab}: the script has no beat {b} (beats are 1 to {total}).")
        row["beat"] = b
    else:
        row["beat"] = b
        lab = f"Beat {b}"
    t = str(e.get("tool") or "").strip().lower()
    if t not in TOOLS:
        row["errors"].append(f"{lab}: \"tool\" must be \"image\" or \"video\"" + (f" (got \"{_short(e.get('tool'), 20)}\")." if e.get("tool") else " (missing)."))
    else:
        row["tool"] = t
    if e.get("skip") is True:
        row["status"] = "skip"
        row["reason"] = _short(e.get("reason"), 140)
        return row if not row["errors"] else dict(row, status="error")
    p = e.get("prompt")
    if not isinstance(p, str):
        row["errors"].append(f"{lab}: \"prompt\" is missing or is not text.")
    else:
        p = p.replace("\r\n", "\n").strip()
        row["prompt"], row["chars"] = p, len(p)
        if len(p) < P_MIN:
            row["errors"].append(f"{lab}: the prompt is too short ({len(p)} characters; at least {P_MIN}).")
        elif len(p) > P_MAX:
            row["errors"].append(f"{lab}: the prompt is {len(p)} characters; the limit is {P_MAX}.")
        if _CTRL.search(p):
            row["errors"].append(f"{lab}: the prompt contains control characters. Plain text only.")
    if row["errors"]:
        row["status"] = "error"
    return row


def check(S, a):
    """Dry run, stores nothing. -> {rows, counts, fatal?, look_warn?}. `expect` = beats this answer should cover (a brief part) for the tools in `tools`."""
    cs, err = MC.cards(S)
    if err:
        raise Bad(err.text)
    total = len(cs)
    if len(str(a.get("text") or "")) > MAX_PASTE:
        return {"ok": True, "fatal": f"The paste is too long ({len(str(a.get('text'))) // 1000} thousand characters; the limit is {MAX_PASTE // 1000} thousand). Paste one part at a time.", "rows": [], "counts": {}}
    val, why = extract_json(a.get("text"))
    if why:
        return {"ok": True, "fatal": why, "rows": [], "counts": {}}
    look_name = None
    if isinstance(val, dict):
        look_name = val.get("look") if isinstance(val.get("look"), str) else None
        entries = val.get("prompts") if "prompts" in val else [val]
        if not isinstance(entries, list):
            return {"ok": True, "fatal": "\"prompts\" must be a list of entries.", "rows": [], "counts": {}}
    else:
        entries = val
    if not entries:
        return {"ok": True, "fatal": "The answer has no entries.", "rows": [], "counts": {}}
    if len(entries) > 4 * max(total, 1):
        return {"ok": True, "fatal": f"The answer has {len(entries)} entries; this video has only {total} beats.", "rows": [], "counts": {}}
    ch = _look(S)
    avoid = [w.strip().lower() for w in (ch["look"].get("avoid") or [])] if ch else []
    pf = SA._prefs(S).get("overrides") or {}
    rows, seen, by_prompt = [], {}, {}
    for i, e in enumerate(entries, 1):
        r = _entry(e, i, total)
        if r["status"] != "error" and r["beat"] and r["tool"]:
            k = (r["beat"], r["tool"])
            if k in seen:
                r["errors"].append(f"Beat {r['beat']} ({r['tool']}) appears twice (entries {seen[k]} and {i}).")
                r["status"] = "error"
            else:
                seen[k] = i
        if r["status"] == "new":
            if f"{r['beat']}:{r['tool']}" in pf:
                r["status"] = "replace"
            low = r["prompt"].lower()
            hit = [w for w in avoid if w and re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", low)]
            if hit:
                r["warns"].append("Contains a word from the look's avoid list: " + ", ".join(hit[:4]) + ".")
            by_prompt.setdefault(re.sub(r"\s+", " ", low), []).append(r)
        rows.append(r)
    for grp in by_prompt.values():
        if len(grp) > 1:
            for r in grp:
                r["warns"].append("Same prompt as beat " + ", ".join(str(x["beat"]) for x in grp if x is not r) + ".")
    expect = [int(x) for x in (a.get("expect") or []) if str(x).isdigit()]
    tools = [t for t in (a.get("tools") or []) if t in TOOLS]
    if expect and tools:                                          # a requested beat that is absent entirely = an error naming the beat
        have = {(r["beat"], r["tool"]) for r in rows if r["status"] != "error"} | {(r["beat"], r["tool"]) for r in rows}
        for n in expect:
            for t in tools:
                if (n, t) not in have:
                    rows.append({"i": 0, "beat": n, "tool": t, "status": "error", "errors": [f"Beat {n} ({t}): no entry in the answer. Ask the AI for this beat, or mark it skipped."], "warns": [], "chars": 0, "prompt": "", "reason": ""})
        for r in rows:
            if r["i"] and r["beat"] and r["beat"] not in expect and r["status"] in ("new", "replace"):
                r["warns"].append("This beat was not in the part you copied; it is still valid.")
    cnt = {k: sum(1 for r in rows if r["status"] == k) for k in ("new", "replace", "skip", "error")}
    out = {"ok": True, "rows": rows, "counts": cnt}
    if look_name and ch and look_name.strip().lower() != (ch.get("name") or "").strip().lower():
        out["look_warn"] = f"The answer names the look \"{_short(look_name, 40)}\"; this video uses \"{ch.get('name') or ''}\"."
    return out


def op_check(S, a):
    return check(S, a)


def op_apply(S, a):
    """Applies what `check` showed, from the TEXT (never from client rows). Any error row blocks everything unless mode is 'valid'. A beat that already has an own prompt is replaced only when decisions[beat:tool] == 'replace'."""
    r = check(S, a)
    if r.get("fatal"):
        raise Bad(r["fatal"])
    c = r["counts"]
    if c["error"] and a.get("mode") != "valid":
        raise Bad(f"{c['error']} {'entry has' if c['error'] == 1 else 'entries have'} errors. Nothing was applied. Fix the answer, or choose 'Apply the valid ones'.")
    dec = a.get("decisions") if isinstance(a.get("decisions"), dict) else {}
    items, kept, skipped = [], 0, 0
    for row in r["rows"]:
        if row["status"] == "new":
            items.append((row["beat"], row["tool"], row["prompt"]))
        elif row["status"] == "replace":
            if dec.get(f"{row['beat']}:{row['tool']}") == "replace":
                items.append((row["beat"], row["tool"], row["prompt"]))
            else:
                kept += 1
        elif row["status"] == "skip":
            skipped += 1
    if not items:
        raise Bad("Nothing to apply: no valid new prompt" + (" (the beats that have a prompt are set to Keep)." if kept else "."))
    prev = SA.set_overrides(S, items)
    undo = [{"beat": p["beat"], "tool": p["tool"], "prev": p["prev"], "now": next(t for b, tl, t in items if b == p["beat"] and tl == p["tool"])} for p in prev]
    return {"ok": True, "applied": len(items), "kept": kept, "skipped": skipped, "errors": c["error"], "undo": undo, "beats": sorted({i[0] for i in items}), "sig": SA._sig(S)}


def op_undo(S, a):
    """ONE undo for a whole apply. A beat whose prompt was changed again since is left alone and counted."""
    cur = SA._prefs(S).get("overrides") or {}
    items, left = [], 0
    for u in a.get("undo") or []:
        try:
            beat, tool = int(u["beat"]), u["tool"]
        except (KeyError, TypeError, ValueError):
            continue
        if tool not in TOOLS:
            continue
        v = cur.get(f"{beat}:{tool}")
        if (v.get("text") if isinstance(v, dict) else v) != u.get("now"):
            left += 1
            continue
        pv = u.get("prev")
        items.append((beat, tool, (pv.get("text") if isinstance(pv, dict) else pv) if pv else None))
    if items:
        SA.set_overrides(S, items)
    return {"ok": True, "restored": len(items), "left": left, "sig": SA._sig(S)}


# ------------------------------------------------------------------ export, counts
def op_export(S, a):
    """Every beat's prompt in one Markdown text (own prompt, else the built one WITH its hidden preamble: this is a clipboard-equivalent archive file). Beats without a look and without own prompt are listed as 'no prompt yet'."""
    cs, err = MC.cards(S)
    if err:
        raise Bad(err.text)
    ch = _look(S)
    out = [f"# Prompts: {S.project['title']}", "", f"Look: {(ch or {}).get('name') or 'none chosen'} · aspect {S.get('render').aspect} · {len(cs)} beats", "> Prompts marked (built) start with the app's hidden instructions, exactly as when you press Copy prompt. Prompts marked (your own prompt) are your text only.", ""]
    n_own = n_built = n_none = 0
    for c in cs:
        out.append(f"## Beat {c['beat']}")
        out.append(f"> {re.sub(chr(10) + '+', ' ', c['text']).strip()}")
        for t in TOOLS:
            ov, _ = SA._ov(S, c, t)
            if ov:
                out += ["", f"### {L.TOOL_LABEL[t]} (your own prompt)", ov]
                n_own += 1
            elif ch:
                out += ["", f"### {L.TOOL_LABEL[t]} (built, with hidden instructions)", L.build(ch["look"], t, c["text"], S.get("render").aspect, S.shared, c["beat"])["clipboard"]]
                n_built += 1
            else:
                out += ["", f"### {L.TOOL_LABEL[t]}", "(no prompt yet: choose a look)"]
                n_none += 1
        out.append("")
    name = re.sub(r"[^A-Za-z0-9]+", "-", S.project["title"]).strip("-")[:40] or "video"
    return {"ok": True, "text": "\n".join(out), "name": f"{name}-prompts.md", "own": n_own, "built": n_built, "none": n_none}


def op_prefs(S, a):
    kw = {}
    if a.get("beat") is not None:
        kw["beat"] = int(a["beat"])            # the SAME "last beat" the Scenes page uses: Back to Scenes lands on it
    if a.get("tool") in TOOLS:
        kw["tool"] = a["tool"]
    SA._set_prefs(S, **kw)
    return {"ok": True}


def op_copy_missing(S, a):
    return SA.op_copy_many(S, {"tool": SA._tool(a), "which": "missing"})          # the SAME function as the Scenes button


OPS = {"preview": op_preview, "plan": op_plan, "brief": op_brief, "check": op_check, "apply": op_apply, "undo": op_undo, "export": op_export, "prefs": op_prefs, "copy_missing": op_copy_missing}


def act(S, root, a):
    a = a or {}
    op = a.get("op")
    try:
        SA._need(S)
        if op == "state":
            if a.get("sig") and a["sig"] == SA._sig(S) and not a.get("force"):
                return {"ok": True, "same": True}
            return state(S, root)
        if op == "poll":
            return {"ok": True, "sig": SA._sig(S)}
        fn = OPS.get(op)
        if fn is None:
            return SA._fail(f"unknown action '{op}'")
        return fn(S, a)
    except Bad as e:
        return SA._fail(str(e))
    except (OSError, ValueError) as e:
        return SA._fail(f"Not saved: {U.from_exception(e).text}")
