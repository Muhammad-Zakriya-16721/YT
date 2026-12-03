# Spec: Home (global)
Mockup: `html/V3_01_home.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Pick up work fast. Shows all videos with a labelled 7-step strip each, one Continue card, and the only two ways to start new work.

## Entry / exit
Opens at login and from the Home tab. Leaves to a video (Continue, row click, strip segment) or to a blank new video/short.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Continue card | Opens the video at its current step (unlocked) or video home | Primary of the page content |
| Search videos | Filters rows live by title and status text | `/` focuses |
| Filter All/Active/Done | Segmented filter | Counts shown |
| Row | Opens video at current step; the strip segments open that step if unlocked, else video home | Hover shows step name |
| Row menu | Open at step, Duplicate as blank script (copies title, voice, look, NOT media), Archive, Delete (confirm, 8 s undo) | Delete never in a footer |
| New video / New short | Always creates a new empty video and opens its Script step | Fixes bug: New video opened Demo 2. No "blank" explanation text |
| Studio links | Voices, Styles, Library with counts |  |
| Connection card | State word only; details in the Saved popover | No GPU/uptime pill (user rule: no always-visible GPU/Drive pills) |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `/` search, `N` new video, `Shift N` new short, Up/Down select row, `Enter` open, `Del` row menu delete.

## Empty / error / loading
Empty: one large "New video" with a 3-line explanation of the 8 steps (first-run guide, `V3_24_first_run`); no sample data. Error: list load failure shows retry, the rest of the shell stays usable. Loading: 5 skeleton rows.

## QoL (little to big; combos marked COMBO)
- Strip segments carry a label (`role=img`), hatched = needs attention (not colour only).
- Sort: last edited (default), name, status; remembered.
- Row status text names the exact blocker ("Scenes: 5 beats need media").
- COMBO: Continue goes straight to the step AND the first beat/paragraph that needs attention.
- Multi-select with checkboxes for archive/delete; 8 s undo toast.
- Drag a .txt/.md onto Home starts a new video with that script.

## Advanced panel (Section Inspector, section id `home`)
No per-video advanced. Global: list view density, sort, archive visibility (inline in the Settings tab, form+JSON via inspector `app.prefs`).

## Data read / written
Reads `videos/*/project.json` summaries (title, step states, counts, edited time). Writes: archive flag, deletion (soft, 30 days), nothing else.

## Acceptance tests
1. Click New video while a half-done video exists: the new video has 0 paragraphs and Script step open.
2. No scrollbar on the page at 1100/1440/1920; only the list column scrolls with 100 rows.
3. Strip labels readable by a screen reader; colour removed (grayscale) still distinguishes warn.
4. Search filters 100 rows in < 50 ms.
5. No hint of video A visible after opening video B.
