# Critique D: connection (IA10a/b), login (IA11), card editor (IA12a), diagram editor (IA12b)
Seen: the 5 PNGs listed (IA10a 1440 px version; _1100 not opened). Other IA*.png not opened. Everything below about motion/hover/keyboard is "not visible" in a still unless said.

## IA10a Reconnecting
**Works**
- Single banner under row 2 with the state word, attempt count (3 of 8), countdown, reassurance ("text is kept in this browser"), Try now + Details. Matches the spec (backoff, 8 fails).
- Top-bar status pill ("Offline, not saved") plus banner gives two cues; the amber is paired with a spinner and words (rule 11 ok).
- Page stays visible and readable behind it; paused actions are said in text.

**Findings**
1. HIGH - Paused actions are not visibly paused. "Make clip" / "Make all left", the voice select, Next: Scenes and the Heard-back segmented all look fully enabled. Fix: `aria-disabled` + 50% opacity + tooltip "Needs the server" on every server-bound control; keep local ones (play cached audio, typing) live. Footer "Done ... Nothing blocking" should become "Offline" so Next does not imply progress.
2. HIGH - Inconsistent job state: the right panel still shows a spinner "1 being remade - about 20 s left" and the row 7 chip says "remaking" while the server is unreachable. Anti-slop 10 / honesty. Fix: freeze to "Remake status unknown (offline)", static ring, no countdown; the inline "Remaking ... 0:07" bar must stop its timer. IA10b already admits this clip is lost, so IA10a must not promise it.
3. MED - Countdown has a stray space ("in 4 s" renders "4  s") and is only text. Add a thin 3 px progress sliver on the banner that drains per attempt (transform scaleX, ease-io) so waiting has a shape; announce via `role=status` `aria-live=polite` but NOT every second (announce on state change only).
4. MED - Banner is amber on brown, text ~12 px mono-light grey; contrast not verified, looks marginal. Raise body to 13-14 px and check 4.5:1.
5. MED - Stop-polling rule not visible: banner says "Attempt 3 of 8" but nothing says what happens after 8 and how long (the research says ~90 s). Add "then I stop asking" to the line, or show attempt dots (8 pips, filled as used) which also gives the user a visual limit.
6. MED - "Details" target not shown; should expand inline (last /healthz answer, last error, time since last ok, 401 vs network) and hold the "Copy diagnostics" action for bug reports.
7. LOW - Banner is below row 2, so it pushes content down 44 px on appear (layout shift). Use an overlay slot reserved under row 2 or animate translateY with the content, not a snap.
8. LOW - Distinguish "your internet is down" from "server unreachable": the research saw "Connection lost" after the user went offline. Banner copy is one-size; add `navigator.onLine` branch ("Your device is offline") and skip the Colab advice.
9. LOW (QoL) - Recovery toast ("Back online - reloaded 12 clips") not in the mockup; spec requires it. Needs its own frame, plus the dirty-state handling (anything typed offline is queued, show "2 edits waiting to sync").

## IA10b Server stopped
**Works**
- Best page of the five: one headline, numbered steps in order, one primary action, "Check again" secondary, optional paste-new-link field that auto-reconnects. Honest about what is lost (clip remake) and what is safe (Drive).
- The 3-node diagram (browser / Colab / Drive) shows where the break is with colour + icon + word. Timeline is concrete (timestamps). Polling visibly stopped ("stopped asking").
- Row 1 pill "Server stopped" with a red dot + word; nav stays usable for local things.

