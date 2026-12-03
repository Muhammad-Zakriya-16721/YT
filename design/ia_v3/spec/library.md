# Spec: Library (global)
Mockup: `html/V3_22_library.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Reusable pictures, clips, GIFs, cards, diagrams with licence and used-in.

## Entry / exit
Global tab.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Kind chips + filters | Pictures/Clips/GIFs/Cards/Diagrams; licence, used-in, sort | Counts |
| Rows | Thumbnail, source, licence chip, used-in, Use in a beat | No identical-card grid |
| Detail | Preview, licence check, credit, usage, size, GIF, library settings |  |
| Add files | Upload with licence prompt (source and licence required) | Blocks unknown licence |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: Up/Down, `Enter` detail, `U` use in a beat.

## Empty / error / loading
Empty: explains reuse; Add files is primary. Delete warns when used in a video.

## QoL (little to big; combos marked COMBO)
- Drag a row into Scenes.
- Bulk select and tag.
- Duplicate detection by hash.

## Advanced panel (Section Inspector, section id `library`)
Section `library` (default licence rules, storage).

## Data read / written
Reads/writes `library/` + index.

## Acceptance tests
1. Licence and credit travel to Package.
2. Delete of a used file needs confirmation.
