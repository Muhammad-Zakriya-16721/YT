# Stage A spec: adversarial critique (2026-12-02)
Verdict: spec facts are mostly right; the problem is size. It is 11 increments, ~25 NEW backend pieces, a style kit and key map, against BUILD_UI1.md's 5 cards + checklist + tests and "no new features". Ship increments 1-9 slimmed (below); defer the rest.

## 1. Wrong or missing claims about existing code
- s6 "cancel <= ~15 s": `net.py:44-65` holds `self._lock` across retry sleeps (up to 3 x 60 s, `MAX_RETRY_WAIT`) and one beat is 1-3 queries x up to 4 sources + 12 thumbnails (`finder.py:25-27,95`). Cancel latency on a 429 is minutes. Fix: pass a `cancel` check into `Client` sleeps, or say "up to ~3 min".
- s6 "Idle timer cost: none": `app.py:166` already has an always-active `gr.Timer(1.0)` with two tick handlers (`:222`, `:303`). The search poll can reuse it; a second timer is unneeded.
- s6 "one shared `net.Client`" plus "finder.run per beat": `finder.run` (`finder.py:89-97`) also writes `<sheets>/candidates.json` per call, overwriting with that call's subset. A second, stale candidates file appears in `visual/sheets/`. Harmless but confusing; call `find`+`contact_sheet` directly. Also `HostStopped` is permanent for that Client (`net.py:44`): one Client for 14 beats kills a source for the rest of the run (intended, but UI must say "for the rest of this search").
- s0.3: `assets.search` status is `"ok"` or `f"{type(e).__name__}: {e}"[:200]` (`assets.py:153-155`) and `finder.find` keeps only the first non-ok per source (`finder.py:25-27`). Per-source state is cheap to return structured, but "rate limited" is a text guess until then.
- s2.6 `search_visuals(beats=[3])`: signature has no `beats` arg (`session.py:195`); `search_plan` (`search.py:27-28`) filters "no picks + sha match" itself, so re-search needs an override, not just a list.
- s2.12 item 7: checklist compares draft mtime with `sections.json`; every subtitle/package edit touches `sections.json` (`session.py:97-99`) and Drive restore resets mtimes. "Draft out of date" will be wrong often. Use only `render_state`+file exists, or drop 7-8 from "out of date".
- s2.3 `blocked` re-implements `compile_plan` checks (`compile.py:183-200`). Reuse it: call `compile_plan` once, but its problems are `(level, text)` with no beat field (`compile.py:164`), so the UI would parse text. Smallest fix: add a beat id to the tuple (one-line change, tests exist).
- s7 "visual_plan only here" and s5 "Wrong section" are NEW logic: `parse_paste` lets an envelope's own `section` win over `default_section` (`spec.py:341-343`), so a scene_plan envelope pasted into the plan box is applied as scene_plan today.
- Missing risk: `open_video`/`_check_idle` (`session.py:49-54`) ignore a search thread; opening another video mid-search switches `self.dir` under the job. Capture dir at job start and make `_check_idle` know the job.
- Beat sha changes only when spoken words change (`beats.py:80`), not on punctuation; beat ids renumber on inserted sentences, so "12.3" picks silently shift (s0.10 covers candidates, not picks). Keep "stale" wording honest.
- Brief says "6 steps" but lists 9 (spec resolves it; ok). Brief says branch `ui1`, CLAUDE.md status says `slice1`: confirm.

## 2. Ledger gaps
- R21 (info cards, no pills): spec obeys. But s2.3 per-step chips are always-visible status; keep them word+glyph and few (R21, R04 "no green dot"). Brief mandates chips; fine, no GPU/timing chips.
- R05 (estimate shown in app): spec shows "~1:24 estimated" in step 1: good.
- R10 (late-binding cancel): search Cancel covers it; per-paragraph deselect not in A: correct.
- R25/B1 (annotations) is a stale-doc conflict not addressed; spec says stage C. Add one line to notes.
- R20: JSON-first holds (Undo/Reset/Download are extras, not blockers).
- R30: s8.2 plan packet prints "ALLOWED SOURCES"; ok. Info "set/missing" only: good.
- R35 (skills 02-05 missing) is the user's stated main goal; Stage A should end by writing `skills/02-visual-plan.md` from the packet text. Omitted.
- R18, R06, R07: not Stage A; fine.

