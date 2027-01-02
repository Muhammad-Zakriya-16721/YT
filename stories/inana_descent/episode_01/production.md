# Inana · episode 01 production record

**Current checkpoint** — Videos/Series 01/Ep 01 - Inana/Inana-v2.4.mp4 is the only local cut. Follow Build/README.md and the latest handoff. Earlier journal paths refer to historical GitHub records. No publication authorized.

## 2026-12-31 · initial record

- VERIFIED · Creator chose Inana first, mixed historical and mythic visuals, initial 12–14 minute releases and later approximately 20 minutes. Scott-Elliot deferred until existing research is exhausted. Creator approved A and specified Ming-3.0-tts-tiny, 7.9B. REPORTED · Drama 3 is doing separate voice work. Leave all unrelated workloads alone.
- VERIFIED · Editorial preparation. Read Gilgamesh first and all twelve supplied transcripts. [Inventory](../../../skills/history-storytelling/references/corpus.md) and [analysis](../../../skills/history-storytelling/references/readings.md). Checked the Oxford text and two Nippur witnesses. Sources and adaptation decisions are in [episode.md](episode.md). Keep all seven questions. Protect the uncertain ending.
- PROPOSED · Codex condensed the existing three chapters into one film. Narrator speaks for one listener. Estimated 13:08 at 130 words per elapsed minute. Title, remaining script and visuals await review.
- VERIFIED · Extracted opening-a.txt and return.txt directly from narration.txt. Used whitespace counts and SHA-256 on UTF-8 files. Kept opening-b.txt for history. [Audition plan](audition.md) and [production workflow](../../../skills/history-storytelling/references/production.md) specify the next checks.
- VERIFIED · Repo base c2d1f632328673ef4a7f4ed2e2a53e542beb34e8. Earlier CPU-only subset tests concerned the old Voice Studio workflow. They do not validate Ming. Reviewed [upstream Tiny instructions](https://github.com/inclusionAI/Ming-3.0-tts#quick-start). Local skill passed quick_validate.py. No application change, install, runtime start or paid generation for this checkpoint.
- UNVERIFIED · Ming adapter and L4 fit, actual pronunciation, voice continuity, runtime and cost, end-to-end aligner, footage rights, final render and package.

| Input | Words | SHA-256 |
|---|---:|---|
| narration.txt | 1707 | 09836e867af963db6160e8f3d18b9b00460e86ed21e5fdf937c648fab7bdff6a |
| opening-a.txt | 68 | 385f7b62c643364978b99419c40ea609f71f9d17a4c2aa93fc083fc8c33640e1 |
| return.txt | 87 | 512d209736d1806e247fd5cd3b9a6e3d63aabb012165f58a9e6111e73221f909 |

Append dated entries for each operation, decision, failure, correction and verification. Update the top checkpoint after each milestone.

## 2026-12-31 · mixed audition preparation

- VERIFIED · Creator selected E with A as lead and authorized one separate L4 for four opening auditions only. Codex selected two male and two female designs. See [casting notes](audition.md). No extra takes or follow-up GPU authorized.
- VERIFIED · Colab CLI 0.8.1. Read-only session and usage checks showed no assignments before the request. The separate production was left untouched. Studio adapters.py uses VoxCPM. Stage Ming independently.
- VERIFIED · Inspected [upstream Tiny](https://github.com/inclusionAI/Ming-3.0-tts/tree/c88c023ea6ccc08fd1e7a1d289cb6246c21deff1/ming_tiny) and [model card](https://huggingface.co/inclusionAI/Ming-3.0-tts-tiny/tree/4eda056fd56d6e368514b6f0aac6271f6e486f6c). Code license and model metadata indicate MIT. Local uv pip compile --python 3.10.15 --index-strategy unsafe-best-match requirements-tiny.txt resolved 58 packages. Four requests validated with upstream task_protocol and prompt_contract on 3.10.15. Substitution of opening B failed the approved hash check as intended. No new packages added to Voice Studio.
- VERIFIED · bash -n run_l4.sh passed. The three-file upload archive passed zipfile testing. SHA-256 675356ebf2946e9f36d5a66b6666e090814f1798f9b01bd2f8de816d32da85db. Audio verification rehearsal used four local test tones, matched to −18.05 LUFS each. Mutating a WAV triggered a checksum error. These were synthetic fixtures, not narrator takes.
- VERIFIED · Requested colab new -s history-inana-ming-01 --gpu L4. No second allocation request submitted while the CLI negotiates this one.

## 2026-12-31 · allocation blocked

- VERIFIED · All three sequential CLI invocations ended with HTTP 503 before allocation. The first used standard retry behavior. After confirming no assignment, the next two used COLAB_CLI_REQUEST_TIMEOUT=180 COLAB_CLI_ASSIGN_RETRIES=0 with the same session name and L4. No alternate GPU or model was used. No upload, weight download, GPU execution or speech output occurred.
- VERIFIED · Final colab sessions and colab usage returned zero active assignments, 0.00 units/hour, no balance change. No runtime to stop. Local and remote preparation files matched at a56b55b4a67cdfbfde44023e81b24de4109786a2.
- UNVERIFIED · Cause of HTTP 503. Retry after availability changes. Do not infer a model or VRAM failure. Approval was specific to a single L4 for the four samples. Any hardware change requires the creator's decision.

## 2026-12-31 · allocation diagnosis

- VERIFIED · The creator's terminal screenshot shows the same L4 allocation 503 as our three earlier invocations. A fresh read-only check of colab version, colab sessions and colab usage succeeded with CLI 0.8.1, zero assignments and 0.00 units/hour. No reconnect, account change or runtime launch was attempted during diagnosis.
- VERIFIED · Checked installed colab_cli/client.py, commands/session.py and commands/run.py. The error message is generic. See [recovery steps](../../../skills/history-storytelling/references/production.md#distinguish-login-from-allocation--verified-on-google-colab-cli-081).
- UNVERIFIED · Exact backend cause and same-account web allocation. Creator offered to investigate the matching failure. Avoid parallel GPU requests. No change to audition inputs.

## 2026-12-31 · authorized T4 High-RAM connectivity test

- VERIFIED · User reported browser success and the CLI initially listed one L4. This supersedes the earlier unknown browser result. CLI 0.8.1 with existing OAuth then succeeded with COLAB_CLI_ASSIGN_RETRIES=0 colab new -s history-t4-highmem-check-31 --gpu T4 --high-mem. The server listed only the new T4 before any stop command. Reason for L4 disappearance unknown.
- VERIFIED · Remote Python read /proc/meminfo and nvidia-smi. [Downloaded probe](t4-probe.json) confirms 54,750,392,320 bytes host RAM and Tesla T4 with 15,360 MiB VRAM. SHA-256 matched on both ends, e6cdcb5b0cd0c5eee10b068157a454bdbacdfe068a2059197de85e98a5e15bff. Only the named T4 received a stop command. Two subsequent account checks showed zero active assignments and zero usage rate.
- UNVERIFIED · CLI L4 availability, concurrent runtime support and Ming fit. No model loaded. Keep auditions pending.

## 2026-12-31 · manually connected L4 and Ming voice design

- VERIFIED · Creator explicitly designated a browser L4 for this audition. CLI 0.8.1 listed its assignment with an unknown local alias. Looking it up with status by endpoint failed. The authenticated CLI Python library could list the exact assignment, start a kernel there and transfer files without a new VM or a login. [Procedure](../../../skills/history-storytelling/references/production.md#browser-l4-procedure) and [helper](../../../skills/history-storytelling/scripts/existing_l4.py). Tested a small round trip, refusal of an invalid target and overwrite protection. A transient client error left the detached process running. Rechecked the log before proceeding. No concurrent T4.
- VERIFIED · Uploaded three-file archive SHA-256 675356ebf2946e9f36d5a66b6666e090814f1798f9b01bd2f8de816d32da85db. Checked on VM, extracted into /content/inana, ran [run_l4.sh](run_l4.sh) with a private log. Used isolated Python 3.10.15, [upstream code](https://github.com/inclusionAI/Ming-3.0-tts/tree/c88c023ea6ccc08fd1e7a1d289cb6246c21deff1), [Tiny weights](https://huggingface.co/inclusionAI/Ming-3.0-tts-tiny/tree/4eda056fd56d6e368514b6f0aac6271f6e486f6c) and Transformers 4.46.3. The release preflight passed. The runtime reported 8,980,997,932 parameters loaded for the requested Tiny checkpoint. It recommended Python 3.11 or newer and warned about sliding-window support in SDPA. Impact unknown.
- VERIFIED · One model load on NVIDIA L4. Four sequential voice_design requests with seed 1234, original opening A, text normalization off and no reference. See [audition.py](audition.py) for exact inputs. Compare the [recorded measurements](audition.md#first-l4-results) before estimating runtime or planning another VM.
- VERIFIED · 82.7 seconds of speech generated in 559.7 seconds of inference. All four normal stops. Private archive containing installed.txt and four WAV/JSON pairs matched remote SHA-256 8e905e8f7d865c56da9d5e96954245d26926cb5e6b26c79583f1efb58fffa0c3. ZIP integrity and [check_takes.py](check_takes.py) passed, including individual SHA-256, duration, finite decoded samples and loudness. The first three early downloads matched the archived originals. Confirmed same L4, stopped only that endpoint, then verified zero assignments and 0.00 units/hour. Observed rate while active was 2.73 units/hour. No new runtime required for review.
- VERIFIED · Used direct listening for all four against the approved script. Canceled optional isolated transcription setup before use. Private [player build](voices/package_player.py) uses [the template](voices/index.html) with listening WAVs. Validated all four selectors, shortcuts and embedded bytes in a Node test with simulated controls. Decoded the comparison MP3 successfully. Starts in seconds are 0, 22.4, 44 and 65.4.
- OPEN · Creator casting decision, historical pronunciation, continuity across passages, measured long-form duration, visual clearances and final edit. CLI allocation 503 root cause remains unknown. The browser route worked for this assignment.

## narrator_v2 comparison · prepared for creator execution

Creator declined the designed voices and chose the existing narrator_v2. Matched the supplied WAV to the private Drive voice and check records by Voice Studio clip hash, duration, sample rate and spoken transcript. Listened to the full clip. Keep the original and transcript private. Render spoken numbers as words. The two Ming requests passed local task validation, VoxCPM 2.0.3 dependencies resolved and shell syntax passed. No GPU execution for this comparison by Codex. Creator will run and listen in Colab. Do not touch the creator's session.

[Comparison](clones/compare.py) and [runner](clones/run.sh) use opening-a.txt and [Vox pins](clones/vox.txt) with private ref.wav and transcript.txt in /content/narrator. Take 01 Ming seed, 02 VoxCPM2 directed reference, 03 VoxCPM2 reference plus continuation, 04 Ming basic slow. Compare speaker identity, phrasing and accuracy. Record creator feedback before selecting a model.

## 2027-01-01 · narrator_v2 listening review

Creator preferred 04 in the first comparison but heard robotic delivery. In round two, only 06 showed promise. Keep 06 as a provisional baseline. Ming basic, full reference, medium speed, pitch and volume, seed 1234. Other trials used a shortened reference, changed pitch or changed seed. No final model selection.

The submitted local file became unavailable before playback. Retrieved 06.wav read-only from the creator's session and verified SHA-256 equality with the submission. No remote execution or shutdown. Compared both clips by ear. The 68-word reading takes 22.60 s. The middle request runs together and the two mentions of Ninshubur end similarly. Made and auditioned a private 24.13 s timing comparison, inserting 140, 180, 100, 320, 160, 280 and 350 ms at 3.12, 5.30, 7.08, 11.70, 14.15, 17.08 and 18.90 s of the original. No resynthesis. Test phrasing next, holding voice settings fixed.

## 2027-01-01 · second timing comparison

Creator liked the first adjusted version. Kept both earlier files. Built and heard a second private edit from 06. Slowed only the middle clause between 7.08 and 11.70 seconds to 92.5% tempo with FFmpeg atempo. Used mild gain changes from −0.9 to +1.3 dB, giving the final name a lift. Added 100, 170, 190, 270, 110, 330, 410, 90 and 330 ms at original times 3.12, 5.30, 7.08, 11.70, 14.15, 17.08, 18.90, 21.14 and 22.60 s. Checked against the first edit. Integrated loudness −21.2 LUFS, true peak −3.7 dBTP. No new synthesis. Await preference. If the central sentence still sounds rushed, test splitting it in a separate script copy before another full render.

## 2027-01-01 · 06 Story selected

Creator chose the 24.95 s edit and requested a narration rewrite with stable settings. Keep narrator_v2 as the input. Keep 06 Story for comparison. Lock the source and Tiny checkpoint revisions from clones/run.sh, full original reference, basic, medium speed, pitch and volume, text normalization off, seed 1234, one call per opening. The cell checks the reference hash and saves each attempt separately. New prose changes synthesis even with a fixed seed. Never transfer old edit timestamps to new words. Check the two names and the breath before the demons arrive. No GPU run by Codex for this revision.

## Fresh-runtime handoff

Proposed final casting check. One model load, rewritten opening and return in separate calls. Keep the prior 06 controls. The fresh cell takes the original narrator_v2 archive or WAV, checks the reference, installs Ming only, plays both raw readings and downloads a ZIP. Shell syntax and local simulated generation and packaging passed. Live inference awaits the creator. If both pass for identity, pronunciation, wording and emotional delivery, proceed to production in sections. Retest only specific issues.

## 2027-01-01 · two-scene continuity review

ZIP integrity passed. Both text files matched the proposed passages. Listened to the selected 06 Story reference and both new recordings. The narrator and names sound consistent to the reviewer. No missing lines heard. Exact runtime settings cannot be inferred from the archive alone.

[Reproducible edits](story06/edit.py) expect the original WAVs in a private raw directory beside the script. Run from that directory's parent with NumPy and FFmpeg. Original hashes prevent reuse of timing decisions on different takes. Opening went from 25.10 to 28.85 s, −21.9 LUFS, −2.6 dBTP. The pause after coming home gives the rescue time to register. Return went from 28.90 to 34.50 s, −21.4 LUFS, −1.9 dBTP. Reduced repeated breaths and suppressed a stray sound at 21.50 s before “from”. Rechecked the repaired line. Both finished readings, the combined 64 s MP3 and the two scripts are in the private review package. No new generation. Colab usage returned to zero.

165 words over 63.35 s gives about 156 wpm. A 1,717-word draft with the new opening would run about 11 minutes at that rate. Estimate only. Time a full section with visuals and sound before deciding whether the story needs more historical context.

## 2027-01-01 · full narration revision

- VERIFIED · Creator approved both performances. Read the workshop, transcript notes and production guidance. Rechecked the Oxford translation and the two Nippur records linked in [episode.md](episode.md). An optional school-text source could not be opened reliably, so there is no claim that a pupil made either tablet.
- PROPOSED · Working title *Inana’s Descent · Who Takes Her Place?* Expanded the plea, manuscript variation at gate one, the queen’s encounter with the visitors and the decisions after the return. The final lament recalls the precision of the mourning instructions. Preserved ambiguity around the funeral, Dumuzid’s motives and his sister. Previous [1,707-word draft](https://github.com/Muhammad-Zakriya-16721/YT/blob/9eb9563d7ad67c5e0704fafcf2b9e5e33c2fdafd/stories/inana_descent/episode_01/narration.txt).
- VERIFIED · Python 3, wave and hashlib. The original transcripts match IN01-01 and IN01-18. Kept opening-story.wav (SHA-256 a8a2eb1b5077ce4720412fd3f7eaff2bd3b8e36ae46c82246215576c08c6af96) and return-story.wav (33350620512001d0c9d9ad5c008d7701c01b6f71276714d322b9ae22c52caef5). Match all 23 text digests, rejoin with double newlines and one terminal newline to recover narration.txt (094623c869bff52e37430918ff91244dd30330815c4515740637aaa32f3aebe5). The local nine-page reading PDF matched all 2,029 words after removing page furniture and normalizing whitespace.
- ESTIMATE · The accepted readings total 165 words in 63.35 seconds. At that pace the script projects to 779 seconds. At 145–165 words per minute for the other 1,864 words, the range is 12:21–13:55. No additional holds counted. Verify against the assembled track.
- PENDING · Creator review of the remaining prose, name tests and first picture test. No GPU use or new audio today for this revision.

## Chapter research and A100 voice handoff

Creator asked for narration first, light sound later, and one cell per Colab job. [Sound research](sound-plan.md) separates muted visual samples, public-domain listening, creator statements and proposed cues. No YouTube soundtrack was heard. Colab execution remains with the creator.

Prepared [one cell](voice_run/cell.py) for the private Inana-input.zip. It contains ref.wav, the approved WAVs, narration.txt, segments.csv and the three setup and rendering files from voice_run. Keep this ZIP private. The versioned cell validates its SHA-256 before extraction. The script uses a dedicated environment and requires adequate free GPU memory and disk. On the same VM rerun the cell to recheck completed takes and continue. Changing or deleting the VM loses local checkpoints. Download Inana-voice.zip and verify it locally before shutdown. It includes 23 WAVs, 23 reports, two text inputs, installed versions and an unmastered rough assembly. Keep the raw files separate from final timing edits.

Local checks passed for shell syntax, compilation, package integrity, a simulated A100 run with fake synthesis and restart, exactly 21 generation calls, both retained WAV hashes and a 50-entry output ZIP excluding the private reference. Actual A100 synthesis, timing, voice continuity, music and picture remain untested. No paid runtime started, stopped or changed by Codex.

## Returned narration and first dialogue edit

Saved Inana-voice.zip privately in audio/01-originals with SHA-256 6b870be6419ecf589caec1d13eb82f6a839c74af1270e5e0682597e38d31f073. Archive CRC, text, 23 WAV hashes and rough PCM checked. All 21 new Ming Tiny takes stopped normally. Takes 01 and 18 match the accepted WAVs. Raw length 11:28.75. Colab showed no active assignments at the follow-up check.

From audio/ with Python, NumPy and FFmpeg run dialogue.py then preview.py. This requires the private extracted takes. The first writes edited copies under 02-dialogue and a review WAV, MP3 and timeline in 03-review. The second writes dry, effects and preview versions of the last gate sequence there. Both overwrite their own v1 outputs. Keep approved v1 files separately before revising. Removed stray syllables from copies of 02 and 23. Preserved 01 and 18 byte for byte. Dialogue MP3 measured −22.2 LUFS integrated and −1.7 dBTP. Review names and pace before locking cues. No score or final mix yet.

## 2027-01-01 · picture-first build

The creator chose picture, clean narration, then effects. Chose an illustrated woodcut treatment with blue lapis and ochre, a single title, minimal names, line guides and gate symbols. Consulted the supplied editing pack as a reference. None of its programs ran. [Film documentation](film/README.md) records the source checks, private inputs and build order.

VERIFIED · Colab CLI 0.8.1, isolated standard CPU. Ran the Voice Studio alignment module with the same 23 paced takes, without the app interface, new speech or a GPU. The local execution client ended before processing finished. Remote folders kept advancing, so recovered in place and verified the returned archive SHA-256 b54c0eb8dcc6c6eab1c9466cc244703eba5d2228fe0c4eb7661221574370c40d, CRC, monotonic word times and normalized text. Closed only this assignment, confirmed zero active and zero usage rate. 2,029 words, 278 selectable cues with no project validator warnings after advancing cue 66 by 55 ms. Forced alignment is not pronunciation verification.

VERIFIED · Eleven illustrated boards made with ImageGen. Retried the failed return board. The long initial render exited early, so switched to one restartable file per shot. Rendered 154 shots. FFprobe checked all frame counts and 24 fps before assembly. The 18,581-frame silent master includes camera movement, drifting dust, gates, symbols and diagrams. The character drawings are still illustrations. Reviewed sampled frames across the master. Character details, names and costume continuity need creator review. Keep masters and art private.

VERIFIED · Built 01-picture.mp4, then 02-dialogue.mp4, then effects.wav and mix.wav. The first combined encode stopped with an incomplete MP4. Retried the mux from the saved mix with FFmpeg AAC fast mode. Inana-v1.mp4 SHA-256 12721cc5516292e6220515cb146340696b7e6e2b46891c52690453fdde30885f. Identical video stream hashes in all three MP4s. Full decode passed. Picture 774.208 s, audio 774.221 s, each starts at zero. Integrated −14.6 LUFS, true peak −0.8 dBTP. Checked all 18 hashes in the local manifest. Sampled the bolt, drum transition, spill and ending by ear. Local Gates-review.mp4 is a 47-second preview. No score generated. The creator has not yet reviewed the full cut.

## 2027-01-01 · V2 study and decision

Creator asked for a stronger plan before production. [Comparison notes](v2-plan/comparisons.md) record six examples, source links, dated view-count snapshots, access limitations and transfer tests. Sampled muted frames and caption timings for four YouTube works, used the twelve-minute Kurzgesagt captions after the frame check timed out and retained the prior Sumerians study. No YouTube audio analysis, chart rank or private performance data claimed. V1 voice notes refer to the previous listening pass. V1 cut and word timings were recalculated against edit.csv and words.json.

[Timeline](v2-plan/timeline.csv) covers shots 0–153 and frames 0–18580 exactly once. Local v2-plan/review.html links to the private master. From v2-plan, python3 build_review.py regenerated the guide and validated continuity. Node syntax passed. The first mock test omitted the checkbox in the fixture. After correcting the fixture all 26 navigation and stop cases passed. Browser playback remains untested in this guide. No V2 production started. First test the two occupied thrones in context, then resolve pronunciation and realign before finishing silent picture, attaching speech and adding effects. Scheduling music and effects generation is conditional on the trial.

## 2027-01-01 · first V2 motion test

Four selected excerpts run exactly 65 seconds. A private silent pass, voice-only version, effects mix and synchronized V1/V2 comparison are ready. [Production log](prototype/log.md) covers source boundary repairs, matched poses, contact frames, listening revisions and remaining tests. [Frame map](prototype/timeline.csv) supersedes rounded prototype intervals only. Keep the [V2 plan](v2-plan/README.md) as the original brief.

## 2027-01-01 · full animated episode

The creator preferred the 65-second illustrated study over V1 and chose to extend it across the episode with economical refinements. Keep the 06 Story narration and the prototype’s unscored approach. See the [production journal](v2/log.md), [rebuild and review guide](v2/README.md) and [frame ranges](v2/ranges.txt). The original V1 and prototype are preserved separately.

The creator authorized T4 Colab work on this project for models, generation, tests and rendering if useful. The full animation uses CPU drawing and software encoding. No remote assignment was started for this pass. Continue checking ownership, usage, transfers and shutdown for any future remote work. Do not infer approval for other accelerators or other projects.

## 2027-01-01 · account handoff

VERIFIED · Compared all 82 tracked files in the episode, workflow and channel notes against the production branch before updating the pointers. Rechecked all seven private V2 outputs with sha256sum -c SHA256SUMS. Added a [resume guide](HANDOFF.md), chapter list, output digests and the local batch helper. Older draft and planning documents now point to the current cut. No media was regenerated. Creator feedback on the full V2 is pending.

## 2027-01-01 · editorial takeover check

- VERIFIED · Resolved history-channel to 05e65a14b52e33d049bd3f3d18a7ea2bcd49f037 via GitHub MCP. Compared Git blob IDs for the channel notes, episode handoff, production record, source map, narration, eight installed workflow files and selected planning, prototype and V2 files. All 43 remote copies checked matched. The additional local prototype/check.py is an exploratory stage preview, absent at that path on GitHub and outside the documented rebuild.
- VERIFIED · V1, the 65-second proof and V2 are present separately. In v2, sha256sum -c SHA256SUMS passed all seven entries. FFprobe reported 18,581 frames at 1920 × 1080, 24 fps, 774.208 s picture and 774.221 s audio. FFmpeg subtitle extraction yielded 278 English cues. Counted 2,029 script words, 129 sound rows and all 45 expected render ranges in the completion ledger. No media changes.
- UNVERIFIED · Colab CLI 0.8.1 account access and usage in this session. The read-only configuration directory blocked log creation even with --logtostderr. An in-memory logging override reached a settings lock write that was also blocked. These startup errors do not establish an authentication or allocation failure. Recheck version, sessions and usage in a writable CLI environment before compute. No runtime requested or changed.
- OPEN · Full viewing and listening, mobile checks and creator feedback. Record timecoded observations against the unscored master before proposing separate revisions. This checkpoint covers files and technical metadata only.

## 2027-01-01 · V2.1 picture, captions, dialogue and sound preparation

- DECIDED · Creator approved one focused revision after the V2 review. Preserve prior cuts and Ming narrator_v2 06 Story seed 1234. The [timecoded review](v2.1/README.md) distinguishes observations from remaining tests. V2 audio covered the full duration in mono excerpts. Picture review used all 154 shot samples and automated frame comparisons. No continuous normal-speed viewing claim.
- VERIFIED · Confirmed working source at 736444c. Saved [Colab batch](v2.1/colab_audio.py) at 1902abe. Compiled both Python layers, checked upstream API and raw script SHA. Changed the proposed Medium checkpoint to Small-Music and Small-SFX because the upstream Medium installation requires Flash Attention 2. The creator runs one cell. No cloud assignments, models or credentials accessed here. UNVERIFIED · Inference, ZIP, suitability and licensing for publication.
- VERIFIED · Separate v2.1 directory with V2 source derivatives. Local CPU Cairo, FFmpeg and two low-priority queue workers. Ran nice -n 12 python3 rebuild.py with 13 render ranges and 32 independent copies. Fixed exposed arm ends and close-up headroom after reviewing preview frames. Re-rendered 0–760 and 13901–15027 (exclusive ends) using run.py. Checkpoints can cause conservative rerenders after source changes.
- VERIFIED · Used measured speech boundaries, spectral energy and short listening trials. First piped listening preview was rejected. A finalized WAV with known length worked. Reused only original speech, matched Dumuzid within the sibilant, kept Utu spoken as recorded and clarified his relationship in text. See dialogue.py for source and destination seconds. Checked all five edit regions dry and in the compressed mix. No TTS run. captions.py merged eleven fragments and extended short cues including the final question. All 2029 words retained.
- FIXED · bash finish.sh assembled silent, dialogue and review versions. Initial validation caught MP4 default captions despite explicit FFmpeg disposition. Added optional.py after mix.py to clear only track_enabled on the verified third timed-text track in both new files. Retested with python3 optional.py and python3 verify.py. Preserve that step on rebuild. V2 itself untouched. Source checkpoint 0d87e47 predates this fix.
- VERIFIED · Sampled 15 encoded picture positions including the corrected ring, delayed label, three refusal compositions, Utu and final diagram. Mobile and full-speed human playback pending. The reusable production reference is updated on GitHub. Local installation outside the writable project remains at the previous revision.
- VERIFIED · Full FFmpeg decode passed, 18,581 frames at 1920×1080 and 24 fps, 0 ms maximum frame timestamp error, identical compressed picture across all three outputs, audio 774.221 seconds, -14.8 LUFS and -1.9 dBTP. Both English tracks round-tripped with 267 cues, default flag 0. See [report](v2.1/check.json) and [hashes](v2.1/SHA256SUMS). Rechecked all eight V2.1 and seven V2 checksums. Private review file SHA-256 4cb523bc11dde0d829b4037a65f130164846179f0d4923019519d2948c0c864d.
- OPEN · Await the creator’s audio ZIP. Compare with the verified unscored reference before making a separate mix. Do not publish.

## 2027-01-01 · V2.2 religious framing and private A100 batch

- DECIDED · Creator requested changes to the flagged narration, disclaimer, captions and a permanent editorial rule. Use names and historical attribution. Report appeals and the poem’s closing tribute without devotional narration. Preserve the source meaning. This is a channel preference. No ruling or new music decision. Recommended keeping Ming over changing voice mid-episode. No Drama 3 comparison performed.
- VERIFIED · From Inana/v2.2 ran python3 script.py, bash -n setup.sh, python3 pack.py and Python compilation. 2,009 words and 267 provisional caption cues match. The 18 targeted recordings cover 37 cues. Verified the original input and new private ZIP. The [revision guide](v2.2/README.md) records parameters, ID map, hashes, one-cell recovery and next steps. No reference media uploaded.
- VERIFIED · Local simulation via python3 -B test_local.py completed 18 fake calls, resumed with zero extra calls and regenerated one damaged take. Archive checks passed on simulated output. Validated 18 pairs of quiet boundaries in V2.1. UNVERIFIED · A100 generation, real output, pronunciation, voice matching and new caption timing. Creator reported the running A100. No CLI attachment, runtime management or billing check performed by the assistant.
- FIXED · Opening disclaimer obscured faces at first. Adjusted camera for the first shot. Checked wide and close frames and the encoded opening. Ran nice -n 12 python3 -B picture.py and ffprobe. Silent playback file 1920×1080 at 24 fps, 18,581 frames, 774.208333 s. [Checksums](v2.2/SHA256SUMS). Original cuts unchanged.
- OPEN · Await the private return archive. Check all edits by ear, fit and align approved audio, rebuild and verify a separate review cut. GitHub and workspace workflow updated. The installed home directory is read-only in this session.

## 2027-01-01 · V2.2 completed locally

- VERIFIED · Creator supplied a local and attached Inana-v2.2-takes.zip. Both SHA-256 19bfb25f90ecdcd65d7e9a2fc9d240a71195635bd31ff97a2392488cd0dc0c26. CRC, 38 members, manifest, all reports, 18 mono 44.1 kHz PCM16 WAV hashes and normal stops passed. Creator informed they can disconnect their A100. No runtime changed or billing status inferred.
- VERIFIED · Ran python3 -B audition.py in Inana/v2.2. Initial audio previews failed with unsupported sample rate and missing SciPy. Used short finalized FFmpeg 16 kHz mono WAV excerpts. Listened to each replacement and the joins in context. Used all 18. Ur consistent. Utu still sounds like “you two” and the conjunction at 02:32 is lightly pronounced. Retain the relationship card. No further generation recommended.
- VERIFIED · Ran python3 -B for edit.py, assemble.py, mix.py, optional.py, verify.py and independent continuity.py. [Rebuild](v2.2/finish.sh) and [decisions](v2.2/edit.csv). Matched speech levels, fitted pauses and tempo, shortened the P182 intake. P034 fitted using surrounding silence. All 34,143,143 samples accounted for, unchanged outside the edit windows. Retimed 37 captions by phrase, preserved 230, checked all 2,009 words and 267 cues. Minimum duration 1.02 s. Checked all edited passages in AAC and sample pictures with subtitles.
- VERIFIED · Full decode, zero maximum frame timestamp error, matching compressed picture across three versions, two English subtitle round trips with default off. 18,581 frames, 1080p24, audio 774.221 s, −14.8 LUFS, −1.7 dBTP. All 11 V2.2 and 8 V2.1 file hashes passed sha256sum -c SHA256SUMS. Private Inana-v2.2.mp4 SHA-256 49b802be9306c24bd1c0d595542df85615cc57de30ed38c3255ec7eae694bc84.
- OPEN · Creator playback and optional sound decision. No score or new effects added. No upload authorized.

## 2027-01-01 · V2.3 sound audition prepared

- DECIDED · Creator clarified the religious guidelines apply to the story and approved music. [Cue plan and instructions](v2.3/README.md). Six optional original score cues, 14 effects candidates including alternatives for the muted drum, sliding bolt and orchard. Keep narrator and timing. No new animation rendered.
- VERIFIED · Inspected V2 event list, prototype stem reuse, the V2.2 handoff and prior runner. Checked both model access flags and upstream model names. Downloaded Stable Audio 3 source archive at 4007b6f2987bcb760626c2b4ae3e3541753984e9 and measured the digest used in the runner. No music fetched.
- OPEN · Laptop transport disconnected before the local runner write could be confirmed. Continued via GitHub MCP using the prior runner as a base. Use the version on this branch when reconciling local copies. No Python validation of this new runner, actual Colab inference, sound selection, local sync or render yet. No runtime started. Verify creator's returned ZIP before disconnect. Keep V2.2 intact.

## 2027-01-01 · V2.3 Colab authentication fix

The creator reported Colab Secrets lookup failed. Restored the six GitHub files to the reconnected workspace after comparing prior versions. Switched to a masked getpass field, blank cancellation, read access checks for both variants and retries on 401 or 403. No credential stored in the code, output ZIP or project files. Same runtime directory, job settings and existing-file validation. Checked the upstream archive digest and compiled the runner and worker. Mocked the prompt and model requests locally. Actual Colab authentication and inference await the creator.
Correction to the original count. The prompt inventory contains 15 effects including milk and 6 music cues, totaling 21 WAVs plus 21 metadata files. An initial count assertion caught the documentation error.

## 2027-01-01 · V2.3 private receipt, audition and mix

- VERIFIED · Saved supplied Inana-v2.3-audio.zip privately under Inana/v2.3, byte-compared with the attached original. 95,273,672 bytes, SHA-256 051fc66bce96ecc8da6637d9cb2cc1a8b73fc4d63f5ce9b55319f850dace86ed. Original console digest unavailable. All 42 members, CRCs and 21 internal WAV digests verified. No need to rerun Colab. Advised creator they could disconnect this job. No runtime action taken.
- VERIFIED · Ran python3 audit.py. Used Python wave, NumPy and FFmpeg because soundfile was unavailable. Heard the complete 15 effects and 6 scores in mono previews. One 25 s preview was omitted by the player and replayed in two shorter parts. [Technical audit](v2.3/audit.csv) and [decisions](v2.3/selection.md). No blanket claim about originality clearance or stereo listening.
- DECIDED · Selected 10 effects sources and 3 music sources. Preserve V2.2 narration, 267 caption timings and animation. Existing action timing worked with trimmed contacts. Rebuilt both effects layers using deterministic draws, muting selected events including five orchard gusts. No layering over replaced contacts. Protected the final question and tribute.
- FIXED · Ran python3 base.py, python3 mix.py and bash export.sh in v2.3 with low priority. Removed an incomplete main guard after the helper compilation failed. Listened at the title, writing, fracture, gates, drum, water, orchard, lament and final bolt. First export passed technical checks but the orchard hiss was prominent. Kept first-pass privately. Reduced that bed about 6.5 dB, lifted selected short contacts, repeated mix.py and export.sh. [Rebuild sequence](v2.3/build.sh).
- VERIFIED · Final Inana-v2.3.mp4 SHA-256 c9703b98f030b2c02acf90c4ab96369425f11e1aaa0bff4a53928b1cd5f295bc, 273,039,452 bytes, 774.221 s, 18,581 unchanged 1080p24 frames, zero measured frame timestamp error, −14.8 LUFS and −1.7 dBTP. All 267 optional English captions (2,009 words) passed round-trip verification. Full decode and seven checksums passed. Sampled encoded audio in mono at title, gates, drum, revival, orchard, lament and ending. Continuous listening and phone playback pending. No publication.

## 2027-01-01 · V2.3 release review

[Upload sheet and timed observations](v2.3/upload.md). Direct video review did not yield a usable full viewing. Proxy request returned HTTP 400. Used consecutive 16 kHz mono WAV excerpts from the master through 774.221 s and sampled stills from a 2 fps proxy. No frame-by-frame or stereo claim. Retain master and 267-cue SRT. One quick cue at 06:41. No new generation needed for the cut.

Generated a separate thumbnail from episode references near 00:01, 00:24 and 03:53. Converted the 1672 × 941 PNG to a 1664 × 936 JPEG with FFmpeg q:v 2 and checked a 320 × 180 preview. Keep media private. Check reference permission, commercial registration and playback before release. No upload.

## 2027-01-02 · private workspace cleanup

- Added a local README and 01-Upload with four relative shortcuts to the canonical V2.3 assets. Moved the generated PNG to v2.3/artwork/Inana-thumbnail-source.png and the pasted voice run log to v2.2/private-logs/voice-generation.txt. Archived the earlier scored pass under archive/v2.3-first-pass. Linked byte-identical music, captions and input ZIP from V2.3 for complete archive verification.
- Removed two byte-verified staging ZIP copies, empty staging folders, Python caches, V1 render fragments and completion flags, prototype fragments and comparison intermediates, and the generated V2.3 base.wav. Direct concat and MP4 packet hashes differed. Repeated both original FFmpeg concat assemblies in temporary storage first. SHA-256 matched both retained silent masters exactly. Follow film/README.md for chunks, prototype/README.md for shots and compare.py for comparison clips, and v2.3/build.sh for base.wav. Preserve V2 and V2.1 shots used by subsequent versions.
- All eight SHA256SUMS sets passed after cleanup, including original audio and the archived mix. No dangling links. Storage fell from 9.63 GB to 8.58 GB. No private assets synced.

## 2027-01-02 · final-only delivery supersedes the previous layout

The creator requested one standalone release and one reusable build. Replaced 01-Upload links with physical files in Final. Consolidated art, scene code, input recordings, clean dialogue, private sound batch, research, project workflow and tools in Build. Removed all older local cuts, first pass, intermediate media, version trees and test outputs. Kept GitHub history. The user-level installation is outside the writable workspace.

The animation dispatcher replaces old shot-directory dependencies. One raw frame per range matched the old renderers across all 45 ranges. A full rerender was not performed. Audio was rebuilt locally. Effects, score, unscored and full mix WAV hashes matched. The test remux used the final picture and embedded captions. Its container hash differed but video, audio and subtitle stream hashes, frame counts and durations matched. Retained the original MP4 with SHA-256 c9703b98f030b2c02acf90c4ab96369425f11e1aaa0bff4a53928b1cd5f295bc. The private workspace is about 627 MB. Verify Final/SHA256SUMS and Build/inputs.sha256 from their respective directories.


## 2027-01-02 · series layout

The creator requested one folder per episode within each series. Videos/Series 01/Ep 01 - Inana holds the actual release, research and records. Build/Series 01/Ep 01 - Inana holds the matching animation, sound and voice inputs. The studio, notes and storytelling workflow remain shared under Build. Updated the export path, checksums and handoff. Episode 02 is at planning stage. The existing source map suggests a separate Dumuzid story, pending source review.


## 2027-01-02 · V2.4 opening and thumbnail

The creator requested breathing room, three seconds of silence and written context in the first ten seconds. The prior first caption started at 0.200 s and the disclaimer overlapped the first character ID. Rendered two full-screen cards. From 0–4 s the disclaimer reads “We recount these ancient beliefs without endorsing them.” From 4–10 s the title is followed by “If Inana doesn’t return, her minister Ninshubur must find help.” Used soft terrace ambience from the original effects stem after 3 s. Rebuilt the four source WAVs and verified hashes. No new voice generation.

Re-rendered the first 242 story frames without the overlay, then reused every remaining video packet unchanged. Full decode passed. Inspected the cards, first shots and drum cut and listened through 20 s in mono. The first three seconds decoded to 529,200 zero bytes at stereo 44.1 kHz s16. All 18,821 frame timestamps were on the 24 fps grid. The 267 shifted SRT cues matched the optional embedded subtitles. Runtime is 784.221 seconds. Use the V2.4 upload sheet. Build holds a tested private recovery delta instead of a second master.

Generated a closer thumbnail variation with “A LIFE FOR A LIFE”. Checked it at 240 px wide. Recommend testing it against the earlier unlettered option using the same title. No audience result yet. No publication performed.
A fresh test of the consolidated opening export matched the complete V2.4 master byte for byte. Removed generated test outputs after verification.
