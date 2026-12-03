# Critique C: Subtitles (IA6), Review (IA7), Render (IA8) + Package gap
Judged from IA6_subtitles.png, IA7_review.png, IA7_review_1100.png, IA8_render.png (+ IA5_scenes.png for consistency). Checklist numbers = ui_kit_spec anti-slop 1-12. "not visible" = not in the mockup.

## IA6 Subtitles
### Works
- Left saved-styles list with "Aa" swatches and usage ("Used in 3 videos") is clear; "Edited, not saved" chip + "Save as new style / Reset" is honest state.
- Preview uses real words, highlight word ("wear") in clay, beat counter and fit hints ("fits in 2 lines", "no overlap with title card") are good.
- Consistent chrome with IA5: same two rows, same footer pattern.
### Findings
1. HIGH - Not a live studio. Preview is a static still of one beat; no per-word editing or timing anywhere (no word strip, no waveform/timeline, no word-level nudge). Fix: replace the empty area under the player with a word track: each word a chip, click to edit text, drag edges to retime, shift-click to select a range, Alt+arrows nudge 10 ms; playhead synced to preview; "retime from audio" combo button.
2. HIGH - Preview is not over the real frame. Subtitle sits on a flat brown placeholder; top 1/3 is dead brown block. Fix: show the actual beat frame (picture/card) full width; draggable subtitle on-canvas (drag = position, handles = box width/size), with safe-area guides and a 9:16 crop overlay.
3. HIGH - Missing controls from requirements: font weight/letter-spacing, box colour/opacity/padding/radius (only a "Dark box" toggle), highlight mode (only on/off; need word / line / karaoke fill / underline / pop), fade in/out and duration, pacing (words per line, min/max on-screen time, break rules), outline/stroke. Fix: group the right panel in collapsible sections (Text, Colour, Box, Highlight, Motion, Pacing) with a sticky "Advanced" drawer for the rest; the user asked for an advanced panel on every thing.
4. HIGH - No JSON editor, docs or "copy AI instructions" for subtitles (user decision: every section has all three). Only the global Paste JSON is visible. Fix: a "JSON" segmented tab at the top of the right panel, two-way bound to the controls, with Copy AI instructions + Paste + validation errors inline.
5. HIGH - No A/B compare. Fix: "Compare" toggle splits the preview (style A left, B right, same frame, same time); keys 1/2 swap; "Make B the choice".
6. MED - Colour swatches: 4 fixed dots, no picker, no hex, no contrast readout. Fix: swatch + hex field + eyedropper from the frame, WCAG contrast number vs. the sampled background ("4.8:1 ok / low"). Dashed empty swatch = unexplained (is it "none" or "add"?); label it.
7. MED - Hierarchy: five equally weighted left cards, and the selected one differs only by a tint + check. Panel width of the preview is OK, but ~230 px of empty space under the player (y 700-840). Fill with the word track (1) and a "check these beats" strip (longest lines, overlaps, 9:16 overflow).
8. MED - Footer says "Done Style chosen: Warm serif (edited)" in the success voice while the panel says "Edited, not saved". Inconsistent: Next would proceed with an unsaved style. Fix: footer warns "Unsaved edits apply to this video only"; one-click "Save & next" combo.
9. MED - Preview scrub only shows one frame; no loop-this-beat, no speed, no step by word. Add Space play, J/K/L, arrows frame, "loop beat", "next problem" key.
10. MED - 16:9/9:16 toggle is a tiny segmented control in the player bar; position/size are not per-format. Fix: show both formats side by side option, and store size/position per format (Shorts needs bigger text).
11. MED - Saved styles: no search, duplicate, rename, set default, delete, import on this page (only "Manage in Styles"). Fix: row overflow menu; star = default for channel.
12. LOW - Size stepper is "px at 1080p" only; add presets (S/M/L) and a slider with live drag. "Lines 1/2/3" label is ambiguous (max lines?). Say "Max lines".
13. LOW - Accessibility: 48 px stepper buttons small (~24 px); swatches need names, not colour only (11); selected style relies on tint (use check + word "Chosen"). Tooltip for 'Highlight the spoken word'. Soft shadow vs dark box interplay unexplained.
14. LOW - Motion opportunities: style switch crossfades the preview text (200 ms), highlight word sweeps; panel sections collapse with 300 ms. Reduced-motion: instant. Frequent slider drags get none (rule 9).
15. LOW - Anti-slop: clean on 1,2,5,6. Rule 12 risk: Font select is a native-looking dropdown with chevron; must use the custom Select. Rule 11: highlight colour options colour-only.
QoL ladder: little - undo/redo, reset per section, copy style between sections; mid - apply to this beat only vs all, "match channel default"; big - "Auto-fit": one button picks size, lines, position so no line overflows and nothing hits a card; "Apply to all videos of this look".

