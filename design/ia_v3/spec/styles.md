# Spec: Styles (global)
Mockup: `html/V3_13b_styles.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
One home for subtitle styles, looks, card styles and diagram designs, each previewed in its own way.

## Entry / exit
Global tab.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Tabs | All / Subtitles / Looks / Cards / Diagrams |  |
| Row | Real preview thumbnail per kind, used-in count, Edit, menu | No identical Aa cards |
| Detail | Preview, usage, hidden prompt block visible here only |  |
| Inspector | Form+JSON+docs+AI for the selected style |  |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: Up/Down, `Enter` edit.

## Empty / error / loading
Empty kind: explains and offers New.

## QoL (little to big; combos marked COMBO)
- Duplicate, rename, share between videos, export/import as JSON.

## Advanced panel (Section Inspector, section id `styles`)
Section per kind.

## Data read / written
Reads/writes `styles/*`.

## Acceptance tests
1. Edit opens the matching editor (live studio, card, diagram).
