# Spec: Settings (global)
Mockup: `html/V3_23_settings.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Appearance, motion, notifications, shortcuts, connection details, Wikimedia contact (asked again each session; never displayed), backup.

## Entry / exit
Global tab; gear popover is the quick version.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Motion/Density/Text size | Persist server-side (Drive); localStorage only a cache |  |
| Quiet mode, chime, leave-warning | Switches |  |
| Connection panel | Server since, GPU (only place), Drive sync, link note, Copy notebook steps, Check now |  |
| All preferences as JSON | Inspector `app.prefs` |  |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: Tab through; `?` opens shortcuts.

## Empty / error / loading
Unreachable server: fields editable, saved when back.

## QoL (little to big; combos marked COMBO)
- Shortcuts page lists every key, searchable.
- Backup and export all projects as a zip.

## Advanced panel (Section Inspector, section id `settings`)
Section `app.prefs`.

## Data read / written
Reads/writes `ui_prefs.json`.

## Acceptance tests
1. Reduce motion override beats the system.
2. Contact never appears in any log or screenshot.
