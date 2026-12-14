# 06 — Architecture, Tech Debt, and Code Quality Review

**Branch:** `GEMINI_REVIEW_POSSIBLE_BUGS`  
**Reviewer:** Agent 6 (Architecture, Tech Debt & Code Quality)  
**Target:** `studio-app/`  

## Claim Labelling Legend
- **VERIFIED**: Directly observed in a primary source file opened or command run during this review.
- **REPORTED**: Documented in `audit_notes/pass1/` or `audit_notes/pass2/` and not independently re-executed/opened at the secondary source.
- **UNVERIFIED**: Not confirmed against primary runtime/code in this review.

---

## 1. Codebase Size & Oversized Modules

Across `YT/studio-app/studio/`, there are **26,457 lines** of Python across all `.py` modules and **12,142 lines** of `.js`/`.css` across `studio/static/` (**VERIFIED**: `find YT/studio-app/studio -type f ... | xargs wc -l`).

### Largest Python Modules (**VERIFIED**)
| File | Lines | Architectural Concern |
|---|---:|---|
| `studio/storage.py` | 1,237 | Monolithic storage, Drive sync, manifest, trash, duplicate, file listing, and restore job logic in one module. |
| `studio/session.py` | 1,020 | God-object `Session` controller mixing video lifecycle, section persistence, render, search, media, review, prompts, timeline, and event logging. |
| `studio/gif_api.py` | 951 | Mixes GIF settings/history, source resolution, job runtime (`_RT`), FFmpeg orchestration, and Library export. |
| `studio/styles_lib.py` | 909 | Aggregates all 4 style stores (`subtitles`, `looks`, `cards`, `diagrams`), tombstones, usage scanning, and batch apply. |
| `studio/subtitle_api.py` | 908 | Combines word/cue editing, style management, font listing, and subtitle rendering APIs. |
| `studio/scenes_api.py` | 856 | Handles beat state, uploads, batch apply, stale tracking, and scene-plan mutations. |
| `studio/voice_api.py` | 635 | Voice step API, take syncing, peaks, Whisper transcription, and audio generation dispatch. |
| `studio/looks.py` | 620 | Look CRUD, prompt building, copy/staleness tracking, and video facts. |
| `studio/review_core.py` | 596 | Review state, beat hashing, flag/blocker logic, and disk facts. |

### Largest Frontend Modules (**VERIFIED**)
| File | Lines | Architectural Concern |
|---|---:|---|
| `studio/static/subtitle_page.js` | 729 | Large single-file vanilla JS page controller. |
| `studio/static/voice_page.js` | 688 | Large page controller + audio/rAF/drawer logic (`Studio.voiceStep`). |
| `studio/static/script_step.js` | 639 | Large Script step editor + mirror/windowing logic. |
| `studio/static/scenes_page.js` | 628 | Large Scenes step controller (`Studio.scenesStep`). |
| `studio/static/shell.js` | 620 | Global frame, routing, palette, connection manager, and step dispatch. |
| `studio/static/inspector.js` | 564 | Shared Section Inspector (schema form, JSON editor, Docs, Ask AI, presets). |

---

## 2. Legacy vs. v3 Compatibility Layers & Dead Code

1. **Legacy Gradio Tabs & Hidden Plumbing Still Mounted (`studio/app.py:75-139`) — VERIFIED**  
   `app.build()` mounts all 15 v3 HTML/JS components (`shell_ui`, `home_ui`, `script_step_ui`, `voice_ui`, `voices_ui`, `look_ui`, `card_ui`, `diagram_ui`, `scenes_ui`, `prompts_ui`, `subtitle_ui`, `review_ui`, `render_ui`, `package_ui`, `gif_ui`) alongside legacy `gr.Tabs(elem_id="main-tabs")` containing 4 old tabs (`Script`, `Visuals` with disabled `q_btn` `interactive=False`, `Preview`, `Package`), hidden trigger buttons (`#btn-reload`, `#btn-render-tick`, `#btn-vis-tick`), and global `visuals_ui.KEYS_JS`.
2. **Test Compatibility Shim Keeping Legacy UI Alive (`studio/tests/shell_compat.py:1-64`) — VERIFIED**  
   `shell_compat.py` (64 lines) monkey-patches `Studio.voiceStep` and `Studio.scenesStep` via `Object.defineProperty(..., {get: () => null, set: () => {}, configurable: true})` so older Playwright suites can still drive the hidden legacy `script_page.js` Voice panel and `Visuals` tab. At least 10 test files import `shell_compat`: `playwright_fix.py`, `playwright_media.py`, `playwright_picks_bugs.py`, `playwright_qol.py`, `playwright_qol_import.py`, `playwright_script.py`, `playwright_shell.py`, `playwright_shell3.py`, `playwright_ui_a.py`, and `playwright_voice.py`.
