# Spec: Voice step
Mockup: `html/V3_04_voice.html`, `V3_04b_new_voice_drawer.html`, `V3_10a/b` (offline states), `V3_17_inspector_voice.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Make every paragraph clip, hear them back, fix stale ones. Covers voice library selector, new voice drawer, one-by-one or all, queue, heard-back flow, listen-through.

## Entry / exit
Unlocked after Start process. Next (Look) unlocks when every paragraph has non-stale audio (hearing optional, warned).

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Paragraph rail + filters | List with status chips; filters All/No audio/Stale/To hear with counts | Status = glyph + word |
| Make clip (G) | Generates this paragraph; returns in < 1 s (job id), progress via poll | Primary on the page |
| Make all that are left | Queues every paragraph without fresh audio | Stop queue available |
| Remake stale | Queues stale clips only |  |
| Listen through | Plays in order, auto-advance, stops at a flagged paragraph, H marks heard | Speed 0.75-2x remembered |
| Heard back | Sounds right / Redo this one / Not heard yet | Text change clears it |
| Takes | Up to 3 takes per paragraph, Use this, seed shown | Old take plays until new ready |
| Voice select | Voice library entries with sample info; New voice opens drawer; Open library | Change marks stale (warning) |
| Edit text (E) | Inline edit; stale chip appears; Remake shortcut |  |
| Queue panel | Running and finished jobs with elapsed time | Freezes to "unknown" when offline |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `G` make, `H` heard, `R` redo, `N` next needing attention, `Space` play/pause, `Left/Right` seek 5 s, `L` listen through, `E` edit text.

## Empty / error / loading
No audio yet: waveform replaced by a dashed baseline and "Make clip". Offline: all server buttons disabled with "Needs the server", queue says unknown (see V3_10a/b). Failure: row chip "failed" + Retry + reason text.

## QoL (little to big; combos marked COMBO)
- Playback speed, remaining time while listening.
- First call warning: "First clip loads the voice, about 2 minutes" with a warm-up state shown before the link opens.
- COMBO: "Make rest, then listen through" queues what is left, then starts listen-through at the first paragraph not heard.
- Finish-time hint ("done about 11:42") only after a measured speed.
- Tab title shows "Making audio 3/6".
- Pause after paragraph and per-paragraph speed live in the inspector.

## Advanced panel (Section Inspector, section id `voice`)
Section `voice`: speed, similarity (cfg), steps, pause after, pronunciation list, year/number normalisation, seed/lock; form, JSON, docs with ranges and examples, AI instructions, presets shared across videos (see V3_17).

## Data read / written
Reads `voices/`, audio files, takes. Writes audio, heard marks, take choice, stale flags, settings.

## Acceptance tests
1. 11 of 12 counts match rail, panel, footer and Video home.
2. Make clip returns in < 1 s even on first model load; no JSON parse toast ever (client treats non-JSON as "not delivered" and retries).
3. Kill health endpoint: banner within 15 s, buttons disabled, stop after ~90 s.
4. Listen-through order and stop-on-flag with a fake audio.
5. Hover/pressed play button colours differ from panel (R2).
