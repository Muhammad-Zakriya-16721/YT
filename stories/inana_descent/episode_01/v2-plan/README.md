# Inana’s Descent · V2 production plan

**Ready for implementation. No V2 footage, voice or score has been generated.** Keep the 12–14 minute brief, woodcut art, presenter-free format, third-person narration and accepted 06 Story takes. Preserve V1. Work in a new private episode directory for every render pass. No publishing or paid compute is included in this decision.

[Comparison study](comparisons.md) · [26 timed edit decisions](timeline.csv) · [V1 edit](../film/edit.csv) · [Source map](../episode.md) · [Production record](../production.md)

The local review.html opens alongside the private film folder. Select a scene and press Play selected scene. Rebuild with python3 build_review.py from this folder. The scene stopping point is approximate in the browser. Use the CSV for exact frame boundaries.

## The promise

A woman follows every instruction a goddess gives her. When the rescue succeeds, the demons demand that woman in exchange. The viewer should feel the risk of doing everything right.

The story has two related questions. Will Inana defend the woman who saved her? Once that is settled, why does she choose the one person sitting above the dust? The poem leaves the second motive unsettled. Do not imply that dress proves betrayal. End with the mourner and the sister the poem praises.

**Working package.** Inana’s Descent: Who Takes Her Place? One thumbnail shows the minister below Inana’s outstretched hand, with a third shadow crossing the gap. Alternative title for testing is The Goddess Who Had to Leave Someone Behind. Use the same image when comparing titles. A second thumbnail test can compare the hand with a silhouette diminished by the seven doors. No answer in the thumbnail. Check legibility at 160 pixels. Retain a single title after the spoken hook. Use the five [V1 navigation points](../film/chapters.txt) as placeholders until final export.

## What the cut actually needs

V1 has 154 shots made from 44 plates, median 4.85 seconds per shot. These are measurements of this project. No target cutting speed follows from them.

| V1 clock | Evidence | Decision |
|---|---|---|
| 00:31.67–00:50 | Same city behind two tablet graphics. The second names seizure and price over seven minutes before the turn. | Make the first visit an invitation to read further. Reserve numbered answers for the return. |
| 04:23.33–05:02 | Six shots, 38.67 seconds on plate 12. Labels move while the human consequence stays abstract. | Make each loss change the next image. Retain an unobtrusive count only if viewers lose their place. |
| 05:10.15 and 10:42.26 | The spoken sitting action lands on an empty throne. The later narration recalls it over another empty seat. | Show both acts of sitting from the same height. This is the first prototype. |
| 07:12–07:30 and 07:37–07:54 | Plate 23 is repeatedly reframed, including graphic circles. | Give the queen a gesture and each visitor a distinct response. A reverse angle should answer the prior image. |
| 08:24–08:52 | The same tablet appears in three separate views. | Preserve its size and orientation. Line 7, damaged line 8, seizure at 9 and condition at 12 become one guided reading. |
| 10:08.79 and 10:55.25 | Lulal gets a city view. Later the blue necklace returns in the condemnation shot. | Add a distinct dusty companion. Standardize the return costume without inventing an on-screen restoration. |

## Implementation order

1. **Make the proof locally before a GPU job.** Use V1 timing as a temporary guide. Draw and render the four short excerpts below as a silent 1080p sequence with a shared throne, lighting and characters. Attach the existing clean narration afterward. Save a comparison with V1 at matching volume. Test effects last. No need to regenerate all art to learn whether the reversal works.
2. **Resolve sound-independent story decisions.** Test the opening and the two uses of the clay. Decide any wording changes now. Keep only changes that fix a real misunderstanding. Pick pronunciation targets and record short replacements. Re-align the accepted lines, then calculate final shot durations from those word anchors. A shifted start invalidates downstream timecodes even if the shot content stays the same.
3. **Build the full silent picture.** Work from the 26 rows of timeline.csv. Use 1920 × 1080 at 24 fps with sufficient source pixels for the deepest crop. Make hero scenes as individual high-resolution images and layered or rigged assets. Keep readable holds. Render and verify each shot before joining. Keep V1 filenames out of write paths.
4. **Attach the locked voice.** Export a voice-only comparison. Check every transition, key word and subtitle against the assembled picture. If a line finishes late, re-edit the hold or preceding action and update the timing sheet. Never repair a sync problem with global speech stretching.
5. **Build restrained sound after alignment.** Compare effects-only and scored versions on the same cut. Generate a small pilot first. Retain independent dialogue, room, action and music tracks. Keep rights, source settings, accepted output digests and revisions. Produce a clean dialogue master, mixed review, captions, thumbnail tests and source notes.
6. **Review, then decide.** Complete the release checks below. The creator decides on release separately.

