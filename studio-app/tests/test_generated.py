import sys, os, subprocess, tempfile; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from studio import generated, render
from studio.spec import validate
from studio.timeline import Seg, resolve

W, H = 640, 360
def blue(img): a = np.asarray(img).astype(int); return int(((a[..., 2] - a[..., 0] > 90) & (a[..., 2] > 150)).sum())
def nonbg(img, bg): return int((np.abs(np.asarray(img).astype(int) - np.array(bg)).sum(axis=2) > 60).sum())
# presets and pasted diagrams are one mechanism: kind 'siphon'/'slope' load studio/diagrams/*.json, 'diagram' takes the JSON from the plan
from studio import diagram
for k in ("siphon", "slope"):
    spec = generated.spec_of({"kind": k, "title": ""})
    d_, errs, _ = diagram.validate(spec)
    assert not errs, (k, errs)
    assert blue(diagram.render_frame(d_, 0.0, W, H)) < blue(diagram.render_frame(d_, d_.duration, W, H)) - 300, k      # water appears over time
assert generated.spec_of({"kind": "slope", "title": "My title"})["title"] == "My title"
import pydantic
try:
    validate("scene_plan", {"scenes": [{"paragraph": 1, "generated": {"kind": "diagram", "spec": {"duration": 3, "elements": [{"type": "rect", "id": "A", "x": 1, "y": 1, "w": 5, "h": 5}]}}}]})
    raise SystemExit("bad diagram id accepted")
except Exception as e:
    assert "id 'A'" in str(e) or "A" in str(e), e
try:
    validate("scene_plan", {"scenes": [{"paragraph": 1, "generated": {"kind": "diagram"}}]})
    raise SystemExit("diagram without spec accepted")
except Exception:
    pass
# text card: invisible at p=0, text pixels at the end, title lands near the middle
T = dict(kind="text_card", title="1453", text="Constantinople falls")
assert nonbg(generated.frame(T, 0.0, W, H), generated.DARK) == 0 and nonbg(generated.frame(T, 1.0, W, H), generated.DARK) > 300
# schema integration + render: a generated scene becomes its own shot with the right length and no placeholder warning
plan = validate("scene_plan", {"scenes": [{"paragraph": 1, "generated": {"kind": "siphon"}}, {"paragraph": 2, "generated": {"kind": "text_card", "title": "1453"}}, {"paragraph": 3}]})
words = lambda t0: [["w", t0 + i * .3, t0 + i * .3 + .25] for i in range(6)]
segs, w = resolve(plan, [{"start": 0, "end": 4, "words": words(0)}, {"start": 4, "end": 7, "words": words(4)}, {"start": 7, "end": 9, "words": words(7)}], total=9)
assert segs[0].generated["kind"] == "siphon" and segs[1].generated["title"] == "1453" and segs[2].generated is None
assert [x for x in w if "no image yet" in x] == ["scene 3: no image yet (placeholder)"], w
d = tempfile.mkdtemp(); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=220:d=9", d + "/a.wav"], check=True)
out = render.render(segs, d + "/a.wav", None, d + "/o.mp4", validate("render", {"resolution": "480p", "x264_preset": "veryfast", "fps": 25, "burn_captions": False, "loudness_lufs": None}), {})
assert abs(render.probe_duration(out) - 9.0) < 0.15
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "3.3", "-i", out, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(480, 854, 3).astype(int)
assert ((fr[..., 2] - fr[..., 0] > 90) & (fr[..., 2] > 150)).sum() > 500, "siphon water missing in the rendered video"
assert not [x for x in os.listdir(d) if x.startswith("render_")]
print("generated ok")
