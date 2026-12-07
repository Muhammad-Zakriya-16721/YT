# v3-06 Voices (global page): report
Branch `v3-06-voices` (off origin/main), NOT merged. Head sha: see the last commit on the branch (given to MAIN by message). AskUserQuestion was available and used (2 questions, answered by the USER).

**Built:** Voices page (`voices_page.js/.css`, `voices_ui.py`, `voices_api.py`; the old Gradio Voices tab was removed: unreachable and it overwrote same-name voices silently). List (default first; play = ORIGINAL sample, no server call; name, Default / sample length / used in N videos, Rights and Words chips, Use for new videos, menu: rename, notes, duplicate, copy id, delete), detail panel (sample player with bars only while playing, real facts "1 clip, 0:24", rights note+date, words with Confirm/Edit and Whisper guess labelled as a guess, test sentence, A/B compare, cached clip-check chips, notes with honest Saved chip, Voice defaults -> Inspector on the channel default without a video), New voice chooser (record/import) opening session 5's drawer (reused: `Studio.voiceStep.openDrawer`), inline chooser when empty, WAV-only drop zone and drop-anywhere, search (>6 voices), keys (Up/Down, Space, Enter, N, D, Delete, /, ? overlay), health badge, Recently deleted + Undo toast. Same-name guard (server + drawer "Replace this voice?" with used-in count), rights required (server), delete = MOVE to `voices/_trash` (USER), delete-default asks who takes over, rename = display name only, first voice = default, default feeds the Script step's start voice, a video whose voice is gone says what to do (models.py), counts agree (Home sidebar, Voice step list, Voices page).
**Tests:** `test_voices_page.py` 36 checks; `playwright_voices.py` 79/79 (1100/1440/1920); `run_all` 84/84. Other suites each run once: voice 163/163, look 122/122, shell ok, inspector 163/163 (re-run after my Inspector edit), home 175/175, home_features 40/40, library_settings 179/179, library_settings2 35/35, storage 113/113, qol ok, qol_import ok, script ok, media ok, ui_a ok, fix ok, picks_bugs ok, shell3 298/298, script_step 199/200 (the known timing check "2000 paragraphs: real key presses < 50 ms", 58 ms; same as before).
**Old tests updated:** `playwright_shell.py` (dropped the "Voices" Gradio tab from the tab loop: that tab no longer exists; the page is covered by shell3 and playwright_voices); `playwright_shell3.py` R6 selector gets `#vs-layer .vsp` (the old Gradio widgets it measured are gone).
**Shared-file edits (minimum):** `shell.js` (voice count listener; removed showTab('Voices')), `home.js` (count listener), `inspector.js` (`ctx.defaults`: open Voice settings on the channel default; focus back into the panel after Apply so Esc closes it, found by my test), `inspector_api.py` (`get` for `ctx.defaults`), `app.py` (mount, CSS, allowed path `voices/`), `voice_page.js` (drawer: `openDrawer(opts)`, replace guard, `studio:voices` event), `voice_api.py` (replace guard, rights flag, shared check rows, `ready` fix when no words), `script_step_api/js` (default voice preselected), `models.py` (human message for a missing voice), `clipcheck.py` (`rows`).
**Mutation checks (unit):** same-name guard removed, rights check removed, rename changing id, delete-default without choice, compare with itself: all KILLED. Two survivors are equivalent (OS refuses rename onto a non-empty folder; `_x` folders are skipped twice). The listener-stacking bug (double play toggle) was found by the play test failing before the fix.
**Screenshots:** `studio-app/design_shots/v3-06/` (48 files, 1100/1440/1920: list, playing, chooser, replace guard, delete dialog, choose-default, trash, words guess, checks, test, compare, defaults inspector, many, broken, offline, empty). I looked at list 1100/1440/1920, test-done, compare, delete, empty, offline, replace guard; fixed: N hint contrast, 1100 row wrapping, warn chips hidden at 1100, replace block below the fold, Inspector staying open after Apply+Esc.

## Anti-slop (R8)
| Check | Result |
|---|---|
| No emoji / gradient text / glass / bounce | none; clay + dark kit tokens only |
| Motion transform/opacity only, reduced motion | yes; test: equaliser animation none under reduce |
| No fake data (waveform, minutes, "older take") | none: bars only while playing; sample = real clip length |
| Disabled controls say why (R18) | engine/words/offline/compare: tooltip + visible line |
| No native dialogs | own dialogs, Esc, focus trap, Cancel default focus |

## Feature checklist (VERIFIED = ran it)
| Row | Result |
|---|---|
| A1 edits -> file -> when -> Drive | rename/notes/default/words/delete/undo/duplicate: `voice.json` / `defaults/default_voice.json` / `voices/_trash`, atomic, at once. NOT queued: voices are written directly on Drive (`shared=ROOT` in make_app, VERIFIED in code; storage.py has no voice code). UNVERIFIED on real Drive |
| A2 kill test / half file | truncated voice.json -> voice named "damaged", others listed (VERIFIED, unit + browser). Real kill -9: atomic writes only (not run) |
| A3 honest chip | notes chip Saving/Saved/Not saved; global chip via Studio.save; disk-full message VERIFIED (unit, ENOSPC) |
| A4 two tabs / double click | delete double click = one trash (VERIFIED); delete in tab B, tab A refreshes (VERIFIED) |
| A5 reload | selected voice + notes restored (VERIFIED) |
| A6 Drive fake that fails | NOT BUILT/not applicable: no queue for voices (see suggestion 7) |
| B export/import per voice | NONE exist (no download of a voice, no zip). GAP for MAIN/user; backup.py deliberately excludes voices/ (clips). Not built |
| C Home/Video home | C1/C2/C4-C8 untouched by this page (suites home 175, features 40, shell3 298 green). C4 New video blank flow: default voice preselected only, still blank script (Script suite green) |
| C9 offline | Voices page offline: New voice, Use, menu actions disabled with a reason; play stays enabled (VERIFIED), cached list kept |
| C10 delete while a job runs | deleting a voice used by a video: allowed with count warning; opening that video later gives a human message (VERIFIED unit) |
| D keys / ? overlay / (i) + Read docs / reduced motion / R1,R6 / no native dialogs / no secrets | all VERIFIED in playwright_voices (7 help rows, enabled Read docs opens docs, no page scroll 3 widths) |

## UNTESTED on real Colab / what to check
1. Mic permission inside the Colab iframe (drawer, session 5): blocked message + import fallback. 2. Import a real 5-30 s WAV, save, play the sample from the list. 3. Real Drive: rename of a voice folder to `voices/_trash` and back (Delete, Undo, Restore). 4. Test sentence and A/B compare on the real GPU (first call loads the model: slow). 5. Whisper "Suggest" on the real checker. 6. Voices written straight to Drive: check no slowness on save. 7. Used-in count with videos that exist only on Drive (not counted).

## Questions (USER-answered) / suggestions
Asked + answered by the USER 2026-12-07: sample-length rule (docs 5-30 s), delete = move to `voices/_trash`. No MAIN-decided items besides: first voice becomes the default automatically (suggestion 1; overrulable). Notes: `notes/questions/voices.md`, `notes/suggestions/voices.md`, `notes/research/voices_2026.md`.
Known gaps: B (no per-voice export), pronunciation set not editable in Voice defaults (default scope drops it; session 5 design), Used-in counts only videos on this machine.
