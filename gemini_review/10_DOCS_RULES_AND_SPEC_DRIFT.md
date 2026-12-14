# Agent 10: Documentation, Rules & Spec-Drift Audit

**Branch:** `GEMINI_REVIEW_POSSIBLE_BUGS` (`VERIFIED`, `git -C YT branch --show-current`)  
**Rules Followed:** `AGENT_RULES.md` (Rules 1–22, `VERIFIED`).  
**Label Key:**
- `VERIFIED (<path>:<line>)` — directly observed in primary file or command output during this audit.
- `REPORTED (<pass_note>:<line>)` — observed in `audit_notes/pass1/` or `pass2/`, not independently re-opened beyond what is noted.
- `UNVERIFIED` — not tested at runtime (e.g., live Colab GPU/Drive execution, live Playwright suite run).

---

## 1. Governance & Root Documentation Contradictions / Stale State

1. **`CLAUDE.md` vs. actual repository state (`VERIFIED`, `CLAUDE.md:3,22` vs. `BUILD_V3_01..25.md`, `studio-app/studio/`):**
   - `CLAUDE.md:22` still states: `"as of 2026-12-03 PLANNING ONLY (18 build sessions, none started). Video 1 visual_plan round + skills 02-05 still pending."`
   - In reality, `BUILD_V3_01_SHELL.md` through `BUILD_V3_25_SCRIPT_RENDER.md` exist in `YT/` (`VERIFIED`), all 8 steps (`Script -> Voice -> Look -> Scenes -> Subtitles -> Review -> Render -> Package`) are implemented in `studio-app/studio/` (`VERIFIED`), and `skills/02-narration-craft.md` + `skills/tools/narration_stats.py` exist (`VERIFIED`).
   - Historical briefs (`BUILD_SLICE1.md`, `BUILD_UI1.md`, `BUILD_UI2.md`, `BUILD_UI3_QOL.md`, `BUILD_UI3_SCRIPT.md`, `DESIGN_IA_V3.md`) remain in the repo root alongside `BUILD_V3_*.md` (`VERIFIED`).

2. **`DESIGN_IA_V3.md` vs. `design/ia_v3/RULES.md` R15 (`VERIFIED`, `DESIGN_IA_V3.md:2` vs. `design/ia_v3/RULES.md:32`):**
   - `DESIGN_IA_V3.md:2` lists a 7-step per-video flow (`Script -> Voice -> Scenes -> Subtitles -> Review -> Render -> Package`), omitting `Look`.
   - `design/ia_v3/RULES.md:32` (R15) mandates **8 steps** (`Script, Voice, Look, Scenes, Subtitles, Review, Render, Package`) everywhere.

3. **`notes/HANDOFF_MAIN.md` stale status & open-item list (`VERIFIED`, `notes/HANDOFF_MAIN.md:6,54-56`):**
   - `HANDOFF_MAIN.md:6` still states `"CURRENT PHASE = PLANNING ONLY."`
   - `HANDOFF_MAIN.md:54` notes `design/ia_v3/spec/home.md` says `"7-step strip"`; when checked, `design/ia_v3/spec/home.md:5` now says `"8-step strip"` (`VERIFIED`), so that item in `HANDOFF_MAIN.md` is stale/already resolved.
   - `HANDOFF_MAIN.md:57` lists `card, diagram, gif, library, settings, styles, switcher_plus, voices, package, palette_firstrun` as unread before `"start build"`, which predates sessions 1–25.

4. **`design/ia_v3/spec/script.md` vs. `design/ia_v3/spec/look.md` (`VERIFIED`, `design/ia_v3/spec/script.md:17` vs. `RULES.md:32,34`):**
   - `spec/script.md:17` places `"Propose 3 looks"` and `Look` selection inside the Script step (`Title, Format, Voice, Look`), whereas `RULES.md` R15/R17 and `studio/steps.py` make `Look` its own dedicated Step 3 between Voice and Scenes (`REPORTED`, `P2-10:43`; `spec/script.md:17` `VERIFIED`).

5. **Conflicting `Today` date anchors across rule files (`VERIFIED`):**
   - `notes/WORKING_RULES.md:4` states `"Today is 2026-11-29"`, whereas `BUILD_V3_16_RENDER.md:9` and `BUILD_V3_22_MODELS_COLAB.md:4` state `"today is December 2026"` (`2026-12-07` / `2026-12-08`).

