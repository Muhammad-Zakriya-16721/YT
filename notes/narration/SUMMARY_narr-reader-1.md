# SUMMARY narr-reader-1 (narration craft, 2 transcripts)

Files: `gilgamesh_deep_dive_history.md` (told story, 1h50, 14,373 words), `craziest_manish_the_tech.md` (four list videos, 1h08, 10,819 words), scripts in `tools/` (plain Python, run with `python3 -I`; they read the transcripts by path and copy nothing). Only 6 short quotes per file; no transcript text copied.

## Main comparison

| | Gilgamesh (Deep Dive History) | Craziest (Manish The Tech) |
|---|---|---|
| kind | one told story, past tense, 8 parts | list of ~30 explainer items, present-tense scene openers |
| pace (wpm) | 136 net, 91-154 inside scenes | 159 overall, 147-173 by block |
| sentences (mean / median / <8 words / >25) | 13.8 / 12 / 27% / 10% | 14.1 / 12 / 27% / 10% |
| quoted speech | 22.5% of words | 0.5% |
| narrator "you" per 1,000 words | about 0.3 | about 9.8 |
| narrator questions | 2 | 6 (wonder questions at item ends) |
| pauses visible in captions | yes: 9 title-card gaps of 24-38 s, ~5-7 s before them, ~10 s after the opening payoff, 5-8 s after key beats | none (continuous captions, no usable evidence) |
| humor | ~3-4 beats, placed before a dark turn | constant, falling from 9.3 to 1.1 markers per 1,000 words over the hour |

The sentence-length shape is identical, so it does not explain the different feel. Pace, speech share, listener address, joke density and pauses do.

## Findings I am MOST sure of (evidence is direct text and counts)
1. In the Gilgamesh episode the pace varies with the content: action and speeches 145-154 wpm, grief scenes about 119, the empty-world beat after the flood about 91 (windows and method in its file, section 3).
2. Its grief is made of concrete physical facts, durations and short plain sentences, not named feelings (1:01:50, 1:02:12, 1:40:12, 1:45:27, 1:46:32).
3. Its structure: a ~60 s trailer of the whole arc that ends on a two-word stake followed by ~10 s of silence (0:31-1:29); every part ends on a stake or turn and is followed by a pause; each part opens from the last beat of the previous one.
4. Its narrator is nearly invisible in the story body: no listener address, 2 narrator questions, about one interpretive aside per 15 minutes. 22.5% of the words are characters speaking and the key emotional lines are theirs.
5. Motif and ring devices: the same dread image returns 4 times (57:51 ... 1:16:07); the walls of Uruk from 11:17 return at 1:47:11 and become the moral.
6. Craziest is mostly explainer, not told story. Its jokes, "you", modern comparisons and 160+ wpm are measurable and differ strongly from Gilgamesh.

## Findings I am LEAST sure of
1. Exact pause lengths: caption timestamps have 1 s resolution and speaker speed varies; I only trust gaps of 8 s or more (title cards, 1:29, 1:30:25). Short pauses cannot be seen at all.
2. Whether the title-card gaps are silence, music or a spoken heading.
3. Whether Gilgamesh's strong detail beats (maggot, snake, loaves) are narrator craft or come from the old epic itself; the transcript cannot separate them.
4. The shorter sentences in P5/P7/P8 of Gilgamesh may be a dialogue effect, not choice.
5. The falling humor and rising present-tense openers across the Craziest hour could come from different writing hands.
6. Which of these the user likes: UNKNOWN. Both carry the same tag.
7. 0:00-0:31 of the Gilgamesh file is absent.

## Rules with the best chance for a calm English myth retelling (shortlist for `skills/02-narration-craft.md`)
(R# = rule number in each file's table.)
1. Trailer-style opening of the whole arc, ending on a short stake, then silence (Gilgamesh R1-R2).
2. Characters introduced by contrast and by how others react; places by one measurable fact + one sensory or distance image (G R3-R5).
3. Show the cost to people before naming the cause (G R5).
4. Each section ends on a stake, then a pause; the next opens from that beat (G R6-R7).
5. Grief via a physical fact + a duration + a plain short sentence; name the emotion once at the turn (G R8-R9).
6. Repeat a dread image as a motif; triplets of short parallel sentences for weight; ring ending (G R10-R12; Craziest R10).
7. Let characters carry the key emotional lines in few words; keep narrator comments about one per 15 min, interpretive only; no "you" in the body (G R14, R16-R17).
8. Vary pace by scene (fast in action, slow in grief, slowest at emptiness) (G R15). Median sentence about 12 words, about 25-35% under 8 words, under 10% over 25 (G R20; same in both files, so a safe target).
9. State conflict or problem first, then the response; explain the culture's own logic (Craziest R4, R6).
10. Callback to earlier details near the end (Craziest R16).

## Questions for the user (not guessed; MAIN to ask)
1. Is a light joke or dry aside OK in a myth video, as in Gilgamesh (3-4 per 110 min, always before a dark turn)? Yes / no / only in some series.
2. Past tense (Gilgamesh) or present-tense scene openers (Craziest weapons part, 48:20 onwards) for the myth videos? Or test both on one scene.
3. Should the prologue (history of the discovery, 6.6 min at mean 26 words per sentence in Gilgamesh) be part of our format? The transcripts do not show whether the audience likes it.
4. Which of the two files feels closest to the target: unknown. Ask the user for one sentence on what they liked in each.
5. Technical (for the skill writer, not for the user): can Voice Studio set a per-scene speed, insert explicit 5-10 s silences, and switch voice for quoted speech? The rules 2, 4, 14, 15 depend on that.

## Suggested next step
Run the same scripts on our own robotic narration (we have no stats for it) and compare: pace by scene, sentence-length shape, share of quoted speech, silence markers, number of narrator comments. That would show which of these gaps actually exists.
