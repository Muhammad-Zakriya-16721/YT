# Verify v3 vs HIGH findings of critiques A and B
Judged only from the v3 PNGs. FIXED / PARTLY / NOT FIXED + evidence.

## A: HIGH findings
- Home 1, many ways to make a video: PARTLY. Top-right button gone; the rail has "New video" + "New short (9:16)". The header "+" and the "Paste JSON" button remain, so there are still 3 entry points (the "+" menu offers the same two).
- Home 2, "always blank" prose: PARTLY. Now one short line "Both open a blank Script step. Nothing is reused." Shorter, but it is still a bug note in the UI.
- Home 3, colour-first strips: PARTLY. Needs-attention is now a hatched segment, pills carry glyphs (clock/triangle/check), and a legend line sits above the list. But in-progress vs done is still green vs clay only, and the legend itself is written in colour words ("CLAY = IN PROGRESS"). No tooltip is visible.
- Video Home 1, steps shown twice: PARTLY. Scenes row gained chips ("5 need media go", "1 AI label go", "3 cards made"). Script, Voice, Subtitles etc. are still plain text lines, with no mini-strip or waveforms.
- Video Home 2, locked dead ends: FIXED. Each locked row has a "Preview" link and the text "Preview shows what you will do and what it needs".
- Switcher 1, overlays overlap: FIXED. 9a shows only the switcher and 9b only the plus menu. (Each still covers the breadcrumb/title, which is normal for an overlay.)
- Switcher 2, no override of the open target: FIXED. Every row has two chips ("Home | Scenes", "Home | Voice", "Home | Package").
- Voices 1, fake identical waveforms in rows: FIXED. Rows show name, minutes of samples and "used in N videos". The only waveform is in the right panel next to the play button, and its bars are still uniform.
- Voices 2, three buttons for new voice: FIXED. One primary "New voice" plus the drop zone, and the header text says it opens a chooser.
- Styles 1, grid of Aa cards: FIXED. It is now a hairline list with monogram tiles and Edit / "..." per row, with a preview in the right panel.
- Styles 2, other tabs and "applies to" links: PARTLY. Tabs All / Subtitles / Looks / Cards / Diagrams exist, but only "All" is shown. The right panel has no "applies to" text or links to the look's default subtitles.

## B: HIGH findings
- Script 1, dead space: PARTLY. The editor now runs to the footer with a count bar pinned at its bottom, but about 100 px of empty area is still inside it and the right panel is empty below y~630.
- Script 2, footer contradicts itself: FIXED. It now reads "Ready 5 paragraphs, 548 words / Next Nothing is created yet", with no green "Done".
- Script 3, placeholder as numbered paragraph: FIXED. The placeholder is dim, unnumbered text ("Keep typing, or paste more."). A "Split long paragraphs..." button and a hint count were added.
- Voice 1, no Make / Remake action: FIXED. The row under the waveform reads "Make clip G | Make all that are left (1) | Remake stale | Listen through | Stop queue", and the footer also has "Make rest, then listen through".
- Voice 2, dead area and no advanced options: PARTLY. A "Takes of this paragraph" list (seed, time, Use this), a Queue and a "Voice advanced (all options)" button were added. About 150 px is still empty under Takes and the panel is empty below y~650. I see no pause-after stepper.
- Voice 3, text not editable: FIXED. There is an "Edit text E" button above the paragraph and a "Paragraph options" button.
- Drawer 1, Library tab: FIXED. Only Record / Import audio tabs remain.
- Drawer 2, recording state: PARTLY. Pause, "Redo sentence", a progress bar with "aim for 30 to 90 s" and "Play what I recorded" were added. But the checks (Length 41 s, No clipping, Slight hiss) are shown as final results while the recording is still running (Pause visible, timer 0:41), so the state is still ambiguous.
- Scenes 1, uneven card grid: FIXED. It is now one beat editor with a beat list on the left; there are no cards.
- Scenes 2, no way to reach the next beat needing media: FIXED. "Next beat that needs media J" is a full-width button, and a "Need media 5" filter exists.
- Scenes 3, no bulk actions: FIXED. "Search media for 5 missing", "Copy prompts for 5 missing", "Upload many, auto-assign...", "Make 3 cards & diagrams". The prompt builder adds "Copy all 5 missing prompts, numbered".

## NEW problems seen in v3
1. Step counts disagree. Video Home hero says "3 of 7 steps · 43%", but the top-right counter says "2/7" and the 7-row list shows 2 steps done. Home strip: 2 green plus 1 clay.
2. Voice counts disagree. The tab says "Voice 12/12" on Video Home and Scenes, but "11/12" on the Voice page. Video Home says "12 of 12 clips made"; the Voice page says "11 of 12 ready, 1 remaking". All pages show "Saved 14:31". The Video Home activity feed says "Voice 9 re-made", which has no counterpart on the Voice page.
3. Styles counts disagree. Home rail says "6 subtitle, 3 looks, 4 cards" (13). The Styles tabs say Subtitles 6, Looks 3, Cards 4, Diagrams 2, which sums to 15, yet "All 13". The list shows 5 rows with no scroll or "show more" cue.
4. Script page counts. "548 words" is shown for 5 paragraphs, and the 5 visible ones total about 200 words. Video Home says "12 paragraphs, 548 words". The visible numbers per paragraph do not add up to 548.
5. Script header still says "New video / draft" (and the switcher "New video") while the Title field reads "Aqueducts of Rome". This was critique-B item 7 and it is still not fixed.
6. Prompt builder: the last line under the copy buttons ("Pasted JSON is checked...") is cut off by the footer at y~838 with no scroll cue. Its title "Choose the look first, once per video" conflicts with Video Home, where the look is already chosen.
7. Scenes at 1100: the "This beat" fields (On-screen tag, Picture type) are cut off under the footer. The right-panel note "Per-beat override. Checked..." is clipped. The disabled button reads "ext: Subtitles" (clipped). The search field is empty with no label, and "Saved" shows only a dot.
8. Scenes 1440: "Next: Subtitles" disabled is nearly invisible (very low contrast). The beat list shows only 9 of 14 beats with no visible scroll cue. Titles are still ellipsised in the Beats list and in the Voice rail ("Why Rome needed w...").
9. Colour-only status remains in places. The beat-list status glyphs (amber "?" vs green tick vs red minus) are small, about 11 px, and have no words. Strips in the Scenes rail mix hatched, green and clay with no legend on that page. The Home strips use green/clay with only the legend line.
10. Empty areas. Home has about 190 px empty at the bottom and the rail is mostly empty below "About hints". Voices has about 400 px empty. Styles has about 360 px empty. The right panels of Voices, Styles and Script are half empty.
11. Voices list: every row shows the same "rights confirmed" chip and "Use for new videos" text, which carries no differences. The old quality chip with a glyph is gone, so no voice quality is shown in the list.
12. Drawer: the scrim covers the toolbar, so "Quick actions" is clipped at the drawer edge. The red-bordered "Pause" button reads as destructive.
13. Several selects (Voice, Look, On-screen tag) are custom-styled, which is good. The prompt-paste textareas still show a native resize grip at the bottom right (Scenes).
