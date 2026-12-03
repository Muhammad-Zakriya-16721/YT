# r2_H: Section Inspector consistency critique (fresh pass; sources: RULES.md, user_feedback_2026-12-03, spec/section_inspector.md, login_colab_gif.md s1,2,4, 15 PNGs)
Only what is visible in the PNGs. "Not visible" = absent from every shot I was given. Severity: [H] [M] [L].

## 0. Cross-cutting verdict (read first)
Verdict: the Inspector is a real, well-built component in 4 shots (Voice, Subtitles, Scene, Render). It is NOT yet "one universal Inspector reused everywhere": Card editor, Diagram editor and GIF studio each ship their own different right panel, and several promised elements appear nowhere.
Consistency matrix (what the user asked for -> where visible):
- Form: Voice (17), Subtitles (18, left col). Card "Layer", Diagram "Link", GIF "Options" = renamed, different footers.
- JSON: only Subtitles (full tab, line numbers, validation). Card/Diagram show a read-only "JSON PREVIEW" box instead; GIF/Voice/Scene/Render JSON tab never shown.
- Docs: only Voice (17b). Not shown for Subtitles/Card/Diagram/GIF/Scene/Render.
- Copy AI instructions: only Scene (19). Card shows a tiny link "Copy AI instructions"; others not visible.
- Presets: header select on 4 inspector shots; Card has "Saved card styles" + "Update style / Save as new style"; Diagram "Update design"; GIF has a left preset list. Three different preset UIs for one concept.
- History: only Render (20). Reset/Diff/Undo footer: 4 inspector shots; absent on Card, Diagram, GIF (Card/Diagram have a lone Undo under the canvas).
- Not visible anywhere: Redo, preset rename/delete/duplicate/export/import, "used in N videos", "overrides default" chip, token total, paste-answer box + diff preview, unsaved-changes prompt (Apply/Discard/Keep), loading skeleton, offline inspector state, focus ring, Ctrl Enter / Ctrl S hints on buttons, per-field Reset (hover only), Default-scope confirmation.
Numbered cross-cutting defects:
1. [H] Three editors (Card, Diagram, GIF) bypass the universal panel: different tab names (Layer/Link/Options vs Form), no History tab, no strip (scope/validity/changes), no Reset/Diff/Apply footer, different primary ("Done, use this card"). Fix: they keep a canvas but the right column IS the Inspector (docked mode of V3_18), tab 1 renamed per page only by label; the strip and footer identical.
2. [H] Docs/Form drift is already visible: Voice Docs table lists 5 fields (speed, cfg_value, steps, pause_after_s, seed) but the Form has pronounce and normalize and no seed; Diagram JSON has "pressure": true but the Link form has no pressure control; Card JSON has "animation" but the Layer form has none. The footer claim "cannot disagree" is false in the mockups. Fix: generate all from one fixture and add a test that lists form keys == docs keys == JSON keys.
3. [H] Width/mode contradictions with spec: 1440 drawer is 560 on Voice/Scene but ~480 on Render (20); 1920 (17_1920) shows a scrim + 560 px overlay, not the specified docked 720 pane that pushes the page (the page does reflow, hiding the right rail under the drawer, which is neither mode). Fix: one width table, one mock per width, re-shoot.
4. [M] Step count inconsistent (R15): Render 1100 says "STEP 6 OF 7" and shows 4 steps without Look; Render 1440 says "STEP 7 OF 8". Voice tab count "11/12" (10a, 17) vs "12/12" (19) vs footer "12 clips made" vs "11 of 12 clips ready" (10a). Fix: one fixture, one number.
5. [M] Reset is ambiguous (to saved? to default? section?). Footer has one Reset plus Diff plus Undo. Fix: split menu "Reset to saved / Reset to channel default", label what Diff compares (and merge Diff with History table, they duplicate).
6. [M] Apply is the clay primary inside the drawer while the page already has Next (R10 satisfied only because the scrim hides it); Apply enabled with "0 changes vs saved" (19). Fix: Apply disabled at 0 changes with reason (R18).
7. [L] Section owner line is formatted differently per shot: "VOICE · NARRATOR V2", "SUBTITLES · WARM SERIF", "SCENES · BEAT 3", "RENDER · 3 CHANGES" (a count where others have an owner). Fix: always "<STEP> · <owner>", changes count only in the strip.
Missing QoL (justified): (a) "Compare presets" two-up diff, because the user saves styles for reuse; (b) "Apply to all beats / all paragraphs" scope selector for beat and paragraph sections; (c) validity badge on every tab, not only JSON (18 does this once); (d) deep link "Copy link to this field" so the AI instructions can name a key path; (e) a visible "Why disabled" tooltip pattern (R18) on Apply.

