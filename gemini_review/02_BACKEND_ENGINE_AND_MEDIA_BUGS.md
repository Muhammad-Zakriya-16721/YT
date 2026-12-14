# Backend Engine & Media Pipeline Bug Audit (`studio-app/studio/`)

**Branch:** `GEMINI_REVIEW_POSSIBLE_BUGS` (`VERIFIED`, `git branch --show-current`)  
**Scope:** Backend engine, job lifecycle, storage/sync, render, media, diagram, subtitle, audio, and review/package modules in `studio-app/studio/` (read-only audit; zero core project files modified).  
**Label Policy (`AGENT_RULES.md`):**
- `VERIFIED`: Directly observed in primary source files opened during this audit or observed in local read-only environment checks.
- `REPORTED`: Cited from `audit_notes/pass1/` or `audit_notes/pass2/` leads without independent primary-file verification here.
- `UNVERIFIED`: Runtime behavior not executed in this static audit (e.g., live Google Colab T4/L4 GPU, Gradio tunnel, Drive FUSE).

**Primary Files Directly Verified:**
`studio-app/make_app.py`, `studio-app/studio/annotate.py`, `studio-app/studio/app.py`, `studio-app/studio/ass.py`, `studio-app/studio/assets.py`, `studio-app/studio/audio.py`, `studio-app/studio/backup.py`, `studio-app/studio/clipcheck.py`, `studio-app/studio/diagram.py`, `studio-app/studio/diagram_api.py`, `studio-app/studio/diagram_doc.py`, `studio-app/studio/gif_api.py`, `studio-app/studio/gif_core.py`, `studio-app/studio/images.py`, `studio-app/studio/inspector_api.py`, `studio-app/studio/jobs.py`, `studio-app/studio/library.py`, `studio-app/studio/media.py`, `studio-app/studio/media_api.py`, `studio-app/studio/media_ctl.py`, `studio-app/studio/modelload.py`, `studio-app/studio/models.py`, `studio-app/studio/package_api.py`, `studio-app/studio/render.py`, `studio-app/studio/render_api.py`, `studio-app/studio/review_core.py`, `studio-app/studio/session.py`, `studio-app/studio/shell_api.py`, `studio-app/studio/splitter.py`, `studio-app/studio/storage.py`, `studio-app/studio/storage_api.py`, `studio-app/studio/subtitle_api.py`, `studio-app/studio/subtitles.py`, `studio-app/studio/textprep.py`, `studio-app/studio/timeline.py`, `studio-app/studio/voices_api.py`.

---

## 1. Critical & High-Severity Bugs (Crashes, Security, Silent Output Corruption)

### 1.1 Unhandled `TypeError` Crash in Review Chat Packet (`VERIFIED`)
- **Location:** `studio-app/studio/review_core.py:404-406`
- **Finding:** `packet_text()` builds a dict literal where the `"media"` value eagerly evaluates `m['kind']`, `m.get('orig_name')`, `m.get('label')`, and `m.get('prompt_text')` **before** calling `.get(c["kind"], c["kind"])`. Whenever a beat's `c.get("media")` is `None` (i.e. `card`, `diagram`, `picture`, or `none` beats), Python raises `TypeError: 'NoneType' object is not subscriptable`. `REPORTED` in `P2-15.md:62` as unhandled by `review_api.act()`.
- **Concrete Fix:** Compute `vis` conditionally only when `c["kind"] == "media" and m is not None`, or use helper formatting functions instead of eager dict-literal evaluation.

