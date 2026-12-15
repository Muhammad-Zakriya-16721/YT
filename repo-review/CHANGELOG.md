# CHANGELOG: features added on the review branch (2026-12-15)

Branch `review-video-repos-2026-12-15` only. Nothing was merged into main. Every feature is **off by default** where it is a taste or rights choice, so an old video renders as before.
No code was copied from any reviewed repo: the ideas are named below, the code is new. AGPL and non-commercial repos were used as ideas only.
Labels: **VERIFIED** = a test here proves it; **UNVERIFIED** = needs your Colab run or your ears.

Run all tests: `cd studio-app && python3 tests/run_all.py` (needs ffmpeg). Result here: **114 of 114 test files pass**.

## 1. Music bed with ducking (`studio/soundtrack.py`, Render > Soundtrack)
- **What:** music under the narration that dips while the narrator speaks and rises in the pauses; fade in and out; a limiter so nothing clips.
- **Music sources:** `generated` = a soft ambient bed the app synthesises itself in 4 moods (solemn, tense, wonder, warm), so no one else owns it and there is no Content ID risk; `file` = your own file, which **must** have a licence set (CC0, PD, CC-BY with a credit line, or OWN). An unknown licence is refused. A CC-BY credit goes into the description on the Package step.
- **Idea from:** mromidev/claude-animated-shorts and harry0703/MoneyPrinterTurbo (music + ducking), sarpstar/cinecode.
- **Tested:** `tests/test_soundtrack.py` (39 checks). Rendered video: music dips 6.2 dB under a test tone with ducking, -1.7 dB without (mutation check); voice level unchanged; peak under the limiter; a short music file loops to the full length; a missing file is a clear error. **VERIFIED** on test signals.
- **UNVERIFIED:** how much it dips under your real narration, and whether you like the generated moods. Listening samples: `pad_solemn/tense/wonder/warm.mp3` in the project files folder `video-repos/pad-samples/`.

