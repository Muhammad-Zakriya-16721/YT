"""Review step core (v3-15): what a beat is made of, the checks that run first, and the per-video files that remember the user's decisions. No Gradio, no network.

Files in the video folder (both atomic, queued for Drive through S._enq):
  review_state.json  {"v":1, "era":bool, "skipped":bool, "approvals":[{beat,key,at}], "flags":[{id,beat,key,reason,note,at,state,resolved_at,resolved_by}], "watch":{done,at,n,dur}|null,
                      "last":beat, "banner_done":bool, "config":{...}, "summary":{...}, "chat":{at,notes:[{beat,key,problem}]}|null}
  ai_report.json     {"v":1, "sig", "ran_at", "secs", "beats", "ran":{check:{n,of}}, "failed":[{check,error}], "findings":{beat id (str):[finding]}} (local checks only; pasted notes live in review_state.chat)
(review.json is Session.review(): the older app-only 'no label' tick. It is read, never written, here.)

Decision keys. A beat's APPROVAL KEY is a hash of what the user actually looked at: the beat's words, the picture/clip/card/diagram on it (and how it is fitted), the subtitle words of the beat with the
clip they come from, and the caption style. Position is NOT part of the key, so re-numbering after a re-split keeps an approval when nothing about the beat changed; two identical beats get '#2', '#3'.
Which parts count is the video's `config` (Inspector section `review`): words and picture always, subtitle words/audio and caption style by default (USER-approved 2026-12-10 option a).

Blockers (they stop Approve, Approve all AI-clean and Next): an unknown or refused licence, CC BY-SA, CC BY without author/title/link, a missing required on-screen label, a visual that is missing. Everything else
is a note. Per-check levels are in the config (`blocker` | `note` | `off`); the defaults are the USER-approved ones."""
import hashlib
import json
import os
import re
import threading
import time

from . import media as M, render, store
from .visual import checks as K

STATE, REPORT = "review_state.json", "ai_report.json"
VERSION = 1
LK = threading.RLock()
MAX_NOTE = 1000
MAX_CHAT = 200
REASONS = [("picture", "Wrong picture"), ("licence", "Licence or source"), ("label", "Missing label"), ("timing", "Timing"), ("subtitle", "Subtitle text"), ("other", "Other")]
REASON_IDS = [r[0] for r in REASONS]
REASON_FIX = {"picture": "scenes", "licence": "scenes", "label": "scenes", "timing": "voice", "subtitle": "subtitles", "other": ""}
CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f​-‏‪-‮⁠-⁤﻿]")

# code -> (label, default level, group, what it checks, rule source shown under "Why?")
CHECKS = {
    "visual": ("Visual present", "blocker", "licence", "Every beat has a picture, clip, card or diagram that exists.", "Scenes step: a beat without a visual cannot be rendered."),
    "licence": ("Licence", "blocker", "licence", "Where the media comes from and the licence it carries.", "Library rules: CC BY-SA is never accepted; an unknown licence blocks; CC BY needs author, title and a link (studio/library.py)."),
    "label": ("On-screen label", "blocker", "label", "Photoreal AI media shows a label on screen.", "YouTube's altered or synthetic content rule (research/youtube_policy_ai_media.md): realistic AI media needs a label or a clear reason for none."),
    "claim": ("Claim tag", "note", "label", "Legend, disputed or reconstruction beats carry the on-screen tag.", "Beat setting claim (schemas/beat.json): the tag is drawn automatically and the narration has to say aloud that it is a legend or disputed."),
    "source": ("Source details", "note", "licence", "Licence not verified, or no source recorded.", "A file with an unverified licence is allowed but listed (Library: Other needs a note)."),
    "lowres": ("Picture size", "note", "quality", "Pictures large enough for the video size.", "A picture under 80 % of the frame width is upscaled and looks soft (visual/checks.py LOW_RES_FRACTION, a judgement value)."),
    "timing": ("Clip and hold timing", "note", "quality", "A clip shorter than its beat, or a still held for a long time.", "Clip length against the spoken length of the beat (media_ctl); the long-still limit is a setting (default 20 s, a judgement value)."),
    "sync": ("Audio against script", "note", "sync", "What the speech model heard against the script, per paragraph.", "Whisper check of every clip (check.py): hard differences are listed, spelling variants of a name are not."),
    "subtitle": ("Subtitle fit", "note", "subtitle", "Caption pacing and what a caption covers on the picture.", "Subtitle rules (subtitles.validate_cues, session 13): characters per second, lines, length, overlap; and caption block against title-card layers, AI label and claim-tag corners."),
    "picture": ("Picture against text", "note", "picture", "A chat AI compares each picture with its narration (you copy and paste).", "Optional: the review packet you copy into a chat and the answer you paste back (no key, no upload)."),
}
GROUPS = [("licence", "Licence and source"), ("label", "Labels"), ("picture", "Picture against text"), ("sync", "Audio sync"), ("subtitle", "Subtitle fit"), ("quality", "Picture quality")]
CONFIG_DEFAULT = {"check_visual": "blocker", "check_licence": "blocker", "check_label": "blocker", "check_claim": "note", "check_source": "note", "check_lowres": "note", "check_timing": "note", "check_sync": "note",
                  "check_subtitle": "note", "check_picture": "note", "long_still_s": 20, "reset_words": True, "reset_style": True}
