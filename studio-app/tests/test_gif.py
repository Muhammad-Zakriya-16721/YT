"""GIF studio engine + backend (v3-12): settings and trim validation, the tested ffmpeg chain, estimate accuracy on 3 clips (acceptance 1), MP4 copy even + yuv420p (acceptance 2), the 10 MB cap (acceptance 3),
atomic writes (no .part left), cancel, double click, cache reuse, ping-pong / reverse / loop flag, hostile sources, licence inheritance, Library save, Use in this video, history. Real Session, real ffmpeg, no browser."""
import json, os, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import gif_core as G, gif_api as A, media_api as MA, cards, diagram_doc as DD, library as LIB
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime

n = 0
def ok(c, m=""):
    global n
    n += 1
    assert c, m

# ------------------------------------------------------------------ pure engine
ok(G.clean_settings({}) == G.DEFAULTS)
for bad in ({"width": 500}, {"fps": 24}, {"colors": 100}, {"dither": "x"}, {"palette": "x"}, {"mode": "spin"}):
    try: G.clean_settings(bad); ok(False, bad)
    except G.GifError: ok(True)
ok(G.clean_trim(1.4, 3, 5.2) == (1.4, 3.0) and G.clean_trim(0, 30, None) == (0.0, 10.0) and G.clean_trim(4, 3, 5.2) == (4.0, 1.2))                        # length capped by the 10 s rule and by what is left
for a in ((0, 0, 5), (-1, 2, 5), (6, 2, 5), (5.2, 1, 5.2), ("a", 1, 5), (0, float("nan"), 5), (0, -2, 5)):
    try: G.clean_trim(*a); ok(False, a)
    except G.GifError: ok(True)
ok(G.out_size(1280, 720, 480) == (480, 270) and G.out_size(161, 121, 640) == (160, 120) and G.out_size(300, 200, 640) == (300, 200) and G.out_size(1080, 1920, 320) == (320, 568))
ok(G.frame_count(3, 12) == 36 and G.frame_count(3, 12, "pingpong") == 70 and G.frame_count(0.01, 8) == 1)

tmp = tempfile.mkdtemp()
def ffm(*a):
    r = subprocess.run(["ffmpeg", "-y", "-nostdin", "-hide_banner", "-loglevel", "error", *a], capture_output=True, text=True); assert r.returncode == 0, r.stderr[-300:]
ffm("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=6", "-c:v", "libx264", "-pix_fmt", "yuv420p", f"{tmp}/a.mp4")
ffm("-f", "lavfi", "-i", "mandelbrot=s=1280x720:r=30", "-t", "5", "-c:v", "libx264", "-pix_fmt", "yuv420p", f"{tmp}/b.mp4")
ffm("-f", "lavfi", "-i", "color=c=0x406080:s=1280x720:r=30:d=4,noise=alls=30:allf=t+u", "-c:v", "libx264", "-pix_fmt", "yuv420p", f"{tmp}/c.mp4")
work = f"{tmp}/w"

# ---- acceptance 1: estimate within 20 % of the real size on 3 different clips (and 2 settings each)
for name in "abc":
    src = G.FileSource(f"{tmp}/{name}.mp4")
    for s in ({}, {"width": 320, "fps": 8, "colors": 128, "dither": "none"}):
        S_ = G.clean_settings(s); out = f"{tmp}/{name}.gif"
        r = G.encode(src, 0.5, 3, s, out, work)
        est = G.estimate_from_sample(G.sample_estimate(src, 0.5, 3, s, work), r["frames"])
        ok(abs(est / r["bytes"] - 1) <= 0.20, (name, s, est, r["bytes"]))
        ok(not os.path.exists(out + ".part") and os.path.getsize(out) == r["bytes"])
        pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,width,height,nb_read_frames", "-count_frames", "-of", "json", out], capture_output=True, text=True)
        j = json.loads(pr.stdout)["streams"][0]; ok(j["codec_name"] == "gif" and j["width"] == r["w"] and int(j["nb_read_frames"]) == r["frames"], j)

