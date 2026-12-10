# SUMMARY: narration reader 2 (three transcripts)

Reader: narr-reader-2. Details, evidence and timestamps are in the three per-file notes:
`history_of_civilization.md`, `cleopatra_ai_simple_english.md`, `hindi_gaza_explainer.md`.
Method: every file read completely, then counted with plain Python (`stats.py`: whitespace words, sentences split on . ? ! after a space, line intervals from caption timestamps). Nothing here is from general knowledge of storytelling; ratings of "transfers to a calm myth" are my judgement and are marked as such.

## 1. Corrections to the brief (counted)
| file | brief said | found |
|---|---|---|
| History of Civilization | ~22,500 words | 21,311 words, 1,187 lines, 0:00-2:31:50 |
| Cleopatra (AI, simple English) | ~2,450 words | 2,270 words, 0:00-19:32; **cut off mid-sentence in the sign-off** (story complete) |
| Hindi (Nitish Rajput) | ~730 words, maybe truncated | **10,590 words, 0:00-47:06, ends with a sign-off: not truncated.** 726 is what plain `wc -w` prints for Devanagari; UTF-8 locale gives 10,967 incl. timestamps |

## 2. Numbers side by side
| | History | Cleopatra | Hindi |
|---|---|---|---|
| words per minute | 140 (blocks 126-149) | 116 (blocks 109-131) | 223 Hindi words/min, **not comparable** to English |
| sentence length mean / median | 18.5 / 17 | 6.5 / 6 | 21.6 / 17 (**unreliable**: captions lack punctuation) |
| sentences under 8 words | 7.2% | 71.0% | 12.1% |
| sentences over 25 words | 19.0% | 0.0% | 26.2% |
| question sentences per 1,000 words | 0.56 | 1.3 | 1.6 |
| "you" per 1,000 words | 1.1 | 8.4 | 2.5 (+2.1 for the look/see marker) |
| "we/us/our" per 1,000 words | 2.3 | 8.0 | (not counted: Hindi forms differ) |
| chunk-gap pauses visible in timestamps | yes: ~18-21 slow chunks, all at scene changes | no | no (88% of intervals are 7-9 s) |

## 3. Findings I am most sure of (evidence in three files or clear in one)
1. **Pace is flat in all three.** No section is told faster or slower for effect (History blocks stay within 126-149 wpm, st.dev 4.8; Cleopatra 109-131). The only visible stops are between blocks in History (about 7-10 s extra, 18-21 chunks, each followed by a new place/era/person). Nothing in the timestamps shows sentence-level pauses.
2. **A one-line beat after a run of longer sentences lands the emotion, and the beat is separate from the fact.** History (a five-word sentence about a king unable to sleep after a war, 43:52; a three-word fact about death, 29:47) and Cleopatra (11:19 teaser line, 11:23 fact; 15:33 one-line paragraph). Note the contrast: in History only 7% of sentences are short; in Cleopatra 71% are, and the beats still stand out because they get their own chunk (2-4 s) at a slightly slower pace.
3. **One concrete, odd, physical detail next to the big event does the emotional work; named feelings do not.** History: a legend of a boy born holding a blood clot (1:47:57); Cleopatra: the carpet and the purple sails (8:05-8:29, 12:44); Hindi: parents writing names on children's hands (24:19-24:27). In all three the labelled feelings ("fierce", "she was afraid", "tragedy") are the weakest lines.
4. **Planting a promise and paying it later works.** Hindi: trailer items at 0:00-1:16 all return on screen later; "wait a little" at 10:35 pays at 13:22-14:34. History: Gilgamesh in the opening and the closing (but see doubts: he is never told in between). Cleopatra: the name is withheld for 40 s (0:14-0:40).
5. **Endings that return to the opening image are the strongest endings** (History 2:31:08-2:31:42; Hindi 46:42-46:58). Cleopatra closes with a moral, a link to English study and a channel pitch (17:52-19:32, 16% of the runtime) and is the weakest ending.
6. **What the three share as weaknesses:** emotion by label; lists of facts (History social pyramid, 2:44 long; Hindi institution lists 36:52-41:55; Cleopatra education list 2:06-2:52); a moral or a channel pitch at the end; template phrases (History "fierce and brutal", Hindi connector pair "but" + "now").

## 4. Findings I am least sure of
- Anything about **pauses and tone**: the timestamps are caption chunks (History: variable; Hindi: fixed 7-9 s; Cleopatra: 1 s granularity). A 12 s gap may be music, a visual cut or a breath. I cannot tell.
- **Which file is closest to the wanted feel.** None is a calm myth. History's story passages (Kadesh 13:53-16:40, Siddhartha 29:01-29:47, Ashoka 43:30-43:54, Genghis 1:47:52-1:48:18) and Cleopatra's carpet scene (8:05-8:29) are the nearest in shape. Hindi is an urgent news explainer and transfers structure only.
- **Sentence-length numbers for the Hindi file** (captions lack punctuation).
- Whether Cleopatra's short, pronoun-led sentences are liked for their calm or only because they are simple English (the channel's purpose). I would copy the story shape (problem, plan, act, twist), not the sentence shape: 42% of its sentences start with she/he/they.
- History's callback to Gilgamesh may be weaker only because a caption segment is missing; Genghis and Joan appear without an introduction line after 9-16 s gaps, probably caption loss.
- Hindi translations and glosses are mine; I did not fact-check any claim in that video (political, contested). None should be reused.

## 5. Candidate rules that appear in 2-3 files (for the skill author; ratings are my judgement)
| rule | files | transfer to calm English myth retelling |
|---|---|---|
| Give the key beat its own short sentence, after longer ones | History, Cleopatra | yes |
| Tease the event one line before it | Cleopatra (11:19), Hindi (9:55, 10:35) | yes |
| One concrete physical detail beside each big event, no feeling words | all three | yes |
| False turn then correction (rumour, mistaken news) | Cleopatra (15:12-15:26); Hindi (hospital strike flips the plan 18:01) | yes (myth messenger errors) |
| Plant a motif or promise and pay it back; end on the opening image | History, Hindi | yes |
| Keep variants or doubt open at the key point ("some say", "no record") | History, Cleopatra | yes, once at the frame; unsure if repeated |
| One sensory picture per place or act | Cleopatra (12:44), History (1:45:02, 1:46:10), Hindi (7:43-7:52) | yes |
| Set irony early, spring late | Hindi (4:03-4:34) | yes (oath, prophecy) |
| Stay calm: low "you" frequency | History (1.1 per 1,000) vs Cleopatra (8.4) | unsure: no evidence on which suits the user |
| A moral or a pitch at the end | Cleopatra, partly History (2:31:27) | avoid; the user complained about lesson tone |

## 6. Questions for the user (sent to MAIN)
1. Which of the three do you mean by liked (voice and pace, or story shape)? The text alone cannot show tone.
2. Do you have the audio or word-level timestamps? That would give real pause lengths; the caption timestamps cannot.
