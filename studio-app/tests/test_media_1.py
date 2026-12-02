"""M1: studio/media.py: probe / validate / copy / registry / posters / previews, with lavfi-made files only (no downloads), including hostile and oversized ones."""
import json, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import media_fixtures as F
from studio import media as M

def ffp(path, entries="stream=codec_name,width,height,r_frame_rate,pix_fmt,color_space,color_range,color_transfer,color_primaries:format=duration"):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", entries, "-of", "json", path], capture_output=True, text=True); return json.loads(r.stdout)
def new():
    d = tempfile.mkdtemp(); vd = os.path.join(d, "video"); os.makedirs(vd); src = os.path.join(d, "src"); os.makedirs(src); enq = []; return vd, src, M.Registry(vd, enq=enq.append), enq
def refused(fn, *a, part=None, **k):
    try: fn(*a, **k)
    except M.MediaError as e:
        assert part is None or part in str(e), (part, str(e)); return str(e)
    raise AssertionError("accepted: " + str(a))
def leftovers(vd): return sorted(os.listdir(os.path.join(vd, "media"))) if os.path.isdir(os.path.join(vd, "media")) else []

# ---- stills: PNG, JPEG, WebP -> image, generated names, 480 px poster, no preview mp4
vd, src, R, enq = new()
for i, (mk, ext) in enumerate(((F.png, ".png"), (F.jpg, ".jpg"), (F.webp, ".webp")), 1):
    e = R.import_file(mk(src), orig_name="My Photo (1).x")
    assert e["id"] == f"m{i}" and e["kind"] == "image" and re.fullmatch(rf"media/m{i}_[0-9a-f]{{8}}\{ext}", e["file"]) and e["preview"] is None and e["orig_name"] == "My Photo (1).x", e
    assert os.path.exists(os.path.join(vd, e["file"])) and ffp(os.path.join(vd, e["poster"]))["streams"][0]["height"] <= 480
assert R.get("m2")["probe"]["w"] == 640 and R.get("m3")["probe"]["w"] == 320 and "media.json" in enq and any(x.startswith("media/m1_") for x in enq)
assert [x["id"] for x in M.Registry(vd).items()] == ["m1", "m2", "m3"]                         # persisted: a fresh Registry reads it back

# ---- video: preview is 480p, 30 fps, BT.709 tv, yuv420p, no audio; audio of the source is dropped
vd, src, R, enq = new()
e = R.import_file(F.mp4_audio(src))
pv = ffp(os.path.join(vd, e["preview"]), "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,color_space,color_range:format=duration")
assert [s["codec_type"] for s in pv["streams"]] == ["video"] and pv["streams"][0]["r_frame_rate"] == "30/1" and pv["streams"][0]["pix_fmt"] == "yuv420p" and pv["streams"][0]["color_space"] == "bt709" and pv["streams"][0]["color_range"] == "tv", pv
assert pv["streams"][0]["height"] <= 480 and abs(float(pv["format"]["duration"]) - 1.0) < 0.2 and e["kind"] == "video" and e["probe"]["fps"] == 25.0
# ---- GIF: kind gif, preview mp4 plays once at its natural length; frames counted
e = R.import_file(F.gif(src, t=2, r=10)); assert e["kind"] == "gif" and e["probe"]["frames"] == 20 and e["file"].endswith(".gif") and e["preview"].endswith(".preview.mp4")
assert abs(float(ffp(os.path.join(vd, e["preview"]))["format"]["duration"]) - 2.0) < 0.3
# ---- VFR: the average fps is stored (the container's r_frame_rate is misleading); preview is constant 30 fps
e = R.import_file(F.vfr(src)); assert 0 < e["probe"]["fps"] < 60 and ffp(os.path.join(vd, e["preview"]))["streams"][0]["r_frame_rate"] == "30/1"
# ---- rotation: display size is swapped, the preview is portrait, the stored size is unchanged
e = R.import_file(F.rotated(src)); p = e["probe"]
assert (p["w"], p["h"]) == (320, 180) and (p["display_w"], p["display_h"]) == (180, 320) and p["rotation"] == 90, p
pv = ffp(os.path.join(vd, e["preview"]))["streams"][0]; assert pv["height"] > pv["width"], pv
# ---- HDR is flagged and allowed; the preview is tone-mapped to bt709
e = R.import_file(F.hdr(src)); assert e["probe"]["hdr"] is True and "HDR" in M.hdr_note(e["probe"]) and ffp(os.path.join(vd, e["preview"]))["streams"][0]["color_space"] == "bt709"
# ---- VP9 alpha: flagged; the preview is an opaque mp4
e = R.import_file(F.webm_alpha(src)); assert e["probe"]["alpha"] is True and e["file"].endswith(".webm") and os.path.exists(os.path.join(vd, e["preview"]))

