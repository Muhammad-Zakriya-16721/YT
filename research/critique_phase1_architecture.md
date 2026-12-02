# Critique of phase1_plan_v1 (architecture), 2026-12-02
Checked against studio/*.py and tests. Ranked by severity. Paths are under studio-app/studio/.

## 1. Phrase anchors: wrong source text, wrong risk diagnosis
- Problem: the draft builds `starts_at` from "the first ~5 words of the beat text" (s1.4) and fears aligner words differ from script words (s4). The aligned words are not ASR output. They are `Token.display` strings from `textprep.prepare_paragraph`, built from text only (jobs.py:412-417, textprep.py:105). Raw beat text breaks on `[pause 1.5]` markers: the marker is stripped from the words, but `_norm` of the raw text still yields "pause","15". The splitter keeps the markers (splitter.py:41).
- Evidence: I ran `prepare_paragraph` on a mixed sentence. Display tokens were `19`, `BC,`, `1,000`, `$5`, `St.`. Tokens with empty `align` (`12:30`, `—`) are merged into the previous word, or dropped at paragraph start (jobs.py:415-417). `find_phrase` flattens `_norm` tokens, and `_norm` deletes non-ASCII letters ("Nîmes" becomes "nmes", timeline.py:31). That is consistent on both sides only if the phrase comes from the same display tokens.
- Also: the first scene of a paragraph ignores `starts_at` (timeline.py:122-123). If a beat is orphaned or skipped, the next compiled scene silently starts at the paragraph start. The search is "first match at or after the previous anchor" (timeline.py:124). Global uniqueness (draft) is stricter than needed. The right test is "no earlier occurrence between the previous anchor and this beat's first token".
- Fix: store `tok0` (index among aligned display words) per beat. Take display tokens from `prepare_paragraph`. Extend the phrase until it has no match between the previous anchor and tok0. If that is impossible, merge the extra shot away instead of "dropping to `_spread`" (`_spread` still creates the scene and puts it mid-way between its neighbours). With the same `tok0`, beat `t0/t1` come from the words, with no search.

## 2. Two sources of truth for scene_plan
- Problem: compile overwrites `scene_plan` through `set_section`, which replaces the whole section (session.py:146-151). Manual edits or UI pastes are lost. `scene_plan.prev.json` is a new file that nobody syncs. Staleness cannot be detected, because `ScenePlan` is `extra="forbid"` (spec.py:21) and carries no tag.
- Fix: tag each compiled scene with `note="[b012] why"`. Compile refuses, or warns and backs up `sections.json`, if untagged scenes exist. Store `compiled_sha` (hash of beats, plan records and candidates) in the plan section. `check_ready` (session.py:230) warns when it differs. Compile output must go through `_check_section` (session.py:116-136); never write `self.sections` directly.

## 3. Merge-by-beat across two sections breaks the paste model
- Problem: `set_section` is replace-only (session.py:147). `model_dump` (session.py:96) loses "explicit null". Plan and picks in separate sections can disagree (draft s4 last bullet).
- Fix: use ONE section, `visual_plan`. One record per beat holds show, queries, picks, diagram and card. A paste replaces whole beat records by id. Do the merge as a pure function inside `_check_section`, so the validated, merged model is what gets stored. Use `"clear": true` instead of null. A record can never mix an old plan with new picks. Round 2 is the same schema with picks filled in.

## 4. Persistence and Drive sync (not mentioned in the draft)
- Problem: `beats.json`, `candidates.json`, `attention.json` and the section are separate files. A crash between writes leaves ids and picks out of step. Ids must be persisted when the packet is issued; otherwise a script edit between packet and paste re-maps the AI's ids. "Never reused" needs a persisted counter. `b01` formatting breaks at 100 beats, and a 10-minute video has about 100 beats.
- Evidence: `_enq` is per file (session.py:90-93). `sheets/`, `grids/` and `search_cache.json` are regenerable but would flood SyncQueue (store.py:194) and Drive. `finder.run` already writes a different-shaped `candidates.json` (finder.py:95-96).
- Fix: beats are derived, not stored. Persist only `{next_id, [{id, para, sha, tok0}]}` inside `visual_plan` (one atomic write; ids are written when a packet is created). Use integer ids. Keep one `visual/candidates.json`: append-only `items` plus a `queries` cache. Enqueue only that file. Sheets and grids are generated on demand and never synced.

## 5. Concurrency has no guard
- Evidence: `_check_idle` covers only `open_video` (session.py:47-52). `_render_job` reads the plan twice: `timeline()` (line 287), then `fetch_images()` (line 288, plan re-read at line 200). `paths` are keyed by scene index (line 214). A compile in between mis-assigns images. `find_candidates` is a minutes-long network job. No lock, thread or cancel is defined for it; it would write into whatever `self.dir` is current.
- Fix: refuse `set_section("scene_plan")` and compile while `_rt` is alive. Make `_render_job` snapshot the plan once. Add a `_vt` thread to `_check_idle`; capture `dir` at start; allow one search at a time. Hold `self.lock` across compile's read, compute and write. Candidate writes are read-modify-write, so keep them under the same lock.

## 6. Candidate ids, assets, `own`
- Problem: 4 base32 chars is 20 bits. With 240 candidates the collision chance is about 3% per video, and worse if the cache is global. The draft's own examples (`Q91A`, `K7F2`) include `9` and `1`, which are not in the RFC 4648 base32 alphabet. A vision AI will misread the burned-in ids.
- Evidence: `Asset` is `extra="forbid"`, so a candidate dict with `thumb`, `date`, `width` fails (spec.py:22, assets.py:4). `own` is impossible: `Asset.url` must be http(s) (spec.py:114), and `fetch` refuses non-https or private hosts (assets.py:166-185). `search()` takes no `get` (assets.py:140), and test_finder.py:8 monkeypatches `assets.search` with a 3-argument lambda.
- Fix: use per-beat sequential ids `"12.3"`, assigned append-only. Compile builds `Asset` from an explicit key list (the `rights_entry` keys). Drop `own` from Phase 1. Inject `get` by adding an optional parameter to `search` and keeping the positional order.

## 7. Beat matching
- Problem: greedy Jaccard is not one-to-one or order-preserving. Duplicate sentences, a sentence split or merge, and short beats of 5 tokens or fewer all fail. `changed` beats keep their old picks, so a wrong picture compiles under a changed claim.
- Fix: normalise to `_norm` tokens with pause markers removed before hashing, so comma and pause edits are not "changes". Match in order (LCS style) within a paragraph; the paragraph count is fixed (session.py:121-123). A `changed` beat compiles as a block-level placeholder until accepted with one call that re-stamps its `sha`.

## 8. Dead or duplicated attention items (delete)
- Already enforced elsewhere: CC-BY without credit (spec.py:122), licence and source limits (session.py:130-134), diagram caption (diagram_schema.py:150 default).
- Already produced by `resolve`: long shot, repeated image and diagram cut-off (timeline.py:165-187). Do not reimplement shot density; `shot_target_s` and `auto_split` already exist (timeline.py:53-68).
- Make `attention()` a pure function: beat state plus `resolve` warnings plus about 6 new checks. Merge its block items into `check_ready`. A stored `attention.json` goes stale, and only `check_ready` blocks renders (session.py:264).

## 9. Other doc/code mismatches
- `docs()` adds diagram instructions only when `section == "scene_plan"` (spec.py:402). `_walk` cannot describe a raw `dict` spec.
- `hold`: delete it. A repeated pick plus the existing repeated-framing warning covers it (timeline.py:171-177).
- Annotation `at` is searched only inside its own scene (timeline.py:142-147), and annotated scenes are never auto-split (line 158). A beat with `shots:2` plus a cue is a single long shot.
- The generated scene excludes crop and annotations (spec.py:217).
- `diagrams/` presets already exist (siphon.json, slope.json).
- `VIDEO_SECTIONS` is dead (session.py:15).
- `split_paragraphs` is irrelevant. Use `splitter.sentences` (splitter.py:41).

## Leaner layout
- Package `studio/visual/`, 4 files.
  - `beats.py`: split, ids, matching, anchors.
  - `plan.py`: the single `VisualPlan` section, merge, `_check_section` hook.
  - `candidates.py`: store, demotion, evidence, sheets built on `finder`.
  - `compile.py`: compile and `attention()`.
- Cut from Phase 1: `grid.py`, `grids/`, `packets/` (on demand), `attention.json`, `search_cache.json`, `visual_picks`, `hold`, and the `own` pick.
- Emphasis geometry is unmeasured per the draft's own risk list, and Phase 3 supplies it by hand. Ship only `at`-phrase cues plus a coarse region enum (`left`, `right`, `top`, `bottom`, `center`).

## 10. Missing tests (plain scripts `tests/test_visual_*.py`)
- Round trip: for a fixture with `[pause]`, `1,000`, `$5`, `St.`, `Nîmes`, a repeated phrase and a leading `12:30`, compile, then `resolve` with words from `prepare_paragraph`. Assert no "not found" warnings and starts equal to the `tok0` words. demo_script.json (6 single-sentence paragraphs) exercises none of this.
- Compile idempotence: identical `model_dump` twice, and `clip_key` stable (render.py:168). Annotated clips key on absolute start (render.py:174), so timing edits invalidate them.
- Ids: survive reopen, never reused, one-to-one under duplicates, split and merge; 100+ beats.
- Failure modes: aligner failed or `subs` off (`words` empty, all anchors fall back); partial audio; channel_look narrowed after picks; manual-edit protection.
- Concurrency: compile during render is refused; a second search is refused; `open_video` during a search is refused.
- Sync and security: the `Rec` enqueue pattern from test_session.py for `visual/candidates.json`; a dropped-section reopen; archive titles containing newlines or injection text do not reach `credits_text` (package.py:41) or packets unsanitised.
