# Report v3-14 Styles (branch v3-14-styles; head = `git log -1`; NOT merged, no PR)
Labels: VERIFIED = ran here (headless Chromium, fake engine, real ffmpeg); UNVERIFIED = needs real Colab/Drive.

## 1. Built (scope, all BUILT)
Global Styles page (`static/styles_page.js/.css`, `styles_lib.py`, `styles_api.py`, `style_trash.py`): tabs All/Subtitles/Looks/Cards/Diagrams with real counts; real previews per kind (cards.render, diagram.render_frame, libass for captions, palette strip for looks), lazy via IntersectionObserver, cached by content hash, name tile when a render fails; search/sort/"used" filter (local); keys Up/Down/Enter/F2/Delete/D and `/`; detail panel (used-in links open the video step, palette, hidden prompt block = R13 only here); row menu; rename (display name only, Undo toast); duplicate; delete (at once when unused, asks when used; synced record + local backup + Undo 30 days; Recently deleted + Restore; Drive file never removed; deleted style does not come back from Drive or old presets); broken files (Repair/Remove); import/export JSON with per-item collision dialog and hostile-input limits; Compare (all kinds, no hidden text); channel default (subtitles) / starting look (looks); Use in videos (search, "has own edits" confirm, per-video result, one-step Undo); New style per kind; empty states; offline (R11); Ctrl K actions; Inspector sections `style_subtitle/look/card/diagram` (schema aliases, history per style, Alt .); card/diagram editors in style-only mode ("Editing style: name", Update style, beat/video folder byte-identical); docs styles-page / styles-import / styles-deleted. Backup zip now includes `styles/` (it did not).

## 2. Tests
- `tests/test_styles_lib.py`: 174 checks (all four stores, tombstones on a fake Drive incl. fresh runtime, old-preset non-resurrection, disk-full, import hostile cases, apply/undo, compare, backup, inspector sections, vidguard exemption).
- `tests/playwright_styles.py`: 188/188 (one run after the last fix; earlier full runs failed only on my own test-order/hygiene bugs, all fixed). Sections list/find/detail/menu/edit/rename/delete/use/io/new/inspector/misc/compare/offline/rules/reduced; R1/R6/R9/R10/R12/R18 at 1100/1440/1920.
- Existing suites (one after another): see section 3.
- Mutation checks: see section 4.

## 3. Existing suites
MAIN-verified on the merged tree (2026-12-10): run_all 103/103 (one earlier run had 1 unnamed failure that did not reproduce, 2 reruns clean), playwright_styles 188, gif 155, shell4 79, card 102, diagram 96, home 179 (1 flake first run: 'side column reaches the bottom @1100' + screenshot timeout; clean rerun 179/179), inspector 163, scenes 141, storage 113, library_settings 171, shell3 ok, script_step 231. shell3 first FAILED: the R6 margin check measures a fixed selector list that did not include the Styles page (inf margins); MAIN added `#vs-layer .sys > *` to that list in tests/playwright_shell3.py (check not weakened), then shell3 passes.

## 4. Mutation checks
MAIN: storage.py pull_shared tombstone skip replaced by an empty set -> test_styles_lib FAIL 155 'fresh runtime: the deleted style does NOT come back' (caught). NOTE: `style_trash.blocked()` is dead code (never called; the real path is `deleted_shas` in storage.py); a mutation of it passes silently. Remove or use it (suggestion).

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
