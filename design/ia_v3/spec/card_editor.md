# Spec: Card editor (full-screen)
Mockup: `html/V3_12a_card_editor.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Make any title/quote/chapter/fact card with layers, save as a style, reuse across videos.

## Entry / exit
From Scenes (Make a card) or Package (thumbnail). Exit: Done uses the card, Back discards with confirm.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Kit | Frame, text, image, shape, icon, grid layer tools |  |
| Layers list | Select, reorder (drag), show/hide, lock |  |
| Canvas | Drag, resize handles, snap to grid/centre, arrows nudge |  |
| Layer panel | Text, font, size, colour (picker + palette), align, spacing, opacity |  |
| Animation | In/out/hold; preview |  |
| Starting points | Title, Quote, Chapter, Fact |  |
| Save and reuse | Update style or Save as new; name check prevents silent overwrite | One place only |
| Make GIF | Opens GIF studio with this card as source |  |
| JSON preview / full editor | Two-way |  |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `Ctrl D` duplicate, `Ctrl Z/Y`, arrows, `Del`, `Ctrl S` save style.

## Empty / error / loading
Invalid pasted JSON: per-field errors, canvas unchanged.

## QoL (little to big; combos marked COMBO)
- Align/distribute, snap guides, zoom.
- COMBO: "Apply this style to all cards in the video".

## Advanced panel (Section Inspector, section id `card_editor`)
Section `card` (full inspector from the layer panel link).

## Data read / written
Reads/writes `styles/cards/*.json`, beat card json.

## Acceptance tests
1. Pasted JSON from an AI renders identically and stays editable.
2. Saving with an existing name asks Update or Save as new.
