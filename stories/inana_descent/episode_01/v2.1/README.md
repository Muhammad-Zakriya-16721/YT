# Inana V2.1 · picture and dialogue review

Private playback file **Inana-v2.1-review.mp4**. The sound bed is still V2. No score, new effects or release approval. For comparison play 02-dialogue.mp4, or 01-silent.mp4 for picture only. The two audio passes have different levels. Match speech before comparing. [Production record](../production.md) · [Handoff](../HANDOFF.md) · [Technical checks](check.json) · [Digests](SHA256SUMS)

## Editorial decisions · 2027-01-01

The V2 review covered consecutive mono audio excerpts through the end, sampled images from all 154 shots, closer samples and automated motion checks. Continuous full-speed viewing, stereo listening and phone review remain open. The creator approved a short polishing pass and will generate candidate sounds. Preserve V1, prototype, V2 and the approved narrator.

| Time | V2 observation | V2.1 action or remaining test |
|---|---|---|
| 00:19–00:22 | Reaching hands far apart | Ease toward near contact. Extend both wrists through frame edges. Preserve the pause. |
| 00:32–01:01 | Long tablet and stylus holds | Time Philadelphia, Nippur and line highlights to narration. Two schematic guides and moving stylus illustrate variation. No purported transcription or new source claim. |
| 02:30 / 06:08 | Ur differed | Reuse second reading at first mention. |
| 03:30 / 04:37 | Ring floated beside skirt | Correct standing offset, follow hand breathing and move down off finger. Check fifth-gate close-up. |
| 05:05–05:42 | Strong throne and hook, synthetic drum | Keep cut. Audition real-sounding skin strike at 332.84 s later. Keep silence on death. |
| 06:41–08:15 | Visitors overly bright and synchronized | Darker faces, finer eyes, reduced bob and staggered responses. Retain stylized figures. |
| 07:39 | Louder phrase after palace | Smooth the entry of “two strangers” by up to 1.7 dB. |
| 08:36–08:40 | Label spoiled the reversal | Hold line number until the sentence at 519.54 s. |
| 09:20–10:17 | Three near-identical refusals | Keep first wide, follow Shara down in close-up, start Lulal on his knees. Retain recap. Match second Shara from first. |
| 10:24–10:40 | Repetitive gusts | Pending orchard stem. Preserve throne and judgment callbacks. |
| 11:10 / 12:12 | Compressed Dumuzid | Borrow opening syllables from 10:31, blend at the sibilant, keep following words. Label Utu as the person being called. |
| 12:09–12:20 | Snake suggested the wrong participant | Introduce the second place in the diagram before naming his sister. |
| 12:35–end | Short question and strong ending | Hold caption until 12:36.600. No outro sting. |

## Rebuild from private workspace

Use a fresh sibling of v2 with the [V2 inputs](../v2/README.md), original v2/shots, v2/Inana.en.srt and v2/effects.wav. Restore missing V2 shots from V2 source first. Use the same Python, fonts, NumPy, Cairo and FFmpeg. Run from the revision directory.

```sh
set -e
nice -n 12 python3 rebuild.py > rebuild.log 2>&1
nice -n 12 bash finish.sh > finish.log 2>&1
```

The queue copies unchanged chunks and renders affected ranges on two low-priority CPU workers. Never hard-link writable outputs to V2. The .ok keys cover renderer and frame interval only. If the prototype, inputs or environment change, start a fresh folder. If expanding edits update the range list in rebuild.py. A rerun can conservatively repeat pickups from earlier code versions. finish.sh builds captions and a lossless dialogue copy, assembles and mixes, then checks both revisions. The mix reads the saved quantized V2 effects, so expect rounding differences from the old floating-point pipeline. [Exact sample edits](dialogue.py) · [Caption policy](captions.py).

## Sound audition still pending

[Single-cell source](colab_audio.py) contains every prompt, time, duration, seed, model and export setting. Use a fresh T4 or CPU Colab. Stable Audio 3 Medium's documented Flash Attention 2 requirement conflicts with standard T4 support. Use Small-Music and Small-SFX for this trial. No other accelerator authorized. MOSS remains an alternative if isolated effects disappoint. Check model access and terms before publication. Keep any token in Colab Secrets only. [Upstream](https://github.com/Stability-AI/stable-audio-3/tree/4007b6f2987bcb760626c2b4ae3e3541753984e9).

Paste this single cell. Verified source hash only. Model inference and the download are unverified until the creator returns the ZIP.

```python
import hashlib, urllib.request
url = "https://raw.githubusercontent.com/Muhammad-Zakriya-16721/YT/1902abe7aedaaa9f3a97c3e1c3cb8fcb7c37bdbf/stories/inana_descent/episode_01/v2.1/colab_audio.py"
src = urllib.request.urlopen(url, timeout=45).read()
assert hashlib.sha256(src).hexdigest() == "5888ff902d441f9fc6e99d491bf78d207916654b6cad9b569bdb1c06d1af9359"
exec(compile(src, "colab_audio.py", "exec"))
```

Compare the printed size and SHA-256 with the private download Inana-v2.1-audio.zip before releasing the assigned runtime. Expect 14 PCM24 WAVs and 14 JSON sidecars. Check hashes, durations and audition each. Reject extra voices, pulse or busy textures. Replace existing events from [V2](../v2/sound.csv) rather than layering duplicates. Orchard sounds may be baked into the prototype stem. Rebuild the affected stem from source when needed. Start with music 15–18 LU below matched speech passages. Try 00:28–00:49, 03:37–04:49 and 11:45–12:03 individually. Protect dialogue and silence. Keep a separate mix, compare at equal speech level, rerun full checks and record selections before any release.

### Export recovery

FFmpeg on this machine set the MP4 subtitle default to 1 even with explicit disposition 0. After muxing, optional.py checks for the expected three tracks and timed-text handler before clearing the enabled bit on the subtitle track in the new files only. The verifier requires both files to report English, default 0, and checks extracted SRT tokens including timecodes. Player preferences can still enable captions. The original V2 has its original track flags. If this check fails on a different container layout, inspect it before editing. Never patch a delivered master in place.