## IA7 Review
### Works
- Row list with number, thumbnail, status chip (glyph+word), licence/source chip, duration and the narration line is dense in a useful way; current row clearly outlined; flagged row has a triangle + word (rule 11 ok).
- Keyboard hint bar (J K A F 1-6) is visible; progress bar "4 of 14 reviewed"; footer states exactly why Next is locked.
### Findings
1. HIGH - "AI checks first" is not visible. Only "None. AI check found nothing." in the right panel, below the fold at 1100 px. No AI summary at the top, no per-row AI result, no list of what was checked (licence, label, text legibility, audio sync, subtitle overlap, duplicate images). Fix: a top strip "AI checked 14 beats: 3 notes, 1 error" with filter chips; AI findings appear as small chips on rows; "Fix with AI suggestion" button.
2. HIGH - "Human checks everything last" is not visible: no final whole-video pass (watch-through, per-chapter pass, or "all beats approved" summary), and reviewing is per-beat approve only. Fix: after beats are approved, a final "Watch full video" step with markers at flags; Next unlocks on that.
3. HIGH - At 1100 px the primary action (Approve beat / Flag) is cut off below the fold (Flags heading clipped at the footer). Fix: pin Approve/Flag at the panel bottom; collapse candidates into a single row.
4. HIGH - Flags have no workflow: row 9 says "flagged" but no reason, owner or note; the flag button has no reason picker. Fix: Flag opens a popover with reason presets (wrong picture, licence, label, timing, text) + note; flagged rows show the reason chip; "Next flagged" key (N).
5. MED - Row-level approve is missing: you must open a beat, then A. A first-time user will not know rows are clickable. Fix: hover reveals a check button on each row; Shift-click range-approve; "Approve all AI-clean beats" combo (one button).
6. MED - Underlined first word in every narration line is unexplained (anchor word? highlight?). Tooltip or remove. Subtitle text and the actual spoken timing are not shown here, so Review cannot catch subtitle errors (the step is after Subtitles).
7. MED - Left list has no filter/search/sort (flagged, not reviewed, licence type); with 14 beats ok, with 60 not. Add filter chips + count.
8. MED - Preview thumbnail is a still; no play of the beat with audio and subtitles. Add a Play beat button (Space) and a Play from here.
9. MED - Wasted space: header left has the title and progress, but the list column is 860 px wide with ~130 px empty margins; the right panel title wraps to two lines. Fine, but the "Show as: Picture/Diagram/Card" switch belongs to Scenes, not Review: editing in Review blurs the step boundary. Link "Edit in Scenes" instead.
10. MED - Keyboard: hints cover 5 keys only; no ?, no Esc, no undo of approve, no jump-to-number. Focus ring not visible on the active row (the outline looks like selection, not focus; rule 12).
11. LOW - Candidates numbered 1-6 with no labels, source, or licence; no zoom/compare. Add hover zoom, press Z.
12. LOW - Accessibility: key caps and chip text ~11 px; row status uses small glyphs; need aria-live announcement "Beat 8 approved, 5 of 14".
13. LOW - Motion: approving slides row to reviewed state (check draw 300 ms) and auto-advances selection; progress fill 480 ms; flagged row gentle 200 ms highlight. None in the mockup (not visible).
14. LOW - Inconsistent with IA8: Render checklist says "Script approved, audio heard back", but README makes hearing audio optional (warning). Align wording.
QoL ladder: little - show remaining time estimate; mid - "play all unreviewed back to back, approve with A while it plays"; big - one button "Review mode": plays the video, pauses at each AI note, you answer approve/flag.