3. **Legacy Voice Mode in `studio/static/script_page.js:367` — VERIFIED**  
   `script_page.js` (374 lines) remains active for legacy tests, guarded by `(Studio.voiceStep && document.body.dataset.step === 'voice')` so it idles when the v3 Voice page is active.
4. **Legacy Visuals Error Catalogue (`studio/ui_text.py:1-285`) — VERIFIED**  
   284 lines of error/status formatting (`SOURCE_NAMES`, `from_exception`, `no_plan`, `nothing_to_search`) written for the legacy Visuals tab (`BUILD_UI1.md`), still imported by `scenes_api.py:741` (`U.from_exception(ex).text`).
5. **Unused Empty Step Sets (`studio/steps.py:17-19`) — VERIFIED**  
   `NOT_BUILT = set()`, `COMING_LATER = "Coming later"`, and `NEVER_DONE = set()` remain as empty/legacy scaffolding after Look, Review, Render, and Package were built.
6. **Dead Function `style_trash.blocked()` (`studio/style_trash.py:79-81`) — VERIFIED**  
   `blocked(base, kind, text)` has zero callers anywhere in `studio/` or `tests/` (`grep -rn "style_trash" studio/ tests/`). `storage.py:1154-1162` calls `deleted_shas()` and `sha()` directly instead.
7. **Compatibility Property with Side Effects (`studio/models.py:59-62`) — VERIFIED**  
   `Models.checker` is defined as `property(lambda s: s.get("checker") if s._objs["checker"] is not None else None)`, which triggers `get("checker")` side effects (`last_used` update and `on_use` idle touch) on a read-only attribute access.
8. **Stale Notebooks, Smoke Script, and Orphan Docs — VERIFIED / REPORTED**  
   - `make_full.py:226` (**VERIFIED**): click-through checklist still names the legacy 6-tab UI (`Script / Voices / Subtitles / Visuals / Preview / Package`) and live archive search (`Pont du Gard`).
   - `colab_app_test.ipynb` (154 lines) vs `colab_app.ipynb` (206 lines) (**VERIFIED** line counts; **REPORTED** in `pass1/P1-04.md` and `pass2/P2-04.md` as 24 lines behind `make_app.py`).
   - `tests/smoke_app.py:19,25-43` (**REPORTED** in `pass2/P2-18.md`): uses hardcoded `/opt/pw-browsers/chromium` and stale pre-v3 selectors without `shell_compat.py`.
   - `tests/test_hardening_damaged.py:44,52-55` (**REPORTED** in `pass2/P2-18.md`): `os.path.relpath` returns `"channels/.../media.json"`, making `name == "media.json"` always False (dead sticky-refusal test block).
   - 5 orphan docs in `studio/docs/` (`gif-make.md`, `gif-preview.md`, `look-stale.md`, `script-voice-look.md`, `subtitle-studio.md`) (**REPORTED** in `pass2/P2-17.md`).

---

## 3. Duplicated Logic & Bypassed Safety Helpers

1. **60+ Raw `json.load()` Calls Bypassing `store.read_json()` — VERIFIED**  
   `store.read_json(path, default, damaged="aside", kind=dict, sticky=False)` (`studio/store.py:60-90`) was introduced to quarantine corrupt JSON as `.damaged` and raise `DamagedFile` instead of silently overwriting user data. However, `grep -rn "json\.load(" studio/` reveals over 60 raw `json.load()` calls across `studio/`, including:
   - `studio/session.py:178, 392, 412, 521, 764` (`review()` silently returns `{}` on `OSError`/`ValueError`; `_candidates()` has no error handling).
   - `studio/steps.py:200-205` (`_read_json()` silently returns `{}` on `OSError`/`ValueError` for `script_ui.json` and `sections.json`).
   - `studio/storage.py:89, 207, 665, 690, 711, 1020` (`duplicate_blank` at line 1020 silently swallows `OSError`/`ValueError` when reading `sections.json`).
   - `studio/looks.py:244, 258, 303, 324`, `studio/styles_lib.py:159, 182, 187, 192`, `studio/library.py:44, 65, 156, 165, 356`, `studio/gif_api.py:351, 513` (note: `gif_api.py:351, 513` also use unclosed `json.load(open(p))`).
2. **`duplicate_blank()` Skips `script.txt` and `SyncHub` Enqueue (`studio/storage.py:980-1026`) — VERIFIED**  
   Unlike `Session.new_video()` (`session.py:99,115-117`), `duplicate_blank()` writes `project.json`, `look.json`, and filtered `sections.json`, but does not write `script.txt` and does not enqueue the new files to `SyncHub`.

---

## 4. Global State, Concurrency & Guardrail Gaps