# ---- modes and loop flag
src = G.FileSource(f"{tmp}/a.mp4")
fr = {m: G.encode(src, 0, 2, {"mode": m, "width": 320}, f"{tmp}/m_{m}.gif", work)["frames"] for m in G.MODES}
ok(fr == {"loop": 24, "pingpong": 46, "reverse": 24}, fr)
def loopflag(p): return open(p, "rb").read().find(b"NETSCAPE2.0") >= 0
G.encode(src, 0, 1, {"width": 320, "loop": True}, f"{tmp}/l1.gif", work); G.encode(src, 0, 1, {"width": 320, "loop": False}, f"{tmp}/l0.gif", work)
ok(loopflag(f"{tmp}/l1.gif") and not loopflag(f"{tmp}/l0.gif"))
for pal in G.PALETTES:                                                                       # every palette and dither choice really encodes
    G.encode(src, 0, 1, {"width": 320, "palette": pal}, f"{tmp}/p.gif", work)
for d in G.DITHERS:
    G.encode(src, 0, 1, {"width": 320, "dither": d, "colors": 64}, f"{tmp}/p.gif", work)
r = G.encode(src, 0, 0.04, {"width": 320}, f"{tmp}/one.gif", work); ok(r["frames"] == 1)           # a 1-frame GIF
# a source smaller than the chosen width is never upscaled; odd sizes become even
ffm("-f", "lavfi", "-i", "testsrc2=s=161x121:r=10:d=2", f"{tmp}/odd.gif")
so = G.FileSource(f"{tmp}/odd.gif"); r = G.encode(so, 0, 1, {"width": 640}, f"{tmp}/odd_out.gif", work); ok((r["w"], r["h"]) == (160, 120), r)

# ---- acceptance 2: the MP4 copy is even-sized yuv420p (also for an odd-sized GIF)
for gif in (f"{tmp}/odd.gif", f"{tmp}/m_loop.gif"):
    mp = G.mp4_from_gif(gif, f"{tmp}/c.mp4.out", work)
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,pix_fmt,width,height", "-of", "json", mp], capture_output=True, text=True).stdout)["streams"][0]
    ok(j["codec_name"] == "h264" and j["pix_fmt"] == "yuv420p" and j["width"] % 2 == 0 and j["height"] % 2 == 0, j)
ffm("-f", "lavfi", "-i", "testsrc2=s=161x121:r=10:d=1", "-vf", "format=rgb24", f"{tmp}/odd2.gif")
G.mp4_from_gif(f"{tmp}/odd2.gif", f"{tmp}/odd2.mp4", work)
j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,pix_fmt", "-of", "json", f"{tmp}/odd2.mp4"], capture_output=True, text=True).stdout)["streams"][0]
ok((j["width"], j["height"], j["pix_fmt"]) == (160, 120, "yuv420p"), j)                       # 161x121 -> 160x120

# ---- hostile sources: rotation, VFR, HDR, alpha, GIF loop shorter than the trim, a still picture
for mk in (F.rotated, F.vfr, F.hdr, F.webm_alpha):
    p = mk(tmp); s0 = G.FileSource(p); r = G.encode(s0, 0, 0.5, {"width": 320, "fps": 8}, f"{tmp}/h.gif", work); ok(r["frames"] == 4 and r["bytes"] > 0, (mk.__name__, r))
ok(G.FileSource(F.rotated(tmp)).h > G.FileSource(F.rotated(tmp)).w)                                   # rotation honoured: portrait
g = G.FileSource(f"{tmp}/odd.gif"); r = G.encode(g, 0, 4, {"width": 320, "fps": 8}, f"{tmp}/gl.gif", work); ok(r["frames"] == 32)    # a 2 s GIF used for 4 s loops
pic = G.FileSource(F.png(tmp, "s.png", "800x400")); r = G.encode(pic, 0, 1, {"width": 320, "fps": 8}, f"{tmp}/pic.gif", work); ok(r["frames"] == 8 and r["h"] == 160)

# ---- failure leaves nothing: bad destination, cancel, missing ffmpeg path
try: G.encode(src, 0, 1, {"width": 320}, "/proc/nope/x.gif", work); ok(False)
except G.GifError as e: ok("Could not write" in str(e) or "failed" in str(e))
cnt = {"n": 0}
def cancel():
    cnt["n"] += 1
    return cnt["n"] > 3
