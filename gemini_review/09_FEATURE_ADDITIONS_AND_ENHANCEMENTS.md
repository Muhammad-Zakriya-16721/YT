# 09 — Feature Additions & Strategic Enhancements

- **Agent:** Agent 9 (Feature Additions & Strategic Enhancements Specialist)
- **Branch:** `GEMINI_REVIEW_POSSIBLE_BUGS` (`VERIFIED` via `git status -sb`)
- **Date:** 2026-12-14
- **Constraint Compliance:** Read-only across all core project files; only this report was written (`AGENT_RULES.md` Rules 1–22).
- **Labeling Standard (`AGENT_RULES.md` Rule 2 & 4):**
  - `VERIFIED`: Directly observed in primary files opened in `YT/` (`notes/`, `design/ia_v3/`, `BUILD_V3_*.md`, `skills/`, `stories/`, `studio-app/studio/`).
  - `REPORTED`: Observed only in secondary audit notes (`audit_notes/pass1/`, `audit_notes/pass2/`) or unverified user/session reports (`notes/suggestions/video1_findings.md`, `notes/COLAB_FEEDBACK_2026-12-08.md`).
  - `UNVERIFIED`: Cost/effort estimates (`S`/`M`/`L`), runtime behavior on real Colab/GPU, or unexecuted tests.

---

## 1. Partially Built, Stubbed, or Planned vs. Implemented

All 8 pipeline steps (`script`, `voice`, `look`, `scenes`, `subtitles`, `review`, `render`, `package`) exist in `studio-app/studio/steps.py` with `NOT_BUILT = set()` and `NEVER_DONE = set()` (`VERIFIED`: `studio-app/studio/steps.py:15-19`), and `app.py` mounts all 15 v3 UI components (`REPORTED`: `audit_notes/pass2/P2-12.md:56`). However, several capabilities are intentionally minimal (`v3-16` Render, `v3-17` Package), stubbed, or deferred in `notes/suggestions/`, `skills/`, `stories/`, and `design/ia_v3/`.