6. **Duplicate/shadow `BUILD_V3_*.md` drafts (`REPORTED`, `P1-05:18-24`, `P2-05:61`):**
   - `notes/drafts/briefs/BUILD_V3_11..17.md` remain in `notes/drafts/briefs/` alongside root `BUILD_V3_11..17.md` (`REPORTED`, `P2-05:61`).

---

## 2. Guide (`guide/`) & In-App Docs (`studio/docs/`) Drift vs. Code

1. **`guide/README.md` vs. `skills/` (`VERIFIED`, `guide/README.md:3` vs. `skills/`):**
   - `guide/README.md:3` claims `"skills 02-05 are not written yet"`, whereas `skills/02-narration-craft.md` and `skills/tools/narration_stats.py` exist in `YT/skills/` (`VERIFIED`). `guide/START_HERE.md:7` also omits `02-narration-craft.md`.

2. **`guide/steps/02_voice.md` vs. `studio/voice_api.py` & `studio/takes.py` (`VERIFIED`):**
   - `guide/steps/02_voice.md:7` tells the guide to ask `"Speed/pace preference? ... Changes go in Advanced > voice section (speed, pause after, pronunciation list, seed)."` However, `studio/voice_api.py` has no voice `speed` setting (only `lock_seed`, `pause`, `steps`, `cfg` — `REPORTED`, `P2-13:59`).
   - `guide/steps/02_voice.md:11` states `"Takes: up to 3 per paragraph"`, whereas `studio/takes.py:3,14` sets `MAX_UNPINNED = 5` (noting `"was 3 with a silent drop of the oldest"`).

3. **`guide/steps/07_render.md` internal contradiction (`VERIFIED`, `guide/steps/07_render.md:2` vs. `:8`):**
   - Line 2 states: `"NOT built yet: per-beat progress bar, out-of-date chip, beat range, fades, 540p draft."`
   - Line 8 instructs the user: `"watch progress (per-beat bar, elapsed, ETA only after measured beats)"` — contradicting Line 2.

4. **`studio-app/studio/steps.py` stale subtitle hint (`VERIFIED`, `studio-app/studio/steps.py:192`):**
   - `hints()` returns `"subtitles": "Choose a caption style and apply it. Next is Render."` — contradicting the 8-step order where **Review** (Step 6) follows Subtitles (Step 5).

5. **`studio-app/studio/docs/` stale & orphan docs (`VERIFIED`):**
   - `studio/docs/steps.md:7`: `"Render and Package have no page yet. They never block you, so the counter cannot reach 8 of 8 yet."` — stale; all 8 steps are built.
   - `studio/docs/home-search.md:2`: `"Done means every step that is built is done; Package and the later steps count once they are built."` — stale.
   - `studio/docs/library-page.md:5`: `"Cards and Diagrams get their own libraries when their editors are built."` — stale; Card and Diagram editors are built.
   - `studio/docs/scenes-cards.md:2`: describes only a simple title card (`"a big title and one small line on a plain background"`), omitting the layered Card Editor.
   - `studio/docs/home-strip.md:8`: documents `"Dotted underline: not built yet (never blocks)."`
   - 5 orphan doc files (`look-stale.md`, `gif-make.md`, `gif-preview.md`, `script-voice-look.md`, `subtitle-studio.md`) have zero references anywhere in `studio-app/studio/` (`VERIFIED` via `grep` returning `NO_REFS`).

6. **Stale `"Coming later"` / `"not built yet"` UI copy in `studio/static/` (`VERIFIED`):**
   - `studio/static/shell.js:132`: `#why-pop` states `"Review is built in a later session and never blocks you."` (Review is built).
   - `studio/static/shell.js:107,298`: `PAGE_NOTE` retains `"Coming later"` placeholders for `library` and `settings` (both are built).
   - `studio/static/inspector.js:415`: `"Editing them arrives with the prompt builder."` (Prompt builder is built).
   - `studio/static/inspector.js:550`: `NO_SECTION_WHY = {package: 'Coming later'}` (Package step is built).
   - `studio/static/diagram_page.js:262`: disabled button `"Coming later: reuse in other videos"` and tooltip `"saved designs will be listed in Styles > Diagrams once the Styles page exists."` (Styles page is built).

---

## 3. `BUILD_V3_*.md` Spec vs. `studio-app/` Code Drift

