"""The 8 steps of a video and ONE derived-state function shared by the step row, the footer, the switcher and (later) Video home. Pure: derive(facts) reads no files.
facts_open(S) / facts_disk(dir) gather the facts. Rules (spec 00_shell, voice, scenes, subtitles, render, package; user decisions 2026-12-03):
  Script done = the video exists. Voice done = every paragraph has non-stale audio and nothing is remaking (hearing it back is optional).
  Scenes done = there are beats, every beat has a visual and none is blocked (archive search is NOT required: it is on hold).
  Subtitles done = the user applied or saved a style (a default that exists at project creation does not count).
  Render done = a draft or final video file exists on disk (the in-memory render state is not used).
  Look done = a look is chosen and saved on the video (look.json, looks.py). Scenes waits for it, EXCEPT for a video made before Look existed (no look.json: look_gate False): Look shows 'not chosen' and never blocks.
  Review done = every beat approved (decisions are keyed to what the beat contains, review_core.py), no open flag, no blocker, and the whole video watched once. A video made before Review existed (already rendered) or one the
  user chose to skip is NOT gated (review_gate False): Review shows 'optional' and never blocks. Package done = the 5 reminders ticked AND Mark done pressed AND a title is saved AND a final video exists (package_api.py; ticks reset when AI media or credits change)."""
import json
import os

from . import store

STEPS = ("script", "voice", "look", "scenes", "subtitles", "review", "render", "package")
LABELS = {"script": "Script", "voice": "Voice", "look": "Look", "scenes": "Scenes", "subtitles": "Subtitles", "review": "Review", "render": "Render", "package": "Package"}
NOT_BUILT = set()                                 # v3-16 removed "render" (sessions 7 and 15 removed "look" and "review"); Next and Continue follow this set, nothing else to edit
COMING_LATER = "Coming later"                       # ONE string for an unbuilt feature (UX-03); the JS twin is Studio.T.later in shell.js
NEVER_DONE = set()                                # v3-17: Package is countable (5 reminders ticked + Mark done + a final video); kept as an empty set so home_api.built() still follows it
RENDER_FILES = ("draft.mp4", "final.mp4", "draft_vertical.mp4", "final_vertical.mp4")
BLANK = {"exists": False, "paras": 0, "audio_ok": 0, "audio_stale": 0, "audio_failed": 0, "audio_running": False, "heard": 0,
         "beats": 0, "beats_ready": 0, "beats_blocked": 0, "style_applied": False, "rendered": False, "approx": False,
         "look_chosen": False, "look_gate": True, "look_name": "", "look_unsaved": False,
         "package_done": False, "package_n": 0, "package_title": False, "package_final": False,
         "review_gate": True, "review_n": 0, "review_approved": 0, "review_flags": 0, "review_blockers": 0, "review_watch": False, "review_skipped": False, "review_changed": 0, "review_damaged": False}


