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

## USER-approved answers relayed by MAIN (2026-12-07, after the AskUserQuestion round)
1. Model (a). Conditions met: element-format diagrams open through an import path (`diagram_doc.from_elements`, pixel-identical render, ids and steps unchanged: tests for slope, siphon and the four diagram_lab recipes); compiled element ids are stable (node id -> element id, `<id>_t/_w/_h/_g/_f` for its parts).
2. Kit (a): 9 shapes + grid as editor aid, no image element.
3. Shared code (a), gate: playwright_card 102/102 x3, prompts, scenes2. Done as `static/editor_kit.js` (pure helpers only); see the report for the gate results and for what is NOT shared.
4. Library button: "Coming later: reuse in other videos", disabled, reason on the tooltip.
Additions: (i) templates (siphon, flow, slope, 4 recipes; recoloured to the Look when it has a light colour that reads) BUILT; (ii) auto-layout BUILT; (iii) beat text beside the canvas BUILT; (iv) pre-Done check BUILT (text-size limit 16 px at 480p is MY choice: overrulable, `diagram_doc.MIN_TEXT_PX_480`); (v) paste-from-AI box + Copy AI instructions BUILT; (vi) default reveal order from the beat text BUILT (applied when a starting point is loaded, button "Order by the text" any time); (vii) duplicate to next beat BUILT; (viii) Inspector sections `diagram` and `card` + Alt . in both editors BUILT.