**Findings**
1. HIGH - Row 2 shows "2 of 7 steps done" and the full step tabs as if clickable, and Back/Next footer is gone; unclear what is still interactive. Say it: dim server-dependent tabs, or add "You can still read the script and subtitles here (read-only)". A first-time user can't tell if the app is usable.
2. HIGH - "Copy these steps" is a text link with no feedback state shown; make it a button that flips to a check (aria-pressed swap per kit). Also "Open Colab notebook" needs a real URL source (not visible where it comes from; if the notebook is on Drive, say "from your Drive").
3. MED - Left column fits at 1440 but the page is half empty: the lower ~130 px and the right column below "Kept for you" are blank; "Why it happens" rows have no hierarchy (3 identical hairline rows) and are in 13 px grey. Move them behind a "Why does this happen?" disclosure; promote the diagram/timeline. Anti-slop 6 (every element informative) borderline.
4. MED - The timeline is mono-small and the node dots are tiny hollow circles; the last item "This page, still waiting" has no live indicator. Add a slow 1.6 s opacity pulse on that last dot (job: "still alive"), static under reduced motion.
5. MED - Gap in recovery path: after paste link, no visible state for "checking...", "login needed" (health ok but 401 per research), or "wrong link". Needs 3 sub-states on the field (busy/aria-busy, error text, success then redirect to /login with next=).
6. MED - Auto-recovery without user action not shown: should keep one slow background probe (e.g. 60 s) or listen for `visibilitychange`/focus to probe once; research says stop polling when dead, but a single check on tab focus costs nothing. Mention it in the copy ("I check again when you return to this tab").
7. LOW - Diagram "browser ok" dashed X mark is small; the Colab node red outline is good, but make the broken link animate once (draw the dash gap) when entering the state, then still. Motion with a job.
8. LOW - Wasted bottom-left; "Kept for you" warning row (clip lost) deserves a button "Remake clip 7 when back online" (queue). Small QoL, big trust.
9. LOW - No hint of the Colab free-tier idle/12 h limit and the risk note (web-UI rule) from research; fine to omit in UI, but "Keep this tab open" copy should not imply a keep-alive trick. OK as is.
10. LOW - "Check again" and Copy are visually weak next to the clay button; fine hierarchy, but ensure focus ring (not visible in mockup).

## IA11 Login
**Works**
- Actually immersive: moonlit sky, aqueduct arches, a mic as the prop with a pulsing ring; ties to the channel (Rome). Serif headline, mono status line, clay CTA. No purple, no stock hero.
- Session status in the card ("Colab session running, started 14:02, this link works for this session only") is useful and honest.
- Floating labels, show-password eye, username prefilled.

**Findings**
1. HIGH - Composition: the card sits left-of-centre at ~mid height with a large dead area top-left/below, while the mic sits low right and the moon top right: three unrelated focal points. The arches strip (y 465-665) is cut by the card edge and looks like a horizon bar, not an aqueduct. Fix: one axis. Card left, mic's ring and the arch line aligned to the card's vertical centre; or put the mic ON the aqueduct and let the card float over the dark sky region. Let the arches recede (3 depths, parallax) to read as an aqueduct.
2. HIGH - Card has a visible drop shadow and rounded 16 px frame; it is the only "SaaS-card" element in an otherwise flat scene. Anti-slop 4 (shadow only on overlays: a login card is arguably an overlay, so acceptable) but the outline + glow look generic; use an opaque panel with a hairline and let the scene give the depth.
3. MED - Heading "Narration, pictures, captions. One quiet room." is marketing copy on a private tool; the sub line "continue the video you left open" is better. Say the video name when known ("Continue Aqueducts of Rome") only if safe: the page is pre-auth, so do NOT show it (leak). Keep generic.
4. MED - The status line is 10-11 px mono with a tiny green dot; the dot colour-only is ok since words exist. Contrast of the grey mono on #161513 not verified; raise to 12 px.
5. MED - No error/lockout/ logged-out states shown (wrong password shake, 429 countdown, "session expired, sign in again", expired 12 h). Needs 3 frames; the countdown must be text + ring, not colour. Not visible.
6. MED - Props are static in the PNG; the research says animated (waveform speeding on focus, self-drawing aqueduct, gears, dust). The mockup shows none of the waveform; the mic's ring is the only hint. Make the mic reaction be the signature: on password focus the ring pulses with a sine waveform; on submit the "On air" light goes red then the card lifts; on error the mic recoils (one 120 ms shake). Each motion has a job (rule 9).
7. MED - Moon: the crescent is a flat cream disc with an offset dark circle; looks cut-out and its shadow circle outline shows a visible ring. Fix the edge (it shows a thin lit rim on the dark part) or drop it; stars are specks of 1-2 px, fine. Add a slow (60-120 s) moon arc drift only if reduced-motion allows.
8. LOW - Accessibility: eye button needs aria-label "Show password" + `aria-pressed`; autofocus on password if username prefilled; `autocomplete=username/current-password`; Enter submits; contrast of the placeholder labels (floating) ~11 px grey; hit area of the eye < 24 px (looks ~16 px).
9. LOW - "Voice Studio" brand top-left small; no theme/lang control or "forgot password?" help. Add one-line help: "Password is printed by the last Colab cell" (this is the real recovery path for a first-time user; research uses share link + password).
10. LOW - Mobile/narrow viewport not shown. Card must go full width with the mic hidden.
11. LOW (QoL) - Caps Lock warning, remember username (not password), "Keep me signed in for 12 h" statement. Optional.