| Area | Planned / Spec / Skill Requirement | Current State in `studio-app/studio/` | Status & Source |
|---|---|---|---|
| **Legacy Gradio Tabs** | Replace old Script, Visuals, Preview, Package tabs cleanly | Old `gr.Tabs(elem_id="main-tabs")` and hidden `btn-render-tick` / `rtick` plumbing remain in `app.py` | `VERIFIED` (`notes/suggestions/render.md:25`, `notes/suggestions/package.md:26`); `REPORTED` (`P2-12.md:56`) |
| **Render Step (`v3-16` minimal)** | Per-beat segmented progress, `render_meta.json` ("out of date" chip), selected-beats draft range, fade in/out, cache log, post-render LUFS/black-frame QA, disk-space precheck | Core Draft (480p)/Final (16:9 & 9:16) render + `compile_visuals` + `elapsed` implemented in `render_api.py`; advanced items `NOT BUILT` | `VERIFIED` (`studio-app/studio/render_api.py:1-120`, `notes/suggestions/render.md:10-25`) |
| **Render Crash Recovery** | Resume/clean up `.part` files and preserve render state across server restarts | `render.py` caches per-shot clips so crashes resume at shot granularity; `render_state` is memory-only and no `.part` cleanup sweep runs on startup | `VERIFIED` (`studio-app/studio/render.py:1`, `studio-app/studio/render_api.py:2-3`, `notes/suggestions/render.md:22`) |
| **Package Step (`v3-17` minimal)** | 5 title options, Description "Rewrite", `thumbnail.png` in zip, `.vtt` & `prompts.md` in zip, Shorts package, "above more" preview line, "Published" status + URL, Inspector `package` Advanced | Builds 1 title/desc/chapters/tags, 5-item checklist, `rights_sheet.json`, `subtitles.srt`, and video zip; Inspector `package` Advanced says "coming later" | `VERIFIED` (`studio-app/studio/package_api.py:1-60`, `notes/suggestions/package.md:4-30`) |
| **Package Preflight Checks** | `skills/06-package.md` requires UTF-8 5000-byte check, `<`/`>` ban, 500-char tags limit, max 3 hashtags, banned-word honesty check on titles | `package.py:assemble()` checks only 3+ chapters, `0:00` start, 10 s+ duration, `len(desc) > 5000` chars, `len(pkg.title) > 100` chars | `VERIFIED` (`studio-app/studio/package.py:12-60`, `skills/06-package.md:10,36-50`) |
| **Multi-Speaker / Tagged Scripts** | Tagged format (`N:`, `N+:`, `NETI:`, `INANA:`) and per-speaker/per-paragraph voice assignment | `NOT SUPPORTED`: `voice_id` is per-video only; prefixes in text would be spoken aloud; `tagged_to_script.py` helper not written | `VERIFIED` (`skills/02-narration-craft.md:137-163`, `stories/inana_descent/styles/README.md:47-58`, `notes/suggestions/narration_skill.md:28-29`) |
| **Narration Pace / Tone / Per-Para Pause** | `spec/voice.md` lists per-paragraph pause and speed; users want tone/expression | Model (`adapters.tts()`) has no speed/emotion parameter; `pause` is project-wide (0.6 s default); per-para pause only via `[pause N]` | `VERIFIED` (`skills/02-narration-craft.md:156-161`, `notes/suggestions/voice.md:4-5`) |
| **Pronunciation Scope** | Mockup says pronunciations are "shared by every video of this narrator" | `pronounce.py` converts IPA->ARPAbet, `backup.py` backs up `shared/pronunciations.json`, but per-video vs narrator-level list gap noted | `VERIFIED` (`studio-app/studio/pronounce.py:1-44`, `studio-app/studio/backup.py:22`, `notes/suggestions/inspector.md:4`) |
| **Subtitle Contrast Cover-Crop** | Accurate contrast check when image aspect differs from `16:9` / `9:16` | `subtitle_api.py:408-409` has an explicit `pass` stub (`if (W > H) != (aspect != "9:16"): pass`) | `VERIFIED` (`studio-app/studio/subtitle_api.py:408-409`) |
| **Subtitle Pacing & Emphasis** | Engine SRT/VTT using style pacing; per-word emphasis/underline; estimated timing fallback | Per-word emphasis/underline `NOT BUILT`; engine SRT/VTT uses `sub_options` instead of style pacing; unaligned paragraphs omit captions in render | `VERIFIED` (`notes/suggestions/subtitles.md:14-20`) |
| **Diagram & Card Editors** | Inspector `Alt .`, 9:16 portrait validation/preview, safe-zone overlay, word-pinned reveal, multi-select | `Alt .` + `card`/`diagram` Inspector sections `BUILT` (saved beat only, not unsaved draft); `diagram_api.py:266` discards `_e` on portrait PNG export; `diagram_doc.py:511` resets `warns = []`; 9:16 preview & word-pinned reveal `NOT BUILT` | `VERIFIED` (`notes/suggestions/diagram.md:7-32`, `notes/suggestions/card.md:4-14`); `REPORTED` (`P2-15.md:67-68,115-145`) |
| **Backup Restore & Archive/Delete** | Settings Backup Restore (import zip), Archive/Duplicate/Soft-delete row actions on Home, per-video "Export all files as zip" | `backup.py` exports backup zip only (`restore.py` `NOT BUILT`); Home row actions moved/deferred; per-video full zip & Files list download gaps logged | `VERIFIED` (`studio-app/studio/backup.py:1-25`, `notes/FEATURE_CHECKLIST_V3.md:16`, `notes/suggestions/library_settings.md:9,27`, `notes/suggestions/home.md:1,17`) |
| **Drive Sync Parity** | All per-video and shared user files queued reliably via `SyncQueue` | `inspector/history/*.json`, `defaults/*.json`, `gif` presets, and `shared/library` bypass `SyncQueue` (either local-only or direct Drive writes) | `VERIFIED` (`notes/suggestions/inspector.md:6`, `notes/suggestions/styles.md:50,58`, `notes/suggestions/library_settings.md:8`, `notes/suggestions/gif.md:17`, `notes/suggestions/storage.md:2`) |
| **Diagnostics & Colab Honesty** | GPU name, real notebook link, server-since vs VM-start, smoke result in Settings | `diag.py` (`diag_dump`) implemented with PII scrubbing; GPU shows "not reported" unless `launch(gpu=...)` is wired; `smoke_<date>.json` not surfaced in Settings | `VERIFIED` (`studio-app/studio/diag.py:1-78`, `notes/suggestions/shell.md:8-9`, `notes/suggestions/models_colab.md:2-4`) |
| **Script Splitting & Structure** | Merge lone sentences < 2.5 s (`01-script.md`); insert/delete/reorder/split paragraphs after Start | Sentence < 2.5 s merge `not built yet`; paragraph count frozen after Start (`jobs.py` / `session.py`) | `VERIFIED` (`skills/01-script.md:43`, `notes/suggestions/script.md:3`, `notes/suggestions/script_render.md:6`) |

