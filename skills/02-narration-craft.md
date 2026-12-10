# 02-narration-craft: telling a myth or history story aloud (third person, calm, one narrator now)

Written 2026-12-10 from 12 transcripts of narration the USER likes, read by four sessions (`notes/narration/`), plus the USER's decisions (`notes/NARRATION_PLAN.md`, end) and a code check of Voice Studio. Skill 01 stays the source for facts, status words and TTS-safe writing; this file only says how to TELL it. Not a replacement for listening: every rule below is to be confirmed by ear on the real voice (section 12).

**Confidence labels.** STRONG = seen in 2 or more files, or computed. MEDIUM = one file. UNSURE = inference, or the reader marked it unsure. **OUR PROPOSAL** = a number or choice no source gives; test by ear. **USER** = decided by the user. **[APP]** = verified in `studio-app/` code (section 9).
**Evidence keys** (all in `notes/narration/`, timestamps `m:ss` or `h:mm:ss`): G = gilgamesh_deep_dive_history, HC = history_of_civilization, CL = cleopatra_ai_simple_english, CR = craziest_manish_the_tech, K = kallaway_storytelling, HM = humm_five_techniques, VG = vinh_giang_speak, DP = dramapop_archmage, PR = podcast_prakhar_detective, RS = podcast_raj_shamani_detective, PT = lecture_paritosh_storytelling, HG = hindi_gaza_explainer, S1..S4 = SUMMARY_narr-reader-1..4. **Hindi/Hinglish files (HG, PR, RS, PT; MAIN's plan counts five, the readers' notes show four) are used for structure and rhythm only.** No transcript text is copied here (public repo); quotes are at most 15 words.

## 1. Purpose and scope
Problem (USER): video 1 sounded like a robotic lesson: bad pacing, no emotion. Cause (MAIN diagnosis): skill 01 optimises accuracy and TTS safety; nothing taught how to tell a story. Scope: third-person retelling of myth and history for a 12 to 14 minute video, ONE narrator now, more later. Out of scope: jokes (USER: none in myth), first-person anecdotes, lists/explainers (CR is an explainer, not a model), channel branding or calls to action.
USER likes: story shape (reveals, stakes, planted clues), pace and silences, character voices and dialogue, simple clear English (CL). The voice (narrator_v2) is liked; the app cannot change tone, speed or voice per paragraph (section 9), so almost everything below happens in the TEXT and the pause markers.

## 2. Pipeline
1. **Fact sheet** (skill 01): claims with status and source, names with respellings. Nothing in step 2 may add a claim to it. Every invented detail goes in the sheet marked `invented`.
2. **Scene cards**, one per scene, before any prose: place (one phrase + one measurable fact or one image the source gives); who wants what; what is at risk and the clock, if the source has one; clues the SOURCE plants (so they can be paid later); the turn; the last beat (stake) that leads into the next scene; tense; speech lines (who, exact words from the source).
3. **Preview and last line first** (K S15 8:33 to 9:37, MEDIUM): write the 10 s preview and the final line, then the middle.
4. **Told story** with section 4. Present-tense scenes, past-tense frame (N10).
5. **Voice pass**: pause markers by section 6, respellings and TTS rules by skill 01 R13 to R17. Run `skills/tools/narration_stats.py` (section 12).
6. **One-paragraph test** with the real voice, 2 or 3 takes of the hardest paragraph, before generating the rest (NARRATION_PLAN step 4). Then listen to a whole scene before the next.
Output format today = skill 01 section 2 (`script` JSON, paragraphs). Do not change it; the tagged source format in section 8 is NOT SUPPORTED and must be converted before the app.

