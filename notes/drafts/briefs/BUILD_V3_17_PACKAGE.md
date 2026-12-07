# BUILD_V3_17_PACKAGE (Package step): build session of the IA v3.1 plan. Self-contained brief. Branch `v3-17-package` off CURRENT `origin/main`. Depends on session 16 (MERGED); uses the card editor (10) for the thumbnail. Last step of the 8: makes "Package" countable as done for the first time.

> DRAFT (2026-12-07, written by a project thread, not by MAIN). Facts were checked at `main` 754aa4d and `origin/v3-10-card` 8c9cbcb. MAIN re-checks every VERIFIED line at spawn time (main moves). Sections 4.1-4.5 and 5.1 are new versus briefs 09-11: they are the input for the build session's first AskUserQuestion round, not decisions.

## 0. HARD RULE 0b (USER, 2026-12-03) - verbatim
Never guess, assume, infer a preference, or silently pick when something is unclear, missing or contradictory (in docs, specs, code, user intent, tool behaviour). Verify from files/tests/sources, or ASK the user with AskUserQuestion (max 4 per call, recommendation first) and wait. Never stall silently either: if blocked, ask right away. Label every claim VERIFIED / UNVERIFIED. Sub-sessions ask via AskUserQuestion if they have it, else via `notes/questions/<page>.md` + stop; the folders `notes/questions/` and `notes/suggestions/` are explicitly allowed for you to create.

## 0b. Question routing: ask the USER with AskUserQuestion when you have it (the user may be away for hours: keep working on other parts while waiting; never guess); otherwise MAIN answers your questions; unanswered design choices MAIN decides ("MAIN-decided", logged, overrulable). Never decide irreversible/destructive/cost/licence choices: park them in `notes/questions/package.md`. Run test suites ONE AFTER ANOTHER (parallel browser runs give false failures).
## 0c. Research rule: today is December 2026. For anything about browsers/Clipboard API/File API/Gradio/Colab/ffmpeg/libass/YouTube behaviour, check online (docs, release notes, help pages) instead of relying on training data; save findings with links to `notes/research/package_2026.md`. Label UNVERIFIED what only real Colab can prove.
## 0d. TOKEN BUDGET (USER, 2026-12-06: weekly limit is tight)
- Stop at ~300k tokens of context. If you near it, commit, push, write progress + what remains in your report file, message MAIN, and stop (MAIN continues in a fresh session).
- No polling loops. Run each browser suite ONCE, as one foreground call with a long timeout (<=590 s; split longer suites). Never re-run the whole suite after a fix: re-run only the failed check, and the full suite once at the very end.
- Do not re-read big files you already read; grep for the lines you need. No extra polish rounds beyond the scope list and verifier items.

## 1. Questions and suggestions (mechanism)
- FIRST message: state whether `AskUserQuestion` is in your tool list. Then ask section 5.1 (max 4 per call, recommendation first, self-explanatory) BEFORE building the parts they block; build unblocked parts meanwhile. If unavailable: `notes/questions/package.md` (question, 2-4 options, recommendation, what it blocks), push, message parent (MAIN) with `send_message`, continue other work.
- ALL improvement/QoL/automation ideas go (what, why, cost, risk, where) to `notes/suggestions/package.md`. Small safe improvements to what you build are WELCOME and should be built (quality bar below); anything big or uncertain is written down. Never silently pick between options. Section 4.2 lists candidates: mark each BUILT / NOT BUILT (why) in the suggestions file.
- Do not edit `research/`. In `notes/` only create/append your own files: `notes/questions/package.md`, `notes/suggestions/package.md`, `notes/reports/v3-17-package.md`, `notes/research/package_2026.md`.
- Shared files (`shell.js`, `frame.css`, `steps.py`, `vs/ui.js`, `vs/ui.css`, `inspector.*`, `home.js`): minimum edits only; keep your page in its own files.