LEVELS = ("blocker", "note", "off")


class ReviewError(ValueError):
    pass


def now():
    return round(time.time(), 3)


def clean(s, n):
    return " ".join(CTRL.sub(" ", str(s or "")).split())[:n]


# ------------------------------------------------------------------ files
def _path(S, name):
    return os.path.join(S.dir, name)


def rendered(d):
    from . import steps
    return steps._rendered(d)


def blank(S):
    return {"v": VERSION, "era": not rendered(S.dir), "skipped": False, "approvals": [], "flags": [], "watch": None, "last": 0, "banner_done": False, "config": {}, "summary": None, "chat": None, "overrides": []}


def read_state(S):
    """The state file with every field present. Missing -> blank (an older rendered video starts with era False and is never gated). Damaged -> DamagedFile (the raw file is kept aside)."""
    d = store.read_json(_path(S, STATE), None, kind=dict)
    if d is None:
        return blank(S)
    return {**blank(S), **d, "era": bool(d.get("era", True))}


def write_state(S, d):
    store.atomic_write_json(_path(S, STATE), d)
    S._enq(STATE)


def txn(S, fn):
    """Read-modify-write under one lock. fn(state) mutates and returns a value; the file is written once."""
    with LK:
        d = read_state(S)
        out = fn(d)
        write_state(S, d)
        return out


def config_of(d):
    c = dict(CONFIG_DEFAULT)
    for k, v in (d.get("config") or {}).items():
        if k not in c:
            continue
        if k.startswith("check_") and v in LEVELS:
            c[k] = v
        elif k == "long_still_s" and isinstance(v, (int, float)) and not isinstance(v, bool) and 3 <= v <= 600:
            c[k] = int(v)
        elif k.startswith("reset_") and isinstance(v, bool):
            c[k] = v
    return c


def level(cfg, code):
    return cfg.get("check_" + code, CHECKS[code][1])


def gate_on(st):
    """Review blocks later steps only for a video made with Review and not skipped (older rendered videos and 'Skip review' never lock anything)."""
    return bool(st.get("era", True)) and not st.get("skipped")


# ------------------------------------------------------------------ beat content
def _h(*parts):
    return hashlib.sha1("\x1f".join(str(p) for p in parts).encode("utf-8", "replace")).hexdigest()[:16]


def _audio_fp(S, pi):
    q = S.engine.p["paragraphs"][pi]
    f = q.get("audio_file")
    if not f:
        return "-"
    try:
        stt = os.stat(store.safe_join(S.dir, f))
        return f"{stt.st_size}:{stt.st_mtime_ns}"
    except (OSError, ValueError):
        return "gone"


def _visual_part(c, nolabel=()):
    k = c["kind"]
    if k == "media" and c.get("media"):
        m = c["media"]
        return ["media", m["id"], m["id"] in nolabel, m.get("sha8"), m.get("origin"), m.get("ai_class"), m.get("label"), m.get("licence_note"), json.dumps(m.get("credit") or {}, sort_keys=True), c["fit"], c["in_s"], c["mode"], c["claim"]]
    if k == "card":
        return ["card", json.dumps(c.get("card"), sort_keys=True, default=str), c["claim"]]
    if k == "diagram":
        return ["diagram", json.dumps(c.get("diagram_doc") or c.get("diagram"), sort_keys=True, default=str), c["claim"]]
    return [k, c.get("detail"), c["claim"]]


