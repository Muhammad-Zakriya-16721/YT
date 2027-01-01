# Inana V2.3 · audio audition

**V2.3 is the current review cut.** The private master is Inana-v2.3.mp4. [Selections and rebuild](selection.md) · [Batch audit](audit.csv) · [Verification](check.json) · [Checksums](SHA256SUMS). No further generation needed. Only Videos/Series 01/Ep 01 - Inana/Inana-v2.3.mp4 remains locally. See the [consolidated build](../build/README.md). Older instructions below are historical. No publication authorized.

## Completed creator run · reference only

Use [colab.py](colab.py) as one cell on a dedicated L4 High RAM or T4. First accept the terms for [Small-Music](https://huggingface.co/stabilityai/stable-audio-3-small-music) and [Small-SFX](https://huggingface.co/stabilityai/stable-audio-3-small-sfx) using the account that issued your read token. Paste it into the masked input prompt and press Enter. No Colab Secrets setup is needed. Blank input cancels. Access denial allows up to three attempts. Never paste tokens in chat. No media upload or Drive access. Review licensing before publishing.

The runner checks access, installs a frozen upstream environment, uses two sequential model loads, one WAV per call, 8 steps, CFG 1, float32, model-native rate and PCM24 output. The code contains the full prompts and seeds. Watch elapsed time, GPU load, disk and notebook usage. Rerun on the same runtime to reuse hash-checked files. Download /content/inana-v23/Inana-v2.3-audio.zip via the Files pane if needed. Verify the printed byte count and SHA-256 against the downloaded copy before ending the assigned session. Expect 21 WAVs plus 21 JSON records. Keep private. No automatic shutdown.

## Original proposal · superseded by selection.md

| Time | Purpose | Direction |
|---|---|---|
| 00:28–00:49 | Clay | Brief lift into title, ease back immediately under Philadelphia. |
| 01:37–02:06 | Promise | Quiet warmth when Ninshubur is introduced as minister. Keep only if it supports the trust between them. |
| 03:37–04:49 | Gates | Low sustained tension. Gradually thin out. Let the seventh gate, judgment and death play dry. |
| 08:12–08:29 | Return | Modest warmth as she stands. Let it die before “Stop here.” |
| 08:40–09:08 | Price | A darker answer after seizure, fading before the children line. |
| 11:39–12:12 | Lament | Quietest cue. Fade before the exchange. Leave the final question, bolt and tribute exposed. |

Start music 18–22 LU below the voice over matched dialogue windows. Ride by ear. Allow brief 2–3 dB lifts in gaps. No constant pumping or abrupt tails. Reject distracting cues, vocals or recognizable tunes. Keep silence where more effective.

Replace original events using [V2 sound log](../v2/sound.csv), retaining unaffected ambience and prototype timing. Compare two drum options at 332.84 s, two bolt options at 217.80, 229.91 and 764.25 s, and two orchard beds over 622–641 s. Remove five apple-leaf events from the prototype source before remixing. Audition stylus, fracture, turban, beads, ring, cord, linen, water and milk against the original individually. Use the selected waveform contacts, not the start of the raw asset. Consider a tiny bolt recoil at both appearances and stagger the three droplet splashes only after choosing audio. Preserve all other animation unless a specific defect emerges.

Keep dry, effects-only, music and full versions independently comparable. Check loudness, true peak, phone intelligibility, optional captions, exact frame clock and decode. Log accepted and rejected takes and hashes. Never commit private media.