1. **`BUILD_V3_16_RENDER.md` vs. `studio/session.py` & `studio/spec.py` (`VERIFIED`):**
   - **Draft resolution:** `BUILD_V3_16_RENDER.md:26,37` notes the mockup specifies `"540p draft"`, whereas `studio/session.py:928` (`_render_job`) hardcodes `resolution: "480p", x264_preset: "veryfast", crf: 28` and `studio/spec.py:250` lists `Literal["480p", "720p", "1080p", "1440p"]` (no `540p`).
   - **Fade in/out:** `BUILD_V3_16_RENDER.md:26,39` lists `"Fade in and out"` in the mockup/spec, whereas `studio/spec.py:247-257` (`Render`) has no fade field (only `SubtitleStyle.fade_ms` and `Annotation.anim == "fade"` exist in `spec.py`).
   - **Loudness default:** `BUILD_V3_16_RENDER.md:26` notes mockup shows `-16 LUFS`, whereas `studio/spec.py:255` defaults `loudness_lufs` to `-14.0`.
   - **Per-beat progress:** `BUILD_V3_16_RENDER.md:27,37,49` specifies per-beat segmented progress `(beat index, phase)`, whereas `studio/session.py:944-945` (`prog(x)`) passes a single float `0..1`.

2. **`BUILD_V3_17_PACKAGE.md` vs. `studio/package_api.py` (`REPORTED`, `P1-15`, `P2-15`):**
   - `BUILD_V3_17_PACKAGE.md:26` notes `schemas/package.json` did not exist at draft time; `package_api.py` and `package_ui.py` were subsequently implemented (`VERIFIED` file presence in `studio/`), while `inspector.js:550` still marks `package: 'Coming later'` (`VERIFIED`).

3. **`BUILD_V3_22_MODELS_COLAB.md` vs. `studio-app/make_app.py` (`VERIFIED`):**
   - `BUILD_V3_22_MODELS_COLAB.md:17` requires rebuilding `colab_app.ipynb` via `make_app.py` and keeping `test_fix_7_notebooks` green. `colab_app.ipynb` and `deliver/colab_app.ipynb` match `make_app.APP` (`VERIFIED`), **but** `colab_app_test.ipynb` (cell 1: 754 chars vs. 2707 chars) and `colab_full_test.ipynb` (cell 1: 738 chars vs. 2707 chars) are **STALE** relative to `make_app.py` and `make_full.py` (`VERIFIED`), and `test_fix_7_notebooks.py` fails to catch them (`REPORTED`, `P2-11:61`).

4. **`studio-app/README.md` (`VERIFIED`, `studio-app/README.md:6-26`):**
   - Lists only 10 legacy backend modules (`splitter.py`..`preview.py`) out of 80+ modules now in `studio/` (`VERIFIED`).
   - Line 22 omits `colab_smoke.py` from its description of `make_zip.py` (`make_zip.py:19` includes `colab_smoke.py`).

---

## 4. Missing Setup, Dependency & Environment Documentation

No `requirements.txt`, `pyproject.toml`, `setup.py`, `Pipfile`, or `environment.yml` exists anywhere in `YT/` (`VERIFIED` via `find`). Setup/dependency facts are scattered or missing:

1. **Python 3.11 vs. 3.12 vs. 3.13 (`VERIFIED`):**
   - Local audit VM runs `Python 3.11.2` (`VERIFIED`).
   - `studio-app/tests/playwright_shell3.py:396` uses a backslash inside an f-string expression (`f"...{pg.evaluate('...\\'.vs-toast\\')...')}"`), which raises `SyntaxError: f-string expression part cannot include a backslash` on Python `< 3.12` (PEP 701 was introduced in Python 3.12) (`VERIFIED` via `ast.parse` on Python 3.11.2).
   - Conversely, `make_app.py:16-17` notes VoxCPM README specifies Python `3.10 to 3.12`, while Colab tested Python `3.13` on `2026-12-09`. Neither `README.md` nor `studio-app/README.md` documents the required Python version (`>= 3.12` for all tests, `3.10–3.12` / Colab `3.13` for VoxCPM).

2. **FFmpeg 6+ & `libass` (`VERIFIED`):**
   - `studio/media.py`, `studio/render.py`, `studio/gif_core.py`, `studio/ass.py`, and `studio/subtitle_api.py` invoke `ffmpeg` / `ffprobe` (including `libass` `ass=` filter, `tpad`, Hable tonemapping, two-pass `palettegen`/`paletteuse`).
   - Local audit VM has `ffmpeg 5.1.9` (`VERIFIED`), while no root or `studio-app/README.md` documents the required minimum FFmpeg version (e.g., FFmpeg 6+ if newer filters/flags are expected) or `libass` / `Inter` font prerequisites (`REPORTED`, `P1-03:89`).

