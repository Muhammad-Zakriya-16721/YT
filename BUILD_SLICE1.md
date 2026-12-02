# BUILD BRIEF — slice 1 (self-contained; read this + CLAUDE.md, nothing else is required)
Goal: script paragraphs -> beats -> a small AI-written `visual_plan` -> compiled into the EXISTING `scene_plan` that the renderer already understands. Renderer, diagrams, annotations stay unchanged. Branch: `slice1` (push it; do not push main). This brief overrides details in `research/phase1_plan_v2.md`.

## Session rules (the user is nearly out of tokens)
- Short replies. No subagents, no new web research, no re-planning. Read only files named here. Ask the user only via AskUserQuestion if truly blocked.
- Dev loop: run single test files (`cd studio-app && python3 tests/test_x.py`); run `python3 tests/run_all.py` ONCE at the end (~3 min; tests are plain scripts, not pytest; all 31 pass today).
- Deps (no requirements file): python3.13, numpy, pillow, pydantic 2, requests, ffmpeg/ffprobe, gradio only for app tests. If an import fails: `pip install pydantic pillow numpy requests`.
- If a commit/push is blocked by the permission classifier, do not work around it; stop and tell the user. Never commit `studio-app/settings.json` or any email.
- Do not edit `research/`, `notes/`, `skills/` (append one line to notes at the end).

## Verified facts about the code (studio-app/studio/)
- `splitter.sentences(text)`; `textprep.prepare_paragraph(text, pronunciations)` -> tokens (`Token.display`, `Token.align` list; tokens with empty `align` are merged into the previous word, see jobs.py ~405-418). The aligned words stored per paragraph are `[display, start, end]` for tokens WITH align only — beat `tok0` = number of tokens with non-empty `align` before the beat's first token.
- `timeline.find_phrase(words, phrase, after=0)` (exact normalised tokens, first match at/after `after`); `resolve()` ignores `starts_at` for the FIRST scene of a paragraph; annotated scenes are never auto-split.
- `spec.py`: sections registered in `SECTIONS`; `Scene` fields incl. `paragraph, starts_at, asset, generated, crop, annotations, note`; `Asset` host/licence rules (`SOURCE_HOSTS`), `extra="forbid"` everywhere. `Session.set_section` -> `_check_section` (channel_look limits) -> writes `sections.json`; `_check_idle`; paragraph count is frozen after video creation.
- `finder.run(beats, outdir)` writes `candidates.json` = `{beat_id: [candidate dicts]}` and contact sheets numbered 1..n; so id `"12.3"` = `cands["12"][2]`.
- Speech rate ~13.6 chars/s (project measurement, one voice). `diagram.validate(spec)` validates diagram JSON.

## Build (new package `studio/visual/`: `__init__.py`, `beats.py`, `plan.py`, `compile.py`)
1. `beats.py`: `Beat(id, paragraph, text, sha, tok0, n_tok, est_s)`; `split_beats(paragraph_texts, pron=None)`. Per paragraph: sentences; a beat = 1–2 sentences; a sentence with est_s < 2.5 merges with its neighbour in the same paragraph; never cross a paragraph; ids sequential 1..N in current order (persistent ids are NOT in slice 1). `sha` = sha1 of the normalised aligned tokens (pause markers/punctuation do not change it), 8 hex. If per-sentence token counts do not sum to the paragraph's, make the whole paragraph one beat. `anchor(beat, words, prev_idx)`: the first <=6 display words of the beat, extended until `find_phrase(words, phrase, after=prev_idx)` returns exactly `tok0`.
2. `plan.py`: pydantic `VisualPlan` registered as section `visual_plan` (so `docs()`/`apply_paste` work): `beats: list[Rec]`, `Rec{beat:int, sha:str, show: picture|diagram|card, queries<=3 (each <=80 chars), picks: list[str] each ^\d+\.\d+$ (<=4), diagram: dict|None (checked with diagram.validate like spec.Generated), card: {title<=60,text<=120}|None, note<=300}`; `extra=forbid`; show must match its fields; card/diagram text must pass `screen_text()` (no http/www/@/<>/control chars). Paste cap 2 MB.
3. `spec.Scene` gets `beat: Optional[int] = None` (app tag; never parse `note`).
4. `compile.py`: `compile_plan(plan, beats, words_by_paragraph, candidates, look)` -> `(scene_plan_dict, problems)`. Per beat: sha mismatch with current beats -> BLOCK (stale); beat without a record -> BLOCK; picture with no pick or pick out of range -> BLOCK; Asset built from the candidate via an explicit key list (source,id,url,page_url,title,creator,licence,credit), never from AI text; several picks -> several scenes in the beat (starts_at from evenly spaced words, each made unique with `find_phrase`, else merged away); one pick -> one scene (the existing auto-split makes extra shots); diagram -> `generated {kind:diagram, spec}`; card -> `generated text_card`. First scene of a paragraph: `starts_at=""`. Result validated with `spec.validate("scene_plan", ...)`; idempotent (same inputs -> identical dict). BLOCK problems => nothing is written.
5. `Session.beats()`, `Session.compile_visuals()`: refuse while engine/render runs; hold `self.lock`; save the previous scene_plan to `visual/scene_plan.prev.json` (atomic); write through `set_section("scene_plan", ...)`. `Session.save_candidates(dict)` writes `visual/candidates.json` and `_enq`s it.

## Tests (plain scripts `tests/test_visual_beats.py`, `tests/test_visual_compile.py`, style of tests/test_shorts.py)
- Fixture paragraph with `[pause 1.5]`, `1,000`, `$5`, `St.`, `Nîmes`, a repeated phrase, a leading `12:30`: split -> compile -> `timeline.resolve` with words built from `prepare_paragraph` -> NO "not found" warnings and each scene starts at its beat's `tok0` word.
- Stale sha blocks; missing record blocks; pick out of range blocks; wrong host / disallowed licence rejected; unknown JSON key rejected; compile twice identical; compile refused during render; `demo/demo_script.json` (6 paragraphs) end to end.

## Out of scope (do not build)
Candidate pool/demotion/evidence, grids/geometry, media import, new archives, persistent ids, packets/UI buttons, diagram engine changes, renderer changes.

## Done when
All tests pass; branch `slice1` pushed; reply to the user in <=10 lines: what exists, how to call it (3 example lines using the demo script), what is untested. Then the user runs video 1 with Claude as the AI (the visual_plan round) — that run, not more code, is the next step.
