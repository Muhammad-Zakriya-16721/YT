# Package step: suggestions (v3-17, minimal-scope build). BUILT / NOT BUILT, one line each. Cost S/M/L and risk are estimates (UNVERIFIED).

## From the brief section 4.2
1. Chapter builder merges paragraphs shorter than 10 s; fewer than 3 possible -> none (the page says so) - BUILT (`package_api.build_chapters`, unit-tested).
2. Structured credit fields (author, title, url, licence) on media entries - NOT BUILT. Why: touches the media registry shared with Scenes. Package already reads the Library `credit` dict (licence/author/title/url) through `Session.credit_entries`. Cost S-M.
3. Card image-layer credits via `cards.media_ids` - NOT BUILT (card editor branch v3-10 is not in main when this was written; credits of pictures inside cards are missing from the list). Cost S.
4. Thumbnail via `card_api.op_png` at the YouTube size + small-size legibility preview - NOT BUILT. Cost S. The zip has no thumbnail yet.
5. Zip manifest with thumbnail.png, vtt, titles.txt, prompts.md - PARTLY: the zip has title, description, chapters, tags, rights_sheet.json, subtitles.srt and the video (a draft is named video_DRAFT.mp4). NOT BUILT: thumbnail, vtt, prompts.md.
6. Shorts package for a 9:16 render - NOT BUILT. Cost S-M.
7. "Published" status + video URL saved on the project, shown on Home - NOT BUILT. Cost S-M.
8. Description preview of what shows above "more" and a length meter including credits - PARTLY BUILT: the length meter "n / 5,000 with credits" and the full preview. NOT BUILT: the "above more" cut line.
9. Credit lint: CC BY needs author + title + link; CC BY-SA never - NOT BUILT here (Review already has the CC BY completeness check, `review_core`). Package only blocks Done on a MISSING licence. Cost S.
10. Pinned-comment draft with sources - NOT BUILT. Cost S.
11. Export the package as Markdown for the skills/ pipeline docs - NOT BUILT. Cost S.

## Spec items not built (user said minimal)
- "5 title options" - NOT BUILT. The decision was (a) copy instructions + paste a chat AI's JSON; BUILT: "Copy instructions" and "Apply answer" (uses the existing `package` section paste). The title-options list itself is not built (the package section holds ONE title). Cost M (needs a schema change: `titles: list`).
- "Rewrite" button on the description - NOT BUILT (same engine decision). Cost S once titles exist.
- Keys: Ctrl C on text blocks - NOT BUILT; Alt Right = Mark done - BUILT.
- "COMBO Fill everything from script" - BUILT as the Fill from script button (title, description, chapters; no AI).
- Thumbnail pick/edit - NOT BUILT (see 4).
- Package advanced (Inspector section `package`: title rules, description template, chapter style, credit format) - NOT BUILT; the Inspector's Advanced button on Package still says it is coming later. Cost M.
- Real copy-to-clipboard check inside the Colab iframe - UNTESTED (see report).
- Reset of ticks covers AI media and credits only (sig). Voice and label changes are not covered (no stable signal exists yet). Cost S.
- Done also reads the stored tick state when the video is closed (Home rows). If the credits changed while the video was closed, the reset happens the next time the video is opened. Cost S.
- Old hidden Gradio "Package" tab (`app.py`, JSON + Build text) is no longer reachable; the code is still there. Remove it with the old Preview/Visuals tabs once Render lands. Cost S.
- Per-field ARIA live announcements for save errors beyond role=alert - NOT BUILT.
- Multi-size (1100/1920) screenshots and the mutation checks of the full gate - NOT BUILT (user asked for minimal tests; 1440 only).
- Chapter titles are the first 7 words of each paragraph: a chat AI or the user will write better ones. A title-case / keyword pass is NOT BUILT.
- A 2 GB final: the zip streams from disk (`zipfile.write`), never into memory - not load-tested.