## 1. Voice inspector (V3_17, V3_17b docs, V3_17_1920)
Works: drawer over the live page, form fields have label + mono key path + doc line + clay changed bar; tab row with 5 tabs, icons + text; strip shows Valid + "3 changes vs saved" (text + tick, not colour only); footer Reset/Diff/Undo left, Save as preset/Apply right; Docs tab has search, Copy docs as text, recipes with "Apply as preset".
1. [H] Docs table incomplete (see 0.2): pronounce and normalize missing; "seed" in docs but not in Form.
2. [M] Docs columns cramped: "Example" wraps to 3 lines, "0.7 - 1.4" and "0 - 99999" break across lines. Fix: min column widths, use no-wrap ranges, drop Example into the row below on 480 px.
3. [M] Inconsistent slider presentation: Speed shows 0.7 / 1.00 / 1.4 under the track; Voice similarity shows "2.0 · range 1.0 to 3.5" as a text line with no min/max ends. Steps and Pause are steppers with range only in prose. Fix: one pattern: control, then "min - max, default x" line in mono.
4. [M] (i) appears only on Voice similarity, and its explanation is already printed below it; R5 wants (i) where meaning is not obvious, but the always-visible doc paragraph per field makes the list very long (the 6th field "Years and numbers" is already cut at the footer). Fix: docs paragraph collapsed to one line + "More", (i) not needed then; show 8+ fields without scroll.
5. [M] Changed marker = 2 px clay bar only, plus the count in the strip. Per-field Reset is not visible (hover only), so a keyboard/touch user cannot find it. Fix: small "changed - reset" text button at the field's right when changed.
6. [M] Key path in mono at 11 px grey (#8a8680 on #1c1a18 approx) is low-contrast; it is the thing the user pastes to an AI. Fix: raise to the secondary text colour and make it click-to-copy.
7. [L] Expand and Close icons ~16 px glyph in a header with the title above and the preset select squeezed top right; preset select is wide (190 px) vs the title. Fix: put preset row under the title; give icons 32 px hit boxes visibly.
8. [L] 1920: wasted width. Form column lines run ~520 px and still scrolls vertically; docked 720 would let a 2-col form. Dead space on the left page is acceptable but the right rail of the page is hidden.
9. [L] Background page is dimmed but "Make clip" shows "G" key hint while the drawer is open, and the hint bar is visible; fine, but single-key shortcuts must be disabled while the drawer has focus (R12) and the mockup does not say so.

## 2. Subtitles inspector, full-screen (V3_18)
Works: split Form + JSON is exactly the user's "JSON beside the form"; line numbers, syntax colours, error line tinted + glyph + text (not colour only); error message names line, field, range and a fix; error badge "1" on the JSON tab; Copy JSON / Paste JSON / Format; "Form and JSON stay in sync. Unknown keys are kept" note.
1. [H] The whole point of Subtitles (user: "full live review/editing, colours, style, pacing, words") is a LIVE preview; the full-screen mode has no video/subtitle preview at all. The right half below the JSON is empty. Fix: top-right pane shows a 16:9 preview with current line and a play/scrub bar; JSON below it (or collapsible).
2. [H] Strip is broken: the "Applies to / 1 error / 3 changes" strip is a floating box x 280-1160 centred over a two-column layout, with a visible different background block (x 280-1160, y 120-168), not spanning the width. Fix: full-width strip.
3. [M] "Fix to 17" is inline red text, not a button as spec'd ("Fix to <suggestion>" action). Fix: real button with focus ring.
4. [M] Form column does not say JSON has errors (spec: form shows "JSON has errors"). It still shows Reading speed 17 as valid while JSON says "fast". Also the form's red text "Characters per second a viewer must read." is the doc line coloured red, not the error. Fix: separate error line below the field.
5. [M] Active tab is JSON (underline) yet Form content is also visible: ambiguous what Form tab is now. Fix: in full-screen mode label the left column "Form" and hide the Form tab (tabs: JSON, Docs, Ask AI, History apply to the right pane).
6. [M] Highlight mode (Off/Word/Karaoke/Underline/Pop) is an unexplained domain term and RULES R5 names it explicitly, but there is no (i). Add (i) with an example.
7. [L] Compact "Style/Pacing/JSON/Docs/Ask AI" tab set from the spec is not the same as the 5 tabs here (Form/JSON/Docs/Ask AI/History): spec contradicts itself; the shots show the second. Decide one.
8. [L] Dead space: bottom of right pane (y 710-840) and bottom of left list; the form stops at Fade with no Position, Box, colour (#e6b48f appears in JSON but there is no swatch field in the form: JSON has "highlight.color", "box.on", "position", the form shows none of them; again form/JSON drift).
Missing QoL: word-level pacing timeline ("pacing" is a per-word thing; user said words); contrast checker for subtitle colour vs a sample frame; "copy style from another video".

## 3. Scene inspector, Ask AI tab (V3_19)
Works: pick what to include as large cards; each card says what it is and what it does; hidden-preamble variants (strict JSON, image AI) are named; "Copy instructions" is the primary, "Copy blank JSON template" secondary; token count for the first card (2.1k).
1. [H] R13/spec conflict: the preview box prints "hidden preamble (not shown in the app, copied) Reply with one JSON object...". If the Ask AI tab counts as Advanced it must be labelled so; otherwise the preview exposes the preamble. Fix: preview collapsed by default behind "Show what will be copied (advanced)".
2. [H] Selection state is border colour only: two cards have a clay border, two do not; no checkbox, tick or aria text (R9, and spec says "checkboxes"). Fix: visible checkbox + "Included" word.
3. [M] Spec lists 4 hidden-preamble variants (strict-JSON, image-AI, video-AI, review); only 2 visible. Not visible: video AI, review, editable task template with {beat}/{video} placeholders, "Paste answer" box with diff before applying. The tab claims to be the whole Ask AI flow but the round trip (paste back) is missing; it is below the fold at best. Fix: two-step layout: 1 Copy, 2 Paste answer, with step numbers; sticky.
4. [M] Token estimate only on the first card; no total. Fix: "Copied text: ~2.4k tokens" next to Copy.
5. [M] Both "Schema + field docs" and "Task wording" show selected but "Hidden preamble: strict JSON" is NOT selected, yet R13/R17 says the preamble "is always copied when chosen" and the preview begins with it: preview contradicts selection. Fix: preview must reflect the checkboxes.
6. [L] "Valid" and "0 changes vs saved" with Apply enabled (see 0.6). Strip on an Ask AI tab is noise; show it only on Form/JSON.
7. [L] Beat Form not shown, so "beat settings" has no visible form at all; cannot judge schema reuse for media (kind/on_screen_tag fields only appear in the schema snippet).
8. [L] Page behind: "Next" in footer clipped at 880 by the drawer, fine. "Make a diagram"/"Make a GIF" buttons appear on the page too: GIF entry points are page buttons, not Inspector sections.
Missing QoL: "Copy for Claude" vs "Copy for image AI" as one-click presets (the user said Claude produces animations, image AIs know nothing of the app); remember last checked set per section; "Insert the look block" toggle (R17) not visible here although the preview shows no look block.

## 4. Render inspector, History tab (V3_20 at 1440, V3_20_1100)
Works: History = diff table (setting, saved, now) in mono, versions list with Restore/Load, presets listed with date, footnote "keeps the last 20". Tabs scroll fine at 1100 (all 5 visible).
1. [H] Diff table says "CHANGES VS SAVED · 3" but lists 5 rows; two rows (quality.resolution 1080p -> 1080p, subtitles.burn_in true -> true) are unchanged. Changed values are distinguished by clay colour only (R9). Fix: only changed rows, a "was -> now" arrow glyph, or a leading "changed" column; maybe "Show unchanged" toggle.
2. [H] A draft render is running behind the drawer (64%, Cancel). Nothing says whether Apply affects the running render or the next. Fix: banner in the inspector "Applies to the next render" when a job runs.
3. [M] 1100: header collapses: title "Render settings" wraps to 2 lines, "RENDER · 3 CHANGES" eyebrow, preset select pushes; drawer is ~480 as spec but the page behind shows "STEP 6 OF 7". See 0.4.
4. [M] Versions list mixes unsaved state, a version ("Draft 1 settings") and a preset ("Preset YouTube 1080p") in one list with different verbs (Restore vs Load). Fix: two groups, versions vs presets; show who/when ("14:31, by Apply") and let the user pick two versions to compare. Restore and Load are 12 px text links, hit target under 24 px (R12).
5. [M] Quality.crf and loudness_lufs are in the diff as raw keys and the Form (not shown) presumably shows "Draft/Final", so the History tab is the only place the user sees what Final means in numbers. Fine, but add the plain label (Quality, Loudness) before the key.
6. [L] Title wraps differently from other shots because the eyebrow "RENDER · 3 CHANGES" occupies the owner slot (0.7).
7. [L] Dead space: below the presets note, 40% of the panel is empty; Undo/Redo history list could fill it.
Missing QoL: "Restore only this field" from a diff row (the per-field reset the spec wants); "Export diff as text" for the AI.

## 5. Card editor (V3_12a)
Works: three-column editor, layers list with eye toggles, kit icons, saved card styles with "N videos" counts, snap/drag hint line, cards-in-this-video strip, "Edited, not saved" state is text + amber.
1. [H] Not the universal Inspector (0.1). The right panel is "Layer | JSON | Docs | Ask AI": History missing, no Apply/Reset/Diff, no strip, preset affordances are three stacked buttons and a link.
2. [H] "JSON PREVIEW" is a second, read-only JSON surface under the Layer form AND there is a JSON tab AND a link "Open full JSON editor": three routes to the same thing. Lines are clipped on the right ("size": 46 then cut); R1 forbids clipping. Fix: remove the preview, keep the tab; add a "diff vs saved" chip.
3. [M] Bottom links "Open full JSON editor" and "Copy AI instructions" sit at y 877 on a 900 px screen with no padding, 12 px grey, easy to miss; the user specifically asked for these as first-class. Fix: put "Copy AI instructions" as a button in the header next to Paste JSON.
4. [M] Kit icons (frame, text, image, box, star, grid) have no labels or visible tooltips: icon-only, 36 px, ambiguity (star? grid?). Palette swatches ("Palette from the look") unlabeled, colour-only (R9).
5. [M] The animation chip "Animation: fade in 0.4 s, hold 4 s" uses a warning-like amber pill with an invisible-edit affordance; amber means "edited/warn" elsewhere. Fix: neutral chip with pencil glyph; open the Animation section of the Inspector.
6. [M] Undo sits under the canvas, no Redo, and the hint line wraps to 2 lines against the Make GIF chip; the status "Edited, not saved" is in the header but "Done, use this card" is the only commit; saving a style is a separate flow: unclear whether Done also saves.
7. [L] Dead space: canvas column from y 620 to 900 is empty; left panel below Starting points empty. The canvas could be larger (16:9 at 718 px is small at 1440). 
8. [L] Layers: no drag handle for reorder, no lock/duplicate, no per-layer name edit visible. Eye icon has no label for assistive tech (not visible).
Missing QoL: align/distribute and safe-area guides (title-safe), "match the Look" fonts, and a "swap to subtitle position" test: the card editor does not show the subtitle safe area.

## 6. Diagram editor (V3_12b)
Works: Kit + elements list + reveal order is a genuinely good model; Route segmented, arrow head segmented, toggle with sub-line "animates in GIF and video"; Save as design; selected element highlighted.
1. [H] Selection mismatch: left list highlights "Link: source -> valley (pipe)" but the panel header reads "LINK: VALLEY -> CITY" and the JSON preview is valley -> city. One of them is stale. Fix with the fixture.
2. [H] Canvas rendering defects: the link stroke overlaps the City node's label (the pipe ends at the node's left border and runs through "City" glyphs); Source node's right edge is hidden by the pipe; the Valley node itself is not drawn (only a V); the dashed line at the bottom is unlabeled. Fix: draw node boxes above links, route to the edge midpoint, label the dashed line (ground level?).
3. [M] Same as card: not the universal Inspector (0.1); JSON PREVIEW box + JSON tab duplicate; JSON has "pressure": true with no control in the form.
4. [M] Large dead space: the canvas occupies y 70-473 and everything below (y 520-900) is empty in the centre column; reveal order is stuffed into the left column instead. Fix: canvas taller, with a reveal timeline under it (also Space plays it, but no play control is visible).
5. [M] "Show water flowing" toggle promises animation but the preview is static; no preview play and no time scrubber. R4/R9 on state: toggle state is clay fill only; add "On".
6. [L] Thickness stepper shows 3 while the stroke looks 10 px; units unlabeled.
7. [L] Reveal order: numbered text list, no drag handles, no per-step duration, no "step 3 of 5" focus link back to the canvas.
Missing QoL: auto-layout button; "copy diagram as AI prompt" (an image AI does not know our design language: R8/user bug 8); export as SVG.

## 7. GIF studio (V3_15)
Works: sources cover all three meanings (card/diagram, pictures in order, clip) plus upload; presets with size estimate; trim control with start/length/max; honest note that YouTube does not accept GIF; size estimate with "Under the 10 MB limit" (tick + text).
1. [H] Preview pane is broken/empty: a flat brown band across the top third and four dim arch silhouettes; the "preview 480 px - 12 fps - loops" chip overlaps it. This is the one thing the page exists for. Fix: real frame, or a skeleton labelled "Preview needs the server".
2. [H] Not the universal Inspector (0.1): Options | JSON | Docs | Ask AI, no History, no Reset/Diff/Apply; "Advanced" link in the centre opens (presumably) another panel.
3. [M] Misalignment/clipping on the right: segmented Width (x 1083-1427) and Frame rate/Colours (x 1083-1428) are ~10 px wider than the Make GIF/Download buttons (right edge 1418); right panel edge at 1440 leaves no margin; looks like overflow.
4. [M] Presets (Small/Balanced/Best/My loop) live in the left column, not in the header preset select used on 4 other shots: third preset UI; "My loop... saved" tag is plain grey text.
5. [M] Estimated size bar fills ~10% of the track with no scale/labels (10 MB cap?), static (R4 wants animated, labelled progress); numbers "0.9 MB / 36 / 256" good. Trim strip is empty: no thumbnails/waveform so trimming is blind.
6. [M] (i) only on Colours; Dither and Palette ("Per clip (best)", "Bayer (small, patterned)") are opaque terms and need help (R5).
7. [L] Segmented selected state = slightly lighter fill, weak contrast (<1.3:1 against track); Loop/Ping-pong/Reverse chips: selected = clay ring only.
8. [L] "Use in this video (as MP4)" is a centred text link under two buttons: it is the main outcome for the video; make it the primary and move "Make GIF" to run action.
Missing QoL: "Make GIF" progress (the loader/ledger from R4 not visible); fit-to-size auto setting ("shrink until under N MB"); in-product "use as lower-third loop" with alpha is out of scope for GIF (256 colours, no alpha): tell the user.

## 8. Connection states (V3_10a reconnecting, V3_10b server stopped)
Works: honest state (countdown frozen to "unknown" / "No countdown while the server cannot be reached"); one banner with "Try now"; modal gives three numbered steps, "Open the notebook", "Steps copied", "Check again", plus a mono diagnostics line; top-bar chip text changes.
1. [H] 10b still shows the hint bar "What is next ... Next is Look" and "Why this order?" while offline: violates R16 ("absent on offline pages"). 10a correctly replaces it with the banner.
2. [H] 10b is a modal that blocks the page while the copy says "You can read everything here". Fix: non-modal banner or modal with "Keep reading" and Esc; no close control visible.
3. [M] Top-bar status is a coloured dot + text, no glyph (R9 wants a glyph shape): amber dot vs red dot differ by colour only. The chevron next to it is unexplained.
4. [M] Numbers disagree: footer "12 clips made, 9 heard back" vs panel "11 of 12 clips ready" vs tab "Voice 11/12". The footer says "Missing Nothing blocks you." (grammar and wrong label for "Missing").
5. [M] R11/R18: "Make clip" shows a clay outline but dimmed with a keyboard chip, "Make all that are left (1)" dimmed, "Listen through" bright: unclear which are disabled and none shows why. "Next: Look" is bright clay in 10a and dimmed in 10b with the same state; footer primary must be disabled with a reason when a job is unknown.
6. [L] Diagnostics line "last contact 14:41 checked 8 times stopped polling" has no separators; use " · ".
7. [L] Banner and chip both say "Reconnecting" (redundant but fine); banner text 13 px on amber/brown contrast looks adequate; "Try now" ghost button size ~24 px.
Missing QoL: the Inspector's behaviour offline is not shown (Form is client-side and should still open): add a shot; offline "Copy last known state as JSON".

## 9. Login (V3_11, V3_11b error, V3_11c lockout)
Works: no server status on the page (R19 pass); flat card, no blur (R8-2 pass); floating labels, clear focus ring, specific copy ("3 tries left", countdown 0:28, "wait doubles"); one primary; strong identity (waveform, aqueduct line art, sun ring) that matches the channel.
1. [M] Prop count: sun ring + gear + aqueduct + waveform + dust motes. RULES R8-6 allows ONE prop (sun ring). Either amend the rule or cut the gear (top right, corner decoration with no job: R8-9).
2. [M] Card jumps vertically between states (top at y 218, 202, 181) as content is added: layout shift on every error. Fix: reserve the message slot.
3. [M] Lockout: submit button drops to ~40% opacity (R18 forbids a 40%-opacity-only disabled primary); the reason is in the adjacent box but there is no aria-describedby visible; error box has no glyph. 11b error is red text only, no icon (colour + words is OK, glyph missing for R9).
4. [M] Missing: where does the user find the password? The notebook prints it; the page says only "The link and password are private". Add "Find them in the notebook output". Also no show-password toggle, no Caps Lock warning.
5. [L] "This page works only with JavaScript on" is shown to everyone; put it in <noscript>. 11-12 px grey helper text low contrast.
6. [L] Aqueduct line art passes behind the lower card edge; in 11 the lines read through to the card's bottom edge (z-order looks right, but the card's bottom border and arch tops collide at y 680-690).
7. [L] Heading label "PRIVATE WORKSHOP" 10 px tracked caps clay on dark: small.
Missing QoL: cooperative copy for the 12 h session expiry (login_colab_gif: sessions 12 h): "Signed out after 12 h, work is on Drive" page; a "Remember this device" decision is deliberately absent (fine).

## 10. What to do next (prioritised, 6 items)
1. Replace the right panels of Card, Diagram and GIF with the real Inspector in docked mode (the user asked for ONE component).
2. Generate Form, JSON, Docs and AI copy from one fixture per section and screenshot all five tabs for each of Voice, Subtitles, Scene, Render (today: 1 tab per section).
3. Add a live preview to Subtitles full-screen; fix the broken GIF preview.
4. Fix diff/selection mismatches (Render diff rows, Diagram selected link, step counts, 11/12 vs 12).
5. Re-shoot 1920 as a docked 720 pane; unify 1440 width to 560.
6. Add the missing promised pieces: paste-answer + diff, preset manager (rename/delete/export, used in N videos, overrides-default chip), unsaved-changes prompt, Redo, per-field Reset visible.
