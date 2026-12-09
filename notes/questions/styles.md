# Questions parked by the Styles build (v3-14). Q1-Q4 of the page (thumbnails, rename, share between videos, delete) and Q5 (Edit) were answered by MAIN, USER-approved, 2026-12-09; what is parked here is only what MAIN does not answer. Irreversible / data / licence / dependency choices: not answered by MAIN, safe default built.
Each: question | options | recommendation | what it blocks | what I built meanwhile.

## Q1. Real removal ("Delete for good")
- Options: (a) never remove anything, ever (items older than 30 days just stop being listed) [BUILT]; (b) a "Delete for good" button after 30 days that removes the LOCAL backup and the record but never the Drive file; (c) also remove the Drive file.
- Recommendation: (a) now. (b) only if the user complains about clutter. Never (c) without a Drive-side trash.
- Blocks: nothing. Safe default (a) is in the code (`style_trash.live` hides after 30 days, nothing is deleted).

## Q2. Looks live straight on Drive: is moving the file into the deleted record OK?
- Fact (VERIFIED in code): `looks.py` writes `<shared>/styles/looks/<id>.json` directly (on Colab `shared` is Drive), not through the SyncQueue. The other three kinds are local first, Drive is a copy.
- What delete does for a look: (1) copy the full text to `<root>/.trash/styles/looks/`, (2) write `<shared>/styles/_deleted/looks/<id>.json` with the full text and its sha1, (3) read that record back, (4) only then remove the look file. If any step fails nothing is removed. So the Drive FILE of a look does disappear from its folder, but its full content is in the record next to it (and in the local backup).
- Options: (a) as built; (b) never unlink a look file, hide it by the record: needs `looks.list_saved` and the Look page to skip deleted bytes (edits session 7's file, more code, but "Drive copy never removed" would be literally true for looks too).
- Recommendation: (a) is enough (content is never lost); choose (b) only if "never removed" must be literal.
- Blocks: nothing.

## Q3. Does an export carry a look's hidden prompt text?
- Built: yes (a look must round-trip losslessly: export -> import on another machine). The file is the user's own data; the text is never put in any page except the detail panel and the Inspector (R13).
- Same open question as session 9's "export file includes the hidden preamble" (ORCHESTRATION 2026-12-07). Option (b): strip it from exports and say so.
- Recommendation: (a). Blocks: nothing.

## Q4. Backup zip now contains `styles/` (saved styles + deleted records)
- It did not before. Built because losing styles in a restore is data loss. Adds `shared/styles/**` and `local/styles/**` to the "Library, presets and defaults" category. Say if you would rather have its own checkbox.

## Q5. What "Edit" opens (ANSWERED: MAIN-decided, USER-approved option (a); style-only mode for the Subtitles studio and the Look page is NOT built, see suggestions 11)
- Built option (a) from my message to MAIN: card/diagram styles open the real editor in style mode when a video is open; subtitle styles and looks (no style-only editor exists) and every kind with no video open open the Inspector. If MAIN wants (c) (style-only mode in the Subtitles studio and Look page) it is a separate session.

## Q6. Cap
- 200 styles per kind (the same number card/diagram/subtitle stores and `look_api.MAX_LOOKS` already use). Raising it is a one-line change in five places; not needed yet.
