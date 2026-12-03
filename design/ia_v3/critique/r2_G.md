# r2_G critique: Scenes, Subtitles, Review, Render, Package (only what is visible in the PNGs)
Global (all pages): row 2 shows "3/8" next to "STEP 4 OF 8". It is a done-count, but it reads as a position and clashes with "STEP n OF 8". Label it "3 of 8 done". Keycaps (Alt ., Alt ->, C, J, F) sit on almost every button and add noise. The disabled Next keycap ("Alt ->") is nearly invisible (R18 contrast, R12). At 1100 the footer Next is clipped to "ext: ..." on Scenes and Review. The search box drops its label and shortcut and the Saved time is gone, so the shortcut is not discoverable at 1100.

## SCENES (1440 / 1100 / 1920)
Works: master/detail layout with beat list, focus beat and prompt column. The "What is next" bar names the real next action. Needs/ok/blocked use three different glyphs. The bulk row and the footer combo ("Search media for the 5 missing") are real combos. The prompt box shows the visible part and marks the hidden part as "+ look block + tool rules - hidden, copied with it". The Copy prompt button has a clay fill with a "C" key hint. The disabled Next states its reason.
Defects:
1. [high] 1100: the drop zone's right border and edge are cut off by the right column, so the centre overflows. The right column's "Per-beat override..." line is also cut. The spec test says the centre must be >= 480 px without crush. Fix: collapse the right column to a drawer or tabs below ~1200, or cap the drop zone at 100% of the centre.
2. [high] 1100 and 1440: the controls this spec promises (On-screen tag, Picture type) and the search candidates are below the fold. They are visible only at 1920, and even there they are cut at the bottom. The user's bug 7 control is therefore not visible on 2 of 3 widths. Fix: shrink the drop zone from ~300 px to ~160 px once a beat has candidates, and move Tag/Type next to the picture. Drop zone height should be fluid (min 140 px), not a fixed hero.
3. [med] The beat list shows only 9 rows for a 14-beat video. The remaining 5 are invisible, with a blank area below at 1440 and 1920. Either the mock is truncated or the list is not filling. Show all 14, or show a "5 more" row. The list is 340 px wide at 1920 while the centre is 1100+ px. Use the width: a second column of thumbnails, or a larger thumbnail.
4. [med] 1920: the centre is stretched, with the candidates row only 750 px wide and dead space to its right. The right column is the same width as at 1440. Spread space to the prompt column or the candidates (6 per row).
5. [med] The tick strip uses yellow/black hazard hatching for "needs media". It is the loudest object on the page, it cannot tell needs from blocked (1 blocked), and the 14 ticks have no per-tick label visible. Use the quiet hatch for needs, a solid warn for blocked, and put the beat number on hover/focus.
6. [med] Status glyphs in the list are ~12 px and the green/amber/red hues are close in size. R12 asks for 24 px targets. Add a word on the selected row ("needs media").
7. [med] Copy prompt (primary, clay), "Variants", "Search media for 5 missing", "Choose file" and 6 more buttons give 11+ similar buttons in the middle. Hierarchy flattens. Group them as: media sources (Choose / Search / Card / Diagram / GIF), and move "Prompt builder" to the prompt column where it belongs.
8. [low] "Source / Licence / On screen" at the bottom right repeats the On-screen tag as read-only text. A user will click it. Make it a link to the control.
9. [low] The title wraps to 2 lines at 1440 and 1100 and pushes content down. Clamp to 1 line with a title tooltip.
Missing QoL: little: a thumbnail zoom on hover, and "Use" without leaving the row. Medium: undo of "Use" and drag-to-reorder or drag-onto-beat from the Library. Big: bulk-select beats (shift-click) then apply a tag or type. No empty/error/loading state is shown (search fail, upload ring); the drop zone is only shown idle. Spec promised the "progress ring" and "Duplicate media warning" and "reuse from Library in one click"; none is visible. "Next beat that needs media (J)" is present.

