"""Loads the voice model OUTSIDE Session.lock (v3-22). Opening or creating a video needs the voice model; after an unload that is a reload of about 100 s on a T4. Doing it inside Session.lock
(or inside one 20 s page call) made the page look dead ("Reconnecting"). Now the call that needs the model starts ONE background load and answers at once with `loading`; the page shows
"Loading the voice model, about N s", polls `model_status`, then repeats its call (instant, the model is loaded). Seconds come from `Models.load_s` (measured), never a constant."""
import threading
import time

from . import idle

_lk = threading.Lock()
LABEL = {"voice": "voice model", "checker": "speech check", "aligner": "caption aligner"}


def _snap(S):
    m = getattr(S, "mload", None)
    if not m:
        return None
    last = S.models.load_s.get(m["kind"]) if S.models else None
    word = LABEL.get(m["kind"], m["kind"])
    txt = f"Loading the {word}" + (f", about {round(last)} s" if last else ", this can take a minute or two the first time")
    return {"kind": m["kind"], "state": m["state"], "since": m["t0"], "elapsed_s": int(time.time() - m["t0"]), "last_s": last, "error": m.get("error"), "text": txt}


def running(S):
    m = getattr(S, "mload", None)
    return bool(m and m["state"] == "loading")


def status(S):
    return _snap(S)


def ensure(S, kind="voice"):
    """None when the model is loaded (or this run has no models: tests, CPU). Else starts the load (once) and returns its status for the page."""
    if S.models is None or S.models.loaded(kind):
        return None
    with _lk:
        if not running(S):
            S.mload = {"kind": kind, "state": "loading", "t0": time.time(), "error": None}
            threading.Thread(target=_run, args=(S, kind), daemon=True).start()
    return _snap(S)


def _run(S, kind):
    try:
        S.models.get(kind)
        S.mload["state"] = "done"
    except Exception as e:                                          # shown to the person, never a traceback
        S.mload["state"], S.mload["error"] = "error", f"The {LABEL.get(kind, kind)} could not be loaded ({type(e).__name__}: {e}). Try again; if it keeps failing, restart the notebook."
        S.log_event("bad", S.mload["error"])
