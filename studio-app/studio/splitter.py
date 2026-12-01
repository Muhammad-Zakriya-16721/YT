"""Script splitter. Rule: a missed split is harmless, a wrong cut is not. So it only cuts at sentence ends,
never inside quotes/abbreviations/dates, and long-block cuts are SUGGESTIONS the user confirms."""
import re

# Words that end with a period but do NOT end a sentence.
ABBR = {"mr","mrs","ms","dr","prof","sr","jr","st","mt","vs","etc","c","ca","no","nos","fig","vol","ch","pp","approx",
        "inc","ltd","co","gen","col","capt","lt","sgt","rev","hon","gov","sen","rep","cf","viz","ed","trans","p","pt","bk","sec","art","fl",
        "jan","feb","mar","apr","jun","jul","aug","sep","sept","oct","nov","dec","e.g","i.e","a.m","p.m","u.s","u.k"}
# Era markers: "100 B.C. Rome" is ambiguous, so we do not cut after them (missed split is harmless).
ERA = {"b.c","a.d","b.c.e","c.e"}
END = re.compile(r'([.!?]+|…)(["\'”’)\]]*)(\s+)')

def _last_word(s):
    m = re.search(r"([A-Za-z][A-Za-z.]*)$", s)
    return m.group(1).lower().rstrip(".") if m else ""

def sentence_ends(text):
    """Return offsets (index after the space) where a new sentence safely begins."""
    cuts = []
    for m in END.finditer(text):
        before, after = text[:m.start()], text[m.end():]
        punct = m.group(1)
        if not after:                      # end of text
            continue
        nxt = after[0]
        w = _last_word(before + ("." if punct.startswith(".") else ""))
        if punct.startswith(".") and not punct.startswith(".."):
            raw = re.search(r"([A-Za-z][A-Za-z.]*)$", before)
            if raw and raw.group(1).lower().rstrip(".") in ABBR: continue          # Dr. St. c. vs.
            if raw and raw.group(1).lower().rstrip(".") in ERA: continue           # B.C. A.D.
            if re.search(r"(^|[\s(])[A-Z]$", before): continue                       # initials: J. R. R.
            if re.search(r"\d$", before) and nxt.isdigit(): continue                 # 3. 5 (list/decimal break)
        if punct in ("...", "…", "..") and nxt.islower(): continue                   # trailing-off mid sentence
        if not (nxt.isupper() or nxt in "\"'“‘([" or nxt.isdigit()): continue        # next must look like a start
        if nxt.isdigit() and not punct.startswith(("!", "?")) and re.search(r"[A-Za-z]$", before) is None: continue
        # inside an open quote? count unmatched straight/curly quotes before the cut
        if before.count('"') % 2 == 1 or before.count("“") > before.count("”"): continue
        cuts.append(m.end())
    return cuts

def sentences(text):
    t = re.sub(r"\s+", " ", text.strip())
    cuts = sentence_ends(t); out, prev = [], 0
    for c in cuts: out.append(t[prev:c].strip()); prev = c
    out.append(t[prev:].strip())
    return [s for s in out if s]

def words(s): return len(s.split())

def blocks(text, mode="blank"):
    """User-defined paragraphs. mode 'blank' = blank lines are hard breaks (default); 'line' = every line."""
    text = text.replace("\r\n", "\n").strip()
    parts = re.split(r"\n\s*\n", text) if mode == "blank" else text.split("\n")
    return [re.sub(r"\s+", " ", p).strip() for p in parts if p.strip()]

def detect_mode(text):
    """Suggest 'line' when there are no blank lines but several lines (common when pasting from chat apps)."""
    t = text.replace("\r\n", "\n").strip()
    has_blank = bool(re.search(r"\n\s*\n", t)); lines = [l for l in t.split("\n") if l.strip()]
    return "line" if (not has_blank and len(lines) >= 3) else "blank"

def suggest_cuts(block, max_words=120):
    """Suggested split points (as sentence lists) for a block longer than max_words. Never applied automatically."""
    ss = sentences(block)
    if words(block) <= max_words: return None
    n_parts = -(-words(block) // max_words); target = words(block) / n_parts
    parts, cur, cw = [], [], 0
    for s in ss:
        if cur and cw + words(s) > max_words * 1.0 or (cur and cw >= target and cw + words(s) > target * 1.15):
            parts.append(" ".join(cur)); cur, cw = [], 0
        cur.append(s); cw += words(s)
    if cur: parts.append(" ".join(cur))
    return parts

def parse_script(text, mode=None, max_words=120):
    mode = mode or detect_mode(text)
    res = []
    for i, b in enumerate(blocks(text, mode), 1):
        sug = suggest_cuts(b, max_words)
        res.append({"n": i, "text": b, "words": words(b), "suggested_parts": sug,
                    "single_long_sentence": sug is not None and len(sentences(b)) == 1})
    return {"mode": mode, "paragraphs": res, "words": sum(p["words"] for p in res)}

def gen_parts(paragraph, max_chars=300):
    """Internal generation chunks: sentence-bound; a sentence longer than max_chars is cut at ; , : and flagged."""
    out, cur = [], ""
    for s in sentences(paragraph):
        if len(s) > max_chars:
            if cur: out.append((cur, False)); cur = ""
            pieces = re.split(r"(?<=[,;:])\s+", s); buf = ""
            for p in pieces:
                if buf and len(buf) + len(p) + 1 > max_chars: out.append((buf, True)); buf = p
                else: buf = f"{buf} {p}".strip()
            if buf: out.append((buf, True))
        elif cur and len(cur) + len(s) + 1 > max_chars: out.append((cur, False)); cur = s
        else: cur = f"{cur} {s}".strip()
    if cur: out.append((cur, False))
    return out
