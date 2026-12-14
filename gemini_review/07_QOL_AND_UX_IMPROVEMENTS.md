# QOL & UX Improvements Review (Agent 7)

- **Branch**: `GEMINI_REVIEW_POSSIBLE_BUGS` (`VERIFIED`)
- **Path Note**: The prompt references `studio-app/ui/` and `studio-app/studio/`. `studio-app/ui/` does not exist in this repository; all v3 UI static assets (`.js`, `.css`, `login.html`) and Python backend modules live under `studio-app/studio/` (`VERIFIED`).
- **Verification Legend**:
  - `VERIFIED`: Directly observed in an opened primary source file in `studio-app/studio/`, `notes/`, `design/ia_v3/`, or git state.
  - `REPORTED`: Documented in `audit_notes/pass2/` (`P2-04.md`, `P2-12.md`–`P2-16.md`) or `notes/` (`COLAB_FEEDBACK_2026-12-08.md`, `user_feedback_2026-12-03.md`, `ui_ideas.md`, `FEATURE_CHECKLIST_V3.md`) and not independently re-opened in full here.
  - `UNVERIFIED`: Not yet confirmed in primary source or runtime.

---

## 1. Reconciliation of `COLAB_FEEDBACK_2026-12-08.md` (Build `9219668` vs Current Branch)

### Already Fixed / Implemented (`VERIFIED`)
- **Gradio loading splash**: `studio-app/studio/static/splash.js:1-12` and `studio-app/studio/static/splash.css:1-8` replace Gradio's default spinner with `#vs-splash` ("Starting Voice Studio", live elapsed timer, `>= 20 s` hint).
- **Native number spinners**: `studio-app/studio/static/vs/ui.css:340-341` suppresses `::-webkit-inner-spin-button` / `outer-spin-button` and sets `appearance: textfield`; `studio-app/studio/static/script_step.js:82` uses `.vs-stepper` `-`/`+` buttons.
- **Open/selected/expanded visual highlight**: `studio-app/studio/static/vs/ui.css:334-337` applies `--vs-on-bg`, `--vs-on-bd`, and `--vs-on-bar` across `[aria-expanded="true"]`, `[aria-selected="true"]`, and `details[open]>summary`.
- **Search bar sizing & hover**: `studio-app/studio/static/vs/ui.css:343-352` sets `.vs-search` (`min-width: 280px; height: 36px` with hover/focus-within/clear) and `studio-app/studio/static/frame.css:199` scales to `height: 40px` at `@media (min-width: 1440px)`.
- **Channel & episode numbering `(i)` helper**: `studio-app/studio/static/script_step.js:79` renders `VS.infoBtn(...)` explaining Channel and `EP01, EP02...`.
- **`Shift+Enter` paragraph split**: `studio-app/studio/static/script_step.js:585-586` handles `Shift+Enter` (non-IME) to split or start a new paragraph in New mode.
- **Whisper transcribe flow in New Voice drawer**: `studio-app/studio/static/voice_page.js:535-560` provides "Transcribe with Whisper" (`[data-w="trans"]`), `Accept`, `Edit`, `Remove`, and `Re-transcribe`.
- **Home row action wording**: `studio-app/studio/static/home.js:209` now uses `Open video overview`.
- **Footer Next label & `Ctrl+Enter` isolation**: `studio-app/studio/static/shell.js:153, 432` displays `<span id="ft-next-l">` with `Alt →`; `studio-app/studio/static/script_page.js:163` isolates `Ctrl+Enter` from Voice so it does not regenerate stale paragraphs.

### Still Broken or Rough (`VERIFIED`)
- **Connection popover GPU placeholder**: `studio-app/studio/static/shell.js:334` (`drawCp()`) still hardcodes `['GPU', 'not reported by this build']`, even though `studio-app/studio/settings_api.py:58-60+` (`probe_gpu()`) and `studio-app/studio/static/settings.js:68` already report the real GPU name and VRAM.
  - **Fix**: Pass GPU telemetry from `shell_api.py` / `settings_api.probe_gpu()` into the connection popover so `drawCp()` shows the actual GPU and VRAM.
- **`unload_after_work` ignores `idle.NEVER_AUTO`**: `studio-app/studio/storage_api.py:262-263` builds auto-unload tasks for `[i for i in _models_info(S) if i["loaded"] and not i["pinned"]]` without checking `S.idle.never_auto` (on Colab, `voice`/VoxCPM2 can OOM on reload).
  - **Fix**: Filter out models in `S.idle.never_auto` (or expose a clear pin/never-unload warning in the UI).
- **"Open Colab" fallback URL**: `studio-app/studio/static/shell.js:140-143, 344-350` defaults to `https://colab.research.google.com/` unless the user manually saves their notebook URL in Settings > Connection.
  - **Fix**: Prompt once or surface an inline "Set notebook URL" action directly in the Connection popover when no URL is saved.

