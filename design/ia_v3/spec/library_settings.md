# Spec: Library, Settings, Docs, Activity (candidates, NOT mocked)
Mockup: not mocked (decision needed). Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Library: reusable images, clips, music, GIFs, cards with licence and used-in. Settings: full-page version of the gear popover plus prefs inspector, connection details, Colab notes. Docs: field docs index + AI instruction templates. Activity: job list with logs.

## Entry / exit
Global tabs (Library and Settings already in v2; Docs and Activity are proposals).

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Library | Grid by type, filters by licence, drag into a beat | Needs a design pass |
| Settings | Motion, density, text size, quiet mode, chime, notification defaults | Fields from BUILD_UI3_QOL F |
| Docs | Static docs generated from schemas | Proposal |
| Activity | Past jobs and errors | Proposal |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: Standard.

## Empty / error / loading
n/a

## QoL (little to big; combos marked COMBO)
- Docs could be reached from every inspector Docs tab instead of a tab: recommended default.

## Advanced panel (Section Inspector, section id `library_settings`)
Section `app.prefs`.

## Data read / written
n/a

## Acceptance tests
1. n/a until designed