def beat_rows(S, cards, spans, cfg):
    """[{id, paragraph, text, key, start, end, dur, card}] in beat order. start/end are on the final timeline (the first and last spoken word of the beat) or None without audio."""
    from . import subtitle_api as SA
    byb = {b.id: b for b in S.beats()}
    bysp = {sp["index"]: sp for sp in spans}
    style = json.dumps(S.get("subtitle_style").model_dump(), sort_keys=True, default=str) if cfg["reset_style"] else "-"
    rows, seen = [], {}
    nolabel = set(S.review().get("no_label", []))
    for c in cards:
        b = byb.get(c["beat"])
        pi = c["paragraph"] - 1
        sp = bysp.get(pi)
        t0 = t1 = None
        wtxt = "-"
        if sp is not None and b is not None:
            ws = sp["words"]
            if ws:
                i0 = min(b.tok0, len(ws) - 1)
                i1 = min(max(b.tok0 + b.n_tok - 1, i0), len(ws) - 1)
                t0, t1 = round(ws[i0][1], 3), round(ws[i1][2], 3)
                wtxt = " ".join(w[0] for w in ws[b.tok0:b.tok0 + b.n_tok])
            else:
                t0, t1 = round(sp["start"], 3), round(sp["end"], 3)
        k = _h(c["text"], json.dumps(_visual_part(c, nolabel), default=str), (wtxt + "|" + _audio_fp(S, pi)) if cfg["reset_words"] else "-", style)
        n = seen.get(k, 0) + 1
        seen[k] = n
        rows.append({"id": c["beat"], "paragraph": c["paragraph"], "text": c["text"], "key": k if n == 1 else f"{k}#{n}", "start": t0, "end": t1, "dur": None if t0 is None else round(max(0.0, t1 - t0), 2), "card": c})
    # a beat's end is the start of the next one, so a played beat is gap-free
    for i, r in enumerate(rows):
        nxt = rows[i + 1]["start"] if i + 1 < len(rows) else None
        if r["start"] is not None and nxt is not None and nxt > r["end"] - 1e-6:
            r["end"] = nxt
            r["dur"] = round(r["end"] - r["start"], 2)
    return rows


# ------------------------------------------------------------------ the checks
def _f(code, sev, title, detail="", fix="scenes"):
    return {"code": code, "label": CHECKS[code][0], "sev": sev, "title": title, "detail": detail, "why": CHECKS[code][4], "fix": fix, "src": "local"}


def _licence_findings(S, r, cfg):
    c = r["card"]
    out = []
    lv = {k: level(cfg, k) for k in ("visual", "licence", "label", "source")}
    add = lambda code, title, detail="", fix="scenes": lv[code] != "off" and out.append(_f(code, lv[code], title, detail, fix))
    k = c["kind"]
    if k == "none":
        add("visual", "This beat has no visual yet", "Give it a picture, clip, card or diagram in Scenes.")
        return out
    if k == "media":
        m = c.get("media")
        if m is None or not os.path.exists(os.path.join(S.dir, m["file"])):
            add("visual", "The media file is missing", "It was removed or its file is gone. Drop it again in Scenes.")
            return out
        origin, note = m.get("origin") or "", (m.get("licence_note") or "").strip()
        cred = m.get("credit") or {}
        if not origin:
            add("licence", "Where this media comes from is not set", "Open Adjust on the beat in Scenes and say whether it is your own, AI-made or from another source.")
        elif origin == "other" and not note and not cred:
            add("licence", "No licence note for a media file from another source", "Write why you may use it (Scenes, Adjust).")
        lic = " ".join([note, str(cred.get("licence") or ""), str(cred.get("source") or "")])
        if re.search(r"by[\s-]*sa", lic, re.I):
            add("licence", "CC BY-SA is not accepted", "Its share-alike rule does not fit a video you publish. Replace the file.")
        if cred and re.match(r"CC BY\b", str(cred.get("licence") or ""), re.I) and not re.search(r"by[\s-]*sa", str(cred.get("licence")), re.I):
            miss = [n for n, key in (("author", "author"), ("title", "title"), ("link", "url")) if not str(cred.get(key) or "").strip()]
            if miss:
                add("licence", "CC BY credit is incomplete", "Missing " + ", ".join(miss) + ". Package prints the credit line from these.")
        if origin == "other" and ("not verified" in lic.lower() or "unverified" in lic.lower()):
            add("source", "Licence not verified", "You may use this file, but the licence was not checked. Check it before you publish.")
        elif origin == "other" and not str(cred.get("source") or "").strip() and not note:
            add("source", "No source recorded")
        if not m.get("ai_class"):
            add("label", "Not said whether this media is AI-made", "Open Adjust on the beat in Scenes and choose.")
        elif m["ai_class"] == "photoreal" and not (m.get("label") or "").strip() and m["id"] not in set(S.review().get("no_label", [])):
            add("label", "Photoreal AI media has no on-screen label", "Add a label in Scenes (Adjust) or tick 'no label' with a reason.")
    elif k == "picture":
        cand = {}
        try:
            cand = S._candidates()
        except (OSError, ValueError):
            pass
        plan = S.sections.get("visual_plan")
        rec = next((x for x in (plan.beats if plan else []) if x.beat == c["beat"]), None)
        for pick in (rec.picks if rec else []):
            try:
                pb, pn = pick.split(".")
                one = (cand.get(pb) or [])[int(pn) - 1]
            except (ValueError, IndexError):
                continue
            lic = str(one.get("licence") or "")
            if not lic:
                add("licence", f"Archive pick {pick} has no licence recorded", "Pick another result or add the media yourself.")
            elif re.search(r"by[\s-]*sa", lic, re.I):
                add("licence", f"Archive pick {pick} is CC BY-SA", "Not accepted. Choose another result.")
    return out


