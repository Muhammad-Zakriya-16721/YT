# Alignment and subtitles research (2026-11-29)

Labels per WORKING_RULES. All pages fetched 2026-11-29 through a summarising fetch tool (small model), so exact numbers are "primary source read via summariser"; re-check anything you will hard-code. Nothing was run on the T4.

## Findings

### 1. Aligners

**F1. CTC aligners start words late. VERIFIED (primary, preprint) + VERIFIED (torchaudio docs).**
- torchaudio tutorial says CTC models "tend to spike for an occurrence of a label, but the spike does not last for the duration of the label"; blank is used both as separator and as silence, so some blank frames go to words and some do not. https://docs.pytorch.org/audio/stable/tutorials/ctc_forced_alignment_api_tutorial.html (page marked "old version", read 2026-11-29)
- Label-priors paper (Huang et al., arXiv 2406.02560v2, 2024): standard CTC phoneme onset error 51 ms vs offset 39 ms. Cause given: blank is the most frequent symbol, so paths favour blanks and tokens fire as late single-frame spikes. Buckeye word boundary error 58 ms standard vs 43 ms with priors. Authors say the recipe and pretrained model are released in TorchAudio (which bundle: not found). https://arxiv.org/html/2406.02560v2
- "Where Words Begin and End" (Zolkepli, arXiv 2610.17782v2, 2026-10-19; single-author preprint, not peer reviewed). Clean TIMIT test, 1,344 utterances, signed bias vs human (positive = late), start/end: MFA english_us_arpa -3/+2 ms (MAE 19.1); MMS via ctc-forced-aligner with star at edges only +10/+10 (MAE 29.2); MMS via torchaudio procedure +40/-18 (37.5); ctc-forced-aligner default +34/-22 (46.8); WhisperX +60/+1 (46.9). Paper says MFA is most precise and CTC aligners "consistently start words late". Constant-shift correction was not tested; it says bias "is the one error a later stage can remove". wav2vec2-base-960h was not evaluated (closest: MMS-300M). https://arxiv.org/abs/2610.17782 and https://arxiv.org/html/2610.17782v2 (only first 100k of 132k chars read)

**F2. Our +0.11 s start lateness is in the expected direction but larger than published numbers. Mixed.**
- Published start bias for CTC on TIMIT: +34 to +60 ms (VERIFIED above). Ours: +110 ms vs Whisper, stdev 80 ms, n=82, on one T4 audio (MEASURED, n=1 audio). Different model (base-960h char CTC, 20 ms frames), different speech (TTS), and a different reference (Whisper, not human). So "known artifact" = yes in direction; the size is not established.
- Ends: ours -0.04 s vs Whisper. Published CTC end bias is -22 to +10 ms. Consistent.

**F3. A fixed start shift is a legitimate first-order fix, not the best one. UNVERIFIED (my inference from F1).**
Only systematic bias is removable by a constant; the stdev of 0.08 s is not. Paper statement above supports "bias can be removed later". Better options: MFA (bias -3 ms) or label-prior-trained CTC.

**F4. Tool survey.**

