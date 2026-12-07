# BUILD_V3_15_REVIEW (Review step): build session of the IA v3.1 plan. Self-contained brief. Branch `v3-15-review` off CURRENT `origin/main`. Depends on sessions 8 and 13 (MERGED). Turns Review from "not built, never blocks" into a real gate: highest risk is locking users out of videos that were already rendered (Q5).

> DRAFT (2026-12-07, written by a project thread, not by MAIN). Facts were checked at `main` 754aa4d and `origin/v3-10-card` 8c9cbcb. MAIN re-checks every VERIFIED line at spawn time (main moves). Sections 4.1-4.5 and 5.1 are new versus briefs 09-11: they are the input for the build session's first AskUserQuestion round, not decisions.

## 0. HARD RULE 0b (USER, 2026-12-03) - verbatim
Never guess, assume, infer a preference, or silently pick when something is unclear, missing or contradictory (in docs, specs, code, user intent, tool behaviour). Verify from files/tests/sources, or ASK the user with AskUserQuestion (max 4 per call, recommendation first) and wait. Never stall silently either: if blocked, ask right away. Label every claim VERIFIED / UNVERIFIED. Sub-sessions ask via AskUserQuestion if they have it, else via `notes/questions/<page>.md` + stop; the folders `notes/questions/` and `notes/suggestions/` are explicitly allowed for you to create.

## 0b. Question routing: ask the USER with AskUserQuestion when you have it (the user may be away for hours: keep working on other parts while waiting; never guess); otherwise MAIN answers your questions; unanswered design choices MAIN decides ("MAIN-decided", logged, overrulable). Never decide irreversible/destructive/cost/licence choices: park them in `notes/questions/review.md`. Run test suites ONE AFTER ANOTHER (parallel browser runs give false failures).
## 0c. Research rule: today is December 2026. For anything about browsers/Clipboard API/File API/Gradio/Colab/ffmpeg/libass/YouTube behaviour, check online (docs, release notes, help pages) instead of relying on training data; save findings with links to `notes/research/review_2026.md`. Label UNVERIFIED what only real Colab can prove.
## 0d. TOKEN BUDGET (USER, 2026-12-06: weekly limit is tight)
- Stop at ~300k tokens of context. If you near it, commit, push, write progress + what remains in your report file, message MAIN, and stop (MAIN continues in a fresh session).
- No polling loops. Run each browser suite ONCE, as one foreground call with a long timeout (<=590 s; split longer suites). Never re-run the whole suite after a fix: re-run only the failed check, and the full suite once at the very end.
- Do not re-read big files you already read; grep for the lines you need. No extra polish rounds beyond the scope list and verifier items.

## 1. Questions and suggestions (mechanism)
- FIRST message: state whether `AskUserQuestion` is in your tool list. Then ask section 5.1 (max 4 per call, recommendation first, self-explanatory) BEFORE building the parts they block; build unblocked parts meanwhile. If unavailable: `notes/questions/review.md` (question, 2-4 options, recommendation, what it blocks), push, message parent (MAIN) with `send_message`, continue other work.
- ALL improvement/QoL/automation ideas go (what, why, cost, risk, where) to `notes/suggestions/review.md`. Small safe improvements to what you build are WELCOME and should be built (quality bar below); anything big or uncertain is written down. Never silently pick between options. Section 4.2 lists candidates: mark each BUILT / NOT BUILT (why) in the suggestions file.
- Do not edit `research/`. In `notes/` only create/append your own files: `notes/questions/review.md`, `notes/suggestions/review.md`, `notes/reports/v3-15-review.md`, `notes/research/review_2026.md`, `notes/research/review_oss_2026.md`.
- Shared files (`shell.js`, `frame.css`, `steps.py`, `vs/ui.js`, `vs/ui.css`, `inspector.*`, `home.js`): minimum edits only; keep your page in its own files.

