# Verify C+D against v3 PNGs (judged only from what is visible)
Verdicts: FIXED / PARTLY / NOT FIXED. Tab/hover/animation states are not visible in stills.

## C [high] findings
- C6.1 Subtitles word track: PARTLY. V3_06 has word chips (steep/wear), key hints (Alt nudge 10 ms) and a beat strip. The strip is 10 empty dark blocks with no waveform, no word widths and no drag handles, so retiming is not shown.
- C6.2 Real frame, draggable: PARTLY. The subtitle now has handles, dashed safe area and a "drag on the picture" hint. The top third of the frame is still a flat brown block over a dark arch placeholder.
- C6.3 Missing controls: PARTLY. Added weight, 5 highlight modes, custom colour, max lines/chars, fade, and Pacing/JSON/Docs/Ask AI tabs. No box colour/opacity/padding, outline or letter-spacing on the Style tab. The Pacing tab is not shown.
- C6.4 JSON/docs/AI for subtitles: FIXED. The tab row (Style, Pacing, JSON, Docs, Ask AI) is in V3_06. V3_18 shows JSON with line numbers and docs under each field.
- C6.5 A/B compare: FIXED. V3_06b splits the frame into "A Warm serif" and "B Clean white" with the same text. There is no visible "Make B the choice" button.
- C7.1 AI checks first: FIXED. V3_07 top-left card "AI checks ran first ... 2 notes, 0 blockers, Re-run", filter chips, AI notes on rows, and an AI note card under the preview.
- C7.2 Human final pass: PARTLY. Only a "Watch the whole video once - Watch" row in BEFORE RENDER. There is no watch-through step or flag markers.
- C7.3 Approve cut off: FIXED. "Approve beat A" and "Flag... F" are at the top right, above the fold.
- C7.4 Flag workflow: PARTLY. The reason list is open (Wrong picture, Licence, Label, Timing, Subtitle text, Other) and the row shows "Flag: wrong picture". The title says "add a note" but no note field is visible.
- C8.1 Render progress: FIXED. V3_08 "DRAFT RENDER RUNNING Beat 9 of 14 64%", 14 segments, elapsed 1:12, about 0:40 left, "Working: beat 9, adding subtitles", Cancel.
- C8.2 Advanced settings: PARTLY. "Common advanced options" has 3 toggles, plus a "Render advanced (all options)" button. The full list is not shown; V3_20 shows only the History tab.
- C8.3 Two primaries: FIXED. No orange Render button while running, "Next: Package" is disabled with the reason "Next opens when a draft exists".
- Package gap: FIXED. V3_14 has title with 5 options, description, chapters, thumbnail, credits, 3/5 AI checklist, files and "Download zip". It is still missing a YouTube-card preview, tags and a language field.

## D [high] findings
- D10a.1 Paused actions look paused: PARTLY. Make clip and "Make all..." are dimmed, but "Next: Scenes" is full orange and the footer still says "Nothing blocks you".
- D10a.2 Job state while offline: NOT FIXED. V3_10a still shows the "Remaking 0:07" bar, "1 remaking, about 20 s" with a ring, queue "Para 7 remaking 0:07" and a "remaking" chip, all while the banner says the server did not answer.
- D10b.1 Usable or not: PARTLY. V3_10b modal says "You can read everything here, but nothing can run". Next: Scenes behind the scrim still looks live.
- D10b.2 Copy button feedback: NOT FIXED. "Copy these steps" is the same static button. There is no copied state and no source for the notebook URL.
- D11.1 Login composition: FIXED. One axis: centred card, ring behind it, aqueduct along the bottom, gear top right. The card has no shadow now.
- D12a.1 Card editor "fully custom": PARTLY. Kit icons, a layers list with eye toggles and Add layer, align, Custom colour, drag hint. No position/rotation fields, no font weight or tracking, and only 3 swatches.
- D12a.2 Style vs card: FIXED. Buttons are "Update style 'Engraved title'" and "Save as new style...", and Save as style is no longer duplicated in the top bar. Scope is a bare text line "Use this card in other videos (Library)" and no diff is shown.
- D12a.3 Wasted space / JSON clip: NOT FIXED. About 280 px blank below the cards strip, the left column is blank below y 500, and JSON preview is a 160 px box that ends in "…" (a link opens the full editor).
- D12b.1 Direct manipulation: PARTLY. The hint line says drag a node, drag from the edge to add a link, double-click to bend. Grid snap and Undo are there. A third of the canvas below y 530 is blank.
- D12b.2 Link editor: FIXED. The Elements list has Link rows, with label, kind, thickness, route (Straight/Curve/Elbow), arrow head and a water-flowing toggle.
- D12b.3 Kit/shapes: PARTLY. Kit icon palette (about 7 icons), but no shape variety is visible on the canvas. The only shapes are two boxes and a V pipe.

