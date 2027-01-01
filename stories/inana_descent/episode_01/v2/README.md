# Inana’s Descent · animated episode cut

The creator preferred the illustrated motion study. This full-length cut follows the same clock as the accepted 06 Story narration. The four excerpt fades have been removed. The original film and motion test remain independently playable.

[Production notes](log.md) · [Source boundaries](../film/edit.csv) · [Text and evidence](../episode.md) · [Prototype](../prototype/README.md) · [Render ranges](ranges.txt) · [Effects](sound.csv) · [Technical report](check.json)

## Review

Watch Inana-v2.mp4 with optional English captions. To isolate movement, use 01-silent.mp4. To compare the narration without sound design, use 02-dialogue.mp4. Those two playback files have different audio levels. Compare after adjusting volume. The spoken track is unchanged in duration. No music was added. V1 chapter positions remain usable.

| Time | Review question |
|---|---|
| 00:22 | Which woman is being reached for? |
| 03:50–04:55 | Are the two readings distinct and do the individual losses make sense? |
| 05:07–05:18 | Who got up and who sat down? |
| 05:32 | Does the contact precede the spoken description naturally? |
| 07:19–07:30 | Do the visitors respond to the same pain? |
| 08:19–08:48 | Does the shift from revival to captivity read clearly? |
| 09:25–10:15 | Can the viewer recognize who is protected each time? |
| 10:42–10:59 | Do the chair and gaze recall the earlier judgment? |
| 12:12–12:54 | Is it clear which part of the exchange is missing and which sister is praised? |

## Rebuild privately

Use a new working directory alongside the unchanged film, audio and prototype folders. The repository intentionally excludes media. Restore film/art/0.png through 10.png, film/edit.csv, film/Inana.en.srt, film/words.json, film/chapters.txt, audio/03-review/Inana-dialogue-v1.wav, prototype/film.py, prototype/art/{gate,hall,tree}.png, prototype/effects.wav, prototype/timeline.csv and prototype/sound.csv. Reuse the prototype version at c4ecfed. The renderer shares its drawing functions and coordinate space. Requires the prototype Python and FFmpeg setup plus Inter and P052 fonts.

```sh
set -e
mkdir -p shots review
nice -n 14 python3 resume.py
python3 review.py
python3 assemble.py
python3 sound.py
python3 verify.py
sha256sum -c SHA256SUMS
```

The two-worker queue resumes completed ranges from completed.log. Each row in ranges.txt includes its first frame and excludes the last. Checkpointed files are tied to this edit and source version. After an edit re-render each affected range with python3 run.py START END. Re-run assembly and downstream checks. If a completed file is missing or fails to probe, explicitly rebuild it before assembly. The optional samples.py takes shot numbers from the original 154-row timing table. The original plate and treatment columns describe V1 only. V2 dispatch is in render.py. Dialogue, effects and mix are kept separately. Effects levels in the CSV precede pan and the final mix.

## Scope

The city backgrounds, script-like line guides, colors, tools and faces are artistic staging. Source panels are schematic, with modern English summaries. The illustration uses animated poses, close-ups and selective woodcut inserts. Walking remains stylized. Some figures share the same underlying drawing. No claim of full character animation, an archaeological reconstruction or audience testing. Review at normal speed on a phone and headphones before any release.
