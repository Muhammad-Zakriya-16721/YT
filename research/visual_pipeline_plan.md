# Visual pipeline plan v2 (2026-12-02) — script -> visual plan -> evidence -> scenes -> render
Evidence behind it (all in /home/user/research/): visual_planning_workflow.md, grounding_test.md (+grounding_test/), drawn_visuals.md (+drawn_visuals/), plus two experiments run in this session (planner simulation, archive coverage, diagram authoring).

## Measured facts that drive the plan
1. An AI given only the app's current instructions cannot finish a scene plan: it cannot know picture URLs/IDs (asset left out) and guesses all annotation coordinates (planner simulation, 19 scenes). It also listed ambiguities in my docs (annotations "required", crop semantics, phrase matching rules, no timing info, only 3 drawn kinds).
2. Archives (Cleveland, AIC, Wellcome, Wikimedia) on 5 technical beats of a Roman-engineering script: ~1 beat well served by pictures, ~3 only context pictures (Pantheon interior, Claudian aqueduct + Via Appia, arch monuments) with no mechanism, 1 nothing usable (groma). Search returns the same irrelevant items across beats (marble statue, necklace, vases, star cluster) = keyword soup.
3. Auto-placing boxes with a detector is unreliable: OWLv2 base on 5 public-domain images x 6 prompts: 11/30 correct, 3 partly, 15 wrong (judged by eye; I re-checked one sheet). Never auto-apply.
4. Drawn diagrams from JSON are feasible: prototype renders 0.5-0.9 s per video-second at 1080p; 5 demo diagrams clean; an independent AI wrote 4 new diagrams from the instructions alone and all 4 passed validation on the first try (2 good, 2 weak: arch lacks voussoirs/inward arrows). n=4, one model.
5. Professionals are script-first but narration keeps changing -> plan must survive edits (phrase anchors, per-beat text hash, re-plan only changed beats).
6. LLMs invent URLs/IDs (3-13% of cited URLs in one study) -> give the AI numbered candidates, reject unknown IDs (mitigation is an inference; not tested by those studies).
7. YouTube inauthentic-content wording flags template-like content: mitigations = on-frame 'schematic' caption, one diagram per specific narrated claim, no fake realism, vary treatment.

## Pipeline (each stage = JSON; AI never writes URLs or coordinates it cannot see)
0 beats (app): split script into beats with stable ids, text hash, real times from word timing; rule-based hints (dates -> card/timeline, places -> map, mechanism words -> diagram, named things -> picture).
1 visual_plan (AI): per beat show=picture|diagram|card|hold, must_show (plain words), search queries, avoid, era/place, diagram brief, emphasis (what to point at + cue type + phrase; NO coordinates).
2 candidates (app): finder -> numbered ids, thumbnails, licence; noise demotion (items that appear for many unrelated beats); optional image-text relevance rank on Colab (measure first); evidence strength per beat (strong/medium/weak/none).
3 selection (AI with vision or human): picks candidate ids or 'none'; app rejects unknown ids.
4 diagrams (AI): diagram JSON (validated, rendered preview) for diagram beats and for weak-evidence beats.
5 geometry: emphasis coordinates by AI-with-vision using a grid-overlay sheet, or by click in the UI; detector proposals optional and always need approval.
6 compile -> existing scene_plan (renderer unchanged) + 'needs attention' list (no selection, unapproved geometry, weak evidence, repeats, pacing/variety, licence/credit completeness).
7 draft render -> human review -> final. Re-run only beats whose text hash changed.
Round trips in copy-paste mode: plan -> selection(+contact sheets) -> diagrams+geometry. With an AI that has tools (Claude in a session) they collapse.

## Build order
Phase 1 (software, testable here): beats + hints, visual_plan schema/validator (no URL-like strings), candidates with ids + noise demotion + evidence strength, selection validator, compile to scene_plan, needs-attention report, planning packets, doc fixes (annotations default, crop/annotation coordinate meaning, phrase matching rules, timing info), diagram DSL scene kind (from the prototype, with the missing primitives: repeat, rotate/curved arrow, hatch fills; clearer docs).
Phase 2 (Colab, measure first): image-text relevance ranking on ~50 labelled beats; evidence-strength thresholds.
Phase 3: UI for gates (skim plan table, contact sheets, draft review).
End-to-end test: 3 scripts x ~20 beats with Claude as the AI; metrics = beats with an accepted picture, diagrams valid first pass, human minutes per video.