## NEW problems in v3
- Numbers: V3_14 title counter "52 / 100" but the title shown is 41 characters.
- Numbers: Voice "Whole script ~3:40" vs video length 1:24 in Render/Package.
- Numbers: V3_12b says "5 NODES, 4 LINKS" but lists 3 nodes and 2 links (reveal order has 5 steps).
- Numbers: V3_06 playhead is 0:32 but the highlighted word "wear" is at 0:34.18.
- Numbers: V3_20 says "3 changes" but the table has 5 rows, two of them unchanged (1080p to 1080p, true to true).
- Numbers: the Render page shows Draft 540p and -16 LUFS while the diff "saved" column says 1080p and the "now" column -14. Unclear which is current.
- Numbers: the V3_14 description textarea shows 4 chapters of "12 chapters" and is cut off at "312 BC...".
- Clipped text: the pill "Animation: fade in 0.4 s, hold 4 s" wraps to two lines and overflows its 25 px pill (V3_12a). "Grid snap" has the same problem (V3_12b). V3_06 footer line is also dense: "Done ... Missing ...".
- Collision: V3_12b pipe end overlaps the "City" node border and text. The arrowhead set to "End" and the label "pressure pushes up" are not drawn on the canvas.
- Collision: V3_10b modal covers the player card (leaves "Remaking wit", "is ready" fragments).
- Offline layout shift: V3_10a content moves about 44 px down for the banner.
- V3_10b lost info vs IA10b: no 3-node diagram, no "kept for you / clip lost", no paste-new-link field.
- Login: the card height and top change between V3_11, 11b and 11c (203, 187, 167 px), so the card jumps. The arch lines run under the card bottom edge. No show-password eye, no "password is printed by the last Colab cell" help, no logged-out/expired frame.
- V3_11c lockout is text only, no ring; the disabled button is nearly the same brown as the card.
- Subtitle wrap: V3_06 shows a one-word second line ("stone") in a box about 540 px wide, but the hint says "fits in 2 lines".
- Review list ends at beat 9 with about 200 px empty below; no scroll hint for beats 10-14.
- Review: the beat preview is a hatched placeholder; there is no visible play control apart from the "Play the beat" text.
- Colour-only: the Render beat segments are green/orange/dark with no numbers or glyph. Diff "now" values are orange only. In V3_19 the selected preamble cards are tint and border only.
- Native-looking controls: Font, Dither, Palette, Kind, Voice and Preset are all chevron selects.
- GIF studio: the right-panel segments (640, 15) run to x=1428, outside the 1418 margin used elsewhere. The trim strip is empty, and the top third of the preview is dead brown again.
- Step labels: "STEP 4 OF 7" sits next to a "3/7" counter, which is confusing.

## Section Inspector (V3_17..20)
Seen:
- Form: V3_17 sliders and steppers with inline docs, range and JSON key names; V3_18 form beside JSON.
- JSON with per-field error: V3_18 line 6 highlighted, message "Line 6 pacing.max_cps must be a number from 8 to 30, got text 'fast'. Fix to 17", "1 error" in the tab and header. Copy/Paste/Format buttons are there.
- Docs: inline under every field. The Docs tab itself is not shown.
- AI instructions: V3_19 Schema+docs (2.1k tokens), Task wording, 2 hidden preambles, Copy instructions, blank JSON template, preview of what is copied.
- Presets: Preset select plus Save as preset. History shows "Preset 'YouTube 1080p' Load".
- History/diff: V3_20 changes-vs-saved table and versions with Restore; a Diff button in the footer; "keeps the last 20 versions".
- Reset: a footer Reset button, plus Undo.
- Scope: "Applies to: This video | Default", plus Valid/"N changes vs saved".
Missing or wrong:
- Form and JSON disagree in V3_18: the form shows Reading speed 17 while the JSON says "fast", despite the line "Form and JSON stay in sync". Apply stays enabled with 1 error.
- The subtitle form has no controls for position, colour or box, yet the JSON has them.
- No per-field reset or "changed" marker beyond an orange left bar. No "Default" scope consequence (how many videos it changes). No shortcut hints.
- The Docs tab content, a changed-only diff view and the preset manager are not shown.
- The drawer is inconsistent: Render's is 480 px wide with a two-line title and its tab row sits 7 px lower; the others are 560 px.