## 2. Read first, in order
`CLAUDE.md`; `notes/ORCHESTRATION_V3.md` (end: MAIN-decided items, user answers, "search stays on hold", OSS standing rule); `design/ia_v3/RULES.md` (R1-R20); `notes/FEATURE_CHECKLIST_V3.md` (MANDATORY: run sections A, B, C, D for this page, report each row VERIFIED/UNVERIFIED/NOT BUILT/BROKEN with evidence); `design/ia_v3/BUILD_PLAN.md`; `spec/00_shell.md`, `spec/section_inspector.md`; reports of the sessions named in 4.4 in `notes/reports/` (page patterns, `Studio.save`, drawers, kill-test, mutation checks you must follow); `notes/research/`. `spec/review.md` (contract incl. acceptance 1-4), mockups `design/ia_v3/png/V3_07_review.png`, `V3_07b_review_flag.png`; `studio/steps.py`; `studio/check.py`; `studio/library.py` (licence rules); `studio/subtitles.py` `validate_cues`; `Session.check_ready` in `studio/session.py`; `research/youtube_policy_ai_media.md` (labels; read-only); `notes/suggestions/scenes.md` 6 and 15; reports of sessions 8.1, 8.2, 13.

## 3. Facts (checked 2026-12-07 at main 754aa4d; UNVERIFIED until you re-check what you rely on)
- VERIFIED `studio/steps.py`: `NOT_BUILT = {"review"}` (line 15, comment "session 15 deletes this entry"); Review never blocks and is never done; shell shows a placeholder for it (`shell.js` line 272) and STEP_INFO says "Built in a later session; it never blocks you." (line 353).
- VERIFIED nothing stores approvals, flags or an AI report today (grep `approv`: no hits in `studio/`).
- VERIFIED there is NO AI API wired anywhere; AI work is copy-instructions + paste-answer (Look, Prompt builder; OPEN.md item 1). So "AI checks ran first" (mockup) has no engine yet (Q1).
- VERIFIED deterministic check sources that exist: `check.py` (Whisper heard text vs script per paragraph: hard/soft differences; result kept as `check_result` on the paragraph, see `Session.info`), `library.py` licence rules (CC BY-SA never; unknown blocks; CC BY needs author+title+link), Scenes beat states (ready/blocked counts in steps facts), claim tags legend/disputed/speculation (render word "Reconstruction", ORCHESTRATION 8.1 note), `subtitles.validate_cues` (pacing), `Session.check_ready` (blocks/warns before render: missing images, Shorts over 3 min, 1440p Shorts).
- VERIFIED Review comes BEFORE Render in the 8 steps, so "Watch the whole video once" has no rendered file to play unless a draft exists (Q2).

