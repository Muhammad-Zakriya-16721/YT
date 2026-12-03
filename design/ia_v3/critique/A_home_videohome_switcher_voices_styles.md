# Critique A: Home, Video Home, Switcher+menu, Voices, Styles (IA v2 mockups)
Anti-slop numbers = research/ui_kit_spec.md checklist 1-12. Only what is visible in the PNGs is judged; "not visible" marks the rest.
Cross-page note (IA4 Voice used as reference): Video Home says "2 of 7 steps done", IA4 says "1 of 7 steps done" for the same video. Video Home says "12 of 12 voices made", IA4 says "11 of 12 ready" (clip 7 remaking). Scenes glyph is "in progress" on Video Home but dashed on IA4. Fix the data model first, mockups must not contradict.

## 1. IA1 Home
Works: "Continue" hero with named next action and 7-segment strip is the right answer to "what is next"; rows with thumb, one-line status, strip, date are scannable; serif title + mono dates follow the kit; right rail shows connection state (user bug 5).
1. [high] Three-plus ways to make a video: "New video" (top right), "START New video" card with Video/Short, "+" in row 1 (plus Import JSON). First-timer cannot tell which is canonical. Fix: keep the START card for Video/Short choice, make the top-right button a split button (Video | Short) or delete it; "+" stays global.
2. [high] "New video, always blank" is explained in prose ("Always blank...") because of the old bug; it is a bug note, not a UI. Fix: drop the sentence; trust the behaviour, test it.
3. [high] Status is colour-first. Segment strips are green/orange/grey dashes with no labels, shapes or tooltips; the Short row has a lone orange last dash and the Byzantine row an amber third dash, unreadable without colour (anti-slop 11). Fix: strip gets a glyph for the current/blocked segment (triangle/dot) and hover/focus tooltip "Scenes: needs media"; row text already carries the words, keep it.
4. [med] Pills "In progress" and "Needs attention" duplicate the strip and are different amber/orange, hard to distinguish at 12 px. Needs attention has no triangle glyph (Home uses glyphs on Video Home). Add glyph; drop "In progress" pill (default state needs no label, saves noise).
5. [med] Search field duplicates the switcher's search (IA9). Two searches with different scope confuse. Fix: one `/` shortcut focusing this field on Home; switcher search stays for quick jump.
6. [med] Thumbnails are placeholders (flat/striped), 3 of 5 identical-looking; real posters will fix but empty state (no media yet) not designed. Fix: show first beat's frame, else a typographic initial tile with step glyph.
7. [med] Right "STUDIO" rail repeats nav (Voices/Styles/Library are already in row 1), counts are the only new info, and the Connection card is passive text. Fix: merge into one rail showing counts as tab badges; keep Connection card but add a "Reconnect / keep alive" action and idle countdown (GPU 2h 14m has no warning colour at low).
8. [med] Wasted space: bottom ~120 px empty, hero's right card duplicates the row-1 button. Not an issue at 1100 (not shown for Home). Fix: add a "Published" / "Archived" filter row and sort above the list; show the 5 videos plus "Ideas / drafts" from Package metadata later.
9. [low] Row chevron is the only affordance; whole row clickable? (hover not visible). Row menu (delete, duplicate, open at step) not visible; README says row menu exists. Show a "..." on hover/focus, keyboard-reachable.
10. [low] "Short: Concrete that heals" is not marked as a Short in the row (only title). Add a vertical-format glyph.
Motion: row-to-row hover tint only (90-140 ms, rule: no bounce); continue-hero progress fills 480 ms on load; strip segments fill left-to-right once (job: show progress). New video row FLIPs in from the top.
QoL little->big: hover shows row actions; `/` search, `N` new video; Enter on a row opens at its resume step; right-click/long-press = open at step X; drag a script .txt anywhere = new video with script pasted; "Continue" hero remembers last scroll/beat; undo toast after delete; combo: "Continue" auto-chooses the next blocking action (e.g. jump to Beat 7).
Accessibility: placeholders in search look ~3:1 on dark (check); target heights fine (>=32). Focus ring not visible in static mock (not visible; assume spec). Right rail secondary text (#8x grey on dark) is small 12 px, check 4.5:1.

## 2. IA2 Video Home (1440 + 1100)
Works: "Where you left off" is the clearest idea in the set; locked rows grey with the reason ("Unlocks after Scenes"); hints/activity in right rail belong to this video only (user point 6); the 1100 version collapses sanely.
1. [high] Redundant: row 2 already shows the 7 steps with glyphs; this page repeats them as a list with the same glyphs. A user sees the pipeline twice. Fix: keep rows but make them the richer editing surface: each row expands to inline status (e.g. Scenes: mini-strip of 14 beat squares coloured+glyph, Voice: 12 waveforms), so the page adds information row 2 cannot.
2. [high] Locked steps are dead ends. Strict forward is approved, but a locked step should still be peekable (read-only preview, "what you will do here"). Fix: "Preview" button on locked rows opens a read-only view or a popover of what it needs.
3. [med] Progress bar in the hero has no number ("5 to go"); the line says "5 beats ... 1 AI label ... About 10 minutes" but the bar is unlabelled and 2/3 grey. Add "9/14" mono at the right and aria-valuenow.
4. [med] "Hints for this video" and the hero say the same thing (beat 7 AI label). Duplicated information. Fix: hero = the single next action; hints = only things not in the hero (warnings with dismiss/snooze).
5. [med] Right rail "Look: Engraved sepia", "Narrator v2" are plain text. Power user cannot change voice/look/subtitles/format here though user feedback says per-video look is chosen first and injected. Fix: each is a dropdown/link; stale warning when changed after Scenes.
6. [med] 1100 version: steps 7 cut off below the fold (Package missing), rail pushed to the right at 720 px; no icon labels hidden-state shown. Package row must stay reachable; check height.
7. [low] Title appears 4 times (switcher, row 2, H1, breadcrumb-like). Spec says keep two. Drop the H1 repeat or make it editable inline (rename).
8. [low] "Open" on completed rows is low-emphasis text; "Continue" is a button. Fine, but Open needs a visible focus state and a chevron (not visible).
9. [low] "1:24 est." mono; "Output 16:9 draft" - no link to Render. Add "Edit".
Motion: active row has a 3 px clay left border sliding on arrival (300 ms); locked row shakes 2 px + toast reason on click (job: feedback; reduced motion: no shake); check draw when a step completes; hero bar tracks (480 ms).
QoL: Click anywhere on a row = open; "Run everything that can run" combo (e.g. auto-generate missing voices, auto-search missing media) button in the hero; keyboard 1-7 jumps; copy video JSON/AI instructions button in rail (user wants every section to have JSON + docs + AI instructions: not visible here; add a "..." with "Video JSON, docs, AI instructions"); duplicate video; estimated time per step.
Anti-slop: row list on hairlines is right (4). Not bad otherwise.

## 3. IA9 Switcher + plus menu (overlays on Scenes)
Works: search with `/` hint, per-row "where this opens" (Video home / Scenes), current marked, explanatory footer line, status pill + glyph-less chips; the plus menu has two verbs and an import.
1. [high] Opened both menus at once only for the mockup; fine, but they overlap the Row 2 breadcrumb and hide "Back/Home" - real overlays must not touch each other; one at a time, plus menu must close on switcher open.
2. [high] Wrong target on switching: row 2 shows "Video home" for Pantheon (voice 3 to hear) but says "Voice" in status; row 3 "Scenes". The destination label is derived and correct, but the user cannot override. Fix: row hover shows secondary options "Open at: Video home | Scenes | Voice" (the "free return to done steps" principle) and a modifier-click = Video home.
3. [med] Status pills are coloured text + border without glyph (anti-slop 11): "Published", "Needs attention", "In progress" same shape. Add the glyphs used in row 2.
4. [med] Thumbnails 38 px are low-information; sub-line truncation ("the 400,000 ...") hides the differentiator. Use two-line title or widen to 420.
5. [med] Plus menu description "Vertical 9:16, up to 60 s" fine; no "Duplicate current video" or "New from template (same voice+look)" option. Add: combo "New video with this look and voice".
6. [low] The `/` keycap in the search suggests focus shortcut but the field is already focused; show `Ctrl K` global instead. Arrow keys / enter hints missing.
7. [low] Footer text 12 px grey on dark: contrast likely ~4:1; raise.
Motion: origin-aware scale .96 + 6 px from the trigger; highlight bar slides between rows (transform), no stagger (spec); exit 130 ms; results FLIP on filtering.
QoL: recent first, pinned videos; arrow-key + Enter; type to filter; Shift+Enter open in Video home; undo on switching while a render runs (warn "a draft is rendering in X"): not visible. Show running jobs per video (badge) - important for GPU.
Accessibility: combobox pattern per spec; the underlying page must get `inert`/aria-hidden (spec says no inert: weakness).
Inconsistency: row 1 switcher label "VIDEOS Switch video" on global pages reads like a button caption, while on video pages it shows the title with a green underline progress. Fine, but label "Switch video" on Voices/Styles suggests nothing is selected; show "No video open" or last video name greyed.

## 4. IA13a Voices
Works: left-aligned list on hairlines, per-voice waveform preview + play, quality chip with glyph + word (right), "used in" counts, helpful drop zone, right detail with sample generator; "For a good voice" tips are information, not decoration.
1. [high] Waveforms are fake-looking identical-sized bars at equal gaps and not clearly different between voices; with play button already in the row, the waveform adds no information. Fix: show a real tiny waveform only when playing, otherwise show duration/sample length and tags; or make it a scrubbable progress.
2. [high] First-timer path for "make a new voice" is split into 3 buttons (Import audio, Record, Make a new voice) plus a drop zone. Unclear which is which: "Make a new voice" probably means wizard that does both. Fix: one primary "New voice" with a chooser (Record / Upload / Clone settings), drop zone stays as shortcut.
3. [med] Right panel title "NARRATOR V2 Default" is the selected row but the selection state is only a clay border; keyboard selection state and row hover not shown. Add aria-selected + focus ring.
4. [med] "Try a sentence" textarea has a resize grip and a "~3 s" estimate floating beside Make sample; the result has no place (no audio output visible). The mock gives no state for "making sample..." (spec: equaliser + elapsed). Missing.
5. [med] Quality chip "a little hiss" has a triangle: good, but no action. A power user wants "Clean with denoise / re-record" next to it. Tap to see details (not visible).
6. [med] The right panel is half empty under the actions; hidden voice parameters (advanced voice options the user asked for in every step) not reachable: add "Advanced" disclosure with all params + JSON/docs/AI instructions.
7. [low] Rights field ("Own voice") is plain text; this matters for AI disclosure - make it an editable select with the legal text on hover.
8. [low] 560 px of empty canvas at the bottom; tips row could be an empty-state for first-time users only (collapse after 1 voice).
9. [low] "...", trash icon with no label; delete confirm pattern (dialog) implied; trash next to Set as default invites mis-click. Move to the row menu (README says deletes live in menus).
Motion: play button press .9 (icon button), play -> pause two-icon swap; waveform sweeps a playhead as it plays (job: feedback); row play pauses other voice (continuity); import drop zone border animates on drag-over (dash march, 300 ms); equaliser appears in the row while a sample is being made. No hover lift on rows (4/9).
QoL: space = play selected; up/down arrows to change; A/B compare two voices on the same sentence (combo: "Compare with v1"); "Set as default" via double-click on row; show which videos use it (click "used in 4" opens the list); duplicates warning; bulk record prompts (script to read, with level meter); paste a voice JSON.
Accessibility: waveforms are decorative, mark aria-hidden; play button 32 px ok; "good quality" green vs "a little hiss" amber has glyph + word: pass.

## 5. IA13b Styles
Works: three sub-tabs (subtitle, channel looks, card/diagram) with counts; each look has name, palette chips, "used in N videos"; right rail shows visible prompt prefix and a lock row for hidden AI instructions: directly addresses user point 8.
1. [high] Four identical large "Aa" cards in a row with shadow-less borders is the anti-slop grid (anti-slop 4, mild): equal weight, identical arch silhouette, only colour differs. The arches illustration is the same graphic on every card so it carries no information about the look. Fix: a table/list with a live preview strip for the selected one; or preview with the real sample frame generated by the look.
2. [high] Subtitle styles and card styles are on the same page as channel looks but have wholly different editors (live subtitle editing, cards full-screen). Only the Channel looks tab is mocked: the other two tabs not visible; the user must be able to see how a look affects cards/subtitles. Fix: show "Applies to: prompts, cards, diagrams, subtitle default" with links, and let a look carry a default subtitle style (already: "Default subtitles Warm serif") - make it a link.
3. [med] Hidden AI instructions are locked behind "Edit" and the text says "4 lines for the image AI". User asked these be hidden in the app but copied with prompts; a power user needs to see and test them. Fix: "Show" with a warning and a "Test prompt" that previews the combined prompt that will be copied.
4. [med] "Duplicate" is the primary-looking button while Edit is a tiny link at the top; wrong hierarchy. Make Edit the primary, Duplicate secondary; add "Set as default", "Paste JSON", "Copy AI instructions".
5. [med] Used-in counts are not clickable; selected card (clay border) plus "Default" pill ok, but there is no way to set another as default from the card. Hover menu.
6. [low] "Used in 1 video" colour is grey on dark at 11 px: contrast. "Not used yet" is the same grey; OK.
7. [low] Palette swatches 4 colours; no names/hex, colour-only. Show hex on hover/focus and copy.
8. [low] 400 px empty below; no "Import look from image / from video frame" (combo: extract palette + prefix from a reference image).
9. [low] Title wraps "Engraved sepia" onto 2 lines because the Default pill steals space; move pill to the right panel only.
Motion: tab underline slides (300 ms, transform); card hover = colour only; selecting a look: right rail cross-fades 200 ms; "Aa" preview swaps font with no animation. Applying a look to the current video: toast with Undo.
QoL: arrow-key selection; "Use for this video" button (when a video is open); live prompt preview; compare two looks side by side; export/import JSON; version history; "make from my current video's frames".
Inconsistency: Voices and Styles both use a right inspector with an uppercase label + Default pill but Styles puts the action row at the bottom with a different button order (Duplicate wide + trash) than Voices (Rename, Set as default + trash). Unify action pattern across both. Page header alignment: Voices content column begins at x=60 and Styles at x=40 (Home also 40): inconsistent gutters.

## Global notes across these pages
- Gutter/column inconsistency (Voices x=60 vs Home/Styles x=40). Title sizes match.
- Row 1 is dense: 5 tabs + switcher + plus + saved + bell + theme + Paste JSON + info = 13 targets; the gear is a Sun glyph that reads as a theme toggle (README says gear = motion/theme popover; icon is the sun: fine) while "Settings" tab exists: duplicated. Paste JSON is unlabelled in meaning on pages without a target (Voices, Home): what does it paste? Make it contextual ("Paste video JSON" on Home).
- Bell has an orange unread dot and no panel mocked; Activity/Jobs tab candidate (user said think carefully): visible gap - no global jobs surface to see GPU voice jobs across videos. Not visible.
- "Saved 14:31" is static text; add state "Saving..." / "Offline, not saved" with glyph.
- Anti-slop scan: 1 pass (flat, one clay accent); 2 pass; 3 SVG icons pass; 4 partial fail on Styles cards; 5 pass; 6 pass (arch silhouettes are decorative but informational-ish: fail on Styles); 7 pass; 8-9 not visible (motion); 10 working loader seen only in IA4 (remaking line, good); 11 fail on Home strips, switcher pills; 12 not visible (native-look dropdown replaced by custom in IA4: good).