## 2. Read first, in order
`CLAUDE.md`; `notes/ORCHESTRATION_V3.md` (end: MAIN-decided items, user answers, "search stays on hold", OSS standing rule); `design/ia_v3/RULES.md` (R1-R20); `notes/FEATURE_CHECKLIST_V3.md` (MANDATORY: run sections A, B, C, D for this page, report each row VERIFIED/UNVERIFIED/NOT BUILT/BROKEN with evidence); `design/ia_v3/BUILD_PLAN.md`; `spec/00_shell.md`, `spec/section_inspector.md`; reports of the sessions named in 4.4 in `notes/reports/` (page patterns, `Studio.save`, drawers, kill-test, mutation checks you must follow); `notes/research/`. `spec/package.md` (contract incl. acceptance 1-2), mockup `design/ia_v3/png/V3_14_package.png`; `research/youtube_policy_ai_media.md` (disclosure rules, OPENED sources), `research/youtube_policy_niche.md`, `research/verify_licences_v2.md` (read-only); code `studio/package.py`, `spec.Package`/`Chapter`, `Session.package_text/credit_entries/uses_ai_media/_spans`, `studio/storage_api.py` `export_zip`, `studio/library.py` (credit fields); `notes/suggestions/library_settings.md` 3 and 21, `notes/suggestions/scenes.md` 13, `notes/suggestions/prompts.md` 10, `notes/suggestions/card.md` 8-9, `notes/suggestions/home.md` 3, `notes/suggestions/shell.md` 12; reports of sessions 10, 16, 19.

## 3. Facts (checked 2026-12-07 at main 754aa4d; UNVERIFIED until you re-check what you rely on)
- VERIFIED `studio/package.py`: `chapter_problems(chapters, duration)`, `chapters_text`, `credits_text(entries)`, `assemble(pkg, entries, sources, duration, ai_note)`, `rights_sheet_json`.
- VERIFIED `spec.Package`: title 1-100 chars single line, description <= 5000 ("the credits block is added automatically"), tags, chapters [{at_s, title <= 100}] with the rule text "First chapter must be at 0 s; YouTube needs at least 3, each 10 s or longer". No `schemas/package.json` exists (schemas/ has app_prefs, beat, library, look, render, script, subtitle_style, voice).
- VERIFIED `Session.credit_entries` (session.py ~948): credits from the scene plan assets + Library media used in beats; `package_text` adds problems for missing sources / no image credits; `uses_ai_media` sets the AI note.
- VERIFIED credit gap (suggestions/library_settings.md 3, scenes.md 13): Library credit reaches Package as free text `licence_note`; structured author/title/url fields are a suggestion, not built. Card image layers need their credits too (`cards.media_ids(doc)`, card suggestion 9, branch v3-10-card).
- VERIFIED `storage_api.export_zip(S, root, vid, include)` (line 260) already builds a per-video zip into the export dir and keeps the latest only: reuse for "Download zip".
- VERIFIED `steps.NEVER_DONE = {"package"}` (steps.py line 16, comment "session 17 gives Package its 5-item checklist"); the old Gradio Package tab is `app.py` lines 135-140 (JSON + Build text + AI instructions).
- VERIFIED `research/youtube_policy_ai_media.md` section 1 (OPENED support.google.com/youtube/answer/14328491): disclosure needed for realistic altered/synthetic content; exempt for non-realistic and AI-assisted scripts/titles/thumbnails. Re-check online (0c): policy pages change.
- UNVERIFIED (research online, cite): current YouTube title/description limits, chapter rules, thumbnail size/format limits, the name and place of the altered-content setting in YouTube Studio.