def _quality_findings(S, r, cfg, frame):
    c, out = r["card"], []
    m = c.get("media")
    if not m:
        return out
    p = m.get("probe") or {}
    if level(cfg, "lowres") != "off" and K.is_low_res({"width": p.get("display_w"), "height": p.get("display_h")}, frame):
        w, h = p.get("display_w"), p.get("display_h")
        out.append(_f("lowres", level(cfg, "lowres"), f"Low resolution: soft in a {frame[0]} x {frame[1]} frame", f"The file is {w} x {h} px. It is stretched to fill the frame."))
    if level(cfg, "timing") != "off":
        dur = r["dur"] if r["dur"] else c["est_s"]
        if m["kind"] != "image" and p.get("duration") and p["duration"] + 0.05 < dur:
            out.append(_f("timing", level(cfg, "timing"), f"The clip is {p['duration']:.1f} s, the beat about {dur:.1f} s",
                          "It plays again." if m["kind"] == "gif" else "The last frame holds.", "scenes"))
        elif m["kind"] == "image" and dur and dur > cfg["long_still_s"]:
            out.append(_f("timing", level(cfg, "timing"), f"One still picture for {dur:.0f} s", f"Longer than {cfg['long_still_s']} s. Add a second visual or split the beat.", "scenes"))
    return out


def _sync_findings(S, rows, cfg):
    """{beat id: [finding]}, plus how many paragraphs had a Whisper result. Hard differences go to the beat that contains the script words, else the first beat of the paragraph."""
    out, checked, paras = {}, 0, 0
    if level(cfg, "sync") == "off":
        return out, 0, 0
    lv = level(cfg, "sync")
    byp = {}
    for r in rows:
        byp.setdefault(r["paragraph"], []).append(r)
    for pn, rs in byp.items():
        q = S.engine.p["paragraphs"][pn - 1]
        if not q.get("audio_file"):
            for r in rs:
                out.setdefault(r["id"], []).append(_f("sync", lv, "No audio for this paragraph yet", "Make the clip in Voice.", "voice"))
            continue
        paras += 1
        if not q.get("words"):
            for r in rs:
                out.setdefault(r["id"], []).append(_f("sync", lv, "No word timing for this paragraph", "Captions use an estimate until the clip is aligned.", "subtitles"))
        res = q.get("check_result")
        if not res:
            continue
        checked += 1
        for exp, heard in (res.get("hard") or [])[:6]:
            tgt = next((r for r in rs if exp and exp.lower() in " ".join(re.findall(r"[\w']+", r["text"].lower()))), rs[0])
            out.setdefault(tgt["id"], []).append(_f("sync", lv, f"The speech model heard “{clean(heard, 60) or '(nothing)'}” where the script says “{clean(exp, 60) or '(nothing)'}”", "Listen to the clip. If it is wrong, remake it in Voice.", "voice"))
    return out, checked, paras


