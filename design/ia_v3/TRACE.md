# Traceability matrix (IA v3)
Sources: `notes/user_feedback_2026-12-03.md` (F-items) and `research/user_requirements_ledger.md` (R-items, B/C/A sections). Mock = `html/V3_*.html`. "NOT YET" lists the reason. Nothing is silently dropped.

## A. notes/user_feedback_2026-12-03.md
| Id | Item | Where in v3 (page + control) |
|---|---|---|
| F-P1 | Paste script -> Start process -> guided wizard; voices 1-by-1 or all; check; "what is next"; Next button; each step has its own selectors | Script (Start process), Voice (Make clip / Make all / Heard back), footer Next + Done/Missing, every step page |
| F-P2 | Two tab rows (global + per-video steps with checks and progress) | Shell rows 1 and 2 (`spec/00_shell.md`), counts on step tabs |
| F-P3 | Rename Script->Video; Visuals->better name | Global Home/video flow; step named **Scenes** (user-confirmed). "Video" as first tab = Home/Video home (Script remains step 1). Open: none |
| F-P4 | Steps in user's words: audio, images/GIF/videos, animations by Claude, subtitles (saved/new), review list, final, done | Voice, Scenes (media + cards/diagrams/GIF), Subtitles, Review, Render, Package |
| F-P5 | Hints/next-steps only for the opened video | Video home Hints panel; Home shows none for other videos (R14) |
| F-P6 | Switching video keeps page type; default video home; + button for new | Switcher + plus menu (`V3_09a/b`), spec `switcher_plus` |
| F-P7 | BUG: New video opened Demo 2 | Home + plus menu: New video always blank; test in `spec/home.md` |
| F-B1 | Page scrolls because sidebars long | RULES R1 (gate), shoot.js prints PAGE-SCROLL |
| F-B2 | Play button hover white on white | RULES R2, `.pbtn2` states, test |
| F-B3 | Audio play/generation animations too simple; click/hover animations | RULES motion designs 1-2, Voice (equaliser + ledger, head-and-glow) |
| F-B4 | First Make audio: blank button + JSON parse error | Connection spec: every action < 1 s, non-JSON = "not delivered" retry, warm-up state (`connection_login`, Voice tests) |
| F-B5 | Error repeats when server stopped; Connection lost; need connection manager | `V3_10a` reconnecting, `V3_10b` stopped, Saved chip popover |
| F-B6 | Visuals cards cramped prompt; upload zone shifted; chevron spins like clock hand; progress bar plain | Scenes master/detail (prompt column, one drop zone), RULES R3, motion design 3 (filling ticks) |
| F-B7 | On-screen tag dropdown default -> custom + (i) | Scenes On-screen tag select with (i), RULES R5 |
| F-B8 | Prompts must carry look + hidden AI instructions; paste place for AI prompts/JSON; per-video look first | **Look step** `V3_21` (+inspector `V3_21b`, paste-in, hidden preamble chain), prompt builder `V3_16`, Scenes prompt column, R13 |
| F-B9 | Cards/diagrams full-screen editors, custom or pasted JSON, save as style/design, own tab/functions | `V3_12a`, `V3_12b`, Styles tabs Cards/Diagrams |
| F-B10 | GIF making (whole GIF; research) | GIF studio `V3_15`; sources A/B/C of `research/login_colab_gif.md` section 4 all offered |
| F-B11 | share=True only; login page excellent, animated, props | Login `V3_11` (+ error, lockout); no server status shown before sign-in (user decision) |
| F-B12 | Video select dropdown+Open looks bad | Switcher menu with rows, no Open button |
| F-D1 | New sessions per task with notes saved | `BUILD_PLAN.md` (one brief per session) |
| F-D2 | Deep thinking, critique, AskUserQuestion, no slop | `critique/` (4 critiques, 2 verifications), RULES anti-slop |
| F-D3 | "What is next after all voices?" | Voice footer Next + combo "Make rest, then listen through"; Video home Next best action |
| F-A1 | Steps confirmed Script->Voice->Scenes->Subtitles->Review->Render->Package; **v3.1 inserts Look between Voice and Scenes (user decision 2026-12-03)**; "Scenes" name; very detailed editing, QoL, combos | Shell + every spec "QoL / COMBO" |
| F-A2 | Global tabs Home, Voices, Styles, Library (+ think: Docs, Activity, Settings) | Row 1 incl. Settings (`V3_23`) and Library (`V3_22`). **Decision: no Docs/Activity tabs**: Docs live in each inspector (`V3_17b` shows the Docs tab), Activity = bell history |
| F-A3 | From any step open detailed panel for every thing; JSON editor/paste, full docs, AI instructions (better than JSON allowed) | Section Inspector (`spec/section_inspector.md`, V3_17-20), "Advanced" in row 2 and per-group links. JSON stays; schema-generated Form is the "better than JSON" front |
| F-A4 | Subtitles full live review/editing, presets, JSON | Subtitle studio `V3_06`, `V3_06b`, `V3_18` |
| F-A5 | GIF from any clip/card/diagram via live dashboard with JSON + kits | GIF studio source picker + JSON tab; "Make GIF" in Scenes, editors, Library, Render result |
| F-A6 | New session per major task | BUILD_PLAN |
| F-A7 | IA v2 approved; strict forward, free return; hearing voices optional+warning; new design session; then pages built one by one | Shell rules; Voice footer warning; BUILD_PLAN |

