"""The controller behind the UI: one open video. No Gradio here, so everything is testable with a fake voice model.

Sections (subtitle_style, channel_look, render, scene_plan, package) live in <video>/sections.json; `script` lives in project.json.
Anything the UI can set can be pasted as JSON through apply_paste(); docs() gives the AI instructions for a section.
"""
import dataclasses
import json
import os
import re
import shutil
import threading
import time

from .idle import IdleMonitor
from . import assets, ass, finder, storage as storage_mod, media as media_mod, net, package, packets as packets_mod, prompts as prompts_mod, render, spec, store, timeline
from .subtitles import Word
from .visual import beats as beats_mod, checks as checks_mod, compile as compile_mod, job as job_mod, search as search_mod, state as state_mod

VIDEO_SECTIONS = ("subtitle_style", "channel_look", "render", "scene_plan", "package")
SETTINGS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "settings.json")   # studio-app/settings.json, gitignored
SHORTS_MAX_S = 180   # 3 minutes (support.google.com/youtube/answer/15424877, read 2026-12-02)
SOFT_MIN_PX = None   # None = warn when an image's longest side is under 80% of the output width (it gets upscaled and looks soft; judgement value). Tests override it.


def split_paragraphs(text):
    """Blank line = new paragraph, whatever the line endings (a Windows paste used \r\n and became ONE paragraph)."""
    return [p.strip() for p in re.split(r"\n\s*\n", (text or "").replace("\r\n", "\n").replace("\r", "\n")) if p.strip()]


def whole_number(n, what, low=1, high=None):
    """Gradio gives None for an empty box and floats for numbers: accept only whole numbers in range, with a message a person can act on."""
    if n is None or isinstance(n, bool) or float(n) != int(float(n)):
        raise ValueError(f"{what} must be a whole number")
    n = int(n)
    if n < low or (high is not None and n > high):
        raise ValueError(f"{what} must be between {low} and {high}" if high is not None else f"{what} must be {low} or more")
    return n


