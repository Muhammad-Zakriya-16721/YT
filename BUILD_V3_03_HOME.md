# BUILD_V3_03_HOME: build session 3 of 18 (IA v3.1). Self-contained brief. Branch `v3-03-home` off current `main` (main contains sessions 1 = frame/8 steps/kit and 2 = Section Inspector).

## 0. HARD RULE 0b (USER, 2026-12-03) - verbatim
Never guess, assume, infer a preference, or silently pick when something is unclear, missing or contradictory (in docs, specs, code, user intent, tool behaviour). Verify from files/tests/sources, or ASK the user with AskUserQuestion (max 4 per call, recommendation first) and wait. Never stall silently either: if blocked, ask right away. Label every claim VERIFIED / UNVERIFIED. Sub-sessions ask via AskUserQuestion if they have it, else via `notes/questions/<page>.md` + stop; the folders `notes/questions/` and `notes/suggestions/` are explicitly allowed for you to create.


## 1. Questions and suggestions (mechanism)
- FIRST message of your turn: state whether `AskUserQuestion` is in your tool list (earlier children had it and it reached the user). Use it for any real open decision (max 4 per call, recommended option first, each question self-explanatory with enough detail that the user understands without opening files).
- If unavailable: `notes/questions/home.md` (question, 2-4 options, recommendation, what it blocks), commit+push, end turn "BLOCKED: see notes/questions/home.md".
- ALL improvement/QoL/automation ideas go, in full (what, why, cost, risk, where), to `notes/suggestions/home.md`; improvements to what exists are welcome, anything big or uncertain is written down, not built unasked. Do NOT silently pick between options (rule 0b): the previous session made 4 unasked choices and the user had to be asked afterwards.
- Do not edit `research/`. In `notes/` only create/append your own files: `notes/questions/home.md`, `notes/suggestions/home.md`, `notes/reports/v3-03-home.md`.
- PARALLEL SESSION: another build session runs at the same time on a different branch. Do not refactor shared files (`shell.js`, `frame.css`, `steps.py`, `vs/ui.js`, `vs/ui.css`, `inspector.*`) beyond the minimum your page needs; put your page code in its own files. MAIN merges one branch at a time and resolves conflicts.

## 2. Read first, in order
`CLAUDE.md`; `notes/user_feedback_2026-12-03.md`; `notes/HANDOFF_MAIN.md` (4, 6, 7); `notes/ORCHESTRATION_V3.md` (end: user answers, session notes); `design/ia_v3/RULES.md`; `design/ia_v3/BUILD_PLAN.md` row 3; specs `design/ia_v3/spec/home.md` and `00_shell.md` (row 2: locked-step read-only Preview), `switcher_plus.md`; mockups `design/ia_v3/png/` V3_01_home (+_1100), V3_02_video_home, V3_03..V3_08 (step pages with locked-state Preview as shown); `notes/reports/v3-01-shell.md`, `v3-02-inspector.md`, `notes/suggestions/shell.md`, `inspector.md`; code: `studio/steps.py` (the ONE derived-state function), `studio/static/home.js`, `home_ui.py`, `shell.js`, `inspector.js`.

## 3. Scope (BUILD_PLAN row 3 + user rulings)
- Home page: video list with labelled 8-segment strips (Script, Voice, Look, Scenes, Subtitles, Review, Render, Package) driven ONLY by `steps.py`; Continue button goes to the video's current step; "New video" ALWAYS opens a blank Script step; hints/next-steps only for the opened video. REPLACE the legacy Home (it says "1 of 5 stages", "Visuals", legacy "Next: Visuals" logic; session 1 verifier confirmed it is legacy).
- Video home: per-video overview page (spec V3_02) with the same strip, per-step status/missing items, links, "Video settings" (opens the Inspector).
- DEFERRED FROM SESSION 1 (USER-approved deferral, build now): read-only Preview on LOCKED steps (spec/00_shell row 2): clicking a locked step shows a read-only preview with the reason it is locked and a button to the step that unlocks it. Must not allow edits or server calls that change state.
- The Home counter and the frame's "n of 8" must agree (verifier found a mismatch caused by a fixture timing difference + legacy logic): one function, one test that compares them for several fixture states.
- Fix the legacy glyph text characters on Home (anti-slop 3) with kit SVG icons.
- First-run guide: UI exists (session 1); the demo-script button stays DISABLED with its reason until the Script session (4) wires it; do not wire it.
- Look/Review remain "not built" placeholders (counter max 5/8 until sessions 7/15).

## 4. USER DECISIONS that bind this session
- Merge target is `main`, but YOU do not merge: MAIN verifies and merges after the user approves.
- Archive search stays ON HOLD (disabled "coming later"); no hints/gating on search.
- Wikimedia contact email NOT needed: never ask, read, print or commit it. Never put the user's own email in commits or outside services.
- Hidden AI preambles are readable only in inspector Advanced and Styles detail (R13).
- Script step green "Done" stays (Script done = video exists).
- 1400 px label collapse in the frame is accepted.
## 5. Rules and tests (gates)
- Kit components only (+ kit 0.4 and the Inspector from sessions 1-2); RULES R1-R19; every thing needing a short description gets an (i) button (`data-vs-info` + `data-doc`; docs pages are plain Markdown in `studio/docs/`, ids registered in `VS.docs`; "Read docs" must be ENABLED, so write the pages). Smooth, clean motion on hover/click/focus (transform/opacity only, honour prefers-reduced-motion). Playwright (Chromium) gates R1, R2, R3, R7, R9 plus R4, R5, R6 (equal margins), R10, R11, R12, R18 at 1100, 1440, 1920. LOOK at every screenshot yourself (never dismiss a visible defect); fill the 12-line anti-slop table (R8).
- Each new test must fail without its fix (mutation-check). `python3 tests/run_all.py` in `studio-app/` (plain scripts, NOT pytest) must stay all green (currently 64/64); `tests/playwright_shell3.py` (298) and `tests/playwright_inspector.py` (162) stay green or are UPDATED (say which and why); other existing browser suites too.
- Screenshots (every page/state, 1100/1440/1920, viewport 1920x1080 at 1920, no stale toasts) into `studio-app/design_shots/v3-03/`. Do NOT rebuild the zip/notebook. Real-Colab test is deferred by the user to after session 5.

## 6. Report (<= 12 lines, final message + same text in `notes/reports/v3-03-home.md`)
Branch + head sha; what was built; test results (counts); screenshot dir; anti-slop table; UNTESTED on real Colab; questions asked/answered and which choices were USER-approved; pointer to suggestions file. Push your branch; do NOT merge.
