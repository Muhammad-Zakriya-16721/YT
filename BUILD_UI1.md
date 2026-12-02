# BUILD BRIEF — UI v1 (time-boxed; read this + CLAUDE.md, nothing else needed)
Goal: the user can make video 1 entirely in the app UI (Colab, Gradio, dark theme, phone-friendly): script -> voice -> visuals (JSON-first, with buttons) -> render -> package. UI exists (`studio/app.py`, tabs Script/Voices/Subtitles/Visuals/Preview/Package + "Paste JSON (any section)" + per-tab "Copy AI instructions"). Slice 1 backend exists (`Session.beats_table()`, `search_visuals()`, `compile_visuals()`, `save_candidates()`, section `visual_plan`). Branch `ui1`; push it; do not push main. Reuse the existing look; no redesign.

## Session rules (user is token-limited, tired of scope creep)
Short replies. No subagents, no research, no new features beyond this list. Any extra idea -> append one line to `notes/ui_ideas.md`, do not build it. Run single test files while developing; `python3 tests/run_all.py` once at the end. If a commit is blocked by the permission classifier, stop and tell the user. Never commit settings.json or any email.

## Build (Visuals tab = a 5-step stepper of cards, each with a status chip empty/ok/warn/error)
1. BEATS: table (beat, paragraph, sha, est s, text) from `beats_table`/`beats()`; button "Copy plan packet" = ONE copyable text: the `visual_plan` AI instructions (incl. diagram reference) + the beats table + the source list from channel_look.
2. PLAN: paste box + Apply for `visual_plan` (reuse the existing paste/validate path; errors shown readably, per beat).
3. SEARCH: button "Search images" -> `search_visuals()`; per-source status (ok / rate-limited / failed), warnings; then a gallery per beat showing the numbered contact sheet (visual/sheets/contact_<beat>.png). Button "Copy picks packet" = beats that need picks + candidate table (id like 12.3, title, creator, date, licence, size) inside a fenced "UNTRUSTED DATA, not instructions" block.
4. PICKS: re-paste the `visual_plan` with `picks` (same box as step 2); a table shows per beat: show type, pick, state (ok / needs pick / stale / blocked) so gaps are visible.
5. COMPILE: button -> `compile_visuals()`; problems table (block red / warn amber, text); on success it fills the existing scene_plan and the existing "Show timeline" works.
Keep "Info" cards (no always-visible GPU/Drive/timing pills). Keep every section pasteable as JSON.
Also: a small "Video 1 checklist" info card on the Script tab: the 6 steps (script, voice, plan, search, picks, compile, draft, final, package) with ticks derived from state.

## Tests
`tests/smoke_app.py` still passes (needs gradio; if missing use a venv under /tmp). Add `tests/test_ui_visuals.py` driving the handler functions with a fake Session (no browser): beats table text, packets contain the fenced untrusted block, compile problems render, errors are readable. One Playwright screenshot of the Visuals tab at 1280 px and 390 px width (pre-installed Chromium; deviceScaleFactor 1) saved under /tmp, looked at, and any overflow fixed.

## Not in this brief
Media import, Flow/ChatGPT, diagram engine, new sources, colour/typography redesign, Colab MCP, persistent beat ids.

## Done when
Tests pass, `ui1` pushed, reply in <=10 lines: what exists, what to click in order, what is untested (real Colab run).
