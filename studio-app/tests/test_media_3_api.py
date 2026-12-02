"""M3 server functions of the final-look page (media_api): state shape, one dispatcher, only the changed card returned, upload path safety, background previews. Real Session, no browser."""
import json, os, shutil, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import media_fixtures as F
from studio import media_api as A
from studio.jobs import Engine
from studio.session import Session
from studio.align import WordTime

class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel): on_iter(1); n = int(24000 * len(text) / 13.0); return (0.1 * np.sin(np.linspace(0, 400, n))).astype(np.float32), 24000
aligner = lambda path, ws: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(ws)]
TEXTS = ["The arches carried the water across the valley for centuries.", "The channel ran on below the hill, and the crew checked it twice a year.", "The last arch still stands today."]
S = Session(tempfile.mkdtemp(), lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner))
assert A.get_state(S) == {"open": False} and A.act(S, {"op": "drop", "beat": 1})["msg"]["text"] == "Open or create a video first."
S.new_video("History", 1, "V1", TEXTS, "narrator", settings={"steps": 10, "cfg": 2.0, "pause": 0.6, "sub_format": "srt"}); I = [b.id for b in S.beats()]
up = A.upload_root(); os.makedirs(up, exist_ok=True); src = tempfile.mkdtemp(dir=up)                  # what Gradio's upload route does: a hashed folder under its temp dir

# ---- state: everything the page draws, JSON-serialisable, nothing computed for the client to guess
st = A.get_state(S); json.dumps(st)
assert st["open"] and st["title"] == "V1" and [c["beat"] for c in st["cards"]] == I and st["counts"] == {"total": 3, "media": 0, "some": 0, "blocked": 0} and st["aspect"] == "16:9"
assert set(st["tools"]) == {"flow_image", "chatgpt", "flow_video"} and st["prefs"] == {"tool": "flow_image", "look": ""} and set(st["options"]) == {"fit", "mode", "origin", "ai_class", "claim"} and st["limits"]["mb"] == 500
c0 = st["cards"][0]; assert c0["chip"] == {"cls": "empty", "word": "needs media", "icon": "○"} and c0["media"] is None and c0["poster"] is None and "No text in the image" in c0["prompt"] and c0["text"] == TEXTS[0]
sig0 = st["sig"]; assert A.act(S, {"op": "poll"}) == {"sig": sig0}

# ---- drop: only a file inside Gradio's upload folder is accepted; the reply is the changed card + counters + message, not the whole state
png = F.png(src, "a.png", "1920x1080")
r = A.act(S, {"op": "drop", "beat": I[0], "path": png, "name": "My picture.png"}); json.dumps(r)
assert set(r) == {"beat", "counts", "msg", "sig"} and r["beat"]["beat"] == I[0] and r["beat"]["media"]["orig_name"] == "My picture.png" and r["beat"]["chip"]["cls"] == "bad" and "where it comes from" in r["beat"]["detail"], r
assert r["counts"]["media"] == 1 and r["counts"]["blocked"] == 1 and r["msg"]["level"] == "ok" and r["sig"] != sig0 and A.act(S, {"op": "poll"})["sig"] == r["sig"]
assert r["beat"]["poster"] and os.path.exists(r["beat"]["poster"]) and r["beat"]["preview"] is None and r["beat"]["media"]["w"] == 1920
outside = os.path.join(tempfile.mkdtemp(), "x.png"); shutil.copy(png, outside)
for bad in (outside, "/etc/passwd", os.path.join(src, "..", "..", "etc", "hostname"), None, 5, "", os.path.join(src, "nope.png")):
    r = A.act(S, {"op": "drop", "beat": I[1], "path": bad}); assert r["msg"]["level"] == "error" and "upload was not found" in r["msg"]["text"] and S.sections["visual_plan"].beats[1].show == "picture", (bad, r["msg"])
link = os.path.join(src, "link.png"); os.symlink("/etc/hostname", link); assert A.act(S, {"op": "drop", "beat": I[1], "path": link})["msg"]["level"] == "error"       # a symlink out of the folder is refused too
assert len(S.media().items()) == 1