| Tool | Method | License | Status / notes | Label |
|---|---|---|---|---|
| torchaudio forced_align / MMS_FA | CTC Viterbi, `<star>` token for missing text | BSD (not re-checked); MMS_FA weights licence not found | Tutorial says torchaudio entered maintenance phase in 2.9; tutorial's old APIs removed in 2.9 (docs page, undated). Whether `forced_align` itself survives 2.9: not found | VERIFIED |
| ctc-forced-aligner | CTC, HF models (wav2vec2/HuBERT/MMS), claims "at least 5x less memory" than torchaudio | Code BSD-2; default model CC-BY-NC 4.0 | 86 commits, 13 open issues; no release or commit dates visible. https://github.com/MahmoudAshraf97/ctc-forced-aligner | VERIFIED |
| WhisperX | wav2vec2 phoneme CTC after Whisper | BSD-2 | Active (2026 mention, 572 commits, 181 open issues). Tokens outside the aligner dictionary (README examples "2014.", "£13.60.") get no timing. https://github.com/m-bain/whisperX | VERIFIED |
| stable-ts | Whisper attention/token probs; `align()` for known text | MIT | **Archived 2026-05-30, development paused.** https://github.com/jianfch/stable-ts | VERIFIED |
| whisper-timestamped | Whisper cross-attention + DTW | AGPL-3.0 (dtw-python GPL v3) | Self-described experimental; no benchmarks; dates not found. https://github.com/linto-ai/whisper-timestamped | VERIFIED |
| Montreal Forced Aligner | Kaldi-style GMM/HMM, phone level | MIT | 906 commits, MFA 3.x, 2026 Interspeech reference; conda install; model licence not found. https://github.com/MontrealCorpusTools/Montreal-Forced-Aligner | VERIFIED |
| NeMo Forced Aligner | CTC ASR models, token/word/segment times | not found | Examples reference NeMo v1.20.0. https://github.com/NVIDIA/NeMo/blob/main/tools/nemo_forced_aligner/README.md | VERIFIED |
| aeneas | MFCC + DTW against eSpeak synthesis | AGPL-3.0 | v1.7.3 dated 2017-03-15; own README says word level may be inferior to ASR-based aligners. https://github.com/readbeyond/aeneas | VERIFIED |
| Gentle | Kaldi | MIT | Last commit date not found | VERIFIED |

- Speed on T4 for any of these: **not found**. WhisperX claims 70x realtime for large-v2 batched transcription (hardware not stated); that is not alignment speed. Alignment of one narration is a few seconds of work either way; speed is not the deciding factor.
- Qwen3-ForcedAligner appears in the TIMIT table with bias -4/-2 ms, MAE 30.1 ms. Not in your list; licence, size and maintenance not checked. REPORTED (one preprint).
- "Most accurate on clean speech": MFA, per the single TIMIT table (MAE 19 ms vs 29-47 ms for CTC). Read speech with human labels, not TTS. REPORTED-grade for our case (n=1 preprint, different audio type).

### 2. Subtitles

**F5. Netflix English style guide. VERIFIED (primary, via summariser).**
- 42 characters per line, max 2 lines, up to 20 cps adult / 17 cps children. Break after punctuation, before conjunctions/prepositions; keep articles with nouns, first name with last name, aux verb with verb; bottom-heavy pyramid; avoid one- or two-word top lines. https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977-English-Timed-Text-Style-Guide (change log latest 2025-12-19)
- Minimum duration 5/6 s per event (20 frames at 24 fps); maximum 7 s. https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617-Timed-Text-Style-Guide-General-Requirements (change log latest 2022-10-07, possibly stale)
- Timing guidelines (updated 2025-07-04): min gap 2 frames; in-time on first frame of audio or within 1-2 frames; out-time ideally 12 frames (0.5 s) after audio ends if no subtitle follows; min duration 20 frames reserved for 1-2 word subtitles. https://partnerhelp.netflixstudios.com/hc/en-us/articles/360051554394-Timed-Text-Style-Guide-Subtitle-Timing-Guidelines
- Conflict inside Netflix pages: min duration 5/6 s (general) vs "20 frames (about 4/5 s)" (timing). Both quoted as fetched.

**F6. YouTube. VERIFIED.**
- Upload via Studio with timing, or without timing (auto-sync from transcript; not recommended for videos over 1 hour or poor audio). https://support.google.com/youtube/answer/2734796
- Supported: SRT and SBV only basic and plain UTF-8, no style; WebVTT supports positioning; TTML/DFXP partial; SCC preferred for broadcast. https://support.google.com/youtube/answer/2734698
- File size/length limits, characters per line and cps limits: **not found** on those pages. YouTube has no cps rule that I found; Netflix numbers are the common reference, not a YouTube requirement.
- Auto captions are generated only in the video's default language and published automatically if available. How an uploaded track replaces or sits beside the auto track: **not found**.

**F7. Accessibility. VERIFIED (WCAG 2.2 SC 1.2.2, Level A).** Open (burned-in) captions satisfy it (technique G93) but cannot be turned off; closed captions via a separate track are the toggleable form. Captions should also carry speaker IDs and meaningful non-speech sound. https://www.w3.org/WAI/WCAG22/Understanding/captions-prerecorded.html

