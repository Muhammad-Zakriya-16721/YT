"""Text preparation for narration: pause markers, pronunciation list, spoken numbers and years.

Why this exists: VoxCPM's official docs say phoneme input needs text normalization turned OFF, so numbers
must be expanded here, before the text reaches the model. The same expansion feeds the subtitle aligner:
each display word keeps the spoken words it was turned into, so subtitles show "476" while timing comes
from "four hundred seventy six".

Design rule: never guess silently. Defaults are plain data (DEFAULT_PRONUNCIATIONS) the user can see and edit.
"""
import re
import unicodedata
from dataclasses import dataclass, field

from .pronounce import ipa_to_arpabet

_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
         "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def _below_1000(n):
    if n < 20:
        return _ONES[n]
    if n < 100:
        t, o = divmod(n, 10)
        return _TENS[t] + ("-" + _ONES[o] if o else "")
    h, r = divmod(n, 100)
    return _ONES[h] + " hundred" + (" " + _below_1000(r) if r else "")


def int_to_words(n):
    """0 .. 999,999,999,999 in plain English, no 'and' (American style)."""
    if n < 0:
        return "minus " + int_to_words(-n)
    if n >= 10 ** 12:                                     # IDs and huge figures: digit by digit, never crash
        return _digits_words(str(n))
    if n < 1000:
        return _below_1000(n)
    parts = []
    for div, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")):
        if n >= div:
            q, n = divmod(n, div)
            parts.append(_below_1000(q) + " " + name)
    if n:
        parts.append(_below_1000(n))
    return " ".join(parts)


def year_to_words(n):
    """Years as people say them: 1066 -> 'ten sixty-six', 1900 -> 'nineteen hundred', 2005 -> 'two thousand five'."""
    if 1001 <= n <= 1999 or 2010 <= n <= 2099:
        hi, lo = divmod(n, 100)
        if lo == 0:
            return _below_1000(hi) + " hundred"
        if lo < 10:
            return _below_1000(hi) + " oh " + _ONES[lo]
        return _below_1000(hi) + " " + _below_1000(lo)
    if 101 <= n <= 999 and n % 100:                       # 476 -> "four seventy-six", 105 -> "one oh five"
        hi, lo = divmod(n, 100)
        return _ONES[hi] + (" oh " + _ONES[lo] if lo < 10 else " " + _below_1000(lo))
    return int_to_words(n)


_IRREGULAR = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth",
              "twelve": "twelfth"}


def ordinal_to_words(n):
    words = int_to_words(n)
    m = re.search(r"([ -])([^ -]+)$", words)
    head, last = (words[:m.end(1)], m.group(2)) if m else ("", words)
    if last in _IRREGULAR:
        last = _IRREGULAR[last]
    elif last.endswith("y"):
        last = last[:-1] + "ieth"
    else:
        last += "th"
    return head + last


ERA_TOKENS = {"BCE", "CE", "BC", "AD", "B.C.", "A.D.", "B.C.E.", "C.E."}
YEAR_CONTEXT_BEFORE = {"in", "by", "until", "since", "around", "year", "circa", "c.", "ca.", "from", "of", "after", "before"}
QUANTITY_NOUNS = {"men", "soldiers", "people", "years", "miles", "kilometers", "km", "dollars", "troops", "ships", "coins",
                  "horses", "camels", "warriors", "citizens", "deaths", "casualties", "tons", "pounds", "feet", "meters",
                  "slaves", "days", "months", "hours", "times", "votes", "acres", "barrels"}

# Visible, editable defaults. Keys match a whole written token (exact), or the token without surrounding punctuation.
DEFAULT_PRONUNCIATIONS = {
    "BCE": "B C E", "CE": "C E", "BC": "B C", "AD": "A D",
    "B.C.": "B C", "A.D.": "A D", "B.C.E.": "B C E", "C.E.": "C E",
    "c.": "circa", "ca.": "circa", "St.": "Saint", "Mt.": "Mount", "Dr.": "Doctor", "Mr.": "Mister",
    "Mrs.": "Missus", "Jr.": "Junior", "vs.": "versus", "&": "and", "e.g.": "for example", "i.e.": "that is",
    "etc.": "et cetera",
}

_PHONEME = re.compile(r"\{[^{}]*\}")
MAX_PAUSE = 60.0                                      # seconds; a typo like [pause 99999s] must not allocate gigabytes of silence
_NUM = r"(?:\d+(?:\.\d+)?|\.\d+)"
_PAUSE = re.compile(r"\[\s*pause\s+(" + _NUM + r")\s*s?\s*\]", re.I)
_LEAD = re.compile(r"^([\"'“‘(\[]*)")
_TRAIL = re.compile(r"([.,;:!?…\"'”’)\]]*)$")


@dataclass
class Token:
    display: str                 # what subtitles show
    tts: str                     # what the model is given (punctuation kept for prosody)
    align: list = field(default_factory=list)   # lowercase words used to align timing (letters and apostrophes only)


