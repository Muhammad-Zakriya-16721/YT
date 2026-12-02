"""BUG-8: candidate quality: re-rank by query words (before numbering), demote results that repeat across >= 3 beats, and show why in the viewer. Fake results only."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np
from studio import assets, finder, net, visuals_ctl as V
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime
from studio.visual import rank as R

def c(i, title, creator="", date="", source="wikimedia"): return {"source": source, "id": f"File:{i}.jpg", "url": f"https://upload.wikimedia.org/{i}.jpg", "page_url": f"https://commons.wikimedia.org/wiki/File:{i}.jpg",
                                                                  "title": title, "creator": creator, "date": date, "licence": "PD", "credit": "", "thumb": "https://x/t.jpg", "width": 2000, "height": 1300}
# ---- query words and matching
assert R.query_words(["Roman road construction", "the Appia antica", "Roman roads"]) == ["Roman", "road", "construction", "Appia", "antica"]       # stop words and plural repeats dropped
assert R.matches(c(1, "Surface and substrata layers of Roman road construction"), ["Roman", "road", "Appia"]) == ["Roman", "road"]
assert R.matches(c(2, "Statue of Aphrodite", creator="Roman school", date="1st c."), ["Roman", "road"]) == ["Roman"]                              # creator and date count
assert R.matches(c(3, "Roads of Rome"), ["road"]) == ["road"]                                                                                     # plural
# ---- rank: best first, ties keep the original (source interleave) order, fields added, input untouched
src = [c(1, "Aphrodite"), c(2, "Bottle"), c(3, "Roman road in Syria"), c(4, "Fragment of a Necklace"), c(5, "Appia antica road"), c(6, "Hadrian head")]
orig = json.dumps(src)
out = R.rank_candidates(src, ["Roman road", "Appia antica"])
assert [x["id"] for x in out] == ["File:5.jpg", "File:3.jpg", "File:1.jpg", "File:2.jpg", "File:4.jpg", "File:6.jpg"], [x["id"] for x in out]      # 5 matches road+Appia+antica (3), 3 matches Roman+road (2), the rest tie in order
assert out[0]["matches"] == ["road", "Appia", "antica"] and out[1]["matches"] == ["Roman", "road"] and out[2]["matches"] == [] and all(x["demoted"] is False for x in out) and json.dumps(src) == orig
assert [x["id"] for x in R.rank_candidates(src, [])] == [x["id"] for x in src]                                                                     # no query words: order untouched
# ---- finder.find ranks BEFORE numbering (the saved list is the numbered list)
assets.search = lambda q, sources, n=12, **k: (list(src), {"wikimedia": net.status_ok()})
found, st = finder.find([{"id": 1, "text": "t", "queries": ["Roman road", "Appia antica"]}], ["wikimedia"])
assert [x["id"] for x in found[1]][:2] == ["File:5.jpg", "File:3.jpg"], [x["id"] for x in found[1]]
# ---- demote repeats across >= 3 beats; picks are never reordered; 2 beats is not a repeat
junk = c(90, "Aphrodite statue"); once = c(91, "Bottle"); twice = c(92, "Head")
allc = {"1": [junk, c(11, "road a"), twice], "2": [junk, c(12, "road b"), once, twice], "3": [c(13, "road c"), junk], "4": [junk, c(14, "road d")]}
res = R.demote_repeats(allc, [1, 2, 3], pinned=[3])
assert sorted(res) == ["1", "2"] and [x["id"] for x in res["1"]] == ["File:11.jpg", "File:92.jpg", "File:90.jpg"] and res["1"][-1]["demoted"] is True and all(not x["demoted"] for x in res["1"][:-1]), res["1"]
assert [x["id"] for x in res["2"]] == ["File:12.jpg", "File:91.jpg", "File:92.jpg", "File:90.jpg"]                                                    # stable among the rest; the repeat is last
assert "3" not in res and "4" not in res                                                                                                            # pinned beat 3 and a beat not in this search keep their order
assert R.demote_repeats({"1": [junk], "2": [junk]}, [1, 2]) == {}                                                                                   # only 2 beats: nothing is a repeat
assert R.demote_repeats(res | {"3": allc["3"], "4": allc["4"]}, [1, 2]) == {}                                                                       # idempotent

# ---- job: after the search the repeats are at the end, numbers are stable afterwards, the viewer says why
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
def aligner(path, ws): return [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
HERE = os.path.dirname(os.path.abspath(__file__))
S = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)); S.new_video("History", 1, "V1", json.load(open(os.path.join(HERE, "..", "demo", "demo_script.json")))["data"]["paragraphs"], "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
bs = S.beats(); I = [b.id for b in bs]
def fake_find(todo, sources, get=None, **k):
    b = todo[0]; lst = [junk, c(b["id"] * 10 + 1, f"Roman road {b['id']}"), c(b["id"] * 10 + 2, "Other")]
    return {b["id"]: R.rank_candidates(lst, b["queries"])}, {"wikimedia": net.status_ok()}
sheet_calls = []
def fake_sheet(b, cl, path, get=None, **k): sheet_calls.append((b["id"], [x["id"] for x in cl])); os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "wb").write(b"png")
finder.find = fake_find; finder.contact_sheet = fake_sheet
V.apply_plan(S, json.dumps({"beats": [{"beat": b.id, "sha": b.sha, "show": "picture", "queries": ["Roman road"]} for b in bs]}))
S.start_search(); S._sjob.join()
cands = json.load(open(os.path.join(S.dir, "visual", "candidates.json")))
for i in I: assert cands[str(i)][-1]["id"] == junk["id"] and cands[str(i)][-1]["demoted"] is True and cands[str(i)][0]["matches"] == ["Roman", "road"], (i, [x["id"] for x in cands[str(i)]])
assert all(ids[-1] == junk["id"] for _, ids in sheet_calls) and len(sheet_calls) == len(I), sheet_calls          # every sheet was built AFTER the repeats were demoted: its numbers are the final ones
before = json.dumps(cands, sort_keys=True); S.start_search(only_missing=True); S._sjob.join()
assert json.dumps(json.load(open(os.path.join(S.dir, "visual", "candidates.json"))), sort_keys=True) == before, "numbers must not move after the search"
sheet, rows, head, err = V.viewer(S, I[0])
assert V.CAND_HEADERS[6] == "Why shown" and rows[0][6] == "matches: Roman, road" and rows[-1][6] == "repeat: also found for other beats, moved to the end" and rows[1][6] == "", rows
# a beat with a pick is never reordered by a later search of other beats
assert V.choose(S, I[0], 1).level == "ok"; before0 = json.dumps(json.load(open(os.path.join(S.dir, "visual", "candidates.json")))[str(I[0])])
V.research_beat(S, I[1], True); S._sjob.join()
assert json.dumps(json.load(open(os.path.join(S.dir, "visual", "candidates.json")))[str(I[0])]) == before0
print("test_fix_6 OK")