### 3. Whisper check

**F8. VRAM/speed, A100 relative to large, from OpenAI README. VERIFIED.** small.en ~2 GB, ~4x; medium.en ~5 GB, ~2x; turbo ~6 GB, ~8x; large ~10 GB, 1x. All fit a 16 GB T4 for inference (T4 timing not found). https://github.com/openai/whisper
- Turbo: 809M params, decoder cut 32 to 4 layers, "minor quality degradation", MIT; warns outputs "may include texts that are not actually spoken". https://huggingface.co/openai/whisper-large-v3-turbo
- distil-large-v3: 6.3x latency vs large-v3 (1.0x), short-form WER 9.7 vs 8.4, long-form 10.8 vs 11.0; distil-small.en WER 12.1 short-form. English only, MIT. https://github.com/huggingface/distil-whisper
- No source found that ranks these on TTS-verification specifically. For clean synthetic speech a bigger model mostly reduces false "mispronounced" flags on rare names; unmeasured.

**F9. Silence hallucination. REPORTED.** Mitigations in forums/guides: VAD filter (faster-whisper default off), condition_on_previous_text off, hallucination_silence_threshold (needs word timestamps). Paper arXiv 2501.11378 covers non-speech-induced hallucination (abstract-level only). No measurement of effect on word timing found. whisper-timestamped README also warns of hallucination on silence without VAD. TTS has little silence, so trim lead/trail silence before checking.

**F10. Normalisation. VERIFIED.** Whisper's `EnglishTextNormalizer` converts spelled numbers to digits ("twenty six" -> 26), expands Mr/Dr/St, maps British to American spelling, expands contractions, strips fillers. https://github.com/openai/whisper/blob/main/whisper/normalizers/english.py. Behaviour on "four seventy six" and on "B C E" vs "BCE": not checked.

### 4. Number/era reading
Not researched (num2words, NeMo text processing not opened). Per your note textprep.py handles it; no ideas sourced. UNVERIFIED.

## Conflicts with our plan
1. Our shift 0.2 s exceeds the measured 0.11 s vs Whisper; and Whisper is not ground truth. The extra 0.09 s is a taste choice (MEASURED value + USER decision).
2. Netflix in-time is "first frame of audio, within 1-2 frames". A 0.2 s early start breaks it for sidecar subtitles. Fine for word-highlight captions if intended; not Netflix-compliant.
3. Shifting starts only can overlap the previous word's end, giving negative gap and flicker. Netflix requires 2-frame minimum gap between subtitle events.
4. Using Whisper as the timing reference inherits its own bias; stable-ts-style token-probability and cross-attention times have no published start-bias numbers in what I read (not found).
5. wav2vec2-base-960h needs 16 kHz input (VERIFIED, HF card); our audio is 48 kHz, so resampling is assumed to already happen. MMS_FA/ctc-forced-aligner default model is non-commercial (CC-BY-NC); base-960h is Apache-2.0 (VERIFIED).

