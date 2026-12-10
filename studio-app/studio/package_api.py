"""Package step (v3-17, minimal scope): the YouTube text, the credits, the 5-item reminder checklist and one zip. Server side of static/package_page.js: one function, act(S, root, a).
Saved per video:  sections.json "package" (title, description, tags, chapters: spec.Package, validated)  +  <video>/package_state.json {"v":1,"checks":[5 bool],"sig":str,"done":bool}.
Done = all 5 reminders ticked AND the user pressed Mark done AND a title is saved AND no credit lacks a licence AND a FINAL video exists (MAIN-decided: with only a draft the zip is allowed, labelled DRAFT).
Ticks reset when what they cover changes (AI media, credits): sig = hash of those. Facts for steps.py come from files only (video_facts)."""
import hashlib
import json
import os
import re
import time
import zipfile

from . import backup, package as pk, spec, steps, store

FILE = "package_state.json"
CHECKLIST = ("Realistic AI-made pictures are labelled on screen.",
             "The voice is a cloned voice I am allowed to use.",
             "Imagined or disputed scenes are marked as such.",
             "I will choose the altered-content setting when I upload.",
             "The description credits every licence.")
FINALS = ("final.mp4", "final_vertical.mp4")
MIN_CHAPTER_S = 10


class PackageError(ValueError):
    pass


def _path(d):
    return os.path.join(d, FILE)


def read_state(d):
    try:
        with open(_path(d), encoding="utf-8") as fh:
            r = json.load(fh)
    except (OSError, ValueError):
        r = {}
    checks = r.get("checks") if isinstance(r.get("checks"), list) else []
    checks = [bool(x) for x in checks[:len(CHECKLIST)]] + [False] * (len(CHECKLIST) - len(checks[:len(CHECKLIST)]))
    return {"checks": checks, "sig": r.get("sig") or "", "done": bool(r.get("done"))}


def _write_state(S, st):
    store.atomic_write_json(_path(S.dir), {"v": 1, **st})
    S._enq(FILE)


def video_facts(d):
    """Facts for steps.py from files only."""
    st = read_state(d)
    secs = {}
    try:
        with open(os.path.join(d, "sections.json"), encoding="utf-8") as fh:
            secs = json.load(fh)
    except (OSError, ValueError):
        pass
    t = ((secs.get("package") or {}).get("title") or "").strip() if isinstance(secs, dict) else ""
    return {"package_done": st["done"] and all(st["checks"]), "package_n": sum(st["checks"]), "package_title": bool(t), "package_final": any(os.path.exists(os.path.join(d, n)) for n in FINALS)}


def _sig(S):
    """What the ticks cover: whether AI media is used, and which credits exist (source, id, licence)."""
    now = time.time()
    c = getattr(S, "_pk_sig", None)
    if c and c[0] == S.dir and now - c[1] < 4:
        return c[2]
    try:
        ents = sorted((e["source"], e["id"], e.get("licence") or "") for e in S.credit_entries())
        ai = bool(S.uses_ai_media())
    except Exception:
        ents, ai = [], False
    sig = hashlib.sha1(json.dumps([ai, ents]).encode()).hexdigest()[:16]
    S._pk_sig = (S.dir, now, sig)
    return sig


def fresh_state(S):
    """The stored state, with the ticks reset when AI media or credits changed since they were ticked. Returns (state, reset_note)."""
    st = read_state(S.dir)
    if not any(st["checks"]) and not st["done"]:
        return st, ""
    sig = _sig(S)
    if st["sig"] and st["sig"] != sig:
        st = {"checks": [False] * len(CHECKLIST), "sig": sig, "done": False}
        _write_state(S, st)
        return st, "Your ticks were cleared because the pictures, AI use or credits changed. Check them again."
    return st, ""


def facts_open(S):
    if not S.dir:
        return {}
    fresh_state(S)
    return video_facts(S.dir)


# ------------------------------------------------------------------ text helpers
def _t(s):
    return pk._t(s)


