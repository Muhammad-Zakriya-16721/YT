# Inana V2.2 · source attribution and voice pickups

**Awaiting the creator’s private Inana-v2.2-takes.zip.** The silent picture, recording text and provisional captions are ready. No new recording has been heard or fitted. Keep V2.1 and earlier versions intact. The previous review master still has the earlier wording.

## What changed

- [Recording text](narration.txt) has 2,009 words. [Preview captions](Inana.preview.en.srt) retain all 267 V2.1 cue IDs. [Pickup manifest](pickups.json) contains 18 passages across 37 cues with V2.1 timing windows in milliseconds. Do not upload this draft SRT before listening and retiming.
- The opening note identifies Sumerian mythology and says “We recount ancient beliefs for historical study without endorsing them.” It fades in over the first shot and out by 8.15 s. The first draft covered faces. Reframed the first shot, checked wide and close views and inspected the encoded opening. The rest of the episode keeps V2.1's frame clock.
- P001 and P006 preserve the opening and describe the plea. P026, P034, P043, P052 and P057 identify temples and attribute the seven powers and remedy to the poem. P122 reports the plea indirectly. P128, P141 and P145 describe Nanna and the two visitors. P161 reports a promise without reciting an oath. P178 and P182 keep the apparent ending and reversal within the poem. P201 uses temple language. P235 and P238 describe the appeal to Utu in narrative context. P265 reports whom the poem honors. A complete hymn is not established by the closing lines.
- The creator wants explicit historical framing across future episodes. See [channel rules](../../../../skills/history-storytelling/SKILL.md). Music remains a separate decision. Keep Ming for consistency. No Drama 3 test or switch.

## Private Colab run

Use [cell.py](cell.py) in one cell on the creator's already-running A100 when available for this task. No runtime allocation, shutdown, kernel restart, unloading or account change. Do not use other runtimes. Monitor Colab's resource panel for billed units. The script prints device use, elapsed time, setup and generation progress. It does not query billing. Requires 21,300 MiB free VRAM and 40 GiB free disk for initial setup. Use the existing private input, not the sound ZIP.

Local path under the private episode folder is v2.2/Inana-v2.2-input.zip. SHA-256 bc9d083e2093a45802e62215152bbe894494097243e750cf23b501b3d1a9f0b9. Never publish this ZIP, the original input, weights or recordings. Only ref.wav from the verified episode input is reused. The cell verifies the whole ZIP before loading its scripts. Source, checkpoint and Python versions are pinned in setup.sh. Ming 3.0 TTS Tiny 7.9B, narrator_v2, 06 Story, basic, seed 1234, medium speed, pitch and volume, normalization off. One load, separate calls. No claim that fixed controls guarantee matching phrasing.

Rerun the same cell on the same VM to resume. Private directory /content/inana-v22-bc9d083e holds progress.log, partial.zip while rendering and individual take files. Save partial results if the runtime cannot be retained. The complete ZIP contains 18 mono 44.1 kHz PCM16 WAVs, 18 reports, installed.txt and pickups.json. Compare printed SHA-256 with the local download before disconnecting the assigned runtime. Use the Colab file browser if automatic download is blocked.

## Next operator

1. From Inana/v2.2 run `python3 validate.py` with the returned archive. Compare the displayed digest with the creator's result. Run `python3 audition.py` for old then level-matched candidate pairs. These are private rough comparisons. The measured quiet boundaries have been checked in V2.1. Listen to every word, name, emotional transition and adjacent line. Check especially Ur, Utu, Dumuzid and Ereshkigala.
2. Edit a new copy of v2.1/dialogue.wav. Match the adjacent room tone, pauses, tempo and gain by ear. Check P182's tight window. Do not clip speech to fit. Recut or shorten a pickup when needed. Check the ending against the last bolt. Preserve the existing effects separately.
3. Align the accepted speech, update the preview SRT to Inana.en.srt, then render new dialogue and review MP4s from 01-silent.mp4. Adapt V2.1 verification to the revised transcript and filenames. Compare actual embedded subtitles, defaults, frame times, full decode, peaks and audio continuity. Do not reuse the original film word timings as proof. Document results and update HANDOFF.md before handoff. The audio generation batch for music and effects remains separate.
4. To recreate inputs from unchanged private originals run python3 script.py, python3 pack.py and compare ZIP hashes before using the cell. A different ZIP requires its own verified digest and fresh job directory. python3 test_local.py uses a fake model in a temporary folder. For picture use python3 picture.py from this folder with the V2.1 renderer and shots present. It renders only frames [0,760) and references 44 existing chunks. No media in GitHub.