## 3. What the evidence can and cannot say
- Captions give words and 1 s timestamps, not sound. Only pauses of 8 s or more can be trusted (S1); short pauses are invisible in every file. Tone, pitch, breath: unknown for all 12.
- No file is a solo, calm, third-person myth narration. G is the closest (a told epic; one narrator). HC is documentary summary. CL is simple English (a listening-practice channel). DP is 84 minutes of dialogue, no narrator (S3). PR/RS are interviews. K, HM, VG, PT are lectures (their claims need an example in the same file; unsourced figures, for instance K's brain science, 80% bounce and "peak every 2 to 5 minutes", are NOT rules).
- Which file is closest to the USER's taste: UNKNOWN. Shape rules (N1 to N27, N39 to N46) transfer best; sentence-shape numbers differ between liked files (section 4 E).

## 4. Rules

### A. Opening: preview (about 10 s) and prologue (30 to 60 s) [USER format]
| # | Rule | Evidence | Conf. |
|---|---|---|---|
| N1 | PREVIEW: 1 to 3 sentences, about 10 s, the stake of the whole story in concrete nouns. No greeting, no channel name, no empty teaser ("you will not believe"). Length OUR PROPOSAL: 20 to 30 words (10 s is about 23 words at G's measured 136 wpm). Skill 01 R8 still applies. | First line concrete: K 11:02 to 11:28 and again 49:15 to 49:32. A one-minute spoken trailer of the whole arc: G 0:31 to 1:29. Trailer of concrete claims, each paid later: HG 0:00 to 1:16 (S2). Cold open from the climax: PR, RS (S3). | STRONG that a compressed preview opens; MEDIUM for the concreteness rule |
| N2 | End the preview on a short stake line (2 to 6 words), then silence. Silence length OUR PROPOSAL 2 to 3 s (G's was about 10 s after a 60 s trailer; that would be out of scale after 10 s). | G 1:29: two-word stake, next caption 17 s later for 17 words = about 10 s | MEDIUM |
| N3 | Hold back the outcome or the name: tease one line before it, then give it. | CL 11:19 then 11:23; HG 9:55 and 10:35 (S2). Name withheld 40 s: CL 0:14 to 0:40. | STRONG (tease); MEDIUM (name) |
| N4 | PROLOGUE, 30 to 60 s (USER) = about 70 to 150 words OUR PROPOSAL (30 s at 140 wpm = 70). Plain frame only: when and where (one fact), what the story is (one sentence), what the source is (clay tablets, once), then straight into scene 1. NO history of the find, NO statement of the meaning. If the tablet is broken, say so once here. | HC opens with one plain framing sentence then the story (0:00 to 1:09). G's prologue is 6.6 min at mean 26 words per sentence, 50% over 25 words, the most lecture-like part (S1; UNSURE if it hurts). Variants honest once at the frame: S2. | MEDIUM |
| N5 | ORDER. Preview: stake first, place last. Prologue and every scene: place first, one phrase. Reason: see section 5 item 1. | K H2 58:02 to 1:00:41 (what and why first, where "is the icing"); HM 1:28 to 1:51 (location first); G opens on time, place and object (0:31). | UNSURE (the teachers disagree; resolved by us) |

### B. Scene setting
| # | Rule | Evidence | Conf. |
|---|---|---|---|
| N6 | A place gets one or two sentences: one measurable fact or distance, plus one sensory picture. Then the person acts. | Measurable fact + distance image: G 11:17 to 11:29; sensory list for a wild place: G 36:13 to 36:48. One sensory picture per act: CL 12:44 to 12:50, HC 1:45:02 and 1:46:10, HG 7:43 to 7:52 (S2). | STRONG |
| N7 | Introduce a person with name + one tag at first entry; important ones by contrast or by what others do on seeing them. | Name and tag: CL 6:22, HC 5:02. Contrast: G 13:14. Others' reaction: G 10:16 to 10:28. | STRONG (name+tag); MEDIUM (contrast) |
| N8 | Show what people suffer before naming the cause. | G 9:27 (fathers weeping) then the name at 9:59 | MEDIUM |
| N9 | Pivotal moments (3 to 5 per video, OUR PROPOSAL) are scenes: place in a phrase, action verbs, exact short words, a body reaction. The rest is summary, short. | HM 0:58 to 1:21 (before/after pair) and the five elements 1:28 to 6:50. No ratio is given anywhere. | MEDIUM |
| N10 | TENSE [USER: scenes in present tense]. Past tense for the frame, the source ("the poem survives on tablets") and anything before the scene. Change tense only at a paragraph start, never inside a sentence. | Present-tense openers in CR 0:36, 15:04, 48:20 (an explainer); HM examples 1:36 to 1:43 (first person, inferred); G is past tense throughout. | UNSURE (evidence is weak; USER decision) |
| N11 | Details only if they return later or the source gives them. No catalogues of the place. An inventory in the plot (the poem's nine adornments) is told once, then paid off. | Listing the place is a named beginner mistake: HM 2:07 to 2:24. Lists as story: HC 10:30 to 13:14 (2:44 long), HG 36:52 to 41:55, CL 2:06 to 2:52 (S2). | MEDIUM |

### C. Stakes, planted clues, payoff
| # | Rule | Evidence | Conf. |
|---|---|---|---|
| N12 | Stakes = someone to follow + something at risk + a clock if the source has one (the three days and nights). A specific deadline beats a vague one. | K S4 47:29 to 49:07; 48:06 to 48:22; worked example 41:26 to 41:59 | MEDIUM |
| N13 | Plant what the SOURCE gives, silently, in the scene it belongs to; pay it with the same words later. Never invent a clue to foreshadow (skill 01 R1, R7). Never announce a clue ("remember this"). | Planted then paid: RS 3:52 then 10:46; PR 16:13 then 16:40; DP 7:57 (audience knows, every insult pays); HG trailer items return (S2); CL name. A twist needs earlier clues: K S7 44:01 to 44:26, worked example 43:12 to 43:53. | STRONG |
| N14 | Link beats with "but" or "therefore"; avoid a chain of "and then". | K S1 2:41 to 3:47, worked example 4:00 to 4:52 | MEDIUM |
| N15 | Reveal at the end of the sentence, or in the very next short one. | CL 8:14 to 8:22; HC 29:29 to 29:47 | MEDIUM |
| N16 | When the source has a false turn (wrong news, a trick), tell it, then correct it right away. | CL 15:12 to 15:26; HG 18:01 (S2) | STRONG |
| N17 | End a scene on a stake or turn, pause, and open the next from that last beat. When a question is answered, the answer carries the next risk. | G part ends 41:56, 51:22, 1:04:01, 1:35:49 then 5 to 7 s; next part starts from the last beat (51:22 to 52:07). K S9 52:05 to 53:19 (no gap between closing one loop and opening the next), S11 53:03 to 53:27. HC 7 to 10 s stops at topic changes. | STRONG |
| N18 | A contrast or opponent, and someone to follow. | K S18, S19 | UNSURE |

### D. Emotion: concrete physical detail and short plain sentences
| # | Rule | Evidence | Conf. |
|---|---|---|---|
| N19 | Plain spoken words, concrete nouns, no stiff register for narration, thoughts or speech. Simple English like CL, but NOT its sentence shape (N28 to N31). | K 6:55 to 8:25; HM 3:56 to 4:29 and 6:32; VG sample 23:48 (S4 A3). CL: 42% of sentences open with he/she/they, 71% under 8 words, none over 25 (S2 weakness). | STRONG (register) |
| N20 | Do not name the feeling. Give a body action, an object, a duration, a plain fact. | G 1:01:50 (refuses burial six days and seven nights), 1:02:12, 1:40:12; HC 1:47:57 (born holding a blood clot); CL 8:05 to 8:29 and 12:44; HG 24:19 to 24:27 (parents write names on children's hands); HM 4:29 to 5:34 and 7:54 to 8:02. In all three S2 files the labelled feelings are the weakest lines. | STRONG |
| N21 | If a feeling must be named, name it once at the turn, then give 2 or 3 images. | G 1:05:48 to 1:06:10 | MEDIUM |
| N22 | A beat = one short sentence after longer ones, alone as a sentence or, at the biggest moments, alone as a paragraph. | HC 43:52, 29:47, 23:34, 1:19:23; CL 15:33, 11:43, 4:05; K P1 (5:00 to 6:30). | STRONG |
| N23 | Let silence or understatement deliver a reveal ("neither spoke") rather than an adjective. | RS 6:16, 8:35; PR 57:08; DP gaps before reversals 25:32 to 26:00, 35:35 to 35:56; G 1:46:32. (Hindi/dialogue: structure only.) | STRONG |
| N24 | Concrete specifics: numbers, durations, named things, in most paragraphs. | S3 finding 1; PT 31:09 to 35:04; K D1 (49:48, 48:33 to 48:41); G (six days, seven nights). | STRONG |
| N25 | No invented inner thoughts or motives. Thoughts only if the source states them. This is a fidelity rule of ours (skill 01 R7), not evidence; the lecture advice for "raw thoughts" is for first-person anecdotes. | HM 3:11 to 4:29 (first person; clashes with a calm epic voice: S4 C5) | OUR RULE |
| N26 | Repeat one dread image or object as a motif across the story; ring it at the end. | G 57:51, 1:05:57, 1:11:10, 1:16:07; HC social pyramid 10:30, 19:01, 1:39:08 | STRONG |
| N27 | Triplets of short parallel sentences for weight, at low dose. | G 10:28 to 10:36, 58:53 to 59:00, 1:49:27 to 1:49:36; CR 41:29 to 41:37; HC 2:31:27 to 2:31:42; CL 5:52 to 5:59 | STRONG |

### E. Sentence rhythm
| # | Rule | Evidence | Conf. |
|---|---|---|---|
| N28 | Vary length: runs of short sentences broken by a long one. Avoid 4 or more sentences in a row of nearly the same length (OUR PROPOSAL: "nearly" = within 2 words; the tool counts it). | K P1, P2 (5:00 to 6:55). A demo passage the reader counted: lengths 3,6,5,5,9,5,5,5,5,5,2,9,2,3,9,11,19,31,14 (S4; the numbers are the reader's). | MEDIUM |
| N29 | REFERENCE BAND, not a pass mark. Retelling G story parts: median 10 to 14 words, 16 to 36% of sentences under 8, 5 to 17% over 25 (whole episode 13.8 mean, 12 median, 27%, 10%). CR matches (14.1, 12, 27%, 10%). The other liked files differ: HC 18.5 / 17 / 7% / 19%, CL 6.5 / 6 / 71% / 0%. So liked files span a wide range; stay near G, and be able to explain any deviation. | S1 tables; S2 section 2 | STRONG (computed) as a reference; shape choice is a taste decision |
| N30 | Allow a crescendo: after a run of short sentences, ONE long (20 to 30 words) sentence that carries the rising action. Conflicts with skill 01 R12 (22 words at most, judgement not evidence): MAIN to decide (suggestions file). | K P3 (reader's count); G story parts have 5 to 17% over 25 words | MEDIUM |
| N31 | Do not open 3 or more sentences in a row with the same word, except a deliberate refrain. | CL: 25 such runs, the longest 10 sentences with "She" (5:44 to 6:16) | MEDIUM |
| N32 | Paragraph = one scene beat of 2 to 6 sentences (skill 01 R12). A one-sentence paragraph is allowed for an N22 beat: each paragraph is its own clip, with the video's gap after it. | skill 01 R12; CL 15:33 | MEDIUM |

### H. Endings (F, pauses, is section 6; G, pace, is section 7)
| # | Rule | Evidence | Conf. |
|---|---|---|---|
| N39 | End by returning to the opening image or object. | HC 2:31:08 to 2:31:42 (callback to the opening hero, parallel triple); HG 46:42 to 46:58 (S2); G 1:50:03 to 1:50:28 (clay carving at 0:31 returns) | STRONG |
| N40 | No moral line, no lesson, no pitch at the end [USER: lesson tone is the complaint; skill 01 R11]. The weakest ending in S2 has a moral and a pitch in the last 16% of runtime. | CL 17:52 to 19:32; HC 2:31:27 partly; G 1:49:27 to 1:49:52 (moral paragraph) | STRONG |
| N41 | Close the question the video opened. A chapter may end on ONE small open stake that the next preview picks up (our series is 3 chapters). | K E2 22:38 to 23:02 (no cliffhanger) vs K S9 and S12 (keep opening loops); G part ends 51:22 | UNSURE |
| N42 | Last line short, concrete, able to stand alone. | K E1 8:42 to 8:50 (one line, no example) | UNSURE |
| N43 | If the source has two versions at the key point, keep both once ("some say"), then go on. Repeating this is lesson tone. | CL 9:16, 16:12 to 16:21; HC 1:19:55 (S2) | MEDIUM (once); UNSURE (repeated) |

### I. Narrator presence
| # | Rule | Evidence | Conf. |
|---|---|---|---|
| N44 | In the story body the narrator does not say "you", asks no questions, and comments about once per 15 min, interpretive only. | G: 3 "you" hits in 110 min (two in the intro), 2 narrator questions, 6 to 8 asides in 110 min. HC: about 1 comment per 10 min, 1.1 "you" per 1000 words. CL: 8.4 "you" per 1000 words and 4 meta comments, with a moral and a pitch at the end (S2). | MEDIUM (G, HC agree; which the user prefers: UNKNOWN) |
| N45 | Do not tell the listener what to do with the text: no "notice", "remember", "look at", "think about", "hold on to", "read slowly". Plant the clue, then pay it. | Observation about OUR drafts (section 13). The idea that lesson mode vs story mode sounds different: S3 section 5 (hypothesis, needs a listening test). | UNSURE |

## 5. Taste conflicts and how they are resolved (the USER can overrule every line)
1. **Location first or last?** K: where/when comes last, "icing" (58:02 to 1:00:41). HM: say the place first (1:28 to 1:51). Both are modern examples (S4 C1). Resolution for a calm myth: PREVIEW stake first (nothing to place yet, 10 s); PROLOGUE and SCENES place first in one phrase, because the listener has no picture of ancient Sumer and G also opens on time and place (0:31). Test: style notes.
2. **Little detail or paint the picture?** HM: do not list the place (2:07 to 2:24). K: paint it with words, because without a picture the listener loses the thread (1:05:13 to 1:05:45; S4 C2). Resolution: at most 2 sentences per place, details only if the source gives them or they return (N11), because our video shows pictures (the look and scene plan carry the rest: our inference from K's own reason).
3. **Fast or calm?** K: start at high intensity, event every 2 to 5 min (unsourced figures, 55:38 to 57:28). VG: slow and soft for emphasis. All liked narration files run at 116 to 140 wpm (S2, G 136). Resolution: calm. One event (turn, reveal, stake change) per scene as OUR PROPOSAL; do not adopt K's numbers.
4. **Jokes.** G, HC, CR use them; USER: none in myth. Not copied.
5. **Raw, neurotic thoughts** (HM) against a calm epic voice: none; no invented thoughts (N25).
6. **Moral ending**: none (N40).
7. **Cliffhanger or closed loops** (K E2 vs S9): closed question per video plus one small open stake at a chapter end (N41). UNSURE.
8. **Past or present tense**: USER decided present for scenes (N10); evidence weak.
9. **Source honesty in the story** (skill 01 R3 says speak every non-documented status): in a myth everything is "the story says", so one frame sentence (N4) plus a spoken note only where the tablet's break changes the plot; scholarly readings ("one way to read this") move to the description or an optional notes segment. Skill 01 R3 and R7 may need a myth clause: MAIN to decide.

## 6. Pauses: where, how long, measured or proposal
**Measured (G only, from caption gaps; 1 s resolution; excess over the words' own duration):** about 10 s after the preview's last word (1:29); about 8 s after the empty-world beat (1:30:25); 5 to 7 s at the end of each part before its title card (8:46, 41:56, 51:22, 1:04:01, 1:20:51, 1:35:49); about 5 to 6 s after key beats (54:15, 1:34:03, 1:35:49). Title-card gaps of 24 to 38 s: UNSURE what fills them (music, heading or silence). HC: about 7 to 10 s extra at 18 to 21 slow chunks, all at scene or topic changes (caption chunks; may be music or a cut: UNSURE). CL: single-sentence beats take their own 2 to 4 s chunk, a little slower (weak, UNSURE). Short pauses (under about 4 s) and breath pauses: invisible in every file, so every number below 4 s is OUR PROPOSAL.

| # | Where | Length | Basis |
|---|---|---|---|
| N33 | Put a marker only where a person would stop: after the preview, after a reveal or stake, after the place is set and before the action, at the end of a scene or chapter. Not after ordinary sentences: no file shows sentence-level pauses (inside scenes the chunk pace is even in HC and CL; G's ordinary sentence ends show no measurable pause). | | WHERE: STRONG (G part ends, HC topic changes) |
| N34 | After the preview | 2 to 3 s | OUR PROPOSAL |
| N35 | After a key beat or reveal | 1 to 2 s | OUR PROPOSAL |
| N36 | After the place sentence, before the action | 0.5 to 1 s | OUR PROPOSAL |
| N37 | End of scene or chapter on a stake | 3 to 5 s (G: 5 to 7) | G measured, scaled down: OUR PROPOSAL |
| N37b | The single emptiest or most final beat, once per video at most | 5 to 8 s (G: about 8) | G measured; "once" is OUR PROPOSAL |

Mechanics [APP, section 9]: write `[pause N]` (seconds, decimals allowed, 0 to 60) after sentence-final punctuation or at a paragraph edge (skill 01 R13). Every paragraph already gets the video's paragraph gap (default 0.6 s, a Voice setting for the whole video) after its clip, so a marker at a paragraph end gives N + 0.6 s; a marker at the paragraph START adds silence before the clip's speech. Never write a bare `[pause]` (no number): the app does not know it and the voice would say it aloud (tested, section 9).
**Budget (OUR PROPOSAL):** start with 1 to 3 markers per minute across the video and at most about 10% of the runtime in markers; a counting or refrain scene (seven gates) may exceed this inside that scene. The tool prints the numbers. Vary the lengths; ten identical `[pause 1.0]` read as a metronome.

## 7. Pace per scene type (G. Pace) [N38]
**N38** Shape pace with the text, not the voice. The app has no speed setting (section 9). Pace is shaped by sentence length, paragraph length and pauses, and by the take you choose. Evidence: G varies by content (computed): action and speeches 145 to 154 wpm, grief about 119, the empty-world beat about 91 (S1, most sure finding; MEDIUM because one file). Other files disagree or show nothing: tension slower in DP and RS, no difference in PR, the opposite in PT (S3 section 3), flat in HC and CL (S2). So: **UNSURE as a general rule; the recipes below are OUR PROPOSAL to test by ear.**
| Scene type | Text recipe |
|---|---|
| Action, quick turn | Sentences 8 to 16 words joined by but/therefore, few or no markers. |
| Speech | Short exact lines, each its own sentence, the speaker named just before (section 8). Pause only after the line that lands. |
| Grief, loss, emptiness | The shortest sentences (6 words or fewer), one physical fact and a duration (N20), a marker after the last one. |
| Setting | 1 or 2 sentences of medium length, no marker inside. |
| Counting or refrain sequence | Identical shape for each item, then break the shape once (shorter or longer) near the end; a longer pause before the last item. |
| Context, source note (rare) | At most 3 sentences, plain; facts per skill 01. |

## 8. Dialogue and reported speech now; speaker tags later
**Evidence:** exact words beat summary (HM 5:34 to 6:23; VG 24:51 to 25:21; G has 22.5% of its words inside quotes and the key emotional lines in a few words: 1:00:51, 1:01:17 to 1:01:26) = STRONG. Short and plain, not formal (HM 6:23 to 6:50) = MEDIUM. USER likes character voices.
**Now, one narrator.** Two allowed forms; choose per scene (the styles in `stories/inana_descent/styles/` test both):
- **Reported** ("Neti tells her to be satisfied"): clear with one voice. Used in video 1 by USER decision (2026-12-10) because speakers were confusing.
- **Direct, tagged:** the speaker is named in a sentence of its own, then the exact words as their own sentence(s): "Neti answers. Be satisfied, Inana." Rules: speech lines of 1 to 2 sentences; never a quote inside a longer sentence (no `She says, "..." and turns`); no nested speech; name the speaker at the first line of every exchange and alternate only when clear; the words are the source's, in our own wording where the translation licence is unchecked (NARRATION_PLAN). Quote marks: UNSURE how this voice treats them, and skill 01 R5 allows them only for verbatim one-sentence quotes; the styles use none. MAIN to decide.
**Later, several voices: proposed tagged source format. NOT SUPPORTED by the app today** (a paragraph is spoken exactly as written; a prefix would be read aloud).
```
N: Narrator text, one or more sentences.
N+: Neti answers.
NETI: Be satisfied, Inana. A power of the underworld has been fulfilled.
INANA: What is this?
```
- One line = one speaker. Prefix = `NAME:` in capitals, `N` = narrator, `N+` = a narrator TAG sentence (only names the speaker; droppable once the speaker has a voice). `[pause N]` is allowed in any line. Lines starting `#` are comments.
- Today: a 15-line export (not written, suggestions file) deletes the prefixes, joins each `N+` line with the speech line after it, and writes the `script` JSON. Later, with a voice per speaker: drop the `N+` lines, one clip per line, voice by prefix. No rewrite of the text is needed because every speech line is already its own sentence with a separate tag sentence (rule above).
- Keep a speaker list in the fact sheet (name, voice or "tag only", respelling).

## 9. What the app supports: verified in code (2026-12-10)
Method: read `studio-app/studio/textprep.py, spec.py, splitter.py, session.py, jobs.py, store.py, voice_api.py, adapters.py, docs/voice.md`, and ran `textprep.prepare_paragraph` on test strings today. "Heard" = not verified by listening.
| Feature | Status | Evidence |
|---|---|---|
| `[pause N]` in the text, N = seconds 0 to 60, decimals, optional `s` (`[pause 1.5s]`), case-insensitive | VERIFIED supported | textprep.py `_PAUSE`, `MAX_PAUSE = 60`; spec.py Script.paragraphs description |
| Markers at the paragraph start (silence before) and end (silence after); several in a row add up | VERIFIED | `lead_pause`, `prepare_paragraph`; test: `[pause 2] A. B. [pause 3]` gives lead 2.0 and pause_after 3.0; two 0.5 markers give 1.0 |
| Marker in the middle of a sentence | Works mechanically, but splits the audio into two separate takes (skill 01 R13: "APP tested"); how it sounds: not verified by me | jobs.py chunks per part; textprep.py |
| Bare `[pause]`, `[pause short]`, any other `[..]` | NOT supported: spoken aloud as text. `main_story_1.txt` has six bare `[pause]` | test: `One. [pause] Two.` gives one part, no pause, the bracket stays in the spoken text |
| Gap between paragraphs | VERIFIED: one value for the whole video, `pause`, default 0.6 s, range 0 to 30 (Voice > Advanced); added after each clip in the timeline and in episode.wav. Changing it does not make clips stale (docs/voice.md) | store.py new_project and `_RANGES`; jobs.py `_offsets`, `_export_stage`; voice_api.py `set_pause` |
| Gap between the internal chunks of a long paragraph | VERIFIED: `chunk_gap`, default 0.12 s, range 0 to 5, whole video; chunks cut at sentence ends | jobs.py around line 339; store.py |
| Pause after ONE paragraph | Only through a trailing `[pause N]`. (The design spec `spec/voice.md` lists "pause after paragraph" and per-paragraph speed in the inspector; the Voice step's pause control sets the project-wide value) | voice_api.py `set_pause` docstring |
| Speed (voice pace) at all | NOT supported: the model call takes text, steps, cfg, reference clip and prompt text only. The 0.75 to 2 times control in the Voice step changes only playback. The design spec lists "speed"; no code for it | adapters.py `tts()`; docs/voice.md "The voice model has no speed setting" |
| Per-paragraph speed | NOT supported | same |
| Tone, emotion, whisper, shout | NOT supported: no parameter. Levers that exist: the text, `[pause N]`, a new take of the paragraph (a redo is a new take with a new seed; takes can be kept and chosen), steps and cfg (whole video), and the reference clip and its exact transcript ("continuation" cloning "should" pin style: adapters.py docstring; UNVERIFIED by ear) | jobs.py seed handling; takes.py; adapters.py |
| Voice per paragraph / several voices in one video | NOT supported: `voice_id` is per video; changing it makes every clip stale | store.py new_project; voice_api.py `set_voice` |
| Speaker tags in the text | NOT supported (section 8) | spec.py: text is spoken as written |
| Quote marks | The splitter never cuts inside an open quote, so a long quoted passage stays one block; balance every mark (skill 01 R5). Effect of quote marks on the voice: not tested | splitter.py `sentence_ends` |
| Numbers and years | Always spoken as words; use respellings for names (skill 01 R14, R17) | docs/voice.md |
| Style prefix like `(a young woman, gentle voice)` (VoxCPM2 voice design) | Mentioned in `notes/yt-history-channel-notes.md` line 249 for voice DESIGN without a reference clip. Whether it works with our cloned voice: UNVERIFIED; skill 01 R16 bans parentheses in scripts; do not use until tested | notes line 249 |

## 10. What to avoid (delete on sight)
Labelled emotion ("she was afraid"; the tool lists "was/felt + adjective" patterns). Fact lists that run as story (HC social pyramid, 2:44; HG 36:52 to 41:55; CL 2:06 to 2:52): cut to what returns, or turn into one image. A moral, a lesson or a pitch as the last lines. Template phrases ("fierce and brutal" returns at HC 1:13:41, 1:28:53, 1:46:10). An empty teaser; a surprise with no earlier clue (K S7). A gap between closing one question and opening the next (K S9). Summary where a scene is needed (HM). Formal thoughts or speech (HM 4:05, 6:32). A run of same-length or same-opening sentences (N28, N31). Telling the listener what to notice (N45). A quote with no stop after it (HC 1:29:49 to 1:30:01). A name appearing with no introduction (HC 1:47:52, 1:57:30; possibly caption loss).

## 11. Checklist (the writer must pass all; "n/a" needs a reason)
1. Fact sheet exists; every invented detail is marked `invented` in it; no new plot, motive or thought.
2. Preview: 20 to 30 words, concrete, ends on a stake of 2 to 6 words, no greeting or channel name.
3. Prologue: 70 to 150 words, plain frame, source named once, no discovery history, no meaning statement.
4. Every scene card is filled: place, want, stake, clue, turn, exit stake.
5. Each scene opens with a place (1 to 2 sentences) and the tense is present; no tense change inside a sentence.
6. At least one beat per scene is a short sentence after longer ones (N22).
7. Each planted clue has a payoff in the same words later; none is announced.
8. No labelled emotions; each strong moment has an object, a body action or a duration.
9. Speech lines are short, exact, tagged by a separate sentence (or reported); none is nested in a long sentence.
10. No "you", no narrator questions, no lesson verbs in scenes; at most one aside per 15 min.
11. Pause markers only after sentence-final punctuation or at a paragraph edge; every marker has a number; budget printed.
12. Ending returns to the opening image; no moral; the video's question is closed.
13. Skill 01 checks pass (R12 to R19) and `narration_stats.py` has been run; each deviation from the reference band is explained in one line.
14. One paragraph and then one scene have been listened to with the real voice, with 2 or 3 takes of the hardest paragraph.

## 12. TESTS
**A. Script statistics (measured from text; estimates marked).** Run `python3 -I skills/tools/narration_stats.py SCRIPT.json` (also takes a `.txt` with blank-line paragraphs; add `--total-seconds S` with the real audio length after the voice step). It prints, then the reference table from the readers: sentence mean, median, SD, longest; share under 8 and over 25 words; runs of short or same-length sentences; same-first-word run; pronoun-opener share; words per minute (ESTIMATE from 13.6 spoken characters per second [APP estimate.py], the markers and 0.6 s gaps, or measured with `--total-seconds`); pause markers (count, per minute, median and longest, share of time, mid-sentence markers, unknown brackets); quoted share; "you", "we", questions; "and then" against but/therefore; labelled emotions (our word list); lesson phrases and source-talk per 1000 words; digits per 1000.
Reading it: the reference columns are different liked files, so **deviation is a prompt to look, not a failure.** Hard failures: unknown brackets (spoken aloud), mid-sentence markers. Flags to inspect (OUR PROPOSAL where numeric): a run of 4 or more same-length sentences; no sentence over 25 words in 1000 words (G: 10%); the same first word 3 or more times in a row outside a refrain; "you" above about 1 per 1000 in story scenes (G 0.3, HC 1.1); any labelled-emotion hit; more than 4 markers per minute outside a refrain scene; no marker for 3 minutes. Limits: word list is ours and small; speech without quote marks counts as narrator text for "you" and for questions (the first run on Ch 1.1 showed 11.1 "you" and 5.6 questions per 1000: all but two hits were characters, so check hits by hand); pace is an estimate until the audio exists.
**B. Listening tests (the only tests for pause, pace, emotion).** (1) One paragraph, 2 to 3 takes, then one scene, before the rest. (2) A/B/C of one scene as in `stories/inana_descent/styles/`; the user answers the five questions in its README. (3) "Where am I and who speaks" test: after a scene, can a listener say where it happens and who said what (video 1's complaint: findings file, C). (4) Retell test: 3 listeners retell a scene in 30 s after one hearing (PT lecture; UNSURE as a method). (5) Flat vs varied delivery: same scene with and without the pause and sentence-shape changes (S3 section 4).
**C. Result on our existing scripts (2026-12-10; the tool run on both; details in `notes/suggestions/narration_skill.md`).** `main_story_1.txt` Chapter 1.1 (narration text only) and `stories/inana_descent/video1/script.json` from branch `video1-inana`:
| | Ch 1.1 (docx text) | video 1 script | Gilgamesh (told) | Cleopatra |
|---|---|---|---|---|
| words / paragraphs | 1621 / 51 | 1463 / 48 | 14373 | 2270 |
| sentence mean / median | 7.9 / 7 | 9.8 / 9 | 13.8 / 12 | 6.5 / 6 |
| under 8 words / over 25 | 56% / 1.5% | 39% / 0% | 27% / 10% | 71% / 0% |
| 4 words or fewer | 28% | 9% | 10% | 40% (5 or fewer) |
| runs of 4+ same-length | 10 (longest 8) | 3 (longest 7) | n/a | n/a |
| narrator "you" per 1000 | 1.2 (2 hits; the tool's 11.1 counts characters' speech) | 0.7 | 0.3 | 8.4 |
| narrator questions per 1000 | 0 (all 9 are characters') | 0 | 0.14 | 1.3 |
| listener imperatives ("notice", "remember", "think about"...) | about 8 in 1621 words (tool says 9; hand-checked) | 4 in 1463 (tool says 6; hand-checked) | no count | n/a |
| quoted speech | not marked in text | 0% (reported speech) | 22.5% | n/a |
| markers (longest) | 0 valid + 6 bare `[pause]` | 19 (1.5 s) | pauses of 5 to 10 s | none visible |
| source talk per 1000 ("the poem", "scholars"...) | 13.0 | 15.7 | no per-1000 count | n/a |
**Real gaps (our number against a measured reference):** (1) no long sentences: 0 to 1.5% over 25 words against 10% in G, mean 7.9 and 9.8 against 13.8: the text is one band of medium and short sentences, closer to CL's shape than to G; skill 01 R12 forbids long ones. (2) Both scripts tell the listener what to do with the text, about once per 200 words in Ch 1.1 ("Remember those three phrases", "Think about the weight of that moment", "Hold on to both numbers", "Read slowly") and once per 365 words in video 1; G has about one narrator aside per 15 minutes (a different measure, same direction). (3) Ch 1.1 has runs of up to 10 same-opening sentences and 28% of sentences of 4 words or fewer against 10% in G. (4) No quoted speech (0% against 22.5%), by decision. (5) Pauses never above 1.5 s in video 1, against 5 to 10 s at part ends in G (only G measures this; caption data). (6) Six bare `[pause]` in the docx text would be spoken as the word.
**Not shown as gaps or not measurable:** share of short sentences in video 1 (39% is inside the 27% to 71% span of the liked files); pace (our estimate comes from a characters-per-second constant, not audio; only `--total-seconds` can compare); labelled emotions (zero hits, but the word list is narrow); source-talk and lesson phrases (high in both, no per-1000 reference exists, only G's about one aside per 15 min; direction suggests too many, amount UNSURE).

## 13. Evidence limits to remember
Rules marked MEDIUM come from one file; rules marked UNSURE are inference. No source gives a pause length under 4 s, a tension-pace rule that holds across files, or evidence about audience preference. The user has not yet listened to anything written with this skill: this skill is a draft until the user picks from the A/B/C styles and says why.
