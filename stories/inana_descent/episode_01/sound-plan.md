# Inana’s Descent · chapters and sound

Original sound brief. The [full V2](v2/README.md) now has recorded dialogue and [129 effects and ambience entries](v2/sound.csv). No music yet. See the [handoff](HANDOFF.md) before scheduling more work.

## What a viewer sees

The PDF’s nine scenes help us plan. The 23 recording sections let us replace one performance without losing the others. Neither needs a visible label. Try one full-screen title, **Inana’s Descent**, after the final name of the opening, over a slowly lit piece of clay. Try a two-second hold before the next sentence, with no separate logo or musical sting. If the cut loses momentum, show the title over the tablet as the next sentence begins. Keep the first image on Ninshubur, not a title.

For YouTube, try five navigation points. Times below follow the draft, before the optional title hold. Replace them from the final export. Avoid spoilers in labels.

| Estimate | Navigation label | Transition in the picture |
|---|---|---|
| 00:00 | The woman at the door | Cold open. Introduce the single garment, then the threat. |
| 03:54 | The seven gates | The turban leaves frame. Keep the same threshold visible through successive losses. |
| 05:33 | Three days and three nights | Come up from the dark to the first real drum strike. |
| 08:25 | A few lines further down | Return to the tablet. Give the viewer time to read the change of terms. |
| 10:27 | Under the apple tree | Show the difference between dust and finery before naming the man. |

[YouTube’s manual chapter instructions](https://support.google.com/youtube/answer/9884579?hl=en) put timestamped titles in the description. Start at 00:00, use three or more increasing timestamps and allow each chapter at least ten seconds. In-picture text is a separate creative choice.

## What I could verify

- **Watched in samples, muted.** [Deep Dive History, Gilgamesh](https://www.youtube.com/watch?v=BrIoPtoWims&t=537s) showed desert scenery around 0:02–0:16. Near 8:57–8:59 I saw a dark chapter card with a centered part number and heading. A separate quotation appeared around 9:02–9:04. The video was 1:51:20 long. That double pause suits a substantial section break more than nine interruptions in a short film.
- **Watched in samples, muted.** In [Fall of Civilizations, The Sumerians](https://www.youtube.com/watch?v=d2lJUOv0hLA&t=3428s) the player labeled the Uruk section at 57:08. Around 57:11–57:14 I saw palms and a city reconstruction. At [1:08:34](https://www.youtube.com/watch?v=d2lJUOv0hLA&t=4114s) a rider appeared on rocky terrain under the war chapter label in the player. These frames establish what appeared at those instants only. The [creator’s episode note](https://fallofcivilizationspodcast.com/2019/10/25/episode-8-is-now-live/) mentions recreated Sumerian music. I could not hear either YouTube soundtrack, confirm cue timings or measure their mixes.
- **Heard separately.** In [LibriVox, Myths of Babylonia and Assyria](https://librivox.org/myths-and-legends-myths-of-babylonia-and-assyria-by-donald-alexander-mackenzie/), I sampled chapters 4 and 5 at 0:27–0:40 each, tracks 05 and 06 in the [archive](https://archive.org/details/myths_of_babylonia_1201_librivox). In chapter 4 a pause separates the setup from a quoted voice. In chapter 5 the reader spaces out Tammuz and Ishtar and takes an audible breath before continuing. I heard no clear music in those excerpts. Useful for phrasing, not a historical authority or a sample library.
- **Production evidence.** [Jonathan Menjivar’s scoring memo](https://transom.org/2015/using-music-jonathan-menjivar-for-this-american-life/) describes starting music after action is underway and pulling it before a key idea. [Museum sound designer interview](https://www.asoundeffect.com/museum-sound-design/) distinguishes creative interpretation from historical authenticity. Let the objects motivate sounds without presenting a modern score as surviving Sumerian music.

## Two moments we already have

Checked by ear and with FFmpeg silencedetect at −42 dB, minimum 0.48 s. Times are relative to each approved WAV. A quiet interval can include room tone or breath.

| Recording | Local interval | Editorial test |
|---|---|---|
| Opening | 21.69–22.68 | Let the listener believe the rescue worked. No growl, wind swell or musical warning before the demons. |
| Opening | 28.07–28.85 | Let the name finish. Use this tail as part of the title transition. |
| Return | 15.74–16.74 | Hold on Ninshubur after the demand. Leave Inana’s answer clear. |
| Return | 31.67–32.86 | Protect the pause after the question. Let “They move on” settle before any footstep. |

## Sound tests after narration approval

Start with voice alone. Build one short comparison around a gate and one around the rescue. Add the physical sound first. Add a score only if the scene gains meaning. Keep silence where the listener needs to change their mind.

| Spoken cue | First pass | Avoid |
|---|---|---|
| Instructions to Ninshubur | A single soft fabric movement if the garment moves on screen. Save the drum. | Playing everything as soon as it is mentioned |
| Neti bolts the gates | One dry wooden bar sliding into place. Leave the next word clear. | Seven identical impacts |
| Beads, ring, dress | One small stone-on-stone contact. Let the room grow quieter toward the final garment. | A falling necklace if the image only shows removal |
| The judges and the hook | Withdraw the score before the sentence. Hold stillness through the time jump. | Horror hit, screams or invented spoken dialogue |
| Ninshubur beats the drum | One close muted skin-drum strike synced to visible contact. Try a second only if the shot needs it. | A rhythmic music loop that competes with the narrator |
| The two visitors | Keep the queen’s pain in the narration. Try a thin, soft sustained texture only after she responds. | Added crying or a diagnostic interpretation of her pain |
| Inana stands | Let the texture open briefly, then take it away before the judges seize her. | Triumphant resolution |
| The return | Try a very distant echo of the earlier drum at its mention. Compare against no effect. | Anything in the two protected pauses |
| Dumuzid and the broken lines | A short milk spill if visible. Let the lament stand alone. Consider bringing back the same soft tone after the last name. | Villain music, literal buzzing over the words, or a seasonal montage that asserts a disputed interpretation |

**First sound palette.** Audition one sparse original texture, one quiet room ambience and three physical sounds. A wooden bolt, a bead contact and a muted drum are enough to start. Reuse or omit before generating more. [Stable Audio 3](https://stability.ai/guides/stable-audio-3-model-comparison-guide) has distinct variants. Confirm the loaded checkpoint before choosing a music workflow. Small-SFX is effects-only. Medium supports both. [MOSS-SoundEffect v2.0](https://huggingface.co/OpenMOSS-Team/MOSS-SoundEffect-v2.0) is a candidate for isolated actions and ambience, with 48 kHz output and up to 30 seconds per call. No reason to load both tools for the first comparison. Check terms of the actual checkpoint before release.

**Mix check.** [Torcoli and colleagues, AES](https://aes.org/publications/elibrary-page/?id=20308) studied documentary practice and tested 22 normal-hearing listeners. They recommend at least 10 LU separation between commentary and music and 15 LU for commentary and ambience. Preferences varied. Try 15–18 LU below the voice for soft music and 18–22 for continuous ambience, measured over the same speech passage on separate stems. These are proposed starting points, not fader positions, upload targets or rules for momentary effects. Check the sum. Compare narration alone and the mix at matched speech level, on a phone, in mono and on headphones. If the words, names or breaths get harder to follow, lower or remove the competing sound.

**Order of work.** Verify every spoken line and speaker continuity, repair only bad takes, edit the phrasing, then mark actual times. Cut a rough picture, mark action frames, try the two comparisons, choose the smallest effective palette, and conform sound to the locked edit. Recheck chapter times after the export.
