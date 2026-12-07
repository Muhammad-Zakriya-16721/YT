# BUILD_V3_14_STYLES (Styles): build session of the IA v3.1 plan. Self-contained brief. Branch `v3-14-styles` off CURRENT `origin/main`. Depends on sessions 7, 10, 11, 13 (all must be MERGED: every tab needs its kind's data and editor). Small (BUILD_PLAN: S) but it is the only place that renames/duplicates/deletes shared styles, so data safety matters more than size.

> DRAFT (2026-12-07, written by a project thread, not by MAIN). Facts were checked at `main` 754aa4d and `origin/v3-10-card` 8c9cbcb. MAIN re-checks every VERIFIED line at spawn time (main moves). Sections 4.1-4.5 and 5.1 are new versus briefs 09-11: they are the input for the build session's first AskUserQuestion round, not decisions.

## 0. HARD RULE 0b (USER, 2026-12-03) - verbatim
Never guess, assume, infer a preference, or silently pick when something is unclear, missing or contradictory (in docs, specs, code, user intent, tool behaviour). Verify from files/tests/sources, or ASK the user with AskUserQuestion (max 4 per call, recommendation first) and wait. Never stall silently either: if blocked, ask right away. Label every claim VERIFIED / UNVERIFIED. Sub-sessions ask via AskUserQuestion if they have it, else via `notes/questions/<page>.md` + stop; the folders `notes/questions/` and `notes/suggestions/` are explicitly allowed for you to create.

## 0b. Question routing: ask the USER with AskUserQuestion when you have it (the user may be away for hours: keep working on other parts while waiting; never guess); otherwise MAIN answers your questions; unanswered design choices MAIN decides ("MAIN-decided", logged, overrulable). Never decide irreversible/destructive/cost/licence choices: park them in `notes/questions/styles.md`. Run test suites ONE AFTER ANOTHER (parallel browser runs give false failures).
## 0c. Research rule: today is December 2026. For anything about browsers/Clipboard API/File API/Gradio/Colab/ffmpeg/libass/YouTube behaviour, check online (docs, release notes, help pages) instead of relying on training data; save findings with links to `notes/research/styles_2026.md`. Label UNVERIFIED what only real Colab can prove.
## 0d. TOKEN BUDGET (USER, 2026-12-06: weekly limit is tight)
- Stop at ~300k tokens of context. If you near it, commit, push, write progress + what remains in your report file, message MAIN, and stop (MAIN continues in a fresh session).
- No polling loops. Run each browser suite ONCE, as one foreground call with a long timeout (<=590 s; split longer suites). Never re-run the whole suite after a fix: re-run only the failed check, and the full suite once at the very end.
- Do not re-read big files you already read; grep for the lines you need. No extra polish rounds beyond the scope list and verifier items.

## 1. Questions and suggestions (mechanism)
- FIRST message: state whether `AskUserQuestion` is in your tool list. Then ask section 5.1 (max 4 per call, recommendation first, self-explanatory) BEFORE building the parts they block; build unblocked parts meanwhile. If unavailable: `notes/questions/styles.md` (question, 2-4 options, recommendation, what it blocks), push, message parent (MAIN) with `send_message`, continue other work.
- ALL improvement/QoL/automation ideas go (what, why, cost, risk, where) to `notes/suggestions/styles.md`. Small safe improvements to what you build are WELCOME and should be built (quality bar below); anything big or uncertain is written down. Never silently pick between options. Section 4.2 lists candidates: mark each BUILT / NOT BUILT (why) in the suggestions file.
- Do not edit `research/`. In `notes/` only create/append your own files: `notes/questions/styles.md`, `notes/suggestions/styles.md`, `notes/reports/v3-14-styles.md`, `notes/research/styles_2026.md`.
- Shared files (`shell.js`, `frame.css`, `steps.py`, `vs/ui.js`, `vs/ui.css`, `inspector.*`, `home.js`): minimum edits only; keep your page in its own files.

## 2. Read first, in order
`CLAUDE.md`; `notes/ORCHESTRATION_V3.md` (end: MAIN-decided items, user answers, "search stays on hold", OSS standing rule); `design/ia_v3/RULES.md` (R1-R20); `notes/FEATURE_CHECKLIST_V3.md` (MANDATORY: run sections A, B, C, D for this page, report each row VERIFIED/UNVERIFIED/NOT BUILT/BROKEN with evidence); `design/ia_v3/BUILD_PLAN.md`; `spec/00_shell.md`, `spec/section_inspector.md`; reports of the sessions named in 4.4 in `notes/reports/` (page patterns, `Studio.save`, drawers, kill-test, mutation checks you must follow); `notes/research/`. `spec/styles.md` (contract, acceptance 1), mockup `design/ia_v3/png/V3_13b_styles.png`, `spec/look.md`, `spec/subtitles.md`, `spec/card_editor.md`, `spec/diagram_editor.md` (only their "save as style/design" parts), `notes/suggestions/look.md` 9-10, `notes/suggestions/card.md` 4, `notes/suggestions/library_settings.md` 20, reports of sessions 7, 10, 11, 13, 18 (Library list patterns), 19 (soft delete).