## SUBTITLES (1440 / 1100)
Works: the real frame is the hero, with safe-area guides and drag handles. The word track chips highlight the current word and flag timing drift in amber. The (i) help sits on Highlight mode. The "Edited, not saved" chip is clear. Footer text says what is unsaved. "Open full inspector" is available.
Defects:
1. [high] The saved-styles list is a column of identical "Aa" serif glyphs, which is exactly the "static Aa grid" the spec forbids. The Aa does not show the style (Clean white and Shorts big look the same). Render a real sample on a dark swatch, with the highlight word in colour.
2. [high] Two clay primaries ("Update Warm serif" and "Next: Review") on one view, which breaks R10. Make Update secondary (outlined) or put Save in the footer combo.
3. [high] 1100: the Save as new / Update buttons are cut off at the bottom edge, and the word-timing readout under the word track wraps to 3 broken columns ("0.18 s" orphaned; at 1440 the "s" orphans too). The 3-column mono line breaks at both widths. Stack it or let it wrap as lines.
4. [med] The 9 empty dark boxes under the words are the segment strip: no waveform, no times, no labels, none says what it is (R9 needs role=img + label, not visible). The waveform at 1440 is small and decorative.
5. [med] Subtitle text overflows its own box at 1440 (the first word "too" starts left of the box handle), and at 1100 the box shows 3 lines although the setting is Max lines 2. The preview contradicts the controls. At 1440 the text is not obviously inside the dashed safe area.
6. [med] The colour swatches (text / highlight / box) are separated by a thin rule with no names. Three groups in one row are told apart by colour and a ring only (R9). Label each group, with names on hover.
7. [med] The label "POSITION DRAG ON THE PICTURE, OR" is a broken sentence. Also "Max lines/Max chars" have no (i) and no result.
8. [low] The preview's 16:9 / 9:16 buttons sit in the transport row but look like chips. The 25/50/100% and phone preview promised in QoL are not visible.
9. [low] "Done ... Missing ..." footer wording is odd when the state is "edited, not saved".
Width use: at 1440 the three columns balance. At 1100 the preview shrinks to 370 px and the left list holds its full width; collapse the list into a dropdown below 1200.
Missing QoL: little: an Undo button next to the "Ctrl Z" hint, a Reset button (only a key "0" is shown). Medium: "Fix all pacing flags" combo (promised, not visible), a Beat picker control (only a label "Beat 4 - 0:32" is visible), and an "apply to all beats" toggle. Big: a lower-third overlap check with title cards (promised "shown as a line", not visible). No empty state ("Timing from script estimate") and no invalid JSON state are shown.

### Compare (V3_06b)
Works: A/B on the same frame and time, labelled "A - Warm serif" / "B - Clean white".
1. [high] No "Make B the choice" button, no 1/2 key hints, no marking of B in the style list. The spec promised all three. The footer still says "Style chosen: Warm serif" and does not mention B.
2. [med] The A and B looks differ only by line width; the highlight ("wear") appears in both, so the compare shows little, and the text is small at half width. Add a "zoom to text" crop of the subtitle strip.
3. [low] The right-hand Style form still edits A; label which of A/B is being edited.

## REVIEW (1440 / 1100)
Works: the "AI checks ran first" card with counts (2 notes, 0 blockers) gives a head start. Approve (clay primary) and Flag are large, with keys A and F. The checklist "Before render" tells what blocks Next. The AI note includes "Why?". Flag reasons are concrete. The list rows carry a one-line reason (colour + glyph).
Defects:
1. [high] The Flag reason menu is permanently open and sits in the right column between the buttons and the checklist. It reads as a floating popup but is in flow; if it is a real popover it needs a trigger state and Esc. In the static mock it implies that flagging is the default.
2. [high] Counts do not agree: the right panel says "Every beat reviewed 5 / 14" and the footer says "5 of 14 beats approved", but the list shows 4 green checks in the visible rows and a flagged beat 5 and the active beat 3. Is "reviewed" = approved? Use one word.
3. [high] 1100: Next is clipped ("ext: Render"); the footer line is truncated ("whole-vid..."), so the "Missing" text cannot be read.
4. [med] The active beat 3 shows the AI info glyph, so its own state (not yet approved) is not visible. The status vocabulary mixes AI state, human state and flag in one glyph slot.
5. [med] "Approve all AI-clean beats" is one click with no confirmation, no count in the label and no undo. A risky combo that undermines the point of Review. Show "Approve 7 AI-clean beats" and offer Undo for 10 s.
6. [med] The beat list again shows 9 of 14 beats; the centre has ~100 px of dead space under the AI note at 1440. The preview video has no scrubber, only "Play the beat Space"; the preview frame is 750 px but has no safe-area or label overlay beyond the photo tag.
7. [low] "Watch the whole video once" has the right text "Watch" but looks like a label, not a button. The 3 circles are hollow with no word (colour-only?). They are empty rings, so shape is OK, but the done state is not shown.
8. [low] 1100 layout works (3 columns kept), but the title uses 3 lines.
Width: 1440 uses the space well; 1920 not visible.
Missing QoL: little: a Next/Prev beat button next to the title, since only J/K is mentioned. Medium: a note field after a flag (menu says "add a note", no field visible), and a way to jump from a flag to the right step (Scenes/Subtitles/Voice) in one click. Big: a side-by-side "picture vs narration text" view, and a filmstrip of all beats. No error state for failed AI checks.

