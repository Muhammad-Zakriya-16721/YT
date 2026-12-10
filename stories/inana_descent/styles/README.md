# Seven Gates in three styles (for the user to LISTEN to; nothing is decided here)

Written with `skills/02-narration-craft.md`. Same scene, same facts, three ways of telling it. Listen with the real voice (narrator_v2), same settings for all three, then say what you liked or disliked in each (the skill is written from your answer).

## Why this scene (my pick, not a source)
The Seven Gates (poem lines 129-163, `main_story_1.txt` Step 4) instead of Ninshubur's instructions (lines 26-72):
1. It is built from one repeated unit (gate, object, question, answer), so pause placement, sentence shape and pace changes can be heard against a fixed plot. The instructions scene is a list of orders: it would test list-handling, which is not your complaint.
2. The poem gives no feelings here, only objects and a refrain: a clean test of "emotion through concrete things" (skill rule N20).
3. It has a planted clue and a payoff (nine things worn, seven taken: the wig and the mascara are never named) and short exact speech, two things you said you like.
4. Both existing versions (the docx and the video 1 rewrite) tell this scene, so you can compare.

## Files (all about 275-300 words, about 2 minutes with the app's estimate)
| style | text (paste in Script) | JSON (Paste JSON, section `script`) |
|---|---|---|
| A The Count | `style_A_count.txt` | `style_A_count.json` |
| B Voices | `style_B_voices.txt` | `style_B_voices.json` |
| C Flow | `style_C_flow.txt` | `style_C_flow.json` |
The JSON files pass the app's `script` validation (checked with `spec.validate`). Each paragraph = one clip. Listen to the whole scene in order, then once more with your eyes shut. Leave the video's paragraph gap (Voice > Advanced > pause, default 0.6 s) at the same value for all three; the `[pause N]` markers are the difference being tested.

## What each tries
**A, The Count.** Short, plain beats, one thing per sentence, reported speech (nobody is quoted), almost no description. The scene is carried by the silence after each loss: ten pause markers, 1 to 3 seconds, growing to 3 seconds before the last gate, then the count at the end. It tests whether a slow, spare, pause-led telling feels calm and heavy or like a list again (the Cleopatra shape: two thirds of the sentences are under 8 words).
**B, Voices.** The poem's own words in the characters' mouths: "What is this?" and "Be satisfied, Inana", each as its own short sentence with the speaker named just before it ("Inana asks." "Neti answers."). Still ONE narrator voice today, but every spoken line is separate and tagged, so a second voice can be added later without rewriting (format in skill section 8). Almost no pause markers: the paragraph gap does the work, one gate per paragraph. It tests whether repeated exact speech gives the character-voice feel you like even with one voice, or whether the tags get in the way.
**C, Flow.** Longer, joined sentences with a few short ones for weight, two sparse long pauses (4 seconds), speech mostly reported. Pace is changed with sentence shape instead of speed: gates one and two are told slowly, one at a time, then gates three to six rush by in a single long sentence, then the seventh gate stops and is told in short sentences. It tests whether a human-like rise and stop can be written into the text alone, since the app has no speed control (skill section 9). Risk: the long sentence is 55 words, far over skill 01 R12 (22 words); listen for breathlessness or odd stress.

## Numbers (from `skills/tools/narration_stats.py`; estimate = characters / 13.6 per second + markers + 0.6 s gaps, not audio)
| | A | B | C |
|---|---|---|---|
| words / paragraphs | 274 / 10 | 284 / 11 | 296 / 6 |
| sentence mean / median | 6.8 / 6 | 5.3 / 3 | 13.5 / 9 |
| share under 8 words / over 25 | 68% / 0% | 69% / 0% | 45% / 14% |
| pause markers (longest) | 10 (3.0 s) | 3 (3.0 s) | 5 (4.0 s) |
| estimated length | 2.1 min | 2.1 min | 2.1 min |
Reference (readers, real narration): Gilgamesh retelling 13.8 / 12, 27%, 10%; Cleopatra 6.5 / 6, 71%, 0%. So A and B sit near Cleopatra in shape, C near Gilgamesh. B's median of 3 is the refrain ("What is this?") and is expected.

## Faithfulness to the poem as given in `main_story_1.txt` (no plot added)
Kept: Ganzer is the entrance; Neti bolts seven gates and opens them one at a time for her alone; "Come in, Inana"; nine adornments worn; items by gate: 1 turban, 2 small lapis beads (neck), 3 twin egg-shaped beads (breast), 4 pectoral that calls to men (chest), 5 golden ring (hand), 6 measuring rod and line (hand), 7 pala dress (body); she asks "What is this?" and Neti gives the refrain every time; wig and mascara never named; "does not say where they went".
Compressed, not changed: gates 3 to 6 repeat only the opening of the refrain (B) or "the same words" (A, C); the story file says "the same answer" there. Omitted on purpose: one manuscript's variant that takes the rod and line at gate 1 (put it in the claim sheet if you want it said). The seven powers (me) held in her hand are not mentioned in this scene in any style.
**Invented details (marked, all in C):** "The doors are heavy." and "Neti draws back the bolt of the first" (the poem has bolted gates opened one at a time; the bolt and the weight are mine). "wearing all of it, in full display" and "not one of them is a weapon" come from the story file's own reading of the poem (`main_story_1.txt` Steps 1 and 3), not from the poem's lines. Styles A and B contain no invented detail. Skill 01 R7 applies: if you keep an invented detail, say so in the claim sheet.

## Questions to answer after listening
1. Which one sounded least like a lesson, and which was the most tiresome by the end?
2. Did the pauses feel earned (A), invisible (B), or rare and long (C)? Too long, too short?
3. In B, did hearing "Neti answers." before each reply help you follow who speaks, or slow you down?
4. In C, did the long sentence work, or did the voice run out of breath or stress the wrong words?
5. Which gate did you feel most? (This tells us which technique carried the emotion.)

## Later: B in the tagged format (NOT SUPPORTED by the app today)
```
N: Palace Ganzer, the entrance to the underworld. Neti has bolted the seven gates, and now he opens the first, for her alone.
N+: Neti says.
NETI: Come in, Inana.
N: Inana steps through the first gate, and the turban is lifted from her head.
N+: Inana asks.
INANA: What is this?
N+: Neti answers.
NETI: Be satisfied, Inana. A divine power of the underworld has been fulfilled. You must not open your mouth against the rites of the underworld.
```
Today's export: delete the prefixes and join each `N+` line with the speech line after it (this is exactly `style_B_voices.txt`). With a second voice: drop the `N+` lines, one clip per line, voice by prefix. Rules in skill section 8.