# ---- refusals (nothing is left in media/ afterwards, ids are not consumed)
vd, src, R, enq = new()
before = R._load()["next"]
refused(R.import_file, F.wav(src), part="not accepted")                                           # audio only (wav container)
refused(R.import_file, F.text_as(src, "notes.png"), part="not a readable")                       # text renamed .png
refused(R.import_file, F.text_as(src, "x.mp4", "ffconcat version 1.0\nfile '/etc/hostname'\n"), part="")   # an ffconcat list pretending to be a clip
refused(R.import_file, F.huge_png_header(src), part="")                                           # claims 100000 x 100000 px
big = F.mp4(src, "big.mp4", s="4100x64", r=5, t=1); refused(R.import_file, big, part="4096 px")  # > 4096 px
refused(R.import_file, F.mp4(src, "fast.mp4", s="64x64", r=120, t=1), part="frames per second")  # > 60 fps
refused(R.import_file, F.mp4(src, "long.mp4", s="64x64", r=1, t=125), part="limit is 120 s")      # > 120 s
refused(R.import_file, F.gif(src, "many.gif", r=10, t=3), part="GIF has 30 frames", max_gif_frames=10)   # GIF frame cap
sparse = os.path.join(src, "huge.mp4"); f = open(sparse, "wb"); f.truncate(M.MAX_BYTES + 1); f.close()
refused(R.import_file, sparse, part="the limit is 500 MB")                                         # refused from the size alone, before reading
refused(R.import_file, os.path.join(src, "gone.mp4"), part="upload it again")
assert leftovers(vd) == [] and R._load()["next"] == before and not os.path.exists(R.path), (leftovers(vd), "refusals must leave nothing behind")
ac = os.path.join(src, "withcover.mp3"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=1", "-f", "lavfi", "-i", "color=s=64x64:d=1", "-map", "0", "-map", "1", "-c:a", "libmp3lame", "-c:v", "mjpeg",
                                                         "-disposition:v", "attached_pic", ac], check=True); refused(R.import_file, ac, part="not accepted")        # mp3 with cover art is NOT a picture

# ---- file names: generated only, hostile names never reach a path or a command
vd, src, R, enq = new()
for name in ("-evil; rm -rf x.png", "concat:a|b.png", "file:x.png", "ünï cødé ‮.png", "a b'c\"d.png", "$(touch pwned).png"):
    e = R.import_file(F.png(src, name), orig_name=name)
    assert re.fullmatch(r"media/m\d+_[0-9a-f]{8}\.png", e["file"]) and "‮" not in e["orig_name"] and len(e["orig_name"]) <= 80, e
assert not os.path.exists(os.path.join(src, "pwned")) and not os.path.exists("pwned") and len(R.items()) == 6
# the same bytes twice -> two entries with different ids, same sha8 (the copy is cheap, the user may use one picture on two beats with different settings)
a, b = R.import_file(F.png(src, "same1.png")), R.import_file(os.path.join(src, "same1.png")); assert a["sha8"] == b["sha8"] and a["id"] != b["id"] and a["file"] != b["file"]