class Session:
    def __init__(self, root, make_engine, shared=None):
        """root = where videos live (local disk on Colab, synced to Drive); shared = voices and presets (Drive). Default: same folder."""
        self.root, self.make_engine, self.shared = root, make_engine, shared or root
        self.engine = self.dir = self.project = None
        self.sections, self.dropped, self._invalid = {}, [], {}
        self.render_state = {"state": "idle", "progress": 0.0, "error": None, "out": None, "kind": None, "seconds": None}
        self._cancel = threading.Event()
        self._rt = None
        self._skip_prev = False
        self._sjob = None                                               # the image search job (visual/job.py); one at a time
        self.lock = threading.RLock()
        # storage session (v3-19): set by app.launch(); all optional so tests and local runs work without Drive
        self.drive_root, self.hub, self.models, self.mload = None, None, None, None
        self.idle = IdleMonitor()
        self.restores = storage_mod.RestoreJobs()
        self.events = []                                                 # automatic actions, newest last: {seq, tone, text}
        self._seq, self._storage_cache, self._was_busy, self._auto = 0, {}, False, None

    def log_event(self, tone, text):
        self._seq += 1
        self.events.append({"seq": self._seq, "tone": tone, "text": text, "t": time.time()})
        del self.events[:-50]

    # ------------------------------------------------------------ video
    def _check_idle(self, what="opening another video"):
        """Opening another video while a render or the voice engine still works on this one would mix their files (found by the audit)."""
        self._no_search(what)
        if self._rt and self._rt.is_alive():
            raise ValueError(f"a render is running: wait for it (or cancel it) before {what}")
        if self.engine is not None and self.engine.state in ("running", "paused"):
            raise ValueError(f"voice generation is running: stop it before {what}")
        from . import gif_api                                                      # v3-12: a GIF being made writes into this video's exports folder
        if gif_api.busy(self):
            raise ValueError(f"a GIF is being made: wait for it (or cancel it) before {what}")

    def _no_search(self, what):
        if self._sjob and self._sjob.running():
            raise ValueError(f"busy: an image search is running; cancel it or wait before {what}")

    def new_video(self, channel, number, title, paragraphs, voice_id, settings=None, voice_sig=None, aspect=None):
        """Creates the video all-or-nothing: project.json and script.txt are written into a staging folder OUTSIDE the channel folders and the folder is renamed into place last,
        so a crash at any moment leaves no half video (the staging folder is removed at the next start). The rename is one atomic step on the same disk."""
        self._check_idle()
        d = store.video_dir(self.root, channel, number, title)
        why = storage_mod.name_taken(self.root, self.shared, self.drive_root, channel, number, title)
        if why:
            raise ValueError(why)
        if settings is None:                                            # a saved channel default for the voice (Inspector, scope Default) is where a new video starts
            dv = store.load_default(self.shared, "voice")
            if dv:
                base = store.new_project(channel, number, title, paragraphs, voice_id, None)["settings"]
                settings = {**base, **{k: v for k, v in dv.items() if k != "pronunciations"}}
        proj = store.new_project(channel, number, title, paragraphs, voice_id, settings, voice_sig=voice_sig)
        stage_root = os.path.join(self.root, "drafts", ".creating")
        self._clean_stage(stage_root)
        stage = os.path.join(stage_root, f"{int(time.time() * 1000)}_{os.getpid()}")
        os.makedirs(stage)
        try:
            store.atomic_write_text(os.path.join(stage, "script.txt"), store.script_text(paragraphs))
            if aspect and aspect != "16:9":                              # the format is part of the all-or-nothing creation: written into the staging folder, not set after the rename
                store.atomic_write_json(os.path.join(stage, "sections.json"), {"render": spec.SECTIONS["render"]().model_copy(update={"aspect": aspect}).model_dump()})
            store.atomic_write_json(os.path.join(stage, "project.json"), proj)
            store.atomic_write_json(os.path.join(stage, "look.json"), {"v": 1, "chosen": None, "copies": {}, "proposals": [], "banner_done": False})          # a new video is in the Look era (looks.py): Scenes waits for a look
            os.makedirs(os.path.dirname(d), exist_ok=True)
            if os.path.isdir(d):                                        # a leftover folder without a project file (older crash): move our files in, project file last
                for name in sorted(os.listdir(stage), key=lambda n: n == "project.json"):          # every staged file (format, look...), project file last
                    os.replace(os.path.join(stage, name), os.path.join(d, name))
                shutil.rmtree(stage, ignore_errors=True)
            else:
                os.rename(stage, d)
        except BaseException:
            shutil.rmtree(stage, ignore_errors=True)
            raise
        self._attach(d, proj)
        self._enq("script.txt")
        self._enq("project.json")
        self._enq("look.json")
        return self

    @staticmethod
    def _clean_stage(stage_root, older_than_s=600):
        """Staging folders of a creation that was killed (nothing of them was ever visible as a video)."""
        try:
            names = os.listdir(stage_root)
        except OSError:
            return
        for n in names:
            p = os.path.join(stage_root, n)
            try:
                if time.time() - os.path.getmtime(p) > older_than_s:
                    shutil.rmtree(p, ignore_errors=True)
            except OSError:
                pass

    def write_script_txt(self):
        """Keeps script.txt (the plain script) equal to the paragraphs after an edit; atomic, queued for the Drive copy."""
        self._need()
        store.atomic_write_text(os.path.join(self.dir, "script.txt"), store.script_text([q["text"] for q in self.project["paragraphs"]]))
        self._enq("script.txt")

    def open_video(self, channel, number, title):
        self._check_idle()
        d = store.video_dir(self.root, channel, number, title)
        lk = storage_mod._vlock(d)
        if not lk.acquire(blocking=False):                                  # an archive or restore of THIS video is running: opening now could save into a folder that is about to be emptied
            raise ValueError("this video is being archived or restored right now: try again in a moment")
        try:
            if storage_mod.state_of(d) in ("drive", "restoring", "damaged"):
                raise ValueError("this video is on Drive only: restore it first (Home shows a Restore progress)")
            return self._attach(d, store.load_project(os.path.join(d, "project.json")))
        finally:
            lk.release()

    def close_video(self):
        """No video open (a blank 'new video' page). Refused while a job runs, like switching. Nothing on disk changes."""
        self._check_idle("starting a new video")
        with self.lock:
            self._touch_current()
            self.dir, self.project, self.engine = None, None, None
            self.render_state = {"state": "idle", "progress": 0.0, "error": None, "out": None, "kind": None, "seconds": None}
            self.sections, self.dropped, self._invalid = {}, [], {}

    def _touch_current(self):
        if self.dir:
            self.idle.touch("video:" + os.path.relpath(self.dir, os.path.join(self.root, "channels")).replace(os.sep, "/"))      # leaving a video counts as 'worked on' until now

    def _attach(self, d, proj):
        with self.lock:
            self._touch_current()
            self.dir, self.project = d, proj
            self.render_state = {"state": "idle", "progress": 0.0, "error": None, "out": None, "kind": None, "seconds": None}     # a render belongs to the video it ran for
            self.engine = self.make_engine(proj, d)
            self.idle.touch("video:" + os.path.relpath(d, os.path.join(self.root, "channels")).replace(os.sep, "/"))
            sp = os.path.join(d, "sections.json")
            self.sections, self.dropped, self._invalid = {}, [], {}
            if os.path.exists(sp):
                with open(sp, encoding="utf-8") as f:
                    for k, v in json.load(f).items():
                        try:
                            self.sections[k] = spec.validate(k, v)
                        except spec.SpecError:
                            self.dropped.append(k)                  # a section that no longer validates is not trusted and not used, but its raw text stays in the file
                            self._invalid[k] = v
            return self

    def _need(self):
        if not self.dir:
            raise ValueError("no video is open")
        if storage_mod.state_of(self.dir) in ("drive", "restoring", "damaged"):   # never write into a folder that is a stub or is being restored (R20: the Saved chip then says 'Not saved: <this>')
            raise ValueError("Not saved: this video is on Drive only or is being archived or restored. Open it again from Home.")

    def _enq(self, rel):
        """Queue a file for the Drive copy (only when the engine has a sync queue, i.e. on Colab)."""
        if self.engine is not None:
            self.engine._enqueue(rel)

    def _save_sections(self):
        store.atomic_write_json(os.path.join(self.dir, "sections.json"), {**self._invalid, **{k: v.model_dump() for k, v in self.sections.items()}})
        self._enq("sections.json")

    # ------------------------------------------------------------ JSON sections
    def get(self, section):
        """Current value (a model) or the defaults when never set; None for sections that have no defaults."""
        self._need()
        if section == "script":
            return spec.validate("script", {"title": self.project["title"], "paragraphs": [q["text"] for q in self.project["paragraphs"]]})
        if section in self.sections:
            return self.sections[section]
        dflt = store.load_default(self.shared, section) if section in spec.PRESETABLE else None
        if dflt is not None:                                            # channel default saved from the Inspector
            try:
                return spec.validate(section, dflt)
            except spec.SpecError:
                pass
        try:
            return spec.SECTIONS[section]()
        except Exception:
            return None

    def get_json(self, section):
        m = self.get(section)
        return json.dumps({"section": section, "name": "", "data": m.model_dump()} if m else {"section": section, "name": "", "data": {}}, indent=2, ensure_ascii=False)

    def _check_section(self, section, model, look=None):
        """Everything that can make applying a section fail, checked BEFORE anything is changed (so a list paste is all-or-nothing)."""
        if section in ("script", "scene_plan"):
            self._need()
        if section == "script":
            n = len(self.project["paragraphs"])
            if len(model.paragraphs) != n:
                raise spec.SpecError([("script.paragraphs", f"{len(model.paragraphs)} paragraphs, the open video has {n}. Changing the count needs a new video.")])
        if section == "scene_plan":
            n, look = len(self.project["paragraphs"]), look or self.get("channel_look")
            errs = []
            for i, sc in enumerate(model.scenes):
                if sc.paragraph > n:
                    errs.append((f"scene_plan.scenes[{i}].paragraph", f"scene_plan refers to paragraph {sc.paragraph} but the script has {n}"))
                a = sc.asset
                if a and a.source not in look.sources:
                    errs.append((f"scene_plan.scenes[{i}].asset.source", f"source '{a.source}' is not allowed by channel_look.sources {look.sources}"))
                if a and a.licence not in look.licences:
                    errs.append((f"scene_plan.scenes[{i}].asset.licence", f"licence '{a.licence}' is not allowed by channel_look.licences {look.licences}"))
            if errs:
                raise spec.SpecError(errs)

    def set_section(self, section, model):
        self._need()
        if section == "scene_plan":
            self._no_search("changing the scene plan")
        self._check_section(section, model)
        if section == "script":
            old = self.project["paragraphs"]
            for i, t in enumerate(model.paragraphs):
                if t != old[i]["text"]:
                    self.engine.update_text(i, t)
            self.write_script_txt()
        with self.lock:
            if section == "visual_plan" and "visual_plan" in self.sections and not self._skip_prev:
                store.atomic_write_json(os.path.join(self.dir, "visual", "visual_plan.prev.json"), self.sections["visual_plan"].model_dump())   # undo depth 1
                self._enq("visual/visual_plan.prev.json")
            self.sections[section] = model                              # script keeps its `sources` here for the description
            self._invalid.pop(section, None)
            if section in self.dropped:
                self.dropped.remove(section)
            self._save_sections()

    def apply_paste(self, text, default_section=None, strict_section=False):
        """Applies pasted JSON. Every section is validated, including the checks that need the open video, before any is applied: all or nothing."""
        items = spec.parse_paste(text, default_section, strict_section)
        if any(sec == "scene_plan" for sec, _, _ in items):
            self._no_search("applying a scene plan")                    # before anything is applied: all or nothing
        pending_look = next((m for sec, _, m in reversed(items) if sec == "channel_look"), None)      # a channel_look in the same paste counts for the scene plan after it
        for sec, name, m in items:
            self._check_section(sec, m, pending_look)
        out = []
        for sec, name, m in items:
            self.set_section(sec, m)
            if name and sec in ("subtitle_style", "channel_look", "render"):
                store.save_preset(self.shared, sec, name, m.model_dump())
                out.append(f"{sec}: applied and saved as preset '{name}'")
            else:
                out.append(f"{sec}: applied")
        return out

    def docs(self, section=None):
        if section == "visual_plan" and self.dir:                       # the AI copies beat numbers and shas from this table
            return spec.docs(section) + "\n\nBEATS (copy beat and sha exactly)\n" + self.beats_table()
        return spec.docs(section) if section else spec.all_docs()

    def presets(self, section):
        return store.list_presets(self.shared, section)

    def load_preset(self, section, name):
        m = spec.validate(section, store.load_preset(self.shared, section, name))
        self.set_section(section, m)
        return m

    def save_preset(self, section, name):
        store.save_preset(self.shared, section, name, self.get(section).model_dump())

    # ------------------------------------------------------------ visual plan -> scene plan
    def beats(self):
        """Beats of the open video. split_beats (text preparation) is the costly part and several callers ask in a row (cards, beat states), so the result is kept per (texts, pronunciations)
        and every caller gets its own copies (Beat is a mutable dataclass)."""
        self._need()
        texts, pron = [q["text"] for q in self.project["paragraphs"]], self.engine._pron()
        key = (tuple(texts), tuple(sorted(pron.items())))
        hit = getattr(self, "_beats_memo", None)
        if hit is None or hit[0] != key:
            hit = self._beats_memo = (key, beats_mod.split_beats(texts, pron))
        return [dataclasses.replace(b) for b in hit[1]]

    def beats_table(self):
        return beats_mod.table(self.beats())

    def start_search(self, beat_ids=None, only_missing=False):
        """Starts the image search in the background (visual/job.py): picture records with no pick and a current sha. Returns the job's state dict.
        beat_ids: only these beats (a beat that has picks is not searched: clear its picks first, so a pick like '3.1' never changes meaning behind your back).
        only_missing: skip beats that already have current results (the Search button: 'it only searches beats without results')."""
        self._need()
        plan = self.sections.get("visual_plan")
        if plan is None:
            raise ValueError("no visual_plan yet: paste one (see docs('visual_plan'))")
        with self.lock:
            self._no_search("starting another search")
            beats = self.beats()
            skip = set()
            if only_missing:
                meta = search_mod.read_meta(os.path.join(self.dir, "visual", search_mod.META_NAME))
                have, stale = self._candidates(), set(search_mod.stale_beats(meta, beats))
                skip = {b.id for b in beats if have.get(str(b.id)) and b.id not in stale}
            todo, sources, warnings = search_mod.plan_todo(beats, plan, self.get("channel_look").sources, ids=beat_ids, skip=skip)
            skipped = len(search_mod.plan_todo(beats, plan, self.get("channel_look").sources, ids=beat_ids)[0]) - len(todo)          # beats left alone because they already have results
            with_picks = sum(1 for r in plan.beats if r.show == "picture" and r.picks and (beat_ids is None or r.beat in beat_ids))
            contact = self._contact()
            if not contact:
                warnings.append("no wikimedia_contact in settings.json: Wikimedia gets a generic User-Agent and may refuse it")
            self._sjob = job_mod.SearchJob(self.dir, todo, sources, beats, contact, self.lock, self._enq, warnings, skipped, with_picks,
                                           pinned={r.beat for r in plan.beats if r.picks}).start()
        return self._sjob.snapshot()

    def search_state(self):
        """{state: idle|running|done|cancelled|failed|interrupted, total, done, current, searched, warnings, error, cancelling, status {source: {state, text, retry_after}}}.
        Survives a page reload (memory) and an app restart (visual/search_job.json: a saved 'running' becomes 'interrupted')."""
        self._need()
        j = self._sjob
        if j is not None and j.d == self.dir:
            return j.snapshot()
        return job_mod.read_saved(self.dir) or {"state": "idle", "total": 0, "done": 0, "current": None, "searched": [], "warnings": [], "error": None,
                                                 "cancelling": False, "started": None, "finished": None, "status": {}, "skipped": 0, "with_picks": 0, "activity": None}

    def cancel_search(self):
        """True if a running search was told to stop (it ends at the next wait or beat; finished beats are kept)."""
        return bool(self._sjob and self._sjob.cancel())

    def search_visuals(self):
        """Blocking search (tests, scripts): start_search, wait, same result shape as before. The UI uses start_search/search_state."""
        self.start_search()
        j = self._sjob
        j.join()
        if j.info["state"] == "failed":
            raise ValueError(j.info["error"])
        return {"searched": j.info["searched"], "status": j.status, "warnings": j.info["warnings"]}

    def _contact(self):
        return search_mod.read_contact(SETTINGS_FILE, os.path.join(self.shared, "settings.json"))

    def save_candidates(self, cands):
        """Search results {beat_id: [candidate, ...]} (finder.run's candidates.json) that visual_plan picks like '12.3' refer to."""
        self._need()
        if not isinstance(cands, dict) or not all(isinstance(v, list) for v in cands.values()):
            raise ValueError("candidates must be {beat_id: [candidate, ...]}")
        store.atomic_write_json(os.path.join(self.dir, "visual", "candidates.json"), {str(k): assets.clean_candidates(v) for k, v in cands.items()})
        self._enq("visual/candidates.json")

    # ------------------------------------------------------------ visuals: undo, states, packets
    def _prev_path(self, name):
        return os.path.join(self.dir, "visual", name)

    def can_undo_plan(self):
        self._need()
        return os.path.exists(self._prev_path("visual_plan.prev.json"))

    def undo_visual_plan(self):
        """Puts the visual_plan from before the last apply back (depth 1: the file is removed, so a second press has nothing to do)."""
        self._need()
        p = self._prev_path("visual_plan.prev.json")
        if not os.path.exists(p):
            raise ValueError("nothing to undo: no earlier visual_plan is kept")
        with self.lock:
            with open(p, encoding="utf-8") as f:
                model = spec.validate("visual_plan", json.load(f))
            self._skip_prev = True
            try:
                self.set_section("visual_plan", model)
            finally:
                self._skip_prev = False
            os.remove(p)
        return model

    def can_restore_scene_plan(self):
        self._need()
        return os.path.exists(self._prev_path("scene_plan.prev.json"))

    def restore_scene_plan(self):
        """Puts the scene plan from before the last compile back (also refused while a search runs, like any scene_plan change)."""
        self._need()
        p = self._prev_path("scene_plan.prev.json")
        if not os.path.exists(p):
            raise ValueError("no previous scene plan is kept")
        with open(p, encoding="utf-8") as f:
            model = spec.validate("scene_plan", json.load(f))
        self._check_idle("restoring the scene plan")
        self.set_section("scene_plan", model)
        return model

    def set_picks(self, beat, picks):
        """Sets the picks of one picture record (ids like '3.2' from this beat's results). Does not count as an 'apply' for Undo. Refused while a search runs."""
        self._need()
        self._no_search("changing picks")
        with self.lock:
            plan = self.sections.get("visual_plan")
            if plan is None:
                raise ValueError("no visual_plan yet: paste one in step 2")
            rec = next((r for r in plan.beats if r.beat == beat), None)
            cur = {b.id: b.sha for b in self.beats()}
            if rec is None or beat not in cur:
                raise ValueError(f"beat {beat} has no record in the visual_plan")
            if rec.show != "picture":
                raise ValueError(f"beat {beat} shows a {rec.show}, not a picture: it takes no picks")
            if rec.sha != cur[beat]:
                raise ValueError(f"beat {beat}: the script text changed after this record was made: redo the record first")
            pool = self._candidates().get(str(beat)) or []
            look = self.get("channel_look")
            for p in picks:
                pb, pn = p.split(".")
                if int(pb) != beat or not 1 <= int(pn) <= len(pool):
                    raise ValueError(f"pick {p} is not one of beat {beat}'s {len(pool)} results")
                why = compile_mod.candidate_problem(pool[int(pn) - 1], look)        # the same check compile_plan runs
                if why:
                    raise ValueError(f"Beat {beat}: pick {p}: {why}")
            data = plan.model_dump()
            next(r for r in data["beats"] if r["beat"] == beat)["picks"] = list(dict.fromkeys(picks))
            self._skip_prev = True
            try:
                self.set_section("visual_plan", spec.validate("visual_plan", data))
            finally:
                self._skip_prev = False

    def ensure_sheet(self, beat_id):
        """Path of the beat's contact sheet; builds it when the file is missing (sheets are regenerable and not Drive-synced). None when the beat has no results."""
        self._need()
        path = os.path.join(self.dir, "visual", "sheets", f"contact_{beat_id}.png")
        if os.path.exists(path):
            return path
        cands = self._candidates().get(str(beat_id))
        beat = next((b for b in self.beats() if b.id == beat_id), None)
        if not cands or beat is None:
            return None
        os.makedirs(os.path.dirname(path), exist_ok=True)
        finder.contact_sheet({"id": beat_id, "text": beat.text}, cands, path, get=net.Client(self._contact()).get_raw)
        return path

    def stale_search_beats(self):
        self._need()
        return search_mod.stale_beats(search_mod.read_meta(os.path.join(self.dir, "visual", search_mod.META_NAME)), self.beats())

    def plan_problems(self, allow_gaps=False):
        """compile_plan's problems for the current plan (strict unless allow_gaps), nothing written. [] when there is no visual_plan."""
        self._need()
        plan = self.sections.get("visual_plan")
        if plan is None:
            return []
        pron = self.engine._pron()
        words = {i: beats_mod.words_of(q["text"], pron) for i, q in enumerate(self.project["paragraphs"], 1)}
        return compile_mod.compile_plan(plan, self.beats(), words, self._candidates(), self.get("channel_look"), allow_gaps=allow_gaps, media=self._media_by_id())[1]

    def beat_states(self):
        """{beat id: BeatState(state, detail)} derived from files and the plan (visual/state.py)."""
        self._need()
        beats = self.beats()
        plan = self.sections.get("visual_plan")
        meta = search_mod.read_meta(os.path.join(self.dir, "visual", search_mod.META_NAME))
        return state_mod.derive(beats, plan, self._candidates(), set(search_mod.stale_beats(meta, beats)), self.plan_problems())

    def beats_view(self, problems_only=False):
        """[{id, paragraph, text, est_s, start_est_s, state, detail}] for the Beats table. start_est_s is the cumulative estimate (no voice yet)."""
        self._need()
        st, t, rows = self.beat_states(), 0.0, []
        for b in self.beats():
            if not problems_only or st[b.id].state != state_mod.OK:
                rows.append({"id": b.id, "paragraph": b.paragraph, "text": b.text, "est_s": b.est_s, "start_est_s": round(t, 1), "state": st[b.id].state, "detail": st[b.id].detail})
            t += b.est_s
        return rows

    def contact_set(self):
        return bool(self._contact())

    def plan_packet(self):
        self._need()
        return packets_mod.plan_packet(self.project["title"], self.beats(), self.get("channel_look"), self.contact_set())

    def picks_packet(self):
        self._need()
        plan = self.sections.get("visual_plan")
        if plan is None:
            raise ValueError("no visual_plan yet: paste one in step 2")
        return packets_mod.picks_packet(self.project["title"], self.beats(), plan, self._candidates())

    # ------------------------------------------------------------ user media (studio/media.py): pictures, GIFs, clips the user made or generated
    def media(self):
        """The registry of this video's media (<video>/media.json + <video>/media/). Files are queued for the Drive copy; posters and previews are rebuilt on demand."""
        self._need()
        return media_mod.Registry(self.dir, enq=self._enq, lock=self.lock)

    # ---- app-only review state (never pasteable): <video>/review.json
    def review(self):
        self._need()
        try:
            with open(os.path.join(self.dir, "review.json"), encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_review(self, d):
        store.atomic_write_json(os.path.join(self.dir, "review.json"), d)
        self._enq("review.json")

    def set_no_label(self, media_id, on=True):
        """The explicit tick 'show this photoreal AI media WITHOUT an on-screen label' (stored in review.json, app-only)."""
        self._need()
        if self.media().get(media_id) is None:
            raise ValueError(f"there is no media {media_id}")
        with self.lock:
            d = self.review()
            ids = [x for x in d.get("no_label", []) if x != media_id] + ([media_id] if on else [])
            self._save_review({**d, "no_label": sorted(ids)})

    def media_blockers(self, plan):
        """['scene N: ...'] reasons a render must not start because of the user's media: missing entry or file, origin / AI class not chosen, photoreal AI without a label."""
        out, seen, by_id, no_label = [], set(), self._media_by_id(), set(self.review().get("no_label", []))
        for n, sc in enumerate(plan.scenes if plan else [], 1):
            if not sc.media or sc.media.id in seen:
                continue
            mid = sc.media.id
            seen.add(mid)
            e = by_id.get(mid)
            if e is None:
                out.append(f"scene {n}: media {mid} is not in this video's media list")
            elif not os.path.exists(os.path.join(self.dir, e["file"])):
                out.append(f"scene {n}: the file of media {mid} is missing from the project (upload it again)")
            elif not e.get("origin") or not e.get("ai_class"):
                out.append(f"scene {n}: media {mid}: choose where it comes from (origin) and whether it is AI (AI class)")
            elif e["ai_class"] == "photoreal" and not (e.get("label") or "").strip() and mid not in no_label:
                out.append(f"scene {n}: media {mid} is photoreal AI: give it an on-screen label, or tick 'no label'")
        return out

    def render_media(self, plan):
        """{id: {path, kind, probe, label, sha8}} for the media a scene plan uses (what the renderer needs; labels are read here so editing one needs no recompile)."""
        out = {}
        for sc in plan.scenes if plan else []:
            e = sc.media and self._media_by_id().get(sc.media.id)
            if e:
                out[e["id"]] = {"path": os.path.join(self.dir, e["file"]), "kind": e["kind"], "probe": e["probe"], "label": (e.get("label") or "").strip(),
                                "sha8": e["sha8"], "ai": e.get("ai_class") in ("photoreal", "stylised") or e.get("origin") in media_mod.AI_ORIGINS}
        return out

    def uses_ai_media(self, plan=None):
        plan = plan or self.sections.get("scene_plan")
        return any(m["ai"] for m in self.render_media(plan).values())

    def _media_by_id(self):
        return {e["id"]: {**e, "abs": os.path.join(self.dir, e["file"])} for e in self.media().items()} if self.dir else {}

    def import_media(self, path, **fields):
        """Copies an uploaded file into the project IMMEDIATELY (Gradio's temp file vanishes on restart), validates it and registers it. Raises media.MediaError (a ValueError)."""
        return self.media().import_file(path, **fields)

    # ------------------------------------------------------------ beat cards (the Visuals tab): one visual per beat, kept in the visual_plan
    def _placeholder(self, b):
        """A picture record without picks: the draft placeholder ('allow gaps' compiles it; a Final render refuses it). Its query is only the first words of the beat."""
        q = " ".join(b.text.split()[:6])[:80] or f"beat {b.id}"
        try:
            spec.validate("visual_plan", {"beats": [{"beat": b.id, "sha": b.sha, "show": "picture", "queries": [q]}]})
        except spec.SpecError:
            q = f"beat {b.id}"
        return {"beat": b.id, "sha": b.sha, "show": "picture", "queries": [q]}

    def edit_records(self, mutate):
        """Applies mutate(records_by_beat {id: dict}, beats {id: Beat}) to the visual_plan: every beat gets a record first (placeholders for beats without one, and a refreshed sha for a
        placeholder whose text changed). Does not count as an 'apply' for Undo. Raises ValueError/SpecError when the result is invalid; nothing changes then."""
        self._need()
        with self.lock:
            self._no_search("changing the visuals")
            beats = {b.id: b for b in self.beats()}
            plan = self.sections.get("visual_plan")
            recs = {r["beat"]: r for r in (plan.model_dump(exclude_none=True)["beats"] if plan else [])}
            for bid, b in beats.items():
                r = recs.get(bid)
                if r is None or (r["sha"] != b.sha and r["show"] == "picture" and not r.get("picks")):
                    recs[bid] = self._placeholder(b)
            before = {bid: (r, r.get("lower_third")) for bid, r in recs.items()}
            mutate(recs, beats)
            for bid, (old, bar) in before.items():                     # a lower third belongs to the words, not the picture: it stays when the visual is replaced
                new = recs.get(bid)
                if bar and new is not None and new is not old and "lower_third" not in new:
                    new["lower_third"] = bar
            model = spec.validate("visual_plan", {"beats": [recs[i] for i in sorted(recs) if i in beats]})
            self._skip_prev = True
            try:
                self.set_section("visual_plan", model)
            finally:
                self._skip_prev = False
            return model

    def set_beat_media(self, beat, media_id, **adjust):
        """Shows the registered media on this beat. adjust: media_fit, media_in_s, media_mode, claim (kept from the old record when not given)."""
        if self.media().get(media_id) is None:
            raise ValueError(f"there is no media {media_id}")

        def mut(recs, beats):
            if beat not in beats:
                raise ValueError(f"the script has no beat {beat}")
            old = recs[beat]
            keep = {k: old[k] for k in ("media_fit", "media_in_s", "media_mode", "claim", "note") if k in old and old.get("show") == "media"}
            keep.setdefault("claim", old.get("claim"))
            recs[beat] = {"beat": beat, "sha": beats[beat].sha, "show": "media", "media_id": media_id, **{k: v for k, v in {**keep, **adjust}.items() if v is not None}}
        return self.edit_records(mut)

    def set_beat_card(self, beat, title, text=""):
        def mut(recs, beats):
            recs[beat] = {"beat": beat, "sha": beats[beat].sha, "show": "card", "card": {"title": title, "text": text}}
        return self.edit_records(mut)

    def set_beat_card_doc(self, beat, doc):
        """A layered card (studio/cards.py) on this beat. title / text mirror its first two text layers (the old two-field record, so older readers still see a card)."""
        from . import cards
        clean, errs, _ = cards.validate(doc)
        if clean is None:
            raise ValueError("the card is not valid: " + "; ".join(f"{e['path']}: {e['msg']}" for e in errs[:3]))
        gone = cards.missing_media(clean, {e["id"] for e in self.media().items()})
        if gone:
            raise ValueError("an image layer shows a picture that is not in this video (any more); choose another or delete the layer")
        title, text = cards.title_text(clean)

        def mut(recs, beats):
            recs[beat] = {"beat": beat, "sha": beats[beat].sha, "show": "card", "card": {"title": title, "text": text, "doc": clean}}
        return self.edit_records(mut)

    def set_beat_diagram(self, beat, diagram):
        def mut(recs, beats):
            recs[beat] = {"beat": beat, "sha": beats[beat].sha, "show": "diagram", "diagram": diagram}
        return self.edit_records(mut)

    def set_beat_diagram_doc(self, beat, doc):
        """A nodes/links diagram from the Diagram editor: the doc is stored beside its compiled element spec (the renderer only ever sees the spec)."""
        from . import diagram_doc
        clean, errs = diagram_doc.validate(doc)
        if clean is None:
            raise ValueError("the diagram is not valid: " + "; ".join(f"{e['path']}: {e['msg']}" for e in errs[:3]))
        spec, cerrs, _w = diagram_doc.compile_checked(clean)
        if spec is None:
            raise ValueError("the diagram cannot be drawn: " + "; ".join(cerrs[:3]))

        def mut(recs, beats):
            recs[beat] = {"beat": beat, "sha": beats[beat].sha, "show": "diagram", "diagram": spec, "diagram_doc": clean}
        return self.edit_records(mut)

    def clear_beat(self, beat):
        """Back to the draft placeholder (no visual chosen)."""
        def mut(recs, beats):
            recs[beat] = self._placeholder(beats[beat])
        return self.edit_records(mut)

    def adjust_beat(self, beat, **fields):
        """media_fit / media_in_s / media_mode / claim / lower_third of a beat's record (claim and lower_third also for non-media beats). None clears media_mode, claim and lower_third."""
        def mut(recs, beats):
            r = recs[beat]
            for k, v in fields.items():
                if k not in ("media_fit", "media_in_s", "media_mode", "claim", "lower_third"):
                    raise ValueError(f"cannot adjust '{k}'")
                if k.startswith("media_") and r["show"] != "media":
                    raise ValueError(f"beat {beat} does not show media")
                if v is None or v == "":
                    r.pop(k, None)
                else:
                    r[k] = v
        return self.edit_records(mut)

    def confirm_beat(self, beat):
        """The script text of this beat changed: confirm the visual still fits (refreshes the record's sha)."""
        def mut(recs, beats):
            recs[beat]["sha"] = beats[beat].sha
        return self.edit_records(mut)

    def attach_media(self, beat, path, replace=True, **fields):
        """Upload -> registry -> this beat. Replacing drops the old media when no other beat uses it. fields go to the registry (origin, ai_class, label, tool_note, licence_note, prompt_text)."""
        old = next((r.media_id for r in (self.sections.get("visual_plan").beats if "visual_plan" in self.sections else []) if r.beat == beat and r.show == "media"), None)
        e = self.import_media(path, **fields)
        try:
            self.set_beat_media(beat, e["id"])
        except Exception:
            self.media().remove(e["id"])                         # a failed attach must not leave an orphan upload behind
            raise
        if old and replace:
            self.drop_media_if_unused(old)
        return e

    def media_users(self, media_id):
        plan = self.sections.get("visual_plan")
        return [r.beat for r in (plan.beats if plan else []) if r.show == "media" and r.media_id == media_id]

    def drop_media_if_unused(self, media_id):
        if self.media().get(media_id) is not None and not self.media_users(media_id):
            self.media().remove(media_id)
            return True
        return False

    def remove_beat_media(self, beat):
        """'Remove': the beat goes back to the placeholder and its media file is deleted when no other beat uses it."""
        plan = self.sections.get("visual_plan")
        old = next((r.media_id for r in (plan.beats if plan else []) if r.beat == beat and r.show == "media"), None)
        self.clear_beat(beat)
        if old:
            self.drop_media_if_unused(old)

    # ---- prompts and per-video media preferences (app-only: <video>/media_prefs.json)
    def media_prefs(self):
        self._need()
        d = store.read_json(os.path.join(self.dir, "media_prefs.json"), {})          # damaged: kept as .damaged, the operation is refused (B4)
        tool = d.get("tool") if d.get("tool") in prompts_mod.TOOLS else prompts_mod.DEFAULT_TOOL
        txt = prompts_mod.clean_look(d.get("look", ""))
        if not txt:                                                        # v3-07: derived on READ only from the video's chosen look (looks.py); media_prefs.json is never written for it
            from . import looks as looks_mod
            ch = looks_mod.snapshot(self)
            if ch:
                txt = prompts_mod.clean_look(looks_mod.look_block(ch["look"]))
        return {"tool": tool, "look": txt}

    def set_media_prefs(self, tool=None, look=None):
        cur = self.media_prefs()
        if tool is not None:
            if tool not in prompts_mod.TOOLS:
                raise ValueError(f"unknown tool '{tool}'")
            cur["tool"] = tool
        if look is not None:
            cur["look"] = prompts_mod.clean_look(look)
        store.atomic_write_json(os.path.join(self.dir, "media_prefs.json"), cur)
        self._enq("media_prefs.json")
        return cur

    def beat_prompt(self, beat_id, prefs=None):
        pr = prefs or self.media_prefs()
        b = next((x for x in self.beats() if x.id == beat_id), None)
        if b is None:
            raise ValueError(f"the script has no beat {beat_id}")
        return prompts_mod.build_prompt(pr["tool"], b.text, pr["look"], self.get("render").aspect, b.est_s if pr["tool"] == "flow_video" else None)

    def prompts_packet(self):
        self._need()
        pr = self.media_prefs()
        return prompts_mod.prompts_packet(self.project["title"], pr["tool"], self.beats(), pr["look"], self.get("render").aspect)

    def _candidates(self):
        cp = os.path.join(self.dir, "visual", "candidates.json")
        if os.path.exists(cp):
            with open(cp, encoding="utf-8") as f:
                return json.load(f)
        return {}

    def pick_checks(self):
        """Warn-level checks of the current picks (low resolution, same image twice): [PickWarning(code, text, beat)]. Empty without a visual_plan."""
        self._need()
        plan = self.sections.get("visual_plan")
        if plan is None:
            return []
        return checks_mod.pick_warnings(plan, self._candidates(), render.frame_size(self.get("render")))

    def compile_visuals(self, allow_gaps=False):
        """visual_plan -> scene_plan. Returns {"written": bool, "problems": [Problem(level, text, beat)], "scenes": int, "draft": bool, "gaps": [beat ids], "credits": [CC-BY lines]};
        with any 'block' problem nothing is written. allow_gaps=True (draft): a picture beat without a pick becomes a flagged placeholder; the result is stamped draft
        and a Final render refuses it (check_ready)."""
        self._need()
        with self.lock:
            self._check_idle("compiling visuals")
            plan = self.sections.get("visual_plan")
            if plan is None:
                raise ValueError("no visual_plan yet: paste one (see docs('visual_plan'))")
            cands = self._candidates()
            pron = self.engine._pron()
            words = {i: beats_mod.words_of(q["text"], pron) for i, q in enumerate(self.project["paragraphs"], 1)}
            sp, problems = compile_mod.compile_plan(plan, self.beats(), words, cands, self.get("channel_look"), allow_gaps=allow_gaps, media=self._media_by_id())
            problems = list(problems) + [compile_mod.Problem("warn", w.text, w.beat) for w in checks_mod.pick_warnings(plan, cands, render.frame_size(self.get("render")))]
            if sp is None:
                return {"written": False, "problems": problems, "scenes": 0, "draft": False, "gaps": [], "credits": []}
            model = spec.validate("scene_plan", sp)
            self._check_section("scene_plan", model)
            if "scene_plan" in self.sections:
                store.atomic_write_json(os.path.join(self.dir, "visual", "scene_plan.prev.json"), self.sections["scene_plan"].model_dump())
                self._enq("visual/scene_plan.prev.json")
            self.set_section("scene_plan", model)
            gaps = [sc.beat for sc in model.scenes if self._is_placeholder(sc)]
            return {"written": True, "problems": problems, "scenes": len(model.scenes), "draft": bool(gaps), "gaps": gaps, "credits": checks_mod.credit_lines(model)}

    @staticmethod
    def _is_placeholder(sc):
        return sc.asset is None and sc.generated is None and sc.media is None

    # ------------------------------------------------------------ timeline and images
    def _spans(self):
        return self.engine.paragraph_spans()

    def timeline(self, plan=None):
        self._need()
        plan = plan or (self.get("scene_plan") if "scene_plan" in self.sections else None)
        spans = self._spans()
        if not spans:
            return [], ["no paragraph has finished audio yet"]
        if plan is None:
            return [], ["no scene plan yet: paste one, or ask an AI using the scene_plan instructions"]
        return timeline.resolve(plan, spans, self.get("channel_look"), total=spans[-1]["end"], media=self._media_by_id())

    def _disallowed(self, plan):
        """['scene N: ...'] for assets that channel_look no longer allows (the look can change after the plan was written)."""
        look, out = self.get("channel_look"), []
        for n, sc in enumerate(plan.scenes if plan else [], 1):
            a = sc.asset
            if a and a.source not in look.sources:
                out.append(f"scene {n}: source '{a.source}' is no longer allowed by channel_look.sources")
            elif a and a.licence not in look.licences:
                out.append(f"scene {n}: licence '{a.licence}' is no longer allowed by channel_look.licences")
        return out

    def fetch_images(self, on_status=None, plan=None):
        """Downloads every asset in the plan, writes rights.json. Returns (paths by scene number, rights entries, problems)."""
        self._need()
        plan = plan or self.sections.get("scene_plan")
        if not plan:
            raise ValueError("no scene plan")
        paths, rights, problems = {}, [], []
        folder = os.path.join(self.dir, "images")
        bad = self._disallowed(plan)
        problems += bad
        for n, sc in enumerate(plan.scenes, 1):
            if not sc.asset or any(t.startswith(f"scene {n}: ") for t in bad):
                continue
            a = sc.asset.model_dump()
            try:
                p = assets.fetch(a, folder, contact=self._contact())
            except Exception as e:
                problems.append(f"scene {n}: could not fetch ({e})")
                continue
            paths[n] = p
            ent = assets.rights_entry(a, p)
            rights.append(ent)
            fw, fh = render.frame_size(self.get("render"))
            vertical = fh > fw                                          # a vertical frame is filled by the picture's HEIGHT, so judge the short side
            if (min(ent["size_px"]) if vertical else max(ent["size_px"])) < (SOFT_MIN_PX or int(0.8 * (fh if vertical else fw))):
                problems.append(f"scene {n}: only {ent['size_px'][0]}x{ent['size_px'][1]} px, may look soft with a slow zoom")
            if on_status:
                on_status(n, len(plan.scenes))
        store.atomic_write_json(os.path.join(self.dir, "rights.json"), rights)
        self._enq("rights.json")
        for p in paths.values():
            self._enq(os.path.relpath(p, self.dir))
        return paths, rights, problems

    # ------------------------------------------------------------ render
    def check_ready(self, kind=None):
        """Plain list of what blocks or weakens a render, for the 'Before you render' checklist. [(level, text)], level block|warn.
        kind='final': scenes still without an image (placeholders, e.g. from a draft compile with allow_gaps) block it. Drafts only get the timeline's warning."""
        self._need()
        out = []
        snap = self.engine.snapshot()["paragraphs"]
        not_done = [i + 1 for i, p in enumerate(snap) if p["audio"] != "done"]
        if not_done:                                                    # an edited paragraph is reset to 'queued': its old audio must not ship under new text
            out.append(("block", f"paragraph(s) {', '.join(map(str, not_done))} have no finished audio (generate the voice first)"))
        ep = os.path.join(self.dir, "episode.wav")
        if not os.path.exists(ep):
            out.append(("block", "no combined audio yet (generate the voice first)"))
        elif not not_done:
            newest = max((os.path.getmtime(store.safe_join(self.dir, q["audio_file"])) for q in self.project["paragraphs"] if q.get("audio_file")), default=0)
            if os.path.getmtime(ep) < newest - 1:
                out.append(("block", "the combined audio is older than a paragraph's audio: press Generate voice again to rebuild it"))
        if not self.engine.global_words():
            out.append(("warn", "no word timings: captions will be missing"))
        out += [("block", t) for t in self._disallowed(self.sections.get("scene_plan"))]
        out += [("block", t) for t in self.media_blockers(self.sections.get("scene_plan"))]
        plan = self.sections.get("scene_plan")
        gaps = [n for n, sc in enumerate(plan.scenes, 1) if self._is_placeholder(sc)] if plan else []
        if gaps and kind == "final":
            out.append(("block", f"scene(s) {', '.join(map(str, gaps))} still have no image (placeholder): pick images and compile again; a draft compile with gaps is not for a final render"))
        segs, warns = self.timeline()
        if not segs:
            out += [("block", w) for w in warns]
        else:
            out += [("warn", w) for w in warns]
        rs = self.get("render")
        if rs.aspect == "9:16":
            total = (segs[-1].end if segs else 0) + rs.outro_s
            if total > SHORTS_MAX_S:                                    # YouTube Help 15424877: square or vertical, up to three minutes (for uploads after 2024-10-15)
                out.append(("warn", f"{total:.0f} s is over 3 minutes: YouTube only classifies vertical or square videos up to 3 minutes as Shorts"))
            if rs.resolution == "1440p":
                out.append(("warn", "YouTube's Shorts help lists 1080p as the maximum resolution for Shorts"))
        return out

    def render(self, kind="draft", blocking=False):
        """Starts a render in the background. kind: 'draft' (480p, fast) or 'final' (render section settings)."""
        self._need()
        blocks = [t for lv, t in self.check_ready(kind) if lv == "block"]
        if blocks:
            raise ValueError("cannot render: " + "; ".join(blocks))
        with self.lock:
            if self._rt and self._rt.is_alive():
                raise ValueError("a render is already running")
            self._cancel.clear()
            self.render_state = {"state": "running", "progress": 0.0, "error": None, "out": None, "kind": kind, "seconds": None, "t0": time.time()}
            self._rt = threading.Thread(target=self._render_job, args=(kind,), daemon=True)
            self._rt.start()
        if blocking:
            self._rt.join()
        return self.render_state

    def cancel_render(self):
        self._cancel.set()

    def _render_job(self, kind):
        t0 = time.time()
        try:
            rs = self.get("render")
            if kind == "draft":
                rs = rs.model_copy(update={"resolution": "480p", "x264_preset": "veryfast", "crf": 28})
            plan = self.sections.get("scene_plan")                      # one snapshot: a compile between the two reads must not mix two plans
            segs, _ = self.timeline(plan)
            paths, _, problems = self.fetch_images(plan=plan)
            missing = [p for p in problems if "could not fetch" in p or "no longer allowed" in p]
            if missing:                                                 # never ship a dark card where an image should be
                raise RuntimeError("render stopped, images missing: " + "; ".join(missing))
            if rs.outro_s and kind != "draft":
                segs[-1].end += rs.outro_s
            W, H = render.frame_size(rs)
            words = [Word(t, s, e) for t, s, e in self.engine.global_words()]
            ass_path = os.path.join(self.dir, f"captions_{kind}.ass")
            with open(ass_path, "w", encoding="utf-8") as f:
                f.write(ass.build_ass(words, self.get("subtitle_style"), W, H) if words else "")
            out = os.path.join(self.dir, ("draft" if kind == "draft" else "final") + ("_vertical" if rs.aspect == "9:16" else "") + ".mp4")

            def prog(x):
                self.render_state["progress"] = x
            render.render(segs, os.path.join(self.dir, "episode.wav"), ass_path if words else None, out, rs, paths,
                          on_progress=prog, cancel=self._cancel.is_set, cache_dir=os.path.join(self.dir, "render_cache"), media=self.render_media(plan))
            self._enq(os.path.basename(out))
            self.render_state.update(state="done", out=out, seconds=round(time.time() - t0, 1))
        except Exception as e:
            self.render_state.update(state="cancelled" if "cancelled" in str(e) else "failed", error=str(e), seconds=round(time.time() - t0, 1))

    def style_preview(self, sample=None):
        """PNG of the current caption style on the first available image (or a dark card), so a style can be judged without a render."""
        self._need()
        import subprocess
        st = self.get("subtitle_style")
        text = sample or (self.project["paragraphs"][0]["text"] if self.project["paragraphs"] else "Sample caption text")
        toks = text.split()[:14] or ["Sample"]
        words = [Word(w, 0.2 + i * 0.3, 0.2 + i * 0.3 + 0.25) for i, w in enumerate(toks)]
        t = 0.2 + 0.3 * (len(toks) // 2) + 0.1                                    # a moment mid-sentence: some words spoken, some not
        W, H = render.frame_size(self.get("render").model_copy(update={"resolution": "720p"}))
        ap, out = os.path.join(self.dir, "style_preview.ass"), os.path.join(self.dir, "style_preview.png")
        with open(ap, "w", encoding="utf-8") as f:
            f.write(ass.build_ass(words, st, W, H))
        imgs = os.path.join(self.dir, "images")
        pic = next((os.path.join(imgs, n) for n in sorted(os.listdir(imgs))), None) if os.path.isdir(imgs) else None
        src = (["-loop", "1", "-i", pic] if pic else ["-f", "lavfi", "-i", f"color=c=0x3a3631:s={W}x{H}"])
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}," if pic else "") + render.ass_filter(ap)
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *src, "-vf", vf, "-ss", f"{t:.2f}", "-frames:v", "1", out], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("preview failed: " + r.stderr[-400:])
        return out

    # ------------------------------------------------------------ package
    def credit_entries(self):
        """Credit lines come from the scene plan itself (always current), not from rights.json (which only exists after a render and goes stale)."""
        plan = self.sections.get("scene_plan")
        keys = ("source", "id", "title", "creator", "licence", "credit", "page_url")
        out = [{k: getattr(sc.asset, k) for k in keys} for sc in (plan.scenes if plan else []) if sc.asset]
        vp = self.sections.get("visual_plan")
        used = {r.media_id for r in (vp.beats if vp else []) if r.show == "media" and r.media_id}
        for e in self.media().items() if self.dir else []:                       # files that came from the Library carry their licence and credit (acceptance: it travels to Package)
            c = e.get("credit")
            if c and e["id"] in used:
                out.append({"source": c.get("source") or "Library", "id": e["id"], "title": c.get("title") or e.get("label") or e["id"], "creator": c.get("author") or "", "licence": c.get("licence") or "",
                            "credit": "", "page_url": c.get("url") or ""})
        st = self.get("render").soundtrack if self.dir else None
        if st is not None and st.music == "file":                       # a music file travels to the description with its stated licence
            out.append({"source": "Music", "id": os.path.basename(st.music_file), "title": os.path.basename(st.music_file), "creator": "",
                        "licence": st.music_licence, "credit": st.music_credit, "page_url": ""})
        return out

    def package_text(self):
        self._need()
        pk = self.sections.get("package")
        if not pk:
            raise ValueError("no package yet: paste a package section (title, description, chapters)")
        sc = self.sections.get("script")
        spans = self._spans()
        duration = (spans[-1]["end"] + self.get("render").outro_s) if spans else None
        desc, problems = package.assemble(pk, self.credit_entries(), sc.sources if sc else (), duration, ai_note=self.uses_ai_media())
        if not sc or not sc.sources:
            problems.append("no sources listed: add `sources` to the script section (wrong dates and names are the main risk)")
        if not self.credit_entries():
            problems.append("the scene plan has no pictures, so the description has no image credits")
        return {"title": pk.title, "description": desc, "tags": pk.tags, "problems": problems}

    # ------------------------------------------------------------ info cards (opened on demand, never always visible)
    def info(self, paragraph=None):
        self._need()
        s = self.engine.snapshot()
        if paragraph is None:
            return {"video": self.project["folder"], "voice": self.project["voice_id"], "paragraphs": len(s["paragraphs"]),
                    "audio_done": sum(1 for p in s["paragraphs"] if p["audio"] == "done"), "engine": s["state"], "eta_s": s["eta_s"],
                    "drive_sync": s["sync"], "drive_pending": s["sync_pending"], "render": dict(self.render_state),
                    "generation_seconds_total": round(sum(p["gen"] for p in s["paragraphs"]), 1),
                    "sections_dropped_on_open": list(self.dropped)}
        if not 0 <= paragraph < len(s["paragraphs"]):
            raise ValueError(f"paragraph {paragraph + 1} does not exist (the video has {len(s['paragraphs'])})")
        q, p = self.project["paragraphs"][paragraph], s["paragraphs"][paragraph]
        return {"paragraph": paragraph + 1, "characters": len(q["text"]), "audio": p["audio"], "check": p["check"], "subtitles": p["subs"],
                "duration_s": p["duration"], "generation_seconds": round(p["gen"], 1), "attempts": q.get("iters"),
                "check_result": q.get("check_result")}
