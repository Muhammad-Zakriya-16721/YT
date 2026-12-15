# Pace and tone without losing the voice (Dec 15)

## The problem, from the T4 test ([TONE_TEST_RESULTS.md](TONE_TEST_RESULTS.md))
- **With the transcript** (how Voice Studio clones): the voice matches, but a tone note like `(slow, solemn tone)` is read aloud.
- **Without the transcript**: the tone works, but the voice drifts. narrator_v2's saved profile (`voice.json`) has a median pitch of **112 Hz**. The transcript clip came out at **112.6 Hz**; the no-transcript clips came out at **71.8 Hz** (plain), 67.7 (solemn) and 95.8 (excited).
- **Why**: VoxCPM joins the transcript and the new line into one text (`voxcpm2.py`, `text = prompt_text + target_text`), so a note in the new line sits mid-sentence and gets spoken. Its own command line refuses `--control` together with `--prompt-text`. Its README shows tone control only with `reference_wav_path` alone and says controllable results "can vary between runs".

## How other repos handle it (read from their READMEs and code, Dec 15)
| Repo | Licence | How tone/pace is set | Keeps the voice? |
|---|---|---|---|
| VoxCPM2 (yours) | Apache-2.0 | `(note)` before the text, reference-only mode. "Context-aware": tone is also inferred from the text itself | Only reference mode takes notes; that mode drifted on narrator_v2 |
| CosyVoice3 `Fun-CosyVoice3-0.5B-2512` | Apache-2.0 (code and weights) | `inference_instruct2(tts_text, instruct_text, prompt_wav, speed=1.0)`: a spoken instruction plus a voice clip, and a separate `speed` | Instruct mode takes no transcript, so likeness needs testing |
| Chatterbox | MIT | `exaggeration` (0.5 default) and `cfg_weight` (0.5). README: higher exaggeration speeds up speech; ~0.3 cfg_weight gives slower, deliberate pacing | Designed for cloning; needs testing on narrator_v2 |
| IndexTTS2 | bilibili model licence (business use needs contact) | Separate voice clip and emotion clip, `emo_alpha` 0–1, emotion vector or emotion text | Yes by design, but the licence blocks a monetised channel without permission: ideas only |
| VideoLingo, pyvideotrans | — | Speed fixed **after** generation by time-stretching the audio | Yes: the model is not involved |

## Pace: built and tested on CPU (`studio/pace.py`, `tests/test_pace.py`)
Pace is the part that can be fixed without the model: stretch the finished speech with ffmpeg's `rubberband` filter (fallback `atempo`). Range 0.8–1.25; 1.0 leaves audio untouched.

Measured on a 9.8 s English speech clip (espeak-ng, used only as test material):

| Method | 0.85x pitch | 1.15x pitch | Notes |
|---|---|---|---|
| Original | 93.3 Hz | 93.3 Hz | |
| ffmpeg atempo | 93.3 | 93.3 | timbre within 2 % |
| ffmpeg rubberband | 93.3 | 93.3 | timbre within 3 % |
| librosa phase vocoder | 93.8 | 94.9 | noisier (spectral flatness doubled), brighter by 8 %: not used |
| Plain resample | 79.4 | 107.2 | pitch moves about 2.5 semitones: not used |

`tests/test_pace.py` (21 checks) passes with both engines: length follows the pace within 3 %, pitch stays within 3 Hz of 110 Hz.

**Not wired into the app yet**, because it is your call where it goes:
1. **At generation** (per paragraph or whole video): simplest. Changing the pace later means generating that audio again on the GPU.
2. **At render** (stretch the finished paragraph audio, subtitles scaled to match): changing the pace costs no GPU time, but it touches the subtitle timing code, so it is more work and more testing.

## Tone: what is still worth testing on the GPU (`colab/voxcpm_tone_test2.py`)
Each clip is scored for **same voice** with a speaker-recognition model (SpeechBrain ECAPA, Apache-2.0) against `ref.wav`, as well as pitch, pace and what Whisper hears:
- **A** transcript mode, plain (today's app): the baseline score.
- **B, C** the note placed at the very start of the transcript instead of the new line. Not documented by VoxCPM, so it may still be read aloud.
- **D** transcript mode with exclamation marks only (VoxCPM infers tone from the text).
- **E, F, G** reference-only mode with cfg 3.0 and 20 steps, to see if stronger settings pull the voice back toward 112 Hz.
- **A at 0.88x and 1.12x** through `studio/pace.py`, to hear the stretch on the real narrator.

Second round only if VoxCPM fails: CosyVoice3 instruct2 and Chatterbox on the same line and the same score.
