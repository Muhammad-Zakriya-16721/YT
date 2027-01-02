# Channel build

Shared tools, channel notes and workflow stay under Build. Match each episode folder under Videos with its inputs under Build. Keep the private media local. Start a new build directory when production begins. Reuse code and narrator settings without copying old timings, prompts or private media into the new release.

## Series 01 · Episode 01

The release, research and handoff live in Videos/Series 01/Ep 01 - Inana. The following input paths are relative to Build/Series 01/Ep 01 - Inana.

- Start with Videos/Series 01/Ep 01 - Inana/Records/HANDOFF.md. Records contains decisions, checks and source notes. Historical paths in the journal refer to the GitHub episode tree. Research contains the motion study notes.
- Voice/dialogue.wav is the final clean narration. Retain the private archive containing narrator_v2. Use Ming Tiny 7.9B, 06 Story, seed 1234. The archived full voice job uses Voice/voice_run/cell.py with Inana-input.zip. Pickups use Voice/cell.py with Inana-v2.2-input.zip. Both are episode-specific. Avoid rerunning them for routine builds.
- Sound holds the cue code and private original batch. Animation holds the editable scenes, boards, shot ranges and full-size thumbnail source. The opening carries the historical disclaimer. Keep it in future mythology episodes. Adapt scene times and text for each new story.
- Shared studio tools, channel notes and the project workflow live under Build. Follow the current handoff over historical instructions.

## Local checks and rebuild

Use Python 3.12, NumPy, OpenCV, Pycairo, FFmpeg and ffprobe with P052 and Inter installed. From the workspace root run the following checks.

```sh
(cd "Videos/Series 01/Ep 01 - Inana" && sha256sum -c SHA256SUMS)
(cd Build && sha256sum -c inputs.sha256)
python3 -B "Build/Series 01/Ep 01 - Inana/Animation/render.py" | diff "Videos/Series 01/Ep 01 - Inana/Records/frame-hashes.txt" -
```

To regenerate the mix and full-screen opening using the released picture tail and SRT, run `bash "Build/Series 01/Ep 01 - Inana/Sound/rebuild.sh"`. The result stays under Sound. It never overwrites the release. The four stem checksums describe the original settings. Container hashes can differ after remuxing. Compare packet hashes using FFmpeg streamhash and verify timing. The original release MP4 remains authoritative.

For a new picture render use a fresh working copy. Run `python3 -B "Build/Series 01/Ep 01 - Inana/Animation/render.py" --render` and, after generating the mix, run `bash "Build/Series 01/Ep 01 - Inana/Sound/export.sh" ../Animation/picture.mp4` with the previous test export moved aside. The optional input path is relative to Sound. This uses the shifted release SRT. For changed dialogue, update and remux captions before release. Never publish automatically.

## Opening and recovery

The raw animation renderer retains the 18,581-frame story clock. Animation/release_intro.sh replaces its first 242 frames with the clean scene, adds 240 prologue frames, then copies the rest. Sound/rebuild.sh runs this export automatically after rebuilding the stems. Use the release SRT as-is. The first cue is at 10.200 seconds. The default rebuild uses the published-length local file as its picture source. The optional fresh animation input must have the original story clock.

For recovery only, run the following from the workspace root. Keep the original V2.4 master unchanged. The private delta requires this exact file and is not an independent backup.

```sh
python3 -B "Build/Series 01/Ep 01 - Inana/Opening/recover.py" /tmp/Inana-v2.3.mp4
```

The original upload sheet and captions are in Opening. Recovery was checked against the original SHA-256 and byte comparison before removing the older standalone video.
