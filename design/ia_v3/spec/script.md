# Spec: Script step
Mockup: `html/V3_03_script.html`. Rules: `RULES.md` applies in full. Shell (rows, footer, inspector) is specified in `spec/00_shell.md` and `spec/section_inspector.md`.

## Purpose
Paste or write the whole script, set title/format/voice/look, press Start process. Writing aids show how it will be read.

## Entry / exit
Starts every new video. Exit: Start process creates the video, saves to Drive, opens Voice.

## Controls (every control has the states: idle / hover (colour only) / pressed (scale .965, 90 ms) / loading (`aria-busy`, label stays, equaliser + verb) / disabled (real `disabled`, tooltip says why) / error (inline text + Retry, toast only as a copy))
| Control | What it does | Notes |
|---|---|---|
| Editor | Paragraph per blank-line block; fills the column and scrolls inside | Numbers only on real paragraphs; hint at the right of each paragraph (words, seconds, spoken form) |
| Paste from clipboard / Open .txt .md | Import with 1 MB cap, UTF-8 only; permission-denied message explains |  |
| Clean quotes & spaces | Normalises smart quotes, odd whitespace; one undo |  |
| Split long paragraphs | Suggests splits at sentence ends; never cuts automatically | From splitter.py rules |
| Title, Format, Voice, Look | Stored with the video; Voice and Look are custom selects; Look has "Propose 3 looks" | Changing later marks stale |
| Start process | Creates the video; button becomes progress "Creating 2 of 3" | Footer on this step reads Ready/Next, not Done |
| Paste JSON | Whole-script JSON (title, paragraphs, voice, look) | Validated per field |

## Keyboard
`Ctrl K` quick actions, `Alt .` open Advanced, `Alt Right` next step (if unlocked), `Alt Left` back, `?` shortcuts, `Esc` closes the top overlay, `/` focus search where a list exists. Page keys: `Ctrl Enter` Start process, `Ctrl Shift V` paste plain, `Alt Up/Down` move paragraph.

## Empty / error / loading
Empty: placeholder line only, Start disabled with "Paste a script first". Error: import failure message inline.

## QoL (little to big; combos marked COMBO)
- "How it will be read" hint only when something changes (312 BC).
- Gentle hints for TTS-risk characters, > chunk limit, double spaces.
- Copy paragraph / Copy all with check feedback.
- COMBO: Start process also runs the Clean and Split suggestions if enabled in Script settings.
- Autosave draft every 2 s (Saved/Saving state).

## Advanced panel (Section Inspector, section id `script`)
Section `script` (splitting, pause rules, pronunciation seeds, normalisation switches) via inspector.

## Data read / written
Reads script drafts. Writes `script.txt`, `project.json` on Start.

## Acceptance tests
1. Paste 12 paragraphs: counts correct, no page scroll, editor scrolls inside.
2. New video after another video exists starts empty.
3. Footer never shows green Done on this step.
4. beforeunload warning while Start is running.

## Note (build session v3-01, user ruling 2026-12-04)
Acceptance 3 is changed: on the Script step the footer DOES show a green "Done" once the video exists (Script done = the video exists). Before the video exists it reads "Ready", never "Done" (rule in `spec/00_shell.md`). Implemented in `studio/steps.py`; tested in `tests/test_steps.py` and `tests/playwright_shell3.py`.
