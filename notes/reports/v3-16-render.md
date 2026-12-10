# Report v3-16 Render (branch v3-16-render; head = `git log -1`; NOT merged, no PR). MINIMAL scope (MAIN addendum 2026-12-10).
Labels: VERIFIED = ran here (headless Chromium, fake voice engine, REAL ffmpeg); UNVERIFIED = needs real Colab.

## BUILT
- Render step page (`static/render_page.js/.css`, `render_ui.py`, `render_api.py`): Draft / Final cards, format 16:9 / 9:16, "Before you render" blockers (primary disabled with the reason), progress card (server fraction, elapsed, ETA only once measured on this render), Cancel with confirm (Esc), failure card with the real error + Retry, result panel (player, version, length, size, time, Download), tab title shows %, leave-page warning while rendering, one primary per state.
- FOUND AND FIXED: nothing built the scene plan in the v3 flow (only the old Gradio Visuals tab called `compile_visuals`), so `check_ready` said "no scene plan yet" and no render could start. `render_api.start` now compiles the visual plan first (draft allows gaps, final does not); the page lists what the compile would refuse.
- UNLOCK: `steps.NOT_BUILT` is empty; RENDER_OFF removed; Render done = a rendered file exists; a rendered file keeps Render AND Package unlocked even when an earlier step is open (never locked out). Package unlocks with the first draft. Footer Next / Continue / Home / counter follow `steps.py` (counter note fixed for "nothing not built").
- Shared-file edits (minimal): `steps.py` (set, texts, the unlock line), `shell.js` (layer + wire hooks for the new page, one STEP_INFO string, capTip), `shell_api.py` (`elapsed`), `session.py` (`t0` in render_state), `app.py` (3 lines).
- MAIN-decided (section 5, option a each; overrulable): draft stays 480p (no 540p timing test, card text says 480p); loudness default untouched (-14, no research round); no hard lock after Final; Selected-beats range, fade switch: NOT BUILT (see suggestions).

## Tests
run_all: 104/104 test files after fixing test_review and test_storage_counts (they failed first: Package now waits for a render); both re-run OK, run_all itself not re-run after those two edits. playwright_shell3 298/298. playwright_home 178/179 on the run before the last edit (the counter-note check, since updated); NOT re-run after that edit. playwright_render 32/32 (x3).
New: `tests/playwright_render.py` 32 checks (gate, page, blocker, failure + Retry, cancel confirm/Esc/Stop, real ffmpeg draft end to end, result player, unlock + footer Next, format, reload, never-locked-out); ran twice + after layout change: 32/32 each. Known intermittent console line "Connection errored out" (Gradio, seen in earlier reports) appeared once in one run, not reproducible on the next two.
Mutation checks: NOT RUN (minimal scope).

## Existing tests UPDATED (why)
test_steps, test_home_api, test_home_consistency, test_looks, test_review, test_storage_counts (Render is built; rendered file makes Render done and Package open), playwright_home and playwright_shell3 (same, Render tab text, counter note).

## NOT BUILT
In `notes/suggestions/render.md` (one line each).

## Colab check list (USER, UNVERIFIED)
1. Full draft and final on a real 3-5 minute video: time per beat, does the % and "about m:ss left" match reality. 2. Cancel and Retry on Colab. 3. Play the result and Download the final through the share tunnel (video Range requests). 4. Loudness of the output measured (-14 target). 5. Drive copy of a large final. 6. NVENC not used (software x264 only). 7. Colab install pin `fastapi<0.140` kept (untouched).

## NOT run
Other browser suites (inspector, home_features, review, voice, scenes, subtitles, etc.) were not run (minimal scope); playwright_review and playwright_inspector may assert Render/Package states and should be run by MAIN after merge.
