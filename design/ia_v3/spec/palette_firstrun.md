# Spec: Quick actions (Ctrl K) and first-run guide
Mockup: `html/V3_25_palette.html`, `V3_24_first_run.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Keyboard-first jump/do/open palette; first-run guide on an empty studio.

## Entry / exit
Palette: anywhere. First-run: when there are no videos.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Palette input | Fuzzy filter over jump targets, actions, inspector sections, videos, shortcuts | Words after a verb narrow it |
| First-run checklist | 8 steps with time estimates; server, voice, Wikimedia contact readiness | Dismissable, can reopen from Help |
| Try the demo script | Creates a normal short video from a public-domain text | Deletable. Disabled with reason ("available after the Script step is built") until build session 4 wires it |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `Ctrl K`, arrows, `Enter`, `Esc`.

## Empty / error / loading
No match: "Nothing found. Try a step name."

## QoL (little to big; combos marked COMBO)
- Recent actions first.
- Palette lists only actions valid in the current state (no disabled clutter); unavailable ones appear, disabled with a reason, only when searched by name.

## Advanced panel (Section Inspector, section id `palette_firstrun`)
None.

## Data read / written
n/a

## Acceptance tests
1. The default list shows only valid actions; typing the name of an unavailable action shows it disabled with its reason (R18).
2. Palette opens in < 100 ms.