---

## 2. High-Value Feature Additions & Strategic Enhancements

Each proposal below is grounded directly in the repository's existing modules, `notes/suggestions/`, `skills/`, and `design/ia_v3/`. Effort labels (`XS`/`S`/`M`/`L`) come from the repo's own notes where present and are `UNVERIFIED`.

### A. Batch, Preset & Multi-Beat Workflow Enhancements
1. **Whole-Pipeline Prompt Chaining & Chunked Copy (`prompts_api.py`, `scenes_ui`):**
   - *Repo grounding:* `notes/suggestions/prompts.md:8-12` and `notes/suggestions/scenes.md:30-33`.
   - *Enhancement:* Allow feeding the chat AI's image-beat output into the video-beat brief so video prompts reference the chosen image prompt (`prompts.md:8`), surface a per-beat `prompt: own / built / copied` status chip on the Scenes row (`prompts.md:11`), and add a configurable chunk-size split for AI tools with prompt-length limits (`scenes.md:33`).
2. **ZIP Upload-Many & Editable Beat Assignment (`scenes_api.py`):**
   - *Repo grounding:* `notes/suggestions/scenes.md:15,23,30-31`.
   - *Enhancement:* Accept a `.zip` archive in the Upload-Many preview table, allow reassigning target beats inline before confirming, and preselect the video's last-used Source/Picture type (without silent submission).
3. **Channel-Scoped Presets & Shared Defaults Sync (`store.py`, `inspector_api.py`, `styles_lib.py`):**
   - *Repo grounding:* `notes/suggestions/inspector.md:5` and `notes/suggestions/styles.md:8,50`.
   - *Enhancement:* Add optional channel scoping to `shared/presets/<section>/`, add default Card/Diagram style consumers in the editors (`styles.md:43`), and route `defaults/*.json` and `presets/gif/` through `SyncHub.shared_queue()` so channel defaults survive Colab runtime resets.
4. **Bulk Style & Library Tagging / Multi-Select (`library.py`, `styles_lib.py`):**
   - *Repo grounding:* `notes/suggestions/library_settings.md:5` and `notes/suggestions/styles.md:40-41`.
   - *Enhancement:* Add a `tags` list and multi-select bulk bar to Library items (needed once libraries grow to 200–500+ clips) and bulk "delete all unused" with confirmation on Styles.
5. **"Make 3 Takes & Pick" + Take Housekeeping (`voice_api.py`, `takes.py`):**
   - *Repo grounding:* `notes/suggestions/narration_skill.md:32` and `notes/suggestions/voice.md:6`.
   - *Enhancement:* Add a one-click "Make 3 takes" action for expressive/difficult paragraphs (since seed variation is the only prosody lever in VoxCPM2) plus a "Keep only current take" cleanup action with confirmation to curb the 4x Drive storage growth (~230 MB per 10-min video with 3 takes; `voice.md:17`).

