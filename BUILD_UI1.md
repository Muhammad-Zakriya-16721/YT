# BUILD BRIEF — UI Stage A (FINAL scope; supersedes the earlier version). Planning decided 2026-12-02; read this + CLAUDE.md first.
Goal: video 1 can be made entirely through buttons in the existing Gradio app (Visuals tab). Details of every control are in `research/stage_a_spec.md` (sections cited below); the adversarial review is `research/stage_a_critique.md`. This brief = the cut of that spec that ships now. Branch `ui-a`; push it; never push main. Desktop-first, same dark look, no redesign, no new tabs (tab names stay as in the code; the Words tab arrives with Stage B).

## Session rules (user is token-limited and tired of scope creep)
Short replies. No subagents, no research, nothing outside this list (extra ideas -> append one line to `notes/ui_ideas.md`, create it if missing). Single test files while developing; `python3 tests/run_all.py` once at the end. If a commit is blocked by the permission classifier, stop and report. Never commit settings.json or any email. Final report <=10 lines + the acceptance block below.

## Backend prerequisites (small, do first, each with a test)
1. `compile_plan` problems carry the beat id: `(level, text)` -> `(level, text, beat_or_None)`; update callers/tests. The UI derives "blocked" from `compile_plan`, no second implementation.
2. `parse_paste`: when `default_section` is given for the Plan box, reject an envelope whose `section` differs ("this box takes visual_plan; that looks like scene_plan") — new check, spec.py ~341.
3. `assets.search`/`finder.find` return structured per-source status (`ok | rate_limited | failed` + short text) instead of text matching; call `finder.find` + `contact_sheet` directly in the job (not `finder.run`, which writes a stray `sheets/candidates.json`).
4. Search runs as a background job on the Session: `start_search()`, `search_state()` (running/done/cancelled/failed, per-beat progress, per-source status), `cancel_search()`. Capture `self.dir` at start; `_check_idle`/`open_video`/compile/set_section("scene_plan") refuse while it runs. Cancel is checked between beats AND inside `net.Client` waits (pass a cancel callable; no 3x60 s blind sleeps). Candidates are written only via `atomic_write_json` under `self.lock`. Partial results are kept on cancel.
5. `search_meta.json` (written at search end: time, sources, per-beat sha) so the UI can say "search is stale" when a beat's sha changed. Tiny.
6. `compile_visuals(allow_gaps=False)`: with `allow_gaps=True` a picture beat without a pick becomes a scene with no asset (the existing flagged placeholder) plus a warn; strict stays the default and is the only mode a Final render accepts (check_ready blocks Final if placeholders remain).
7. Pick-time checks (pure functions, warn level): candidate smaller than 80% of the output width (use candidate width/height), the same image picked for two beats, CC-BY credit preview lines for the compiled plan.

## UI (Visuals tab = left column of 5 step cards, each with word+glyph chip; right = active step) — spec sections in brackets
1. BEATS [2.4, 2.9]: table (beat, paragraph, est time, text), "Problems only" filter, Copy plan packet [4]. Packet = `spec.docs("visual_plan")` (NOT `Session.docs`, it would repeat the beats table) + beats table fenced as data + allowed sources + wikimedia contact "set/missing". Banner on step 3 if contact is missing.
2. PLAN [2.7, 5, 7]: paste box + Apply (Ctrl+Enter), per-beat error mapping (validation errors give list positions: map to beat numbers), Undo last apply (depth 1: keep `visual_plan.prev.json` like `scene_plan.prev.json`), Download/Copy current JSON.
3. SEARCH [6]: Search / Cancel buttons, progress "beat n of N", per-source status, stale-search note, REUSE the existing 1 s `gr.Timer` (app.py ~166) for polling and re-arm it on `demo.load` (reload must show a running job). Re-search of a beat that already has picks: clear its picks first, with a confirm click.
4. PICKS [2.5, 2.3]: contact-sheet viewer (Prev/Next beat, candidate table with id, title, creator, date, licence, size, source link), picks table with states (ok / needs pick / needs search / stale / blocked), Copy picks packet (candidate text inside an UNTRUSTED DATA block, sanitised; beats text fenced as data too), the pick-time warnings from prerequisite 7.
5. COMPILE [2.8]: Compile button + "Draft: allow gaps" switch (prereq 6), problems table (block red / warn amber + next action text from the error catalogue [5]), credits preview, Show timeline (existing), Restore previous scene plan.
6. Script-tab checklist (info card, ticks derived from state only: no mtime logic, no stored ticks) and the Visuals Info card (set/missing, counts; no GPU/timing pills).
7. Error banner + copy-with-fallback helper (`ui_text.py`) replacing string errors on this tab.
Keyboard: only Ctrl+Enter (apply/compile) and Esc (close card); every action also has a plain button. No roving tabindex yet.

## Deferred to Stage A2 (do NOT build now): sort by header, text search, zoom 100%, rebuild sheets, per-beat raw JSON/copy record, 10-step history, Reset step buttons, Next-problem key, style kit, visual_defaults preset, key map beyond the two keys, partial-search resume.

## Tests
Handler tests with a fake Session (no browser): packets (fence, sanitising, no duplicated beats table), error mapping to beat numbers, wrong-section rejection, job lifecycle with a fake slow finder (progress, cancel mid-run, busy refusal of compile/open_video, reload shows running), allow_gaps behaviour + Final blocked, pick warnings, `smoke_app.py` passes. One Playwright pass at 1440x900 screenshots of the 5 steps (looked at, overflow fixed). Clipboard-denied case uses the fallback.

## Acceptance block (paste at the end of your report)
`git log --oneline` of the branch; the `run_all.py` summary line; list of files changed; each prerequisite 1-7 done/not done; what is untested (real Colab, real search latency, screen reader).
