"""YouTube upload text: credits from the rights record, chapter formatting and the checks YouTube enforces."""
import json


def _t(s):
    s = int(round(s))
    h, r = divmod(s, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def chapter_problems(chapters, duration=None):
    """YouTube chapters need: first at 0:00, at least 3, each at least 10 s long. Returns a list of plain-language problems."""
    out, cs = [], sorted(chapters, key=lambda c: c.at_s)
    if len(cs) < 3:
        out.append(f"YouTube needs at least 3 chapters (have {len(cs)})")
    if cs and cs[0].at_s != 0:
        out.append("first chapter must start at 0:00")
    for a, b in zip(cs, cs[1:]):
        if b.at_s - a.at_s < 10:
            out.append(f"chapter '{a.title}' is shorter than 10 s")
    if duration and cs and duration - cs[-1].at_s < 10:
        out.append(f"last chapter '{cs[-1].title}' starts at {_t(cs[-1].at_s)}, less than 10 s before the end ({_t(duration)})")
    if duration:
        out += [f"chapter '{c.title}' starts at {_t(c.at_s)}, after the end of the video ({_t(duration)})" for c in cs if c.at_s > duration]
    return out


def chapters_text(chapters):
    return "\n".join(f"{_t(c.at_s)} {c.title}" for c in sorted(chapters, key=lambda c: c.at_s))


AI_NOTE = "Some visuals are AI-generated."        # added to the description only when the video uses AI media


def credits_text(entries):
    """Credit lines for every image used. CC-BY needs its credit line; CC0 and public domain are listed anyway as a courtesy."""
    seen, lines = set(), []
    for e in entries:
        key = (e["source"], e["id"])
        if key in seen:
            continue
        seen.add(key)
        who = f" ({e['creator']})" if e.get("creator") else ""
        extra = f" {e['credit']}" if e.get("credit") else ""
        lines.append(f"- {e.get('title') or e['id']}{who}, {e['source']}, {e['licence']}.{extra} {e.get('page_url') or ''}".rstrip())
    music = [ln for ln, e in zip(lines, _firsts(entries)) if e["source"] == "Music"]
    imgs = [ln for ln, e in zip(lines, _firsts(entries)) if e["source"] != "Music"]
    parts = [("Images (cropped, zoomed and animated for this video; originals are unaltered at the links):\n" + "\n".join(imgs)) if imgs else "",
             ("Music:\n" + "\n".join(music)) if music else ""]
    return "\n\n".join(p for p in parts if p)


def _firsts(entries):
    """The entries credits_text keeps (first of each source+id), in the same order as its lines."""
    seen, out = set(), []
    for e in entries:
        if (e["source"], e["id"]) not in seen:
            seen.add((e["source"], e["id"]))
            out.append(e)
    return out


def assemble(pkg, entries, sources=(), duration=None, ai_note=False):
    """Final description = your text + chapters + sources + credits. Returns (description, problems)."""
    src = "Sources:\n" + "\n".join(f"- {x}" for x in sources) if sources else ""
    parts = [pkg.description.strip(), chapters_text(pkg.chapters) if pkg.chapters else "", src, AI_NOTE if ai_note else "", credits_text(entries)]
    desc = "\n\n".join(p for p in parts if p)
    problems = chapter_problems(pkg.chapters, duration) if pkg.chapters else []
    if len(desc) > 5000:
        problems.append(f"description is {len(desc)} characters, YouTube allows 5000")
    if len(pkg.title) > 100:
        problems.append("title is over 100 characters")
    return desc, problems


def rights_sheet_json(entries):
    return json.dumps(entries, indent=2, ensure_ascii=False)