@dataclass
class Part:
    tokens: list
    pause_after: float = 0.0     # seconds of silence the engine inserts after this part

    @property
    def tts_text(self):
        return " ".join(t.tts for t in self.tokens if t.tts)

    @property
    def align_words(self):
        return [w for t in self.tokens for w in t.align]


_FOLD = str.maketrans({"’": "'", "‘": "'", "Æ": "AE", "æ": "ae", "Œ": "OE", "œ": "oe", "ß": "ss", "Ø": "O", "ø": "o",
                       "Đ": "D", "đ": "d", "Ł": "L", "ł": "l"})


def fold(s):
    """ASCII letters for matching and alignment: Nāgārjuna -> Nagarjuna, Ægyptus -> AEgyptus, curly ' -> '."""
    return "".join(c for c in unicodedata.normalize("NFKD", s.translate(_FOLD)) if not unicodedata.combining(c))


def _clean_words(spoken):
    spoken = _PHONEME.sub(" ", spoken)
    spoken = spoken.replace("-", " ")
    return [w for w in re.sub(r"[^a-z' ]", " ", fold(spoken).lower()).split() if w]


def _digits_words(s):
    return " ".join(_ONES[int(c)] for c in s)


_ROMAN = re.compile(r"M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})")
_ROMAN_VAL = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
_NUMBERED = {"war", "vol", "volume", "chapter", "book", "part", "act", "phase", "section", "article"}   # "World War II" -> two


def _roman_to_int(r):
    v = [_ROMAN_VAL[c] for c in r]
    return sum(-x if i + 1 < len(v) and x < v[i + 1] else x for i, x in enumerate(v))


def _roman_phrase(core, prev):
    m = re.fullmatch(r"([IVXLCDM]+)('s|’s)?", core)
    if not m or not _ROMAN.fullmatch(m.group(1)):
        return None
    pc = _split_punct(prev)[1] if prev else ""
    n = _roman_to_int(m.group(1))
    if pc.lower().rstrip(".") in _NUMBERED:
        return int_to_words(n) + (m.group(2) or "")
    if len(m.group(1)) >= 2 and pc[:1].isupper() and pc != "I":             # Louis XIV, Henry VIII's, Pius XII
        return "the " + ordinal_to_words(n) + (m.group(2) or "")
    return None