## 2. Sound effects (same module)
- **What:** a soft whoosh when the picture changes to a new scene (not on the app's own re-crops), and a low hit when a text card appears. Both synthesised by the app. A minimum gap keeps them rare.
- **Idea from:** claude-animated-shorts (`sfx_gen`), stickman-video-director.
- **Tested:** event placement and a real render where the whoosh is heard at the cut and nowhere else. **VERIFIED**.
- **Decide:** whether sound effects suit a history channel at all (both are off by default).

## 3. Sound section on the Render page (`static/render_page.js`, `render_api.py`)
- **What:** music off / generated / my file, mood, music level, ducking on or off, and both sound effects, without opening the Inspector. **Listen to 20 s** mixes the start of your narration with the current music so you can judge the level by ear.
- **Tested:** `tests/test_render_sound.py` (15 checks): validation, a file cannot be switched on without its licence, locked during a render, and the preview really ducks the music (mutation-checked with ducking off). **VERIFIED** server side. The page itself was syntax-checked only, not clicked in a browser.

## 4. Two-pass loudness (`render.py`)
- **What:** the narration is measured first, then a single linear gain brings it to -14 LUFS, instead of one-pass dynamic loudnorm, which pumps speech and weakens ducking. Falls back to the old way on silence or a failed measurement.
- **Tested:** `tests/test_loudness.py`: a quiet speech-like signal lands at -14.9 LUFS (within 1 LU). **VERIFIED**.

## 5. Name bars / lower thirds (`studio/lowerthird.py`, Scenes > This beat > Name bar)
- **What:** a documentary-style bar at the lower left (big line: a name, place or date; small line under it) that slides in when the beat starts, holds about 4.5 s and fades out. It stays when you change the beat's picture. With several pictures on one beat it shows on the first only.
- **Idea from:** heygen-com/hyperframes and Remotion title templates (HTML/React); rebuilt with Pillow + ffmpeg so it needs no browser or paid licence.
- **Tested:** `tests/test_lowerthird.py` (absent before, slides in, present, gone after, in a real render) and `tests/test_namebar.py` (12 checks, mutation-checked). Also fixed an older bug: shots made by auto-split lost the claim tag (Legend/Disputed); they keep it now. **VERIFIED**.

## 6. AI B-roll with Wan2.1 1.3B (`studio/broll.py`, new media source "AI: made in the app")
- **What:** a short text-to-video clip from a beat's narration, saved like an uploaded clip. It is always marked AI realistic, so it carries the "AI-generated video" tag and the description's AI note.
- **Model:** `Wan-AI/Wan2.1-T2V-1.3B-Diffusers`, Apache-2.0, through Diffusers (the official Wan code needs flash-attention 2, which may not run on a T4). fp16 because a T4 has no bf16; black frames are caught and refused.
- **Idea from:** MoneyPrinterTurbo and OpenMontage (footage per beat).
- **Tested here:** with a fake model only (`tests/test_broll.py`). **UNVERIFIED on a GPU.**
- **Your Colab runs:** `colab/wan21_broll_test.ipynb` first (does the model run and give clean frames on a T4?), then `colab/broll_batch.ipynb` (clips for your own lines, using the app's code). Both write only to `My Drive/VoxCPM_Studio/repo_review_tests/`. Paste the `RESULTS` lines back to me.

## 7. End-to-end render test (`tests/test_render_everything.py`)
A 40 s 480p render with burned captions, generated music, both sound effects, a name bar, a text card and a split scene with a claim tag: right length, stereo 48 kHz audio, every element where it should be. **VERIFIED** on CPU here. Your Colab Render and Package steps are still **UNVERIFIED**.

## 8. Film look (Render page > Film look, or Inspector > Render > Picture)
- **What:** None / Soft / Film. Soft: a gentle dark edge and fine moving grain. Film: a stronger edge, more grain, a little more contrast, a little less colour. Drawn before the captions, so captions stay clean. Off by default.
- **Idea from:** the colour "grade" pass in OpenMontage-style pipelines (AGPL, idea only) and cinecode; plain ffmpeg filters.
- **Tested:** `tests/test_film_look.py`, real renders of a flat grey picture: None leaves it untouched; Soft darkens the corners by 17 of 128 levels with grain that survives the encoder; Film by 29 levels with more grain. The ffmpeg default vignette darkened corners by about 60 % in my measurement, so it was set much lighter. **VERIFIED** on test pictures; whether it suits your pictures is taste.

## 9. Scene change: cut or dip through black (Render page > Scene change, or Inspector > Render > Picture)
- **What:** Cut (as before) / Dip at each paragraph / Dip at each scene. The old shot fades to black over its last quarter-second and the new one fades in over its first, so the video length and the narration sync never move. The app's own re-crops of one picture stay cuts; a shot too short for the fade keeps a cut. Off (Cut) by default.
- **Idea from:** scene transitions in MoneyPrinterTurbo and claude-animated-shorts; done per shot with ffmpeg `fade`, so it also works with cached clips. Clips cached before this change keep their names (no re-render).
- **Tested:** `tests/test_transitions.py`: which shots dip in each mode, and real renders where the frames either side of a paragraph change go dark with a dip and stay bright with a cut, and the length stays 6.00 s. **VERIFIED**.

## Still waiting on you
1. Listen to the four moods and say if any fits, or if you want music at all.
2. Run the two Wan notebooks and send the `RESULTS` lines.
3. Run `colab/voxcpm_tone_prefix_test.ipynb` (set CFG and STEPS to yours first).
4. Decide on sound effects, on AI B-roll for a history channel (it must stay labelled), and on the film look and scene change style.
5. Try a real draft render on Colab with music on, and say if the ducking is too strong or too weak (Render > Soundtrack in the Inspector has the fine controls).

## Tone test run (Dec 15)
The VoxCPM tone test ran on a Colab T4: with the transcript the tone note is read aloud, so it is not added to the app. Numbers in [TONE_TEST_RESULTS.md](TONE_TEST_RESULTS.md).

## Pace and tone research (Dec 15)
- New `studio/pace.py` + `tests/test_pace.py`: slower/faster narration at the same pitch (ffmpeg rubberband, fallback atempo). Tested on CPU; not wired into the app until you pick generation-time or render-time.
- New `colab/voxcpm_tone_test2.py`: the next GPU round, with a same-voice score. Not run yet.
- Findings and options: [PACE_AND_TONE.md](PACE_AND_TONE.md).
