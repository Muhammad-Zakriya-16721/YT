# Report v3-14 Styles (branch v3-14-styles; head = `git log -1`; NOT merged, no PR)
Labels: VERIFIED = ran here (headless Chromium, fake engine, real ffmpeg); UNVERIFIED = needs real Colab/Drive.

## 1. Built (scope, all BUILT)
Global Styles page (`static/styles_page.js/.css`, `styles_lib.py`, `styles_api.py`, `style_trash.py`): tabs All/Subtitles/Looks/Cards/Diagrams with real counts; real previews per kind (cards.render, diagram.render_frame, libass for captions, palette strip for looks), lazy via IntersectionObserver, cached by content hash, name tile when a render fails; search/sort/"used" filter (local); keys Up/Down/Enter/F2/Delete/D and `/`; detail panel (used-in links open the video step, palette, hidden prompt block = R13 only here); row menu; rename (display name only, Undo toast); duplicate; delete (at once when unused, asks when used; synced record + local backup + Undo 30 days; Recently deleted + Restore; Drive file never removed; deleted style does not come back from Drive or old presets); broken files (Repair/Remove); import/export JSON with per-item collision dialog and hostile-input limits; Compare (all kinds, no hidden text); channel default (subtitles) / starting look (looks); Use in videos (search, "has own edits" confirm, per-video result, one-step Undo); New style per kind; empty states; offline (R11); Ctrl K actions; Inspector sections `style_subtitle/look/card/diagram` (schema aliases, history per style, Alt .); card/diagram editors in style-only mode ("Editing style: name", Update style, beat/video folder byte-identical); docs styles-page / styles-import / styles-deleted. Backup zip now includes `styles/` (it did not).

## 2. Tests
- `tests/test_styles_lib.py`: 176 checks (all four stores, tombstones on a fake Drive incl. fresh runtime, old-preset non-resurrection, disk-full, import hostile cases, apply/undo, compare, backup, inspector sections, vidguard exemption).
- `tests/playwright_styles.py`: 188/188 (one run after the last fix; earlier full runs failed only on my own test-order/hygiene bugs, all fixed). Sections list/find/detail/menu/edit/rename/delete/use/io/new/inspector/misc/compare/offline/rules/reduced; R1/R6/R9/R10/R12/R18 at 1100/1440/1920.
- Existing suites (one after another): see section 3.
- Mutation checks: see section 4.

