# IA v3 (design pass, 2026-12-03). Design + specification only; no app code touched.
Start: `BUILD_PLAN.md`, `RULES.md`, `TRACE.md`, `spec/section_inspector.md`, `spec/00_shell.md`, `spec/<page>.md`. Mockups: `png/V3_*.png` (1440; `_1100`, `_1920` where layout changes) from `html/` (`python3 build3.py; node shoot.js [filter] [width]`; kit from `studio-app/studio/static/vs/`). All text invented. Mockups show different moments of the same video, so counts differ between pages where steps differ (e.g. Voice 11/12 while on Voice; 12/12 after).
Process: 4 independent critiques of the IA v2 PNGs (`critique/A..D`), my redesign, 2 independent verifications (`critique/verify_AB.md`, `verify_CD.md`). Remaining PARTLY/NOT FIXED items from the verifications are listed in `OPEN.md`.
## Top 3 changes per page
- Home: one primary start path (side panel) + Continue card; labelled strips with hatched warn; GPU pill removed.
- Video home: "Next best action" with a safe combo; rows carry live chips that jump to blockers; locked steps get Preview.
- Script: editor fills the column with per-paragraph spoken-form hints; import/clean/split tools; footer says Ready not Done.
- Voice: visible Make clip / Make all / Remake stale / Listen through; takes and queue; frozen states when offline.
- Voice drawer: pause/redo/play-back, teleprompter text, checks stay pending until done.
- Scenes: master/detail with bulk actions, one drop zone, prompt column with hidden-instruction copy, custom tag select with (i).
- Subtitles: real-frame live preview, word track, highlight modes, A/B compare, JSON/Docs/AI tabs.
- Review: AI summary first, flag reasons, pinned decisions, watch-all gate.
- Render: live per-beat progress, one primary, advanced via inspector. Package: new page.
- Connection/login: reconnecting banner with disabled controls; stopped dialog with steps; login with one focal point, flat card, error and lockout states.
- Editors: card = layers + kit + animation + style save; diagram = link editing + reveal order; GIF studio new.