_CH = re.compile(r"^\s*(?:(\d+):)?(\d{1,2}):(\d{2})\s+(.+?)\s*$")


def parse_chapters(text):
    """'0:00 Title' lines -> [{at_s, title}]. A line that does not start with a time is an error the user can read."""
    out = []
    for n, line in enumerate((text or "").splitlines(), 1):
        if not line.strip():
            continue
        m = _CH.match(line)
        if not m:
            raise PackageError(f"Chapter line {n} must look like '0:00 Title' (got '{line.strip()[:40]}').")
        h, mi, s, title = int(m.group(1) or 0), int(m.group(2)), int(m.group(3)), m.group(4)
        if s > 59 or (m.group(1) and mi > 59):
            raise PackageError(f"Chapter line {n}: minutes and seconds go up to 59.")
        out.append({"at_s": h * 3600 + mi * 60 + s, "title": title[:100]})
    return out


def _words_title(text, n=7):
    first = re.split(r"(?<=[.!?])\s+", " ".join((text or "").split()), 1)[0]
    w = first.rstrip(".!?,;: ").split()
    t = " ".join(w[:n]) + ("…" if len(w) > n else "")
    return (t[:1].upper() + t[1:])[:100] or "Part"


def build_chapters(spans, paras):
    """One chapter per paragraph, but a chapter must last 10 s: shorter paragraphs are merged into the one before. Fewer than 3 chapters possible -> [] (the page offers 'no chapters')."""
    out = []
    for sp in spans:
        i = sp["index"]
        start = float(sp["start"])
        if not out:
            out.append({"at_s": 0, "title": _words_title(paras[i]["text"])})
            continue
        if start - out[-1]["at_s"] >= MIN_CHAPTER_S:
            out.append({"at_s": int(round(start)), "title": _words_title(paras[i]["text"])})
    total = float(spans[-1]["end"]) if spans else 0
    if out and total - out[-1]["at_s"] < MIN_CHAPTER_S and len(out) > 1:
        out.pop()
    return out if len(out) >= 3 else []


def suggestion(S):
    """Local suggestion from the script (no AI): title = the video title, description = the first sentences of paragraph 1, chapters from the paragraph times."""
    paras = S.project["paragraphs"]
    first = " ".join((paras[0]["text"] if paras else "").split())
    desc = first if len(first) <= 400 else (first[:400].rsplit(" ", 1)[0] + "…")
    try:
        ch = build_chapters(S._spans(), paras)
    except Exception:
        ch = []
    return {"title": (S.project.get("title") or "")[:100], "description": desc, "tags": [], "chapters": ch}


# ------------------------------------------------------------------ state
def _current(S):
    """The saved package, else the suggestion (not saved until the user edits or presses Fill)."""
    m = S.sections.get("package")
    if m:
        return m.model_dump(), True
    return suggestion(S), False


def _credits(S):
    rows, seen, groups = [], set(), {}
    for e in S.credit_entries():
        k = (e["source"], e["id"])
        if k in seen:
            continue
        seen.add(k)
        g = groups.setdefault((e["source"] or "Other", (e.get("licence") or "").strip()), {"source": e["source"] or "Other", "licence": (e.get("licence") or "").strip(), "n": 0})
        g["n"] += 1
    for g in groups.values():
        g["missing"] = not g["licence"]
        rows.append(g)
    return sorted(rows, key=lambda r: (r["missing"] is False, r["source"]))


def _video(d):
    for n in FINALS:
        if os.path.exists(os.path.join(d, n)):
            return {"kind": "final", "name": n}
    for n in steps.RENDER_FILES:
        if n.startswith("draft") and os.path.exists(os.path.join(d, n)):
            return {"kind": "draft", "name": n}
    return None


def _need(S):
    if not S.dir:
        raise PackageError("Open or create a video first.")