## 4. Scope
### 4.1 What the spec and mockup require (the contract)
- Package step page (own files) replacing the old Gradio tab: "Step 8 of 8", intro line "Text is suggested from the script; every field is yours to edit".
- Title field with "5 options", counter "41 / 100" + hint "keeps the main phrase in the first 60".
- Description with Rewrite; chapters built from paragraphs ("12 chapters, first at 00:00"); credits appended from assets.
- Thumbnail: pick a frame or edit in the card editor (session 10).
- Credits and licences grouped by source with licence ("Wikimedia Commons - 6 files - CC0 / PD"); missing licence marks the row and blocks Done.
- AI-use checklist 5 items, confirmed by the user, app only reminds (mockup: realistic AI images labelled on screen; voice is a cloned voice I may use; imagined or disputed scenes are marked; altered-content setting chosen on upload; description credits every licence).
- Files: video (draft until a final exists), subtitles .srt, package .zip; Download zip (primary), Copy text; Package advanced = Inspector section `package` (title rules, description template, chapter style, credit format).
- Keys Ctrl C on text blocks, Alt Right mark done. COMBO "Fill everything from script"; copy each field with check feedback; output = a single zip plus a text file.
- steps.py: remove `package` from NEVER_DONE; done = checklist 5/5 and Mark done pressed (say exactly).
- Acceptance: (1) chapters first at 00:00 and >= 10 s apart; (2) Done disabled until 5/5.
### 4.2 Beyond the spec: improvements, QoL, automations, combos (candidates; build the small safe ones, log the rest)
Format: what (why) | cost S/M/L | risk | source. Cost/risk are this draft's estimates, UNVERIFIED.
1. Chapter builder merges paragraphs shorter than 10 s and warns when fewer than 3 chapters are possible (offer "no chapters") | S | low | package.chapter_problems
2. Structured credit fields on media entries (author, title, url, licence) so credits are formatted, not parsed from text | S-M | medium (touches the media registry shared with Scenes) | suggestions library_settings 3, scenes 13
3. Card image-layer credits via `cards.media_ids` | S | low | card suggestion 9
4. Thumbnail via `card_api.op_png` at the YouTube size, with a small-size legibility preview | S | low | card suggestion 8
5. Zip manifest: video, srt, vtt, description.txt, titles.txt, thumbnail.png, rights_sheet.json, prompts.md | S | low | prompts suggestion 10, spec QoL
6. Shorts package when a 9:16 render exists (no chapters, Shorts-appropriate title) | S-M | low | shorts research
7. "Published" status + video URL saved on the project, shown on Home | S-M | low | home suggestion 3
8. Description preview of what shows above "more" (first lines) and a length meter including the credits block | S | low | new
9. Credit lint: CC BY needs author + title + link (library rule) and CC BY-SA never | S | low | library.py
10. Pinned-comment draft with sources | S | low | new
11. Export the package as Markdown for the skills/ pipeline docs (user goal) | S | low | CLAUDE.md goal
### 4.3 Edge cases and hostile inputs (each needs a test or a written reason why not)
- Only a draft exists (zip says so, or Done blocked: Q2); a 9:16-only video; a video under 30 s (3 chapters impossible); two paragraphs starting within 10 s; duplicate chapter times.
- Title/description with newlines, control characters, emoji, 5000+ chars after credits are appended (`assemble` problems), HTML-like text (`<` `>`: YouTube rejects angle brackets in descriptions? UNVERIFIED, research).
- Credits: unknown licence (blocks), CC BY-SA (never), Library item with free-text credit only, card with image layers, the same file used in 5 beats (listed once), 0 credits.
- Checklist ticked, then media or labels change (Q3); two tabs; offline (Copy text should still work client-side; Download disabled with reason).
- Zip of a 2 GB final (stream, never in memory), disk full, file names with unicode/slashes, an old zip in the export dir (latest-only rule).
### 4.4 Reuse from earlier sessions (do not rebuild)
- `package.py`, `Session.package_text/credit_entries`, `spec.Package` validation messages; session 16 outputs + render_meta (out-of-date chip); session 19 `export_zip` + Files panel; session 10 card editor + `op_png` for the thumbnail; session 2 Inspector for section `package`; Prompt builder export (9) for prompts.md.

