# Spec: Review step
Mockup: `html/V3_07_review.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
AI checks everything first; you then decide beat by beat and watch the whole video once.

## Entry / exit
Unlocked after Subtitles. Next unlocks when all beats approved, no open flag, whole-video watch done.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| AI check panel | Summary of licence, labels, picture vs text, audio sync, subtitle fit; Re-run | Per-row note visible in the list |
| Beat list + filters | All / AI notes / Flags / To do |  |
| Preview + AI note | Frame with subtitle, source, note with Why? |  |
| Approve (A) | Marks approved, moves to the next unapproved beat | Primary |
| Flag (F) | Reason presets (wrong picture, licence, label, timing, subtitle text, other) + note; flagged rows show the reason chip |  |
| Before Render checklist | Every beat reviewed, no flags, watch whole video | Live |
| Watch whole video | Full-screen player with chapter jumps; marks done at the end or on confirm |  |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `A` approve, `F` flag, `J/K` prev/next, `Space` play beat, `W` watch all.

## Empty / error / loading
AI check failed: banner with Retry; human review still possible. Nothing to review: not reachable.

## QoL (little to big; combos marked COMBO)
- COMBO: "Approve all AI-clean beats" (shows the count first).
- Flag opens the right fix: Scenes/Voice/Subtitles at that beat, with a Back-to-Review chip.
- Approvals remembered if text unchanged; change resets.
- Pinned decision buttons so they never fall below the fold at 1100.

## Advanced panel (Section Inspector, section id `review`)
Section `review` (which AI checks run, thresholds, strictness) inspector.

## Data read / written
Reads all steps. Writes approvals, flags, ai_report.json.

## Acceptance tests
1. At 1100 the decision buttons are visible without scrolling.
2. Approve moves to the next unapproved; wraps; ends at the checklist.
3. Flag requires a reason.
4. Next stays disabled until the watch is confirmed.