try: G.encode(src, 0, 6, {"width": 640, "fps": 15}, f"{tmp}/cx.gif", work, cancel=cancel); ok(False)
except G.Cancelled: ok(True)
ok(not os.path.exists(f"{tmp}/cx.gif") and not os.path.exists(f"{tmp}/cx.gif.part") and not [d for d in os.listdir(work) if d.startswith("job_")])

# ---- the job runner: double click returns the running job, a second different job is refused, cancel works
J = G.Jobs()
gate = {"go": False}
def slow(prog, cancel):
    while not gate["go"] and not cancel(): time.sleep(0.02)
    if cancel(): raise G.Cancelled("x")
    return {"x": 1}
s1, new1 = J.start("k", slow); s2, new2 = J.start("k", slow); ok(new1 and not new2 and s2["state"] == "running")
try: J.start("other", slow); ok(False)
except G.GifError as e: ok("already being made" in str(e))
gate["go"] = True; J.join(5); ok(J.snapshot()["state"] == "done" and J.snapshot()["result"] == {"x": 1})
gate["go"] = False; J.start("k2", slow); J.cancel(); J.join(5); ok(J.snapshot()["state"] == "cancelled")
J.start("k3", lambda p, c: (_ for _ in ()).throw(RuntimeError("boom"))); J.join(5); ok(J.snapshot()["state"] == "failed" and "boom" in J.snapshot()["error"])

# ------------------------------------------------------------------ backend
class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n_ = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n_))).astype(np.float32), 24000
aligner = lambda path, ws: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
root = tempfile.mkdtemp()
S = Session(root, lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
act = lambda a: A.act(S, root, a)
ok(act({"op": "state"})["error"] == "Open or create a video first.")
TEXTS = ["The arches carried the water across the valley.", "The channel ran on below the hill.", "The last arch still stands today.", "A fourth paragraph about the crew."]
S.new_video("History", 1, "V1", TEXTS, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}); I = [b.id for b in S.beats()]
up = MA.upload_root(); os.makedirs(up, exist_ok=True); usrc = tempfile.mkdtemp(dir=up)
st = act({"op": "state"}); json.dumps(st)
ok(st["ok"] and st["cfg"]["settings"] == G.DEFAULTS and st["cfg"]["target_mb"] == 5 and st["limits"] == {"cap_mb": 10, "max_s": 10.0} and st["error"] is None and st["info"] is None and st["ffmpeg"])
ok(act({"op": "state", "sig": st["sig"]}).get("same") is True)
# nothing chosen: make refuses with the reason; a source that cannot be used says why
ok("Choose a source" in act({"op": "make"})["error"])
ok(act({"op": "pick", "source": {"type": "beat", "beat": I[0]}})["ok"] is False and "no clip" in act({"op": "pick", "source": {"type": "beat", "beat": I[0]}})["error"])
ok("no beat 99" in act({"op": "pick", "source": {"type": "beat", "beat": 99}})["error"])
ok("No rendered draft" in act({"op": "pick", "source": {"type": "draft", "file": "draft.mp4"}})["error"] and "No rendered draft" in act({"op": "pick", "source": {"type": "draft", "file": "../../etc/passwd"}})["error"])
# a clip on beat 1 (own) and a GIF on beat 2 (CC BY credit)
clip = F.mp4(usrc, "clip.mp4", "640x360", 25, 4)
S.attach_media(I[0], clip, origin="own", ai_class="none", label="My clip")
gifp = F.gif(usrc, "anim.gif", "200x120", 10, 3)
S.attach_media(I[1], gifp, origin="other", ai_class="none", licence_note="CC BY, Wikimedia", label="Anim", credit={"licence": "CC BY", "source": "Wikimedia", "author": "A. Author", "title": "Anim", "url": "https://example.org/a"})
r = act({"op": "pick", "source": {"type": "beat", "beat": I[0]}}); ok(r["ok"] and r["info"]["kind"] == "video" and r["cfg"]["trim"]["length"] <= 4.0 and r["info"]["out_w"] == 480, r)
ok(r["info"]["lic"].startswith("Own"))
ok(act({"op": "set", "settings": {"width": 111}})["ok"] is False and act({"op": "set", "trim": {"start": "x"}})["ok"] is False and act({"op": "set", "target_mb": "big"})["ok"] is False)
r = act({"op": "set", "settings": {"width": 320, "fps": 8}, "trim": {"start": 0.5, "length": 2}, "target_mb": 3}); ok(r["cfg"]["settings"]["width"] == 320 and r["cfg"]["target_mb"] == 3.0)
# remembered per video (file + reload)
ok(json.load(open(os.path.join(S.dir, "gif_settings.json")))["settings"]["fps"] == 8)
# trim past the end is refused with a reason
act({"op": "set", "trim": {"start": 9, "length": 2}}); r = act({"op": "state", "full": True}); ok("past the end" in r["error"], r["error"]); act({"op": "set", "trim": {"start": 0.5, "length": 2}})