def _subtitle_findings(S, rows, cfg):
    out = {}
    if level(cfg, "subtitle") == "off":
        return out
    from . import subtitle_api as SA
    lv = level(cfg, "subtitle")
    words, _p, _a = SA.gather(S)
    if not words:
        return out
    style = S.get("subtitle_style").model_dump()
    cj = SA.cues_json(words, SA._model(style))
    sh = style.get("shift", 0.0)

    def beat_at(t):
        return next((r for r in rows if r["start"] is not None and r["start"] - 1e-6 <= t < r["end"] + 1e-6), None)
    for ci, msgs in (cj.get("flags") or {}).items():
        cue = cj["cues"][int(ci)]
        r = beat_at((cue[0] + cue[1]) / 2 + sh)
        if r:
            out.setdefault(r["id"], []).append(_f("subtitle", lv, "Subtitle pacing: " + "; ".join(msgs[:2]), f"Caption “{' '.join(cue[2])[:80]}”. Adjust the style or the words in Subtitles.", "subtitles"))
    try:
        for o in SA.overlaps(S, style, cj, S.get("render").aspect):
            if o["beat"] in {r["id"] for r in rows}:
                out.setdefault(o["beat"], []).append(_f("subtitle", lv, "A caption " + o["what"].split(" on beat")[0], "Move the captions or change the card in Subtitles.", "subtitles"))
    except Exception:                                           # an overlap check that cannot run is reported by the caller's per-check guard, never swallowed silently
        raise
    return out


def _claim_findings(rows, cfg):
    out = {}
    lv = level(cfg, "claim")
    if lv == "off":
        return out
    word = {"legend": "Legend", "disputed": "Disputed", "speculation": "Reconstruction"}
    for r in rows:
        w = word.get(r["card"].get("claim") or "")
        if w:
            out.setdefault(r["id"], []).append(_f("claim", lv, f"The tag “{w}” is drawn on this beat", "The narration has to say aloud that it is a legend or disputed. Check the words of this beat."))
    return out


def run_checks(S, rows, cfg, frame):
    """-> report dict. Each check runs on its own: one that fails is listed in `failed` and the others still report (human review stays possible)."""
    t0 = time.time()
    findings = {r["id"]: [] for r in rows}
    failed, ran = [], {}

    def guard(name, fn):
        try:
            fn()
            ran.setdefault(name, True)
        except Exception as e:
            failed.append({"check": name, "error": clean(f"{type(e).__name__}: {e}", 200)})
    guard("licence", lambda: [findings[r["id"]].extend(_licence_findings(S, r, cfg)) for r in rows])
    guard("quality", lambda: [findings[r["id"]].extend(_quality_findings(S, r, cfg, frame)) for r in rows])
    guard("claim", lambda: [findings[b].extend(fs) for b, fs in _claim_findings(rows, cfg).items()])
    sync = {}

    def do_sync():
        res, chk, paras = _sync_findings(S, rows, cfg)
        sync.update(checked=chk, paras=paras)
        for b, fs in res.items():
            findings[b].extend(fs)
    guard("sync", do_sync)
    guard("subtitle", lambda: [findings[b].extend(fs) for b, fs in _subtitle_findings(S, rows, cfg).items()])
    return {"v": VERSION, "ran_at": now(), "secs": round(time.time() - t0, 2), "beats": len(rows), "ran": ran, "failed": failed, "sync": sync, "findings": {str(b): fs for b, fs in findings.items()},
            "keys": {str(r["id"]): r["key"] for r in rows}}


def sig_of(S, rows, cfg):
    """What the local checks depend on: the beat keys, the config and the Whisper results / word counts (not part of a beat key)."""
    paras = [[bool(q.get("audio_file")), bool(q.get("words")), (q.get("check_result") or {}).get("ok"), len((q.get("check_result") or {}).get("hard") or [])] for q in S.engine.p["paragraphs"]]
    return _h(json.dumps([r["key"] for r in rows]), json.dumps(cfg, sort_keys=True), json.dumps(paras), S.get("render").aspect, S.get("render").resolution, json.dumps([r["start"] for r in rows]))


