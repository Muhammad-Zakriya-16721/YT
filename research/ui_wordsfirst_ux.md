# Words-first picture review: UX recommendation (2026-12-02)

Labels: OPENED = page fetched this pass; SEARCH-ONLY = search snippet only; UNVERIFIED = not found / not checked; JUDGEMENT = my design call. n=0 hands-on tests.

## Evidence base (short)
- Descript: thumbnails in the script panel mark where each scene begins; scenes added with `/` or right-click; Replace media in the scene editor. OPENED https://help.descript.com/getting-started/scenes (review/undo of AI edits: page silent; UNVERIFIED).
- Pictory: select scene, preview candidate, then replace. SEARCH-ONLY https://docs.pictory.ai/guides/video-storyboard/update-storyboard-elements
- Lightroom Classic: P = pick, Shift+P = pick and advance (SEARCH-ONLY, Adobe list https://helpx.adobe.com/lightroom-classic/desktop/introduction-to-lightroom-classic/keyboard-shortcuts.html); P/X/U and Caps Lock auto-advance are third-party (https://fstoppers.com/lightroom/keyboard-shortcuts-actually-speed-lightroom-classic-718346), unconfirmed by Adobe.
- Grammarly: keyboard mode to move through suggestions; dismiss shown as mouse click; exact keys not found. SEARCH-ONLY https://support.grammarly.com/hc/en-us/articles/24059143083277
- GitHub PR "Viewed" shortcuts: NOT found on https://docs.github.com/en/get-started/accessibility/keyboard-shortcuts (OPENED); so no claim.
- W3C, all OPENED: 2.5.7 Dragging Movements AA (single-pointer alternative; https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html); 1.4.1 Use of Color A (colour never the only cue; https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html); 4.1.3 Status Messages AA, role=status for results/state, avoid over-chatty alerts (.../status-messages.html); 2.1.4 Character Key Shortcuts A: single-key shortcuts need off/remap/focus-only (.../character-key-shortcuts.html); 2.4.11 Focus Not Obscured AA (.../focus-not-obscured-minimum.html); 2.5.8 target 24x24 px AA (.../target-size-minimum.html); 2.4.13 Focus Appearance is AAA (.../focus-appearance.html); APG: roving tabindex (tabindex 0/-1 + focus()) vs aria-activedescendant are alternatives, grid needs one tab stop (https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/, .../patterns/grid/).
- Not checked: Riverside, Gling, Kapwing inline media, Opus, Captions, Wondershare, ElevenLabs, Notion/Docs, Premiere TBE. UNVERIFIED.

## (a) Document layout (JUDGEMENT)
Centre column ~720 px reading measure, script text at 18 px. Left rail 160 px: beat minimap (one tick per beat, coloured+shaped by status) and progress. Right panel 360 px: detail of the focused beat. Top bar: "Review all" button, progress "42/118 reviewed", filter chips (All / Flagged / Unreviewed). Beats separated by a thin rule; pictures sit in the flow, not floated, so reading order = viewing order.

## (b) Per-beat inline anatomy (top to bottom)
1. Status glyph + beat number (left gutter, 24x24 px target).
2. Script words, with the covered span underlined in the beat's colour-independent style (solid underline).
3. Visual (400 px thumb, 16:9) directly below the first words; type tag overlaid corner: Picture / Diagram / Card.
4. One caption line: source name + licence badge + "x of N candidates".
5. Action row, visible on hover/focus only: Change, Re-search, Edit text.
6. Flag line (only if flagged): one sentence, e.g. "Date mismatch: image 1890, script 1870".
Hide by default: candidate list, search query, crop, timings (side panel).

## (c) Side panel (focused beat)
Large preview; candidate grid (numbered 1-9, current marked); licence/credit/URL; AI reason for pick + AI flags with accept/ignore; search query + re-search; crop/cue region; card text or diagram JSON editor; history (undo list) for this beat; review state buttons.

## (d) Review-mode behaviour and keys
Review all = a focus mode over the same document: current beat gets focus ring and scrolls to a fixed viewport position; others dim. Default order: flagged first, then the rest in script order; "1 of 118" always visible. Export locked until all are Reviewed.

| Key | Action |
|---|---|
| J / Down | next beat |
| K / Up | previous beat |
| A or Enter | Approve (mark reviewed) and advance |
| F | Flag for later (adds note prompt) |
| X | Reject picture (needs new pick), advance |
| 1-9 | pick candidate N, stays on beat |
| C | open candidate grid; arrows move, Enter picks, Esc closes |
| U or Ctrl+Z | undo last action (steps back one beat if nothing on this one) |
| Shift+A | approve and keep position |
| Esc | leave review mode |
| ? | show keys |

Rule of one keystroke per decision: approve, flag, reject are single keys. Because these are character-only shortcuts, they must work only while the review pane has focus (2.1.4 focus-only) and a "Keys on/off" toggle must exist.

## (e) Flag/status set (colour + shape + word; never colour alone, 1.4.1)
| State | Icon | Colour (dark theme) | Meaning |
|---|---|---|---|
| Unreviewed | hollow circle | grey | AI pick, not yet seen |
| Reviewed | check in circle | green | you approved |
| Flagged by AI | triangle with ! | amber | AI doubts it; reason shown |
| Needs pick | square with ? | blue | no usable candidate |
| Blocked | octagon with bar | red | licence/missing file, cannot export |
| Stale | circle with arrow | purple | script changed after pick |
| Changed by you | pencil dot | none, small badge | differs from AI pick (diff) |
Each glyph carries a text label on hover and an aria-label. Keep text/glyph contrast 3:1 vs dark background (non-text contrast: not opened, check 1.4.11).

## (f) Ten interaction rules
1. Script text is the primary object; pictures follow the words they cover. Evidence: pattern in Descript (OPENED), plus the project decision.
2. One keystroke per decision (approve/flag/reject). Evidence: Lightroom P/X/Shift+P (SEARCH-ONLY, partly third-party).
3. Review-all auto-advances after approve/reject; Shift variant stays. Evidence: Lightroom Shift+P (SEARCH-ONLY); the Caps Lock toggle is unconfirmed, so a visible "auto-advance" toggle instead: JUDGEMENT.
4. Candidate is previewed before commit; Esc cancels with no change. Evidence: Pictory preview-then-replace (SEARCH-ONLY).
5. Every change is undoable and shows a "Changed by you" badge versus the AI pick. Evidence: none found for diff UIs this pass (Descript review UNVERIFIED): JUDGEMENT.
6. Status never colour-only: colour + shape + word. Evidence: WCAG 1.4.1 (OPENED).
7. Single-character keys work only with review pane focus, can be turned off. Evidence: WCAG 2.1.4 (OPENED).
8. Document is one composite widget: one Tab stop, arrows (or J/K) move between beats via roving tabindex, `.focus()` scrolls into view; sticky bars must not fully cover the focused beat. Evidence: APG keyboard page + 2.4.11 (OPENED); beat-level choice of roving vs activedescendant is JUDGEMENT (APG does not prescribe).
9. Announce results in one polite `role=status` line ("Approved 43 of 118"), not per keystroke alerts. Evidence: WCAG 4.1.3 + chattiness caution (OPENED).
10. Any drag (reordering candidates, crop handles) has a click/key alternative (arrows, numeric fields); targets at least 24x24 px. Evidence: WCAG 2.5.7, 2.5.8 (OPENED).

## Open risks
Gradio custom HTML must implement roving tabindex itself (APG: authors write the focus code). Densest risk: 118 beats with thumbs; use lazy 400 px thumbs (per ui_plan). Test keys with a real screen reader before claiming AA: not done.
