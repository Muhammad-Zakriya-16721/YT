"""Idle handling (v3-19). Pure logic with an injectable clock: NO timers or threads here. The page's own poll (the connection manager) asks `due()`; when the server is
stopped nobody asks, so nothing runs (R11). Kinds: 'video' and the model kinds ('voice', 'checker', 'aligner').

Policy per kind: off (Manual: never automatic) | ask (a calm card) | auto (act, and log it). Never acts on: the open video, a video with a job running, a video with files not yet on
Drive, a model while any job runs. Snoozed items stay quiet until their snooze ends."""
import time

MODEL_KINDS = ("voice", "checker", "aligner")
MODEL_LABEL = {"voice": "Voice model (VoxCPM2)", "checker": "Speech check (Whisper)", "aligner": "Caption aligner (wav2vec2)"}
POLICIES = ("off", "ask", "auto")
PINNED = ("checker",)                      # USER 2026-12-08: one small model always stays loaded and can never be unloaded (Whisper: 486 MB, 24 s to reload). Server-side rule; the UI only shows it.
NEVER_AUTO = ("voice",)                  # USER 2026-12-09: the real voice model is never auto-unloaded on idle (set by app.launch for real models): on a 12.7 GB Colab runtime a reload after an unload pushed RAM to 12 GB and the process was killed (3 of 3 runs). Only the manual "Free GPU memory" unloads it.
PINNED_WHY = "Always loaded: the app needs it for every check."


class IdleMonitor:
    def __init__(self, clock=time.time, never_auto=()):
        self.clock, self.never_auto = clock, tuple(never_auto)
        self.last, self.snoozed, self.log = {}, {}, []

    def touch(self, key):
        """`video:<id>` opened or worked on, `model:<kind>` used."""
        self.last[key] = self.clock()
        self.snoozed.pop(key, None)

    def idle_minutes(self, key, fallback_ts=None):
        ts = [t for t in (self.last.get(key), fallback_ts) if t is not None]
        if not ts:
            self.last[key] = self.clock()          # first sight with no file time: idle counts from now
            ts = [self.last[key]]
        return max(0.0, (self.clock() - max(ts)) / 60.0)     # the later of 'opened/used' and 'a file changed': a restart does not make everything instantly idle

    def snooze(self, key, minutes):
        self.snoozed[key] = self.clock() + float(minutes) * 60.0

    def due(self, prefs, videos, models, open_id=None, busy=False, job_running=False):
        """prefs = the `storage` block. videos = [{id, title, size, mtime, on_drive_ok, local}]; models = [{kind, loaded}]. Returns the list of due items:
        {key, kind, id, label, idle_min, limit_min, policy, size}. `busy` = a job runs for the open video; `job_running` = any job in the app."""
        out = []
        vlim, vpol = prefs.get("video_idle_minutes", 20), prefs.get("auto_archive", "off")
        if vpol != "off":
            for v in videos:
                key = "video:" + v["id"]
                if v["id"] == open_id or not v.get("local", True):
                    continue
                if not v.get("on_drive_ok"):
                    continue                        # a file is not on Drive yet (or no Drive): never remove
                if self.snoozed.get(key, 0) > self.clock():
                    continue
                m = self.idle_minutes(key, v.get("mtime"))
                if m >= vlim:
                    out.append({"key": key, "kind": "video", "id": v["id"], "label": v.get("title") or v["id"], "idle_min": int(m), "limit_min": vlim, "policy": vpol, "size": v.get("size", 0)})
        if not (busy or job_running):
            for mo in models:
                k = mo["kind"]
                if k in PINNED or k in self.never_auto or not mo.get("loaded"):
                    continue
                cfg = (prefs.get("models") or {}).get(k, {})
                pol, lim = cfg.get("policy", "ask"), cfg.get("idle_minutes", 10)
                key = "model:" + k
                if pol == "off" or self.snoozed.get(key, 0) > self.clock():
                    continue
                m = self.idle_minutes(key)
                if m >= lim:
                    out.append({"key": key, "kind": k, "id": k, "label": MODEL_LABEL.get(k, k), "idle_min": int(m), "limit_min": lim, "policy": pol, "size": mo.get("mb"), "load_s": mo.get("load_s")})
        return out

    def record(self, text):
        self.log.append({"t": self.clock(), "text": text})
        del self.log[:-50]