## 3. Facts (checked 2026-12-07 at main 754aa4d; UNVERIFIED until you re-check what you rely on)
- VERIFIED the Styles global tab is a placeholder: `shell.js` line 104 lists `['styles', 'Styles', 'palette']`, line 105 `PAGE_NOTE.styles = 'Caption, card and look styles will be managed here.'`. No styles page file exists in `studio/static/`.
- VERIFIED where each kind lives TODAY: looks `<shared>/styles/looks/<id>.json` (`looks.py` `looks_dir`, line 232; written straight into the shared folder, not through the SyncQueue: same gap class as voices, ORCHESTRATION_V3 2026-12-07 session 6 note); subtitle styles = presets `<root>/presets/subtitle_style/*.json` (`store.py` 433-446) unless session 13 moves them; card styles `styles/cards/<id>.json` through `SyncHub.shared_queue()` (branch v3-10-card); diagram designs `styles/diagrams/` (session 11, not built yet).
- VERIFIED on branch v3-10-card: `SyncHub.pull_shared(sub)` copies every style file that is on Drive but not local at startup and NEVER deletes. Consequence: a local-only delete of a shared style comes BACK after the next restart from Drive. Any delete here needs a tombstone or a Drive-side operation (Q2). `card_styles.py` docstring: "Deleting is not built (the sync queue only copies; the Styles page owns management)."
- VERIFIED `notes/suggestions/look.md` 10: "Styles page (session 14) owns rename / duplicate / delete of saved looks; this page has only Delete (with the used-in count)... Hidden preambles in the Styles detail (R13) are session 14's." RULES R13: hidden preambles readable only in Inspector Advanced and the Styles detail panel.
- VERIFIED session 19 soft delete for videos: `storage.py` line 682 section "soft delete (30 days, undo) - Drive DATA is never deleted" (pattern to mirror).
- UNVERIFIED (check after 10/11/13 merge): whether videos reference styles by id or by name (looks: by id per `project.look`, session 7 report; cards/diagrams/subtitles: read their code).

