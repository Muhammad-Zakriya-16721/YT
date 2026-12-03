# Spec: GIF studio
Mockup: `html/V3_15_gif_studio.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Turn any clip, card, diagram, pictures, upload or draft range into a GIF with live size estimate. GIF is for reuse and sharing: YouTube needs MP4 for upload (`research/login_colab_gif.md`).

## Entry / exit
Opened from Scenes, editors, Library, Render result.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Source picker | Clip from this video / card or diagram animation / pictures in order / upload / draft range |  |
| Preview | Real GIF-quality preview at chosen settings, loop/ping-pong/reverse |  |
| Trim | Start and length up to 10 s |  |
| Width 320/480/640, fps 8/12/15, colours, dither, palette | Per clip palette default (tested best) | Defaults from tested numbers |
| Estimate | Size, frames, colours, limit warning | Updates live (model, then real encode) |
| Presets | Small/Balanced/Best + saved |  |
| Make GIF, Download, Save to Library, Use in this video (as MP4) | Background job with progress |  |
| JSON/Docs/Ask AI tabs | Same inspector tabs |  |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `Space` play, `[` `]` set trim in/out, `Ctrl Enter` make.

## Empty / error / loading
Over limit: warning with a suggested lower setting. Encode failure: log excerpt.

## QoL (little to big; combos marked COMBO)
- COMBO: "Best that fits 5 MB" picks settings automatically.
- Remembers last settings per video.

## Advanced panel (Section Inspector, section id `gif_studio`)
Section `gif` inspector.

## Data read / written
Reads source media. Writes `exports/*.gif` and MP4 copy.

## Acceptance tests
1. Estimate within 20 % of real size on 3 clips.
2. GIF to MP4 copy is even-sized yuv420p.
3. Under 10 MB cap enforced.