def state(S):
    if not S.dir:
        return {"ok": True, "open": False}
    st, note = fresh_state(S)
    data, saved = _current(S)
    spans = S._spans()
    dur = (spans[-1]["end"] + S.get("render").outro_s) if spans else None
    cs = [spec.Chapter(**c) for c in data["chapters"]]
    pkg = spec.Package(title=data["title"] or "x", description=data["description"], tags=data["tags"], chapters=cs)
    sc = S.sections.get("script")
    desc, problems = pk.assemble(pkg, S.credit_entries(), sc.sources if sc else (), dur, ai_note=S.uses_ai_media())
    if not data["title"]:
        problems.insert(0, "title is empty")
    credits = _credits(S)
    vid = _video(S.dir)
    why = done_blockers(S, st, data, credits, vid)
    return {"ok": True, "open": True, "saved": saved, "title": data["title"], "description": data["description"], "tags": ", ".join(data["tags"]),
            "chapters": "\n".join(f"{_t(c['at_s'])} {c['title']}" for c in sorted(data["chapters"], key=lambda c: c["at_s"])), "desc_final": desc, "desc_len": len(desc), "problems": problems,
            "credits": credits, "credit_total": sum(g["n"] for g in credits), "ai": bool(S.uses_ai_media()), "video": vid, "srt": os.path.exists(os.path.join(S.dir, "subtitles.srt")),
            "checklist": [{"text": t, "on": st["checks"][i]} for i, t in enumerate(CHECKLIST)], "done": st["done"] and all(st["checks"]), "blockers": why, "reset_note": note,
            "can_have_chapters": bool(spans), "duration": dur}


def done_blockers(S, st, data, credits, vid):
    out = []
    n = sum(st["checks"])
    if n < len(CHECKLIST):
        out.append(f"Tick the {len(CHECKLIST) - n} reminder{'s' if len(CHECKLIST) - n != 1 else ''} still open")
    if not (data.get("title") or "").strip() or not S.sections.get("package"):
        out.append("Save a title")
    miss = [g for g in credits if g["missing"]]
    if miss:
        out.append(f"Give a licence to {sum(g['n'] for g in miss)} file{'s' if sum(g['n'] for g in miss) != 1 else ''} ({', '.join(g['source'] for g in miss)})")
    if not vid or vid["kind"] != "final":
        out.append("Render a final video" if not vid else "Only a draft exists: render a final video")
    return out


# ------------------------------------------------------------------ writes
def save(S, a):
    """Saves what the user typed. Everything is validated by spec.Package before anything is stored."""
    _need(S)
    data, _ = _current(S)
    title = a.get("title", data["title"])
    desc = a.get("description", data["description"])
    tags = a.get("tags", ", ".join(data["tags"]))
    chapters = parse_chapters(a["chapters"]) if "chapters" in a else data["chapters"]
    tag_list = [t.strip() for t in (tags if isinstance(tags, str) else ",".join(tags)).split(",") if t.strip()]
    try:
        m = spec.validate("package", {"title": title, "description": desc, "tags": tag_list, "chapters": chapters})
    except spec.SpecError as e:
        msgs = getattr(e, "errors", None) or []
        raise PackageError("Not saved: " + ("; ".join((f"{str(x[0]).split('.')[-1]}: " if str(x[0]).count(".") <= 1 and x[0] else "") + re.sub(r"^Value error, ", "", str(x[1])) if isinstance(x, (tuple, list)) else str(x) for x in msgs) or str(e)))
    S.set_section("package", m)
    return {"ok": True}


def fill(S):
    _need(S)
    g = suggestion(S)
    m = spec.validate("package", g) if g["title"] else None
    if not m:
        raise PackageError("The video has no title yet. Type one first.")
    S.set_section("package", m)
    return {"ok": True, "chapters_n": len(g["chapters"])}


def set_check(S, i, on):
    _need(S)
    st, _ = fresh_state(S)
    if not isinstance(i, int) or not 0 <= i < len(CHECKLIST):
        raise PackageError("That reminder does not exist.")
    st["checks"][i] = bool(on)
    st["sig"] = _sig(S)
    if not all(st["checks"]):
        st["done"] = False
    _write_state(S, st)
    return {"ok": True}


