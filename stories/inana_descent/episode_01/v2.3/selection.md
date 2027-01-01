# V2.3 listening and edit decisions · 2027-01-01

The creator supplied Inana-v2.3-audio.zip. Saved a private byte-identical copy beside this guide. The archive is 95,273,672 bytes with SHA-256 051fc66bce96ecc8da6637d9cb2cc1a8b73fc4d63f5ce9b55319f850dace86ed. The original Colab console digest was not supplied. Verified ZIP CRC, exact inventory, all embedded digests, prompt strings, seed, placement labels, model family, source, sampler settings, PCM frames and durations. [Per-file audit](audit.csv). All 21 recordings are distinct 24-bit stereo 44.1 kHz files. Several effects are effectively mono. All were heard through 16 kHz mono previews, with longer pieces split into consecutive excerpts. Quiet previews were gain boosted. No more generation recommended.

## Score

| Take | Decision |
|---|---|
| A_clay | Use only the first 10.4 seconds at 00:28.15. The repeated plucked phrase works for the title but would wear thin under the whole tablet section. |
| B_gates | Use 73 seconds from 03:36.95. Bowed tones swell between the instructions and grow steadier as each object is removed. Fade before the final gate. |
| C_lament | Enter at 11:41.75 using source seconds 8–40. Skip the exposed opening lead. Let the strings support the grief and disappear by 12:13.75. |
| D_promise | Omit. Prominent high lead competes with the introduction of the minister. |
| E_return | Omit. Strong melodic rise and bright accents give away a resolution too early. Negative channel correlation also merits caution on mono playback. |
| F_price | Omit. Regular low impacts and pulse fight the spoken reversal. |

The music occupies three windows totaling 115.4 s. Before the existing mix curve, integrated loudness targets are 18, 19 and 20 LU below the same dual-mono speech windows. Leave the death, revival, judgment, final question and tribute without added music.

## Effects

| Takes | Decision |
|---|---|
| drum / drum_b | First is mostly a bass boom. Isolate the first of three more tactile knocks in B at 05:32.84. |
| bolt / bolt_b | Match the first contact to both visible bolt closures. Use a second sliding segment and vary the intermediate gate movements with B. Avoid B’s full-scale sample at 4.671 s by using only material before 3.11 s. |
| orchard / orchard_b | Reject the rhythmic hiss of the first. Use B from 2.6 to 21.8 s with filtering and fades. Remove five original leaf bursts at source. Reduce the new bed about 6.5 dB after auditioning the first mix. |
| stylus / stone | Cut three brief writing sounds away from the whirring onset. Use the central stone snap, leaving out the repeated clicks. |
| turban / beads / linen | Use gentle cloth friction, two short clusters of bead clicks and the second cloth landing. |
| water | Isolate three separate contacts and match them to the visible drops. |
| ring / cord / milk | Retain earlier sounds. Ring has an electrical buzz, cord crackles, and the milk take sounds like individual glugs rather than liquid hitting soil. |

## Rebuild

Private inputs are the returned ZIP, V2.2 silent and dialogue exports, dialogue.wav, effects.wav, captions and narration, plus the original V2 and prototype scripts, timeline and sound logs. Preserve sibling paths. In a fresh v2.3 working copy, run `nice -n 12 bash build.sh`. Requires the pinned colab.py source for the manifest only, Python, NumPy and FFmpeg. No network, GPU or model needed. Existing generated outputs in that directory will be replaced. Keep the approved versions separately.

[base.py](base.py) replays the original deterministic sound generators locally, muting selected entries while consuming the same random draws. It checks unaffected whole seconds against V2.2. [mix.py](mix.py) contains exact trims, contacts, gains and fades. It writes private music.wav, effects.wav, unscored.wav and mix.wav. [export.sh](export.sh) copies V2.2 picture and subtitles, encodes the new stereo mix and checks [the result](check.json). No picture revision was needed. Use [SHA256SUMS](SHA256SUMS) to verify local media. Final phone playback and model terms review remain open before publishing.
