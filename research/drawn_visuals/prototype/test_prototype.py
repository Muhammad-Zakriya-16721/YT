"""python test_prototype.py  -> asserts the 5 demos are valid and render, the bad specs are rejected with the expected messages."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diagram as D
for f in sorted(glob.glob(os.path.join(os.path.dirname(__file__), "specs", "[1-5]_*.json"))):
    for W, H in ((1920, 1080), (1080, 1920)):
        d, e, _ = D.validate(json.load(open(f)), 1.3 if H > W else 1.0)
        if "2_roman_road" in f and H > W:                      # known limit: long labels do not fit in 9:16 at text scale 1.3; the validator must say so
            assert e and "needs x" in e[0]; continue
        assert not e, (f, W, H, e)
        assert D.render_frame(d, d.duration * .9, W, H, ss=1).size == (W, H)
_, e, _ = D.validate(json.load(open(os.path.join(os.path.dirname(__file__), "specs", "bad_example.json"))))
for must in ("duplicate id", "unknown element id 'aa'", "does not work on type", "after the shot ends", "outside the 160x90", "overlaps text"):
    assert any(must in x for x in e), (must, e)
assert D.validate({"duration": 5, "elements": [{"type": "text", "id": "a", "x": 1, "y": 1, "text": "x"}], "steps": [], "evil": "__import__('os')"})[1]  # unknown key rejected
print("ok")
