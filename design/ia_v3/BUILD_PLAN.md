# Build plan (IA v3, updated with the Look step). One NEW session per row. Sizes: S < 1 day, M 1-2, L 3+ session-hours of agent work (rough, UNVERIFIED). Briefs: write when the user approves the design; file names fixed now. Every brief repeats: branch name, read RULES.md + page spec + mock HTML/PNG, kit components only, LOOK at every screenshot, tests per item, report <= 12 lines.
| # | Session | Scope | Depends on | Risks | Size | Brief file |
|---|---|---|---|---|---|---|
| 1 | App frame + step flow (8 steps) + connection manager + login gate | shell rows 1-2, hint bar, footer, derived Done/Missing, locked/free-return, switcher, + menu, toasts/bell, Ctrl K palette, first-run guide (UI only; demo-script button disabled until session 4 wires it), Saved chip + `Studio.conn`, remove gr.Timer, `/healthz`, own login gate (`gate.py`, `login.html`, no server status before sign-in), empty-state/skeleton components | none | Gradio injection of JS/CSS, Colab iframe focus, share-link behaviour unverified | L | BUILD_V3_01_SHELL.md |
| 2 | **Section Inspector** (shared) | component, schema Form, JSON editor, Docs, Ask AI (hidden preambles), History/presets, per-field reset, 3 widths | 1 | JSON editor weight (custom, no heavy lib), schema coverage | L | BUILD_V3_02_INSPECTOR.md |
| 3 | Home + Video home | lists, labelled 8-segment strips, Continue, new blank video, hints (this video only) | 1 | derived-state function shared with footer | M | BUILD_V3_03_HOME.md |
| 4 | Script step | editor with hints, import, clean/split, Start process | 1,3 | big-paste performance | M | BUILD_V3_04_SCRIPT.md |
| 5 | Voice step (+ new voice drawer, voice schema) | rail/filters, make/queue/listen-through/takes, offline states, recording checks | 1,2,4 | first-call model load (<1 s actions), audio serving | L | BUILD_V3_05_VOICE.md |
| 6 | Voices (global) | library, test sentence, record/import flow | 5 | mic permission in Colab iframe | M | BUILD_V3_06_VOICES.md |
| 7 | **Look step** (NEW) + Looks in Styles | saved looks, AI proposes 3 (copy/paste path first), quick fields, hidden preambles, paste-in, test prompt, look inspector schema, stale marking | 2,5 | prompt quality needs real trials; AI proposal path depends on Claude workflow | M | BUILD_V3_07_LOOK.md |
| 8 | Scenes step | master/detail, bulk actions, upload/paste, search candidates, tag/label rules, beat inspector | 1,2,7 | licence logic, upload sizes | L | BUILD_V3_08_SCENES.md |
| 9 | Prompt builder | per-tool templates, hidden preamble editing, numbered bulk copy, paste-in validation | 2,7,8 | needs real trials with image/video tools | M | BUILD_V3_09_PROMPTS.md |
| 10 | Card editor | layers, kit, animation, styles | 2,8 | canvas drag/snap complexity | L | BUILD_V3_10_CARD.md |
| 11 | Diagram editor | nodes/links/kit/reveal, designs | 2,10 | edge routing | L | BUILD_V3_11_DIAGRAM.md |
| 12 | GIF studio | sources, trim, ffmpeg chain, estimate, presets, MP4 copy | 2,8 | estimate accuracy, Colab runtime | M | BUILD_V3_12_GIF.md |
| 13 | Subtitles live studio | real-frame preview, word track/timing, style/pacing, A/B, saved styles | 2,8 | renderer parity preview vs final (ASS), perf | L | BUILD_V3_13_SUBTITLES.md |
| 14 | Styles (global) | tabs subtitles/looks/cards/diagrams, thumbnails, edit hand-off | 7,10,11,13 | none major | S | BUILD_V3_14_STYLES.md |
| 15 | Review step | AI checks, approve/flag, watch-all | 8,13 | AI check content (skills) | M | BUILD_V3_15_REVIEW.md |
| 16 | Render step | draft/final, progress, advanced schema | 13,15 | progress measurement | M | BUILD_V3_16_RENDER.md |
| 17 | Package step | title/desc/chapters/credits/checklist/zip | 16 | licence data completeness | M | BUILD_V3_17_PACKAGE.md |
| 18 | Library + Settings | pages as mocked (`V3_22`, `V3_23`), prefs schema, backup/export | 1,2 | scope creep (backup) | M | BUILD_V3_18_LIBRARY_SETTINGS.md |

## Shared components and where each is built first
Shell rows (8 steps), hint bar, footer, derived state, toasts/bell, Ctrl K palette, first-run guide, empty states, skeletons, Saved chip/connection, switcher, + menu, step tabs: **1**. Section Inspector: **2**. Progress/loader motions (3 designs): **1** (kit extension), used from 5. Custom select with (i): kit + help pattern in **1**. Look swatch/palette list and hidden-preamble editor widgets: **7** (reused by 9 and 14). Canvas drag/snap: **10** (reused by 11, 13). Word track: **13**.
## Order rule
Do not start a page before sessions 1 and 2 are merged. Look (7) before Scenes (8). After each session run the page acceptance tests and the shell gate tests (R1, R2, R3, R7, R9). Real Colab check at the end of 1, 5, 13, 16.