# ---- meta / adjust / remove / confirm / card / diagram: each returns the changed card
mid = r0 = A.get_state(S)["cards"][0]["media"]["id"]
r = A.act(S, {"op": "meta", "beat": I[0], "origin": "own", "ai_class": "none", "label": "", "tool_note": "n", "licence_note": "", "no_label": False}); assert r["beat"]["chip"]["cls"] == "ok" and r["beat"]["media"]["origin"] == "own" and r["msg"]["level"] == "ok"
assert A.act(S, {"op": "meta", "beat": I[1], "origin": "own"})["msg"]["text"] == "This beat has no media yet."
r = A.act(S, {"op": "meta", "beat": I[0], "origin": "other", "ai_class": "none", "label": "", "tool_note": "", "licence_note": "", "no_label": False}); assert r["msg"]["level"] == "error" and "licence note" in r["msg"]["text"]
clip = F.mp4(src, "c.mp4", s="640x360", t=1); r = A.act(S, {"op": "drop", "beat": I[1], "path": clip, "name": "c.mp4"}); cm = r["beat"]
assert cm["media"]["kind"] == "video" and cm["preview"].endswith(".preview.mp4") and cm["media"]["duration"] == 1.0
A.act(S, {"op": "meta", "beat": I[1], "origin": "own", "ai_class": "none", "label": "", "tool_note": "", "licence_note": "", "no_label": False})
r = A.act(S, {"op": "adjust", "beat": I[1], "fit": "fit", "in_s": 0.25, "mode": "loop", "claim": "legend"}); assert (r["beat"]["fit"], r["beat"]["in_s"], r["beat"]["mode"], r["beat"]["claim"]) == ("fit", 0.25, "loop", "legend")
r = A.act(S, {"op": "card", "beat": I[2], "title": "Last arch", "text": "Still standing"}); assert r["beat"]["kind"] == "card" and r["beat"]["frame"] and os.path.exists(r["beat"]["frame"]) and r["beat"]["chip"]["cls"] == "ok"
sip = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "studio", "diagrams", "siphon.json")).read()
r = A.act(S, {"op": "diagram", "beat": I[2], "text": sip}); assert r["beat"]["kind"] == "diagram" and r["beat"]["frame"] and r["beat"]["diagram"].startswith("{")
assert A.act(S, {"op": "diagram", "beat": I[2], "text": "{nope"})["msg"]["level"] == "error"
r = A.act(S, {"op": "remove", "beat": I[2]}); assert r["beat"]["chip"]["word"] == "needs media" and r["beat"]["frame"] is None and r["msg"]["level"] == "info"
# stale: the text of beat 1 changes -> its chip says so, 'confirm' fixes it
S.apply_paste(json.dumps({"section": "script", "data": {"title": "V1", "paragraphs": [TEXTS[0] + " More words."] + TEXTS[1:]}}))
c = A.get_state(S)["cards"][0]; assert c["stale"] and c["chip"] == {"cls": "stale", "word": "text changed", "icon": "↻"}
assert not A.act(S, {"op": "confirm", "beat": I[0]})["beat"]["stale"]

# ---- compile / prompts / AI instructions / prefs
r = A.act(S, {"op": "compile", "gaps": True}); json.dumps(r); assert r["msg"]["level"] in ("warn", "ok") and r["headers"] == ["Level", "Beat", "Problem", "What to do"] and any("placeholder" in p[2] for p in r["problems"]), r
r = A.act(S, {"op": "compile", "gaps": False}); assert r["msg"]["level"] == "error" and "Not compiled" in r["msg"]["text"]
r = A.act(S, {"op": "prompts"}); assert r["text"].startswith("=== PROMPTS PACKET") and f"| {len(I)} beats |" in r["text"]
assert "media_id" in A.act(S, {"op": "ai_instructions"})["text"]
r = A.act(S, {"op": "prefs", "tool": "chatgpt", "look": "ink wash"}); assert r["prefs"] == {"tool": "chatgpt", "look": "ink wash"} and all("ink wash" in c["prompt"] and "Constraints:" in c["prompt"] for c in r["cards"]) and r["msg"] is None
assert A.act(S, {"op": "prefs", "tool": "nope", "look": ""})["msg"]["level"] == "error" and A.act(S, {"op": "nothing"})["msg"]["text"] == "unknown action 'nothing'"
# an exception inside an action comes back as a message (the page never gets an error)
assert A.act(S, {"op": "adjust", "beat": 999, "fit": "fit", "in_s": 0, "mode": "", "claim": ""})["msg"]["level"] == "error"

# ---- background previews: after a restore poster / preview files are missing; get_state returns at once and the files appear later
for e in S.media().items():
    for k in ("poster", "preview"):
        if e.get(k):
            p = os.path.join(S.dir, e[k]); os.path.exists(p) and os.remove(p)
t0 = time.time(); st = A.get_state(S); assert time.time() - t0 < 2.0, "get_state must not wait for ffmpeg"
vid = next(c for c in st["cards"] if c["media"] and c["media"]["kind"] == "video"); assert vid["poster"] is None and vid["preview"] is None
end = time.time() + 20
while time.time() < end:
    vid = next(c for c in A.get_state(S)["cards"] if c["media"] and c["media"]["kind"] == "video")
    if vid["poster"] and vid["preview"]: break
    time.sleep(0.3)
assert vid["poster"] and vid["preview"], "previews were rebuilt in the background"
print("test_media_3_api OK")
