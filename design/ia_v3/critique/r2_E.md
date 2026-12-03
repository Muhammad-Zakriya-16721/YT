# r2_E critique (fresh pass; only what is visible in the PNGs)
Tags: [high/med/low]. R# = RULES.md rule, AS# = anti-slop item.

## 1. Home 1440 (V3_01_home.png)
Works: serif H1 + one clear "Continue where you left off" card; strips with chip text + clock/warn/check glyphs (R9 ok); counts agree (All 5 = Active 4 + Done 1; Library total 142 = 96+21+8+11+6); R14 hint panel text ("Nothing from other videos...") is honest; keyboard legend present.
1. [high] R10: two clay-filled primaries compete (Continue: Scenes and New video, plus a clay-outlined selected row). Fix: keep Continue as the only clay; make New video secondary-outline (or move it to the top-bar "+" only).
2. [med] Aqueducts appears 3 times in a row (card, row 1 highlighted, and again as the top-bar default). Fix: exclude the continued video from the list or mark it "Continuing" and drop the highlight.
3. [med] Row 1 highlight implies selection, but the keyboard legend says arrows select: no visible focus ring distinguishes "selected" from "continue" (R12). Fix: 2 px focus ring distinct from the tint.
4. [med] Strip legend is a 130-char all-caps sentence at 10 px; hard to read, wraps at 1100. Fix: short legend with 3 swatches (Done / In progress / Needs attention) at the table header; keep the sentence as tooltip.
5. [med] Dead space: bottom ~200 px of the list column is empty while the right rail repeats "Studio" counts; the list could show the Done/archived group. Low priority but it is the biggest void on the page.
6. [low] Footer legend "Row menu: Open at step . Duplicate ... (asks to confirm, 8 s undo)" is a dense run-on line at 10 px, low contrast; hides the real shortcuts. Fix: "?" opens it; show only "/ search  N new  Enter open".
7. [low] "Saved 14:31" with a chevron: unclear what it is (autosave? Drive?). The Home hint says "Details: click Saved" - hidden affordance. Fix: label "Saved to Drive 14:31".
8. [low] Top bar has 5 unlabeled icon-only items (bell, sun, {} Paste JSON, (i), and "Quick actions" search). Bell has an orange dot with no count. Add aria-labels/tooltips; not verifiable from the PNG (not visible).
9. [low] Status dot "Saved" uses a green dot (colour + text, ok), but the Connection card duplicates the same info a 3rd time (R16 spirit).
QoL: sort by "last edited" pin; "Duplicate as blank script" is there, add "Open at step" as visible split-button on the row; drag to reorder pinned videos; show a total "time to finish" per row.

## 2. Home 1100 (V3_01_home_1100.png)
Works: layout reflows without horizontal scroll; right rail still present; clay used once on the card.
1. [high] R1/R6: list rows are cut off mid-row at the viewport bottom (Short: Concrete that... clipped) with no scroll cue; the list column scrolls but nothing shows that.
2. [high] Titles wrap to 4 lines ("How the / Pantheon / dome stays / up") because the strip + chip + date columns have fixed widths. Fix: drop the date column under 1200 and put it under the title; or stack strip below title.
3. [med] The 380 px right rail takes 35% of 1100 px. Fix: collapse it below 1200 into a "Start" button row on top or a drawer.
4. [med] Wordmark disappears and the search field is a bare empty box with only a magnifier; "Quick actions" text and Ctrl K chip are gone, status dot has no text (colour-only dot, R9 violation). Fix: keep "Saved" text or give the dot an aria-label + tooltip.
5. [med] Continue card wraps "About 10 / minutes." and the strip is shorter than the 8 segments elsewhere; fine, but the card now needs 3 lines.
6. [low] Legend wraps to 2 lines (see Home 1440 item 4).
7. [low] "Open video home" under the Continue button is a link-looking text with no underline/affordance.

