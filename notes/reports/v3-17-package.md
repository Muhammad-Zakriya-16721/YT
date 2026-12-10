# v3-17 Package: report (minimal scope, MAIN addendum 2026-12-10)
Branch `v3-17-package` (off origin/main b29a2ad). Not merged. Head sha: see `git log -1` on the branch.

## BUILT
- `package_api.py` + `package_ui.py` + `static/package_page.js/.css`: the Package page (Step 8 of 8): title (n / 100), description (n / 5,000 with credits, preview of what YouTube gets), chapters (editable `0:00 Title` lines, problems listed), tags, credits grouped by source + licence (missing licence marked, blocks Done), five reminders, Files list, Copy title / description / chapters / all, Download zip, Fill from script (no AI), "Use a chat AI" (copy instructions, paste answer), Mark done / Undo, Alt+Right = Mark done.
- Gate/unlock: `steps.py` Package is countable (NEVER_DONE now empty; done = 5 ticks + Mark done + saved title + final video; no credit without licence). Unlocks like any step: after the earlier built steps (Render is NOT_BUILT so it never blocks; once session 16 builds Render, Package follows Render's rule). Package never locks an already rendered video. Footer, step row (n/5), Home counts/finished, status line, hints and the counter tip follow. `home.js` "finished" now needs Package done.
- Per video files: `package_state.json` (ticks, signature, done) + `sections.json` `package`. Ticks and Done reset when AI media / credits change (note on the page).
- Zip: title, description (with chapters and credits), chapters, tags, rights_sheet.json, subtitles.srt, video (a draft is named `video_DRAFT.mp4`); latest only; streamed; disk-full gives a readable error and no `.part`.
- Edits to shared files (minimal): `steps.py`, `shell.js` (2 dispatch lines, TAB_OF, STEP_INFO, capTip), `home.js` (1 condition), `frame.css` (one media rule: step row at <=1500 px), `vidguard.py` (2 read ops), `app.py` (mount + CSS).

## MAIN-decided (section 5, option (a) each; overrulable)
Chat-AI paste for text (plus local Fill from script); Done needs a final, a draft allows a DRAFT-labelled zip; ticks reset when covered things change; reminder wording = the mockup's, NOT confirmed by the user and NOT checked against YouTube today (parked in notes/questions/package.md).

## Tests
- NEW `tests/test_package_api.py`: 26 checks, all pass. NEW `tests/playwright_package.py`: 24 checks, 24/24 on the second run; the first run of the final code had one timing flake (fixed by waiting for the stored ticks); no page errors.
- `run_all.py`: 100 of 105 passed before test updates; the 5 failures were caused by Package becoming countable (test_home_api, test_home_consistency, test_schemas, test_steps, test_storage_finished): all updated and pass when run singly. Full `run_all.py` NOT re-run after the updates.
- Browser: home 178/179 then the one stale expectation (Pantheon strip, now `done`) was fixed and NOT re-run; home_features 40/40; inspector 163/163; review 167/167; shell3 295/298 (R6 margin check did not know the Package page: selector added; rerun result: see below).
- Not run: script_step, library_settings*, storage, qol*, scenes*, look, voice, card, etc. (not touched by this change; a Package-countable change could affect any test that asserts "finished" or "n of 8" counts).
- No mutation checks, no 1100/1920 screenshots (minimal scope). Screenshots: one 1440 per state from playwright_package.py (`--` OUTDIR argument).

## NOT BUILT
See `notes/suggestions/package.md` (title options, Rewrite, thumbnail, Package advanced, structured credit fields, card-image credits, Shorts, published status, Markdown export...).

## Colab check list (UNVERIFIED, the user's)
1. Download zip of a real final through the share tunnel (size, name, opens). 2. Drive copy of `package_state.json` / sections. 3. Copy buttons inside the Colab iframe (clipboard permission). 4. Pasting a chat AI's JSON into Apply answer.
