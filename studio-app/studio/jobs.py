"""Job engine: runs audio -> check -> subtitles -> export, paragraph by paragraph, in a background thread.

Rules this implements (all from the user's requirements):
- Every stage reads its on/off switch (per paragraph) right BEFORE it starts, so switches can change mid-run.
- Pause and "stop after this paragraph" act at a paragraph boundary. "Stop now" aborts the paragraph being
  generated (needs the progress hook) and discards it. A running stage is never left half-written on disk.
- Everything finished is saved (project.json + audio files) so a Colab reset can resume from disk.
- A failure halts the run with a readable message; nothing already finished is lost.
Dependencies are injected (tts, checker, aligner) so this runs and is tested on CPU with fakes.
"""
import hashlib
import os
import shutil
import subprocess
import threading
import time

import numpy as np

from . import align as alignmod
from . import audio, check, estimate, splitter, store, subtitles, textprep
from .progress_hook import Cancelled

STAGES = ("audio", "check", "subs")


class Engine:
    def __init__(self, project, project_dir, tts, checker=None, aligner=None, sync=None, calib=None, clock=time.monotonic):
        self.p, self.dir = project, project_dir
        self.tts, self.checker, self.aligner, self.sync = tts, checker, aligner, sync
        self.calib = calib or (estimate.Calibration.from_dict(project["calibration"]) if project.get("calibration") else estimate.Calibration())
        self.clock = clock
        self.lock = threading.RLock()
        self._spoken_cache = {}
        self._sr = 48000                                  # fallback rate for silence-only paragraphs (VoxCPM2 output rate)
        self.state = "idle"                       # idle | running | paused | done | halted
        self.thread = None
        self._cancel_now = threading.Event()
        self._pause_req = False
        self._stop_req = None                     # None | "after" | "now"
        self.error = None
        self.cur = None                           # {"pi": int, "stage": str}
        self.log = []
        n = len(project["paragraphs"])
        self.st = [{"audio": "queued", "check": "queued", "subs": "queued"} for _ in range(n)]
        self.gen = [0.0] * n
        self._iters = [0] * n
        self.on_audio_done = None                 # callback(pi) after a clip's wav was written (v3-05: the Voice step records it as a take)
        self.jobs_log = []                        # v3-05 queue panel: {pi, t0, t1, state running|done|failed|stopped, id}; times are time.time() seconds
        self._job_seq = 0
        self._resume_scan()

    # ---------------- public controls ----------------
    def start(self):
        with self.lock:
            if self.state == "running":
                return
            self.state, self.error = "running", None
            self._refresh_stale()
            self._pause_req, self._stop_req = False, None
            self._cancel_now.clear()
            self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def join(self, timeout=30):
        if self.thread:
            self.thread.join(timeout)

    def request_pause(self):
        with self.lock:
            self._pause_req = True
            self._say("Pausing after this paragraph")

    def request_stop(self, mode="after"):
        with self.lock:
            self._stop_req = mode
            if mode == "now":
                self._cancel_now.set()
            self._say("Stopping after this paragraph" if mode == "after" else "Stopping now")

    def set_flag(self, index, stage, value):
        """index=None applies to every paragraph. Read by each stage just before it starts."""
        with self.lock:
            targets = self.p["paragraphs"] if index is None else [self.p["paragraphs"][index]]
            for q in targets:
                q["flags"][stage] = bool(value)
            self._save()

    def set_flags(self, wanted, stage="audio"):
        """Many switches in ONE save: {paragraph index: bool}. (set_flag saves project.json once per call; with hundreds of paragraphs that made 'Make clip' slow.)"""
        with self.lock:
            for i, v in wanted.items():
                self.p["paragraphs"][i]["flags"][stage] = bool(v)
            self._save()

    def set_voice(self, voice_id, voice_sig, tts=None):
        """Another voice for the rest of the video: clips made with the old voice become outdated (their fingerprint no longer matches) and are queued again."""
        with self.lock:
            self.p["voice_id"], self.p["voice_sig"] = voice_id, voice_sig
            if tts is not None:
                self.tts = tts
            self._refresh_stale()
            self._save()

    def _job_start(self, pi):
        self._job_seq += 1
        j = {"id": self._job_seq, "pi": pi, "t0": time.time(), "t1": None, "state": "running"}
        self.jobs_log.append(j)
        del self.jobs_log[:-200]
        return j

    @staticmethod
    def _job_end(j, state):
        if j is not None and j["t1"] is None:
            j["t1"], j["state"] = time.time(), state

    # ---------------- state for the UI ----------------
    def snapshot(self):
        with self.lock:
            paras = []
            for i, q in enumerate(self.p["paragraphs"]):
                s = dict(self.st[i])
                for k in STAGES:
                    if not q["flags"][k] and s[k] not in ("done", "ok", "warn"):
                        s[k] = "off"
                paras.append({"audio": s["audio"], "check": s["check"], "subs": s["subs"], "gen": self.gen[i],
                              "duration": q.get("duration")})
            return {"state": self.state, "error": self.error, "current": dict(self.cur) if self.cur else None,
                    "paragraphs": paras, "overall": self._overall(), "eta_s": self._eta(),
                    "log": list(self.log[-50:]), "sync": self.sync.state if self.sync else "ok",
                    "sync_pending": len(self.sync.pending) if self.sync else 0}

    def _expected_audio(self, q):
        """Seconds of audio expected, from SPOKEN characters (numbers/pronunciations expanded) plus pauses (rule 14)."""
        pron = self._pron()
        key = (q["text"], tuple(sorted(pron.items())))
        hit = self._spoken_cache.get(key)
        if hit is None:
            parts = textprep.prepare_paragraph(q["text"], pron)
            hit = self._spoken_cache[key] = (sum(len(pt.tts_text) for pt in parts),
                                             sum(pt.pause_after for pt in parts) + textprep.lead_pause(q["text"]))
        return estimate.estimate_audio_seconds(hit[0], self.calib, pauses=hit[1])

    def _overall(self):
        total = done = 0.0
        for i, q in enumerate(self.p["paragraphs"]):
            w = self._expected_audio(q)
            total += w
            done += w * (1.0 if self.st[i]["audio"] == "done" else self.gen[i])
        return done / total if total else 0.0

    def _eta(self):
        steps = self.p["settings"]["steps"]
        rem = 0.0
        for i, q in enumerate(self.p["paragraphs"]):
            if q["flags"]["audio"] and self.st[i]["audio"] != "done":
                rem += self._expected_audio(q) * (1.0 - self.gen[i])
        return estimate.estimate_generation_seconds(rem, steps, self.calib)

    # ---------------- internals ----------------
    def _say(self, msg):
        self.log.append({"t": time.strftime("%H:%M:%S"), "msg": msg})

    def _save(self):
        with self.lock:                                       # UI edits and the worker must not mutate the dict while it is written
            self.p["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            self.p["calibration"] = self.calib.to_dict()
            store.atomic_write_json(os.path.join(self.dir, "project.json"), self.p)
            self._enqueue("project.json")

    def set_setting(self, key, value):
        """Change a project setting (cfg, chunk size, shifts...). Audio made with other cfg/chunk size is queued again."""
        with self.lock:
            self.p["settings"][key] = value
            self._refresh_stale()
            self._save()

    def _enqueue(self, rel):
        if self.sync:
            self.sync.enqueue(rel)

    def _pron(self):
        """Automatic pronunciations first, then the user's own entries on top (user always wins)."""
        return {**self.p.get("auto_pronunciations", {}), **self.p.get("pronunciations", {})}

    def set_pronunciations(self, mapping):
        """The user's own respellings for this video (the Inspector's Voice section). Clips whose spoken text changes are queued again."""
        with self.lock:
            self.p["pronunciations"] = dict(mapping)
            self._refresh_stale()
            self._save()

    def set_auto_pronunciations(self, mapping):
        """Store automatically found pronunciations; paragraphs whose spoken text changes are queued again."""
        with self.lock:
            self.p["auto_pronunciations"] = dict(mapping)
            self._refresh_stale()
            self._save()

    def fingerprint(self, i):
        """What the audio depends on: the exact text sent to the model (after pronunciations/numbers/pauses) and the voice."""
        q = self.p["paragraphs"][i]
        parts = textprep.prepare_paragraph(q["text"], self._pron())
        S = self.p["settings"]
        raw = ("|".join(f"{pt.tts_text}~{pt.pause_after}" for pt in parts) + f"^{textprep.lead_pause(q['text'])}#{self.p.get('voice_id')}"
               f"#{self.p.get('voice_sig')}@{S.get('cfg', 2.0)}:{S.get('max_chunk_chars', store.DEFAULT_MAX_CHUNK_CHARS)}")
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]

    def _refresh_stale(self):
        """Audio made from different text/pronunciation/voice is outdated: queue just those paragraphs again."""
        for i, q in enumerate(self.p["paragraphs"]):
            if q.get("audio_file") and q.get("fingerprint") not in (None, self.fingerprint(i)):
                self._reset(i)
                self._say(f"Paragraph {i + 1} changed since it was generated; it will be generated again")

    def _reset(self, i):
        q = self.p["paragraphs"][i]
        q.update(audio_file=None, duration=None, iters=None, check_result=None, words=None, fingerprint=None)
        self.st[i] = {"audio": "queued", "check": "queued", "subs": "queued"}
        self.gen[i] = 0.0

    def update_text(self, i, text):
        with self.lock:
            self.p["paragraphs"][i]["text"] = text
            self._refresh_stale()
            self._save()

    def redo(self, i, stage="audio"):
        """Run a paragraph again from `stage` onward: audio -> check -> subs."""
        with self.lock:
            q = self.p["paragraphs"][i]
            if stage == "audio":
                self._reset(i)
                if not self.p["settings"].get("lock_seed"):          # 'lock seed' (Voice settings) keeps the seed: the same words come out the same way, as far as the model allows
                    q["seed"] = (q.get("seed") or 1000 + i) + 100    # otherwise a redo is a new take, not the same seed
            elif stage == "check":
                q.update(check_result=None, words=None)
                self.st[i].update(check="queued", subs="queued")
            else:
                q["words"] = None
                self.st[i]["subs"] = "queued"
            self._save()

    def adopt_audio(self, i, rel, duration, seed=None):
        """A take became the current clip (Voice step 'Use this'): point the paragraph at it. Its Whisper check and word timing belong to the OLD clip, so they are queued again."""
        with self.lock:
            q = self.p["paragraphs"][i]
            q.update(audio_file=rel, duration=duration, check_result=None, words=None, fingerprint=self.fingerprint(i))
            if seed is not None:
                q["seed"] = seed
            self.st[i] = {"audio": "done", "check": "queued", "subs": "queued"}
            self.gen[i] = 1.0
            self._save()
        self._enqueue(rel)

    def _resume_scan(self):
        done = store.scan_resume(self.p, self.dir)
        for i, ok in enumerate(done):
            if ok:
                self.st[i]["audio"], self.gen[i] = "done", 1.0
                q = self.p["paragraphs"][i]
                if q.get("check_result"):
                    self.st[i]["check"] = "ok" if q["check_result"]["ok"] else "warn"
                if q.get("words"):
                    self.st[i]["subs"] = "done"
        if any(done):
            self._say(f"Found {sum(done)} finished paragraph(s) on disk")
        self._refresh_stale()

    def _run(self):
        try:
            n = len(self.p["paragraphs"])
            for pi in range(n):
                q0 = self.p["paragraphs"][pi]
                before = (q0.get("audio_file"), q0.get("check_result") is None)
                for _ in range(3):                                # text edited while generating -> result discarded, try again
                    self._audio_stage(pi)
                    if self.st[pi]["audio"] != "queued":
                        break
                self._check_stage(pi)
                if (q0.get("audio_file"), q0.get("check_result") is None) != before:
                    self._save()                                  # only when this paragraph changed (a project of 2000 paragraphs was written 2000 times to make ONE clip)
                with self.lock:
                    if self._stop_req:
                        self.state = "idle"
                        self._say("Stopped")
                        return
                    if self._pause_req and pi < n - 1:
                        self.state = "paused"
                        self._say(f"Paused after paragraph {pi + 1}")
                        return
            self._subs_stage()
            self._export_stage()
            self._save()
            with self.lock:
                self.state, self.cur = "done", None
                self._say("All tasks finished")
        except Cancelled:
            with self.lock:
                self.state, self.cur = "idle", None
                self._say("Stopped")
                for j in self.jobs_log:
                    self._job_end(j, "stopped")
        except Exception as e:                                    # noqa: BLE001 - surface any failure to the UI
            with self.lock:
                self.state, self.error = "halted", f"{type(e).__name__}: {e}"
                for k, st in enumerate(self.st):                  # a failure after the model finished (disk full while writing the wav) must not leave a clip 'running' forever
                    if st["audio"] == "running":
                        st["audio"] = "failed"
                for j in self.jobs_log:
                    self._job_end(j, "failed")
                self._say(f"Halted: {self.error}")
                try:
                    self._save()
                except OSError:
                    pass

    # ---- stage: audio
    def _audio_stage(self, pi):
        q = self.p["paragraphs"][pi]
        with self.lock:
            if self.st[pi]["audio"] == "done":
                return
            if not q["flags"]["audio"]:                           # switch read now, not when the run started
                self.st[pi]["audio"] = "off"
                return
            self.st[pi]["audio"], self.gen[pi], self.cur = "running", 0.0, {"pi": pi, "stage": "audio"}
            self._say(f"Generating paragraph {pi + 1} of {len(self.p['paragraphs'])}")
            job = self._job_start(pi)
        S = self.p["settings"]
        with self.lock:
            fp = self.fingerprint(pi)                             # what this audio is being made from, fixed now
            parts = textprep.prepare_paragraph(q["text"], self._pron())
            lead = textprep.lead_pause(q["text"])
        chunks = []                                                # (text, pause_after_chunk)
        for part in parts:
            pieces = [c for c, _ in splitter.gen_parts(part.tts_text, S.get("max_chunk_chars", store.DEFAULT_MAX_CHUNK_CHARS))]
            for k, c in enumerate(pieces):
                chunks.append((c, part.pause_after if k == len(pieces) - 1 else S.get("chunk_gap", 0.12)))
        expected = [estimate.estimate_audio_seconds(len(c), self.calib) for c, _ in chunks]
        total_expected = sum(expected) or 1.0
        seed0 = q.get("seed") or (1000 + pi)
        q["seed"] = seed0
        try:
            out, sr, iters_total, speech_s, chars, wall = self._generate_chunks(pi, chunks, expected, total_expected, seed0, S)
        except Cancelled:
            with self.lock:
                self.st[pi]["audio"], self.gen[pi] = "queued", 0.0
                self._job_end(job, "stopped")
            raise
        except Exception:
            with self.lock:
                self.st[pi]["audio"] = "failed"
                self._job_end(job, "failed")
            raise
        sr = sr or self._sr
        self._sr = sr
        out = [audio.silence(lead, sr)] + out if lead else out
        wav = np.concatenate(out) if out else np.zeros(0, dtype=np.float32)
        rel = f"audio/p{pi + 1:02d}.wav"
        with self.lock:
            if fp != self.fingerprint(pi):                        # text/pronunciation/voice changed during generation
                self.st[pi]["audio"], self.gen[pi] = "queued", 0.0
                self._say(f"Paragraph {pi + 1} was edited while generating; the audio was discarded")
                self._job_end(job, "stopped")
                return
        audio.write_wav(store.safe_join(self.dir, rel), wav, sr)
        with self.lock:
            if fp != self.fingerprint(pi):                        # edited between the check and the write
                self.st[pi]["audio"], self.gen[pi] = "queued", 0.0
                self._job_end(job, "stopped")
                return
            q.update(audio_file=rel, duration=len(wav) / sr, iters=iters_total, fingerprint=fp,
                     gen_settings={"steps": S["steps"], "cfg": S.get("cfg", 2.0), "seed": seed0})
            self.calib.update(chars, speech_s, iters_total, wall_s=wall, steps=S["steps"])
            self.st[pi]["audio"], self.gen[pi] = "done", 1.0
            self._say(f"Paragraph {pi + 1} audio ready ({len(wav) / sr:.1f} s)")
            self._job_end(job, "done")
            self._save()                                          # the finished clip is durable at once (not only after the Whisper check): a kill right now loses nothing
        self._enqueue(rel)
        if self.on_audio_done:
            try:
                self.on_audio_done(pi)
            except Exception as e:                                # a take that could not be recorded must never fail the clip itself
                with self.lock:
                    self._say(f"Take of paragraph {pi + 1} not recorded: {e}")

    def _generate_chunks(self, pi, chunks, expected, total_expected, seed0, S):
        out, sr, iters_total, speech_s, chars, wall = [], None, 0, 0.0, 0, 0.0
        for k, (text, pause) in enumerate(chunks):
            pm = estimate.ProgressModel(expected[k], S["steps"], self.calib)
            t0, base = self.clock(), sum(expected[:k]) / total_expected
            counter = {"n": 0}

            def on_iter(n, pm=pm, t0=t0, base=base, w=expected[k] / total_expected, counter=counter):
                counter["n"] = n
                with self.lock:
                    self.gen[pi] = max(self.gen[pi], min(0.99, base + w * pm.fraction(self.clock() - t0, n)))

            samples, sr = self.tts(text, S["steps"], S.get("cfg", 2.0), seed0 + k, on_iter, self._cancel_now.is_set)
            wall += self.clock() - t0
            iters_total += counter["n"]
            speech_s += len(samples) / sr
            chars += len(text)
            out.append(samples)
            out.append(audio.silence(pause, sr))
        return out, sr, iters_total, speech_s, chars, wall

    # ---- stage: check
    def _check_stage(self, pi):
        q = self.p["paragraphs"][pi]
        with self.lock:
            if self.st[pi]["audio"] != "done" or self.st[pi]["check"] in ("ok", "warn"):
                return
            if not q["flags"]["check"] or self.checker is None:
                self.st[pi]["check"] = "off"
                self._say(f"Whisper check skipped for paragraph {pi + 1} (switched off)")
                return
            self.st[pi]["check"], self.cur = "running", {"pi": pi, "stage": "check"}
        parts = textprep.prepare_paragraph(q["text"], self._pron())
        expected = [w for part in parts for w in part.align_words]
        heard_text = self.checker(store.safe_join(self.dir, q["audio_file"]))
        res = check.compare(expected, heard_text, self._pron())
        with self.lock:
            q["check_result"] = {**res, "heard": heard_text}
            self.st[pi]["check"] = "ok" if res["ok"] else "warn"
            note = f", {len(res['soft'])} spelling note(s)" if res["soft"] else ""
            self._say(f"Whisper check paragraph {pi + 1}: " + ("matches script" + note if res["ok"] else f"{len(res['hard'])} difference(s)" + note))

    # ---- stage: subtitles
    def _offsets(self):
        gap, t, offs = self.p["settings"].get("pause", 0.6), 0.0, {}
        for i, q in enumerate(self.p["paragraphs"]):
            if self.st[i]["audio"] == "done" and q.get("duration") is not None:
                offs[i] = t
                t += q["duration"] + gap
        return offs

    def paragraph_spans(self, overrides=True):
        """Per finished paragraph on the combined timeline: {"index","start","end","words":[[text,start,end],..]}.
        `end` includes the pause after the paragraph (except the last) so spans are contiguous. sub_shift moves word STARTS earlier
        (positive = earlier, same sign as the preview slider); ends are moved only by sub_end_shift (default 0). `overrides=False` gives the raw aligner words (no user word edits). Measured on real
        audio: the aligner's starts run late but its ends match Whisper's, so shifting whole words would cut subtitles short."""
        S = self.p["settings"]
        gap, shift, end_shift = S.get("pause", 0.6), S.get("sub_shift", store.DEFAULT_SUB_SHIFT), S.get("sub_end_shift", 0.0)
        offs, spans, done = self._offsets(), [], sorted(self._offsets())
        for n, i in enumerate(done):
            q, off = self.p["paragraphs"][i], offs[i]
            words = []
            base = q.get("words") or []
            if overrides and base and q.get("audio_file"):             # v3-13: the user's word edits for this clip (subtitle_words.py); the same list feeds preview, SRT/VTT, words.json and the render
                from . import subtitle_words
                base = subtitle_words.override_for(self.dir, i, store.safe_join(self.dir, q["audio_file"])) or base
            for t, s, e in base:
                a = max(0.0, s + off - shift)
                words.append([t, a, max(a + 0.02, e + off - end_shift)])
            end = off + q["duration"] + (gap if n + 1 < len(done) else 0.0)
            spans.append({"index": i, "start": off, "end": end, "words": words})
        return spans

    def global_words(self):
        return [w for sp in self.paragraph_spans() for w in sp["words"]]

    def _subs_stage(self):
        if self.aligner is None:
            return
        for i in range(len(self.p["paragraphs"])):
            q = self.p["paragraphs"][i]
            with self.lock:                                            # switches and stop requests are re-read before EACH paragraph
                if self._stop_req or self._cancel_now.is_set():
                    raise Cancelled()
                if not (self.st[i]["audio"] == "done" and q["flags"]["subs"] and self.st[i]["subs"] != "done"):
                    continue
                self.st[i]["subs"], self.cur = "running", {"pi": i, "stage": "subs"}
            parts = textprep.prepare_paragraph(q["text"], self._pron())
            tokens = [t for part in parts for t in part.tokens]
            words = [w for t in tokens for w in t.align]
            if not words:                                              # e.g. only "12:30" or a pause marker: nothing to time
                with self.lock:
                    q["words"], self.st[i]["subs"] = [], "done"
                continue
            try:
                times = self.aligner(store.safe_join(self.dir, q["audio_file"]), words)
                alignmod.enforce_order(times)
            except alignmod.AlignmentError as e:                   # one bad paragraph must not stop the whole episode
                with self.lock:
                    q["words"], self.st[i]["subs"] = None, "failed"
                    self._say(f"Subtitles for paragraph {i + 1} failed: {e}")
                continue
            k, disp = 0, []
            for t in tokens:
                n = len(t.align)
                if n:
                    disp.append([t.display, times[k].start, times[k + n - 1].end])
                    k += n
                elif disp:                                         # punctuation-only token: keep it with the previous word
                    disp[-1][0] += " " + t.display
            with self.lock:
                q["words"] = disp
                self.st[i]["subs"] = "done"
        self.write_subtitle_files()

    def write_subtitle_files(self):
        """subtitles.srt/.vtt, words.json and preview.html from the CURRENT words (aligner words plus the user's word edits). Also called after a word edit on the Subtitles page."""
        allw = [subtitles.Word(t, s, e) for t, s, e in self.global_words()]
        if allw:
            opts = subtitles.Options(**self.p["settings"].get("sub_options", {}))
            cues = subtitles.build_cues(allw, opts)
            problems = subtitles.validate_cues(cues, opts)
            fmt = self.p["settings"].get("sub_format", "srt")
            for ext, fn in (("srt", subtitles.to_srt), ("vtt", subtitles.to_vtt)):
                if fmt in (ext, "both"):
                    with open(store.safe_join(self.dir, f"subtitles.{ext}"), "w", encoding="utf-8", newline="\n") as f:
                        f.write(fn(cues))
                    self._enqueue(f"subtitles.{ext}")
            from . import preview
            gw = self.global_words()
            nxt = [w[1] for w in gw[1:]] + [float("inf")]               # words.json ends never run into the next word
            store.atomic_write_json(store.safe_join(self.dir, "words.json"), [{"text": t, "start": round(a, 3), "end": round(max(a + 0.02, min(b, n)), 3)} for (t, a, b), n in zip(gw, nxt)])
            self._enqueue("words.json")
            with open(store.safe_join(self.dir, "preview.html"), "w", encoding="utf-8") as f:
                f.write(preview.build_preview(self.global_words(), "episode.wav"))
            self._enqueue("preview.html")
            with self.lock:
                self._say(f"Subtitles written: {len(cues)} cues" + (f", {len(problems)} to review" if problems else ""))

    # ---- stage: export
    def _export_stage(self):
        if not self.p["settings"].get("export", True):
            return
        done = [i for i in range(len(self.p["paragraphs"])) if self.st[i]["audio"] == "done"]
        if not done:
            return
        gap, pieces, sr = self.p["settings"].get("pause", 0.6), [], None
        for i in done:
            x, sr = audio.read_wav(store.safe_join(self.dir, self.p["paragraphs"][i]["audio_file"]))
            pieces += [x, audio.silence(gap, sr)]
        audio.write_wav(store.safe_join(self.dir, "episode.wav"), np.concatenate(pieces[:-1]), sr)
        self._enqueue("episode.wav")
        if self.p["settings"].get("mp3") and shutil.which("ffmpeg"):
            try:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", store.safe_join(self.dir, "episode.wav"),
                                "-codec:a", "libmp3lame", "-q:a", "2", store.safe_join(self.dir, "episode.mp3")], check=True)
                self._enqueue("episode.mp3")
            except (OSError, subprocess.CalledProcessError) as e:
                with self.lock:
                    self._say(f"MP3 export failed (WAV kept): {e}")
        with self.lock:
            self._say("Combined audio exported")