## 4. Scope
### 4.1 What the spec and mockup require (the contract)
- Global page Styles (row 1 tab). Header "Global - Styles", primary "New style" (menu per kind).
- Tabs All / Subtitles / Looks / Cards / Diagrams with real counts.
- Rows: REAL preview thumbnail per kind (spec: "No identical Aa cards"; the mockup's text tiles "Aa/LO/DI/CA" contradict it: Q1), name, kind, used-in count, Edit, row menu.
- Detail panel: preview, Used in, Palette (looks), "Prompt block: visible to you here only" (R13), Edit, Duplicate, Open in inspector (form, JSON, docs, AI).
- Empty kind explains and offers New. Keys Up/Down, Enter edit, `/` search.
- QoL in spec: duplicate, rename, share between videos (Q5), export/import as JSON.
- Inspector section per kind (id `styles`).
- Acceptance 1: Edit opens the matching editor (Subtitles live studio, card editor, diagram editor; Look step/editor for looks).
### 4.2 Beyond the spec: improvements, QoL, automations, combos (candidates; build the small safe ones, log the rest)
Format: what (why) | cost S/M/L | risk | source. Cost/risk are this draft's estimates, UNVERIFIED.
1. Delete with used-in count and Undo (30-day recently deleted, like session 19) | M | HIGH (data loss; Drive resurrect bug above) | card suggestion 4
2. Set as channel default per kind | S-M | low | new
3. Search, sort (most used / name / recent), filter "unused" | S | low | Library page patterns
4. Used-in drill-down: list of videos, click opens that video's step | S | low | new
5. Export all styles as one JSON (or zip) and import with a per-item collision dialog (Update / Save as new / Skip) | M | medium | spec QoL
6. Broken files shown as error rows with Repair (open JSON) / Remove | S | low | `card_styles.list_styles` returns them
7. Thumbnails rendered by each kind's own renderer (cards.render, diagram.render_frame, style_preview, look SVG) and cached by content hash | M | low | spec rows
8. Compare two subtitle styles (reuse session 13 compare) | M | low | new
9. Ctrl K palette actions "Edit style <name>" / "New card style" | S | low | shell palette
### 4.3 Edge cases and hostile inputs (each needs a test or a written reason why not)
- 0 styles of a kind; 200+ (card `MAX_STYLES = 200`); a broken JSON file; a file of the wrong kind in a folder; same name across kinds; rename to an existing name; unicode/very long/path-like names (`../x`).
- Rename or delete while the matching editor is open in another tab; delete a style used by videos; delete then restart with Drive mounted (must NOT come back if the user chose delete).
- Import: wrong kind, unknown keys, 5 MB file, a look whose hidden preamble contains instructions-like text (it is data: shown only here), duplicate ids.
- R13: hidden preamble text must not appear in the DOM anywhere except the detail panel and the Inspector Advanced view (test).
- Offline: list from cache honest (R11), edits disabled with reason.
### 4.4 Reuse from earlier sessions (do not rebuild)
- Session 18 Library page: list/search/sort/thumbnail patterns (`static/library.js`), session 19 soft delete + manifest, session 2 Inspector per kind, session 7 `looks.py` (list, used-in, delete-with-count) and the hidden-preamble widget (BUILD_PLAN: "Look swatch/palette list and hidden-preamble editor widgets: 7 (reused by 9 and 14)").
- Sessions 10/11/13 style stores and editors (open them with the style id; never write their files directly from this page: call their store functions).

## 5. USER DECISIONS that bind
- THUMBNAILS. (a) RECOMMENDED: real previews per kind (spec rule "no identical Aa cards"); (b) the mockup's letter tiles. Blocks: rows.
- DELETE of shared styles (irreversible on Drive = user decision). (a) RECOMMENDED: soft delete with a tombstone file synced to Drive, 30-day Recently deleted, Drive data kept (mirrors storage Q1 A) and `pull_shared` skips tombstoned names; (b) local delete only (comes back from Drive: not acceptable without (a)); (c) not built now. Blocks: Delete.
- RENAME. (a) RECOMMENDED: rename = display name only, references by id (same as the voices rename decision); (b) rename file + update every reference. Blocks: Rename.
- "Share between videos" (spec QoL): styles are already global. (a) RECOMMENDED: means "save this video's edited style to the library" (already in the editors) + "apply to other videos" picker here; (b) drop it. Blocks: one menu item.
- MAIN merges after verification; you do not merge. Wikimedia contact email never asked/read/printed/committed; the user's own email never in commits or outside services. Hidden AI preambles readable only in Inspector Advanced and Styles detail (R13). No time estimates anywhere unless measured. Real-Colab test is the USER'S: leave a short "what to check on Colab" list in the report: Drive copy of renamed/deleted styles after a restart, thumbnail render speed for 50 styles.
- Quality bar (USER): every little thing polished: smooth purposeful animation (transform/opacity, reduced-motion respected via the kit tokens), hover/click/focus feedback, (i) buttons with docs pages, honest empty/error/offline/loading states, nothing clipped at 1100/1440/1920 (R6), no AI slop (R8), improvements and QoL welcome. Fix every defect you find yourself; nothing left behind except what another session owns (name it). If you cannot finish: stop at the token budget, push, and write exactly what remains in the report.
### 5.1 Open questions the build session must ask the user (AskUserQuestion; recommendation first)

## 6. Gates
LESSONS from sessions 8.1/8.2/9/10: no fixed `time.sleep` for state that settles asynchronously (wait on a state predicate; a redraw after a click eats keys); wait helpers must swallow evaluate errors while the page navigates; page keys must ignore a hidden palette list (look/voice key-guard bug, fixed in 8.2); run every new browser suite 3x and it must pass 3x before you report; keep scope finishable: if the token budget (0d) ends first, push and list exactly what remains. In this environment Playwright needs `chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])`. Playwright (Chromium) R1-R12, R14, R16, R18, R20 at 1100/1440/1920; every new test must fail without its fix (mutation-check, list mutations). `python3 tests/run_all.py` in `studio-app/` green (known old failure on main: `test_fix_7_notebooks`; say if still so); all existing browser suites (shell3, inspector, home, home_features, library_settings*, storage, script_step, qol, qol_import, script, media, ui_a, fix, picks_bugs, shell, `playwright_voice`, `playwright_voices`, `playwright_look`, `playwright_scenes`, `playwright_scenes2`, `playwright_prompts`, `playwright_card` (once session 10 is merged)) stay green or are UPDATED (say which and why). Run suites ONE AFTER ANOTHER with the venv python (gradio 6.32; `/tmp/gv` if present; else `pip install gradio==6.32.0 "fastapi<0.140"`); `shell3` and `script_step` each need ~8-10 min alone: foreground chunks. Hostile cases: section 4.3 plus empty, huge files, double click, offline, two tabs, reload mid-job, disk full, deleted look. Screenshots of every state at 1100/1440/1920 into `studio-app/design_shots/{branch.split('-')[0]}-{nn}/`; LOOK at every one and compare with the mockup, never dismiss a visible defect. Do NOT rebuild the notebook/zip.

## 7. Report (<= 12 lines + checklist table, also `notes/reports/v3-14-styles.md`)
Branch + head sha; built; tests (counts); screenshots dir; anti-slop table; checklist A-D table; 4.2 table (BUILT / NOT BUILT); UNTESTED on real Colab + the Colab check list; questions asked/answered (USER-approved vs MAIN-decided); suggestions pointer; what remains (if any). Push; do NOT merge; `send_message` to parent (MAIN) with sha and numbers.

