# Spec: Scenes step
Mockup: `html/V3_05_scenes.html` (+1100), `V3_16_prompt_builder.html`, `V3_19_inspector_scene.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Give every beat media. Master/detail instead of a card grid: beat list on the left, one beat in focus in the centre, prompt tools on the right. Bulk actions on top.

## Entry / exit
Unlocked after Look. Next unlocks when every beat has media and none is blocked. A "What is next" hint bar sits under the step row.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Beat list + filters | All / Need media / Blocked / Cards with counts; tick strip shows ready, needs, blocked (shape + title) | Status glyph + word on hover/aria |
| Next beat that needs media (J) | Jumps and focuses the drop zone | Fixes hidden-5-beats problem |
| Drop zone | Drop, paste (Ctrl V) or choose file: picture, clip, GIF; progress ring while uploading | One upload affordance only |
| Search again | Runs licence-safe search for this beat; candidates in a row |  |
| Prompt builder | Opens the look/template screen (V3_16) |  |
| Make a card / diagram / GIF | Opens the full-screen editors (V3_12a/b, V3_15) |  |
| On-screen tag (custom select + (i)) | None / AI-made / Legend / Disputed / Reconstruction; drawn on the picture | Realistic AI needs a label before Review |
| Picture type | Real / AI realistic / AI stylised | Drives the label rule |
| Prompt box + Copy (C) | Shows only the visible part; Copy includes hidden preamble + look + tool rules | R13 |
| Paste a prompt from another AI | Per-beat override with validation |  |
| Bulk row | Search media for missing, Copy prompts for missing (numbered), Upload many auto-assign by order/name, Make cards & diagrams | COMBOs |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `J/K` next/prev beat, `Shift J` next needing media, `C` copy prompt, `U` upload, `S` search, `T` tag select, `Ctrl V` paste image.

## Empty / error / loading
No media: striped drop zone. Search failed: row shows reason and Retry; step keeps working. Blocked beat: red glyph + word + the exact fix button.

## QoL (little to big; combos marked COMBO)
- Progress "9 / 14 have media" tween + filling ticks (motion design 3).
- Attribution and licence auto-filled; shown in the Source/Licence rows.
- COMBO footer: "Search media for the 5 missing".
- Duplicate media warning; reuse from Library in one click.
- The look is chosen in the Look step; Scenes shows its name with a link.
- Search candidates row shows licence-safe results for the focused beat; Use in one click.

## Advanced panel (Section Inspector, section id `scenes`)
Section `beat` (media kind, crop/zoom focus, annotations, duration override, on-screen tag, AI label, caption) with the Ask-AI tab (V3_19); section `look` and `prompt_templates` in the builder.

## Data read / written
Reads visual_plan, assets, licences. Writes media files, `scene_plan.json`, prompt overrides.

## Acceptance tests
1. On-screen tag dropdown is the custom select with (i); no native select.
2. Prompt copy contains the hidden preamble, visible box does not.
3. Beat list scrolls alone; centre scrolls alone; page does not (R1).
4. Next disabled until 14/14 and no blocked; message names the count.
5. At 1100 the three columns do not crush the centre (>= 480 px).
