# BUILD_V3_18_LIBRARY_SETTINGS: build session 18 of 18 (IA v3.1). Self-contained brief. Branch `v3-18-library-settings` off current `main` (main contains sessions 1 = frame/8 steps/kit and 2 = Section Inspector).

## 0. HARD RULE 0b (USER, 2026-12-03) - verbatim
Never guess, assume, infer a preference, or silently pick when something is unclear, missing or contradictory (in docs, specs, code, user intent, tool behaviour). Verify from files/tests/sources, or ASK the user with AskUserQuestion (max 4 per call, recommendation first) and wait. Never stall silently either: if blocked, ask right away. Label every claim VERIFIED / UNVERIFIED. Sub-sessions ask via AskUserQuestion if they have it, else via `notes/questions/<page>.md` + stop; the folders `notes/questions/` and `notes/suggestions/` are explicitly allowed for you to create.


## 1. Questions and suggestions (mechanism)
- FIRST message of your turn: state whether `AskUserQuestion` is in your tool list (earlier children had it and it reached the user). Use it for any real open decision (max 4 per call, recommended option first, each question self-explanatory with enough detail that the user understands without opening files).
- If unavailable: `notes/questions/library_settings.md` (question, 2-4 options, recommendation, what it blocks), commit+push, end turn "BLOCKED: see notes/questions/library_settings.md".
- ALL improvement/QoL/automation ideas go, in full (what, why, cost, risk, where), to `notes/suggestions/library_settings.md`; improvements to what exists are welcome, anything big or uncertain is written down, not built unasked. Do NOT silently pick between options (rule 0b): the previous session made 4 unasked choices and the user had to be asked afterwards.
- Do not edit `research/`. In `notes/` only create/append your own files: `notes/questions/library_settings.md`, `notes/suggestions/library_settings.md`, `notes/reports/v3-18-library_settings.md`.
- PARALLEL SESSION: another build session runs at the same time on a different branch. Do not refactor shared files (`shell.js`, `frame.css`, `steps.py`, `vs/ui.js`, `vs/ui.css`, `inspector.*`) beyond the minimum your page needs; put your page code in its own files. MAIN merges one branch at a time and resolves conflicts.

## 2. Read first, in order
`CLAUDE.md`; `notes/user_feedback_2026-12-03.md`; `notes/HANDOFF_MAIN.md` (4, 6, 7); `notes/ORCHESTRATION_V3.md` (end); `design/ia_v3/RULES.md`; `design/ia_v3/BUILD_PLAN.md` row 18; specs `design/ia_v3/spec/library.md` and `settings.md`; mockups `design/ia_v3/png/` V3_22_library, V3_23_settings; reports `notes/reports/v3-01-shell.md`, `v3-02-inspector.md`, suggestions `notes/suggestions/shell.md`, `inspector.md`; code: the current Library/Settings placeholder pages in `studio/static/shell.js`, the Inspector (`inspector.js`, `studio/schemas/`, `studio/docs/`, `inspector_api.py`) which Settings should reuse (BUILD_PLAN: "prefs schema"), `studio/settings*.py` or wherever `settings.json` is read.

## 3. Scope (BUILD_PLAN row 18)
- Library page as mocked (V3_22) and Settings page as mocked (V3_23), replacing the "built in a later session" placeholders of session 1.
- Settings uses the Section Inspector pattern: app prefs as a schema (`studio/schemas/<prefs>.json`) + docs page + an apply branch; do not hand-build a second form system.
- Backup/export zip (USER said yes) : scope exactly as in `spec/settings.md` / `library.md`; the BUILD_PLAN names "scope creep (backup)" as the risk, so build the minimum that the spec lists and write anything more into suggestions. NEVER include `settings.json` secrets or the user's contact email in exports (`wikimedia_contact` stays out of any export, log or commit).
- Any spec item that needs another session's data (e.g. styles, voices, card/diagram libraries from sessions 6, 10, 11, 14) shows an honest "not available yet" state (R11) with a reason (R18); never fake data.

## 4. USER DECISIONS that bind this session
- Merge target is `main`, but YOU do not merge: MAIN verifies and merges after the user approves.
- Archive search stays ON HOLD (disabled "coming later"); no hints/gating on search.
- Wikimedia contact email NOT needed: never ask, read, print or commit it. Never put the user's own email in commits or outside services.
- Hidden AI preambles are readable only in inspector Advanced and Styles detail (R13).
- Script step green "Done" stays; 1400 px label collapse accepted.
## 5. Rules and tests (gates)
- Kit components only (+ kit 0.4 and the Inspector from sessions 1-2); RULES R1-R19; every thing needing a short description gets an (i) button (`data-vs-info` + `data-doc`; docs pages are plain Markdown in `studio/docs/`, ids registered in `VS.docs`; "Read docs" must be ENABLED, so write the pages). Smooth, clean motion on hover/click/focus (transform/opacity only, honour prefers-reduced-motion). Playwright (Chromium) gates R1, R2, R3, R7, R9 plus R4, R5, R6 (equal margins), R10, R11, R12, R18 at 1100, 1440, 1920. LOOK at every screenshot yourself (never dismiss a visible defect); fill the 12-line anti-slop table (R8).
- Each new test must fail without its fix (mutation-check). `python3 tests/run_all.py` in `studio-app/` (plain scripts, NOT pytest) must stay all green (currently 64/64); `tests/playwright_shell3.py` (298) and `tests/playwright_inspector.py` (162) stay green or are UPDATED (say which and why); other existing browser suites too.
- Screenshots (every page/state, 1100/1440/1920, viewport 1920x1080 at 1920, no stale toasts) into `studio-app/design_shots/v3-18/`. Do NOT rebuild the zip/notebook. Real-Colab test is deferred by the user to after session 5.

## 6. Report (<= 12 lines, final message + same text in `notes/reports/v3-18-library_settings.md`)
Branch + head sha; what was built; test results (counts); screenshot dir; anti-slop table; UNTESTED on real Colab; questions asked/answered and which choices were USER-approved; pointer to suggestions file. Push your branch; do NOT merge.
