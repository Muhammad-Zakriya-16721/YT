"""Background image search for one video: beat by beat, cancellable, progress and per-source status readable at any time.

Runs in a thread owned by the Session. It writes only under the video folder it was started for (`d`, captured at start), candidates only via
store.atomic_write_json under the Session's lock, and a small search_job.json so a restart can say "interrupted" instead of showing a stale "running".
Cancel is checked between beats and inside net.Client waits; beats finished before the cancel are kept.
"""
import json
import os
import threading
import time

from .. import assets, finder, net, store
from . import rank, search as search_mod

JOB_NAME = "search_job.json"
PUBLIC = ("state", "total", "done", "current", "searched", "warnings", "error", "cancelling", "started", "finished", "skipped", "with_picks")


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class SearchJob:
    def __init__(self, d, todo, sources, beats, contact, lock, enq, warnings=(), skipped=0, with_picks=0, pinned=()):
        self.d, self.todo, self.sources, self.beats, self.contact = d, todo, tuple(sources), beats, contact
        self.lock, self.enq, self.pinned = lock, enq, set(pinned)
        self.cancel_ev = threading.Event()
        self.thread = None
        self.status = {}                                              # source -> net.SourceStatus (first non-ok outcome kept)
        self._phase, self._wait_note = None, None                     # what the job is doing / what a long wait is for (shown in the progress panel)
        self.info = {"state": "running", "total": len(todo), "done": 0, "current": None, "searched": [], "warnings": list(warnings), "error": None,
                     "cancelling": False, "started": _now(), "finished": None, "skipped": skipped, "with_picks": with_picks}

    # -------------------------------------------------------------- files
    def _path(self, name):
        return os.path.join(self.d, "visual", name)

    def _write_job(self):
        store.atomic_write_json(self._path(JOB_NAME), {**self.info, "beats": [t["id"] for t in self.todo], "status": net.status_to_json(self.status)})
        self.enq("visual/" + JOB_NAME)

    def _merge_candidates(self, found):
        p = self._path("candidates.json")
        try:
            with open(p, encoding="utf-8") as f:
                old = json.load(f)
        except (OSError, ValueError):
            old = {}
        store.atomic_write_json(p, {**old, **{str(k): assets.clean_candidates(v) for k, v in found.items()}})
        self.enq("visual/candidates.json")

    def _demote_repeats(self):
        """Once, at the end: a result found for 3+ beats goes to the end of the beats searched NOW (never of a beat with a pick). Numbers are final from here on."""
        if not self.info["searched"]:
            return []
        allc = self._read_candidates()
        changed = rank.demote_repeats(allc, self.info["searched"], self.pinned)
        if changed:
            store.atomic_write_json(self._path("candidates.json"), {**allc, **changed})
            self.enq("visual/candidates.json")
        return [int(b) for b in changed]

    # -------------------------------------------------------------- control
    def start(self):
        with self.lock:
            if not self.todo:                                         # nothing to search: finished at once, never 'running' (no flicker, no thread)
                self.info.update(state="done", finished=_now())
                self._write_job()
                return self
            self._write_job()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        return self

    def running(self):
        return bool(self.thread and self.thread.is_alive())

    def cancel(self):
        if not self.running():
            return False
        with self.lock:
            self.info["cancelling"] = True
        self.cancel_ev.set()
        return True

    def join(self, timeout=None):
        if self.thread:
            self.thread.join(timeout)

    def snapshot(self):
        with self.lock:
            act = (self._wait_note or self._phase) if self.info["state"] == "running" else None
            return {**{k: (list(v) if isinstance(v, list) else v) for k, v in self.info.items()}, "status": net.status_to_json(self.status), "activity": dict(act) if act else None}

    def _on_note(self, note):
        with self.lock:
            self._wait_note = note

    def _set_phase(self, phase):
        with self.lock:
            self._phase = phase

    # -------------------------------------------------------------- the work
    def _scrub(self, text):
        return text.replace(self.contact, "<contact>") if self.contact else text

    def _search_all(self, client):
        """Phase 1: every beat's results are found, ranked and saved one by one (a cancel keeps the finished beats). Sheets come later, after the repeats are demoted,
        so a sheet always shows the final numbers."""
        for b in self.todo:
            if self.cancel_ev.is_set():
                return "cancelled"
            with self.lock:
                self.info["current"] = b["id"]
            self._set_phase({"kind": "searching", "beat": b["id"], "index": self.info["done"] + 1, "total": self.info["total"]})
            found, st = finder.find([b], self.sources, get=client)
            with self.lock:
                self._merge_candidates({b["id"]: found[b["id"]]})
                self._drop_sheet(b["id"])                              # the old sheet (if any) shows the old numbers
                search_mod.merge_status(self.status, st)
                self.info["searched"].append(b["id"])
                self.info["done"] += 1
                self._write_job()
        return "done"

    def _drop_sheet(self, beat_id):
        try:
            os.remove(self._path(f"sheets/contact_{beat_id}.png"))
        except OSError:
            pass

    def _build_sheets(self, client):
        """Phase 2: one numbered contact sheet per searched beat (the viewer also rebuilds a missing one on demand)."""
        cands = self._read_candidates()
        by_id = {t["id"]: t for t in self.todo}
        n = len(self.info["searched"])
        for k, bid in enumerate(self.info["searched"], 1):
            if self.cancel_ev.is_set():
                raise net.Cancelled("cancelled")
            self._set_phase({"kind": "thumbnails", "beat": bid, "index": k, "total": n})
            finder.contact_sheet(by_id[bid], cands.get(str(bid), []), self._path(f"sheets/contact_{bid}.png"), get=client.get_raw)

    def _read_candidates(self):
        try:
            with open(self._path("candidates.json"), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def _run(self):
        state, error = "done", None
        client = net.Client(self.contact, cancel=self.cancel_ev.is_set, note=self._on_note)
        try:
            os.makedirs(self._path("sheets"), exist_ok=True)
            state = self._search_all(client)
        except net.Cancelled:
            state = "cancelled"
        except Exception as e:
            state, error = "failed", self._scrub(f"{type(e).__name__}: {e}")[:300]
        try:
            with self.lock:
                for bid in self._demote_repeats():                      # their sheets (if any) show the old numbers
                    self._drop_sheet(bid)
            if state == "done":
                self._build_sheets(client)
        except net.Cancelled:
            state = "cancelled"
        except Exception as e:
            state, error = "failed", error or self._scrub(f"{type(e).__name__}: {e}")[:300]
        finally:
            with self.lock:
                try:
                    if self.info["searched"]:
                        search_mod.write_meta(self._path(search_mod.META_NAME), self.sources, self.info["searched"], self.beats, self.status)
                        self.enq("visual/" + search_mod.META_NAME)
                except Exception as e:                               # the job must always reach a final state
                    state, error = "failed", error or self._scrub(f"{type(e).__name__}: {e}")[:300]
                self._phase = self._wait_note = None
                self.info.update(state=state, error=error, current=None, finished=_now())
                try:
                    self._write_job()
                except OSError:
                    pass


def read_saved(d):
    """The job file of video folder d as a public dict, or None. A saved 'running' with no live thread is reported (and stored) as 'interrupted'."""
    p = os.path.join(d, "visual", JOB_NAME)
    try:
        with open(p, encoding="utf-8") as f:
            j = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(j, dict) or "state" not in j:
        return None
    if j["state"] == "running":
        j.update(state="interrupted", current=None, cancelling=False, error="the search was interrupted (the app restarted or crashed): search again; finished beats were kept")
        try:
            store.atomic_write_json(p, j)
        except OSError:
            pass
    return {**{k: j.get(k) for k in PUBLIC}, "status": j.get("status", {}), "activity": None}

