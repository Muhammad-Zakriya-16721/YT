# Spec: Subtitles live studio
Mockup: `html/V3_06_subtitles.html` (+_1100, `V3_06b_subtitles_compare.html`, `V3_18_inspector_subtitles.html`). Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Choose or build a subtitle style while seeing it on the real beat frame, with per-word editing and timing, A/B compare, pacing, saved styles and JSON.

## Entry / exit
Unlocked after Scenes. Next unlocks when a style is chosen (saved or edited-for-this-video).

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Saved styles list | Choose a style; check + word "Chosen"; Manage opens Styles | No static "Aa" grid; shows used-in counts |
| Preview (real frame) | Actual beat picture/card with the subtitle drawn by the same renderer as final; safe-area guides; drag text to move, handles to set box width/size | Shows any beat; Beat picker |
| Transport + waveform | Play, scrub, 16:9 / 9:16 |  |
| Word track | Each word a chip with timing; click to edit text or start/end; Alt+Left/Right nudges 10 ms; amber = differs from audio alignment | Source: align.py |
| Style tab | Font, size, weight, position, highlight mode (Off/Word/Karaoke/Underline/Pop), colours (named swatches + custom), box, lines, chars per line, fade | Live |
| Pacing tab | max chars/line, max lines, max chars per second, min/max duration, merge/split rules; flags shown on lines |  |
| JSON / Docs / Ask AI tabs | Two-way JSON with per-field errors; full field docs; copy AI instructions | Same as Section Inspector |
| Compare (B) | Splits preview: style A vs B on the same frame and time; keys 1/2 choose; "Make B the choice" |  |
| Save as new / Update | Update disabled unless the style has a name; unsaved edits shown as a chip | Footer says Done only when saved or chosen |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `Space` play, `Left/Right` word, `Alt Left/Right` nudge, `Enter` edit word, `B` compare, `1/2` pick A/B, `Ctrl Z` undo, `0` reset.

## Empty / error / loading
No audio alignment: word track says "Timing from script estimate" with Re-align. Invalid JSON: per-field errors, Apply disabled.

## QoL (little to big; combos marked COMBO)
- Style switch cross-fades text 200 ms; highlight sweeps.
- Overlap check with title cards ("no line overlaps a card") shown as a line.
- COMBO: "Fix all pacing flags" re-wraps lines to meet limits.
- Preview at 25/50/100 % and phone size.
- Save asks channel default vs this video only.

## Advanced panel (Section Inspector, section id `subtitles`)
Full Section Inspector `subtitle_style` (V3_18) with form + JSON + docs + AI + presets + history.

## Data read / written
Reads aligned words, scene frames, `styles/subtitles/*.json`. Writes chosen style, word edits (overrides file), saved styles.

## Acceptance tests
1. Change size slider: preview updates < 100 ms.
2. Drag text on canvas changes position and JSON together.
3. Word edit persists and re-renders in the final render.
4. Compare shows two different styles on one frame.
5. Malformed JSON shows line and field error, never applies.