### 1.2 Path Traversal & Arbitrary Directory Deletion in `library.undo_delete()` (`VERIFIED`)
- **Location:** `studio-app/studio/library.py:351-368` (called from `library_api.py:29` `REPORTED` in `P2-12.md:120`)
- **Finding:** `undo_delete(shared, lid)` joins `os.path.join(_dir(shared), ".trash", lid)` without `store.safe_join()` or path-separator validation. If a caller passes a `lid` containing `..` pointing to any directory containing an `item.json`, line 368 executes `shutil.rmtree(trash, ignore_errors=True)` on that directory outside `.trash`.
- **Concrete Fix:** Validate `lid` with `store.safe_join(os.path.join(_dir(shared), ".trash"), lid)` (and reject `/` or `\` in `lid`) before reading `item.json` or calling `shutil.rmtree`.

### 1.3 Invisible Karaoke Subtitle Highlight (`VERIFIED`)
- **Location:** `studio-app/studio/ass.py:36-37, 44-45`
- **Finding:** Line 36 sets `tag = "kf"` and line 37 sets `hl = True` for `st.highlight_mode == "karaoke"`, but lines 44-45 only assign `primary = _bgr(st.highlight_color)` when `st.highlight_mode == "word"`. For `"karaoke"`, both `primary` and `secondary` are set to `_bgr(st.text_color)`, making the karaoke sweep invisible.
- **Concrete Fix:** Change line 44 condition from `if st.highlight_mode == "word"` to `if hl` (i.e. `st.highlight_mode in ("word", "karaoke")`).

### 1.4 3-Line Subtitles Unimplemented (`VERIFIED`)
- **Location:** `studio-app/studio/subtitles.py:78-103`
- **Finding:** `_split_lines(words, o)` only attempts a 1-line layout (lines 82-83) or a 2-line split (lines 87-102). It never produces 3 lines even when `o.max_lines == 3` (which `subtitle_api.py:431` `fix_pacing()` explicitly tries up to `max_lines = 3` to resolve wrapping flags).
- **Concrete Fix:** Add a 3-line split search when `o.max_lines >= 3` and 1-line/2-line splits return `None` (or generalize `_split_lines` via DP/recursive line-breaking up to `o.max_lines`).

### 1.5 `subtitle_api.true_frame()` Unsafe Path Crash, BT.601 Color Drift & Temp Leak (`VERIFIED`)
- **Location:** `studio-app/studio/subtitle_api.py:316-333`
- **Finding:**
  1. Line 325 calls `render.ass_filter(assy)` directly without `render.safe_copy()` (unlike `render.py:401-402`). Any space, `'`, `,`, or `=` in `S.dir` or `FONTS_DIR` triggers `ValueError("unsafe path for the ass filter")` in `render.py:92-93`.
  2. Unlike `render.py:313` (which converts to `rgb24` with `in_color_matrix=bt709` before `ass=`), `true_frame()` applies `ass=` directly on YUV/RGB pipeline output, risking libass BT.601 color shift.
  3. On `ffmpeg` failure (`r.returncode != 0`) or `subprocess.TimeoutExpired` (`timeout=60`), `assy` and `tmp` (`out + ".part.png"`) are leaked in `subtitles_frames/`, and `TimeoutExpired` is not caught by `subtitle_api.act()` (`subtitle_api.py:778-785`).
- **Concrete Fix:** Stage `assy` and `FONTS_DIR` via `render.safe_copy` inside a temporary directory (or `try/finally` cleanup), apply the `bt709 -> rgb24` conversion before `ass=`, and catch `subprocess.TimeoutExpired`.

### 1.6 `splitter.py` Never Splits After American Closing Quotes (`VERIFIED`)
- **Location:** `studio-app/studio/splitter.py:11, 21, 37`
- **Finding:** `END` captures closing quotes in `m.group(2)`, while `before = text[:m.start()]` stops *before* the punctuation and closing quote. Thus `." `, `?" `, `!" `, and `.” ` leave an odd `"` count or `count("“") > count("”")` in `before`, causing line 37 (`if before.count('"') % 2 == 1 or before.count("“") > before.count("”"): continue`) to skip every sentence ending in American-style quotation marks.
- **Concrete Fix:** Include `m.group(2)` when counting quotes (`before_q = text[:m.end(2)]`) so the closing quote balances the opening quote.

### 1.7 `textprep.py` Decade Expansion & Missing Numeric Formats (`VERIFIED`)
- **Location:** `studio-app/studio/textprep.py:18, 186-204` (`_TENS` confirmed at `P2-13.md:52`)
- **Finding:**
  1. `(\d{3,4})s` (line 186) indexes `_TENS[lo // 10]`. For `1900s`–`1919s` and `2010s`, `_TENS[0]` and `_TENS[1]` are empty/wrong, producing `"nineteen ies"` / `"twenty ies"`; non-zero ones digits (`1995s`) are silently dropped (`"nineteen nineties"`).
  2. Decimal percentages (`3.5%`), decimal currency (`$19.99`), comma-separated ranges (`1,000-2,000`), and single-letter ruler Roman numerals (`Henry V`) are not matched by lines 162, 175, 198, 201 and pass raw symbols/digits to TTS.
- **Concrete Fix:** Handle `lo < 20` explicitly in decade expansion (and only match decade `0`s like `\d0s` or speak exact year + `"s"`), and extend regexes for decimal `%`, decimal `$`, and comma ranges.

### 1.8 `voices_api.py` Skips `textprep` & Marks Cancelled Jobs as Errors (`VERIFIED`)
- **Location:** `studio-app/studio/voices_api.py:251-262`
- **Finding:** `_run()` passes raw `text` directly to `_tts(S, v)(text, ...)` without `textprep.prepare_paragraph()`, so numbers/pronunciations/pauses behave differently in Voice Test/Compare than in `jobs.Engine`. Additionally, `progress_hook.Cancelled` is not caught before `except Exception as e:` (line 261), marking user-stopped jobs as `status="error"`.
- **Concrete Fix:** Run `textprep.prepare_paragraph()` (or document/align chunking) and catch `Cancelled` before `except Exception` to set `status="stopped"`.

### 1.9 `audio.py` 16-bit PCM Hardcode & Empty-Array `resample()` Crash (`VERIFIED`)
- **Location:** `studio-app/studio/audio.py:24-30, 50-51, 68-71`
- **Finding:** `wav_info()` (lines 68-71) does not check `w.getsampwidth() == 2`, marking 24-bit/32-bit PCM WAVs as `ok=True`; `read_wav()` (line 27) unconditionally decodes frames as `np.int16` (`"<i2"`), corrupting non-16-bit WAVs into noise. In `resample()` (lines 50-51), the `np.interp` fallback raises `ValueError` when `len(x) == 0`.
- **Concrete Fix:** Reject `getsampwidth() != 2` in `wav_info()` and `read_wav()` (or decode 24-bit/32-bit properly), and guard `if len(x) == 0: return np.zeros(0, dtype=np.float32)` in `resample()`.

---

## 2. Concurrency, Locking & Job-Engine Issues

### 2.1 `modelload.ensure()` Single-Slot Concurrency Drop & Lockless State Mutation (`VERIFIED`)
- **Location:** `studio-app/studio/modelload.py:20, 32-49`
- **Finding:**
  1. `S.mload` is a single dict slot. If `"voice"` is loading and `ensure(S, "checker")` is called, `running(S)` is `True`, so `ensure` returns `"voice"`'s status and never starts `"checker"`.
  2. `_run()` (lines 46, 48) mutates `S.mload["state"]` and `S.mload["error"]` without acquiring `_lk`.
  3. `S.mload` is never cleared after `"done"`/`"error"`, so `_snap(S)` (line 20) returns an endlessly increasing `elapsed_s = int(time.time() - m["t0"])`.
- **Concrete Fix:** Track active loads per `kind` (dict keyed by `kind`), protect all `S.mload` reads/writes with `_lk`, and freeze `elapsed_s` once `"done"`/`"error"` is reached.

### 2.2 `models._load_kind()` Leaves `status` Stuck on Error & Side-Effecting `.checker` (`VERIFIED`)
- **Location:** `studio-app/studio/models.py:61, 81-92`
- **Finding:**
  1. If `self.loaders[kind]()` raises at line 85, `finally:` clears `self.loading = None`, but `self.status` remains `"loading <kind>"` and `self.loading_t0` is never cleared.
  2. Compatibility property `checker` (line 61) calls `self.get("checker")`, acquiring `self.lock`, updating `last_used`, and firing `on_use` on an attribute read (unlike `model` and `aligner` at lines 60, 62).
- **Concrete Fix:** Reset `self.loading_t0 = None` in `finally:` and set `self.status` to `"partly loaded" if any(self._objs.values()) else "not loaded"` on loader exception.

### 2.3 `jobs.Engine` Lockless `seed` Mutation & Double `project.json` Save (`VERIFIED`)
- **Location:** `studio-app/studio/jobs.py:282, 342-343, 379`
- **Finding:**
  1. Line 343 mutates `q["seed"] = seed0` outside `self.lock`.
  2. `_audio_stage()` calls `self._save()` at line 379, and `_run()` calls `self._save()` again at line 282 whenever `audio_file` changed, even when `_check_stage()` was skipped (`off`).
- **Concrete Fix:** Move `q["seed"] = seed0` inside the `with self.lock:` block at line 331, and avoid re-saving in `_run()` if `_check_stage()` did not modify `q["check_result"]`.

### 2.4 Non-Atomic Writes & Concurrent Temp-File Collisions (`VERIFIED`)
- **Location:** `studio-app/studio/jobs.py:513, 521`; `studio-app/studio/session.py:939-941, 964-965`; `studio-app/studio/media.py:199-215, 225`; `studio-app/studio/media_ctl.py:162`; `studio-app/studio/images.py:48`; `studio-app/studio/assets.py:229`; `studio-app/studio/render.py:337`
- **Finding:**
  1. `jobs.py:513, 521` (`subtitles.srt`, `subtitles.vtt`, `preview.html`) and `session.py:939-941, 964-965` (`captions_{kind}.ass`, `style_preview.ass`) use raw `open(..., "w")` instead of `store.atomic_write_text()`.
  2. `media.py:209, 214` (`make_poster`) and `media_ctl.py:162` (`drawn_frame`) write directly to final output paths without temp files + `os.replace()`.
  3. `media.py:225` (`out + ".part.mp4"`), `images.py:48` (`out + ".part"`), `assets.py:229` (`path + ".part"`), and `render.py:337` (`out + ".part.mp4"`) use fixed `.part` suffixes without PID/thread uniqueness (unlike `render_shot` at `render.py:279`).
- **Concrete Fix:** Use `store.atomic_write_text` for text/subtitle files and `tempfile.mkstemp` or `.{pid}.{tid}.part` + `os.replace()` for media/image/render outputs.

### 2.5 Unlocked `_deriving` Set & Concurrent-Upload Race (`VERIFIED`)
- **Location:** `studio-app/studio/media_api.py:12, 38-51`; `studio-app/studio/media_ctl.py:171-174`
- **Finding:**
  1. `media_api.py:12` `_deriving` is an unlocked global `set()` keyed only by `mid` (e.g. `"m1"`), which can collide across videos and is mutated from background threads without a lock.
  2. `media_ctl.py:171-174` (`drop_file`) ignores the return value of `S.attach_media(...)` and reads `S.media().items()[-1]`, which can return the wrong entry under concurrent uploads.
- **Concrete Fix:** Key `_deriving` by `(S.dir, mid)` under a `threading.Lock()`, and return/use the entry returned by `S.attach_media()`.

### 2.6 `storage_api.unload_after_work` Bypasses `idle.NEVER_AUTO` & `job_running()` Blind Spots (`VERIFIED`)
- **Location:** `studio-app/studio/storage_api.py:33-42, 262-263`
- **Finding:**
  1. Line 263 builds `after_work` unload items for `[... if i["loaded"] and not i["pinned"]]` without filtering out `S.idle.never_auto` (`"voice"` on real Colab, `REPORTED` in `P2-12.md:75` for `idle.py:12, 56`), risking automatic VoxCPM2 unload and OOM on reload.
  2. `job_running(S)` (lines 41-42) omits `S.archives.running()` (`getattr(S, "archives", None)`), `backup.status()["state"] == "running"`, and `gif_api.busy(S)`. Meanwhile `_busy()` (line 37) checks nonexistent `S.engine.state == "pausing"` (only `"idle" | "running" | "paused" | "done" | "halted"` exist in `jobs.py:36`) and misses `"paused"`.
- **Concrete Fix:** Filter `i["kind"] not in S.idle.never_auto` at line 263, check `"paused"` in `_busy()`, and include archive/backup/GIF jobs in `job_running(S)`.

---

## 3. Media, Render, Subtitle & Diagram Pipeline Defects

### 3.1 Global `Image.MAX_IMAGE_PIXELS` Clobber (`VERIFIED`)
- **Location:** `studio-app/studio/media.py:199` vs `studio-app/studio/images.py:11-13`
- **Finding:** `media.make_poster()` mutates `Image.MAX_IMAGE_PIXELS = MAX_PX * MAX_PX` (`16,777,216` px = 16.7 MP), globally overwriting `images.py:13`'s `80_000_000` (80 MP) cap and causing legitimate 20–50 MP museum scans to fail decompression-bomb checks in `render.py` / `assets.py`.
- **Concrete Fix:** Remove the global mutation in `media.py:199` (image size caps are already enforced by `check_limits` and `images.MAX_PIXELS`).

### 3.2 `render.py` Cache `_code_sig()` Omission, In-Place `sg.crop` Mutation & Unchecked `probe_duration` (`VERIFIED`)
- **Location:** `studio-app/studio/render.py:25, 163, 357, 361, 402, 438-440`
- **Finding:**
  1. `_code_sig()` (line 163) hashes 8 files but omits `render.py` itself and `diagram_doc.py`.
  2. `_render()` mutates `sg.crop` in-place on caller `Seg` objects at lines 357 and 361.
  3. Line 402 runs `safe_copy(FONTS_DIR, work, "fonts")` unconditionally even when `burn_captions=False` (`ass_safe is None`).
  4. `probe_duration()` (lines 438-440) ignores `r.returncode` (`float(r.stdout.strip())` raises `ValueError` on `ffprobe` failure).
  5. `fit_for()` (line 25) divides `iw / ih` without guarding `ih <= 0`.
- **Concrete Fix:** Add `render.py` and `diagram_doc.py` to `_code_sig()`, copy/replace `Seg` instead of mutating `sg.crop`, skip `safe_copy(FONTS_DIR, ...)` when `ass_safe is None`, and check `r.returncode` in `probe_duration()`.

### 3.3 `render_api.py:118` Operator-Precedence Bug & Unbounded `_PROBE` Cache (`VERIFIED`)
- **Location:** `studio-app/studio/render_api.py:26, 118`
- **Finding:**
  1. Line 118 `"cannot render: " + "; ".join(...) or "the scenes could not be prepared"` binds `+` tighter than `or`, so `"cannot render: " + ""` is truthy and the fallback message is dead code. Line 121 then turns it into `"Cannot render yet: "`.
  2. `_PROBE = {}` (line 26) is an unbounded module-level cache.
- **Concrete Fix:** Parenthesize `("; ".join(...) or "the scenes could not be prepared")` and bound `_PROBE` (e.g., `functools.lru_cache` or size cap).

### 3.4 `timeline.py` Auto-Split Drops `fit`/`claim`, Ignores `sg.media`, and Clamps Short Scenes (`VERIFIED`)
- **Location:** `studio-app/studio/timeline.py:57, 69, 90, 171`
- **Finding:**
  1. `_split()` (line 57) only triggers when `sg.asset` is truthy, ignoring v3 `sg.media` images.
  2. Line 69 constructs split `Seg(...)` without forwarding `fit=sg.fit` or `claim=sg.claim`, silently stripping `Legend`/`Disputed`/`Reconstruction` tags and `fit`.
  3. Line 171 `ta = min(max(ta, s), e - 0.3)` sets `ta < s` whenever a scene is shorter than `0.3 s` (`MIN_SCENE = 0.2` at line 90).
- **Concrete Fix:** Forward `fit=sg.fit, claim=sg.claim` in `_split()`, support `sg.media` images if intended, and clamp `ta = min(max(ta, s), max(s, e - 0.3))`.

### 3.5 Diagram Validation Bypasses & Dropped Warnings (`VERIFIED`)
- **Location:** `studio-app/studio/diagram_doc.py:509-511`; `studio-app/studio/diagram_api.py:266-269`; `studio-app/studio/diagram.py:111-112, 217, 267-269`
- **Finding:**
  1. `diagram_doc.precheck()` (line 509) unpacks `sp, cerrs, warns = compile_checked(doc)` and line 511 immediately resets `warns = []`, discarding all compiler/renderer warnings.
  2. `diagram_api.op_png()` (line 266) calls `d, _e, _w = diagram.validate(spec, 1.3 if H > W else 1.0)` and silently ignores `_e`, exporting clipped/overlapping portrait PNGs.
  3. `diagram.validate()` (lines 111-112) measures `d.title` and `d.label` at `text_scale = 1.0`, whereas `render_frame()` (lines 217, 268-269) draws them at `size * ts * k` (`ts = 1.3` in 9:16 portrait), causing 30% larger text that can clip or overlap unflagged.
- **Concrete Fix:** Preserve `warns` in `diagram_doc.precheck()`, check `if _e: raise Bad(...)` in `op_png()`, and pass `text_scale` to `text_box()` for title and caption in `diagram.validate()`.

### 3.6 `subtitle_api.py` Contrast Cover-Crop Stub & `fix_pacing` Truncation (`VERIFIED`)
- **Location:** `studio-app/studio/subtitle_api.py:408-409, 432`
- **Finding:**
  1. Lines 408-409 contain an unimplemented stub (`if (W > H) != (aspect != "9:16"): pass`), so contrast checks on mismatched-aspect images sample the uncropped image instead of the center-cropped region.
  2. Line 432 `range(1, 2 * int(12 - base["max_dur"]) + 1)` truncates `12 - 11.5 = 0.5` to `0`, skipping `max_dur = 12.0` when `base["max_dur"] > 11.0`.
- **Concrete Fix:** Crop `im` to the target aspect ratio before sampling `box`, and use `int((12 - base["max_dur"]) * 2)` at line 432.

### 3.7 `clipcheck.rows()` Drops Silence & Sample-Rate Warnings (`VERIFIED`)
- **Location:** `studio-app/studio/clipcheck.py:49-58`
- **Finding:** `rows(c, sr=None)` ignores `sr` and only returns 4 UI rows (`length`, `clipping`, `level`, `noise`), omitting `silent > 0.4` (*"mostly silence"*) and `sr < 16000` (*"low sample rate"*) checked in `check_clip()` (lines 35-40).
- **Concrete Fix:** Add `silence` and `sample_rate` rows to `rows(c, sr=None)` so UI status matches `check_clip()["ok"]`.

### 3.8 `assets.py` Uncaught `Content-Length` `ValueError` & Response Leak (`VERIFIED`)
- **Location:** `studio-app/studio/assets.py:197-215`
- **Finding:** Line 207 runs `int(r.headers.get("Content-Length") or 0)` inside `try ... except requests.RequestException:` without catching `ValueError` on malformed headers, and `r` is not closed in a `finally:` block if `Content-Length` or `size > MAX_BYTES` raises.
- **Concrete Fix:** Wrap `r` in `with requests.get(...) as r:` (or `try/finally: r.close()`) and guard `int(...)` with `try/except ValueError`.

### 3.9 `session.credit_entries()` Misses Card-Layer Media Credits (`VERIFIED`)
- **Location:** `studio-app/studio/session.py:981-988`
- **Finding:** `credit_entries()` only collects `media_id`s from `visual_plan` beats where `r.show == "media"`, omitting `cards.media_ids` used in `r.show == "card"` beats.
- **Concrete Fix:** Also scan `r.card.doc` via `cards.media_ids(...)` for `r.show == "card"` beats.

---

## 4. Storage, Sync, Backup & Error-Handling Gaps

### 4.1 Archived File Checksum Verification Is a No-Op (`VERIFIED`)
- **Location:** `studio-app/studio/storage.py:1049`
- **Finding:** `file_rows(..., check_sha=True)` runs `sha256_file(rp) == (sha256_file(lp) if os.path.isfile(lp) else sha256_file(rp))`. When a video is archived (no local `lp`), it hashes `rp` twice and compares it to itself, always returning `verified: True`.
- **Concrete Fix:** Compare `sha256_file(rp)` against the manifest's stored `sha256` when `lp` is absent.

### 4.2 Drive Sync Enqueue Gaps (`VERIFIED`)
- **Location:** `studio-app/studio/session.py:100-101, 115-117`; `studio-app/studio/subtitle_api.py:754, 769, 808` (`reconcile` at `648-654` and `subtitle_styles.py:213-214` `REPORTED` in `P2-15.md:69, 136`)
- **Finding:**
  1. `session.new_video()` writes `sections.json` when `aspect != "16:9"`, then enqueues only `script.txt`, `project.json`, and `look.json`.
  2. `subtitle_api.py` omits `S._enq(SW.FILE)` after `SW.write(S.dir, d)` in `dismiss_notice` (754), `realign` (769), and `word_accept_all` (808).
- **Concrete Fix:** Enqueue `sections.json` in `new_video()` when created, and call `S._enq(SW.FILE)` after every `SW.write(S.dir, d)`.

### 4.3 Destructive Ordering in `backup._build()` & `package_api.make_zip()` (`VERIFIED`)
- **Location:** `studio-app/studio/backup.py:149-154`; `studio-app/studio/package_api.py:312-317`
- **Finding:** Both functions delete existing backup/package `.zip` files *before* creating the new `.part` zip. If writing fails (e.g. disk full), the previous archive is already deleted.
- **Concrete Fix:** Build and `os.replace(tmp, out)` first, then remove older `.zip` files.

### 4.4 Broken `ui_prefs.json` Damaged-File Refusal (`VERIFIED`)
- **Location:** `studio-app/studio/shell_api.py:95-114`
- **Finding:** `prefs_get()` (line 97) calls `store.read_json(..., {})` with `sticky=False`, which renames damaged `ui_prefs.json` to `.damaged` and returns `{}`. Subsequent `_prefs_raw()` (line 104) sees `FileNotFoundError` and returns `{}`, allowing `prefs_set()` to overwrite `ui_prefs.json` instead of refusing as commented at line 98.
- **Concrete Fix:** Pass `sticky=True` or check for `ui_prefs.json.damaged` before writing in `prefs_set()`.

### 4.5 Unhandled `DamagedFile` in `inspector_api.preset_list()` (`VERIFIED`)
- **Location:** `studio-app/studio/inspector_api.py:179-193`
- **Finding:** `preset_list()` iterates over every video on disk (`_videos(S)`) and calls `_read(os.path.join(d, "inspector", "applied.json"), {})` without `try/except`, so a single damaged `applied.json` in any closed video crashes `insp_get` for the open video.
- **Concrete Fix:** Wrap `_read(...)` in `try ... except store.DamagedFile: continue`.

### 4.6 `app.launch()` Caller Middleware Clobber & `make_full.py` Crash (`VERIFIED`)
- **Location:** `studio-app/studio/app.py:227-228, 262-264` (`make_full.py:247` `REPORTED` in `P2-11.md:22-24`)
- **Finding:** `app.launch()` (lines 262-264) overwrites `kw["app_kwargs"]["middleware"]` with `gate.app_kwargs(...)` before appending `audio_serving.CacheHeaders`, dropping any caller-supplied middleware. Also, lines 227-228 enforce `login=(user, password)` when `share=True`, which `make_full.py:247` (`auth=...`) reportedly violates.
- **Concrete Fix:** Merge `middleware` lists from caller `kw["app_kwargs"]` and `gate.app_kwargs(...)` rather than overwriting.

### 4.7 Unclosed File Handles (`no with`) (`VERIFIED`)
- **Location:** `studio-app/studio/annotate.py:172`; `studio-app/studio/diagram.py:301`; `studio-app/studio/gif_api.py:351`; `studio-app/studio/gif_core.py:406`; `studio-app/studio/render.py:68`; `studio-app/studio/app.py:14-23` (`REPORTED` in `P2-15.md:80, 157-158` for `cards.py:450`, `gif_api.py:513`, and 7 `*_ui.py` loaders)
- **Finding:** Direct `open(...)` / `Image.open(...)` calls without `with` context managers risk file-descriptor leaks on exceptions or FUSE mounts.
- **Concrete Fix:** Wrap all file and `Image.open()` calls in `with` blocks.

---

## 5. Version Assumptions (Python, Pillow, FFmpeg)

| Component | Sandbox Observed (`VERIFIED`) | Colab / Code Assumptions (`VERIFIED` / `REPORTED`) | Compatibility & Risk Assessment |
|---|---|---|---|
| **Python** | `Python 3.11.2` (`python3 --version`) | `make_app.py:14-17` requires `>= 3.10`, notes VoxCPM README lists `3.10–3.12`, and notes `3.13` was tested on Colab T4 (`2026-12-09`). | Code uses `X \| Y` union types (`timeline.py:16`), stdlib `zoneinfo`/PEP 604 compatible with `3.10+`. No `3.11`-only or `3.12`-removed stdlib calls observed in audited files; Colab `3.13` dependency compatibility (`voxcpm`, `gradio==6.32.0`, `fastapi<0.140`) is `UNVERIFIED` locally. |
| **Pillow** | `Pillow 11.1.0` (`PIL.__version__`) | `make_app.py:30` does not pin `Pillow`. Code uses `Image.LANCZOS`, `Image.BILINEAR`, `Image.BICUBIC`, `Image.BOX`, `ImageDraw.textbbox`, `multiline_textbbox`, `textlength`, `rounded_rectangle`, `Image.reduce()`, `joint="curve"` (`diagram.py:211`, `annotate.py:62`). | All of these work in Pillow 11.1.0 (`VERIFIED` in Pillow 10.0+ where `Image.LANCZOS` etc. were retained as aliases). **Risk:** `Pillow < 9.2` would fail on `textlength` / `textbbox` / `joint="curve"`, and `media.py:199` clobbers `Image.MAX_IMAGE_PIXELS` globally regardless of Pillow version. |
| **FFmpeg** | `ffmpeg 5.1.9-0+deb12u1` with `ass`, `tonemap`, `tpad`, `zoompan`, `zscale` (`ffmpeg -version`, `-filters`) | `make_app.py:160` checks `Render ASS` filter (`libass`). `media.py:149, 158-168` uses `zscale`, `tonemap=hable`, `tpad=stop_mode=clone`, `libvpx`/`libvpx-vp9`. `gif_core.py:290` uses `palettegen` with `-update 1`. | `zscale` requires `libzimg` and `ass=` requires `libass` (both present in sandbox FFmpeg 5.1.9, `VERIFIED`). FFmpeg 6+ vs 5.1.9: `-update 1` in `gif_core.py:290` and `side_data_list` rotation in `media.py:96-103` are forward-compatible with FFmpeg 6+. **Risk:** `media.py:174` `boxblur=6:2` on `scale=iw/8:ih/8` would fail in FFmpeg 5.1.9 and 6+ if `W < 192` or `H < 192` (chroma plane `< 12 px` violates `boxblur` radius bounds). |

---

## 6. Additional Unverified Runtime & Reported Items

- **Live Colab GPU / Drive / Gradio Runtime (`UNVERIFIED`):** Real `VoxCPM2`, `whisper-small.en` (fp16), `wav2vec2` aligner, CUDA 13 / `faster-whisper` compatibility (`P2-07.md:73`), Drive FUSE flushing, and `gradio==6.32.0` `/gradio_api/file=` dotfile exposure (`P2-07.md:83, 122`) were not executed in this static CPU-only audit.
- **Additional `REPORTED` Leads from `P2-12`–`P2-15` Not Re-Opened Here:**
  - `vidguard.py:6-7` over-blocking read-only/global `shell_api` ops on stale tabs (`P2-12.md:80-81`).
  - `storage.py:980-1026` `duplicate_blank` skipping `script.txt` and `SyncHub` enqueue (`P2-12.md:92-93`).
  - `gate.py:94-97` `/logout` accepting GET without CSRF/origin check (`P2-12.md:90-91`).
  - `script_api.py:118-119` 2-digit episode truncation (`EP100` -> `10`) and `script_step_api.py:321-329` loading voice model before validating inputs (`P2-13.md:55-56`).
  - `styles_lib.py:395-432` direct `os.unlink` on Drive Looks and `styles_lib.py:577-596` missing Drive enqueue on subtitle undo (`P2-14.md:18, 57-58`).
  - `scenes_api.py:621, 748` bypassing GIF `count_packets` limit and dropping `ovr` in `op_many_apply()` (`P2-14.md:20-21`).