# ---- estimate + preview run in the background (latest wins)
r = act({"op": "aux", "kind": "preview", "playhead": 1.0}); ok(r["ok"])
t0 = time.time()
while time.time() - t0 < 60:
    p = act({"op": "poll"})["aux"]
    if p["state"] in ("done", "failed"): break
    time.sleep(0.2)
ok(p["state"] == "done" and p["result"]["estimate"]["from"] == "sample" and os.path.isfile(p["result"]["preview"]["mp4"]) and p["result"]["preview"]["length"] == 2.0, p)
est = p["result"]["estimate"]["bytes"]

# ---- Make: acceptance 1 end to end (estimate vs the real file), history, exports, MP4 copy, cache
r = act({"op": "make"}); ok(r["ok"] and r["job"]["state"] == "running", r)
ok(act({"op": "make"})["started"] is False)                                                                  # double click = the same job
ok(act({"op": "aux", "kind": "estimate"})["ok"] is False)                                                    # estimate waits while a GIF is made
t0 = time.time()
while time.time() - t0 < 90:
    j = act({"op": "poll"})["job"]
    if j["state"] != "running": break
    time.sleep(0.2)
ok(j["state"] == "done", j)
it = j["result"]["item"]; gif_p, mp4_p = os.path.join(S.dir, it["gif"]), os.path.join(S.dir, it["mp4"])
ok(os.path.isfile(gif_p) and os.path.isfile(mp4_p) and it["bytes"] == os.path.getsize(gif_p) and it["bytes"] < G.MAX_BYTES and it["gif"].startswith("exports/"))
ok(abs(est / it["bytes"] - 1) <= 0.20, (est, it["bytes"]))                                                   # acceptance 1 through the API
ok(not any(f.endswith(".part") for f in os.listdir(os.path.join(S.dir, "exports"))))
ok(act({"op": "state", "full": True})["history"][0]["id"] == it["id"])
# the same settings again reuse the cache (the cached flag), and a second file gets a new name
act({"op": "clear_job"}); r = act({"op": "make"}); G.Jobs  # noqa
t0 = time.time()
while time.time() - t0 < 60 and act({"op": "poll"})["job"]["state"] == "running": time.sleep(0.1)
j2 = act({"op": "poll"})["job"]; ok(j2["state"] == "done" and j2["result"]["item"]["cached"] is True and j2["result"]["item"]["id"] != it["id"] and os.path.isfile(os.path.join(S.dir, j2["result"]["item"]["gif"])))
# ---- acceptance 3: the 10 MB cap is enforced (cap lowered to force it): nothing is saved
old = G.MAX_BYTES; G.MAX_BYTES = 50_000
act({"op": "clear_job"}); act({"op": "set", "settings": {"width": 640, "fps": 15}, "trim": {"start": 0, "length": 3}}); act({"op": "make"})
t0 = time.time()
while time.time() - t0 < 60 and act({"op": "poll"})["job"]["state"] == "running": time.sleep(0.1)
j3 = act({"op": "poll"})["job"]; ok(j3["state"] == "failed" and "over the" in j3["error"] and "not saved" in j3["error"], j3)
ok(len([f for f in os.listdir(os.path.join(S.dir, "exports")) if f.endswith(".gif")]) == 2)
G.MAX_BYTES = old
# combo: Best that fits (target in MB, remembered)
act({"op": "clear_job"}); act({"op": "set", "settings": {"width": 640, "fps": 15, "colors": 256}, "target_mb": 1})
act({"op": "aux", "kind": "combo"})
t0 = time.time()
while time.time() - t0 < 120 and act({"op": "poll"})["aux"]["state"] == "running": time.sleep(0.2)
c = act({"op": "poll"})["aux"]; ok(c["state"] == "done" and c["result"]["combo"]["fits"] and c["result"]["combo"]["bytes"] <= 1048576, c)
ok(c["result"]["combo"]["settings"]["width"] in G.WIDTHS)

