# Build plan (IA v3). One NEW session per row. Sizes: S < 1 day, M 1-2, L 3+ session-hours of agent work (rough, UNVERIFIED). Briefs: write when the user approves the design; file names are fixed now. Every brief repeats: branch name, read RULES.md + the page spec + mock HTML/PNG, kit components only, LOOK at every screenshot, tests per item, report <= 12 lines.
| # | Session | Scope | Depends on | Risks | Size | Brief file |
|---|---|---|---|---|---|---|
| 1 | App frame + step flow + connection manager + login gate | shell rows 1-2, footer, derived Done/Missing, locked/free-return rules, switcher, + menu, toasts/bell, Ctrl K palette, Saved chip + `Studio.conn`, remove gr.Timer, `/healthz`, own login gate (`gate.py`, `login.html`), empty-state and skeleton components | none | Gradio injection of JS/CSS (`head`/`js`), Colab iframe focus, share-link behaviour unverified | L | `BUILD_V3_01_SHELL.md` |
| 2 | **Section Inspector** (shared) | component, schema-driven Form, JSON editor, Docs, Ask AI (hidden preambles), History/presets, 3 widths; wired to 1 demo schema | 1 | JSON editor weight (no heavy lib: custom textarea overlay), schema coverage | L | `BUILD_V3_02_INSPECTOR.md` |
| 3 | Home + Video home | lists, strips, Continue, new blank video, hints (this video only) | 1 | derived-state function shared with footer | M | `BUILD_V3_03_HOME.md` |
| 4 | Script step | editor with hints, import, clean/split, Start process | 1,3 | big-paste performance | M | `BUILD_V3_04_SCRIPT.md` |
| 5 | Voice step (+ new voice drawer, voice inspector schema) | rail/filters, make/queue/listen-through/takes, offline states, library selector | 1,2,4 | first-call model load (<1 s actions), audio serving | L | `BUILD_V3_05_VOICE.md` |
| 6 | Voices (global) | library, test sentence, record/import flow | 5 | mic permission in Colab iframe | M | `BUILD_V3_06_VOICES.md` |
| 7 | Scenes step | master/detail, bulk actions, upload/paste, search, tag/label rules, beat inspector | 1,2,5 | licence logic, upload sizes | L | `BUILD_V3_07_SCENES.md` |
| 8 | Prompt builder + Looks | look choice (3 proposals), per-tool templates, hidden preambles, paste-in validation | 2,7 | prompt quality needs real trials | M | `BUILD_V3_08_PROMPTS.md` |
| 9 | Card editor | layers, kit, animation, styles | 2,7 | canvas drag/snap complexity | L | `BUILD_V3_09_CARD.md` |
| 10 | Diagram editor | nodes/links/kit/reveal, designs | 2,9 | edge routing | L | `BUILD_V3_10_DIAGRAM.md` |
| 11 | GIF studio | sources, trim, ffmpeg chain, estimate, presets, MP4 copy | 2,7 | estimate accuracy, runtime on Colab | M | `BUILD_V3_11_GIF.md` |
| 12 | Subtitles live studio | real-frame preview, word track/timing, style/pacing, A/B, saved styles | 2,7 | renderer parity preview vs final (ASS), perf | L | `BUILD_V3_12_SUBTITLES.md` |
| 13 | Styles (global) | tabs, thumbnails, edit hand-off | 9,10,12 | none major | S | `BUILD_V3_13_STYLES.md` |
| 14 | Review step | AI checks, approve/flag, watch-all | 7,12 | AI check content (skills) | M | `BUILD_V3_14_REVIEW.md` |
| 15 | Render step | draft/final, progress, advanced schema | 12,14 | progress measurement | M | `BUILD_V3_15_RENDER.md` |
| 16 | Package step | title/desc/chapters/credits/checklist/zip | 15 | licence data completeness | M | `BUILD_V3_16_PACKAGE.md` |
| 17 | Library + Settings (+ Docs/Activity if approved) | needs a design pass first | all | scope creep | M | `BUILD_V3_17_LIBRARY_SETTINGS.md` |

## Shared components and where each is built first
Shell rows, footer, derived state, toasts/bell, palette, empty states, skeletons, Saved chip/connection: **1**. Section Inspector: **2**. Video switcher and + menu: **1**. Step tabs: **1**. Progress/loader motions (3 designs): **1** (kit extension) and used from 5. Custom select with (i): kit (exists) + help pattern in **1**. Word track and canvas drag (shared by 9, 10, 12): first built in **9** (canvas) and **12** (word track).
## Order rule
Do not start a page before sessions 1 and 2 are merged. After each build session run the page's acceptance tests and the shell gate tests (R1, R2, R3, R7, R9). Real Colab check at the end of 1, 5, 12, 15.
