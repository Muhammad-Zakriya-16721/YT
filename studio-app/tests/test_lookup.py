import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio.lookup import *

NEB = "'''Nebuchadnezzar II''' ({{IPAc-en|ˌ|n|ɛ|b|j|ʊ|k|ə|d|ˈ|n|ɛ|z|ər}}; ...) was king of Babylon."
CICERO = "'''Marcus Tullius Cicero''' ({{IPAc-en|ˈ|t|ʌ|l|i}} 'Tully'; {{IPAc-en|ˈ|s|ɪ|s|ər|oʊ}}; 106 BC) was a Roman statesman."
DISAMBIG = "'''Pompeii''' may refer to:\n* {{disambiguation}}\n{{IPAc-en|ˈ|k|ɪ|s}}"
WIKT = "==English==\n===Pronunciation===\n* {{IPA|en|/pɒmˈpeɪ.i/}}\n===Proper noun==="
RFP = "==English==\n===Pronunciation===\n{{rfp|en}}\n===Proper noun==="
PAGES = {("en.wikipedia.org", "Nebuchadnezzar"): NEB, ("en.wikipedia.org", "Cicero"): CICERO, ("en.wikipedia.org", "Pompeii"): DISAMBIG,
         ("en.wiktionary.org", "Pompeii"): WIKT, ("en.wiktionary.org", "Ferghana"): RFP}
calls = []
def fetch(host, title): calls.append((host, title)); return PAGES.get((host, title))
CMU = {w: ["X"] for w in "rome rode silk and the zhang qian oases romans kingdom babylon".split()}

# plausibility: right name passes, the "Tully" trap fails, wrong first sound fails
assert plausible("Nebuchadnezzar", "{N EH2 B Y UH0 K AH0 D N EH1 Z ER0}") and plausible("Cicero", "{S IH1 S ER0 OW2}")
assert not plausible("Cicero", "{T AH1 L IY0}") and not plausible("Ferghana", "{K AE1 T}")
# resolve: a good Wikipedia hit; the Cicero page picks the SECOND template; disambiguation falls through to Wiktionary; rfp -> none
r = resolve("Nebuchadnezzar", fetch, CMU); assert r["status"] == "auto" and r["source"] == "wikipedia" and r["braces"].startswith("{N EH2 B"), r
r = resolve("Cicero", fetch, CMU); assert r["status"] == "auto" and "S IH1 S" in r["braces"], r
r = resolve("Pompeii", fetch, CMU); assert r["status"] == "auto" and r["source"] == "wiktionary" and r["braces"] == "{P AA0 M P EY1 IY0}", r
assert resolve("Ferghana", fetch, CMU)["status"] == "none"
assert resolve("Romans", fetch, CMU) == {"status": "known"} and resolve("Rome", fetch, CMU) == {"status": "known"}
# offline: unavailable, and it is not cached as 'none'
def offline(host, title): raise OSError("no network")
assert resolve("Xanadu", offline, CMU)["status"] == "unavailable"
# candidate words
assert candidate_words("Zhang Qian rode to Ferghana. The Romans saw Nebuchadnezzar's silk.", CMU) == ["Ferghana", "Nebuchadnezzar's" ] or candidate_words("Zhang Qian rode to Ferghana. The Romans saw Nebuchadnezzar's silk.", CMU)[0] == "Ferghana"
# auto_pronunciations: caches, never overwrites user entries, skips offline words, retries 'none' only after 30 days
cache, t = {}, [1000.0]
now = lambda: t[0]
out = auto_pronunciations("Nebuchadnezzar fell. Cicero spoke. Ferghana waited.", CMU, fetch, cache, user={"Cicero": "Sis-er-oh"}, now=now)
assert set(out) == {"Nebuchadnezzar"} and cache["ferghana"]["status"] == "none" and "cicero" not in cache, (out, cache)
n = len(calls); auto_pronunciations("Nebuchadnezzar fell. Ferghana waited.", CMU, fetch, cache, now=now); assert len(calls) == n, "cached: no new requests"
t[0] += 31 * 86400; auto_pronunciations("Ferghana waited.", CMU, fetch, cache, now=now); assert len(calls) > n, "'none' is retried after 30 days"
c2 = {}; assert auto_pronunciations("Xanadu rose.", CMU, offline, c2, now=now) == {} and c2 == {}, "offline results are not cached"
# batching: one request per host for many words, same answers as one-by-one
class Many:
    def __init__(self): self.calls = []
    def __call__(self, host, title): return PAGES.get((host, title))
    def many(self, host, titles): self.calls.append((host, list(titles))); return {t: PAGES.get((host, t)) for t in titles}
mf = Many(); c3 = {}
out = auto_pronunciations("Nebuchadnezzar fell. Cicero spoke. Ferghana waited. Pompeii burned.", CMU, mf, c3, now=now)
assert len(mf.calls) == 2 and mf.calls[0][0] == "en.wikipedia.org" and set(out) == {"Nebuchadnezzar", "Cicero", "Pompeii"}, (mf.calls, out)
assert c3["ferghana"]["status"] == "none" and c3["pompeii"]["source"] == "wiktionary"
class BrokenMany(Many):
    def many(self, host, titles): raise OSError("down")
assert auto_pronunciations("Xanadu rose.", CMU, BrokenMany(), {}, now=now) == {}
print("lookup tests passed")