### B. Package, Export & Pre-Publish Preflight Checks
1. **Strict YouTube API & Honesty Preflight in `package.py:assemble()`:**
   - *Repo grounding:* `skills/06-package.md:10,36-50` vs `studio-app/studio/package.py:50-60`.
   - *Enhancement:* Close the documented validation gaps in `package.py` by enforcing:
     - UTF-8 byte length <= 5,000 bytes (not just `len(desc) > 5000` characters, since YouTube's API counts bytes).
     - Rejection of `<` and `>` in title and description (`06-package.md` R1, R5).
     - Tag total length <= 500 characters including commas (`06-package.md` R9) and hashtag count warning (> 3 or > 60).
     - Honesty/claim-status lint on title/thumbnail text (flagging banned words like `proven`, `solved`, `secret`, `impossible` unless all supporting claims are `documented`, `06-package.md` R3).
     - CC-BY credit completeness lint inside Package (author + title + URL; blocking CC BY-SA, `notes/suggestions/package.md:12`).
2. **Complete Package ZIP & Thumbnail Integration (`package_api.py`, `card_api.py`):**
   - *Repo grounding:* `notes/suggestions/package.md:6-14` and `notes/suggestions/card.md:11-12`.
   - *Enhancement:* Wire `card_api.op_png` to generate `thumbnail.png` (with a small-size legibility preview), include `cards.media_ids(doc)` image-layer credits in `credits_text()`, and add `.vtt`, `prompts.md`, and a Markdown pipeline export to the Package zip.
3. **Per-Video "Export All Files as ZIP" & Restore (`storage_api.py`, `backup.py`):**
   - *Repo grounding:* `notes/FEATURE_CHECKLIST_V3.md:16` and `notes/suggestions/library_settings.md:9,27`.
   - *Enhancement:* Add a per-video ZIP export + Files list download/copy-path action, and implement `restore.py` using the existing `backup.py` `manifest.json` (`path`, `size`, `sha256`) contract with collision/merge handling.
4. **Structured Credit Schema on `media.Registry` (`media.py`, `library.py`):**
   - *Repo grounding:* `notes/suggestions/library_settings.md:6-7`, `notes/suggestions/package.md:5`, `notes/suggestions/scenes.md:16`.
   - *Enhancement:* Replace free-text `licence_note` parsing with explicit `credit_author`, `credit_title`, `credit_url`, `licence`, and `library_id` fields so Package credits and Library "used-in" tracking are deterministic.

### C. Pronunciation, Multi-Speaker & Narration Craft Enhancements
1. **Narrator-Level Pronunciation Dictionary & Script Pre-Check (`pronounce.py`, `textprep.py`, `script_step_api.py`):**
   - *Repo grounding:* `notes/suggestions/inspector.md:4`, `notes/suggestions/video1_findings.md:3`, `notes/suggestions/narration_skill.md:31,52`.
   - *Enhancement:* Attach `pronunciations.json` per narrator/voice (with video overrides) rather than per-video only, add a Script-step warning chip for bare `[pause]` or unknown `[...]` tokens (`main_story_1.txt` had 6 bare `[pause]` tokens that `textprep.py` would read aloud; `skills/02-narration-craft.md:155`), and add a per-paragraph "Read aloud (spoken form)" preview (`notes/suggestions/script.md:7`).
2. **Tagged Multi-Speaker Script Import & Per-Speaker Voice Mapping (`skills/02-narration-craft.md` §8):**
   - *Repo grounding:* `skills/02-narration-craft.md:137-146`, `stories/inana_descent/styles/README.md:47-58`, `notes/suggestions/narration_skill.md:28-29`, `notes/suggestions/video1_findings.md:11`.
   - *Enhancement:*
     - *Near-term (`S`):* Ship `skills/tools/tagged_to_script.py` to convert `N:` / `N+:` / `SPEAKER:` files into today's single-voice `script` JSON (stripping prefixes and joining `N+` tags).
     - *Medium-term (`M`–`L`):* Add a per-video speaker-to-`voice_id` mapping table and per-paragraph `voice` field (with per-paragraph staleness hashing) so dialogue scenes do not confuse listeners.
3. **Narration Stats Integration & Minimum-Sentence Merge (`skills/tools/narration_stats.py`, `splitter.py`):**
   - *Repo grounding:* `skills/01-script.md:43` and `notes/suggestions/narration_skill.md:30`.
   - *Enhancement:* Implement the planned `< 2.5 s` lone-sentence merge in `splitter.py` and allow `narration_stats.py` to read actual `project.json` clip durations for real WPM-per-scene reporting.

### D. Subtitle, Diagram & Card Visual Enhancements
1. **Fix Subtitle Contrast Cover-Crop Stub & Engine Style Parity (`subtitle_api.py`, `subtitles.py`):**
   - *Repo grounding:* `studio-app/studio/subtitle_api.py:408-409` and `notes/suggestions/subtitles.md:19`.
   - *Enhancement:* Implement the center cover-crop coordinate transform at `subtitle_api.py:408-409` so 16:9 images checked for 9:16 captions (and vice versa) sample the actual visible region; unify engine SRT/VTT output to use the active subtitle style's pacing instead of `sub_options`.
2. **Subtitles Safe-Path Guard (`subtitle_api.py:325`):**
   - *Repo grounding:* `REPORTED` in `audit_notes/pass2/P2-15.md:65` (`subtitle_api.py:325` calls `render.ass_filter(assy)` without `render.safe_copy`).
   - *Enhancement:* Route `true_frame()` through `render.safe_copy` so project paths containing spaces, quotes, commas, or `=` never crash preview generation.
3. **Portrait Diagram Validation & 9:16 Preview Toggle (`diagram.py`, `diagram_api.py`, `diagram_doc.py`):**
   - *Repo grounding:* `notes/suggestions/diagram.md:12-13` and `REPORTED` in `P2-15.md:67-68,115-145`.
   - *Enhancement:* Stop discarding `_e` in `diagram_api.py:266` and `warns` in `diagram_doc.py:511`; validate `d.title`/`d.label` at `text_scale=1.3` for portrait (`diagram.py:111-112`), and add a 9:16 preview toggle + safe-zone overlay in the Diagram editor.
4. **Word-Pinned Diagram Reveals & Per-Word Subtitle Emphasis (`diagram_api.py`, `ass.py`):**
   - *Repo grounding:* `notes/suggestions/diagram.md:9` and `notes/suggestions/subtitles.md:14,16`.
   - *Enhancement:* Pin diagram reveal steps to aligned spoken words from `words.json` (instead of estimated beat seconds only) and add layout-stable per-word ASS emphasis/underline events.

### E. Render Pipeline, Post-Render QA & Progress Enhancements
1. **Per-Beat Progress, `render_meta.json`, and Staleness Tracking (`render.py`, `render_api.py`):**
   - *Repo grounding:* `notes/suggestions/render.md:11-14`, `notes/ui_ideas.md:17`.
   - *Enhancement:* Report `(beat_index, phase)` from `render.render()` (`"Beat 9 of 14 — adding subtitles"`), compute ETA after 3 beats, and persist `render_meta.json` (`kind`, `aspect`, `finished_at`, `plan_hash`, `words_hash`, `settings_hash`) so "out of date" chips survive server restarts and drive Package readiness accurately.
2. **Cache-Signature Completeness & Post-Render QA (`render.py`, `render_api.py`):**
   - *Repo grounding:* `notes/suggestions/render.md:20` and `REPORTED` in `P2-15.md:71` (`render.py:163` `_code_sig()` omits `render.py` and `diagram_doc.py`).
   - *Enhancement:* Include `render.py` and `diagram_doc.py` in `_code_sig()`, add a pre-render disk-space check, and add post-render QA (measured integrated LUFS vs target `-14`, black-frame detection, codec/resolution verification) plus a cache-hit log (`"9 of 14 beats unchanged, reused"`).
3. **16:9 + 9:16 Dual Queue & Contiguous Draft Range (`render_api.py`):**
   - *Repo grounding:* `notes/suggestions/render.md:16,20`.
   - *Enhancement:* Add a `beats=(start, end)` parameter for fast Draft spot-checks and a "Render 16:9 + 9:16" queued combo.

### F. Crash Recovery, Storage Sync & Backup/Restore Resilience
1. **Startup `.part` Cleanup & Mid-Render Recovery (`render_api.py`, `storage.py`):**
   - *Repo grounding:* `notes/suggestions/render.md:22` and `studio-app/studio/storage.py:452-476`.
   - *Enhancement:* Extend `storage.recover()` or `render_api` startup to sweep orphaned `.part`/`.tmp` render files left by a Colab kill, while surfacing cached beat-clip counts so the user sees what can be resumed.
2. **Close `SyncQueue` Gaps & Persist Notification History (`inspector_api.py`, `storage.py`, `shell_api.py`):**
   - *Repo grounding:* `notes/suggestions/inspector.md:6`, `notes/suggestions/storage.md:2,10`, `notes/suggestions/styles.md:50`, `notes/suggestions/gif.md:17`.
   - *Enhancement:* Enqueue `inspector/history/<section>.json`, `defaults/*.json`, and `presets/gif/*.json` into `SyncHub`, and persist a compact per-runtime/per-video event log so "since you were away" summaries survive F5 reloads (`notes/ui_ideas.md:58`).
3. **Global Non-JSON Tunnel Handler (`shell.js`):**
   - *Repo grounding:* `notes/suggestions/voice.md:18` and `notes/HANDOFF_MAIN.md:29`.
   - *Enhancement:* Wrap `window.fetch` for `/gradio_api/queue/*` in `shell.js` to convert 502 HTML responses from a dead Colab tunnel into `Studio.fail()` + quiet reconnect instead of Gradio's `"Could not parse server response"` toast storm.
4. **Incomplete/Corrupted Project Visibility & Corrupt `applied.json` Isolation (`home_api.py`, `inspector_api.py`):**
   - *Repo grounding:* `notes/FEATURE_CHECKLIST_V3.md:19`, `notes/suggestions/home.md:14`, `REPORTED` (`P2-12.md:126`).
   - *Enhancement:* Surface folders missing `project.json` as an honest "Incomplete" row on Home, and isolate per-video `applied.json` read errors in `inspector_api` so one damaged closed video never breaks Inspector for the open video.

### G. Diagnostics, Telemetry & Colab Operations
1. **Wire Real GPU, Notebook URL, and Smoke-Test Status (`diag.py`, `settings_api.py`, `make_app.py`):**
   - *Repo grounding:* `studio-app/studio/diag.py:60-77`, `notes/suggestions/shell.md:8-9`, `notes/suggestions/models_colab.md:2-4`.
   - *Enhancement:* Pass `nvidia-smi` GPU name and Colab notebook URL into `app.launch(gpu=..., notebook_url=...)`, display the last measured voice-model reload time next to "Free GPU memory", and surface `smoke_<date>.json` read-only in Settings > Connection.
2. **Global Kit CSS `<head>` Injection & `MutationObserver` Tooltip Cleanup (`app.py`, `vs/ui.js`):**
   - *Repo grounding:* `notes/suggestions/shell.md:4`, `notes/suggestions/voice.md:12-13`.
   - *Enhancement:* Move `ui.css`, `shell.css`, and page CSS `@media` rules into `<head><style>` (matching `frame.css`) so Gradio does not rewrite body-level `@media` selectors, and add a `MutationObserver` in `vs/ui.js` to clear stuck `data-vs-tip` tooltips when elements detach.
3. **App Version & Diagnostic Export Button (`studio/__init__.py`, `diag.py`, `settings_api.py`):**
   - *Repo grounding:* `notes/suggestions/library_settings.md:14`, `studio-app/studio/diag.py:18`.
   - *Enhancement:* Add `__version__` to `studio/__init__.py` (replacing the hardcoded `"IA v3"` string in `backup.py:14`) and expose a one-click "Download diagnostics JSON" button in Settings > Connection backed by `diag.dump()` (which already scrubs emails and password lines).

---

## 3. Open User Decisions & Blockers (`VERIFIED` in `notes/questions/`, `design/ia_v3/OPEN.md`)

1. **AI Vision / CLIP Check in Review (`notes/questions/review.md:2`):** New model dependency, size, and licence unchecked; copy/paste packet is the safe default.
2. **Package 5-Item Reminder Wording (`notes/questions/package.md:3`):** Legal-adjacent text needs user confirmation against live YouTube altered-content help pages (`UNVERIFIED` online).
3. **GIF `gifsicle` (`GPL-2.0`) & WebP/APNG (`notes/questions/gif.md:12-13`):** Parked on user licence/use-case approval.
4. **Styles Trash Purge (`notes/suggestions/styles.md:39`):** Permanent deletion ("empty trash") requires explicit user approval.
5. **Background Music & SFX (`notes/suggestions/effects_audio.md:3`):** Deferred pending user decision on licensing (CC0/own only) and UI placement (Sound step vs Scenes panel).
6. **Multi-Speaker & Narration Style (`notes/suggestions/narration_skill.md:34-52`, `notes/suggestions/video1_findings.md:11`):** Pending user listening feedback on `stories/inana_descent/styles/` (`style_A_count`, `style_B_voices`, `style_C_flow`).
7. **Real-Colab Verification (`notes/MORNING_2026-12-08.md:34-43`, `notes/HANDOFF_MAIN.md:44-45`):** Sessions 12, 14, 15, 16, 17, 21–25 and `COLAB_FEEDBACK_2026-12-08.md` fixes have not yet been end-to-end verified on a live Colab GPU runtime (`UNVERIFIED`).

---

## 4. Recommended Prioritization (Grounded in Repo Roadmap)

1. **P0 — Correctness & Crash/Safety Hardening (Low Risk, Immediate):**
   - Fix `subtitle_api.py:325` (`safe_copy`), `subtitle_api.py:408-409` (cover-crop stub), `diagram_api.py:266` / `diagram_doc.py:511` (portrait error/warning discard), `render.py:163` (`_code_sig` completeness), and `package.py:50-60` (UTF-8 bytes, `<`/`>`, tag length, hashtag count).
   - Run a real-Colab end-to-end pass on current `main` (rebuilding `voice-studio-core.zip` and `colab_app.ipynb`) to clear the `UNVERIFIED` runtime backlog.
2. **P1 — High-Leverage Workflow & Resilience Upgrades (`S`–`M`, `UNVERIFIED`):**
   - Add `render_meta.json` + per-beat progress + `.part` startup cleanup (`render.py`, `render_api.py`).
   - Close `SyncQueue` gaps (`inspector/history`, `defaults`, `presets/gif`) and implement `restore.py` from `backup.py` manifests.
   - Ship `skills/tools/tagged_to_script.py`, bare `[pause]` Script warnings, and narrator-level `pronunciations.json`.
   - Wire `gpu` and `notebook_url` into `app.launch()` / `diag.dump()`, and move kit `@media` CSS to `<head>`.
3. **P2 — Strategic Expansions (`M`–`L`, `UNVERIFIED`, User-Gated):**
   - Multi-speaker voice mapping per paragraph, structured `media.Registry` credits + Package `thumbnail.png`/Shorts packaging, ZIP Upload-Many in Scenes, and `studio/` legacy Gradio tab removal.