1. **Single Global `Session` Instance (`studio/app.py:229`, `studio/session.py:40-58`) — VERIFIED**  
   One `Session` object is shared by the entire Gradio server process. All page actions mutate whichever video is currently open on `S.dir`.
2. **`vidguard.py` Incomplete `READ_OPS` / `GLOBAL_PREFIX` & Opt-In Check (`studio/vidguard.py:6-28`, `studio/shell_api.py:117-170`) — VERIFIED**  
   - `READ_OPS` and `GLOBAL_PREFIX = ("sty_",)` omit read-only and global `shell_api` operations (`projects`, `voices`, `prefs_get`, `lib_*`, `sto_state`, `sto_files`, `sto_purge_check`, `backup_*`, `info`, `insp_ai`, `open`, `new`). If a stale tab sends `_vid`, these read/global calls are wrongly rejected with `"This tab shows another video. Reload."`.
   - Conversely, calls that omit `_vid` (`sent is None`) bypass `vidguard` completely (`vidguard.py:21`).
3. **Module-Level Mutable State in `gif_api.py` and `voices.py` — VERIFIED**  
   - `studio/gif_api.py:42-52`: `_RT = {}` and `_RT_LOCK = threading.Lock()` store per-video `G.Jobs()` runtimes globally in module memory, keyed by `S.dir`.
   - `studio/voices.py:261-285`: `_USED_CACHE = {}` caches `project.json` mtimes globally without lock protection, and `used_by(video_root)` only scans local `video_root/channels`, undercounting unrestored Drive-only videos on delete/replace warnings.
4. **Voices Bypass `SyncQueue`/`SyncHub` (`studio/voices.py:26-45, 89-90`) — VERIFIED**  
   `voices.py` writes directly to `S.shared` (`ref.wav`, `voice.json`) with zero `hub.enqueue` or `S._enq` calls.
5. **`takes._sig()` Uses `mtime` (`studio/takes.py:43-45`) — VERIFIED**  
   `_sig(path)` returns `f"{st.st_size}:{int(st.st_mtime * 1000)}"`. Restoring a project from Drive alters `mtime`, which **REPORTED** (`pass1/P1-13.md`, `pass2/P2-13.md`) breaks `current_id()` matching and causes duplicate take copies on `sync()`.

---

## 5. Schema, Cross-Module Coupling & Environment Mismatches

1. **Look Staleness & Copied Key Mismatch (`studio/prompts_api.py:66,195` vs `studio/scenes_api.py:196`) — VERIFIED**  
   - `prompts_api.op_brief()` records `L.note_copied(S, t, f"brief:{n}:{t}")` (`prompts_api.py:195`).
   - `scenes_api._stale()` only matches `re.fullmatch(r"scene:(\d+):(image|video)", str(k))` (`scenes_api.py:196`), and `prompts_api.state()` only checks `f"scene:{n}:{t}" in copies` (`prompts_api.py:66`). Consequently, `brief:` copies are invisible to both `copied` and `stale` badges.
2. **Missing `ovr` Argument in `op_many_apply()` (`studio/scenes_api.py:748`) — VERIFIED**  
   `op_many_apply` calls `beat_json(S, c, _dups(cs2), _stale(S))` without passing `ovr`, dropping `override` badges in the returned beats until a full `state` reload.
3. **`op_undo` Overwrites Override Staleness Hash (`studio/prompts_api.py:379`) — VERIFIED**  
   `op_undo()` passes only `(pv.get("text") if isinstance(pv, dict) else pv)` to `SA.set_overrides()`, re-stamping the current beat's hash instead of restoring prior staleness metadata.
4. **`Package.chapters[].at_s` Missing `allow_inf_nan=False` (`studio/spec.py:21-22, 267-269`) — VERIFIED / REPORTED**  
   `spec.Base` configures `ConfigDict(extra="forbid", validate_assignment=True)` without `allow_inf_nan=False`, and `Chapter.at_s: float = Field(..., ge=0)` has no finite guard (**VERIFIED**). **REPORTED** (`pass2/P2-07.md`): JSON `Infinity` is accepted in `Package.chapters[].at_s` and causes `OverflowError`.
5. **`validate_project()` Allows `bool` Schema (`studio/store.py:165` vs `studio/store.py:137`) — VERIFIED**  
   `load_project()` explicitly rejects `isinstance(sc, bool)` (`store.py:137`), whereas `validate_project()` only checks `isinstance(d.get("schema", 0), int)` (`store.py:165`), allowing `True`/`False` (`1`/`0`) to pass.
6. **Python Version Mismatch (`make_app.py:14-17`) — VERIFIED / REPORTED**  
   `make_app.py:14-17` hard-stops only on `< (3, 10)` and prints a non-blocking note for `>= (3, 13)`, pinning `gradio==6.32.0` and `fastapi<0.140` (`make_app.py:30`) (**VERIFIED**). VoxCPM2 README requires `Python >=3.10, <3.13` (**REPORTED** in `pass1/P1-04.md`, `pass1/P1-09.md`, `pass2/P2-02.md`).
