# Suggestions from the skill 02 session (narration craft), 2026-12-10
Files: `skills/02-narration-craft.md`, `skills/tools/narration_stats.py`, `stories/inana_descent/styles/` (A/B/C + README). Nothing here is decided; items marked DECISION need the USER or MAIN.

## 1. Gap report: our scripts against the readers' numbers (tool run today)
Inputs: `stories/inana_descent/main_story_1.txt` Chapter 1.1 narration only (headers, source lines, step titles and the stage direction "Read slowly. Let each refrain land." removed; HTML entities decoded; 51 paragraphs), and `stories/inana_descent/video1/script.json` from `origin/video1-inana` (48 paragraphs). Reference = the readers' captions numbers (S1, S2), computed with the same tokenizer.
| | Ch 1.1 | video 1 | Gilgamesh | Cleopatra | History |
|---|---|---|---|---|---|
| words | 1621 | 1463 | 14373 | 2270 | 21311 |
| sentence mean / median | 7.9 / 7 | 9.8 / 9 | 13.8 / 12 | 6.5 / 6 | 18.5 / 17 |
| < 8 words / > 25 words | 56% / 1.5% | 39% / 0% | 27% / 10% | 71% / 0% | 7% / 19% |
| <= 4 words | 28% | 9% | 10% | 40% (<= 5) | n/a |
| longest same-opening run | 10 | 4 | n/a | 10 ("She") | n/a |
| runs of 4+ sentences under 8 words | 11 | 3 | n/a | n/a | n/a |
| estimated minutes (13.6 chars/s + markers + 0.6 s gaps) | 11.0 | 10.3 | | | |
| markers | 0 valid, 6 bare | 19 (median 1.0 s, max 1.5 s, 1.8 per min, 3% of time) | 5 to 10 s at part ends | none visible | 7 to 10 s at topic changes |
**Real gaps** (our measured number against a measured reference): (1) no sentence over 25 words (G 10%, HC 19%), and mean 7.9 / 9.8 against 13.8: a narrow band of short and medium sentences; skill 01 R12 (22 words at most) produces this by design. (2) Listener imperatives ("Remember those three", "Notice who passes judgment", "Hold on to both numbers", "Now count what is gone"): about 8 in Ch 1.1, 4 in video 1 (hand-checked; the tool counts 9 and 6 because it also catches "pay attention" said by a character); G has about 6 to 8 narrator asides in 110 min. Different measures, same direction. (3) Ch 1.1: runs of same-opening sentences (10) and 28% of sentences with 4 words or fewer (G 10%); video 1 fixed most of it. (4) No quoted speech (0% against G's 22.5%): by decision, reported speech. (5) Pauses of at most 1.5 s in video 1 against 5 to 10 s at part ends in G: only one file measures this and only by caption gaps. (6) Six bare `[pause]` in the docx text would be spoken aloud (verified in textprep).
**Not a gap, or not measurable:** share of short sentences in video 1 (39%, inside the liked span 7% to 71%); narrator "you" (Ch 1.1 has 2 narrator hits = 1.2 per 1000, like HC 1.1; the tool's first number, 11.1, counted characters' speech) and narrator questions (0; the nine question marks in Ch 1.1 are characters'); pace (our figure comes from a characters-per-second constant; compare only with the real audio length: use `--total-seconds`); labelled emotion (zero hits, but the word list is small).
**Tool lesson:** unquoted speech corrupts "you" and question counts (found only because I read the hits). The tool now prints a warning when there are no quote marks. A future tagged format (skill 02 section 8) would fix it.

## 2. Conflicts with skill 01 (MAIN decides; I did not edit skill 01)
1. **R12, 22 words at most per sentence, 1 in 5 at 9 words or fewer.** Basis in skill 01 is [S] and [J], not a measured liking; G, HC and CR all have 10 to 19% of sentences over 25 words. Suggest: "22 words is the default; one longer sentence (up to about 30) is allowed per scene for a rising run, if it stays under the app's chunk limit" (OUR PROPOSAL, test by ear). The limit is `max_chunk_chars`, default 380 characters (store.py; `splitter.gen_parts` cuts longer sentences at commas and flags them). The 60-word sentence in style C is 291 characters, so it should NOT be cut: it is one generation, and the voice may run short of breath or stress oddly on it: listen.
2. **R13, `[pause 0.5]` to `[pause 1.5]`.** The app allows 0 to 60 s. G's measured pauses are 5 to 10 s at structure points. Suggest: keep 0.5 to 1.5 for ordinary beats, allow 2 to 8 s at the places in skill 02 section 6.
3. **R3 (speak every non-documented status) and R7 in a myth.** In a myth everything is "the story says"; the current docx and video 1 repeat "the poem does not say" about 13 to 16 times per 1000 words (counted: "the poem", "the tablet", "scholars"...). This is the most lecture-like feature left and no reader file has anything like it at that density (UNSURE: no per-1000 reference). Options: (a) keep inline; (b) one frame sentence + a spoken note only where a broken tablet changes the plot, scholarly readings go to the description or a notes card; (c) a separate optional "notes" segment. Recommend (b).
4. **R5 (quote only verbatim) against direct speech lines** that are our own wording of the poem (translation licence unchecked). Options: direct speech without quote marks (the styles do this), with quote marks, or reported only. Effect of quote marks on this voice: not tested.

## 3. App / tooling suggestions (none are built; all UNVERIFIED by me on the real app)
- Per-paragraph pause after and per-paragraph speed are in the design spec (`spec/voice.md`) but the code has only a project-wide pause and no speed at all. The voice model has no speed parameter (docs/voice.md). So per-paragraph "speed" can only mean a post-process time-stretch (artefacts: UNVERIFIED) or text shaping. Do not promise it.
- Voice per paragraph or per speaker: not in code (`voice_id` is per video). Needed for the later multi-narrator format. Smallest version: a speaker table in the video (name to voice) and a `voice` field per paragraph, with the stale rule per paragraph.
- Speaker-tag export script (`skills/tools/tagged_to_script.py`, about 15 lines) from the format in skill 02 section 8: today it deletes prefixes, joins `N+` with the speech line, writes the `script` JSON. Not written: format not agreed.
- The tool could read the real audio durations per paragraph from the video folder (project.json `duration`) and print real words per minute per scene. Needs one real run to know the file layout.
- A voice-pass checker for bare `[pause]` and other `[..]` tokens would be better inside the app's Script step (a warning chip), since the spoken word "pause" is easy to miss.
- Per-scene variation by TAKES: the app already keeps takes; a "make 3 takes of this paragraph and let me choose" button would be the only emotion lever the app has (seed changes prosody).

## 4. Things to test after the user listens
1. A/B/C of the Seven Gates (README questions). Record which of: sparse pauses (A), tagged speech (B), long-sentence rhythm (C) helps, and which of them hurts. The skill is rewritten from that answer.
2. Pause lengths: after a gate (0.5, 1, 1.5, 2 s), the 3 to 4 s before the last gate, the 3 s after it. Is anything too long on a still image?
3. Style C's 60-word sentence (291 characters, under the 380 default chunk limit, so one generation): does the voice stress it oddly or run out of breath?
4. Present tense for scenes: read the same scene past tense once and compare (the USER chose present; evidence is weak).
5. Preview: write 3 previews of 10 s for Chapter 1.1 (stake only, stake + name withheld, stake + place) and listen.
6. Does one tagged sentence ("Neti answers.") before each reply help the listener follow who speaks (video 1's main complaint) or does it feel mechanical?
7. Expression: three takes of the hardest paragraph (the throne, or the last gate) with the same text; pick by ear. Then try a longer, more expressive reference clip (NARRATION_PLAN step 5; UNVERIFIED that it helps VoxCPM2). The adapter says continuation cloning "should" pin pace and style: check by ear.
8. VoxCPM2 voice-design prefix `(description)text` (notes/yt-history-channel-notes.md line 249): does it work with a cloned voice or only without a reference clip? If it works, tone control per paragraph exists after all; skill 01 R16 bans parentheses until tested.
9. Retell test with 3 listeners on one scene (PT lecture): can they say who did what and where?

## 5. Open questions (for MAIN or the USER)
1. Which of the 12 files feels closest to the wanted feel? Still UNKNOWN; the user's likes are about story shape, pace and silences, character voices, simple English. A one-line answer per file would settle the taste conflicts in skill 02 section 5.
2. Gilgamesh pause data: audio or word timestamps would replace the 1 s caption gaps with real pauses (NARRATION_PLAN: only if obtainable directly from YouTube; not done by me).
3. Quote marks for direct speech: yes or no (see 2.4 above).
4. Present tense in scenes: keep for all scenes or only for the hook scene (HM examples were first-person; evidence is thin).
5. Does a chapter end on a small open stake (current Ch 1.1 ends "She begins."), or does each chapter close fully? (skill 02 N41, UNSURE).
6. Humour: the readers' best files use 3 to 4 jokes in 110 minutes before a dark turn; the USER said none in myth. Confirmed as no; revisit only if the story feels grim for 12 minutes.
7. Should the voice pass include a second pronunciation test of the hard names in this scene (Ninshubur, Neti were wrong in video 1)?

## 6. Limits of this session
- I did not hear anything. No claim here about how pauses or styles sound.
- The pause numbers below 4 s are our proposals: no source gives one.
- Reader notes were read in full for G, HC, CL, HM and the SUMMARY files; for CR, K, DP, PR, RS, PT, HG, VG I used the SUMMARY files and the rule tables (timestamps cited from those tables), not every line of the notes.
- The stats tool's word lists (labelled emotion, lesson phrases, source talk) are mine and small.