## 4. Scope
### 4.1 What the spec and mockup require (the contract)
- Review step page (own files). Left: "AI checks ran first" card (licence, labels, picture vs text, audio sync, subtitle fit; "N beats in Xs"; chips "2 notes" "0 blockers"; Re-run); Beats list with "5 of 14 approved", filters All / AI notes / Flags / To do with counts, rows with state glyph + one-line note/flag reason.
- Centre: "Step 6 of 8 - Beat 3 of 14" title = beat title, "Play the beat" (Space); frame with subtitle + source chip ("photo - Wikimedia, CC0"); AI note card with type and "Why?".
- Right: Your decision: Approve beat (A, primary) moves to the next unapproved beat and wraps, ends at the checklist; Flag... (F) opens reason list (Wrong picture, Licence or source, Missing label, Timing, Subtitle text, Other) + note, reason required; hint "J K previous / next". Before Render checklist live: every beat reviewed n/N, no open flags, Watch the whole video once (Watch).
- Footer: secondary "Approve all AI-clean beats" (COMBO, shows the count first), locked Next with reason "Next unlocks when all beats are approved and no flag is open".
- Watch whole video: full-screen player with chapter jumps; marks done at the end or on confirm.
- AI check failed: banner with Retry, human review still possible. Keys A, F, J/K, Space, W.
- QoL in spec: flag opens the right fix (Scenes / Voice / Subtitles at that beat) with a Back-to-Review chip; approvals remembered if the text is unchanged, a change resets; decision buttons pinned so they are visible at 1100.
- Inspector section `review` (which checks run, thresholds, strictness). Writes approvals, flags, `ai_report.json`. steps.py: remove `review` from NOT_BUILT and derive done/missing (Next of Review and Render's unlock).
- Acceptance: (1) at 1100 the decision buttons are visible without scrolling; (2) Approve moves to the next unapproved, wraps, ends at the checklist; (3) Flag requires a reason; (4) Next stays disabled until the watch is confirmed.
### 4.2 Beyond the spec: improvements, QoL, automations, combos (candidates; build the small safe ones, log the rest)
Format: what (why) | cost S/M/L | risk | source. Cost/risk are this draft's estimates, UNVERIFIED.
1. Deterministic checks as the first "AI checks" layer, each with severity (blocker / note) and a Why? text naming its rule source | S-M | low | existing check sources above
2. Copy a "review packet" for a chat AI (beat text + media description + source) and paste its JSON notes back (strict validation, same pattern as the Prompt builder paste) | M | medium | Look/Prompt builder pattern
3. Approval key = hash of (beat text, media id, subtitle words of the beat, chosen style): any change resets that approval, not only text | S | low | spec QoL extended (ask: Q3)
4. Filter "changed since approval" and a count in the checklist | S | low | new
5. Low-resolution note ("1280 px, soft at 1920") and empty Source/Licence note (Scenes suggestions 6 and 15) | S | low | notes/suggestions/scenes.md
6. Claim-tag check: beats marked legend/disputed/speculation must show the on-screen tag (TRACE R32) | S | low | TRACE.md
7. Subtitle-fit check uses session 13's pacing flags and overlap check | S | low | session 13
8. Export the review (approvals, flags, notes) as Markdown for the skills/ pipeline docs (user goal in CLAUDE.md) | S | low | CLAUDE.md goal
9. Resume where you left off (last reviewed beat remembered per video) | S | low | new
### 4.3 Edge cases and hostile inputs (each needs a test or a written reason why not)
- 1 beat; 300+ beats (list virtualisation, Approve speed); 0 AI-clean beats (combo disabled with reason); all AI-clean.
- Flag: empty reason (blocked), note with control chars / 5000 chars, flag then fix then approve; the same beat flagged twice.
- Content changes after approval: beat text, media swapped, audio remade, beat re-split so numbers shift (approvals must be keyed by beat identity, not position).
- Checks re-run while the user is approving; checks fail half-way; two tabs approving; offline (decisions queued or disabled: R11 + R20).
- Keys A/F/J/K/W while typing a flag note must type, not act; palette open (hidden-list key guard lesson).
- Watch-all interrupted by a reconnect or F5; chapter jump to the last beat; a video with no audio for one paragraph.
- Older videos that already have a render (Q5).
### 4.4 Reuse from earlier sessions (do not rebuild)
- Session 8 Scenes: beat list rows, beat frame preview, source/licence chip, deep links "at beat N" with return; Session 13: subtitle overlay on a real frame + pacing flags; Session 5: audio player/transport.
- `steps.derive` facts (add review facts; same function for footer, row 2, Home, Video home: R15 counts must match).
- Session 2 Inspector for section `review`; session 1 footer/locked Next with reason, palette actions.
- Prompt builder (9) strict paste validator if Q1 picks the packet path.
### 4.5 OSS check (user-approved standing rule, ORCHESTRATION_V3.md 2026-12-07)
Time-boxed (about 10 percent of budget): review/QA tools and local vision options (e.g. CLIP-style image-text scoring models: licence, size, Colab GPU fit) ONLY as research for the picture-vs-text check; no dependency without the USER -> `notes/research/review_oss_2026.md`: licence, size, Colab/CSP fit (no CDN, one-file page), ideas to copy, adopt-or-not recommendation. Report only; ask the USER before adding any dependency. Session 10's `notes/research/card_oss_2026.md` (branch v3-10-card) is the format to follow.

## 5. USER DECISIONS that bind
- CHECK ENGINE ("AI checks ran first"). (a) RECOMMENDED: deterministic local checks now (licence, labels/claim tags, audio sync from the Whisper check, subtitle fit, low-res) + optional copy/paste review packet for picture-vs-text with a chat AI; (b) add a local vision model on the Colab GPU (new dependency, OSS check first); (c) skip picture-vs-text. Blocks: AI check panel.
- WATCH THE WHOLE VIDEO before Render exists. (a) RECOMMENDED: an in-browser sequence player (beat media + narration + session 13 caption overlay), no render needed; (b) require a draft render first (moves Render's draft before Review: changes the step order rule); (c) watch per beat only. Blocks: checklist item 3 and acceptance 4.
- APPROVAL RESET rule. (a) RECOMMENDED: reset when beat text, media, words or style of that beat change; (b) text only (spec wording). Blocks: approvals storage.
- BLOCKERS vs NOTES. Which checks block Approve-all and Next? (a) RECOMMENDED: blockers = unknown licence, CC BY-SA, missing credit fields for CC BY, missing required on-screen label; everything else is a note; (b) the user picks per check in the `review` inspector with these defaults. Licence = user decision.
- OLDER VIDEOS. Making Review a real gate would lock Render/Package for videos rendered before Review existed. (a) RECOMMENDED: same as Look's pre-gate rule: older videos (already rendered) show a skippable banner and are not blocked; (b) block everyone. Blocks: steps.py change.
- MAIN merges after verification; you do not merge. Wikimedia contact email never asked/read/printed/committed; the user's own email never in commits or outside services. Hidden AI preambles readable only in Inspector Advanced and Styles detail (R13). No time estimates anywhere unless measured. Real-Colab test is the USER'S: leave a short "what to check on Colab" list in the report: Whisper-based audio-sync notes on a real narration, the whole-video player through the share tunnel (seeking, media loading), keyboard flow in the Colab iframe.
- Quality bar (USER): every little thing polished: smooth purposeful animation (transform/opacity, reduced-motion respected via the kit tokens), hover/click/focus feedback, (i) buttons with docs pages, honest empty/error/offline/loading states, nothing clipped at 1100/1440/1920 (R6), no AI slop (R8), improvements and QoL welcome. Fix every defect you find yourself; nothing left behind except what another session owns (name it). If you cannot finish: stop at the token budget, push, and write exactly what remains in the report.
### 5.1 Open questions the build session must ask the user (AskUserQuestion; recommendation first)

## 6. Gates
LESSONS from sessions 8.1/8.2/9/10: no fixed `time.sleep` for state that settles asynchronously (wait on a state predicate; a redraw after a click eats keys); wait helpers must swallow evaluate errors while the page navigates; page keys must ignore a hidden palette list (look/voice key-guard bug, fixed in 8.2); run every new browser suite 3x and it must pass 3x before you report; keep scope finishable: if the token budget (0d) ends first, push and list exactly what remains. In this environment Playwright needs `chromium.launch(executable_path="/opt/pw-browsers/chromium", args=["--no-sandbox"])`. Playwright (Chromium) R1-R12, R14, R16, R18, R20 at 1100/1440/1920; every new test must fail without its fix (mutation-check, list mutations). `python3 tests/run_all.py` in `studio-app/` green (known old failure on main: `test_fix_7_notebooks`; say if still so); all existing browser suites (shell3, inspector, home, home_features, library_settings*, storage, script_step, qol, qol_import, script, media, ui_a, fix, picks_bugs, shell, `playwright_voice`, `playwright_voices`, `playwright_look`, `playwright_scenes`, `playwright_scenes2`, `playwright_prompts`, `playwright_card` (once session 10 is merged)) stay green or are UPDATED (say which and why). Run suites ONE AFTER ANOTHER with the venv python (gradio 6.32; `/tmp/gv` if present; else `pip install gradio==6.32.0 "fastapi<0.140"`); `shell3` and `script_step` each need ~8-10 min alone: foreground chunks. Hostile cases: section 4.3 plus empty, huge files, double click, offline, two tabs, reload mid-job, disk full, deleted look. Screenshots of every state at 1100/1440/1920 into `studio-app/design_shots/{branch.split('-')[0]}-{nn}/`; LOOK at every one and compare with the mockup, never dismiss a visible defect. Do NOT rebuild the notebook/zip.

## 7. Report (<= 12 lines + checklist table, also `notes/reports/v3-15-review.md`)
Branch + head sha; built; tests (counts); screenshots dir; anti-slop table; checklist A-D table; 4.2 table (BUILT / NOT BUILT); UNTESTED on real Colab + the Colab check list; questions asked/answered (USER-approved vs MAIN-decided); suggestions pointer; what remains (if any). Push; do NOT merge; `send_message` to parent (MAIN) with sha and numbers.