## IA12a Card editor
**Works**
- True full-screen (rows 1 and 2 hidden), breadcrumb "Scenes / Beat 4 / Title card", Back to Scenes, Save as style, Save to beat (primary), Unsaved indicator, Design | JSON only toggle. Close X at far right.
- Three-column layout is clear: controls left, big live preview centre, JSON right with validity badge, Paste from clipboard / Copy / Apply and "Copy instructions for the AI". Apply explicitly required (good: no half-parsed state).
- Preview helpers: Safe area toggle, 16:9 / 9:16, "Text fits" and "Contrast 12:1" checks, duration "3.0 s from 0:22". "Other cards in this video" strip with "+ New card". Save-as-style with "keep text out" checkbox, saved styles chips.

**Findings**
1. HIGH - It is not "fully custom": only 1 template, 2 layouts, 4/3/4 preset swatches (no colour picker), a font only via JSON, no position/size/rotation/spacing, no image/shape/icon layers, no animation (in/out, hold) controls. User asked for "tools/kits, fully custom". Fix: add a layer list (like the diagram's Elements list) with text, shape, rule, image, icon, number; gradients not (rule 1); a "Custom..." swatch opening a hex/oklch popover; font, size, weight, tracking; position/anchor grid; entrance/exit and duration; per-field "reset to style".
2. HIGH - Style vs card confusion: "Save as style" is both in the top bar and in the right panel, plus a name field defaulting to "Engraved title" (an existing saved style) - overwrite or duplicate? Not stated. Fix: one place; if name exists, button reads "Update 'Engraved title'" with "Save as new" secondary; show a diff ("changes colours, font"). Reuse across videos not visible: add scope toggle "This video / My library (all videos)", and apply a style to many cards at once ("Apply to 3 other cards").
3. HIGH - Panel real estate: left column has ~330 px blank at the bottom; right column too; centre preview ends at y 520 and the "Other cards" strip leaves 170 px empty. The JSON box is 290 px tall and clips ("..."), so a pasted 60-line JSON is unreadable. Fix: JSON in a resizable/collapsible dock, line numbers, inline error markers with line:col, "Format", "Diff vs current", undo/redo; use the empty bottom for a timeline/duration + animation strip.
4. MED - GIF studio not reachable: no "Export GIF" anywhere. Add a top-bar "Make GIF" (or in Save-to-beat split menu) opening the GIF studio with this card as source and preset (see GIF section).
5. MED - No undo/redo, no keyboard hints visible, no zoom/fit for preview, no grid/guides/snap, no "Reset to style". Add Ctrl+Z, Ctrl+Enter = Apply, Ctrl+S = Save to beat, `[` `]` card nav.
6. MED - Hierarchy: top bar has Save as style (secondary) and Save to beat (primary) but also Unsaved changes, Design/JSON, X. Closing with unsaved changes needs a dialog (not shown). "Save to beat" check-mark arrow looks like a dropdown: split-button semantics unclear.
7. MED - Paste flow: invalid JSON, unknown keys, and "AI wrote a different type" states not shown; Apply should preview diff first. "Copy instructions for the AI" must include the schema + the video's look (per feedback #8) and be hidden-instruction based; a small "(i) what's copied" helps.
8. MED - JSON syntax colours green/orange/cream on dark are readable but use green+orange for strings/keys (colour-only?). Acceptable for code; ensure the validity badge has icon + text (it does).
9. LOW - Swatches have no names/aria-labels ("Background: ink"), selected ring only on one; 4 swatches per row are tiny (28 px) with 6 px gaps. 
10. LOW - "Template" select is a native-looking select with a chevron; per rule 12 needs custom listbox, with thumbnails of templates (title, stat, quote, list, lower third).
11. LOW - Animation in this editor not visible: needs Replay (diagram has it; card doesn't), scrub bar for entrance/exit, and a reduced-motion switch preview.
12. LOW - Preview contrast badge says 12:1 but no readout of safe margin vs captions area (subtitle zone overlay missing: add "Captions zone" toggle beside Safe area).
13. LOW - Other cards strip: tiles are plain text, not renders; show true thumbnails, drag to reorder, duplicate.

## IA12b Diagram editor
**Works**
- Same shell as IA12a (consistency good). Elements list with ID chips (src/low/city), Node and Link add buttons, per-element properties (label, shape, position x/y, appears step, animate water level), Engraved/Blueprint looks, "Replay reveal", reveal order strip, status "Matches the Engraved sepia look".
- Preview is genuinely good and informative: siphon with "same level" line; selection handles on Spring.

**Findings**
1. HIGH - Direct manipulation unclear: selection handles exist, but the properties use numeric x/y only; no snapping, drag, grid, align/distribute, zoom, undo. A first-time user cannot tell the canvas is draggable (no cursor/affordance, no hint). Fix: hint "Drag nodes. Shift = snap", visible grid toggle, arrow keys nudge 1 %/ 5 %.
2. HIGH - Edges have no editor: "Links" are in the JSON and a "+ Link" button but the Elements list shows only nodes; no list of links, no kind (pipe), thickness, arrowhead, route (curve) or label controls. Pipe shape ("kind":"pipe") is the whole point of this diagram. Add Links section under Elements (from -> to, kind, label, style), with click on canvas to select.
3. HIGH - "Fully custom kit": only 3 shapes via a native select (tank...), 2 looks. Needs kit palette (tank, pipe, valve, gear, arrow, arch, person, label, terrain/ground line, dimension line) as drawable SVG, one stroke weight; terrain line seems a decoration but is not in the elements list (can't edit); the caption "An inverted siphon..." also not editable here.
4. MED - Duplicate Save as style panel with "Engraved title" name for a diagram (same field value copied from card editor: copy/paste mock bug). Diagram style name must be e.g. "Engraved diagram"; saved styles chips show card styles (Engraved title, Quote, left) which don't apply to a diagram: filter by type, or label what a style contains (colour, stroke, font, kit).
5. MED - Reveal order shows 3 plain boxes with no drag handles, no per-step timing, no "reveal with narration" link (timestamp from voice). Add drag-reorder, per-step duration/ease, scrub bar and "Replay reveal" with progress. Currently Replay uses a "+" icon (it's a plus glyph for a replay action: wrong icon).
6. MED - Same wasted space as IA12a: left 450 px blank, bottom centre below reveal order blank; JSON box clips after 3 nodes (user must scroll to see edges; "edges" cut at line "from low to city"). Make JSON dock taller or collapsible, auto-scroll to selection (click node = highlight its JSON range, and vice versa).
7. MED - GIF studio entry missing, as in IA12a; for a diagram the natural export is an animated reveal GIF; add "Make GIF" with source "Reveal (3 steps)".
8. LOW - Selected-state in list is a brown fill + outline only; add check/shape not colour (fine). Row glyph icons identical for all node types (same icon): use type-specific icons.
9. LOW - "Appears step" stepper 1 with +/-: ok; "step" label dangling after the control. Group as "Appears at step 1".
10. LOW - "Animate water level" is a domain-specific switch hard-coded for this example; generic version: "Animate fill" per node.
11. LOW - Status "Matches the Engraved sepia look" is good (consistency check) but green-check only; add what differs when it fails.
12. LOW - Keyboard: canvas focus, Tab through nodes, Delete removes, shortcut list not visible. Reduced-motion replay shows steps with fade only.

## Cross-cutting: GIF studio (requested; absent from every page seen)
- Needed entry points: card editor, diagram editor, Scenes beat menu, Library clip. Full-screen like editors (same shell: left tools, centre preview, right JSON).
- Left: Source (clip/card/diagram/images), Trim (range slider with frame thumbs), Size (320/480/640/custom, lock aspect), FPS (8/10/12/15/24), Palette (colours 32-256, global vs per-frame), Dither (none/bayer/floyd with scale), Loop (forever/n/ping-pong), Speed, Crop, Presets Small/Balanced/Best + "My presets".
- Centre: side-by-side preview original vs GIF (real encode of a 1 s sample, not a simulated one), frame scrubber.
- Right: JSON (ffmpeg params), live size estimate with the 10 MB cap bar (colour + number + word), time to encode, "Copy ffmpeg command", Make GIF -> progress with elapsed (rule 10), then "Use in this video (stored as MP4)" and Download. Research numbers: 640 px/15 fps ~1.3 MB per 4 s; show these as the estimate base.
- Remind: YouTube does not accept GIF; the studio must say "stored as MP4 in your video".

## Other IA*: not opened (limited budget); consistency only judged from the 5 PNGs: row 1/2 styling is consistent, kit consistent (clay accent, serif, mono labels). Editor shell is consistent between 12a and 12b.
