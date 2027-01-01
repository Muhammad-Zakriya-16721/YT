# The empty seat · Inana motion prototype

Four excerpts test one reversal in 65 seconds. The woman who was judged takes the judges’ role. The abrupt changes of place are excerpt boundaries. Keep the intervening story in the full film.

[Process log](log.md) · [Source frames](timeline.csv) · [Sound cues](sound.csv) · [Checks](review/check.json) · [Reference study](../v2-plan/comparisons.md)

## Private review order

1. Play 01-silent.mp4 once. Can you distinguish the departing rod from the departing garment? At 00:15 the throne clears. Who occupies it a second later?
2. Play Compare.mp4. Both pictures run against a single voice track. Watch the right panel at 00:16, 00:34 and 00:47. Does the repeated seat connect the two decisions without implying why Dumuzid was dressed that way?
3. Compare 02-voice.mp4 with Inana-65s.mp4 using the same playback level. Check the splash at 00:53.56 and the repeated look, anger and shout. Which words or actions become harder to follow? Keep the ending unscored until the test is decided.

The animation interprets the story. The matching chair, clothing, faces, architecture and sounds are invented staging. The repeating star is a visual cue. It does not identify a particular excavated object.

## Rebuild in a separate working copy

Keep the original private PNGs in art (gate, hall and tree), the approved mono PCM16 44100 Hz ../audio/03-review/Inana-dialogue-v1.wav, and ../film/{01-picture.mp4,Inana.en.srt,words.json}. Media stays local. Preserve the original plates for exact continuity. Regenerating images changes the composition. Tested locally with Python 3.12.3, NumPy 1.26.4, pycairo 1.25.1, OpenCV 4.6.0 and FFmpeg/ffprobe 6.1.1 with libx264, drawtext and Inter Medium. The commands replace outputs in the working copy.

```sh
set -e
mkdir -p shots review
python3 film.py render 0 278
python3 film.py render 278 754
python3 film.py render 754 1260
python3 film.py render 1260 1560
printf "file 'shots/%04d.mp4'\n" 0 278 754 1260 > cuts.txt
ffmpeg -v error -y -f concat -safe 0 -i cuts.txt -c copy -movflags +faststart 01-silent.mp4
python3 finish.py
python3 foley.py
python3 compare.py
python3 verify.py
sha256sum -c SHA256SUMS
```

Render ranges are half-open. Each render checks its frame count. If preparing comparison clips during picture rendering, use compare.py --prepare and later compare.py --reuse with the identical V1 source and spans. The clean and mixed WAVs share gain processing. The effects stem is before that processing. Use foley.py to remix. Sound table levels precede pan and reflections. Seeds are 820 for texture, 442 for illustration detail and 6813 for sound. Use the local SHA256SUMS for integrity checks before rebuilding.

## Limits

The illustrated figures shift between key poses. Crossings use sliding silhouettes and footfall cues. Check perceived weight in the throne exchange before extending this treatment to longer walks. The three generated background plates are enlarged. The motion layers render at output size. Full-speed human review, phone playback and an unaided viewer retelling are pending.
