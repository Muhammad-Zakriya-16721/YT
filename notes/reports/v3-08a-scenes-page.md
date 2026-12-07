# Report v3-08a-scenes-page (part 1 of 2). Branch `v3-08a-scenes-page`, NOT merged, no PR. VERIFIED = ran it; UNVERIFIED = needs real Colab.
`AskUserQuestion` was available; 3 questions, answers were decided by MAIN while the USER was away (MAIN-decided, NOT user-approved; user to confirm). Notes: notes/questions/scenes.md.
1. BUILT: Scenes page (`scenes_page.js/.css`, `scenes_ui.py`, `scenes_api.py`, 8 docs pages `docs/scenes-*.md`; minimum edits in `shell.js`, `app.py`). Beat list (tick strip, tweened "n / N ready" + "N need media, M blocked", filters with counts, Next beat J, thumbnails), centre (beat, state line with the exact fix button, bulk row, ONE drop zone with progress ring + error/Retry, Choose file, From Library picker, Fit/Start, Remove), tag + picture type (custom selects with (i)), Source/Licence/credit rows, read-only prompt view (visible parts only, hatched hidden block), search area. Keys J/K, Shift J, T, Ctrl V, 1-4. Replace-or-keep-both dialog, duplicate "Use existing", Undo toasts (old file kept until the toast ends), "Still fits", older-video banner (`banner_done`), last beat + filter remembered. Frame/footer counters refresh at once (one derivation: `steps.facts_open`).
   DISABLED with reasons (search on hold / next part / later session): Search tab, Search again, candidates, bulk search, Copy prompts, Upload many, Make card/diagram/GIF, Prompt builder, Copy prompt, Variants, override, Video AI tab, Beat settings.
   Render word: `CLAIM_TAGS`/`CLAIMS` were single constants -> now "Reconstruction" everywhere (stored value `speculation`).
2. TESTS (sequential, gradio 6.32): new `test_scenes_api.py` OK; new `playwright_scenes.py` 81/81, 0 console errors. `run_all` 84/85: `test_fix_7_notebooks` fails identically on origin/main (notebook content; not touched). Browser suites: shell3 298, home 175, inspector 163, home_features 40, library_settings 179+35, qol 80, qol_import 9, script 62, voices 79, look 122, script_step 200, media/picks_bugs/ui_a/fix/shell ok; storage 112/114 and voice 162/163 in the chain, both 114/114 and 163/163 when re-run alone (timing flakes, known).
   UPDATED: `tests/shell_compat.py` (`legacy_scenes`: older suites media/picks_bugs/ui_a/fix/shell/shell3/home reach the legacy Visuals tab by switching `Studio.scenesStep` off, same as the voice step).
3. MUTATIONS killed: no question on replace; replace deletes at once; None on realistic AI sets no 'no label'; ready count drops WARN; duplicate check off; claim tag clears realistic AI label; paste "no image" message off. SURVIVED: removing my own offline-disable (the frame disables server buttons itself, R11 still holds).
4. SCREENSHOTS `studio-app/design_shots/v3-08/` (empty, blocked, replace dialog, library, all ready, stale, upload error, offline, reduced motion, not saved at 1100/1440/1920 where taken). Defects found by looking and fixed: id/class prefix collision with the Script page, stray "(Adjust)" wording, duplicate select labels, clipped Next button, wrong tab thumb, low-contrast disabled primary, state line layout.
5. ANTI-SLOP: 1 no gradient OK; 2 no blur OK; 3 kit icons OK; 4 rows differ, no card grid OK; 5 not centred OK; 6 none OK; 7 kit type OK; 8 hover colour, press .965 OK; 9 motion = tick fill, count tween, ring only OK; 10 no spinner-only waits (verb + bytes) OK; 11 glyph + word OK; 12 no native popups, focus ring tested OK.
## Checklist A-D
| Item | Status | Evidence |
|---|---|---|
| A1 edit -> file -> when -> Drive | VERIFIED | media files/`media.json`/`visual_plan` via Session (atomic, `_enq`); `scenes_ui.json` (last beat, filter) atomic + `_enq`; no new data kinds |
| A2 kill-test | UNVERIFIED | no kill -9 run for scenes_ui.json (same atomic helper) |
| A3 Saved chip honest | VERIFIED | disk full -> "Not saved: ..."; a refused file also shows Not saved (wording: suggestion) |
| A4 two tabs / double click | VERIFIED | tab B file shows in tab A; one upload at a time |
| A5 F5 | VERIFIED | same beat + filter |
| A6 fake Drive | UNVERIFIED | enqueue only |
| B export/import | NOT BUILT | no export added; media in manifest/zip as before |
| C Home/Video home | VERIFIED | counts = steps.derive (1/8, 8/8) in frame, footer; home 175, shell3 298 green |
| D keys, (i)+docs, R1 R6 R7 R9 R10 R12 R18 R20, no native dialogs | VERIFIED | playwright_scenes; C/U/S keys = part 2 |
| D contrast / screen reader | UNVERIFIED | labels/roles present, no tool run |
| D no secrets | VERIFIED | no contact/user email read or printed |
## UNVERIFIED on real Colab (USER): 1. Ctrl V image paste inside the Colab iframe (paste event; research notes/research/scenes_2026.md). 2. Big upload (hundreds of MB) through the tunnel + progress ring. 3. Drive copy of media after replace/undo. 4. Thumbnail speed with many beats. 5. Gradio default upload limit unset (not found in docs).
## Remains / for others: part 2 (08b): prompt copy, variants, override, upload-many, card/diagram drawers, Inspector/palette. Unused media left when a toast never ends (suggestion 17). Render word now Reconstruction: session 16 should know. Suggestions: notes/suggestions/scenes.md.
