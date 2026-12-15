# VoxCPM2 tone prefix on narrator_v2: results (run 2026-12-15 on a Colab T4)

Settings as Voice Studio uses them: cfg 2.0, 10 steps, seed 0, `normalize=False`, text passed through `textprep` (1453 read as words), confirmed transcript of the clip used as `prompt_text` in the "transcript" rows.
Clips and `results.json` are in `My Drive/VoxCPM_Studio/repo_review_tests/voxcpm_tone/`. Read aloud = Whisper small.en heard "solemn", "excited" or "tone" in the clip.

| Clip | Length s | Pitch median Hz | Pitch spread Hz | Level dBFS | Tone note read aloud |
|---|---|---|---|---|---|
| plain, transcript | 10.4 | 112.6 | 85.3 | -22.2 | no |
| solemn, transcript | 12.8 | 106.0 | 80.7 | -22.2 | **yes** ("A slow, solemn tone.") |
| excited, transcript | 13.6 | 96.4 | 72.4 | -21.5 | **yes** ("Fastic, excited tone.") |
| plain, no transcript | 10.08 | 71.8 | 39.9 | -20.2 | no |
| solemn, no transcript | 10.56 | 67.7 | 28.5 | -18.0 | no |
| excited, no transcript | 7.2 | 95.8 | 70.9 | -14.9 | no |

Words per second of speech (line only, no transcript rows): plain 2.50, solemn 2.39, excited 3.11.

What this shows (measured, not listened to):
- With the transcript, which Voice Studio requires for a stable voice, the model **speaks the tone note as words**. So the prefix can't be used as-is in the app.
- Without the transcript the prefix works as described: excited is about 24% faster, higher and louder; solemn is a little slower, lower and flatter.
- Without the transcript the pitch median drops from about 113 Hz to about 72 Hz, so the voice itself likely sounds different from narrator_v2 (not checked by ear).
