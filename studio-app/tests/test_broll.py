"""AI B-roll (studio/broll.py) with a fake Wan pipeline: frame counts follow Wan's 4k+1 rule, the clip lands in the media registry as
AI-made photoreal video (so it gets the on-screen tag and the AI note), black frames are refused, and the prompt carries the narration."""
import sys, os, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import broll, media

for s, want in ((0.1, 5), (1.0, 17), (2.0, 33), (5.4, 81), (30, 81)):
    got = broll.frames_for(s); assert got == want and (got - 1) % 4 == 0, (s, got)

calls = []
class Out:
    def __init__(self, f): self.frames = [f]
def fake(level):
    def pipe(**kw):
        calls.append(kw)
        n = kw["num_frames"]; f = np.full((n, kw["height"], kw["width"], 3), level, np.float32)
        f[:, :, : kw["width"] // 2] *= 0.5                                 # some structure so the encoder has something to do
        return Out(f)
    return pipe

d = tempfile.mkdtemp(); R = media.Registry(d)
e = broll.add_to_registry(R, fake(0.6), "The walls of Constantinople stood for a thousand years.", 2.0, "16:9", look="muted oil painting", seed=7)
assert e["origin"] == "ai_local" and e["ai_class"] == "photoreal" and e["label"] == "AI-generated video", e
assert e["kind"] == "video" and abs(e["probe"]["duration"] - 33 / 15) < 0.15, e["probe"]
assert "Constantinople" in e["prompt_text"] and "muted oil painting" in e["prompt_text"] and "seed 7" in e["tool_note"]
k = calls[-1]; assert (k["width"], k["height"]) == (832, 480) and k["num_frames"] == 33 and "watermark" in k["negative_prompt"]
broll.add_to_registry(R, fake(0.6), "x", 1.0, "9:16"); assert (calls[-1]["width"], calls[-1]["height"]) == (480, 832)
n = len(R.items())
try: broll.add_to_registry(R, fake(0.0), "dark", 1.0)
except RuntimeError as x: assert "black" in str(x)
else: raise AssertionError("black frames were registered")
assert len(R.items()) == n, "a refused clip must leave nothing behind"
assert "ai_local" in media.ORIGINS and "ai_local" in media.AI_ORIGINS
print("broll OK")