# ---- registry fields: origin / ai_class validated, licence note required for 'other', default labels, ids never reused
vd, src, R, enq = new()
refused(R.import_file, F.png(src), origin="stolen", part="origin must be")
refused(R.import_file, F.png(src), origin="other", part="needs a licence note")
refused(R.import_file, F.png(src), ai_class="realistic", part="ai_class must be")
assert leftovers(vd) == []
e = R.import_file(F.png(src), origin="ai_flow", ai_class="photoreal", tool_note="Flow Nano Banana", prompt_text="a  Roman\naqueduct")
assert e["label"] == "AI illustration" and e["prompt_text"] == "a Roman aqueduct" and e["origin"] == "ai_flow"
v = R.import_file(F.mp4(src), origin="ai_flow", ai_class="photoreal"); assert v["label"] == "AI-generated video"
s = R.import_file(F.png(src), origin="ai_chatgpt", ai_class="stylised"); assert s["label"] == ""
o = R.import_file(F.png(src), origin="other", licence_note="CC0 from Wikimedia, file X"); assert o["licence_note"].startswith("CC0")
u = R.import_file(F.png(src)); assert u["origin"] is None and u["ai_class"] is None and u["label"] == ""                # not decided yet: M2's check_ready blocks the render until it is
r = R.update(u["id"], origin="own", ai_class="photoreal"); assert r["label"] == "AI illustration" and R.get(u["id"])["origin"] == "own"          # an unedited default label follows the class
r = R.update(u["id"], label="Dramatisation, not real footage"); assert r["label"] == "Dramatisation, not real footage"
r = R.update(u["id"], ai_class="stylised"); assert r["label"] == "Dramatisation, not real footage"                                              # an edited label is kept
refused(R.update, u["id"], origin="other", part="needs a licence note"); refused(R.update, "m99", part="no media m99"); refused(R.update, u["id"], ai_class="x", part="ai_class")
last = R.items()[-1]["id"]; R.remove(last)
assert not os.path.exists(os.path.join(vd, u["file"])) and not os.path.exists(os.path.join(vd, u["poster"])) and R.get(last) is None
n = R.import_file(F.png(src)); assert int(n["id"][1:]) == int(last[1:]) + 1, (n["id"], last)                                                       # ids are never reused
refused(R.remove, last, part="no media")
# ---- derived files are rebuilt when missing (they are not synced to Drive)
os.remove(os.path.join(vd, v["poster"])); os.remove(os.path.join(vd, v["preview"])); R.ensure_derived(v["id"])
assert os.path.exists(os.path.join(vd, v["poster"])) and os.path.exists(os.path.join(vd, v["preview"]))
os.remove(os.path.join(vd, v["file"])); refused(R.ensure_derived, v["id"], part="missing from the project")
# media.json is valid JSON the whole time (atomic writes) and never contains the client's folder
doc = json.load(open(R.path)); assert doc["next"] > len(doc["items"]) and all("src" not in x for x in doc["items"]) and "/src/" not in open(R.path).read()

# ---- Session: import copies into the open video, queues Drive copies, survives reopening; refusals are ValueErrors for the UI
import numpy as np
from studio.session import Session
from studio.jobs import Engine
from studio.align import WordTime
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); return (0.1 * np.sin(np.linspace(0, 400, 24000))).astype(np.float32), 24000
class Rec:
    def __init__(s): s.pending, s.state, s.got = [], "ok", []
    def enqueue(s, rel): s.got.append(rel)
rec = Rec(); root = tempfile.mkdtemp(); mk = lambda: Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, lambda p, w: [WordTime(x, 0.1 * i, 0.1 * i + 0.05, 0.9) for i, x in enumerate(w)], rec))
S = mk()
try: S.import_media("x.png"); raise AssertionError
except ValueError as e: assert "no video is open" in str(e)
S.new_video("History", 1, "V1", ["Hello there."], "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"})
src = tempfile.mkdtemp(); e = S.import_media(F.png(src), orig_name="a.png", origin="ai_chatgpt", ai_class="stylised")
assert os.path.exists(os.path.join(S.dir, e["file"])) and "media.json" in rec.got and e["file"] in rec.got and e["poster"] in rec.got and e["preview"] is None, rec.got
S2 = mk(); S2.open_video("History", 1, "V1"); assert [x["id"] for x in S2.media().items()] == [e["id"]]
try: S.import_media(F.text_as(src, "bad.png")); raise AssertionError
except ValueError as ex: assert isinstance(ex, M.MediaError)
print("test_media_1 OK")