## RENDER (1440 only)
Works: the running card with the 14-segment strip plus a measured elapsed/ETA ("measured on 8 beats", honest), a verb ("Working: beat 9, adding subtitles"), a Cancel button. Draft/Final choice is explained. Advanced options are tucked in "Render advanced".
Defects:
1. [high] The big empty space: the left column's options end at ~700 px and the bottom ~140 px (and the right column below "Render advanced") are blank. The page is a 900 px island inside a 1440 viewport. With a live render the most useful thing is missing: the current frame or a live preview of beat 9. The right panel shows a static 4-arch picture, not the frame being rendered.
2. [high] The page has two progress displays (the 14 segments and the bar below) showing the same thing, plus "64%". Redundant. Keep the strip and use the bar for the current beat only, or label both.
3. [med] The quality/format/range controls and toggles stay live while a draft runs. They should be disabled with a reason (R18), or the mock should say that changes apply to the next render. The Draft card has a clay border as the only selected cue (no check, no radio) - colour-led (R9).
4. [med] The toggles (Burn subtitles, Normalise, Fade) show state by fill and knob; no on/off word. The "Fade in and out" off state is nearly invisible against the dark page.
5. [med] "Play draft" and "Download" are dimmed with no reason (R18); the footer says "Draft finishes, then you may render final (optional)". Next is disabled but "Done / Missing" wording with a warning glyph reads odd while a job is running.
6. [low] "Final ... Locks the video for Package" is a scary statement with no explanation of how to unlock. Cancel is small, 24 px, and a destructive action with no confirm visible.
7. [low] "STEP 7 OF 8" label is there but the counter "6/8" is another number (done count).
Width: 1440 is not used well (left card 900 wide, a 360 px result panel); 1100 and 1920 not visible.
Missing QoL: little: "Open output folder" and a copy of the ffmpeg log. Medium: a queue (draft then final in one click, "Draft, then Final if OK"), "Render selected beats" is a toggle only; notification when done. Big: a per-beat results list with a "re-render beat 5" and a failed-beat error state. No failed-render error state is shown.

## PACKAGE (1440 only)
Works: a clear single-column reading flow (Title, Description, Thumbnail, Credits). Title shows a counter plus a hint ("41/100 keeps the main phrase in the first 60"). The checklist is honest: "Every item must be confirmed by you. The app only reminds." Credits are built from assets. Check and hollow-circle shapes differ for done/not done.
Defects:
1. [high] The checklist (the actual gate) is a small right-column list whose rows look like plain text, not checkboxes; two items are pending ("Altered-content setting chosen on upload", "Description credits every licence") and nothing shows how to confirm them (no button, no link to the field). Make each row a real checkbox with an action ("Add credits to description").
2. [high] The primary action is missing: "Download zip" is secondary; "Mark done" is disabled low-contrast. No active primary in the content area while the work is waiting for the user.
3. [med] The thumbnail has no controls visible (no Edit, Regenerate, Upload, no text field for "WATER UPHILL?"), and it touches the footer (its bottom border is at the edge of the visible area).
4. [med] Blank area under Files on the right (~250 px); the left column is 900 px max, while the thumbnail and credits are half width. Fits 1440 only.
5. [med] Files says Video "final_1080p.mp4" and Package 7/8 while the Render mock (6/8) shows only a draft running: states do not agree across the two pages (fine if different fixtures, but the Render page says Next opens when a draft exists, so Package should say draft exists / final optional).
6. [low] "Subtitles .srt" is listed although the Render mock says subtitles are burned in; show both or say why. "Copy text" has no target (title? description? all?). Each field (title, description) has no copy button of its own.
7. [low] The "Own and generated - 6" row shows "-" for the licence; colour-less but unexplained (AI images need a label).
Width: 1100 and 1920 not visible.
Missing QoL: little: per-field Copy buttons, character counters for description. Medium: a YouTube-limits check (title 100, description 5000, 60-char preview), chapters validation (first at 00:00, >=3, >=10 s). Big: "Copy everything" combo with the checklist ticked, and an export history. No error state for zip build failure.