## Ranked recommendations
1. Keep the CTC aligner; make the shift data-driven: measure start bias against an independent reference (energy onset), set sub_shift = measured bias, and clamp start >= previous end + small gap. Falsified if the energy-onset test shows bias near 0 (then Whisper was early, not us). Cost: one cell.
2. Separate two knobs: `bias_correction` (measured, ~0.1) and `lead` (user taste, up to 0.1) so the 0.2 is explicit. Falsified by nothing; it is a design choice.
3. Try the half-blank-padding idea (ctc-forced-aligner pads each word start with half the preceding blank, per the preprint's description) as a replacement for a constant. Falsified if its start stdev is not below 0.08 s against the onset reference.
4. Only if 1-3 leave stdev above ~0.05 s: evaluate MFA (bias -3 ms on TIMIT). Needs conda install; ask first.
5. Whisper check: keep small.en for now; run medium.en only on words flagged. Pass both sides through Whisper's normalizer; trim silence; set condition_on_previous_text=False.
6. Subtitles: ship SRT/VTT sidecar (toggleable, accessible, WCAG-valid) at 42 chars x 2 lines, <=20 cps, 0.83 to 7 s; use burned-in word highlights as a style layer only, accepting duplicate text if viewers turn CC on.

## Objections
1. "The Whisper reference may itself be early; our CTC may be fine." Open. The test below uses a non-Whisper reference.
2. "TIMIT numbers do not transfer to TTS plus base-960h." Valid; published bias is 34-60 ms and ours 110 ms, so something else (model choice, 20 ms frame quantisation plus our post-processing) may add. Open.
3. "The preprint is single-author and unreviewed." Valid; but the direction is corroborated by torchaudio docs and the peer-reviewed-venue label-priors paper (onset error > offset error). Magnitude remains REPORTED.

## Open questions for the user
- Are these subtitles for sidecar upload, burned-in highlight, or both? (decides whether Netflix in-time rule matters)
- Is the 0.2 s lead a taste choice for highlight captions only, or also for the SRT?
- OK to install MFA via conda on Colab if recommendation 4 is needed?
- Is the audio's silence/pause structure from the TTS available (word gaps >150 ms) for the test?

## Cheapest falsifying test (Colab cell, not run)
```python
# inputs: wav (48k mono np array), words=[(w,start,end)] from our aligner
import numpy as np
sr=48000; hop=int(0.005*sr)
rms=np.sqrt(np.convolve(wav**2,np.ones(hop)/hop,'same'))[::hop]   # 5 ms RMS
thr=max(rms.max()*0.05, 3*np.percentile(rms,10))
def onset(t_guess, win=0.4):      # first frame >thr within +-win of our start
    i0=int(max(0,t_guess-win)/0.005); i1=int((t_guess+win)/0.005)
    idx=np.where(rms[i0:i1]>thr)[0]; return (i0+idx[0])*0.005 if len(idx) else np.nan
# only words that follow a pause >=150 ms (clean onsets)
starts=[b[1] for a,b in zip(words,words[1:]) if b[1]-a[2]>=0.15]
d=np.array([s-onset(s) for s in starts])
print(np.nanmedian(d), np.nanstd(d), len(d))   # +ve = ours late
```
Decision: median 0.08-0.14 s late means the bias is real and `sub_shift` = that median. Median under 0.04 s means our CTC is fine and Whisper's starts were early; lower the shift. Also sweep the half-blank padding variant and compare stdev.

## Sources
- https://docs.pytorch.org/audio/stable/tutorials/ctc_forced_alignment_api_tutorial.html
- https://arxiv.org/html/2406.02560v2
- https://arxiv.org/abs/2610.17782 ; https://arxiv.org/html/2610.17782v2
- https://github.com/MahmoudAshraf97/ctc-forced-aligner
- https://github.com/m-bain/whisperX
- https://github.com/jianfch/stable-ts
- https://github.com/linto-ai/whisper-timestamped
- https://github.com/MontrealCorpusTools/Montreal-Forced-Aligner
- https://github.com/NVIDIA/NeMo/blob/main/tools/nemo_forced_aligner/README.md
- https://github.com/readbeyond/aeneas ; https://github.com/lowerquality/gentle
- https://huggingface.co/facebook/wav2vec2-base-960h
- https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977-English-Timed-Text-Style-Guide
- https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617-Timed-Text-Style-Guide-General-Requirements
- https://partnerhelp.netflixstudios.com/hc/en-us/articles/360051554394-Timed-Text-Style-Guide-Subtitle-Timing-Guidelines
- https://support.google.com/youtube/answer/2734796 ; https://support.google.com/youtube/answer/2734698
- https://www.w3.org/WAI/WCAG22/Understanding/captions-prerecorded.html
- https://github.com/openai/whisper ; https://github.com/openai/whisper/blob/main/whisper/normalizers/english.py
- https://huggingface.co/openai/whisper-large-v3-turbo ; https://github.com/huggingface/distil-whisper
- Search-result leads (REPORTED, not opened): https://arxiv.org/pdf/2501.11378 ; https://github.com/openai/whisper/discussions/679
