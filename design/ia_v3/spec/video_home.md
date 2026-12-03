# Spec: Video home
Mockup: `html/V3_02_video_home.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Dashboard of one video: next best action, the 8 steps with real counts and blockers, hints that belong to this video only, activity.

## Entry / exit
Reached via Back/Home-title, switcher fallback (target step locked), or Continue. Leaves to any unlocked step.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Next best action card | Names the single most useful next action with a time estimate; primary button continues there; secondary runs the safe combo (e.g. Search all missing) | Derived from state |
| Step rows | Done: Open. Current: Continue + chips that jump to the offending beats. Locked: Preview | Preview = read-only view of what the step does and what unlocks it (fixes dead end) |
| This video panel | Narrator, Look, Subtitles, Output; each value opens the matching drawer; Video settings opens the inspector | Changing voice marks clips stale |
| Hints | Derived warnings/infos with "Fix in <step>" links | Only for this video |
| Activity | Last 20 events | Copy as text |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `J`/`K` move between steps, `Enter` open, `C` continue.

## Empty / error / loading
Empty video (no script): the page redirects to Script. Error: summary unavailable shows the steps list from cache with a stale label.

## QoL (little to big; combos marked COMBO)
- Chips like "5 need media" are links to the filtered Scenes view.
- Estimated remaining time shown only after a measured speed exists.
- COMBO: "Search all missing" runs image search for every beat without media, then lands on the first result needing a choice.
- Step row expands inline to show its own checklist (what is Done / Missing) so the footer text and this page always agree (single derived source).

## Advanced panel (Section Inspector, section id `video_home`)
Inspector section `video` (title, format, narrator, look, output defaults, notes) with form + JSON + docs + AI + presets.

## Data read / written
Reads derived step state. Writes video-level settings only.

## Acceptance tests
1. Numbers on this page equal numbers on the step pages and footer (single derivation function, tested with a fixture).
2. Preview of a locked step never changes data.
3. Hints list is empty for a video with no issues.
