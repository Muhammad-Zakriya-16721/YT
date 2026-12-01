"""Automatic pronunciations for names the speech model may mispronounce, so nobody has to audition every word.

Order for each candidate word (a candidate is a word CMUdict does not know, since the model already handles ordinary
and well-known words):
  1. English Wikipedia lead IPA ({{IPAc-en}} / {{IPA|en}}), skipping disambiguation pages
  2. English Wiktionary IPA
Each candidate pronunciation must (a) convert to CMUdict-style phonemes and (b) pass a letter-sound sanity check, because a
naive lookup can pick the wrong thing (the Cicero page lists the nickname "Tully" first). If nothing trustworthy is found,
the word is left alone (the model reads the spelling) and marked 'none', never guessed.
Network access is injected (fetch(host, title) -> wikitext or None) so tests run offline.
Measured 2026-11-29 on 31 history names CMUdict lacks: 17 had IPA online, 12 converted before the converter was extended.
"""
import json
import re
import time
import urllib.parse
import urllib.request

from .pronounce import ipa_to_arpabet

_LETTERS = {"P": "p", "B": "b", "T": "td", "D": "dt", "K": "kcqx", "G": "gj", "CH": "ctk", "JH": "jgd", "F": "fphv", "V": "vfw",
            "TH": "th", "DH": "th", "S": "scxz", "Z": "zsx", "SH": "scth", "ZH": "sgzj", "HH": "hxjk", "M": "mn", "N": "nm",
            "NG": "ng", "L": "l", "R": "r", "Y": "yiju", "W": "wuov"}
RETRY_DAYS = 30


def plausible(word, braces):
    """Can these sounds come from this spelling? Every consonant sound needs a letter that can make it (85%+)."""
    ph = [re.sub(r"\d", "", x) for x in braces.strip("{}").split()]
    w = re.sub(r"[^a-z]", "", word.lower())
    cons = [p for p in ph if p in _LETTERS]
    if not cons or not w:
        return False
    explained = sum(1 for p in cons if any(c in w for c in _LETTERS[p]))
    first = ph[0]
    first_ok = first not in _LETTERS or first in ("HH", "Y", "W") or w[0] in _LETTERS[first]
    return explained / len(cons) >= 0.85 and first_ok


def _is_disambiguation(text):
    return "{{disambiguation" in text[:3000].lower() or "{{disambig" in text[:3000].lower() or " may refer to" in text[:3000]


def wikipedia_candidates(text):
    if not text or _is_disambiguation(text):
        return []
    out = []
    for m in re.finditer(r"\{\{IPAc-en\|([^{}]*)\}\}", text[:8000]):
        parts = [p for p in m.group(1).split("|") if p and "=" not in p]
        ipa = "".join(parts).replace("_", "").replace(".", "").replace("-", "")
        if ipa:
            out.append(ipa)
    for m in re.finditer(r"\{\{IPA\|en\|([^{}]*)\}\}", text[:8000]):
        s = re.search(r"/([^/]+)/", m.group(1))
        if s:
            out.append(s.group(1))
    return out


def wiktionary_candidates(text):
    if not text or "==English==" not in text:
        return []
    eng = re.split(r"\n==[^=]", text.split("==English==")[1])[0]            # up to the next LANGUAGE heading, not sub-headings
    return [s.group(1) for m in re.finditer(r"\{\{IPA\|en\|([^}]*)\}\}", eng) for s in [re.search(r"/([^/]+)/", m.group(1))] if s]


def _first_good(word, candidates):
    for ipa in candidates:
        try:
            braces = ipa_to_arpabet(ipa)
        except ValueError:
            continue
        if plausible(word, braces):
            return ipa, braces
    return None


def resolve(word, fetch, cmu=None):
    """-> {"status": "known"|"auto"|"none"|"unavailable", "braces", "ipa", "source"}"""
    base = word.lower()
    if cmu is not None and (base in cmu or re.sub(r"('s|s|es)$", "", base) in cmu):
        return {"status": "known"}
    for host, title_fn, cands in (("en.wikipedia.org", str.capitalize, wikipedia_candidates), ("en.wiktionary.org", str.lower, wiktionary_candidates)):
        try:
            text = fetch(host, title_fn(word) if host.endswith("wikipedia.org") else word)
        except OSError:
            return {"status": "unavailable"}
        hit = _first_good(word, cands(text))
        if hit:
            return {"status": "auto", "ipa": hit[0], "braces": hit[1], "source": host.split(".")[1]}
    return {"status": "none"}


_TOKEN = re.compile(r"[A-Za-z][A-Za-z'’-]*")