## 3. Video home (V3_02_video_home.png)
Works: "Next best action" card with one primary; numbered step list with 3 states; locked rows explain why; right rail "This video" settings editable; activity log; hints belong to this video only (R14).
1. [high] Numbers disagree: step list "3 of 8 steps . 40% of the work" but 3/8 = 37.5%; also "Length 1:24 est." beside "548 words, 12 paragraphs" (548 words is ~3.5 min at 150 wpm). One of them is wrong. Voice 12/12 clips but Scenes 9/14 beats: 12 paragraphs vs 14 beats is never explained. Fix: single source for counts; explain beats vs paragraphs ("14 beats from 12 paragraphs") once.
2. [high] R10: two clay primaries (Continue: Scenes in the card and Continue in row 4), plus the clay "Search all missing" is outline (ok). Fix: row 4 button becomes outline.
3. [med] Package row 8 is clipped at the bottom of the viewport; the step list is the page's main content and the 8th step is partially hidden at 1440x900. Tighten row height (60 px) or start the list higher.
4. [med] Content column is 900 px, left-aligned with ~80 px margin; between it and the right rail is ~80 px; at 1920 this will be a narrow strip (R6 says fill). Fix: grid 2 columns for Steps 1-3 done vs 4-8 pending, or scale.
5. [med] Global tab "Home" is not highlighted in the top row while inside a video; no marker shows you are "inside" a video. The only cue is the second row and the Home back button. Fix: underline Home or show video title in the tab strip with a distinct colour.
6. [med] Row 2 tabs (Script, Voice ...) mix glyphs: check, clay dot, lock, and "9/14" mono counts; Voice "12/12" is shown but Script shows nothing; inconsistent. Locked tabs use dim text only (contrast low, R18: does tooltip say why? not visible).
7. [low] "go" chips on "5 need media go" and "1 AI label go" use a serif italic "go" which reads as a typo; it is an unusual affordance. Fix: an arrow glyph.
8. [low] "Open" / "Preview" row actions are plain low-contrast text at the far right, 30+ px from the title; the whole row should be clickable and show hover.
9. [low] Advanced "Alt ." chip and "Video settings (all)" duplicate (two paths to the same inspector).
10. [low] Hints: warn triangle yellow vs info circle blue-ish; colour + shape ok. "Fix in Scenes" link ok.
QoL: "Skip to next pending step" (J) exists in Scenes; add on Video home; show time spent per step; "Mark step done anyway"; export/duplicate video from header (...) menu (not visible); thumbnail of the video not visible on this page.

## 4. First run (V3_24_first_run.png)
Works: a plain-words 8-step list with times; demo script option; "Before you start" checklist; one clay primary.
1. [high] Blocker with no resolution: "No voice yet" (warn) and "Wikimedia contact" (empty circle) are prerequisites, but New video is a fully active primary. A user can start and hit a wall at step 2. Fix: say on the button or under it "You can write the script now; Voice needs a voice" or order them as checkable tasks with a primary "Add a voice".
2. [med] The "Open Voices" link under No voice yet is small, plain text, indented oddly (not aligned with the title above). Make it a secondary button; also give Wikimedia a link ("Open Settings") - it only says "set in Settings".
3. [med] Three different status icons (check, triangle, hollow circle) are fine, but the hollow circle has no word for state ("not set") - colour/shape only (R9). Add "Not set".
4. [med] The time estimates sum to 80 min but the page never says so; "Try the demo script" does not say how long it takes. Fix: "About 80 minutes in total, 2 to start".
5. [low] Left column is 860 px, left-aligned with 100 px gutter, 130 px dead at the bottom; step list rows are a "table of identical rows" (AS4-adjacent) but acceptable. The top nav still says "Switch video" with an empty list behind it.
6. [low] "Dismiss this guide" is right-aligned, small, low contrast; no way to find it again visible (not visible).
7. [low] Aside says "Server connected" with a check, but text is dim. Fine.
QoL: let "Try the demo script" run the whole flow with a pre-made voice so a first-timer sees a result in 5 min; a "Skip, I know the app" path.