## IA8 Render
### Works
- Strong simple structure: preview + beat timeline left, settings right; readiness checklist with checks; Draft-ready card shows clips, size and render time; honest hint "Final takes about 6 minutes. You can keep editing Package while it runs."
- Draft badge "draft 480p, no grain" on the player says what you are watching.
### Findings
1. HIGH - Progress is not visible. The state shown is "Draft ready"; the running state (per clip progress, elapsed, ETA, cancel, what's working: rule 10) is not visible. Fix: render card turns into per-beat progress on the timeline strip (each segment fills), "Rendering beat 6 of 14, 0:31, about 0:20 left", Cancel, and a bell/Activity entry so it continues if the user leaves.
2. HIGH - Advanced settings are missing (user requirement). Only Quality and Format. Fix: "Advanced" collapsible: resolution, fps, bitrate/CRF, audio loudness (LUFS), grain on/off, subtitle burn-in vs. separate SRT/VTT, intro/outro, range, hardware/CPU, output name, plus JSON + AI instructions tab.
3. HIGH - The one primary button is "Render final 1080p" while Next: Package is also orange in the footer: two competing primaries. Fix: footer Next secondary until final done, or a combo button "Render final, then go to Package" with split menu.
4. MED - Timeline strip: 10 identical green blocks for 14 beats? (blocks vs. beats count mismatch, widths unlabelled), "ok / 1 needs look" text, but no marker which one needs look. Fix: 14 segments, numbered, amber for warning with triangle (rule 11), click jumps; hover shows thumbnail + status.
5. MED - Play range / "Beat 8 only" buttons float over the title with unclear behaviour; no way to set in/out. Fix: draggable range handles on the strip; "Render only this range as test" label.
6. MED - Subtitle preview in the render uses a dark box while the IA6 preview shows no box: inconsistent (box off in IA6). Preview must come from one component.
7. MED - Empty/wasted space: right panel ends at ~y 740; ~100 px unused. Use it for output summary (file name, duration, size estimate, destination) and a Download/Open Drive folder.
8. MED - Checklist rows are static text; failures not clickable. Each row should link to the page that fixes it ("Open Scenes"), with a warning triangle when failing; Render button disabled with reason.
9. LOW - Draft vs Final differences are not explained (480p, no grain; final adds?). Tooltip/(i) line under the selector.
10. LOW - "Download" and "Render again" equal weight; Render again is destructive (replaces draft). Confirm or keep previous version ("Draft 2").
11. LOW - Accessibility: progress needs role=progressbar + aria-valuenow, announced at 25% steps; play button on the video is centred over content (rule 5 minor); timecodes tiny mono ok.
12. LOW - Motion: draft-to-final card crossfade, progress 480 ms eased, completion check draw; equaliser + elapsed while working (spec). Not visible.
13. LOW - Anti-slop: clean on 1-6; rule 4: beat strip is the only repeated block and fine.
QoL ladder: little - copy file path, remember last quality; mid - auto-render draft whenever Review completes; big - combo "Render final and upload-ready Package (SRT, thumbnail, chapters)".

## Package (no mockup in v2) - what it needs
- Title (with 3 AI-suggested options, character counter 60-70, preview of how it looks truncated in search/mobile), description (editable, length counter, auto-filled chapters, credits block, links), chapters (auto from beats, editable timestamps, YouTube rules: first at 0:00, at least 3, 10 s minimum each), credits/licences (auto-built per beat: source, author, licence, "copy block"; blocking if missing), AI-use checklist (5 items as README; each with a link to the beat that fails; wording from YouTube's altered/synthetic content rule: realistic synthetic voice/images disclosure toggle), thumbnail (frame picker from video, upload, text overlay, 1280x720 check, A/B variants, safe-area guides), tags, language, SRT/VTT export, final file download, a single "Copy everything" and "Download package .zip" combo. Gate: Title, description, credits, AI checklist 5/5 (README). Same chrome: left-to-right fields, right live preview of the YouTube card.

## Cross-page consistency (from IA5)
- IA5 Scenes uses a grid of identical cards (rule 4 risk) while Review is a list: pick one for beats; Review's list is the better pattern.
- Footer "Done / Missing" voice differs between pages (Subtitles says Done while edits are unsaved). Standardise: Done = verified state only.
- Chip glyph set is consistent; keep. Row 2 step glyphs correct (check, in progress, triangle, padlock, dashed).
