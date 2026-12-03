# Open questions (max 4; recommendation first) and known gaps
1. **AI proposes 3 looks**: no API is wired. Recommended: ship the Copy-AI-instructions + Paste path first (works with any chat AI), add a direct call later.
2. **Demo script on first run**: create a real short video from a public-domain text (deletable). Recommended: yes.
3. **Backup/export all projects as zip in Settings**: recommended yes, but confirm size limits on Drive in build session 18.
4. **Look change after prompts were copied**: mark prompts stale (chips + bulk "Copy again"). Recommended: yes, never auto-regenerate.
## Decided by the user (2026-12-03)
Look is a step (placed between Voice and Scenes; reasons in `spec/00_shell.md`); no Docs/Activity tabs (Docs in inspectors, Activity = bell history); login shows no server status before sign-in.
## Known gaps (see round-2 critiques `critique/r2_*.md` and fixes in README)
Verified only in static Chromium mockups, never in Gradio/Colab. Mockups show different moments of one video, so counts differ between pages.

## v3.1 round-2 result (4 fresh critiques, 2 fresh verifications: `critique/r2_*.md`)
Fixed after round 2: hidden preamble no longer visible outside Advanced; one primary on Home, Video home, Subtitles; Voice Next disabled with reason and consistent counts; Review flag menu is its own state (`V3_07b`); compare gets Keep A/Make B; Library "6 of 96"; palette ranking; docked inspector at 1920; presets/overrides/paste-diff/unsaved prompt (`V3_26`); History tab, Reset/Diff/Undo/Redo footer in card and diagram editors; Apply disabled at 0 changes.
Still open (logged, not redrawn): switcher chip pair stays (Video home vs step, deliberate); Library thumbnails small and no grid toggle; 1100 views scroll inside columns (by rule) so some controls sit below the fold; Look/prompt-builder each show one clay primary plus footer Next; GIF preview frame and offline-Inspector/loading states not drawn; login has 4 props (rule R8 asks for fewer; user approved the base) and lockout button dims to .5; Voice shows 11/12 while later pages show 12/12 (different moments of the video).