## 5. Switcher (V3_09a_switcher.png)
Works: search field with focus, each row shows status glyph + "where it opens" text, Current row marked, covers the case "opens at Voice" for same-page switching (user's ask).
1. [high] Each row has two tiny chips (Home | Scenes) that look like two buttons; unclear which one the row click does, and the user said default = same page type. Fix: row click = same page; the chips become a secondary "Open at..." only on hover/focus, labelled.
2. [med] Popup covers "Aqueducts" title, the hint bar ("What is next Give...") and part of the step row; no scrim, so it is hard to tell it is modal; Esc not shown. Add scrim or at least a shadow + "Esc" hint.
3. [med] Row glyphs use clay dot, warn triangle, check; the Short (9:16) is not distinguished from videos except by title text. Add 16:9/9:16 mono tag.
4. [med] The sort order is not visible (Current first, then recent?); with 5 videos fine, at 40 videos list needs scroll + count; not visible.
5. [low] The chevron on the button flips up (good, R3 ok) but the button shows both "VIDEO" caption and title, tight.
6. [low] Found: "Find a video" placeholder dim; no shortcut hint (Ctrl+K? or V) visible.
QoL: "Recent" separators; "Compare/Open in split" no; "+ New video" row at the end of the list.

## 6. Plus menu (V3_09b_plus_menu.png)
Works: New video / New short with shortcuts N and Shift N and a clear "Blank script, 16:9/9:16" subtitle - fixes the user's bug 7.
1. [med] "Import project JSON" has no subtitle or shortcut, while "Paste JSON" sits at top right: two JSON entry points with unclear difference. Fix: merge or label ("Import a whole video" vs "Paste into this page").
2. [med] Menu is anchored at the + button but spills over the Home tab and the first step tab, no caret/arrow; the page behind (second row) is cut ("Script" check partly hidden). Low-ish but looks collided.
3. [med] No statement of what happens to the current half-done video ("Aqueducts is saved"). Users fear loss after the earlier bug. Add one line.
4. [low] The "Home" tab is not highlighted while "+" menu is open; the first item looks pre-selected (highlight) without focus ring: is that hover or keyboard focus? Not distinguishable.
5. [low] Visible in the background: footer "Next: Subtitles" disabled has near-invisible label/chip (R18: primary disabled contrast >= 3:1) - label looks ~2:1.
QoL: "Duplicate current video" and "From demo script" in the menu; "New from template (look + voice preset)".

## 7. Library (V3_22_library.png)
Works: type tabs with counts, licence travels with file, inspector shows source/licence/credit/used in/size; one clay primary (Add files); breadcrumb "GLOBAL . LIBRARY".
1. [high] The list shows 6 rows while the tab says Pictures 96: no pagination/"6 of 96"/scroll cue visible; 340 px of dead space below. Fix: show "Showing 6 of 96" and load more, or virtual scroll.
2. [high] Rows are 50 px thumbnails in a list; for visual assets that is too small to judge. Fix: grid/list toggle with 160 px thumbs, hover preview, the inspector image as the only large view is not enough.
3. [high] "Use in a beat" on every row, but no video is open (top bar says "Switch video"): which video/beat? Fix: when no video open, ask "Which video?" or disable with reason (R18); when one is open, show its name.
4. [med] The row selected in the inspector (Pont du Gard) has no selection marker in the list.
5. [med] Filter chips "Licence: all / Used in: any / Sort: newest" look like labels, no chevron (R5 custom selects should show affordance); "Pictures 96" chip uses clay outline while the page primary is clay filled - ok.
6. [med] "Own" rows (Byzantine harbour, Chorobates sketch) show no licence at all in the row, while others show CC0/PD; "Own . AI stylised" - AI-use disclosure matters for packaging; not clear if flagged. Add explicit "AI" tag.
7. [med] "Used in 0" pills look the same as "Used in 2": unused files are the cleanup candidates; highlight or add "Unused" filter (partially there).
8. [low] "Library settings (inspector)" is unclear jargon; footer text about deleting is small paragraph under inspector; actions "..." row menu hides delete.
9. [low] Right inspector is 340 px but its content leaves 300 px empty below.
QoL: multi-select + bulk delete/tag; drag files onto page; duplicate/near-duplicate detection; "Reveal in Drive"; sort by licence risk; show credit text copy button.

## 8. Settings (V3_23_settings.png)
Works: left rail of 7 sections, plain descriptions ("Saved on Drive..."), segmented controls with a clear selected state, honest "Motion: System/Reduce/Full" matching R7, JSON inspector link.
1. [high] R6: content block is 860 px pinned left (26 px from the rail) with ~320 px empty on the right at 1440; unlike other pages there is no right panel. At 1920 it will be a left island. Fix: centre the block in the remaining space or add a right preview/help column.
2. [med] Off toggles are dark grey on dark grey with no "Off/On" word - state is colour/position only (R9) and low contrast; the clay one reads "on". Add On/Off text or an icon.
3. [med] "Connection" appears twice: a rail item and a section at the bottom of "Appearance and motion" - looks like leakage of another page; mixed topics on a page called Appearance.
4. [med] Controls are right-aligned with different widths (3-seg, 2-seg, S/M/L), left edges ragged; "Script text size" has no description while Motion and Density do (inconsistent).
5. [med] "Quiet mode: only errors pop up (history still records)" and "Soft completion chime..." mix label and description in one line at the same weight; toggles have 3 different label styles.
6. [low] "GPU T4 (shown here only)" parenthetical is noise; "Link: private; changes each time the notebook cell is run" good but needs a Copy.
7. [low] No visible "reset to defaults", no search across settings, no feedback for saved changes (just Saved 14:31 at top).
8. [low] Wikimedia contact is the key blocker from first run but is 6th in the rail, not flagged (no warning dot when empty; not visible).
QoL: preview of density/text size live; export/import settings JSON per device; per-notification-type toggles with test button.

## 9. Command palette (V3_25_palette.png)
Works: grouped Jump to / Do / Open, mono shortcut chips, hint line "Words after a verb narrow it: make 3", flat panel (AS2 ok).
1. [high] Query "sear" ranks "Paragraph 7: Who paid and who stole" first and highlights it; the relevant "Search media for 5 missing beats" is 4th. No match highlighting, so the user cannot see why anything matches. Fix: rank by prefix/word match, bold matched letters.
2. [med] The input shows no caret/placeholder state; scope not shown (this video "Aqueducts"). Add a scope chip.
3. [med] The right column mixes meanings: page name (Voice, Scenes), shortcut (Alt .), shortcut (?) and "G 7"; inconsistent. Put page names left in muted tone, keys always in chips.
4. [med] Only one "Switch video" entry (Pantheon) is shown; no way to see others or "New video".
5. [low] Palette box has a near-invisible border and the scrim barely dims the page; the underlying UI stays highly legible and competes.
6. [low] Selected row only a slightly lighter fill; with no left accent it is hard to see for low-vision users (R12).
QoL: recents when empty; "> " for commands only, "@" for beats; "no results" with "search the Library instead"; show what a command will do (Make all clips that are left: 3 clips, ~2 min).

## Cross-page
- Primary rule (R10) broken on Home, Video home, Scenes backdrop (Copy prompt + Next).
- Step total "8" consistent everywhere; 3/8 vs 40% on Video home is the only number mismatch plus the 1:24 vs 548-word one.
- Top row does not show the current video context outside the switcher; "Switch video" is shown even when inside a video on Home.
- Disabled "Next: Subtitles" in the footer reads as nearly invisible (R18).
- Not visible in any PNG: focus rings, hover/pressed states, reduced-motion variant, tooltips; cannot confirm R2, R3, R7, R12.
