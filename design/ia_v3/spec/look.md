# Spec: Look step (NEW, step 3 of 8)
Mockup: `html/V3_21_look.html` (+_1100), `V3_21b_inspector_look.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Choose or define the picture style of the video once, before any media work. Saved looks, AI proposals (optional), quick fields, hidden prompt preambles, paste-in, test prompt.

## Entry / exit
Unlocked when Voice is done. Next (Scenes) unlocks when a look is chosen and saved (a saved look or "Save as new look").

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Saved looks list | Choose a look; thumbnail drawn from its palette; check + word "Chosen"; used-in count | Manage opens Styles > Looks |
| AI proposes 3 (optional) | Asks the AI with the script topic/era for 3 looks; results appear as 3 rows to try; nothing generated until chosen | Works by Copy AI instructions + Paste when no API is wired |
| New look / Paste a look as JSON | Blank look or validated JSON/description |  |
| Quick fields | Name, medium, palette swatches, lighting, grain, detail, avoid-list chips | All fields live in the inspector; these are the 6 most used |
| What every prompt contains | Diagram: hidden preamble + look block + tool template + beat text; hidden parts hatched with lock glyph | R13 |
| Test on beat 3 / Test look on 3 beats | Builds the real prompt for 1-3 beats and shows it; Copy for pasting into the image AI | Never calls a paid tool automatically |
| Paste in | Plain description or JSON from another AI -> checked -> fields filled | Nothing changes until valid |
| Copy AI instructions | Schema + field docs + examples + the script topic | Hidden preamble variants in the Ask-AI tab |
| Save as new look / Reset | Saves to Styles; reset returns to the saved version |  |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `1-9` choose saved look n, `T` test prompt, `Ctrl Enter` apply, `Alt .` inspector.

## Empty / error / loading
No looks saved: the three AI proposals and 4 starter looks (engraving, daylight, blueprint, night) are offered. AI unavailable: Copy-instructions path stays. Invalid pasted look: field errors listed.

## QoL (little to big; combos marked COMBO)
- Look thumbnails are drawn from the look palette, not identical cards.
- COMBO: "Test look on 3 beats" builds prompts for the first, a middle and the last beat so you see the range.
- Stale warning: changing the look after prompts were copied marks them stale in Scenes (chip + bulk "Copy again").
- Per-video override of one field (e.g. grain) without forking the look.
- Compare two looks side by side on the same beat text.

## Advanced panel (Section Inspector, section id `look`)
Full Section Inspector `look` (V3_21b): form incl. palette list and avoid list, per-tool hidden preambles (image, video, search) with `{look} {beat} {aspect}` variables, JSON, docs, Ask AI (hidden preamble variants), presets, history, diff.

## Data read / written
Reads `styles/looks/*.json`, script topic. Writes the chosen look into the video (`project.look`), saved looks, preambles.

## Acceptance tests
1. Next to Scenes disabled until a look is chosen; message says so.
2. Hidden preamble present in clipboard from Look test and from Scenes copy; absent from visible text.
3. Changing the look marks existing prompts stale.
4. Pasted description becomes valid fields or lists errors.
5. At 1100 columns reduce to 250/300 and the centre stays >= 480 px.