def read_report(S):
    try:
        return store.read_json(_path(S, REPORT), None, kind=dict)
    except store.DamagedFile:
        return None                                          # the raw file was moved aside by read_json; the checks simply run again (they are deterministic)


def report_for(S, rows, cfg, frame, force=False):
    """The saved report when it still matches, else a fresh run (written to ai_report.json). -> (report, ran_now)."""
    sig = sig_of(S, rows, cfg)
    with LK:
        old = None if force else read_report(S)
        if old and old.get("sig") == sig and old.get("v") == VERSION:
            return old, False
        rep = run_checks(S, rows, cfg, frame)
        rep["sig"] = sig
        store.atomic_write_json(_path(S, REPORT), rep)
        S._enq(REPORT)
        return rep, True


# ------------------------------------------------------------------ chat packet (optional picture-against-text check)
def packet_text(S, rows, shared):
    from . import preambles
    pre = preambles.texts(shared).get("review", "")
    items = []
    for r in rows:
        c = r["card"]
        m = c.get("media")
        vis = {"media": f"{m['kind']} file “{m.get('orig_name') or m['id']}”" + (f", label “{m.get('label')}”" if m.get("label") else "") + (f", made with the prompt: {M.clean_name(m.get('prompt_text'), 300)}" if m.get("prompt_text") else ""),
               "card": "a text card: " + clean(json.dumps((c.get("card") or {}).get("title") or ""), 120), "diagram": "a diagram", "picture": "an archive picture", "none": "no visual yet"}.get(c["kind"], c["kind"])
        items.append({"item": r["id"], "narration": clean(r["text"], 400), "shows": vis})
    head = ("Review packet. Each entry has a beat number (item), the narration said over it and what is shown. The picture files named in `shows` are attached to this message in this order. "
            "Reply with a JSON list of {\"item\": <beat number>, \"problem\": <one sentence>} for the beats where the picture does not fit the narration, and [] when everything fits.")
    return (pre + "\n\n" if pre else "") + head + "\n\n" + json.dumps(items, ensure_ascii=False, indent=1)


def check_paste(text, beat_ids):
    """Strict validation of the pasted answer. -> (notes [{beat, problem}], errors [str]). The whole paste is refused when anything is wrong (no half-applied answer)."""
    t = str(text or "").strip()
    m = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", t, re.I)
    t = m.group(1) if m else t
    if not t:
        return [], ["The box is empty. Paste the JSON list the chat AI answered with."]
    try:
        d = json.loads(t)
    except ValueError as e:
        return [], [f"This is not JSON ({clean(e, 80)}). Ask the AI to reply with only the JSON list."]
    if not isinstance(d, list):
        return [], ["Expected a list like [{\"item\": 3, \"problem\": \"...\"}], or [] when nothing is wrong."]
    if len(d) > MAX_CHAT:
        return [], [f"{len(d)} entries is more than the {MAX_CHAT} this accepts."]
    notes, errs = [], []
    for i, e in enumerate(d, 1):
        if not isinstance(e, dict) or set(e) - {"item", "problem"} or "item" not in e or "problem" not in e:
            errs.append(f"Entry {i}: use exactly {{\"item\", \"problem\"}}.")
            continue
        item = e["item"]
        if isinstance(item, str) and re.fullmatch(r"\s*(beat\s*)?\d+\s*", item, re.I):
            item = int(re.sub(r"\D", "", item))
        if isinstance(item, bool) or not isinstance(item, int) or item not in beat_ids:
            errs.append(f"Entry {i}: item {clean(e['item'], 20)} is not a beat of this video (1 to {max(beat_ids) if beat_ids else 0}).")
            continue
        pr = clean(e["problem"], 400) if isinstance(e["problem"], str) else ""
        if not pr:
            errs.append(f"Entry {i}: the problem text is empty.")
            continue
        notes.append({"beat": item, "problem": pr})
    return ([], errs[:8]) if errs else (notes, [])


def chat_findings(st, rows):
    """Pasted AI notes that still match the beat they were written for (keyed by the approval key)."""
    out = {}
    ch = st.get("chat") or {}
    by = {r["id"]: r for r in rows}
    stale = 0
    if level(config_of(st), "picture") == "off":
        return out, 0
    lv = level(config_of(st), "picture")
    for n in ch.get("notes") or []:
        r = by.get(n["beat"])
        if r is None or r["key"] != n.get("key"):
            stale += 1
            continue
        out.setdefault(r["id"], []).append({**_f("picture", lv, n["problem"], "Written by the chat AI you pasted. It can be wrong: look at the picture.", "scenes"), "src": "chat"})
    return out, stale