# ---- card + diagram animation sources, pictures in order
S.set_beat_card_doc(I[2], cards.starting_point("title", None))
S.set_beat_diagram_doc(I[3], DD.starting_point("flow"))
for b, kind in ((I[2], "card"), (I[3], "diagram")):
    r = act({"op": "pick", "source": {"type": "anim", "beat": b}}); ok(r["ok"] and r["info"]["kind"] == kind and r["info"]["w"] == 1920, r)
    act({"op": "set", "settings": {"width": 320, "fps": 8, "colors": 128}, "trim": {"start": 0, "length": r["cfg"]["trim"]["length"]}, "target_mb": 5})
    act({"op": "clear_job"}); ok(act({"op": "make"})["ok"])
    t0 = time.time()
    while time.time() - t0 < 90 and act({"op": "poll"})["job"]["state"] == "running": time.sleep(0.1)
    jj = act({"op": "poll"})["job"]; ok(jj["state"] == "done" and jj["result"]["item"]["w"] == 320 and jj["result"]["item"]["h"] == 180, jj)
    ok(jj["result"]["item"]["licence"].startswith("Own"))
ok(act({"op": "pick", "source": {"type": "anim", "beat": I[0]}})["ok"] is False)                         # a clip beat is not a card
p1 = S.attach_media(I[0], F.png(usrc, "p1.png", "800x600"), origin="own", ai_class="none", label="P1", replace=True) if False else None
e1 = S.import_media(F.png(usrc, "p1.png", "800x600"), origin="own", ai_class="none", label="P1"); e2 = S.import_media(F.png(usrc, "p2.png", "1000x300"), origin="ai_flow", ai_class="stylised", label="P2")
r = act({"op": "pick", "source": {"type": "pictures", "ids": [e1["id"], e2["id"]], "seconds": 1.0}}); ok(r["ok"] and r["info"]["natural"] == 2.0 and r["cfg"]["trim"]["length"] == 2.0, r)
ok(act({"op": "pick", "source": {"type": "pictures", "ids": [], "seconds": 1}})["ok"] is False and act({"op": "pick", "source": {"type": "pictures", "ids": ["zz"], "seconds": 1}})["ok"] is False
   and act({"op": "pick", "source": {"type": "pictures", "ids": [e1["id"]], "seconds": 99}})["ok"] is False)
r = act({"op": "pick", "source": {"type": "pictures", "ids": [e1["id"]], "seconds": 1.5}}); ok(r["ok"])                                    # a 1-picture list
act({"op": "set", "settings": {"width": 320, "fps": 8, "colors": 64}, "trim": {"start": 0, "length": 1.5}}); act({"op": "clear_job"}); act({"op": "make"})
t0 = time.time()
while time.time() - t0 < 60 and act({"op": "poll"})["job"]["state"] == "running": time.sleep(0.1)
jp = act({"op": "poll"})["job"]; ok(jp["state"] == "done" and jp["result"]["item"]["frames"] == 12, jp)

