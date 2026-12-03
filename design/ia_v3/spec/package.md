# Spec: Package step
Mockup: `html/V3_14_package.html` (new in v3). Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Everything for upload: title options, description with chapters and credits, thumbnail, AI-use checklist, files.

## Entry / exit
Unlocked after Render. Mark done requires checklist 5 of 5.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Title | Field with 5 suggestions, length counter |  |
| Description | Editable text with chapters built from paragraphs and credits built from assets | Rewrite uses the script |
| Thumbnail | Pick a frame or edit in the card editor |  |
| Credits and licences | Auto from every asset, grouped | Missing licence blocks |
| AI-use checklist | 5 items the user confirms | App only reminds |
| Download zip / Copy text | Package files |  |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `Ctrl C` on text blocks, `Alt Right` mark done.

## Empty / error / loading
Missing asset licence: row marked and blocks Done.

## QoL (little to big; combos marked COMBO)
- COMBO: "Fill everything from script" suggests title, description, chapters at once.
- Copy each field with check feedback.
- Outputs a single zip plus a text file.

## Advanced panel (Section Inspector, section id `package`)
Section `package` (title rules, description template, chapter style, credit format).

## Data read / written
Reads renders, assets, script. Writes package/ files.

## Acceptance tests
1. Chapters first at 00:00 and >= 10 s apart.
2. Done disabled until 5/5.
