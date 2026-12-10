# Render step suggestions (v3-16, minimal scope, 2026-12-10)
Scope rule (MAIN addendum, USER 2026-12-10): ONLY the core path was built. Everything else is NOT BUILT, listed for next week. Format: what | why | cost (S/M/L, estimates UNVERIFIED).

## BUILT
- Render step page (`static/render_page.js/.css`, `render_ui.py`, `render_api.py`), replaces the old Preview tab for step "render": Draft/Final cards, format 16:9 / 9:16, "Before you render" list (blockers named, primary disabled with the reason), progress card (measured % from the server fraction, elapsed, ETA only from this render's own measured rate), Cancel with confirm (Esc closes it), failure card with the real error and Retry, result panel (player, version, length, size, time, Download), tab title shows % while running, leave-page warning while running.
- The scene plan is now built from the beat cards when a render starts (`Session.compile_visuals`; draft allows gaps, final does not). VERIFIED gap: the v3 Scenes step only writes the visual plan, nothing called `compile_visuals` (only the old Gradio Visuals tab did), so `check_ready` said "no scene plan yet" and no render could start.
- Unlock: "render" removed from `steps.NOT_BUILT` (now empty); a rendered file on disk makes Render done AND keeps Render + Package unlocked even if an earlier step is open (a user is never locked out of a rendered video).
- `elapsed` added to the render snapshot (shell poll + page).

## NOT BUILT (one line each)
- Per-beat segmented progress ("Beat 9 of 14", "Working: beat 9, adding subtitles"): needs `render.render` on_progress to report (beat, phase) | the mockup needs it | S.
- ETA "after 3 beats" (spec acceptance 1): now ETA appears after 6 s and 12 percent measured; real rule needs per-beat info | S.
- `render_meta.json` per output (settings/plan/words hash, finished_at, per-beat seconds) and an "out of date" chip after edits | survives restart, drives Package chip | S-M.
- Decision "no hard lock after Final" (MAIN-decided option a): nothing locks; the "out of date" chip is the part not built (needs render_meta).
- Draft resolution: kept 480p (option a needs a 2-beat timing test); the card says 480p, the mockup text "540p" is not used. Loudness default left at -14 (code), no online research round was done.
- Selected-beats range (draft-only, contiguous): no range parameter in `render()` | M.
- Fade in/out switch + `fade_in_out` schema field (option a): not added (schema + ffmpeg afade change) | S-M.
- "Burn subtitles / Normalise loudness" switches on the page: they live in the Inspector Render section (card text points there) | S.
- Log card with cache line ("9 of 14 beats unchanged, reused") and timestamped steps | S.
- Post-render QA (measured LUFS, black frames, codec check), disk-space precheck, 16:9 + 9:16 in one queue, Shorts helper (beats up to 3 min), poster frames for Package, keep last N drafts, bell on finish, "Render final, then go to Package" combo, Make GIF from this render | S-M each.
- Failing beat named + "Retry beat" (needs per-beat error from render.py) | S. "Retry" here re-runs the whole render; finished beats come from the clip cache.
- Server restart mid-render: state is memory-only, the page shows idle and the files on disk are the truth; no `.part` cleanup sweep was added (test_audit_app covers cancel leaving none) | S.
- Edge cases not tested: disk full, two tabs starting renders, 2-hour video, missing ffmpeg, 1440p 9:16, outro on draft.
- OSS check (render_oss_2026.md) and online research (render_2026.md) skipped by the minimal-scope rule.
- Old Gradio Preview tab and its hidden `btn-render-tick` / `rtick` are still in `app.py` (hidden plumbing); removing them is a cleanup | S.
