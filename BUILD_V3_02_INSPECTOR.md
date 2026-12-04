# BUILD_V3_02_INSPECTOR: build session 2 of 18 (IA v3.1). Self-contained brief. Branch `v3-02-inspector` off current `main` (main already contains session 1 = frame, 8 steps, kit 0.3).

## 0. HARD RULE 0b (USER, 2026-12-03) - verbatim
Never guess, assume, infer a preference, or silently pick when something is unclear, missing or contradictory (in docs, specs, code, user intent, tool behaviour). Verify from files/tests/sources, or ASK the user with AskUserQuestion (max 4 per call, recommendation first) and wait. Never stall silently either: if blocked, ask right away. Label every claim VERIFIED / UNVERIFIED. Sub-sessions ask via AskUserQuestion if they have it, else via `notes/questions/<page>.md` + stop; the folders `notes/questions/` and `notes/suggestions/` are explicitly allowed for you to create.


## 1. Questions and suggestions (mechanism)
- FIRST message of your turn: state whether `AskUserQuestion` is in your tool list (session 1's child had it and it reached the user). Use it for any real open decision (max 4 per call, recommended option first, each question self-explanatory).
- If unavailable: `notes/questions/inspector.md` (question, 2-4 options, recommendation, what it blocks), commit+push, end turn with "BLOCKED: see notes/questions/inspector.md".
- ALL improvement/QoL/automation ideas go, in full (what, why, cost, risk, where), to `notes/suggestions/inspector.md`. USER RULE (2026-12-04): improvements to what exists are welcome, but anything big or uncertain is written down, not built unasked.
- Do not edit `research/`. In `notes/` only create/append your own files: `notes/questions/inspector.md`, `notes/suggestions/inspector.md`, `notes/reports/v3-02-inspector.md`.

## 2. Read first, in order
`CLAUDE.md`; `notes/user_feedback_2026-12-03.md`; `notes/HANDOFF_MAIN.md` (sections 4, 6, 7); `notes/ORCHESTRATION_V3.md` (end: user answers); `design/ia_v3/RULES.md` (R1-R19, anti-slop); `design/ia_v3/BUILD_PLAN.md` row 2; spec `design/ia_v3/spec/section_inspector.md` (THE spec: layout, 5 tabs, presets, keyboard, acceptance tests); mockups `design/ia_v3/png/` + `html/`: V3_17_inspector_voice (+_1920), V3_17b_inspector_docs, V3_18_inspector_subtitles, V3_19_inspector_scene, V3_20_inspector_render (+_1100), V3_21b_inspector_look, V3_26_inspector_presets; `notes/reports/v3-01-shell.md` and `notes/suggestions/shell.md` (items 4 and 20 matter: kit extensions move to `vs/`, docs registry `VS.docs`); existing `studio-app/studio/spec.py` (docs() / parse_paste(): the base of the schema docs), `studio/static/vs/ui.js, ui.css`, `shell.js`, `frame.css`, `steps.py`.

## 3. Scope (BUILD_PLAN row 2)
The shared Section Inspector component: schema-driven Form, JSON editor, Docs, Ask AI (hidden preambles), History/presets/diff, per-field reset, 3 widths (drawer 480/560, docked 720 at 1920, full-screen), keyboard map, unsaved-changes prompt (no browser dialogs), focus trap + return focus.
- Wire it to the row-2 "Advanced" button (currently disabled "Inspector arrives in build session 2") and Alt+. and Ctrl K "Open <section> settings".
- Fill the `VS.docs` registry (kit 0.3: `data-doc` ids already in use: steps, footer, connection, palette, plus-menu, switcher, step-<key>, script-paragraphs, script-new, script-text, voice-heard-back, voice-estimates, home-continue, home-new, home-list) so every (i) "Read docs" button becomes ENABLED and opens the Docs tab / a docs section. Docs text comes from the schemas where a schema exists; otherwise short markdown in a new `studio/docs/` folder (plain text, no external service).
- Schemas (`schemas/<section>.json`) as the ONE source for Form, validation, Docs and AI instructions. Minimum 4 sections to prove reuse (spec acceptance 5): Voice (existing voice options), Subtitles style, Beat/media, Render. Other sections (Look, Card, Diagram, GIF, Package, app prefs) get schemas in their own sessions; make adding one = adding a schema file only.
- Move the session-1 kit extensions (`Studio.motion/helpSelect/empty/skeleton`) into `vs/ui.js` + `vs/ui.css` if the API is settled (suggestions/shell #4): do it only if all tests still pass; else write the reason in your suggestions file.
- Hidden AI preambles (strict-JSON, image-AI, video-AI, review) are stored in the app and NEVER shown in normal views; per RULES R13 they are readable ONLY in the inspector Advanced view (Ask AI tab, "preamble variants") and Styles detail. (USER decision.)
- Look/Review/Scenes/Subtitles/Render/Package pages are NOT rebuilt here; only their Advanced button opens the matching section.

## 4. USER DECISIONS that bind this session
- Merge target is `main`, but YOU do not merge: push `v3-02-inspector` only. MAIN verifies and merges after the user approves.
- Archive search stays ON HOLD (disabled UI "coming later"); no hints/gating on search.
- Wikimedia contact email NOT needed: never ask, read, print or commit it. Never put the user's own email in commits or outside services.
- Every thing that needs a short description has an (i) button (kit 0.3 `data-vs-info` + `data-doc`) with a link/button to its docs. Add them to every new control group you build (tabs, presets, preamble variants, history).
- No native popups/selects (R5). Motion transform/opacity only; honour prefers-reduced-motion; smooth hover/click/focus states (USER wants immersive, clean, small details).
- Do not rebuild the zip/notebook (MAIN does at Colab checkpoints).

## 5. Rules and tests (gates)
- Kit components only; RULES R1-R19; Playwright (Chromium) gates R1, R2, R3, R7, R9 plus R4, R5, R6 (equal margins), R10, R11, R12, R18 at 1100, 1440, 1920. LOOK at every screenshot yourself (never dismiss a visible defect); fill the 12-line anti-slop table (R8).
- All 7 acceptance tests in `spec/section_inspector.md` as automated tests; each new test must fail without its fix (mutation-check). `python3 tests/run_all.py` in `studio-app/` (plain scripts, NOT pytest) 62/62 stays green; `tests/playwright_shell3.py` stays 298/298 or is updated (say which and why).
- Screenshots (every tab/width/state: Form, JSON with error, Docs, Ask AI, History/diff, presets, full-screen, unsaved prompt, offline) at 1100/1440/1920 into `studio-app/design_shots/v3-02/`, viewport 1920x1080 at 1920.

## 6. Report (<= 12 lines, final message + same text in `notes/reports/v3-02-inspector.md`)
Branch + head sha; what was built; test results (counts); screenshot dir; anti-slop table; UNTESTED on real Colab; questions asked/answered; pointer to `notes/suggestions/inspector.md`.