3. **Pillow (`PIL`) & `MAX_IMAGE_PIXELS` (`VERIFIED`):**
   - `PIL` (Pillow) is imported by **11 files** in `studio/` and **21 files** in `tests/` (`VERIFIED` via AST scan), yet Pillow is **missing** from `make_app.py:30` (`PKGS = ['voxcpm', 'soundfile', 'gradio==6.32.0', 'fastapi<0.140', 'pydantic', 'psutil']`), relying on Colab's preinstalled environment.
   - `studio/media.py:199` mutates global `Image.MAX_IMAGE_PIXELS = MAX_PX * MAX_PX` (`REPORTED`, `P2-14:16`).

4. **Missing Dependencies in `make_app.py` `PKGS` vs. Actual Imports (`VERIFIED`):**
   - AST scan of `studio-app/studio/*.py` and `studio/visual/*.py` shows third-party imports: `PIL` (11), `gradio` (21), `librosa` (1), `numpy` (11), `pydantic` (5), `requests` (3), `starlette` (2), `torch` (3), `transformers` (2), `voxcpm` (2).
   - `make_app.py:30` only installs `['voxcpm', 'soundfile', 'gradio==6.32.0', 'fastapi<0.140', 'pydantic', 'psutil']`, leaving `numpy`, `Pillow`, `requests`, `librosa`, `torch`, `transformers`, and `starlette` undocumented/implicit.

5. **Playwright & Browser Install (`VERIFIED`):**
   - **35** `tests/playwright_*.py` / `shots_*.py` files import `playwright` (`VERIFIED` via AST scan), and `tests/smoke_app.py:1` references `/home/user/gvenv/bin/python`, while `smoke_app.py:19` and `BUILD_V3_22_MODELS_COLAB.md:18` hardcode `executable_path='/opt/pw-browsers/chromium'`.
   - `/opt/pw-browsers/` does not exist in this VM (`VERIFIED`), `tests/run_all.py` excludes `playwright_*.py` and `smoke_app.py` (`VERIFIED`, `run_all.py:4` only globs `test_*.py`), and no doc explains how to install `playwright` or run `playwright install chromium` for local E2E testing.

---

## 5. Doc Cleanup & Remediation Recommendations

1. **Create `studio-app/requirements.txt` and `requirements-dev.txt`:** Pin/list runtime (`gradio==6.32.0`, `fastapi<0.140`, `pydantic`, `numpy`, `Pillow`, `requests`, `librosa`, `soundfile`, `psutil`, `torch`, `transformers`, `voxcpm`) and dev/test (`playwright`) dependencies, plus system prerequisites (`ffmpeg` version + `libass`, `playwright install chromium`, Python `>=3.12` if PEP 701 f-strings are kept, or fix `playwright_shell3.py:396` for Python 3.11 compatibility).
2. **Update `CLAUDE.md` & `README.md`:** Replace the stale `2026-12-03 PLANNING ONLY` status in `CLAUDE.md:22` with current post-v3-25 status; archive or move historical `BUILD_SLICE1.md`, `BUILD_UI*.md`, `DESIGN_IA_V3.md`, and `notes/drafts/briefs/BUILD_V3_*.md` into a `docs/archive/` folder so agents do not read superseded 7-step specs.
3. **Sync `guide/` and `studio/docs/` with built code:**
   - Update `guide/README.md` and `guide/START_HERE.md` to reference `skills/02-narration-craft.md` and `skills/tools/narration_stats.py`.
   - Remove non-existent `speed` setting and update take limit (`3` -> `5`) in `guide/steps/02_voice.md`.
   - Resolve the `per-beat bar` contradiction in `guide/steps/07_render.md:2,8`.
   - Update `studio/steps.py:192` (`Next is Review`, not `Render`), `studio/docs/{steps,home-search,library-page,scenes-cards,home-strip}.md`, and remove/wire the 5 orphan docs.
4. **Remove stale `"Coming later"` UI strings:** Update `shell.js:107,132,298`, `inspector.js:415,550`, and `diagram_page.js:262` to reflect that Review, Prompt Builder, Package, Library, Settings, and Styles are built.
5. **Regenerate stale Colab test notebooks:** Run `make_app.py` and `make_full.py` to refresh `colab_app_test.ipynb` and `colab_full_test.ipynb`, and extend `test_fix_7_notebooks.py` to verify both.
