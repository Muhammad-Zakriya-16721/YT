# Step 5: Subtitles
Tab: **Subtitles**. Spec: `design/ia_v3/spec/subtitles.md`; schema `../schemas/subtitle_style.md`.
## Goal
Readable captions drawn on the real frame by the same renderer as the final video; word timing correct.
## Questions to ask
1. Captions burned into the video? (Yes (Recommended) / no, separate SRT only.)
2. Look: bold white with highlighted spoken word (Recommended) / karaoke fill / no highlight / describe.
3. Position and size: bottom (Recommended) / middle / top; big for phones (Recommended) / smaller.
4. Is this style for this video only or the channel default? (The app asks when saving.)
## Procedure and clicks
Choose a saved style or edit: tabs **Style** (font, size, weight, position, highlight mode, colours, box, lines, fade), **Pacing** (max chars/line 42, lines 2, chars per second 20, min/max duration; flags shown, **Fix all pacing flags**), **JSON / Docs / Ask AI** (copy AI instructions; paste valid JSON back; errors show per field). Drag the text on the preview to move it. **Word track**: click a word chip to fix text or timing (amber = differs from the audio alignment; Alt+Left/Right nudges 10 ms); **Re-align** if it says "Timing from script estimate". **Compare** (`B`): style A vs B on the same frame. Then **Update** or **Save as new** (needs a name) or choose it for this video.
## Done when
A style is applied or saved (the untouched default does not count); Review unlocks.
## Pitfalls
Fonts must exist on the render machine (app falls back to DejaVu Sans); colours `#RRGGBB`; `shift` max 0.3 s. Word edits made here are used in the final render.
