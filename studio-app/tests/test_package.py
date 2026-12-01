import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from studio.spec import validate
from studio.package import *
ch = lambda *a: [{"at_s": t, "title": n} for t, n in a]
P = lambda **k: validate("package", {"title": "T", **k})
assert chapter_problems(P(chapters=ch((0, "a"), (30, "b"), (95, "c"))).chapters, 200) == []
pr = chapter_problems(P(chapters=ch((5, "a"), (8, "b"))).chapters)
assert any("at least 3" in x for x in pr) and any("0:00" in x for x in pr) and any("shorter than 10" in x for x in pr), pr
assert chapters_text(P(chapters=ch((3725, "late"), (0, "start"), (61, "mid"))).chapters) == "0:00 start\n1:01 mid\n1:02:05 late"
E = [{"source": "cleveland", "id": "1", "title": "Aqueduct", "creator": "Bertin", "licence": "CC0", "credit": "", "page_url": "https://x/1"},
     {"source": "cleveland", "id": "1", "title": "Aqueduct", "creator": "Bertin", "licence": "CC0", "credit": ""},
     {"source": "wikimedia", "id": "F.jpg", "title": "Pont", "licence": "CC-BY", "credit": "Photo by A, CC BY 4.0"}]
c = credits_text(E); assert c.count("Aqueduct") == 1 and "Photo by A, CC BY 4.0" in c and credits_text([]) == ""
d, pr = assemble(P(description="About.", chapters=ch((0, "a"), (20, "b"), (40, "c"))), E)
assert d.startswith("About.") and "0:20 b" in d and "Images (cropped, zoomed and animated" in d and pr == []
d2, _ = assemble(P(description="x", chapters=[]), E, sources=["Vitruvius, De Architectura, book 8", "https://example.org/a"]); assert "Sources:\n- Vitruvius" in d2
_, pr = assemble(P(description="x" * 4990, chapters=[]), E); assert any("5000" in x for x in pr)
print("package ok")