# ---- batch: one GIF per card and diagram, same settings, one job; a strip along the trim bar
act({"op": "set", "settings": {"width": 320, "fps": 8, "colors": 64, "mode": "loop"}})
act({"op": "clear_job"}); r = act({"op": "batch"}); ok(r["ok"] and r["beats"] == [I[2], I[3]], r)
t0 = time.time()
while time.time() - t0 < 90 and act({"op": "poll"})["job"]["state"] == "running": time.sleep(0.1)
jb = act({"op": "poll"})["job"]; ok(jb["state"] == "done" and len(jb["result"]["items"]) == 2 and jb["result"]["failed"] == [], jb)
hist_ids = [h["id"] for h in act({"op": "state", "full": True})["history"]]; ok(all(i["id"] in hist_ids for i in jb["result"]["items"]))
ok(all(os.path.isfile(os.path.join(S.dir, h["mp4"])) for h in act({"op": "state", "full": True})["history"] if h["beat"] in (I[2], I[3])))
act({"op": "clear_job"}); r2 = act({"op": "batch"}); t0 = time.time()
while time.time() - t0 < 60 and act({"op": "poll"})["job"]["state"] == "running": time.sleep(0.1)
ok(act({"op": "poll"})["job"]["result"]["items"] and all(h["cached"] for h in act({"op": "state", "full": True})["history"][-2:]))          # the second batch reuses the cache
act({"op": "pick", "source": {"type": "beat", "beat": I[0]}}); st_ = act({"op": "strip"}); ok(st_["ok"] and os.path.isfile(st_["path"]) and st_["n"] == 8, st_)
from PIL import Image as _I
im_ = _I.open(st_["path"]); ok(im_.size[1] == 44 and im_.size[0] == st_["n"] * 78, im_.size)
act({"op": "pick", "source": {"type": "anim", "beat": I[2]}}); st2 = act({"op": "strip"}); ok(st2["ok"] and os.path.isfile(st2["path"]))
act({"op": "pick", "source": {"type": "pictures", "ids": [e1["id"]], "seconds": 2}}); ok(act({"op": "strip"})["ok"])
# ---- upload: type checks and the upload-folder rule
ok(act({"op": "upload", "path": "/etc/passwd"})["ok"] is False and act({"op": "upload", "path": None})["ok"] is False)
fake = F.text_as(usrc, "fake.gif"); ok("not a readable" in act({"op": "upload", "path": fake})["error"] or "not accepted" in act({"op": "upload", "path": fake})["error"])
open(os.path.join(usrc, "list.txt"), "w").write("ffconcat version 1.0\nfile /etc/passwd\n"); ok(act({"op": "upload", "path": os.path.join(usrc, "list.txt")})["ok"] is False)
ok(act({"op": "upload", "path": F.wav(usrc)})["ok"] is False)
ok("picture" in act({"op": "upload", "path": F.png(usrc, "pp.png")})["error"])
ok(act({"op": "upload", "path": F.huge_png_header(usrc)})["ok"] is False)
open(os.path.join(usrc, "empty.mp4"), "w").close(); ok("empty" in act({"op": "upload", "path": os.path.join(usrc, "empty.mp4")})["error"])
big = F.mp4(usrc, "up.mp4", "1280x720", 30, 3); r = act({"op": "upload", "path": big, "name": "../../My Clip?.mp4"}); ok(r["ok"] and r["cfg"]["source"]["type"] == "upload" and "/" not in r["cfg"]["source"]["name"] and r["info"]["upload"], r)
ok(act({"op": "upload", "path": big})["ok"])                                                                 # the same file twice is fine (same token)
act({"op": "set", "settings": {"width": 320, "fps": 8}, "trim": {"start": 0, "length": 1}}); act({"op": "clear_job"}); act({"op": "make"})
t0 = time.time()
while time.time() - t0 < 60 and act({"op": "poll"})["job"]["state"] == "running": time.sleep(0.1)
ju = act({"op": "poll"})["job"]; ok(ju["state"] == "done"); up_item = ju["result"]["item"]
ok(act({"op": "set", "source": {"type": "upload", "token": "../../etc/passwd"}})["ok"] and "Upload a file first" in act({"op": "state", "full": True})["error"])
# ---- licence inheritance and Library (a clip with credit -> CC BY inherited; an upload -> the form is required)
act({"op": "pick", "source": {"type": "beat", "beat": I[1]}}); act({"op": "set", "settings": {"width": 320, "fps": 8}, "trim": {"start": 0, "length": 1.5}}); act({"op": "clear_job"}); act({"op": "make"})
t0 = time.time()
while time.time() - t0 < 60 and act({"op": "poll"})["job"]["state"] == "running": time.sleep(0.1)
jg = act({"op": "poll"})["job"]; ok(jg["state"] == "done" and jg["result"]["item"]["licence"].startswith("CC BY"), jg); gi = jg["result"]["item"]
c = act({"op": "library_check", "id": gi["id"]}); ok(c["ok"] and c["licence"]["known"] and c["licence"]["fields"]["licence"] == "CC BY" and c["licence"]["fields"]["author"] == "A. Author" and c["duplicate"] is None, c)
r = act({"op": "library_save", "id": gi["id"]}); ok(r["ok"] and r["saved"]["licence"] == "CC BY", r)
r = act({"op": "library_save", "id": gi["id"]}); ok(r["ok"] and r["duplicate"], r)                          # the same bytes: a warning, never a block
r = act({"op": "library_save", "id": gi["id"], "duplicate_ok": True}); ok(r["ok"] and r["saved"]["id"])
ok(LIB.list_items(S.shared, root, kind="gif")["total"] == 2)
c = act({"op": "library_check", "id": up_item["id"]}); ok(c["licence"]["known"] is False)
r = act({"op": "library_save", "id": up_item["id"]}); ok(r["ok"] is False and r["need_licence"], r)
r = act({"op": "library_save", "id": up_item["id"], "fields": {"licence": "CC BY-SA", "source": "x"}}); ok(r["ok"] is False and "BY-SA" in r["error"])
r = act({"op": "library_save", "id": up_item["id"], "fields": {"licence": "Own", "source": "Filmed by me"}}); ok(r["ok"] and r["saved"]["licence"] == "Own", r)
# strictest wins: pictures Own + AI-made -> AI-made
r = act({"op": "pick", "source": {"type": "pictures", "ids": [e1["id"], e2["id"]], "seconds": 1.0}}); st = act({"op": "state", "full": True}); ok(st["info"]["lic"].startswith("AI-made"), st["info"]["lic"])