# ------------------------------------------------------------------ the whole picture
def compute(S, cards=None):
    """Everything about Review for the open video, from files: rows with state, counts, checklist. Cheap enough for every state call (callers cache by `sig`)."""
    from . import media_ctl as MC
    st = read_state(S)
    cfg = config_of(st)
    if cards is None:
        cards, err = MC.cards(S)
        if err:
            raise ReviewError(err.text)
    spans = S.engine.paragraph_spans()
    rows = beat_rows(S, cards, spans, cfg)
    frame = render.frame_size(S.get("render"))
    return st, cfg, rows, frame


def judge(S, st, cfg, rows, rep):
    """Join rows with the decisions and the findings. -> (beats, counts). Beat state: approved | flagged | changed | todo (and `blocked` as a separate bool)."""
    chat, chat_stale = chat_findings(st, rows)
    appr = {a["key"]: a for a in st["approvals"]}
    keys = {r["key"] for r in rows}
    appr_by_beat = {}
    for a in st["approvals"]:
        if a["key"] not in keys:                                      # content that still exists elsewhere (a re-split moved it) is not 'changed': only content that is gone is
            appr_by_beat.setdefault(a["beat"], []).append(a)
    openf = {}
    for f in st["flags"]:
        if f["state"] == "open":
            openf[f["key"]] = f
    beats = []
    for r in rows:
        fs = list(rep["findings"].get(str(r["id"]), [])) + chat.get(r["id"], [])
        blockers = [x for x in fs if x["sev"] == "blocker"]
        notes = [x for x in fs if x["sev"] != "blocker"]
        ov = next((o for o in st.get("overrides", []) if o.get("key") == r["key"]), None)
        if ov and blockers:                                                   # "Continue anyway": the user typed a reason; the blockers stay listed as notes (a user is never trapped)
            notes = [{**x, "sev": "note", "title": "Overridden: " + x["title"], "detail": "Your reason: " + ov["reason"]} for x in blockers] + notes
            blockers = []
        flag = openf.get(r["key"])
        approved = r["key"] in appr
        changed = (not approved) and any(True for a in appr_by_beat.get(r["id"], []))
        stale_flag = next((f for f in st["flags"] if f["state"] == "open" and f["beat"] == r["id"] and f["key"] not in keys), None)
        state = "flagged" if (flag or stale_flag) else "approved" if approved else "changed" if changed else "todo"
        beats.append({"id": r["id"], "paragraph": r["paragraph"], "text": r["text"], "key": r["key"], "start": r["start"], "end": r["end"], "dur": r["dur"], "state": state, "blockers": blockers, "notes": notes,
                      "flag": flag or stale_flag, "flag_changed": bool(stale_flag and not flag), "approved_at": (appr.get(r["key"]) or {}).get("at"), "kind": r["card"]["kind"], "claim": r["card"].get("claim") or ""})
    n = len(beats)
    cnt = {"n": n, "approved": sum(1 for b in beats if b["state"] == "approved"), "flags": sum(1 for b in beats if b["state"] == "flagged"), "changed": sum(1 for b in beats if b["state"] == "changed"),
           "todo": sum(1 for b in beats if b["state"] in ("todo", "changed")), "with_notes": sum(1 for b in beats if b["notes"]), "notes": sum(len(b["notes"]) for b in beats), "blockers": sum(len(b["blockers"]) for b in beats),
           "blocked_beats": sum(1 for b in beats if b["blockers"]), "clean": sum(1 for b in beats if not b["notes"] and not b["blockers"] and b["state"] in ("todo", "changed")), "chat_stale": chat_stale}
    w = st.get("watch") or {}
    total = max([b["end"] for b in beats if b["end"] is not None] or [0.0])
    cnt["watch"] = bool(w.get("done") and w.get("n") == n and abs((w.get("dur") or 0) - total) < 1.5)
    cnt["watch_old"] = bool(w.get("done") and not cnt["watch"])
    cnt["total_s"] = round(total, 1)
    cnt["done"] = n > 0 and cnt["approved"] == n and cnt["flags"] == 0 and cnt["blocked_beats"] == 0 and cnt["watch"]
    return beats, cnt