## 3. Existing suites
One after another, foreground/background, venv gradio 6.32, final tree: run_all 103/103; playwright_styles 188/188; inspector 163; home_features 40; home 179 (first run 1 console error, rerun clean: flake); library_settings 171 + settings2 35; storage 113; card 102; diagram 96; subtitles 142; look 153; voices 80; prompts 89; scenes 141; scenes2 91; gif 155 (first run: click timeouts, rerun 155/155: flake, UNVERIFIED cause); shell4 79; voice 208; shell3 298 (UPDATED: its R6 margin selector got `#vs-layer .sys`, same kind of edit as session 13's `.sb`; without it the Styles page was "not measured"); script_step 231. Known old failure test_fix_7_notebooks: passes here. Not re-run: script, media, qol, qol_import, ui_a, fix, picks_bugs, shell (not touched; run_all covers python).
Edits to other sessions' files (all small): shell_api (1 dispatch), vidguard (sty_ prefix), inspector.js/inspector_api (style_* sections), schematools (aliases), card/diagram page+api (style mode), storage.pull_shared, subtitle_styles.migrate, backup.py, shell.js (placeholder note removed), shell_ui/app.py (load page+css).

## 4. Mutation checks
Python (test_styles_lib 176 checks), each CAUGHT then restored: M1 pull_shared ignores deleted records; M2 old presets re-create a deleted style; M3 delete writes no record; M4 rename changes the id; M5 listing carries the document (hidden text); M6 lenient import; M7 stale tab refused for sty_ ops; M8 thumb cache key ignores content; M9 no channel default; M10 restore ignores a taken name; M11 inspector history shared; M12 compare leaks hidden text; M13 backup skips styles; M14 delete unlinks before record is verified; M15 record not read back (first SURVIVED, test added, now caught). Browser: B1 shared toast key (Undo of the wrong style), B2 import choice from moved list, B4 hidden text in a tooltip, B7 editor style mode writes a draft: all CAUGHT. Safety: "a video never loses its look" is asserted in unit tests (look.json byte-identical after delete, Drive/fresh-runtime resurrection, damaged look.json never overwritten) and in the browser (look.json byte for byte).

## 5. Decisions (MAIN-decided, USER-approved unless marked)
Thumbnails real previews (+lazy, name tile); rename = display name, Undo; share = Use in videos (+edits confirm, Undo); delete = tombstone/30 days/no Drive removal (+delete at once when unused); Edit = editors in style mode for cards/diagrams when a video is open, Inspector otherwise. Mine, overrulable: tombstone folder is `styles/_deleted/` (not `.deleted`: the sync queue ignores dot paths); looks (live on Drive) are moved into the record on Drive + local backup (Q2 in notes/questions/styles.md); export keeps a look's hidden preamble (Q3); backup zip includes styles (Q4); cap 200 per kind; items older than 30 days stop being listed (never removed).
Looks and the SyncQueue: VERIFIED `app.py` sets `shared = Drive` on Colab, looks are written there directly; no queue needed.

## 6. Facts re-checked against current main (brief section 3)
Placeholder tab: gone (page built). Looks dir / card styles through SyncQueue: still true. `pull_shared` never deleting: still true, now skips deleted bytes. Videos reference looks by id and subtitle styles by id (choice file); cards by `card.doc.style`; diagrams are copied (no reference).

## 7. NOT BUILT (reason)
Default for cards/diagrams (no consumer); delete for good (data); bulk actions, tags; style-only mode for Subtitles studio/Look page (MAIN: not now; spec in suggestions 11); undo for import. Full list: notes/suggestions/styles.md.

## 8. Real-Colab check list (UNVERIFIED)
1. Styles copied to Drive and a deleted style stays deleted after a restart on a fresh runtime (records in `styles/_deleted/`). 2. Preview render speed for 50 styles (cards/diagrams Pillow, captions one ffmpeg run each). 3. Export download and file chooser inside the Colab iframe. 4. Looks delete on the real Drive mount (record written and read back before the file moves). 5. libass caption previews match Render on the Colab ffmpeg.

## 9. Anti-slop / checklist
R8 12 items: no gradients (hatched warn only, existing idiom), no blur, no emoji, left aligned, kit type, press scale only, every motion has a job (reduced-motion tested), skeleton pulse not spinner, status = glyph + word, no native popups. Checklist A: edits are global style files (atomic, queued via shared queue, honest Saved chip, two-tab + double-click tested); A2 real kill-test UNVERIFIED; B exports tested; C not touched; D keys/(i)/reduced motion/rules tested.

## 10. Screenshots
`studio-app/design_shots/v3-14/` (list, menu, edit mode, deleted, import, empty, offline, compare, inspector, use result at 1100/1440/1920).

## 11. MAIN verification addendum (2026-12-10)
MAIN re-ran everything independently on origin/main + the branch at 9723a15 (then merged the builder's final commits): run_all 103/103 (one unnamed single failure on the first run did not reproduce), playwright_styles 188, gif 155, shell4 79, card 102, diagram 96, home 179 (one flake first run, clean rerun), inspector 163, scenes 141, storage 113, library_settings 171, shell3 ok, script_step 231. Mutation: skipping the tombstone check in storage.py (pull_shared) is caught by test_styles_lib ("fresh runtime: the deleted style does NOT come back"). `style_trash.blocked()` is unused (dead code); logged in notes/suggestions/styles.md.