# ---- Use in this video: the MP4 goes on a beat, same replace rule; unknown-licence uploads refuse
cs = act({"op": "use", "id": gi["id"], "beat": I[2]}); ok(cs.get("need_choice") is True or cs["ok"], cs)          # beat 3 has a card -> no media on it, so it just attaches
mid_before = len(S.media().items())
r = act({"op": "use", "id": gi["id"], "beat": I[3]}); ok(r["ok"], r); ok(len(S.media().items()) == mid_before + 1 or r.get("need_choice"))
beat_rec = next(b for b in S.sections["visual_plan"].beats if b.beat == I[3]); ok(beat_rec.show == "media" and beat_rec.media_mode == "loop")
ent = S.media().get(beat_rec.media_id); ok(ent["kind"] == "video" and ent["probe"]["display_w"] % 2 == 0 and ent["probe"]["pix_fmt"] == "yuv420p" and ent["credit"]["licence"] == "CC BY", ent)
r = act({"op": "use", "id": gi["id"], "beat": I[3]}); ok(r.get("need_choice") is True)                       # a beat that has media asks first
ok(act({"op": "use", "id": up_item["id"], "beat": I[0]})["ok"] is False and act({"op": "use", "id": "nope", "beat": I[0]})["ok"] is False and act({"op": "use", "id": gi["id"], "beat": 99})["ok"] is False)
# ---- Drive: every file this page writes is queued (A6), and the Files panel lists exports but not the cache
from studio import storage as _st
queued = []
class _Sync:
    def enqueue(self, rel): queued.append(rel)
