"""IPA (from Wiktionary, Cambridge, etc.) -> CMUdict-style phonemes in braces, e.g. /ˈfɜːrɡənə/ -> {F ER1 G AH0 N AH0}.
American English set. Unknown symbols raise ValueError naming them, so nothing is guessed silently.
"""
import re

_V = {"ᵻ": "IH", "ᵿ": "UH", "ɐ": "AH", "ɜːr": "ER", "ɜr": "ER", "ɝ": "ER", "ɚ": "ER", "ɜː": "ER", "ɜ": "ER", "iː": "IY", "i": "IY", "ɪ": "IH", "eɪ": "EY", "e": "EH",
      "ɛ": "EH", "æ": "AE", "ɑː": "AA", "ɑ": "AA", "ɒ": "AA", "ɔː": "AO", "ɔ": "AO", "ʊ": "UH", "uː": "UW", "u": "UW", "ʌ": "AH",
      "ə": "AH", "aɪ": "AY", "aʊ": "AW", "ɔɪ": "OY", "oʊ": "OW", "əʊ": "OW", "o": "OW", "a": "AA"}
_C = {"tʃ": "CH", "dʒ": "JH", "p": "P", "b": "B", "t": "T", "d": "D", "k": "K", "ɡ": "G", "g": "G", "f": "F", "v": "V", "θ": "TH",
      "ð": "DH", "s": "S", "z": "Z", "ʃ": "SH", "ʒ": "ZH", "h": "HH", "m": "M", "n": "N", "ŋ": "NG", "l": "L", "ɫ": "L", "r": "R",
      "ɹ": "R", "j": "Y", "w": "W", "ɾ": "D", "x": "K", "χ": "K", "ç": "HH"}
_ALL = sorted(list(_V) + list(_C), key=len, reverse=True)
_IGNORE = set("/[]() .‿ʰːˑ|‖ʔ")                    # slashes, brackets, syllable dots, spaces, length/aspiration marks


def _simplify(ipa):
    """Dictionary IPA often lists alternatives and optional sounds: keep the first alternative, drop (optional) parts."""
    first = re.split(r"[,;]| or ", ipa.strip())[0]
    first = re.sub(r"\([^)]*\)", "", first).replace("'", "ˈ")
    return first


def ipa_to_arpabet(ipa):
    s, out, stress, i = _simplify(ipa), [], "0", 0
    while i < len(s):
        ch = s[i]
        if ch == "ˈ":
            stress = "1"; i += 1; continue
        if ch == "ˌ":
            stress = "2"; i += 1; continue
        hit = next((t for t in _ALL if s.startswith(t, i)), None)
        if hit:
            if hit in _V:
                out.append(_V[hit] + stress); stress = "0"
            else:
                out.append(_C[hit])
            i += len(hit); continue
        if ch in _IGNORE:
            i += 1; continue
        raise ValueError(f"unsupported IPA symbol {ch!r} (U+{ord(ch):04X}) in {ipa!r}")
    if not out:
        raise ValueError("no sounds found")
    return "{" + " ".join(out) + "}"
