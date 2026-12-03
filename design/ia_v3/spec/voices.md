# Spec: Voices (global)
Mockup: `html/V3_13a_voices.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Voice library: one primary New voice, rights, samples, test sentence.

## Entry / exit
Global tab.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| New voice | Chooser: record or import; opens the drawer (V3_04b) | One primary |
| Row | Select, play test, use for new videos, menu | No fake waveforms; waveform only when playing |
| Detail panel | Test sentence, original sample, rights, notes |  |
| Voice defaults | Inspector: default speed, steps, pronunciation set |  |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: Up/Down, `Space` play.

## Empty / error / loading
No voices: record/import chooser inline.

## QoL (little to big; combos marked COMBO)
- Compare two voices A/B on one sentence.
- Warn if samples < 30 s.

## Advanced panel (Section Inspector, section id `voices`)
Section `voice_defaults`.

## Data read / written
Reads/writes `voices/`.

## Acceptance tests
1. Rights confirmation required to save.
