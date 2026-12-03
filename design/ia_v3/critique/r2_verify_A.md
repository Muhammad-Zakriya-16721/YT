# r2_verify_A: HIGH findings from r2_E/F/G vs CURRENT PNGs (only what I see)
Verdict key: FIXED / PARTLY / NOT FIXED.

## From r2_E
- E Home 1440 two clay primaries: FIXED. Only "Continue: Scenes" is filled clay; New video / New short are outline.
- E Home 1100 rows clipped: FIXED. All 5 rows end above the hint line, nothing cut mid-row.
- E Home 1100 titles wrap to 4 lines: FIXED. Every title is one line (Pantheon title fits).
- E Video home numbers (3/8 vs 40%, 1:24 vs 548 words): PARTLY. Now "3 of 8 done" with a ~38% bar and "~3:40 est." (matches Script); but Voice row says "12 of 12 clips made", while the Voice page says "11 of 12 ready" (see N1).
- E Video home two clay primaries: FIXED. Row 4 "Continue" is outline; only the card button is clay.
- E First run blocker: FIXED. Text next to New video: "You can start now. A voice is needed before the Voice step."
- E Switcher two chips per row: NOT FIXED. Each row still shows "Video home | Scenes" chip pair, no scrim behind the popup.
- E Library "6 of 96": FIXED. "Showing 6 of 96 pictures" + "Show more".
- E Library thumbs too small: NOT FIXED. Still 50 px thumbs, no grid toggle.
- E Library "Use in a beat" with no video: PARTLY. Rows now say "Use in..." (picks a target), but top bar still reads "Switch video" and inspector keeps "Use in a beat...".
- E Settings left island: FIXED. Content block is centred between rail and right edge (410-1270 px).
- E Palette ranking: FIXED. "Search media for the 5 missing beats" is first, with "sear" underlined in each hit.

## From r2_F
- F C1 "n/8" ambiguity: FIXED. Counter reads "3 of 8 done" next to "STEP 4 OF 8" (Look "2 of 8 done" / Step 3 of 8).
- F Script 12 vs 5 paragraphs: NOT FIXED. Footer "12 paragraphs, 548 words", tab "5 ¶", stats "(5 shown)"; at 1100 only 4 are visible.
- F Script 1100 stats wrap/toolbar collision: FIXED. Toolbar fits on one row, stats on one line.
- F Voice numbers: PARTLY. Footer now "11 of 12 clips ready, 9 heard back", rail "To hear 3" matches 3 rows? Only paras 9, 10 show "to hear" plus 7 remaking; tab reads 11/12 here but 12/12 on all other pages.
- F Voice Next primary while remaking: FIXED. Next is disabled, reason "Next unlocks when no clip is remaking".
- F Voice 1100 Heard back cut by footer, Stop queue orphan: NOT FIXED. "Sounds right / Redo" row is clipped at the footer; "Stop queue" still alone on its own line.
- F Look hidden preamble visible: FIXED. Shown as a locked, hatched line "hidden instructions, 4 lines, copied with the prompt".
- F Look page does four things / Paste-in first: PARTLY. Test prompt is now first in the right column and Paste-in is under "Let an AI write the look"; still 4 jobs on one page.
- F Look AI-proposal flow: FIXED. Three dashed "Proposed for this script" rows with Use / x.
- F Prompt builder preamble leak: FIXED. Preview shows only "hidden instructions, 4 lines, copied with the prompt".

## From r2_G
- G Scenes 1100 drop zone cut off: FIXED. Drop zone sits fully in the centre column.
- G Tag/Type below the fold: FIXED at 1100 and 1440 (both selects visible). Candidates still below the fold at 1440/1100.
- G Subtitles "Aa" static grid: PARTLY. Rows now vary weight/colour (Word highlight in clay, Lower third italic) but are still "Aa" glyphs, not real samples.
- G Subtitles two clay primaries: PARTLY. "Update" is now outlined clay; "Next: Review" filled clay. Reads as one primary + one accent.
- G Subtitles 1100 Save/Update cut, timing readout wraps: NOT FIXED. Buttons cut at bottom; "0.34.52" and "by 0.18 s" wrap to broken lines; at 1440 "s" still orphaned.
- G Compare has no "Make B the choice": FIXED. "Keep A 1 / Make B the choice 2" visible.
- G Review Flag menu always open: FIXED. Closed in V3_07, shown only in V3_07b as an open menu.
- G Review counts: PARTLY. "5 of 14 approved" matches "5 / 14"; the list rows seen show 4 ticks (rest of 14 hidden below).
- G Review 1100 clipped Next: not re-checked (V3_07_review_1100 not in my list).
- G Render empty space / duplicate progress: NOT FIXED. Strip + bar both still show progress; ~300 px empty under right column.
- G Package checklist / no primary: PARTLY. Checklist now has check/circle rows and "Download zip" is clay; the 2 open items still have no action.

## NEW defects
N1 Number mismatch: Voice tab reads 12/12 on Video home, Look, Subtitles, Scenes, but 11/12 on the Voice page; Video home says "12 of 12 clips made" and Voice step done.
N2 Scenes tab reads 9/14 with warning on most pages but 14/14 on Subtitles (fine as progress, but Subtitles "4 of 8 done" shows no unlock path from 9/14).
N3 Two clay filled primaries: Look (Copy test prompt + Next: Scenes), Scenes (Copy prompt + disabled Next ok, but Copy prompt is clay beside Search), Prompt builder (Copy all 5 missing prompts + Back to Scenes).
N4 "Advanced Alt ." chip is clipped at the right edge at 1440 on Video home, Scenes, Subtitles ("Alt" cut off); header "Package" row at Subtitles is also pushed.
N5 Package says "final_1080p.mp4" and Package ready, while Render page shows a 540p draft at 64% (state contradiction between steps 7 and 8).
N6 Look 1440: "Look" tab shows a stray chevron; the last explanation line "Hatched parts..." touches the footer edge. At 1100 the Detail control (High) overflows the form card, the Avoid row is cut by the footer, heading wraps 3 lines.
N7 Script 1100: right column "What happens when you press Start" is cut off at "then continue." by the footer; "(5 shown)" but only 4 shown.
N8 Subtitles 1100: preview shows 3 lines although Max lines = 2; at 1440 the first word "too" starts left of the box handle.
N9 Home 1440: ~200 px dead space under the list; Aqueducts still appears twice in the main column (card + highlighted row). Search field at 1100 shows no label and the saved dot has no text.
N10 Home/Video home: Video home row 8 "Package" is cut by the viewport bottom at 1440.
N11 Look 1440/1920 preview strip: three images are still the same flat arch picture, nearly identical, so the Look cannot be judged; 1920 centre has dead space right of the form (form capped ~900 px).
N12 First run: "Open Voices" link is still plain unindented text; the page never says total time (80 min); hollow circle for Wikimedia has no word.
N13 Settings: "Connection" block is still inside "Appearance and motion" and duplicates the rail item.
N14 Disabled "Next: ..." footer keycap is near invisible on Voice/Scenes/Review/Render/Package; at 1100 Scenes/Voice "Next: Subtitles" is clipped to "ext: Subtitles".
N15 Prompt builder: ~250 px blank area under COPY AND PASTE, left half of the screen.
N16 Two JSON entry points ("Paste JSON" top bar + "Paste a look as JSON" + "Paste a style as JSON") remain; hidden-preamble copy "hidden instructions" is consistent everywhere I saw (no raw preamble text visible).
