# Spec: Render step
Mockup: `html/V3_08_render.html` (+ `V3_20_inspector_render.html`). Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Draft first, optional final; shows honest progress; advanced settings in the inspector.

## Entry / exit
Unlocked after Review. Next (Package) unlocks when a draft exists.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Draft / Final | Choose quality; Final locks the video for Package |  |
| Format and Range | 16:9 / 9:16, whole or selected beats |  |
| Progress card | Per-beat segments fill, overall %, elapsed, measured ETA, current job text, Cancel | Motion design 1 |
| Common advanced options | Burn subtitles, loudness, fades; rest in inspector |  |
| Result panel | Play draft, download, size estimate | Disabled until ready |
| Render now | One primary per state: Render draft / Render final | Footer Next is secondary until a final exists |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `Enter` render, `Esc` cancel confirm.

## Empty / error / loading
Failure: failing beat named, Retry beat, Retry all; partial output kept. Cancel: confirm with the progress kept.

## QoL (little to big; combos marked COMBO)
- COMBO: "Render final, then go to Package" with a split menu.
- Leave-page warning while rendering.
- Tab title shows progress.
- Beats unchanged since last render are reused (cache note).

## Advanced panel (Section Inspector, section id `render`)
Section `render` (V3_20): resolution, fps, CRF/bitrate, loudness, grain, subs burn vs srt, intro/outro, range, hardware; presets; diff vs saved.

## Data read / written
Reads all plans. Writes renders/ drafts/finals, render_log.

## Acceptance tests
1. Progress equals measured fraction; ETA appears after 3 beats.
2. Cancel leaves no half file.
3. Only one primary visible.