### First proof · 65 seconds in four excerpts

| V1 interval | Exact visual job | Test |
|---|---|---|
| 04:43–04:55 | The line slips from her grip, the hand opens and the last cloth crosses the frame. | Can someone see two different losses without text? |
| 05:05–05:26 | Queen rises, brief vacancy, Inana sits by 310.15 s. Seven judges look, speak and shout. | Is it clear whose throne changed hands and who is now judged? |
| 10:26–10:46 | The man is already sitting. Use a shot with matched camera height before naming him. Recall the occupied throne at 642.26 s. | Does the earlier act come to mind without a label? |
| 10:48–11:00 | Milk falls before Inana looks. Match the judges' gaze, anger and command, changing the face. | Does the viewer see that the person once judged is now judging? |

These are editorial samples with gaps. Review the continuous narrative again before approving the edit. If the first proof fails, correct composition and blocking before adding detail. A simpler cut between three clear poses is preferable to a confusing continuous move.

## Picture direction and evidence

- Keep the ochre, ink and lapis palette. Reserve strong blue accents for the goddess and her belongings. Stage the low world with narrower light. Return daylight gradually. Avoid constant floating particles and automatic zoom on every shot.
- Create front, profile, three-quarter and silhouette references for Inana, Ninshubur, Ereshkigala and Dumuzid. Record eye height, hairline, dominant cloth, hands, jewelry and scale. Create secondary sheets for Neti, gods, companions, judges, visitors and escorts. Check neighboring shots side by side before animation.
- Build one reusable threshold in Blender or equivalent layered artwork. Use registered foreground jamb, door, bolt and rear passage. Animate hinge rotation, garment weight and hand contact independently. When the camera moves, foreground geometry should occlude the subject. Keep a layer ledger after each removal. Show the last loss through a shadow or cloth wipe. Use plain modest coverage as an illustrative convention.
- Use a visual rhyme three times. The space behind Inana belongs first to Ninshubur and later to the mace bearer. The queen’s seat belongs next to Inana, with a parallel under the tree. An instruction to mourn returns as grief that cannot be rehearsed. Save full animation for the change of state in each pair.
- Evidence boundary from [Oxford ETCSL](https://etcsl.orinst.ox.ac.uk/section1/tr141.htm). Lines 129–163 give the gate order and a variant at the first. Lines 164–172 require an occupied throne. Lines 348–367 support the visual contrast and echoed judgment. Do not import the Babylonian retelling, a diagnosis for the queen or a seasonal explanation for the half years.
- [CBS 13902](https://cdli.earth/artifacts/268913) and [CBS 06894](https://cdli.earth/artifacts/264321) are different witnesses. No commercial clearance for photographs is assumed. Default to original labelled line guides with paraphrases. Use a verified photograph only after recording asset-specific permission. A decorative clay render stays labelled illustration. Do not invent cuneiform or model the composite as a single intact object. Map the excavation site separately from the mythical journey.

### Voice decisions

Keep the accepted opening and return. Do not regenerate 2,029 words. Work with narrator_v2, 06 Story, Ming Tiny 7.9B and the existing [runner](../voice_run/). Preserve the exact approved reference, weight revision, environment and baseline seed 1234. A seed cannot guarantee identical performance across changed text and hardware. Store every candidate WAV and its metadata.

| Take and V1 seconds | Audition | What wins |
|---|---|---|
| 04 at 150.31 and 12 at 368.31 | Compare the two readings of Ur against a checked pronunciation source. | One canonical reading and matching tone. Replace only the conflicting sentence. |
| 20 at 631.25 and 645.80, 21 at 670.05 and 691.77, 22 at 697.80, 23 at 732.22 | Compare Dumuzid in context. The middle syllable drops in two conspicuous places. | A consistent, intelligible name. Keep the three-syllable example as a provisional performance reference. |
| 21 at 674.63, 680.43, 682.45, 687.79 | Utu and possessive can sound like “you two.” Verify a spoken form first. Test the whole appeal with a phonetic input and a natural pause. | A listener recognizes one person across all references. Keep Utu in the captions. |
| 23 at 752–757 | Optional quieter question versus original. | Retain V1 unless the new line sounds less performed and matches the following sentence. |

For each flagged line compare existing audio, phonetic rendering and one phrasing variation. Hold every other control fixed. Avoid three identical seeded runs. Listen blind at matched level including the neighboring sentence on each side. Check starts, endings, breaths, pitch jumps, dropped words and names. Align to the clean, canonical written script. Record reasons for keeping an original as well as for replacing it.

### Sound decisions

**Pilot first.** Test one bolt, a stone-bead contact, one cloth movement, one drum and a short exterior bed. Start with original recorded or generated effects. Use MOSS-SoundEffect v2.0 and Stable Audio 3 only after checking the available build, terms, supported inputs and runtime memory. One copy-paste cell per creator-operated job, resumable outputs and a verified ZIP. Ask before paid runtime creation. No automatic hardware upgrade.

- **00:00–00:32.** Clear voice and cloth. Try a darkening room at the shadow, followed by a short instrumental entrance only after the name. Drop the music if the title feels like an interruption.
- **03:50–05:32.** Test one original sparse cue with less density through the doors. If synchronized layers are available, peel them away. Otherwise use one coherent cue and edit rests. Do not depend on seven separately generated pieces matching. Replace the gate-five bead texture with the ring. Compare no score against a version that withdraws before the verdict.
- **05:32.84–08:39.** Align the first actual strike to the drumhead. Let the decay carry the change of place. Give the two visitors a close room. Let plant and water create the lift into the rise. End any relief before the judges seize her.
- **09:16–11:00.** The first defense should be easy to understand on a phone. Protect the gap at 09:48.3–09:49.5. Try ordinary wind under the apple tree, then recall the judges’ room under the command. Avoid scoring the husband as a villain.
- **11:34–12:54.** Try a brief loss of spatial depth at the fragment. Test the last question dry and the last praise without the late V1 swoosh. One quiet, unresolved ending is enough. Credit original sound as modern interpretation.
- V1 measured −14.6 LUFS integrated and −0.8 dBTP. For V2 compare at matched speech level. Start with a −1.5 dBTP ceiling and check the encoded true peak stays below −1 dBTP. This is an editorial target. Test stereo, mono, headphones and a phone speaker. If a consonant disappears, remove or move the competing cue first.

## Decision and release checks

- **First viewing.** Ask a small set of fresh viewers separately for an unaided retelling before asking about names. Record where confusion began and their actual words. Ask who helped, who was threatened, why the throne matters, what the tablets leave open and whom the last line praises. If two people independently report the same confusion, rework that moment and retest. This is a practical editorial rule, not a statistical result.
- **Sound off.** Can one follow the occupied throne, seven losses, substitute, rejected candidates, and reversal by the tree? **Eyes closed.** Are names stable and the ending comprehensible? Check the score against the same unscored scene with levels matched and order varied. Keep the simpler version if it communicates equally well.
- **Technical sign-off.** Check full normal-speed playback, mobile text size, safe framing with captions, continuity and all planned sync points. Verify no missing frames, correct first and last frame, identical picture stream across exports, A/V duration difference below one frame, final decode, chapter offsets and checksums. Record the distinction between a technical pass and a human review.
- **After publication, if authorized.** Compare the first 30 seconds with title and thumbnail expectations, then inspect the first source transition, repeated gates, resurrection, first defense and lament. Log dates, audience mix and any competing explanation. A replay may signal confusion. Only turn techniques into channel defaults after they work again in a later story.
