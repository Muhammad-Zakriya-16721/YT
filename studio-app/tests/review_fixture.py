"""Shared fixture of the Review tests: a video with audio, a look, one real picture per beat (own / AI / CC BY / unverified), an applied subtitle style. Plain helpers, no assertions."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..")); sys.path.insert(0, HERE)
import numpy as np
from studio import voices, audio, script_api, voice_api, looks as L, spec, steps as T
from studio.jobs import Engine
from studio.align import WordTime
import media_fixtures as MF

PARAS = ["Every city that grows has the same problem: where does the water come from? Rome found an answer in the hills.",
         "The first aqueduct, built in 312 BC, ran almost entirely underground. Engineers measured every slope with simple tools.",
         "Arches, siphons and bridges carried the water across valleys. Some arches stood more than thirty metres high.",
         "Decline came with the sieges of the sixth century, when the channels were cut. What still runs today is a trickle."]


class FakeTTS:
    def __call__(self, text, steps, cfg, seed, on_iter, should_cancel):
        for k in range(2): on_iter(k + 1)
        n = int(24000 * max(len(text), 30) / 13.0); t = np.linspace(0, 1, n)
        return (0.1 * np.sin(2 * np.pi * 200 * t)).astype(np.float32), 24000


aligner = lambda path, words: [WordTime(w, 0.2 + 0.3 * i, 0.2 + 0.3 * i + 0.25, 0.9) for i, w in enumerate(words)]
make_engine = lambda proj, d: Engine(proj, d, FakeTTS(), None, aligner)


def prep(S, root, paras=None, title="Aqueducts of Rome", number=1):
    """Creates the video on an existing Session/root: voice, script, audio. Returns the create answer."""
    clip = os.path.join(root, "clip.wav"); audio.write_wav(clip, (0.1 * np.sin(np.linspace(0, 900, 24000 * 12))).astype(np.float32), 24000)
    if not voices.list_voices(S.shared):
        v = voices.save_voice(S.shared, "narrator_v2", clip, prompt_text="Hello there, this is a test of the voice clip words.", consent_note="My own voice.")
        voices.set_transcript(S.shared, v["id"], "Hello there, this is a test of the voice clip words.", True)
    r = script_api.act(S, root, {"op": "create", "channel": "History", "number": number, "title": title, "text": "\n\n".join(paras or PARAS), "voice": "narrator_v2"}); assert r["ok"], r
    voice_api.ensure_hook(S); S.engine.set_flag(None, "audio", True); S.engine.start(); S.engine.join(120)
    return r


def give_media(S, tmp=None, origins=None, size="1920x1080"):
    """One picture per beat. origins: list of dicts of media fields per beat (cycled): default own pictures."""
    tmp = tmp or tempfile.mkdtemp()
    beats = S.beats()
    for i, b in enumerate(beats):
        f = MF.png(tmp, f"p{i}.png", size)
        fields = (origins or [{"origin": "own", "ai_class": "none"}])[i % len(origins or [1])]
        S.attach_media(b.id, f, orig_name=f"p{i}.png", **fields)
    return tmp


def finish(S, root):
    """Look chosen + subtitle style applied: Review unlocks when Scenes is done."""
    st = spec.validate("subtitle_style", {})
    S.set_section("subtitle_style", st)
    from studio import looks as L
    try:
        L.choose(S, "photo") if hasattr(L, "choose") else None
    except Exception:
        pass


def video(paras=None, origins=None, size="1920x1080", look=True):
    root = tempfile.mkdtemp()
    from studio.session import Session
    S = Session(root, make_engine)
    prep(S, root, paras)
    give_media(S, origins=origins, size=size)
    S.set_section("subtitle_style", spec.validate("subtitle_style", {}))
    if look:
        L.choose(S, lid=L.save_saved(S.shared, {**L.blank_look(), "name": "Archive photo"}))
    return S, root