## 3. Over-scope: must / should / later
| Feature | Tag |
|---|---|
| 5 cards + chips (word+glyph), beats table, Copy plan packet (2.9.1, 2.4 minus sort) | must |
| Plan paste/Apply with per-beat error mapping (0.6, 5) | must |
| Search job: progress, Cancel, per-source status, partial save (6) | must |
| Contact sheet viewer: Prev/Next, candidate table (2.5) | must |
| Picks table w/ states (2.3 subset: missing/stale/needs search/needs pick/blocked/ok), Copy picks packet | must |
| Compile + problems table + Show timeline | must |
| Checklist (9 ticks, items 7-9 simple) and Info card (2.8) | must (brief) |
| Error banner + `ui_text.py`, copy-with-fallback (2.1) | should |
| `search_meta.json` + "stale search" | should |
| Undo last apply (depth 1 = existing `scene_plan.prev.json`) | should |
| Filter "Problems", Download JSON | should |
| Sort by header, text search, Zoom 100%, Rebuild sheets, per-beat Show raw JSON/Copy record, history depth 10, Reset step x4, Restore prev button, Next-problem key | later |
| Style kit (s8, increments 10-11), `visual_defaults` preset, key map beyond `Ctrl+Enter`/`Esc`, S1-S9 suggestions | later |
Cutting the "later" rows removes ~8 NEW backend methods and about half of the test plan. The user said "tired of scope creep": the style kit, which is a user request, still waits until video 1 round 1 so its profile is measured from real data.

## 4. Gradio 6 / runtime risks and cheap tests
| Risk | Test |
|---|---|
| Thread + `Session.lock` (RLock): job merges candidates under lock while `compile_visuals` holds it (`session.py:224`); compile mid-search reads half-written state | unit: start job with fake slow finder, call compile: expect "busy" error; write `candidates.json` only via `atomic_write_json` under lock |
| Reload mid-job: new page = new Gradio session, job lives in `Session` | Playwright: start fake job, reload, panel shows running; `demo.load` must re-activate the timer (timer state is per page, not server) |
| Timer re-render flicker/closing open widgets (Code box focus, Dataframe selection reset on each tick) | return `gr.update()` when unchanged (the pattern at `app.py:300`); test tick returns no-ops when state same |
| Queue: default concurrency 1 per handler; a blocking handler is fine, but a 20 s Compile click queues behind another Compile | smoke: two rapid clicks, second must show "busy" not hang |
| Colab proxy buffering/idle timeouts for long events: threads avoid this; polling only | real Colab run (untested; say so) |
| Clipboard blocked in iframe | Playwright with permission denied (spec has it) |
| `gr.Code` Ctrl+Enter / `Alt+n` collide with Monaco/CodeMirror and browser (Alt+1..5 switch tabs in some Chromium/Linux setups) | manual keypress check in Playwright |
| Dataframe `SelectData` index shifts with sorting | drop client sort (spec already does) |

## 5. Style kit
Unsound: (a) "measured stats" from `S.timeline()` requires voice done; the spec's estimate fallback yields numbers the user may treat as measured. (b) Stats like "2.9 shots per 10 s" do not exist anywhere in the repo to compare; "target" has no pass/fail, so the kit cannot be tested for being good, only for arithmetic. (c) The profile text is injected into AI prompts: it steers pacing from one video (n=1). (d) "voice pause settings keys: verify" and `diagram_theme`/`title_card_style` stored as null are placeholders: unmeasurable. (e) Kit applied to a new video duplicates `channel_look`/`subtitle_style` presets that already exist (`store.save_preset`, `PRESETABLE`, `spec.py:301`), so most of the kit = three existing presets plus text. Recommend: defer; if built, save only the existing three presets under one name + measured line with `basis`, no schema/versioning.

## 6. Accessibility/keyboard
- Single-key shortcuts (`[ ] N F Z C ?`) are gated to focus, with button twins: fine (2.1.4). But `Esc` in Gradio modals/Code editors and `Ctrl+Enter` in the CodeMirror box collide; verify before promising. Alt+digit conflicts with browser tab switching on Linux/Firefox.
- Roving-tabindex up/down on step cards is custom JS inside a Gradio iframe: highest-effort a11y item; ship plain buttons/radio first.
- The `role=status` single line must be inside the page DOM, not a Gradio toast (Gradio's own toasts are not announced consistently). Good as written.
- Contrast 4.5:1 check as a script: cheap, keep.

## 7. Top 10 changes
1. Cut to the must/should rows; move style kit, key map, Reset/history/sort/zoom to a later stage.
2. Fix cancel claim; thread cancel into `net.Client` sleeps or document minutes.
3. Make `_check_idle` and `open_video` aware of the search job; freeze `dir` at job start.
4. Reuse the existing 1 s timer; re-arm on `demo.load` for reload.
5. Add a beat field to `compile_plan` problems; derive `blocked` from it instead of a second implementation.
6. Return structured per-source status from `assets.search`/`finder.find` (3-line change) instead of text matching.
7. Reject non-`visual_plan` envelopes in the plan box (NEW check, `spec.py:341`).
8. Drop the mtime-based "draft out of date" ticks.
9. Replace undo history with the existing `.prev` file plus one `visual_plan.prev.json`.
10. Add the missing deliverable: `skills/02-visual-plan.md` generated from the packet, which is the user's real goal (R35).

Not checked: actual Gradio 6.32 behavior of `gr.Timer` activation on reload and Alt-key conflicts (no browser run); real search latency.