def candidate_words(text, cmu, skip=()):
    """Words worth looking up: unknown to CMUdict (after stripping 's/s/es), at least 4 letters, not already handled."""
    seen, out = set(skip), []
    for m in _TOKEN.finditer(text):
        w = m.group(0).strip("'’-")
        k = w.lower()
        if len(w) < 4 or k in seen or w in seen:
            continue
        seen.add(k)
        if k in cmu or re.sub(r"(['’]s|s|es)$", "", k) in cmu or "-" in w:
            continue
        out.append(w)
    return out


def _fresh(e, now):
    return bool(e) and (e["status"] == "auto" or now() - e.get("when", 0) < RETRY_DAYS * 86400)


def auto_pronunciations(text, cmu, fetch, cache, user=None, now=time.time):
    """Resolve unknown words, using/refreshing `cache` (dict word -> entry). Returns {written_form: braces} for 'auto' words
    (user entries always win and are never overwritten)."""
    user = user or {}
    need = [w for w in candidate_words(text, cmu, skip=set(user)) if not _fresh(cache.get(w.lower()), now)]
    if need and hasattr(fetch, "many"):
        pre = {}
        try:
            for host, tf in (("en.wikipedia.org", str.capitalize), ("en.wiktionary.org", lambda x: x)):
                for t, body in fetch.many(host, sorted({tf(w) for w in need})).items():
                    pre[(host, t)] = body
        except OSError:
            pre = {}
        base_fetch = fetch
        fetch = lambda host, title: pre[(host, title)] if (host, title) in pre else base_fetch(host, title)
    for w in candidate_words(text, cmu, skip=set(user)):
        e = cache.get(w.lower())
        if not _fresh(e, now):
            r = resolve(w, fetch, cmu)
            if r["status"] == "unavailable":
                continue                                           # offline: try again next time, do not cache
            cache[w.lower()] = {**r, "when": now()}
    out = {}
    for w in candidate_words(text, cmu, skip=set(user)):
        e = cache.get(w.lower())
        if e and e["status"] == "auto":
            out[w] = e["braces"]
    return out


def load_cmudict(path):
    cmu = {}
    with open(path, encoding="latin-1") as f:
        for line in f:
            w, *ph = line.split()
            cmu.setdefault(re.sub(r"\(\d+\)$", "", w), ph)
    return cmu


def http_fetcher(delay=0.8, timeout=20, retries=3):
    """Real network fetch of an article's wikitext, paced politely. Rate-limit and server errors (429/5xx) are retried with
    waiting. Raises OSError when it still fails (the caller treats that as 'try later')."""
    import urllib.error
    last = {"t": 0.0}

    def fetch(host, title):
        q = urllib.parse.urlencode({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
                                    "titles": title, "redirects": 1, "format": "json", "formatversion": "2"})
        req = urllib.request.Request(f"https://{host}/w/api.php?{q}", headers={"User-Agent": "voice-studio-core/0.1 (personal narration tool)"})
        for attempt in range(retries + 1):
            wait = delay - (time.time() - last["t"])
            if wait > 0:
                time.sleep(wait)
            last["t"] = time.time()
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    page = json.load(r)["query"]["pages"][0]
                return None if page.get("missing") else page["revisions"][0]["slots"]["main"]["content"]
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                    time.sleep(float(e.headers.get("Retry-After") or 2 * (attempt + 1)))
                    continue
                raise
    def many(host, titles, chunk=20):
        out = {}
        for i in range(0, len(titles), chunk):
            part = titles[i:i + chunk]
            q = urllib.parse.urlencode({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
                                        "titles": "|".join(part), "redirects": 1, "format": "json", "formatversion": "2"})
            req = urllib.request.Request(f"https://{host}/w/api.php?{q}", headers={"User-Agent": "voice-studio-core/0.1 (personal narration tool)"})
            for attempt in range(retries + 1):
                wait = delay - (time.time() - last["t"])
                if wait > 0:
                    time.sleep(wait)
                last["t"] = time.time()
                try:
                    with urllib.request.urlopen(req, timeout=timeout) as r:
                        data = json.load(r)["query"]
                    break
                except urllib.error.HTTPError as e:
                    if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                        time.sleep(float(e.headers.get("Retry-After") or 2 * (attempt + 1)))
                        continue
                    raise
            moved = {m["from"]: m["to"] for m in data.get("normalized", [])}
            moved.update({m["from"]: m["to"] for m in data.get("redirects", [])})
            text = {pg["title"]: (None if pg.get("missing") else pg["revisions"][0]["slots"]["main"]["content"]) for pg in data["pages"]}
            for t in part:
                final = t
                for _ in range(3):
                    final = moved.get(final, final)
                out[t] = text.get(final)
        return out
    fetch.many = many
    return fetch
