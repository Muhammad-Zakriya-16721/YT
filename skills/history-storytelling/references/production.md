# History channel production and handoff

## On every channel run

Use GitHub MCP for Muhammad-Zakriya-16721/YT. Begin on [history-channel](https://github.com/Muhammad-Zakriya-16721/YT/tree/history-channel) unless the user specifies another branch. Resolve its current SHA and read notes/HISTORY_CHANNEL.md, the active episode's production.md and episode.md, and current repo instructions. Compare the installed skill with skills/history-storytelling/ on that branch. If branches move or the project migrates, check the current pointer. Preserve uncommitted work. If offline, read local copies and flag that remote status is unverified.

Report the last verified result, open decision and next action briefly. Continue authorized work from that point. Never rerun paid work based on an earlier approval. Respect a request for planning or review. Use the channel log to avoid asking settled questions. For a new episode create stories/<slug>/episode_NN/ and append its pointer to the channel notes. Keep older versions available.

## Checkpoints and records

After every meaningful step, including failed attempts and corrections, write a dated entry in the episode production.md. Include who decided, inputs and revisions, operation or exact sanitized command, environment, settings, output location and checksum where applicable, checks and results, unresolved issue and next action. Distinguish VERIFIED, REPORTED, UNVERIFIED and PROPOSED. Update current state so a new chat can resume. Never reconstruct a missing command from imagination.

In this skill keep the reusable method. After each new process, add the tested steps, failure symptoms, recovery and verification here or in a linked task reference. Keep new preferences scoped to the channel or episode as appropriate. Link to the episode record as evidence. Mark proposals until run. Preserve contrary findings. Keep local and GitHub skill files synchronized, validate the skill and read remote files back. Do not rely on chat history for future runs.

Use GitHub MCP to save scoped text and code changes on the production branch after verified milestones. Check current head, diff and paths first. Preserve the base tree, use fast-forward updates with an expected head, and verify the exact changed paths and blob contents. Avoid merges, force pushes and PRs unless requested. If publishing fails, retain a local checkpoint and record what remains unsynced. Public repo exclusions include credentials, account details, private prompts or reference voices, unlicensed source material, raw third-party transcripts, model weights, generated media and archives. Keep production media private and record safe logical filenames and checksums.

## Production sequence

1. **Brief and evidence.** Confirm scope, target listener, length and angle from the record. Maintain episode.md with claim-to-source links, edition, line or page, variants and image rights. Check the sources themselves. Keep invented staging distinguishable. Note any question that could change the conclusion.
2. **Writing.** Use the main skill and workshop. Keep narration.txt clean. Compare revisions by ear. Preserve approved wording and record whether approval covers the opening, full script, performance or picture. Number stable segments by scene and take, record source spans and verify joining their text restores the script. Invalidate affected takes and downstream timings after edits.
3. **Voice proof.** Read the research guide and episode audition notes. The chosen narrator model is [inclusionAI/Ming-3.0-tts-tiny](https://huggingface.co/inclusionAI/Ming-3.0-tts-tiny), 7.9B total. Use the [Tiny instructions](https://github.com/inclusionAI/Ming-3.0-tts#quick-start). Inspect the pinned upstream code, requirements-tiny.txt, weights, usage terms and actual studio adapter before running. Stage dependencies and runner locally first. Upstream documents tools/preflight_tiny.py, infer_tiny.py and ming_tiny.MingTinyTTS. A preflight does not prove GPU fit. Treat old VoxCPM presets and markup as incompatible until verified. Use voice_design for original candidates or seed with authorized audio and verbatim prompt text. Check supported controls for each task. Test continuity across separate calls and retakes with the same approved reference. Never substitute a smaller model silently.
4. **Colab safeguards for every run.** Check colab version, colab sessions and colab usage read-only. Get explicit permission before starting any paid runtime. Prefer a dedicated browser L4 for Ming and CLI T4 High-RAM for compatible work. If unavailable or memory is insufficient, report options before changing hardware or cost. Never attach to, modify, or stop other jobs. Record the new runtime's safe project alias privately. Use explicit /content/ paths and a separate output directory. Check actual device, available memory, disk and package versions. Monitor usage, peak VRAM, duration, exceptions and generated files. Download outputs and compare SHA-256 and media properties before stopping that runtime. Resolve download failures promptly and report billing exposure. Confirm that only our assignment disappeared and check remaining usage. Never imply zero overall usage if other work continues. Never ask for OAuth codes in chat.
5. **Proof and full voice.** Compare the same opening at matched loudness. Check story comprehension, pronunciation and consistency on a later turn. Make a short representative picture test with the chosen voice before bulk production. Once approved, generate in recoverable batches with stable IDs and versioned takes. Verify transcript fidelity, skips, duplicates, names, noise, clipping, pauses, joins and delivery by listening. Keep clean WAV masters. Measure actual duration. Replace individual errors without overwriting approved takes.
6. **Timing and visuals.** Align the exact spoken transcript to accepted audio. Verify captions manually at joins and names. Use measured timecodes for the shot plan. Record shot ID, time range, narrative purpose, evidence, rights and attribution, medium, prompt or project settings, continuity, review and output. Check the current guide/APP_REFERENCE.md and relevant guide/steps and schemas before using Voice Studio. Verify the actual import path. Keep generative imagery labeled as reconstruction. Test one difficult transition before rendering a sequence.
7. **Edit and quality control.** Assemble the voice-led cut. Keep ambience and effects subordinate to speech. Verify rights for all audio and images. Check a complete normal-speed playback, mobile readability, factual implications with sound off, and comprehension with eyes closed. Inspect exported codecs, duration, sync, missing frames, captions, credits and audio peaks. Record sample-only checks as partial. Correct defects and rerun affected checks.
8. **Package and learn.** Prepare master, captions, thumbnail, title, description, sources, disclosures and rights record. Verify the downloaded package. Publishing needs separate authorization. Map feedback and available retention data to the exact cut and time. Record one testable revision, update the skill with lessons and their scope, verify the GitHub checkpoint and identify the next episode or remaining blocker.

## First production record

[Inana episode 01](https://github.com/Muhammad-Zakriya-16721/YT/blob/history-channel/stories/inana_descent/episode_01/production.md) documents current progress. The stages above are the intended workflow. Only the checks recorded against a specific output establish that a stage succeeded.

## Ming Tiny audition procedure

Channel preference is a mixed male and female audition led by a mature, warm, deep male storyteller. Check for a later approved voice first. For the first episode use the [runner folder](https://github.com/Muhammad-Zakriya-16721/YT/tree/history-channel/stories/inana_descent/episode_01) and its production record for actual results. These scripts are scoped to the approved Inana opening.

- Check the revision in run_l4.sh. Use the upstream ming_tiny/task_protocol.py and prompt_contract.py in an isolated Python path to validate requests without importing GPU modules. Run python audition.py with no render flag. Test that an altered script fails. Resolve requirements-tiny.txt for the pinned Python in isolation. The older studio adapter uses VoxCPM.
- For authorized runs package only audition.py, opening-a.txt and run_l4.sh. Verify the upload hash. Extract under /content/inana on a fresh approved L4. Run bash /content/inana/run_l4.sh and monitor logs, GPU and billing. Pin both code and model revisions. Use one model load for four voice_design calls. Leave target_language unset for this task. Do not assume that a seed alone preserves the speaker across scripts.
- Transfer takes and installed.txt privately. Verify archive hashes and run python check_takes.py takes listening on the downloaded directory. This checks individual hashes, decoding, duration, finite audio and EBU loudness, then writes new gain-only copies. Preserve originals. Check for truncation even if the model reports a normal stop. After shutdown, audition the numbered takes without revealing their descriptions. Mark statistical checks and actual listening separately. Test the selected voice across passages only when approved.

### Allocation recovery · Inana audition

The first three Colab CLI requests ended with HTTP 503 before a VM was assigned. Check colab sessions and colab usage after any ambiguous allocation result. Reconcile existing work before a retry. Never create a second VM for an outstanding request. After repeated 503s with no assignment, record the blocker and billing status. Resume when capacity is available and approval is current. Changing the timeout did not fix this incident. A different accelerator needs separate approval. Do not classify an allocation error as a failed model test.

### Distinguish login from allocation · verified on google-colab-cli 0.8.1

1. Run colab version, colab sessions and colab usage. Successful account reads establish working access for those operations only. A 503 during allocation alone gives no reason to log out, reinstall or renew OAuth. If an explicit credential error appears, diagnose it separately and use only official local login prompts. Never request codes in chat.
2. Check where the run stopped. In this incident the 503 occurred before upload or any Ming code ran. The Terms of Service suggestion is shared by 502/503/504 messages. It does not establish pending terms. If the official Colab website displays an account prompt, let the user handle it there.
3. In the installed 0.8.1, new and run share assign_runtime. The --public-api switch changes assignment listing, while assign still calls the tunnel endpoint. The default retry configuration allows three POST retries with backoff, so a multi-minute wait can reflect one CLI invocation. A longer client timeout cannot force backend capacity. Recheck the installed version before transferring these findings to another release.
4. For the next authorized comparison, use the same account in the official Colab web UI, with no other request outstanding. Check the assigned GPU model before any work. A browser L4 success makes a CLI-specific issue plausible. Two failures still leave capacity and account constraints unresolved. Browser access does not guarantee CLI control. Keep the existing runtime and other projects separate, and avoid simultaneous paid sessions. A troubleshooting request alone does not authorize a paid test.
5. [Google FAQ](https://research.google.com/colaboratory/faq.html#resource-limits) explains variable availability even with paid plans. [CLI issue 282](https://github.com/googlecolab/google-colab-cli/issues/282) contains user reports of web success alongside CLI failures. [Public API change 260](https://github.com/googlecolab/google-colab-cli/pull/260) was unmerged at review. Treat these reports as leads. Do not install unofficial credential helpers or alter account settings as routine recovery.

### T4 High-RAM connectivity · 2026-12-31

Verified once on CLI 0.8.1 with existing OAuth using colab new -s NAME --gpu T4 --high-mem. Verify the High-RAM shape in colab sessions, host memory in /proc/meminfo and GPU memory with nvidia-smi. This test had 50.99 GiB host RAM and 15 GiB VRAM. Host memory does not enlarge VRAM. This establishes connectivity only. The Ming audition runner explicitly requires an L4.

The browser L4 appeared in the initial CLI list but disappeared by the time the T4 was ready, before any stop command. Cause unknown. If a valuable session is running, defer another allocation until it finishes or the creator accepts possible interruption. Never assume a different session name guarantees concurrency. Compare assignments before and after, download and verify results, stop only the named test runtime and recheck billing.

### Browser L4 procedure

For Ming on this channel prefer an L4 the creator opened in a browser and explicitly identified for this job. For other approved workloads prefer a T4 High-RAM when compatible. Measured Ming Tiny memory usage on the L4 exceeded the tested T4 VRAM. Do not launch a T4 alongside the browser L4.

On 2026-12-31, CLI 0.8.1 listed the browser L4 with an unknown local alias. Passing its endpoint to status returned session not found. The installed CLI Python library could still work on the same assigned VM. [existing_l4.py](../scripts/existing_l4.py) uses the logged-in client's list_assignments, ContentsClient and ColabRuntime with an in-memory SessionState. It neither creates a VM nor edits the notebook. This is a version-specific helper. Never export connection credentials or commit machine identifiers.

1. Check colab version, colab sessions and colab usage. Match the current exact endpoint with the authorized L4. If ambiguous, resolve ownership first. Use the Python interpreter from the installed google-colab-cli environment. Create a fresh private work directory per runtime for the kernel ID. Keep these paths local.
2. Set shell variables PY to that interpreter, HELPER to the helper path, ENDPOINT to the chosen endpoint, WORK to the private directory. Feed reviewed Python through stdin to the following command. Start with nvidia-smi, free disk and checking that destination paths are unused. Reuse the kernel file on that same runtime only.

        "$PY" "$HELPER" "$ENDPOINT" exec --kernel-file "$WORK/kernel" < probe.py
        "$PY" "$HELPER" "$ENDPOINT" upload inana.zip /content/inana.zip
        "$PY" "$HELPER" "$ENDPOINT" download local.zip /content/inana/results.zip

3. Compare the remote upload hash with the local archive. For the Inana layout extract the checked three-file archive into fresh /content/inana. Use subprocess.Popen to run bash /content/inana/run_l4.sh with stdout and stderr going to /content/inana/run.log. Monitor the process, log, memory and usage. Check before relaunching after any connection error. Closing client channels leaves the VM running. Store work only in the dedicated directory.
4. Package the takes, JSON checks and installed.txt. Compare SHA-256 before and after download. Check audio locally. If the VM is dedicated to the finished job and shutdown is authorized, verify the same endpoint again, then use colab stop -s "$ENDPOINT" and recheck sessions and usage. Never stop a shared job. Record the outcome.

5. With the four listening copies in voices/listening, run python voices/package_player.py from the episode directory for a private, self-contained WAV player and sequential comparison MP3. Run it once in a fresh output folder. Keep embedded audio, voice references, logs and account data private. Share only the empty template and build procedure publicly. Make a local transcription check for omissions. A recognizer can mishear names, so leave pronunciation and casting to listening review.

Verified a byte-for-byte helper upload and download on the creator's existing L4. After a transient client error, checking progress again showed the detached job still running. Inspect the log and output directory before restarting any work. Record peak allocated bytes separately from total device memory. Do not project long-form timing from the script word count alone.

### Creator-run narrator_v2 comparison

The creator preferred narrator_v2 over the four designed voices. For this comparison hand over a single pasteable Colab cell and local private inputs. Leave execution, listening and runtime management to the creator. Match the supplied clip against Voice Studio's saved clip hash and confirmed words. Keep references and transcripts outside public GitHub. Compare transcript conditioning with independent delivery controls on the same passage. Use the episode production record for the key. Await listening results before choosing Ming or VoxCPM2.

Creator chose 06 Story. Use the full original narrator_v2 WAV with Ming Tiny basic, seed 1234, medium speed, pitch and volume, normalization off. Preserve the pinned runtime in clones/run.sh and use clones/story06_cell.py for the existing environment. Keep the edited performance as a listening target. Retime each new reading by ear. A fixed seed cannot guarantee identical delivery across texts. Compare timing separately from intonation. Listen for a change in meaning when the same name returns. Check the longest clause for rushing before changing pitch or reference length. Keep timing edits separate from original renders.

For a fresh L4 use clones/story06_fresh.py with the original narrator_v2 ZIP or WAV. The shorter story06_cell.py assumes an existing Ming installation. Review the opening and return together before committing to the remaining sections.

For 06 Story continuity checks listen across both scenes. Measure combined words per elapsed minute using edited WAV durations. Verify suspected extra sounds in short excerpts before editing. The Inana story06/edit.py timing map applies only to its two original files. Preserve raw audio privately and keep the review MP3 separate from production WAVs.

### Final narrator and script handoff

The creator finalized narrator_v2 in the 06 Story treatment. Use the original private reference and pinned settings above. Do not substitute a processed performance as the model input. Reuse approved performances with matching transcripts. Save a segment map with one-based paragraph ranges, content hashes, duration and reuse status. Check that the joined segments reproduce the entire spoken script. Keep production directions separate. When text changes, review affected segments and update all later start times. A versioned listening copy can differ in timing from raw synthesis.

### Single-cell production and sound

Supply one pasteable Colab cell for the creator to run. Check the intended GPU and available resources, isolate dependencies, keep the reference private, preserve accepted takes, and verify completed segments before resuming. The Inana voice_run package checks memory, uses the full reference and generates only pending IDs. The private input ZIP must match the cell hash. A local resume only survives while runtime storage exists. A different GPU may change synthesis. Use the episode record to distinguish simulation from GPU execution.

Separate internal scenes, audio segments, visible cards and YouTube navigation. Propose cues by spoken line until narration is edited. Anchor physical effects to picture contact. Compare clean voice, physical sound and then sparse score at matched dialogue level. Mark viewed frames, heard samples, credits and editorial ideas separately. Never infer a mix from captions. See episode one's sound-plan.md for references and checks.

### Returned narration and sound review

Keep the original ZIP and digest private under episode audio/01-originals. Validate archive paths, CRC, script, take IDs, normal stops, WAV hashes and concatenated PCM. Audition every take for inserted syllables and inconsistent names. Keep approved takes intact. Edit copies under 02-dialogue with pauses placed in actual quiet intervals. Write the timed review, cue sheet and loudness measurements under 03-review. Compare the same short scene dry and with isolated effects before trying a score. Protect meaningful silence. Repeat timings after pickups and keep dialogue, ambience, effects and music separable. Publish only sanitized process text and scripts.

### Picture, voice, effects

For this channel use measured dialogue word timings to plan the picture. Keep every visual boundary on a common integer frame timeline and preserve separate silent, clean narration and effects exports. Voice Studio’s CPU alignment module worked with the English takes split below 60 seconds, 16 kHz mono FLAC, one shared wav2vec2 model and explicit /content paths. Monitor the CPU rate too. If the client disconnects, inspect the named assignment and its output folders before repeating work. Verify checksums and all words before shutdown. Keep JSON timings, validate selectable captions and correct reading-speed warnings individually.

Save restartable shots. Check actual encoded frame counts, assemble silent video, attach dialogue without re-encoding picture, then build effects to that timeline. Compare compressed video hashes across versions, decode the final export, check true peaks and review selected joins by ear. Document illustrated staging, graphic simplifications, visual continuity and remaining pickups. See the episode 01 film notes for the first implementation.

If a final AAC export is interrupted, probe the container before delivery. When both the clean video and mixed WAV are intact, remux those sources using the fast AAC coder, then repeat the stream comparison and full decode. Preserve the original edit.

### Comparative review before a second cut

Log public reach with date and distinguish a recent upload from verified trending status. Choose one comparator for story structure, one for a visual problem and one for runtime. Keep observed frames, captions, creator reports, heard sound and editorial inferences separate. Exclude stalled seeks. Record a specific decision or a reason to reject the example. Keep raw third-party material private.

Measure consecutive source artwork reuse alongside shot counts. Check important spoken actions against the visible state on the precise word and again when the story recalls it. Map revisions to contiguous frame ranges and shot IDs with picture, sound and a pass test. Prototype both ends of the same narrative connection in silence before funding full production. Test speech and music one variable at a time. The Inana episode 01 v2-plan contains the first plan and viewer, not an audience-tested result.

### Paired motion prototype

Before cutting rounded intervals, inspect both word and caption boundaries. Save half-open frame ranges and convert them directly to audio sample offsets. Preserve total duration by moving cuts into pauses. Render silent first, then attach the accepted takes. Compare earlier and revised pictures against one shared voice stream. Keep an isolated effects stem and a separate mix. Make the visible contact and the onset of the sound independently checkable in frames and seconds. Check first and last frames, paired poses, wet and dry listening, caption words, stream hashes, true peak after encoding and file integrity. State which checks were sampled. A successful decode does not establish smoothness or viewer comprehension. See stories/inana_descent/episode_01/prototype for the first worked example.

### Extending an approved animation

Inana episode 01 V2 established a preference for inked environments and moving illustrated characters. Preserve the accepted character designs and frame clock. Rebuild continuous scenes without the excerpt fades. Show the approach, contact and response on each key action. Inspect the prop silhouette on both sides of a cut. Keep illustrative source diagrams explicitly schematic.

For long local renders, use low-priority workers, short independently decodable chunks and a completion ledger. An exit of 143 can leave an MP4 with no readable index. Record completion only after the encoder closes successfully and a probe confirms the frame count. Retry unfinished ranges. Verify the exact frame timestamps after assembly and compare video stream hashes across sound passes. Check project-specific compute permission in the latest episode record. A CPU drawing pipeline may gain little from moving to a GPU. No permission transfers to a different accelerator or project.

### Revising locked illustrated cuts

For a short polish pass, branch into a sibling directory. Retain the frame clock, lossless speech and old effects. Independently copy unchanged chunks. Inspect the actual pose transform before attaching small props. Check every new camera crop at the extremes of the pose and during motion. A name card over a different person should state the relationship or action. Hold interpretation labels until the narration reveals them. Keep source diagrams schematic.

Use alignment as a search aid, then inspect sounds on both sides of a name. Borrow a clean take from the same recording, preserve neighboring consonants, crossfade inside a shared sound if possible, and audition the phrase before and after. Keep sample count fixed and record edits in code. Merge short subtitle fragments by sense. Use neighboring silence for isolated emotional lines. Verify words against alignment, extract the embedded subtitles, compare timing and text and check default disposition.

For creator-run sound trials, verify the requested runtime against model requirements, pin and hash the script, preserve prompts, settings and per-take checksums, and distinguish static checks from actual inference. Compare sparse cues against the dry cut at matched speech level. See stories/inana_descent/episode_01/v2.1 for the first implementation.

### Framing and narration pickups

Use the channel's religious framing rules in SKILL.md for every story. Audit quoted, reported and narrator speech separately. Verify the opening note on a wide shot and the next close-up with subtitles enabled. If it obscures a face, reframe the picture while retaining the original timebase.

For a locked episode, assign replacement passages by the original caption IDs, include surrounding words where needed and preserve approved source audio. Generate with the same private prompt and pinned environment. Use an isolated creator-run job with a digest-checked input, one model load, individual WAV checks, progress, resumable takes and a return archive excluding the prompt. A simulation validates orchestration only. Keep revised SRT timings provisional until the actual performance has been fitted and heard. See episode 01 v2.2.

For returned pickups compare both private copies when available. Verify every member, setting and stop report before releasing compute. Compare spoken duration with measured quiet boundaries, since a short subtitle alone may underestimate usable time. Recheck any trimmed breath and faint consonants in the compressed mix. Assert sample equality outside the edit windows and compare untouched cues individually. Inana V2.2 records the working method in audition.py, edit.py and continuity.py.

### Sound decisions after narration

The creator clarified that historical and religious framing concerns the story. Music is allowed. For this channel start with quiet original cues around selected narrative turns, leave room for silence and allow brief lifts between phrases. Compare at matched speech volume. Trace imported prototype stems before swapping effects so baked-in sounds do not play twice. Prepare alternates for the most conspicuous contacts. See episode 01 v2.3 for the proposed audition batch.

For creator-run Colab cells use a masked getpass field for gated models when requested. Never collect credentials in chat. Check access before large installs, allow cancellation and preserve verified checkpoints across retries. The V2.3 runner replaces a failed Colab Secrets lookup.

For returned sound batches, compare the received original and project copy, then verify the exact archive inventory, CRCs, per-take hashes, job metadata, native sample counts and decoded audio. Listen beyond the first hit. A single-action prompt can yield several events. Trim to the actual contact and check for full-scale samples inside the selected excerpt. When replacing procedural sounds, mute them without skipping the random draws used to synthesize later events. Compare unaffected sections against the earlier stem. Keep a speech-plus-effects mix alongside the score for level-matched review. See Inana episode 01 v2.3.

### Release review and packaging

Record separate coverage for listening, moving picture, stills, technical decode and device checks. If playback fails, contiguous timestamped audio excerpts and a contact sheet can support an editorial review. State what remains untested. Compare unfamiliar pronunciations with captions and name cards before ordering retakes. Check fast captions and overlapping opening typography at phone size. Build the thumbnail around a real early dilemma, preview it at 320 px, and let the title supply the missing question. Preserve canonical spellings in captions and place variants in metadata. Keep a release sheet with timed chapters, sources, rights and registration checks for the exact models and voice reference, disclosure settings and publication status. Keep private evidence and media out of the repository.

### Workspace housekeeping

Use zero-padded series and episode numbers under Videos, with an optional short episode title. Mirror the same path under Build. Keep research, release checks and the handoff with the episode. Keep shared tools at Build level. Never overwrite an earlier episode when starting the next one. Keep real copies of the selected MP4, SRT, thumbnail, narration, upload sheet and checksums in the episode folder. Keep art, editable scene code, clean voice, reference and settings, original sound batches and build instructions inside Build. Versioned GitHub reports document past experiments. Never make a release depend on shortcuts or a retired directory.

Before authorized cleanup, trace transitive inputs, verify source archives, sample each animation range against its original renderer, compare regenerated stems and check the final master digest. A remux may differ at container level. Compare individual stream hashes, timing and subtitle behavior. State sampling limits. Remove obsolete renders, scratch files and duplicate inputs after verification. Preserve unrelated episodes and unique source material. Record the new paths in the handoff and verify the GitHub readback.

### Mythology openings for this channel

The creator wants a quiet opening with full-screen written context. Begin with the historical disclaimer on screen immediately, keep the first three seconds silent, and use the remainder of the first ten seconds to establish the title and a person’s task. Keep names and caption overlays off these cards. Narration starts with the story. Check readability at phone size, confirm digital silence, and update chapters, caption files, embedded subtitles and review timestamps together. Label any working timeline that still uses the earlier story clock.

### Following a dream and its interpretation

Keep the same silhouette, gesture, location and sound when a symbol returns. Show its literal use first. Separate a document diagram from a facsimile, label the diagram and identify the witness. Assign each person an unmistakable visual cue and a short role at first mention. Check for lookalikes across distant scenes as well as adjacent shots. Review a frame from every planned shot, then inspect movement at entry, maximum extension and release. Disable the base arms wherever an animated gesture replaces them.

For slow voice jobs, keep a numbered manifest. Run CPU word alignment on completed clips while the GPU continues. Transfer complete pairs only, compare remote SHA-256 and audio format, and retain individual logs. A lost control connection can coexist with a healthy worker. Check the existing job and its artifacts before starting anything else. Preserve the approved generation settings. Edit spacing at measured quiet boundaries. Generate shot timing, subtitles, mix cues and chapters from the same revised word clock. Separate alignment coverage from listening coverage in handoffs.
