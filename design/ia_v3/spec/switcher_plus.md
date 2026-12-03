# Spec: Video switcher and + menu
Mockup: `html/V3_09a_switcher.html`, `V3_09b_plus_menu.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Switch videos keeping the step; start a new blank video or short. One menu open at a time.

## Entry / exit
Always present in row 1.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Switcher button | Opens list with search; each row shows glyph + step + issue count | Replaces dropdown + Open |
| Row click | Same step if unlocked else video home | Row sub-buttons: Home, or a chosen step |
| Running jobs | Row shows a small equaliser if a job runs in that video |  |
| + button | New video (N), New short (Shift N), Import project JSON | Always blank |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: Arrow keys, `Enter`, type to filter, `Esc`.

## Empty / error / loading
No videos: only the + menu items.

## QoL (little to big; combos marked COMBO)
- Recent first, pinned videos on top.
- COMBO: Ctrl+Shift+N new short.

## Advanced panel (Section Inspector, section id `switcher_plus`)
None.

## Data read / written
Reads video summaries.

## Acceptance tests
1. Switching keeps the step type.
2. Opening + closes the switcher.
3. New video from any page opens an empty Script step.