def _plural(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


def derive(f):
    """facts dict -> {steps: [...], done_n, current, issues}. Every step: key, label, state (done|progress|attn|todo|locked|notbuilt), unlocked, done, count (text or ''), reason (why locked),
    footer {tone, lead, text, missing [{text, step}], note}, next {key, label, enabled, reason}, hint."""
    f = {**BLANK, **(f or {})}
    n = f["paras"]
    done, count, missing, text, state_hint = {}, {}, {k: [] for k in STEPS}, {}, {}
    optional = {k: [] for k in STEPS}
    done["script"] = bool(f["exists"])
    text["script"] = f"{_plural(n, 'paragraph')} ready" if f["exists"] else "Nothing is created yet"
    if f["exists"] and n:
        ok = f["audio_ok"]
        done["voice"] = ok == n and not f["audio_running"] and f["audio_failed"] == 0
        count["voice"] = f"{ok}/{n}"
        text["voice"] = f"{ok} of {n} clips ready" + (f" ({n - f['heard']} not listened to, optional)" if ok == n and not f["audio_running"] and f["heard"] < n else "")      # MAIN Q10: one line, status and the optional note together
        if f["audio_running"]:
            missing["voice"].append({"text": "a clip is being made", "step": "voice"})
        if n - ok > 0:
            missing["voice"].append({"text": f"{_plural(n - ok, 'clip')} without current audio" + (f" ({f['audio_stale']} stale)" if f["audio_stale"] else ""), "step": "voice"})
        if f["audio_failed"]:
            missing["voice"].append({"text": f"{_plural(f['audio_failed'], 'clip')} failed", "step": "voice"})
    else:
        done["voice"] = False
        text["voice"] = "No clips yet"
    done["look"] = bool(f["look_chosen"])
    text["look"] = f"Look chosen: {f['look_name']}. 3 picture tools ready." if f["look_chosen"] and f["look_name"] else ("Look chosen. 3 picture tools ready." if f["look_chosen"] else ("A look is filled in but not saved yet" if f["look_unsaved"] else "No look chosen yet"))
    if not f["look_chosen"]:
        what = "press Use this look" if f["look_unsaved"] else "choose a look"
        (missing if f["look_gate"] else optional)["look"].append({"text": what if f["look_gate"] else what + " (optional for this older video)", "step": "look"})
    b, r, bl = f["beats"], f["beats_ready"], f["beats_blocked"]
    done["scenes"] = b > 0 and r == b and bl == 0
    if b:
        count["scenes"] = f"{r}/{b}"
        text["scenes"] = f"{r} of {b} beats have a visual"
        if b - r:
            missing["scenes"].append({"text": f"{_plural(b - r, 'beat')} {'needs' if b - r == 1 else 'need'} a picture, clip or card", "step": "scenes"})
        if bl:
            missing["scenes"].append({"text": f"{_plural(bl, 'beat')} blocked", "step": "scenes"})
    else:
        text["scenes"] = "No beats yet"
    done["subtitles"] = bool(f["style_applied"])
    text["subtitles"] = "A caption style is saved" if f["style_applied"] else "No caption style applied yet"
    if not f["style_applied"]:
        missing["subtitles"].append({"text": "apply or save a caption style", "step": "subtitles"})
    rn, ra, rf, rb = f["review_n"], f["review_approved"], f["review_flags"], f["review_blockers"]
    done["review"] = rn > 0 and ra == rn and rf == 0 and rb == 0 and bool(f["review_watch"])
    if rn:
        count["review"] = f"{ra}/{rn}"
        text["review"] = f"{ra} of {rn} beats approved" + (f", {_plural(rf, 'flag')} open" if rf else "") + (f", {_plural(rb, 'beat')} blocked" if rb else "") + ("" if f["review_watch"] else ", not watched yet")
    else:
        text["review"] = "No beats to review yet" if not f["review_skipped"] else "Review skipped for this video"
    rev_missing = []
    if rn and ra < rn:
        rev_missing.append({"text": f"approve {_plural(rn - ra, 'beat')}", "step": "review"})
    if rf:
        rev_missing.append({"text": f"close {_plural(rf, 'open flag')}", "step": "review"})
    if rb:
        rev_missing.append({"text": f"fix {_plural(rb, 'blocked beat')}", "step": "review"})
    if rn and not f["review_watch"]:
        rev_missing.append({"text": "watch the whole video once", "step": "review"})
    if f["review_skipped"]:
        text["review"] = "Review skipped for this video"
    elif not f["review_gate"] and not done["review"]:
        text["review"] = "This video was made before the Review step, so it is not checked"
    if f["review_gate"]:
        missing["review"].extend(rev_missing)
    elif not f["review_skipped"]:
        if rev_missing:
            optional["review"].append({"text": "look the video over in Review if you want to", "step": "review"})
    done["render"] = bool(f["rendered"])
    text["render"] = "A rendered video exists. Package is open." if f["rendered"] else "Nothing rendered yet"
    if not f["rendered"]:
        missing["render"].append({"text": "render a draft", "step": "render"})
    for k in NOT_BUILT:
        done[k] = False
        text[k] = COMING_LATER
    done["package"] = bool(f["package_done"])
    pn = f["package_n"]
    count["package"] = f"{pn}/5"
    text["package"] = "Package is done" if done["package"] else (f"{pn} of 5 reminders ticked" + ("" if f["package_title"] else ", no title saved yet"))
    if not done["package"]:
        if not f["package_title"]:
            missing["package"].append({"text": "save a title and description", "step": "package"})
        if pn < 5:
            missing["package"].append({"text": f"tick the {5 - pn} open reminder{'s' if 5 - pn != 1 else ''}", "step": "package"})
        if not f["package_final"]:
            missing["package"].append({"text": "render a final video (a draft gives a draft package)" if f["rendered"] else "render a final video", "step": "package"})
        elif pn == 5 and f["package_title"]:
            missing["package"].append({"text": "press Mark done", "step": "package"})
    for k in NEVER_DONE:
        done[k] = False
        text[k] = COMING_LATER
    for k in STEPS:                                  # a step taken out of NOT_BUILT before its own rules exist reads as not done, never a KeyError
        done.setdefault(k, False)
        text.setdefault(k, "")
    steps, gate, gate_name = [], True, None
    for k in STEPS:
        unlocked = gate or (k in ("render", "package") and bool(f["rendered"]))          # v3-16: a user is never locked out of a video that is already rendered (watch it, download it, package it), whatever an earlier step says
        why = "" if unlocked else ("Press Use this look first" if gate_name == "look" and f["look_unsaved"] else f"Unlocks when {LABELS[gate_name]} is done")          # v3-24 L1: the real reason while a pasted look is not saved yet
        if k in NOT_BUILT:
            st = "notbuilt"
        elif not unlocked:
            st = "locked"
        elif done[k]:
            st = "done"
        elif k == "voice" and (f["audio_failed"] or f["audio_stale"]) or k == "scenes" and bl or k == "review" and (rf or rb):
            st = "attn"
        elif (k == "voice" and (f["audio_ok"] or f["audio_running"])) or (k == "scenes" and r) or (k == "review" and (ra or f["review_watch"])) or (k == "package" and (pn or f["package_title"])):
            st = "progress"
        else:
            st = "todo"
        steps.append({"key": k, "label": LABELS[k], "state": st, "unlocked": unlocked, "done": st == "done",           # ONE count rule: only a step that is really done counts (not a locked one, not a not-built one)
                      "facts_done": done[k], "count": count.get(k, ""), "reason": why, "optional": (k == "look" and not f["look_gate"]) or (k == "review" and not f["review_gate"])})          # an older video's Look never blocks and is not what 'next' points at
        if k not in NOT_BUILT and not done[k] and gate and not (k == "look" and not f["look_gate"]) and not (k == "review" and not f["review_gate"]):
            gate, gate_name = False, k                  # the first built step that is not done holds back everything after it
    for i, s in enumerate(steps):
        k = s["key"]
        later = steps[i + 1:]
        nxt = next((x for x in later if x["key"] not in NOT_BUILT), None)          # Next skips every not-built step (MAIN Q1)
        skipped = [x["label"] for x in later[:later.index(nxt) if nxt else len(later)] if x["key"] in NOT_BUILT]
        started = s["state"] in ("done", "progress", "attn")
        if s["state"] == "locked":
            tone, lead = "warn", "Locked"
        elif s["state"] == "notbuilt":
            tone, lead = "info", "Not built yet"
        elif s["done"]:
            tone, lead = ("ok", "Done") if not missing[k] else ("warn", "Done")
            if k == "voice":
                lead = "Voice done:"
        elif started:
            tone, lead = "warn", "In progress"
        else:
            tone, lead = "info", ("Not started" if k == "voice" and not f["audio_ok"] else "Ready")          # never a green Done on an unstarted step; "Ready" next to "0 of 6 clips ready" read badly
        if nxt is None:
            nx = {"key": None, "label": "", "enabled": False, "reason": "This is the last step"}
        elif k == "script" and not f["exists"]:
            nx = {"key": "voice", "label": "Voice", "enabled": False, "reason": "Press Start process to create the video"}
        elif not nxt["unlocked"]:
            nx = {"key": nxt["key"], "label": nxt["label"], "enabled": False, "reason": nxt["reason"]}
        else:
            nx = {"key": nxt["key"], "label": nxt["label"], "enabled": True, "reason": ""}
        if nx.get("key") and skipped:
            nx["skips"] = skipped
            nx["note"] = f"Next: {nx['label']}. " + (" and ".join(skipped)) + (" is" if len(skipped) == 1 else " are") + " not available yet."
        s["footer"] = {"tone": tone, "lead": lead, "text": text[k], "missing": missing[k] if s["state"] not in ("locked", "notbuilt") else [], "optional": optional[k] if s["state"] not in ("locked", "notbuilt") else [],
                       "note": s["reason"] if s["state"] == "locked" else ("" if s["state"] != "notbuilt" else "This step has no page yet. It never blocks the next one.")}
        s["next"] = nx
    done_n = sum(1 for s in steps if s["done"])
    cur = next((s["key"] for s in steps if s["unlocked"] and not s["done"] and s["state"] != "notbuilt" and not s["optional"]), "package")
    issues = f["audio_stale"] + f["audio_failed"] + f["beats_blocked"]
    return {"steps": steps, "done_n": done_n, "total": len(STEPS), "current": cur, "issues": issues, "hints": hints(steps, f)}


def hints(steps, f):
    """One sentence per step (the hint bar). Belongs to the video the facts describe."""
    n = f["paras"]
    by = {s["key"]: s for s in steps}
    h = {"script": "Paste the script, check the title and voice, then press Start process." if not f["exists"] else "The script is saved. Edit paragraphs here, then continue to Voice.",
         "voice": ("Create the video on the Script step first." if not n else f"Make every clip: {n - f['audio_ok']} left." if f['audio_ok'] < n else f"All clips are made. Listen to the {n - f['heard']} you have not heard (optional), then continue." if f['heard'] < n else "Every clip is made and heard back. Continue to the next step."),
         "look": ("Choose a look: it goes into every picture prompt. Scenes opens when it is chosen." if f["look_gate"] else "This video was made before the Look step. Pick a look if you want one, or continue to Scenes."),
         "scenes": "Give each beat a picture, clip or card. Use your own pictures, clips and Library files, or make a card or diagram.",
         "subtitles": "Choose a caption style and apply it. Next is Render.",
         "review": ("Approve every beat, close the flags and watch the whole video once. Next unlocks then." if f["review_gate"] else "This video does not need Review. Look at it if you want to, or continue.") if f["review_n"] else "Review opens when the video has beats.",
         "render": ("Render a draft to check the video, then a final. Package opens when a video exists." if not f["rendered"] else "A rendered video exists. Render a final when the draft looks right, or continue to Package."),
         "package": "Check the title, description and credits, tick the five reminders, then download the zip and press Mark done."}
    return h


# ------------------------------------------------------------------ facts
def _read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _rendered(d):
    return any(os.path.exists(os.path.join(d, n)) for n in RENDER_FILES)


def facts_disk(d, ui_file="script_ui.json"):
    """Facts for a video that is NOT open (switcher rows), from files only. Scenes is approximate here (no blockers): flagged approx."""
    try:
        proj = store.load_project(os.path.join(d, "project.json"))
    except (OSError, ValueError):
        return dict(BLANK)
    paras = proj.get("paragraphs") or []
    ui = _read_json(os.path.join(d, ui_file))
    stale = ui.get("stale") or {}
    heard = ui.get("heard") or {}
    from . import audio as audio_mod
    ok = sum(1 for i, q in enumerate(paras) if q.get("audio_file") and audio_mod.wav_info(os.path.join(d, q["audio_file"]))[0] and str(i) not in stale)
    secs = _read_json(os.path.join(d, "sections.json"))
    from .visual import beats as beats_mod
    nb = len(beats_mod.split_beats([q["text"] for q in paras], {})) if paras else 0
    recs = (secs.get("visual_plan") or {}).get("beats") or []
    ready = sum(1 for x in recs if x.get("show") in ("card", "diagram", "media") or (x.get("show") == "picture" and x.get("picks")))
    from . import looks as looks_mod, review_core, package_api
    return {**BLANK, **looks_mod.video_facts(d), **review_core.facts_disk(d), **package_api.video_facts(d), "exists": True, "paras": len(paras), "audio_ok": ok, "audio_stale": len(stale), "heard": sum(1 for v in heard.values() if v == "ok"),
            "beats": nb, "beats_ready": min(ready, nb), "style_applied": "subtitle_style" in secs, "rendered": _rendered(d), "approx": True}


def voice_counts(paras, qs, stale, heard, bad=()):
    """The ONE Voice count rule (rail, panel, footer, Video home, Home row): a paragraph is 'ready' when its clip exists, is finished and is not stale.
    paras = engine snapshot paragraphs, qs = project paragraphs, stale/heard = the app-only marks."""
    ok = sum(1 for i, (p, q) in enumerate(zip(paras, qs)) if p["audio"] == "done" and q.get("audio_file") and str(i) not in stale and i not in bad)
    return {"n": len(paras), "audio": ok, "damaged": len(bad), "heard": sum(1 for v in heard.values() if v == "ok"), "stale": len(stale), "failed": sum(1 for p in paras if p["audio"] == "failed")}


def facts_open(S):
    """Facts for the open video: engine state, the app-only UI file, the media cards (media_ctl) and the files on disk."""
    if not S.dir:
        return dict(BLANK)
    from . import media_ctl as MC
    ui = _read_json(os.path.join(S.dir, "script_ui.json"))
    stale = ui.get("stale") or {}
    snap = S.engine.snapshot()
    paras = snap["paragraphs"]
    qs = S.project["paragraphs"]
    from . import audio as audio_mod
    bad = {i for i, q in enumerate(qs) if q.get("audio_file") and not audio_mod.wav_info(os.path.join(S.dir, q["audio_file"]))[0]}          # a zero-byte / garbage wav is not a clip
    vc = voice_counts(paras, qs, stale, ui.get("heard") or {}, bad)
    ok = vc["audio"]
    cards, err = MC.cards(S)
    ready = sum(1 for c in cards if c["state"] in (MC.READY, MC.WARN))
    blocked = sum(1 for c in cards if c["state"] == MC.BLOCKED)
    from . import looks as looks_mod, review_core, package_api
    return {**BLANK, **looks_mod.video_facts(S.dir), **package_api.facts_open(S), **(review_core.facts(S, cards) if cards and ok == len(paras) and ready == len(cards) and not blocked and "subtitle_style" in S.sections else review_core.facts_disk(S.dir)), "exists": True, "paras": len(paras), "audio_ok": ok, "audio_stale": len(stale),
            "audio_failed": sum(1 for p in paras if p["audio"] == "failed"), "audio_running": snap["state"] in ("running", "pausing"),
            "heard": sum(1 for v in (ui.get("heard") or {}).values() if v == "ok"), "beats": len(cards), "beats_ready": ready, "beats_blocked": blocked,
            "style_applied": "subtitle_style" in S.sections, "rendered": _rendered(S.dir)}
