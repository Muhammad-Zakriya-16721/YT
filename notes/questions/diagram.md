# Questions: Diagram editor (v3-11)
Asked via AskUserQuestion at session start (2026-12-07). Answers are the user's unless marked.
| # | Question | Answer | Who |
|---|---|---|---|
| Q1 | Diagram model | (a) node/link doc compiled to the element schema | USER (AskUserQuestion) |
| Q2 | Kit | (a) spec's 9 + grid as editor aid | USER (AskUserQuestion) |
| Q3 | Shared canvas code | (a) shared file (`static/editor_kit.js`) | USER skipped it and said "do as the main session said": MAIN's recommended option applied. Overrulable. |
| Q4 | "Reuse in other videos (Library)" | (a) designs in `styles/diagrams`, Library stays media-only; the button is disabled with a reason until the Styles page (session 14) exists | same as Q3 |
| Q5 | Fonts | not asked: the canvas picture is drawn by `diagram.render_frame` (Inter only, as Render). Bundled serif is not used by diagrams. | MAIN-decided, overrulable |
| Q6 | Dangling link: block Done or warn? | Done is blocked, with the reason on the button tooltip and a red chip on the link | MAIN-decided (mine), overrulable |
## Notes on Q3
Only pure helpers were moved out (escape, file URL, clip, download, fence strip, key guard, history); `card_page.js` now takes them from `window.EditorKit`. The card canvas, pointer and panel code stayed in `card_page.js` (a diagram editor needs none of it: its canvas is a server PNG). playwright_card must stay green: see the report.