## B. research/user_requirements_ledger.md
| Id | Where in v3 / status |
|---|---|
| R01 niche/channel plan | outside UI scope (notes) |
| R02 GitHub scan | outside UI |
| R03 voice = clone only | Voices page, New voice drawer (rights check) |
| R04 non-slop UI, animated sliders/toggles, real progress, no GPU pill | RULES, kit; GPU shown only in the Saved popover (v2 Home GPU pill removed) |
| R05 duration estimate visible | Script hints (~s per paragraph, ~3:40), Voice side panel, finish-time hint |
| R06 slow preview/download | not a design item; Voice test "audio served from local disk" in BUILD_PLAN session notes |
| R07 Keep-voice bug, advanced tooltips, footer links, steps default 10 | (i) help buttons, Inspector docs, steps default 10 in Voice settings |
| R08 splitter never auto-cuts | Script "Split long paragraphs" suggests only |
| R09 New Video wizard | Script step + Start process |
| R10 cancel/deselect any step later | Stop queue, Cancel render, per-paragraph options; per-paragraph deselect: Voice "Paragraph options" (NOT YET detailed; list in `voice` spec QoL) |
| R11 pronunciation lookup | Voice inspector pronunciation list, auto-lookup off by default |
| R12 years/CE/BCE spoken | Script "How it will be read" hint, normalize switch |
| R13 Whisper check, subtitle timing | Subtitles word track (amber mismatch), Review AI checks |
| R14 sub sync shift | Subtitle inspector Pacing tab: shift field (default 0, range 0-0.3) - add to schema in build session |
| R15 named subtitle presets + JSON | Subtitles studio, Styles |
| R16 pause markers | Voice inspector, Script hints |
| R17 consistent voice, no chaining | Voice inspector (seed lock) |
| R18 voice library details | Voices page, drawer checks |
| R19, R39 Colab MCP | not UI; postponed |
| R20 JSON-first, copy AI instructions, paste box | Section Inspector, Paste JSON in row 1 |
| R21 info cards instead of timing pills | Script hint column, Voice side panel; "Info" help button |
| R22 Claude does scripting+image choice | Prompt builder, Ask AI tab, Paste JSON from Claude |
| R23 2-3 images per 10 s | Scenes beat settings (duration override); schema note |
| R24 AI decides animation placement | Beat inspector, Ask AI |
| R25 zoom/highlight/box/check marks on images | Beat inspector annotations (B1: doc stale, resolve in the Scenes brief) |
| R26 JSON diagrams + import escape hatch | Diagram editor JSON + paste |
| R27 1080p/1440p, Shorts | Render quality/format; Shorts via 9:16 |
| R28 cadence | not UI |
| R29 licence-safe, log licences | Scenes Source/Licence rows, Package credits |
| R30 wikimedia contact never hard-coded | Settings page (ask again each session); never displayed |
| R31 AI label auto | Scenes Picture type -> label rule; Package checklist |
| R32 legend/disputed tag blocks until confirmed | Scenes On-screen tag; Review checks |
| R33 Flow clips, watermark test | Scenes Video AI tool in prompt builder; test clip NOT YET (not a design item) |
| R34 package | Package page (new) |
| R35 skills 02-05 | not UI; Ask AI preambles are the app side |
| R36 words-first UI; AI checks first; user checks all at end | Review step; word track in Subtitles |
| R37-R40 process | RULES / BUILD_PLAN conventions |
| Ledger (A) forgotten items | New Video wizard (Script), info cards (Script/Voice), AI label/legend (Scenes), voice-library details (Voices): all covered; skills 02-05, Colab MCP, Flow test: not UI |
| Ledger (C) preferences | short replies etc.: BUILD_PLAN briefs repeat them |

## C. Items not yet covered (honest list)
1. Docs/Activity tabs: decided against (see F-A2).
2. Library and Settings: now drawn (`V3_22`, `V3_23`); backup/export scope to confirm in session 18.
3. Per-paragraph task deselect (R10): named in spec, not drawn.
4. Look proposals "3 looks" generation logic: depends on AI; UI shown, rules in prompt-builder session.
5. Mobile/touch: not designed (user works on desktop).

## D. v3.1 additions (QoL, each justified; extras logged in `notes/ui_ideas.md`)
| Addition | Justification (user source) |
|---|---|
| "What is next" hint bar per step | F-P1 "what is next", F-D3, F-P5 (hints only for the opened video) |
| First-run guide + demo script (`V3_24`) | first-time-user findings in critiques A/B |
| Ctrl K palette drawn (`V3_25`) | `BUILD_UI3_QOL.md` C, "any QoL" request |
| Search candidates row in Scenes | critique B: media workflow hidden; fills 1920 width |
| Look test prompts, stale marking | F-B8 |
| Per-field reset, Docs tab drawn (`V3_17b`) | F-A3 "full docs for every field" |