S.engine.sync = _Sync()
act({"op": "set", "settings": {"width": 320}}); ok("gif_settings.json" in queued, queued)
act({"op": "pick", "source": {"type": "beat", "beat": I[0]}}); act({"op": "set", "settings": {"width": 320, "fps": 8}, "trim": {"start": 0, "length": 1}}); act({"op": "clear_job"}); act({"op": "make"})
t0 = time.time()
while time.time() - t0 < 60 and act({"op": "poll"})["job"]["state"] == "running": time.sleep(0.1)
jq = act({"op": "poll"})["job"]; ok(jq["state"] == "done", jq); itq = jq["result"]["item"]
ok(itq["gif"] in queued and itq["mp4"] in queued and "gif_history.json" in queued, queued)
fl = _st.list_files(S.dir); ok(itq["gif"] in fl and itq["mp4"] in fl and not any("/.cache/" in f or f.startswith("exports/.cache") for f in fl), [f for f in fl if "exports" in f][:6])
S.engine.sync = None
# ---- file / delete / presets / json / ai / reset
f = act({"op": "file", "id": gi["id"], "kind": "mp4"}); ok(f["ok"] and f["path"].endswith(".mp4") and f["bytes"] > 0)
ok(act({"op": "file", "id": "../../etc/passwd"})["ok"] is False)
d = act({"op": "delete", "id": up_item["id"]}); ok(d["ok"] and all(h["id"] != up_item["id"] for h in d["history"]) and not os.path.exists(os.path.join(S.dir, up_item["gif"])))
ok(act({"op": "preset", "action": "save", "name": ""})["ok"] is False)
r = act({"op": "preset", "action": "save", "name": "My loop for lower thirds", "settings": {"width": 320, "fps": 12, "colors": 64}}); ok(r["ok"] and r["saved"][0]["name"] == "My loop for lower thirds" and "mode" not in r["saved"][0]["settings"], r)
ok(act({"op": "state", "full": True})["presets"]["saved"][0]["settings"]["width"] == 320)
ok(act({"op": "preset", "action": "delete", "name": "My loop for lower thirds"})["saved"] == [] and act({"op": "preset", "action": "bad"})["ok"] is False)
j = act({"op": "json_check", "text": json.dumps({"settings": {"width": 640, "fps": 30}, "zzz": 1})}); ok(j["valid"] is False and len(j["errors"]) >= 2)
ok(act({"op": "json_check", "text": "{nope"})["valid"] is False and act({"op": "json_check", "text": "[]"})["valid"] is False)
ok(act({"op": "json_check", "text": json.dumps({"source": {"type": "beat", "beat": 1}, "trim": {"start": 0, "length": 2}, "settings": {"width": 480}, "target_mb": 5})})["valid"])
r = act({"op": "json_apply", "text": json.dumps({"settings": {"width": 640, "mode": "pingpong"}, "trim": {"start": 0, "length": 1}})}); ok(r["ok"] and r["cfg"]["settings"]["mode"] == "pingpong")
ok(act({"op": "json_apply", "text": json.dumps({"settings": {"width": 7}})})["ok"] is False)
ok("GIF STUDIO SETTINGS" in act({"op": "ai"})["text"] and "pingpong" in act({"op": "ai"})["text"])
r = act({"op": "reset"}); ok(r["cfg"]["settings"] == G.DEFAULTS and r["cfg"]["target_mb"] == 5)
ok(act({"op": "nonsense"})["ok"] is False and act({"op": "_name"})["ok"] is False)
# a running GIF job stops another video from being opened (its files would land in the wrong video)
gate2 = {"go": False}
def hold(prog, cancel):
    while not gate2["go"] and not cancel(): time.sleep(0.02)
    return {}
A.rt(S)["make"].state = {"state": "idle"}; A.rt(S)["make"].start("hold", hold)
ok(A.busy(S))
try: S.open_video("History", 1, "V1"); ok(False)
except ValueError as e: ok("GIF is being made" in str(e))
try: S.new_video("History", 2, "V2", TEXTS, "narrator"); ok(False)
except ValueError as e: ok("GIF is being made" in str(e))
gate2["go"] = True; A.rt(S)["make"].join(5); ok(not A.busy(S))
# 8K upload refused by the media limits before anything is decoded
big8 = F.mp4(usrc, "k8.mp4", "8192x4320", 25, 1); r = act({"op": "upload", "path": big8}); ok(r["ok"] is False and "4096" in r["error"], r)
# damaged settings file: moved aside, the page still opens on defaults? (refused with a clear message, raw kept)
open(os.path.join(S.dir, "gif_settings.json"), "w").write("{broken")
r = act({"op": "state", "full": True}); ok(r["ok"] is False and "damaged" in r["error"].lower() or r["ok"] is False, r)
ok(os.path.exists(os.path.join(S.dir, "gif_settings.json.damaged")))
print("test_gif OK", n, "checks")
