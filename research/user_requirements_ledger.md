# User requirements ledger (built 2026-12-02)
Sources: session transcript (143 typed user messages, order = M#), notes/yt-history-channel-notes.md, notes/WORKING_RULES.md, CLAUDE.md. Status checked by grep of studio-app/studio, tests, research. "UNVERIFIED" = not confirmed by running code. Private data: do not share.

| id | request / decision (order) | area | status | notes |
|---|---|---|---|---|
| R01 | M1: new faceless channel using AI; short direct answers; no guessing. Monetization (YPP), English US/UK/CA/AU; new separate history channel; pause 3 old channels | workflow | PLANNED (notes "Your decisions") | niche settled later: ancient engineering/infrastructure (12-01) |
| R02 | M2: scan GitHub trending, README-only review, check license/updates | process | BUILT (done, notes "Tools", "Skip") | outcome logged in notes |
| R03 | M?: voice = clone only; Colab T4/L4 | voice | BUILT: voices.py, adapters.py, test_voices | |
| R04 | Custom non-"AI-slop" UI, animated sliders/toggles/buttons, no GPU pill/green dot, smooth real progress ~95% accurate | UI | PARTLY: progress_hook.py, estimate.py, jobs.py exist; polished UI = stage H (research/ui_plan.md); studio/app.py is the plain Gradio app | polish not started |
| R05 | Duration estimate from words + voice + settings | voice | PARTLY: studio/estimate.py + test_estimate_hook_store.py; not shown in app.py (grep "estimate" in app.py: none) | UNVERIFIED in UI |
| R06 | Fix slow preview/download (serve from local disk) | UI | UNVERIFIED (notes say fixed approach; no test named) | |
| R07 | "Keep this voice" expansion bug; Advanced tooltips; footer links hidden; steps default 10 | UI | PARTLY: steps 10 in store.py; tooltips/footer UNVERIFIED | |
| R08 | Auto paragraph split must not cut wrongly; split while writing script | script | BUILT: splitter.py, test_splitter (suggest only, never auto-cut) | |
| R09 | "New Video" wizard: channel, name/number, paste script, choose tasks (audio, Whisper, subtitles) | UI | PLANNED: ui_plan.md stage G; grep "wizard" in app.py: none | not built |
| R10 | Cancel/stop/deselect any step later (late-binding switches, per paragraph or whole script) | UI | PARTLY: jobs.py cancel + checks at run time (test_jobs); per-paragraph deselect UI not built | |
| R11 | Pronunciation: search online how to say words | voice | PARTLY: lookup.py, pronounce.py; auto lookup OFF by default after test J (user heard no difference) | |
| R12 | Years/CE/BCE/century spoken normally ("seven twenty-six CE") | voice | BUILT: textprep.py year_to_words, ordinal, century; test_textprep | |
| R13 | Whisper check of audio vs script; precise subtitle timing | voice | BUILT: check.py, align.py, test_check*, test_align; whisper small.en kept (ASR bench) | |
| R14 | Subtitle sync shift 0-0.3 range; default 0 | voice | BUILT: store.DEFAULT_SUB_SHIFT=0.0 | |
| R15 | Subtitle style box with NAMED saved presets, editable via JSON, reusable | UI/package | BUILT: spec.py + ass.py + app.py "Saved styles"; test_spec, test_subtitles | |
| R16 | Pause markers / pauses at scene changes | voice | BUILT: [pause Ns] (textprep, test_textprep); only leading pause verified by ear | |
| R17 | No chaining chunks, consistent voice; Takes skipped, English only | voice | BUILT: max_chunk 380, fixed prompt; Takes skipped by user decision | |
| R18 | Voice library on Drive: name, consent note, several samples, quality check, per-voice notes | voice | PARTLY: voices.py consent enforced; "several samples/quality check" UNVERIFIED | |
| R19 | Use new Colab account for real work; old account for Claude tests via MCP | workflow | PARTLY: Colab MCP postponed by user (12-02) | not done |
| R20 | JSON-first: every section pasteable, main paste box, "Copy AI instructions" docs so any AI does not hallucinate | UI/workflow | BUILT: spec.py docs(), parse_paste(), test_spec | paste box in polished UI = stage A/B |
| R21 | Info cards (app, per paragraph) instead of always-visible timing pills | UI | PLANNED: BUILD_UI1.md line 13 | not built |
| R22 | Claude does scripting + image finding/choosing, pipeline does render | workflow | BUILT (slice 1): studio/visual/*, test_visual_*; video 1 round not started | |
| R23 | 2-3 images per 10 s, vary with content; not one image 12 s | visuals | BUILT: shot_target_s 4, shot_max_s 8 (spec.py); renders tested | |
| R24 | AI decides where animations go via JSON (not forced every 6th/12th shot) | visuals | BUILT: visual_plan per beat; T6 only a stress test (notes) | |
| R25 | Zoom, highlight, box, check mark on images | visuals | PARTLY: annotate.py, Scene.annotations, test_annotate; but user_media_plan.md:63 says "No annotations on video in v1" | see B1 |
| R26 | No complex diagram engine ("will hallucinate"); JSON diagrams + import escape hatch | visuals | BUILT: diagram.py/diagram_schema.py kept; import path = media backend PLANNED (master_plan_v3 step 4) | |
| R27 | 1080p/1440p video; Shorts 9:16 testable | render | BUILT: render.py, test_render, test_shorts | |
| R28 | Time does not matter (1 long per 3 days for videos 1-2, then 1 long + Shorts per 2 days) | render/process | PLANNED: master_plan_v3 | |
| R29 | Only licence-safe images; log licence/source for every asset | policy | BUILT: spec licence rule, assets.py, check_ready; BY-SA excluded | |
| R30 | Wikimedia contact stays in settings file, never in code | policy | BUILT: visual/search.py reads settings (grep: no literal) | ask user again each session (CLAUDE.md) |
| R31 | AI label auto on realistic AI media | policy | PLANNED: master_plan_v3/user_media_plan; grep ai_label/AI use: nothing in code | |
| R32 | Legend/disputed: narrated + on-screen tag; checklist blocks until confirmed | policy/script | PLANNED: master_plan_v3 step 5; grep legend/claim: nothing in code | |
| R33 | Flow clips 3-5/video; ChatGPT stills; watermark claim to verify with 1 test clip | visuals | PLANNED: user_media_plan, master_plan_v3 step 4; test clip not run | |
| R34 | Package (title/desc/chapters/credits) | package | BUILT: package.py, test_package; skills/06-package.md | |
| R35 | Full written skills/pipelines in .md for any later AI | process | PARTLY: skills/ has only 01-script.md and 06-package.md; 02-05 missing | master_plan step 2 |
| R36 | Words-first transcript UI; AI checks first, user checks all at end; >3 stages | UI | PLANNED: research/ui_plan.md stages A-I | |
| R37 | Research: Nov+ 2026 data, verify claims, rules for yourself, critique, no hallucination | process | BUILT: notes/WORKING_RULES.md | |
| R38 | Gemini Deep Research -> niche; verify its claims | workflow | BUILT: gemini_report.md, verified_plan.md | video-view verification skipped (no API key) |
| R39 | Colab MCP so Claude runs tests | workflow | PLANNED (postponed 12-02) | |
| R40 | Ask before installing anything; decisions via AskUserQuestion with recommendation | process | BUILT as rule (WORKING_RULES 8, 12) | |

## (A) Forgotten or dropped (NOT COVERED / only prose)
1. New Video wizard (R09) and per-paragraph task deselect UI (R10): in plan only (stage G), no code.
2. Info cards replacing timing pills (R21), duration estimate visible in app (R05): not in studio/app.py.
3. AI-label, legend/disputed tag and claim-status (R31, R32): documented, zero code or tests.
4. Skills 02-05 (R35): missing; the user's main stated goal for the first videos.
5. Voice-library details (R18) and download/preview speed fix, tooltips, footer (R06, R07): no test or UNVERIFIED.
6. Colab MCP (R19, R39) and Flow test clip (R33): deferred, still open.
7. notes/ui_ideas.md (referenced by ui_plan.md rules) does not exist.

## (B) Implementation contradicts wording
- B1: User asked for zoom/highlight/box/check marks (R25); user_media_plan.md says "no annotations on video in v1". Code supports them for images, so the doc, not the code, is stale or ambiguous. Resolve in writing.
- B2: User said progress bar should animate smoothly (R04); old Gradio app.py is still the generic look the user called AI-slop. Not contradicted by plan, but the delivered UI still does.
- B3: CLAUDE.md says WORKING_RULES.md is in notes/ (true); WORKING_RULES.md itself still says notes live at /home/user/yt-history-channel-notes.md (stale path) and "Today is 2026-11-29".
- B4: Notes (2026-11-28) say subtitle preset box not built; app.py now has it. Notes line is stale.

## (C) Standing preferences every session must obey
- Short, direct replies; user is token-limited. No fluff, no hype.
- No guessing or assuming: verify against primary sources, label VERIFIED/REPORTED/UNVERIFIED; "not found" instead of filling gaps; search 2026 material.
- Decisions delegated to Claude but must be reported; user-owned choices via AskUserQuestion with a recommendation.
- JSON-first: every section pasteable, strict schema, "Copy AI instructions"; AI proposes, app executes.
- No scope creep: one slice at a time; extras go to notes/ui_ideas.md; build on branch, push, never edit research/ or notes/ except appending.
- Ask before installing/downloading; check licence, telemetry, terms; only CC0/PD/CC-BY assets.
- No always-visible timing/GPU/Drive pills; info cards; non-generic design.
- Test every change (fails without fix), run on real model before building on it; send generated files only after build exit 0.
- Save important facts to notes immediately; wikimedia_contact never hard-coded or logged.
- Users runs Colab on the new account; avoid asking to restart GPU (15+ min waits).
