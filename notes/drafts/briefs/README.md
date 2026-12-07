# Draft briefs for build sessions 11-17 (2026-12-07)
Written by a project thread at the user's request ("draft only": no code changed, nothing started). Facts checked at `main` 754aa4d and `origin/v3-10-card` 8c9cbcb. MAIN copies a draft to the repo root as `BUILD_V3_NN_*.md` at spawn time and re-checks every VERIFIED line then.

| # | File | Depends on (corrected wave list) | Questions for the user | OSS check |
|---|---|---|---|---|
| 11 | BUILD_V3_11_DIAGRAM.md | 2, 10 (10 NOT merged yet) | 5 | yes |
| 12 | BUILD_V3_12_GIF.md | 2, 8 (+10/11 for card/diagram sources) | 5 | yes |
| 13 | BUILD_V3_13_SUBTITLES.md | 2, 8 (+10 canvas) | 8 | yes |
| 14 | BUILD_V3_14_STYLES.md | 7, 10, 11, 13 | 4 | no (not in the standing rule) |
| 15 | BUILD_V3_15_REVIEW.md | 8, 13 | 5 | yes |
| 16 | BUILD_V3_16_RENDER.md | 13, 15 | 5 | yes |
| 17 | BUILD_V3_17_PACKAGE.md | 16 | 4 | no (not in the standing rule) |

Each brief keeps sections 0-7 of briefs 09/10/11 (rule 0b verbatim, token budget, lessons) and adds 4.1 spec contract, 4.2 numbered beyond-spec list (cost S/M/L + risk + source), 4.3 edge/hostile cases, 4.4 reuse, 4.5 OSS check, 5.1 open questions (options + recommendation).

## Cross-cutting findings (VERIFIED unless marked)
1. Old brief 11 on main has two copy errors: section 1 names the report `reports/v3-08a-diagram-page.md` (section 7 says `v3-11-diagram.md`), and "(part 1 of 2)" with no split plan. Fixed in the draft.
2. Fonts: only Inter (Regular/Bold/Italic/BoldItalic) ships (`studio/fonts/`). Mockups for Subtitles (serif + Semi weight), Card and Package show a serif. Session 10 parked this as its Q1 (`notes/questions/card.md` on v3-10-card). One user answer covers 10, 11, 13, 17.
3. Shared style deletion: `SyncHub.pull_shared()` (v3-10-card) copies Drive files missing locally and never deletes, so a local delete of a shared style comes back after restart. Styles (14) must decide delete semantics with the user (tombstone recommended).
4. Flat vs nested JSON: code schemas (`spec.SubtitleStyle`, `spec.Render`) are flat; mockups V3_18/V3_20 show nested keys. Recommended: keep flat (13 Q1, 16 notes).
5. No AI API is wired anywhere; Review "AI checks" (15) and Package title options/Rewrite (17) need an engine decision (copy/paste path recommended, like Look).
6. Review comes before Render, so "watch the whole video" has no rendered file (15 Q2).
7. Making Review a real gate can lock Render/Package for already-rendered older videos (15 Q5; same pattern as the Look pre-gate rule).
8. Old Gradio tabs still serve Subtitles, Preview (render) and Package (`app.py` lines 77-140): sessions 13, 16, 17 replace them (as session 6 removed the old Voices tab).
9. Session 10 is not merged and has no report file yet; 11, 13 (canvas), 14, 17 (thumbnail) depend on it.

## Where the "suggest" items came from
The suggestion files are `notes/suggestions/*.md` (one per finished session) plus `notes/ui_ideas.md`; v3-10-card adds `notes/suggestions/card.md`. Only items for pages 11-17 were carried over:
- library_settings 3 (structured credits) -> 17; 16 (GIF hover preview) -> 12 reading list; 20 (Library kind diagram) -> 11 Q4; 21 (credits omit user media) -> 17.
- scenes 6 (low-res warning), 15 (licence check before Review) -> 15; 13 (structured credit) -> 17.
- look 10 (Styles owns rename/duplicate/delete, preambles in Styles detail) -> 14.
- prompts 10 (attach prompts.md to Package) -> 17.
- card 4 (delete/rename card styles) -> 14; 8 (thumbnail via op_png), 9 (card image credits) -> 17.
- home 3 ('Published' status) -> 17. shell 13-14 (render panel, hidden tick buttons) -> 16.
- ui_ideas A8 (render_meta.json) -> 16.
Not carried (other pages): script, voice, voices, storage, inspector, other scenes/home/shell/library items.
