# Report for MAIN: Voice step, video 1 (Inana ch. 1.1), 2026-12-10
Source: USER's own words and 3 screenshots (Voice tab, Queue panel). Marked U = user-reported (I did not see the app myself), I = my observation from guide/code.

## A. Facts measured (U)
- narrator_v2 selected; first clip (para 3) took 56 s incl. model load (guide said "about 2 minutes": guide wrong/old, U). Later clips 16-34 s each (queue: P11 18 s, P3 29 s, P20 34 s, P22 32 s, P1 28 s). 48 clips at ~28 s = about 22 min of generation (I: our arithmetic, not measured as a whole).
- Pronunciation: Ninshubur and Neti are wrong (spoken as plain reading, not like the respelling); other names "almost correct". Fix = pronunciation list in Advanced > voice (mapping word -> respelling per studio/textprep.py prepare_text; exact UI location UNVERIFIED).

## B. Bugs / missing features the user wants (U)
1. Queue shows "Para 3 · done" twice after the user regenerated it twice. Wanted: only the latest result per paragraph.
2. Queue panel (3rd screenshot, "seems good"): wants an expand/collapse control; auto-collapse after 3 s of no activity in that panel (user wrote "decrease it"); show max 5 items plus counts: done / remaining.
3. Keyboard shortcut or button to go to next/previous paragraph so each clip can be heard in turn. Also a "continuous listen" mode: start at paragraph 1 or the current one, auto-play next clip, move the page to it; manual stop/pause stops the whole chain; also stoppable from the button that started it. BUG: with `L` (existing listen-through), when it moves to the next paragraph that clip does not play and shows "This clip could not be played." or "This clip cannot be played. It may be damaged. Make it again." although pressing its play button by hand works. (Possible cause, I = hypothesis only, not checked: autoplay blocked by browser or file not yet readable.)
4. No way to cancel ONE running generation. "Stop queue" exists but should sit next to the progress bar and act on that single clip, with the queue continuing to the next clip. Good already: a clip stopped mid-generation leaves no half clip.
5. No button to delete/remove a paragraph/beat after the Script step (Voice, Look, any later step), with a confirmation toast/dialog.
6. Expression: the voice does not change tone (shouting, whisper, sadness) between spots. Needs a per-paragraph or per-beat style/emotion control, or a documented limit.

## C. Bigger issue: story format (U)
- The user finds the whole story "too confusing": cannot see what happens where; dialogue and several speakers are inside one narrator voice. Conclusion by the user: the current setup can only produce one third-person narrator; characters' speech (Inana, Neti, Enki...) would need different voice/tone at some spots.
- Impact on the guide: Chapter 1.1 script (48 paragraphs) mixes narration and quoted speech ("When I have gone down, she says, mourn for me...").
- Options to decide (not decided): (a) keep one narrator, rewrite speech as reported speech ("Inana tells her to mourn...") and add on-screen speaker labels/cards; (b) per-paragraph voice choice (a second voice for speech) if the app supports it (UNVERIFIED: voice spec says changing voice marks clips stale: check whether voice is per video or per paragraph); (c) add a tone/emotion tag per paragraph in the app (new feature).
- Also asked: clearer "what is happening where" = Scenes plan needs location/scene labels (e.g. a map or place card per scene).

## D. Guide corrections found this step
- steps/02_voice.md: first clip about 2 min -> 56 s measured here.
- No guidance for stories with dialogue/multi-voice scenes (guide assumes one narrator).
- Guide had no instruction for testing names with a pronunciation list in the UI beyond a pointer to Advanced.
