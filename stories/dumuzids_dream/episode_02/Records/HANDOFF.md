# Series 01 · Episode 02 · Dumuzid’s Dream

On 2027-01-02 the creator authorized full production, superseding the earlier draft hold. Work in Videos/Series 01/Ep 02 with private assets in Build/Series 01/Ep 02. GitHub history-channel, stories/dumuzids_dream/episode_02. Read Research/sources.md and story-plan.md first. Early research checkpoints 3047e7a and 8c029f5.

Production in progress. The 2,297-word narration.txt supersedes story-draft.txt. Kept the two confidants, withheld the answer, explained the cuffs and gazelle, distinguished the marriage in the other poem, and framed the ending as one version. No invented inscription or named friend. Keep the historical disclaimer, opening silence and a role card before speech. Preserve the Episode 01 master.

Private voice preparation uses the existing narrator_v2, Ming Tiny 06 Story seed 1234. The first L4 setup passed the pinned model preflight. Rendering DR01–31 from the segment manifest. Check the take logs, align and review before assembly. A first original instrumental cue was generated for the opening, pursuit and lament. No final film or upload yet. Never put reference recordings, remote session details, private media or keys here.

## Production checkpoint

229 word-anchored shots, eight painted locations. The full storyboard contact sheets caught duplicate arm layers and lookalike women. Replaced the base arms during gestures, differentiated Belili and the mother, added a swaddled infant and connected the reaching hand. The local render test passed 1,008 frames at 1080p24. DR01 and DR02 heard through, DR01 rechecked after tempo and gap edits. First four takes passed checksum and alignment checks. A kernel connection failed twice. The original remote worker continued and a second control kernel on the same assignment started the CPU aligner. No repeat synthesis needed.

Private build order from Build/Series 01/Ep 02 is Voice/prepare.py, pinned setup from the Episode 01 voice build, remote render.py with align.py in parallel, then Voice/collect.py with the approved exact runtime helper. From Voice run edit.py. In Animation run dream.py review and render.py 0 0 ../Work/picture.mp4 after all clips are present. The local scene.py dependency is the preserved Episode 01 animation module. Do not regenerate recordings on a resume. Check existing progress and numbered WAV/JSON pairs first. See Records/verification.md when present for actual coverage.

## Render and recovery

The 42-second pilot rendered successfully in 59 seconds. Animation/batch.py now renders eight sections as the narrator finishes, withholding the final paragraph in unfinished batches to ensure the following shot time is known. Check Work/collect.log, Work/batch.log and the running processes before resuming. If disconnected while voice is in progress, inspect the existing project assignment. Do not claim a new one. Completed takes, checksums and alignments are fetched incrementally. Download installed.txt, voice.log and align.log from the job directory at the end and run Voice/verify.py after all 31 transfers. Check the first and last lines of the logs and listen for suspect words before releasing only the matching assignment.

After the Ready line run python3 release.py from the Episode 02 build folder. This mixes Sound/mix.py and Sound/master.sh against the final word times, joins the pictures without another video encode, adds optional English subtitles and validates a candidate before copying to Videos. An early 157-second mix check found a distracting sweep over the paired reeds. Reduced the synthetic rustle by 5 dB and cloth by 3 dB. Marsh, boat, flock and ember field effects are generated, as are three original instrumental cues. The thumbnail uses our first episode’s graphic style and the new cast. Checked at 240 px. Do not publish automatically.

## Pronunciation and audio QC

Comparing isolated names exposed two compressed readings of Dumuzid in DR13 even though the aligner reported no problem. The same voice provides two replacements from paragraphs 7 and 29. Voice/pickups.py applies only to the edited stem and retains its exact sample count. Listened back to both sentences successfully. Run it after edit.py, before Sound/master.sh, as included by release.py. The remaining vowels vary slightly across takes. DR20 word “go” was flagged at 0.25 confidence and is audible in the complete take. Do not replace it based on confidence alone.
