# Spec: Diagram editor (full-screen)
Mockup: `html/V3_12b_diagram_editor.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Make JSON-backed diagrams (nodes, pipes, arrows, labels, ground) with a reveal order; save as a design.

## Entry / exit
From Scenes. Same exit as card editor.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Kit | Node, pipe, tank, valve, arrow, label, arch, ground, dimension (one stroke weight) |  |
| Elements list | Nodes AND links, selectable | Fixes missing link editing |
| Link panel | Label, kind, thickness, route, flow animation, arrow head |  |
| Reveal order | Drag to reorder |  |
| Canvas hints | Persistent line explaining drag/edge/bend/play |  |
| Save as design | Own design namespace (not card styles) |  |
| Make GIF | Flow reveal as GIF |  |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: As card editor plus `Space` play reveal.

## Empty / error / loading
Dangling link: error chip on the element.

## QoL (little to big; combos marked COMBO)
- Snap and auto-route.
- COMBO: auto-layout from JSON.

## Advanced panel (Section Inspector, section id `diagram_editor`)
Section `diagram`.

## Data read / written
Reads/writes diagram json and `styles/diagrams/`.

## Acceptance tests
1. Link edit changes JSON; JSON change redraws.
2. Reveal order drives the animation.