def set_done(S, on):
    _need(S)
    st, _ = fresh_state(S)
    if on:
        data, _s = _current(S)
        why = done_blockers(S, st, data, _credits(S), _video(S.dir))
        if why:
            raise PackageError("Not done yet: " + "; ".join(why) + ".")
        st["done"], st["sig"] = True, _sig(S)
    else:
        st["done"] = False
    _write_state(S, st)
    return {"ok": True}


def paste(S, text):
    _need(S)
    try:
        out = S.apply_paste(text or "", "package", True)
    except (spec.SpecError, ValueError) as e:
        raise PackageError("Not applied: " + str(e)[:300])
    return {"ok": True, "applied": out}


def make_zip(S, root, a):
    """ONE zip: description.txt (with chapters and credits), title.txt, tags.txt, chapters.txt, rights_sheet.json, subtitles.srt when it exists, and the video (named *_DRAFT.mp4 when only a draft exists).
    Written to a .part file and renamed; the previous package zip of this video is removed (latest only)."""
    _need(S)
    stt = state(S)
    if not S.sections.get("package"):
        raise PackageError("Save the title and description first (press Fill from script, or type them).")
    vid = stt["video"]
    d = S.dir
    base = store.slug(S.project["folder"]) or "video"
    exp = backup.export_dir(root)
    os.makedirs(exp, exist_ok=True)
    for old in os.listdir(exp):
        if old.startswith(base + "-package-") and old.endswith(".zip"):
            try:
                os.remove(os.path.join(exp, old))
            except OSError:
                pass
    out = os.path.join(exp, f"{base}-package-{time.strftime('%Y%m%d-%H%M%S')}.zip")
    tmp = out + ".part"
    m = S.sections["package"]
    names = []
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            def put(n, s):
                z.writestr(n, s)
                names.append(n)
            put("title.txt", m.title + "\n")
            put("description.txt", stt["desc_final"] + "\n")
            put("chapters.txt", (stt["chapters"] + "\n") if stt["chapters"] else "")
            put("tags.txt", ", ".join(m.tags) + "\n")
            put("rights_sheet.json", pk.rights_sheet_json(S.credit_entries()))
            if stt["srt"]:
                z.write(os.path.join(d, "subtitles.srt"), "subtitles.srt")
                names.append("subtitles.srt")
            if vid:
                nm = vid["name"] if vid["kind"] == "final" else vid["name"].replace("draft", "video_DRAFT")
                z.write(os.path.join(d, vid["name"]), nm)                  # streamed from disk, never read into memory
                names.append(nm)
            else:
                put("README.txt", "No video file yet: render one on the Render step, then build this package again.\n")
        os.replace(tmp, out)
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise PackageError(f"The zip could not be written ({e.strerror or e}). Free some disk space and try again.")
    return {"ok": True, "file": out, "name": os.path.basename(out), "bytes": os.path.getsize(out), "files": names, "draft": bool(vid and vid["kind"] == "draft"), "no_video": not vid}


def act(S, root, a):
    op = (a or {}).get("op")
    try:
        if op == "pk_state":
            return state(S)
        if op == "pk_save":
            save(S, a)
        elif op == "pk_fill":
            r = fill(S)
            return {**r, **state(S)}
        elif op == "pk_check":
            set_check(S, a.get("i"), a.get("on"))
        elif op == "pk_done":
            set_done(S, a.get("on"))
        elif op == "pk_paste":
            r = paste(S, a.get("text"))
            return {**r, **state(S)}
        elif op == "pk_instructions":
            return {"ok": True, "text": S.docs("package")}
        elif op == "pk_zip":
            return make_zip(S, root, a)
        else:
            return {"ok": False, "error": "Unknown action."}
        return {**state(S), "ok": True}
    except PackageError as e:
        return {"ok": False, "error": str(e)}
    except (ValueError, OSError) as e:
        return {"ok": False, "error": str(e)}