---

## 2. QOL & UX Improvements by Dimension

### 2.1 Keyboard Navigation
1. **Scenes Next-Needing shortcut mismatch (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/scenes_page.js:60, 594, 602-603`
   - **Issue**: `#scn-next` displays `<kbd>J</kbd>`, while `HELP_KEYS` and `keys()` bind `Shift+J` (`k === 'J'`) to `jumpNeeding()` and lowercase `j` to `step(1)`.
   - **Fix**: Update the button hint to `<kbd>Shift+J</kbd>` (or bind lowercase `j` consistently if intended).
2. **Footer `aria-describedby` collision on Step 1 (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/shell.js:434-436`
   - **Issue**: Both `#ft-back` and `#ft-next` reference `aria-describedby="ft-why-t"`, but `#ft-why-t` only holds Next's `why` when `!en`, overwriting Back's disabled explanation for screen readers on Step 1.
   - **Fix**: Give `#ft-back` and `#ft-next` separate `aria-describedby` targets (or split the explanation spans).
3. **`Alt+Right` skipped on Script "Start process" (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/shell.js:153, 604`
   - **Issue**: `#ft-next` displays `<kbd>Alt →</kbd>`, but the `Alt+Right` handler skips clicking `#ft-next` when `dataset.target === '__create'`.
   - **Fix**: Allow `Alt+Right` to trigger `#ft-next` when `dataset.target === '__create'` (or hide the `<kbd>Alt →</kbd>` hint in that state).
4. **Global bare `Enter` on Render page (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/render_page.js:161-162`
   - **Issue**: Pressing bare `Enter` anywhere outside inputs/buttons starts a render, risking accidental expensive Draft/Final renders.
   - **Fix**: Require `Ctrl+Enter` / `Cmd+Enter` (matching Script/Inspector conventions) or focus on the primary render button.

### 2.2 Error Messages & Dead/Stale Copy
1. **Empty `"Cannot render yet: "` blocker message (`VERIFIED`)**
   - **Location**: `studio-app/studio/render_api.py:118`
   - **Issue**: `"cannot render: " + "; ".join(p.text for p in res["problems"] if p.level == "block") or "the scenes could not be prepared"` evaluates `+` before `or`, so when no `block`-level problem exists, `"cannot render: "` is truthy and the user sees an empty `"Cannot render yet: "`.
   - **Fix**: Parenthesize the `or` fallback: `"cannot render: " + ("; ".join(...) or "the scenes could not be prepared")`.
2. **Stale "coming later" / "later session" copy (`VERIFIED`)**
   - **Locations**:
     - `studio-app/studio/static/shell.js:132`: `#why-pop` states `"Review is built in a later session and never blocks you."` (Review is already built).
     - `studio-app/studio/static/subtitle_page.js:95`: `#sb-manage` ("Manage" saved styles) is hardcoded `disabled` with `"Styles opens in a later step of this build"`, even though Styles exists.
     - `studio-app/studio/static/inspector.js:415, 550`: `NO_SECTION_WHY = {package: 'Coming later'}` and `"Editing them arrives with the prompt builder."`
     - `studio-app/studio/static/diagram_page.js:262`: `"Coming later: saved designs will be listed in Styles > Diagrams once the Styles page exists."`
   - **Fix**: Wire `#sb-manage` to the Styles page, remove stale "later session/build" copy in `#why-pop` and `diagram_page.js`, and replace `Coming later` with accurate status or remove unbuilt affordances.
3. **Broken `#vp-look` button on Home overview (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/home.js:149, 223-242`
   - **Issue**: `#vp-look` uses `data-go-step="look"`, while `home.js`'s delegated click handler only matches `[data-go]`, making the Look button unresponsive after `repaint()`.
   - **Fix**: Handle `[data-go-step]` in `home.js`'s delegated click handler (or switch `#vp-look` to `data-go`).
4. **Disabled Render controls without `data-vs-tip` (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/render_page.js:69, 74`
   - **Issue**: Draft/Final cards and `16:9` / `9:16` format buttons are `disabled` during an active render without a `data-vs-tip` explaining why (violating `design/ia_v3/RULES.md` R18).
   - **Fix**: Set `data-vs-tip="Wait for the current render to finish (or cancel it)."` whenever those controls are disabled.
5. **Damaged video mislabeled as `"Restoring"` (`VERIFIED`)**
   - **Location**: `studio-app/studio/shell_api.py:55-58`
   - **Issue**: `projects()` sets `"label": "On Drive only" if p["storage"] == "drive" else "Restoring"`, mislabeling `p["storage"] == "damaged"` videos as `"Restoring"`.
   - **Fix**: Add an explicit `"Damaged"` label branch for `p["storage"] == "damaged"`.
6. **`ui_prefs.json` damaged-file silent fallback vs save crash (`VERIFIED`)**
   - **Location**: `studio-app/studio/shell_api.py:95-114`
   - **Issue**: `prefs_get` catches `store.DamagedFile` and silently returns defaults, whereas `prefs_set` calls `_prefs_raw(S)` unguarded, raising `DamagedFile` on save instead of surfacing a clear recovery message.
   - **Fix**: Surface a clear warning banner/toast when `ui_prefs.json` is `.damaged` and return a structured error on `prefs_set` with a "Reset preferences" action.
7. **Voice test cancellation reported as `"error"` (`VERIFIED`)**
   - **Location**: `studio-app/studio/voices_api.py:251-262`
   - **Issue**: If `_tts` raises a cancellation exception before `job.get("stop")` is checked at line 252, `except Exception as e` sets `status="error"` instead of `"stopped"`.
   - **Fix**: Catch cancellation explicitly (or check `job.get("stop")` inside the `except` block) and set `status="stopped"`.

### 2.3 Progress Honesty & Resource/Motion Hygiene
1. **Render progress & ETA (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/render_page.js:88-90, 100-104`
   - **Status**: Good baseline—uses measured `scaleX(r.progress)`, gates ETA on `elapsed >= 6 && progress >= 0.12`, and updates document title `%`.
2. **Unmanaged timer & listeners on Voice page (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/voice_page.js:677, 679, 686`
   - **Issue**: `setInterval(..., 1000)` at line 686 runs outside `Studio.conn` and is not registered in `__mine` (nor are the `studio:view` listener at 677 or `ResizeObserver` at 679), causing background polling/leaks after navigating away.
   - **Fix**: Push cleanup callbacks for the interval, `studio:view` listener, and `ResizeObserver.disconnect()` into `__mine`.
3. **Reduced-motion CSS & JS compliance (`REPORTED` in `P2-16.md`; JS animation `VERIFIED` / CSS sweep `REPORTED`)**
   - **Issue**: `P2-16.md` reports 12 CSS files lack `@media (prefers-reduced-motion: reduce)` and `static/voice_page.js:466, 468` animates `backgroundColor` directly without checking the user's `motion` preference.
   - **Fix**: Respect `motion === 'reduce'` and `prefers-reduced-motion: reduce` across CSS transitions and JS-driven animations.

### 2.4 Undo / Redo
1. **No shared Undo/Redo stack (`VERIFIED`)**
   - **Locations**: `studio-app/studio/static/editor_kit.js` (30 lines, no shared undo stack); local implementations exist only in `card_page.js:129, 142-143`, `diagram_page.js:55-56`, `inspector.js:242-256`, and `subtitle_page.js:664`.
   - **Gaps**:
     - `studio-app/studio/static/script_step.js:359` only has single-step `cleanUndo` and otherwise relies on native `<textarea>` `Ctrl+Z`.
     - `studio-app/studio/static/scenes_page.js:304-307` has a 9 s undo toast only for media replacement (no undo for beat edits, splits, or bulk actions).
     - `studio-app/studio/static/storage.js:79` has an 8 s undo toast for soft-delete.
     - `studio-app/studio/static/inspector.js:528` blocks `Ctrl+Z` / `Ctrl+Shift+Z` when focus is inside a `<textarea>` (e.g., JSON/AI tabs).
   - **Fix**: Extract a lightweight `UndoStack` helper in `editor_kit.js` (with `Ctrl+Z` / `Ctrl+Shift+Z` + visible Undo/Redo buttons) and extend it to Scenes and Script edits.
2. **Backend undo edge cases (`REPORTED` in `P2-14.md`)**
   - `prompts_api.py:379`: `op_undo` reportedly re-stamps override hash.
   - `styles_lib.py:577-596`: Subtitle undo for an open video reportedly misses Drive enqueue.

### 2.5 Drag / Drop
1. **Scenes beat drop & paste (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/scenes_page.js:221-222, 511, 617-618`
   - **Status**: Supports drag/drop, `Ctrl+V` paste, multi-file filename beat matching (`#scn-many`), and prevents accidental browser navigation on window drops.
   - **Rough edge**: Visual drop-target feedback across non-active beats could be clearer during multi-file dragover.
2. **Voice import restricted to WAV only (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/voice_page.js:518, 526, 622`
   - **Issue**: New-voice import drop zone only accepts `.wav` (`<= 60 MB`) and rejects `.mp3` / `.m4a` / `.flac` instead of auto-converting via `ffmpeg`.
   - **Fix**: Accept common audio formats (`.mp3`, `.m4a`, `.flac`, `.ogg`) and normalize to WAV on the backend via `ffmpeg` with a progress indicator.
3. **Card & Diagram layer reordering (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/card_page.js:478-481`, `studio-app/studio/static/diagram_page.js:193-196`
   - **Status**: Both support drag-and-drop reordering plus `Alt+Up` / `Alt+Down` keyboard reordering.

### 2.6 Preview Responsiveness
1. **Subtitles true-frame preview safety & color accuracy (`VERIFIED`)**
   - **Location**: `studio-app/studio/subtitle_api.py:325, 408-409`
   - **Issue**:
     - `true_frame()` passes `assy` directly to `render.ass_filter(assy)` without `render.safe_copy` (risking FFmpeg filter-parsing failures on paths with special characters) and omits `bt709 -> rgb24` color conversion, causing preview color drift vs final render (`REPORTED` in `P2-15.md`, `render.ass_filter` call `VERIFIED` at line 325).
     - `contrast()` has a `pass` stub at lines 408-409 when aspect ratio differs (`(W > H) != (aspect != "9:16")`), so cover-cropped images are sampled across the uncropped frame instead of the visible center crop.
   - **Fix**: Use `render.safe_copy` and matching color-space flags in `true_frame()`, and implement the cover-crop math in `contrast()`.
2. **Debounce coverage (`VERIFIED`)**
   - **Locations**: `subtitle_page.js:58, 81, 206, 467, 488-489, 496` (350–750 ms), `gif_page.js:186, 196, 359` (350–400 ms), `card_page.js:134, 351` & `diagram_page.js:52, 59, 314` (60–1100 ms).
   - **QOL improvement**: Show a subtle "Updating preview..." indicator when `showTrue` (750 ms + FFmpeg) or `gif_page` preview is pending so rapid slider drags don't look unresponsive.

### 2.7 Onboarding, First-Run & Inline Docs
1. **Login lockout button contrast (`VERIFIED`)**
   - **Location**: `studio-app/studio/login.html:29`
   - **Issue**: Disabled submit button during lockout uses `opacity: .6`, reducing contrast; the lockout timer text is clear, and pre-auth server state is properly hidden (`R19`).
2. **Channel/episode `(i)` lacks `data-doc` link (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/script_step.js:79`
   - **Issue**: The Channel & episode numbering `(i)` button shows inline tooltip text but has no `data-doc` attribute to open the full doc reader, unlike `script-format` or `script-clean`.
   - **Fix**: Add a `data-doc` entry explaining channel folders, episode auto-numbering, and Drive sync behavior.
3. **First-run guide & hintbar (`VERIFIED`)**
   - **Location**: `studio-app/studio/static/shell.js:131-132, 403-408, 609`
   - **Status**: Per-video dismissible "What is next" hintbar (`vs-hint-off:<vid>`) and Help modal (`?` -> `#help-fr` "Show the first-run guide") are implemented.

### 2.8 Library & Settings Ergonomics
1. **Library `list_items()` $O(\text{items} \times \text{videos})$ disk scan (`VERIFIED`)**
   - **Location**: `studio-app/studio/library.py:147-175, 202-203`
   - **Issue**: `list_items()` calls `usage(root, it["sha256"][:8])` inside the per-item loop, and `usage()` walks every `channels/<ch>/<v>/media.json`, `sections.json`, and `project.json` on disk for every single library item.
   - **Fix**: Build a single `{sha8: [usage_rows]}` index per `list_items()` call (one pass over projects) instead of scanning all projects $N$ times.
2. **Library `undo_delete()` path safety (`REPORTED` in `P2-12.md`)**
   - `library.py:351-368` reportedly lacks `safe_join` when restoring deleted items.
3. **Library view density / thumbnail size (`VERIFIED` in `design/ia_v3/OPEN.md:13`, `static/library.js:89-98`)**
   - `OPEN.md:13` explicitly notes Library thumbnails are small and lack a list/grid toggle; keyboard navigation (`Up`/`Down`, `Enter`, `U`, `/`) and modal delete confirmation are already present in `library.js:89-98`.
4. **Backup silent omission of Drive-archived videos & premature deletion (`VERIFIED`)**
   - **Location**: `studio-app/studio/backup.py:45, 149-154`
   - **Issue**: `collect()` skips any video directory without a local `project.json` (`if not os.path.isfile(os.path.join(d, "project.json")): continue`), silently omitting Drive-archived videos without listing them in `warnings()`. Additionally, `_build()` deletes existing `voice-studio-backup-*.zip` files (lines 149–154) *before* writing and finalizing the new `.part` zip, risking data loss if the build fails or runs out of space.
   - **Fix**: Add archived/Drive-only videos to `warnings()` (or offer to restore before backup), and delete previous backup zips only *after* `os.replace(part, final_zip)` succeeds.
