"""BUG-2: Wikimedia thumbnails (thumb.wikimedia.org, the host the Commons API now returns for iiurlwidth) are valid for source 'wikimedia'; other hosts still are not."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from studio import assets, spec
from studio.visual import compile as C, beats as B

def asset(url, source="wikimedia"): return {"source": source, "id": "Roman road.jpg", "url": url, "licence": "PD"}
ok = ["https://upload.wikimedia.org/wikipedia/commons/a/ab/R.jpg", "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ab/R.jpg/1600px-R.jpg"]
for u in ok: spec.Asset.model_validate(asset(u))
for u in ["https://thumb.wikimedia.org.evil.com/x.jpg", "https://evilthumb.wikimedia.org/x.jpg", "https://commons.wikimedia.org/x.jpg", "https://example.com/x.jpg", "https://wikimedia.org/x.jpg"]:
    try: spec.Asset.model_validate(asset(u))
    except Exception as e: assert "does not belong to source 'wikimedia'" in str(e), (u, e)
    else: raise AssertionError(f"accepted {u}")
try: spec.Asset.model_validate(asset("https://thumb.wikimedia.org/x.jpg", "cleveland"))        # the new host is for wikimedia only
except Exception as e: assert "does not belong" in str(e)
else: raise AssertionError("thumb host accepted for another source")

# the real search path: what search_commons returns must compile (it asks for a 1600 px thumbnail)
calls = []
def fake_get(url, params=None):
    calls.append(params)
    return {"query": {"pages": {"1": {"title": "File:Via Appia.jpg", "index": 1, "imageinfo": [{"thumburl": "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1a/Via_Appia.jpg/1600px-Via_Appia.jpg",
            "url": "https://upload.wikimedia.org/wikipedia/commons/1/1a/Via_Appia.jpg", "mime": "image/jpeg", "width": 4000, "height": 3000,
            "extmetadata": {"LicenseShortName": {"value": "Public domain"}, "Artist": {"value": "X"}}}]}}}}
res = assets.search_commons("appia", 3, get=fake_get)
assert calls[0]["iiurlwidth"] >= 1600 and len(res) == 1 and res[0]["url"].startswith("https://thumb.wikimedia.org/"), res
bs = B.split_beats(["The Appian Way ran south from Rome."]); words = {1: B.words_of("The Appian Way ran south from Rome.")}
from studio.visual import plan as P
plan = spec.validate("visual_plan", {"beats": [{"beat": 1, "sha": bs[0].sha, "show": "picture", "queries": ["Via Appia"], "picks": ["1.1"]}]})
sp, problems = C.compile_plan(plan, bs, words, {"1": res}, spec.ChannelLook())
assert sp is not None and not [p for p in problems if p.level == "block"], problems
print("test_fix_1 OK")
