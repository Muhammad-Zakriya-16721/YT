import sys, os, io, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from PIL import Image
from studio import finder, assets
def mk(src, i, t): return {"source": src, "id": f"{src}{i}", "url": f"https://x/{src}{i}.jpg", "title": t, "licence": "CC0", "thumb": f"https://x/{src}{i}.jpg"}
fake = {"a": [mk("a", i, f"A{i}") for i in range(6)], "b": [mk("b", i, f"B{i}") for i in range(2)]}
orig = assets.search
assets.search = lambda q, sources, n: (fake["a"] + fake["b"] + [fake["a"][0]], {"a": "ok", "b": "boom"})
beats = [{"id": 1, "text": "Engineers had two choices: go around the valley, or build across it. " * 3, "queries": ["q1", "q2"]}]
c, st = finder.find(beats, keep=5)
assets.search = orig
srcs = [x["source"] for x in c[1]]
assert len(c[1]) == 5 and srcs[:2] == ["a", "b"] and len({(x["source"], x["id"]) for x in c[1]}) == 5, srcs      # interleaved, deduplicated, capped
assert st["a"] == "ok" and st["b"] == "boom"
class R:
    def __init__(s, ok=True): s.content = (lambda b: (Image.new("RGB", (400, 300), (90, 120, 160)).save(b, "PNG"), b.getvalue())[1])(io.BytesIO()); s.ok = ok
    def raise_for_status(s):
        if not s.ok: raise RuntimeError("404")
p = finder.contact_sheet(beats[0], c[1], os.path.join(tempfile.mkdtemp(), "s.png"), get=lambda u, **k: R(ok="b" not in u))     # b-thumbs fail: sheet still builds
im = Image.open(p); assert im.size[0] == 4 * 312 and im.size[1] > 300
print("finder ok")