def _number_phrase(core, nxt, prev):
    """Return a spoken phrase for a numeric token core, or None if it is not numeric."""
    r = _roman_phrase(core, prev)
    if r:
        return r
    m = re.fullmatch(r"(\d+|\d{1,3}(?:,\d{3})+)((?:-[A-Za-z]+)+)", core)         # 5-year, 1,000-year, 21-year-old
    if m:
        return int_to_words(int(m.group(1).replace(",", ""))) + m.group(2)
    m = re.fullmatch(r"(\d+)[–-](\d+)", core)
    if m:
        a, b = m.group(1), m.group(2)
        pa, pb = _number_phrase(a, nxt, prev), _number_phrase(b, nxt, prev)
        if pa and pb:
            return f"{pa} to {pb}"
    if re.fullmatch(r"\d{1,3}(,\d{3})+", core):
        return int_to_words(int(core.replace(",", "")))
    m = re.fullmatch(r"(\d+)(st|nd|rd|th)(-[A-Za-z]+)?", core, re.I)      # 5th, 5th-century
    if m:
        return ordinal_to_words(int(m.group(1))) + (m.group(3) or "")
    m = re.fullmatch(r"(\d{3,4})s", core)                                   # 1990s, 1600s, 480s
    if m:
        n = int(m.group(1))
        hi, lo = divmod(n, 100)
        if lo == 0:
            return (_below_1000(hi) + " hundreds") if n != 2000 else "two thousands"
        base = _below_1000(hi) if len(m.group(1)) == 4 else _ONES[hi]
        return base + " " + _TENS[lo // 10][:-1] + "ies"

    m = re.fullmatch(r"(\d+)\.(\d+)", core)
    if m:
        return f"{int_to_words(int(m.group(1)))} point {_digits_words(m.group(2))}"
    m = re.fullmatch(r"(\d+)%", core)
    if m:
        return int_to_words(int(m.group(1))) + " percent"
    m = re.fullmatch(r"\$(\d+(?:,\d{3})*)", core)
    if m:
        n = int(m.group(1).replace(",", ""))
        return int_to_words(n) + (" dollar" if n == 1 else " dollars")
    if re.fullmatch(r"\d+", core):
        n = int(core)
        nxt_core = (nxt or "").lower().strip(".,;:!?")
        year_like = len(core) == 4 and (1000 <= n <= 1999 or 2000 <= n <= 2099)
        era_next = (nxt or "").strip(".,;:!?") in ERA_TOKENS or (nxt or "") in ERA_TOKENS
        if year_like and nxt_core not in QUANTITY_NOUNS:
            return year_to_words(n)
        if (era_next or (prev or "").lower() in YEAR_CONTEXT_BEFORE) and nxt_core not in QUANTITY_NOUNS:
            return year_to_words(n)
        return int_to_words(n)
    return None


def _split_punct(raw):
    lead = _LEAD.match(raw).group(1)
    rest = raw[len(lead):]
    trail = _TRAIL.search(rest).group(1)
    core = rest[:len(rest) - len(trail)] if trail else rest
    return lead, core, trail


def _entry_tokens(key):
    return key.split()


def prepare_text(text, pronunciations=None):
    """One block of text (no pause markers) -> list[Token]."""
    plist = dict(DEFAULT_PRONUNCIATIONS)
    plist.update(pronunciations or {})
    multi = sorted((k for k in plist if " " in k), key=lambda k: -len(k.split()))
    text = re.sub(r"(?<=\d)—(?=\d)", "–", text)                 # 500—450 -> range
    text = re.sub(r"(?<=\w)—(?=\w)", " — ", text)               # Rome—476—fell: dashes separate words
    raws = text.split()
    out, i = [], 0
    while i < len(raws):
        # multi-word entries first (e.g. "Zhang Qian")
        hit = None
        for k in multi:
            kt = _entry_tokens(k)
            cores = [_split_punct(r)[1] for r in raws[i:i + len(kt)]]
            if len(cores) == len(kt) and cores == kt:
                hit = (k, len(kt))
                break
        if hit:
            k, n = hit
            lead = _split_punct(raws[i])[0]
            trail = _split_punct(raws[i + n - 1])[2]
            display = " ".join(raws[i:i + n])
            spoken, al = _spoken(plist[k], display)
            out.append(Token(display, lead + spoken + trail, al))
            i += n
            continue
        raw = raws[i]
        nxt = raws[i + 1] if i + 1 < len(raws) else None
        prev = raws[i - 1] if i else None
        lead, core, trail = _split_punct(raw)
        if raw in plist:                                     # exact raw token, e.g. "c." or "St."
            spoken, al = _spoken(_abbr(raw, plist, prev, nxt), raw)
            out.append(Token(raw, spoken, al))
        elif core in plist:
            spoken, al = _spoken(plist[core], core)
            out.append(Token(raw, lead + spoken + trail, al))
        elif core and trail.startswith(".") and core + "." in plist:      # "(c. 500)", "etc.),", "St.,"
            spoken, al = _spoken(_abbr(core + ".", plist, prev, nxt), core + ".")
            out.append(Token(raw, lead + spoken + trail[1:], al))
        else:
            phrase = _number_phrase(core, nxt, prev) if core else None
            if phrase is not None:
                out.append(Token(raw, lead + phrase + trail, _clean_words(phrase)))
            else:
                out.append(Token(raw, raw, _clean_words(core)))
        i += 1
    return out


def _abbr(key, plist, prev, nxt):
    """Dictionary value for an abbreviation. "St." is Saint before a name but Street after one ("Fleet St.")."""
    v = plist[key]
    if key == "St." and v == "Saint" and prev and nxt is None or key == "St." and v == "Saint" and prev and not nxt[:1].isupper():
        p = prev.strip("\"'“‘([")
        if p[:1].isupper() and not re.search(r"[.!?…]$", p):
            return "Street"
    return v


def _spoken(spoken, display):
    """Pronunciation entry -> (text for the model, words to align on).
    /ipa/ is converted to CMUdict-style phonemes in braces (the documented mechanism; tested to sound right).
    If the IPA has a symbol the converter does not know, the bare IPA is sent instead (also tested to sound right).
    Phonemes carry no letters, so alignment uses the written word."""
    m = re.fullmatch(r"/([^/]+)/", spoken.strip())
    if m:
        try:
            return ipa_to_arpabet(m.group(1)), _clean_words(display)
        except ValueError:
            return m.group(1).strip(), _clean_words(display)
    if _PHONEME.search(spoken):
        return spoken, _clean_words(display)
    return spoken, _clean_words(spoken)


def prepare_paragraph(text, pronunciations=None):
    """Paragraph -> list[Part]. [pause 0.8s] markers split the paragraph; the pause belongs to the preceding part."""
    parts, pos = [], 0
    pieces = []
    for m in _PAUSE.finditer(text):
        pieces.append((text[pos:m.start()], min(MAX_PAUSE, float(m.group(1)))))
        pos = m.end()
    pieces.append((text[pos:], 0.0))
    for chunk, pause in pieces:
        toks = prepare_text(chunk, pronunciations)
        if toks:
            parts.append(Part(toks, pause))
        elif parts:                                          # consecutive markers add up
            parts[-1].pause_after += pause
    return parts                                             # a leading marker is reported by lead_pause()


def lead_pause(text):
    m = re.match(r"\s*((?:\[\s*pause\s+" + _NUM + r"\s*s?\s*\]\s*)+)", text, re.I)
    return min(MAX_PAUSE, sum(float(x) for x in _PAUSE.findall(m.group(1)))) if m else 0.0