7. **Test `sys.path` Hacks & Stale Path References — VERIFIED / REPORTED**  
   - **45+ files** in `studio-app/tests/` prepend `..` and `.` via `sys.path.insert(0, ...)` instead of installing `studio` as an editable package (`pyproject.toml`), and several test docstrings still reference `/home/user/gvenv/bin/python` (**VERIFIED**).
   - `studio/diagram.py:10` was already cleaned up to use `render.FONTS_DIR` (**VERIFIED**), whereas legacy `research/drawn_visuals/prototype/diagram.py` and `notes/drafts/bugs/repro/*.py` still hardcode `/home/user/...` or `/home/claude/...` (**REPORTED** in `pass2/P2-05.md`, `pass2/P2-07.md`).
8. **Global Login Lockout Behind Shared Tunnel (`studio/gate.py` / `pass1/P1-08.md`) — REPORTED**  
   5 failed login attempts trigger a global `429` lockout (`30s` doubling to `900s`) without per-IP differentiation behind the Colab share tunnel.

---

## 6. Low-Risk Refactoring Order

Execute in this order, running `python3 tests/run_all.py` and affected Playwright suites after each step:

1. **Step 1 — Dead Code & Hygiene (Zero Behavioral Risk):**
   - Remove unused `style_trash.blocked()` (`studio/style_trash.py:79-81`), unused `COMING_LATER`/`NOT_BUILT`/`NEVER_DONE` scaffolding (`studio/steps.py:17-19`), and close unclosed `open(p)` calls in `studio/gif_api.py:351,513` and `studio/diagram.py:301` with `with open(...)`.
   - Fix `tests/test_hardening_damaged.py:52-55` (`os.path.basename(path)` instead of `relpath`) so the sticky-refusal test actually executes.
2. **Step 2 — Targeted Correctness & Schema Fixes (Low Risk, High Impact):**
   - Fix `prompts_api.py:66,195` vs `scenes_api.py:196` key format (`brief:` vs `scene:`) so Prompt Builder copies register in `copied` and `stale` badges.
   - Pass `ovr` in `scenes_api.py:748` (`op_many_apply`) and preserve `store.read_json` / `bool` schema guard in `store.py:165`.
   - Add `allow_inf_nan=False` to `spec.Base.model_config` (`studio/spec.py:22`).
   - Expand `vidguard.READ_OPS` and `GLOBAL_PREFIX` (`studio/vidguard.py:6-7`) to include `shell_api` read/global ops (`projects`, `voices`, `prefs_get`, `lib_`, `sto_`, `backup_`, `info`, `insp_ai`, `open`, `new`).
3. **Step 3 — Centralize JSON Reads & `duplicate_blank` Parity (Low–Medium Risk):**
   - Replace raw `json.load()` calls in `session.py` (`review()`, `_candidates()`), `steps.py` (`_read_json()`), and `storage.py:1020` with `store.read_json(..., damaged="aside")` or explicit error handling.
   - Update `storage.duplicate_blank()` (`studio/storage.py:980-1026`) to write `script.txt` and enqueue created files to `SyncHub`.
4. **Step 4 — Packaging & Test Infrastructure (Low–Medium Risk):**
   - Add a minimal `pyproject.toml` in `YT/studio-app/` so `studio` can be installed editable (`pip install -e .`), allowing gradual removal of `sys.path.insert(0, ...)` across `tests/`.
   - Regenerate `colab_app_test.ipynb` from `make_app.py` (or deprecate it) and update `make_full.py:225-234` checklist to match v3 UI.
5. **Step 5 — Legacy UI & `shell_compat` Retirement (Medium Risk, Requires Test Migration):**
   - Migrate the remaining 10 legacy Playwright suites off `tests/shell_compat.py` to v3 `voice_page.js` / `scenes_page.js` selectors.
   - Remove legacy `gr.Tabs(elem_id="main-tabs")` (`app.py:81-138`), `script_page.js` legacy Voice mode, and `ui_text.py` legacy Visuals catalogue.
6. **Step 6 — Decompose Oversized Modules (`storage.py`, `session.py`) (Higher Risk, Post-Stabilization):**
   - Split `storage.py` (1,237 lines) into `storage_sync.py` (`SyncHub`/`SyncQueue`), `storage_archive.py` (`archive`/`restore`/manifests), and `storage_trash.py`.
   - Extract `Session` (`session.py`, 1,020 lines) responsibilities into focused service collaborators (`SectionStore`, `VisualPipeline`, `RenderController`) while keeping `Session` as a thin facade for existing callers.