def summary_of(cnt, gate):
    return {"n": cnt["n"], "approved": cnt["approved"], "flags": cnt["flags"], "blockers": cnt["blocked_beats"], "watch": cnt["watch"], "done": cnt["done"], "gate": gate}


_VIEW = {}
SIG_FILES = ("project.json", "sections.json", "media.json", "subtitle_words.json", "subtitle_choice.json", STATE, "review.json", os.path.join("visual", "candidates.json"), "episode.wav",
             "draft.mp4", "final.mp4", "draft_vertical.mp4", "final_vertical.mp4")          # the render files decide the 'older video' rule


def quick_sig(S):
    """A cheap signature of everything a Review answer depends on (file stamps, every clip's stamp, Whisper results). Equal signature = the cached answer is still right."""
    parts = []
    for n in SIG_FILES:
        try:
            stt = os.stat(_path(S, n))
            parts.append(f"{stt.st_mtime_ns}:{stt.st_size}")
        except OSError:
            parts.append("-")
    for i, q in enumerate(S.engine.p["paragraphs"]):
        parts.append(_audio_fp(S, i) + ("c" if q.get("check_result") else "") + str(len(q.get("words") or [])))
    st = S.engine.p["settings"]
    parts += [str(st.get("sub_shift")), str(st.get("pause")), str(st.get("sub_end_shift"))]
    return _h(*parts)


def view(S, cards=None, force=False):
    """The whole Review picture of the open video, cached by quick_sig. -> dict(st, cfg, rows, frame, rep, beats, cnt, ran). Raises ReviewError (Scenes cannot list beats) or store.DamagedFile."""
    sig = quick_sig(S)
    hit = _VIEW.get(S.dir)
    if hit and hit[0] == sig and not force:
        return hit[1]
    st, cfg, rows, frame = compute(S, cards)
    rep, ran = report_for(S, rows, cfg, frame, force)
    beats, cnt = judge(S, st, cfg, rows, rep)
    v = {"st": st, "cfg": cfg, "rows": rows, "frame": frame, "rep": rep, "beats": beats, "cnt": cnt, "ran": ran, "gate": gate_on(st)}
    sm = summary_of(cnt, v["gate"])
    if st.get("summary") != sm and os.path.exists(_path(S, STATE)):                  # no file = nothing decided yet: a read never creates one
        try:
            txn(S, lambda d: d.__setitem__("summary", sm))
            sig = quick_sig(S)
        except (OSError, store.DamagedFile):
            pass
    _VIEW[S.dir] = (sig, v)
    if len(_VIEW) > 8:
        _VIEW.pop(next(iter(_VIEW)))
    return v


def facts(S, cards):
    """Facts for steps.derive of the OPEN video."""
    try:
        v = view(S, cards)
    except (store.DamagedFile, ReviewError):
        return {"review_gate": True, "review_n": len(cards), "review_approved": 0, "review_flags": 0, "review_blockers": 0, "review_watch": False, "review_skipped": False, "review_damaged": True}
    cnt, st = v["cnt"], v["st"]
    return {"review_gate": v["gate"], "review_n": cnt["n"], "review_approved": cnt["approved"], "review_flags": cnt["flags"], "review_blockers": cnt["blocked_beats"], "review_watch": cnt["watch"], "review_skipped": bool(st["skipped"]),
            "review_changed": cnt["changed"]}


def facts_disk(d):
    """Facts for a video that is not open: the summary the last open view wrote (approximate until it is opened again). No state file = nothing decided yet (an older rendered video is not gated)."""
    p = os.path.join(d, STATE)
    try:
        with open(p, encoding="utf-8") as f:
            st = json.load(f)
        if not isinstance(st, dict):
            raise ValueError
    except FileNotFoundError:
        return {"review_gate": not rendered(d)}
    except (OSError, ValueError):
        return {"review_gate": True}
    sm = st.get("summary") or {}
    return {"review_gate": bool(st.get("era", True)) and not st.get("skipped"), "review_n": sm.get("n", 0), "review_approved": sm.get("approved", 0), "review_flags": sm.get("flags", 0), "review_blockers": sm.get("blockers", 0),
            "review_watch": bool(sm.get("watch")), "review_skipped": bool(st.get("skipped"))}