## 5. USER DECISIONS that bind
- TITLE OPTIONS / REWRITE engine (no AI API exists). (a) RECOMMENDED: copy instructions + paste answer with a chat AI (same as Look), strict JSON for 5 titles + description + chapters; (b) local templates from the script (first sentence, headings); (c) both, templates as a fallback. Blocks: "5 options", Rewrite, COMBO.
- DRAFT vs FINAL in the package. (a) RECOMMENDED: Done needs a final; with only a draft the zip is allowed but labelled DRAFT; (b) draft is enough. Blocks: Files + Done.
- CHECKLIST RESET. (a) RECOMMENDED: ticks reset when anything they cover changes (AI media, labels, voice, credits) with a note why; (b) ticks stay. Blocks: checklist storage.
- CHECKLIST WORDING: the 5 items are policy reminders; confirm the exact wording with the user after the online check of YouTube's current help pages (legal-adjacent = user decision).
- MAIN merges after verification; you do not merge. Wikimedia contact email never asked/read/printed/committed; the user's own email never in commits or outside services. Hidden AI preambles readable only in Inspector Advanced and Styles detail (R13). No time estimates anywhere unless measured. Real-Colab test is the USER'S: leave a short "what to check on Colab" list in the report: zip download of a real final through the share tunnel, Drive copy of package files, clipboard Copy text in the Colab iframe, thumbnail PNG size.
- Quality bar (USER): every little thing polished: smooth purposeful animation (transform/opacity, reduced-motion respected via the kit tokens), hover/click/focus feedback, (i) buttons with docs pages, honest empty/error/offline/loading states, nothing clipped at 1100/1440/1920 (R6), no AI slop (R8), improvements and QoL welcome. Fix every defect you find yourself; nothing left behind except what another session owns (name it). If you cannot finish: stop at the token budget, push, and write exactly what remains in the report.
### 5.1 Open questions the build session must ask the user (AskUserQuestion; recommendation first)

## 6. Gates
LESSONS from sessions 8.1/8.2/9/10: no fixed `time.sleep` for state that settles asynchronously (wait on a state predicate; a redraw after a click eats keys); wait helpers must swallow evaluate errors while the page navigates; page keys must ignore a hidden palette list (look/voice key-guard bug, fixed in 8.2); run every new browser suite 3x and it must pass 3x before you report; keep scope finishable: if the token budget (0d) ends first, push and list exactly what remains. In this environment Playwright needs `chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])`. Playwright (Chromium) R1-R12, R14, R16, R18, R20 at 1100/1440/1920; every new test must fail without its fix (mutation-check, list mutations). `python3 tests/run_all.py` in `studio-app/` green (known old failure on main: `test_fix_7_notebooks`; say if still so); all existing browser suites (shell3, inspector, home, home_features, library_settings*, storage, script_step, qol, qol_import, script, media, ui_a, fix, picks_bugs, shell, `playwright_voice`, `playwright_voices`, `playwright_look`, `playwright_scenes`, `playwright_scenes2`, `playwright_prompts`, `playwright_card` (once session 10 is merged)) stay green or are UPDATED (say which and why). Run suites ONE AFTER ANOTHER with the venv python (gradio 6.32; `/tmp/gv` if present; else `pip install gradio==6.32.0 "fastapi<0.140"`); `shell3` and `script_step` each need ~8-10 min alone: foreground chunks. Hostile cases: section 4.3 plus empty, huge files, double click, offline, two tabs, reload mid-job, disk full, deleted look. Screenshots of every state at 1100/1440/1920 into `studio-app/design_shots/{branch.split('-')[0]}-{nn}/`; LOOK at every one and compare with the mockup, never dismiss a visible defect. Do NOT rebuild the notebook/zip.

## 7. Report (<= 12 lines + checklist table, also `notes/reports/v3-17-package.md`)
Branch + head sha; built; tests (counts); screenshots dir; anti-slop table; checklist A-D table; 4.2 table (BUILT / NOT BUILT); UNTESTED on real Colab + the Colab check list; questions asked/answered (USER-approved vs MAIN-decided); suggestions pointer; what remains (if any). Push; do NOT merge; `send_message` to parent (MAIN) with sha and numbers.

