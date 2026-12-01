# TTS QC methods for a VoxCPM2 narration studio (research, 2026-11-30)

Labels: VERIFIED = primary page/paper read by me. REPORTED = search snippet or secondary. UNVERIFIED = my estimate. Nothing was installed or run; nothing here is measured on your T4 (rule 5). Per rule 15, treat this as leads.

## Findings

**F1. No tool has direct evidence for "one robotic word inside a clean sentence".** I found no paper or repo that measures this for any detector in the shortlist. The closest evidence is below. Your pace/pitch check missing it is consistent with this (it is utterance-level). (VERIFIED absence of evidence in my search; "not found" otherwise.)

**F2. Utterance-level MOS predictors are weak on local glitches.** Odyssey 2026 (Paderborn): a baseline frame-level MOS model scored intersection-AUC 0.01 on synthetic partial degradations (NISQA-based) and 0.52 after training with local pseudo-labels; they note MOS predictors only get utterance targets at scale. Code at github.com/fgnt/local_sqa and github.com/fgnt/frame-level-mos (licence not checked). VERIFIED (paper read): https://www.isca-archive.org/odyssey_2026/kuhlmann26_odyssey.pdf (June 2026). Interspeech 2025 ChunkMOS paper says local distortion also shifts the mean score (REPORTED, snippet only): https://www.isca-archive.org/interspeech_2025/kuhlmann25_interspeech.pdf. Implication: UTMOS/UTMOSv2/DNSMOS scored per whole paragraph will not reliably catch one bad word; per-word-window scoring is untested for TTS (not found).

**F3. Forced-alignment hallucination detection: high recall, ~50% precision.** AlignDPO (ConnexAI, Sep 2026): detector = forced alignment over Parakeet-CTC-1.1B emissions; on a 160-utterance human-validated set ~95% recall at ~49% precision (inter-annotator kappa 0.78); over-flags rare words. Their training pipeline also uses a wav2vec2-CTC aligner score = mean word posterior plus a "stretch ratio" (fraction of phones lasting at least 2x mean phone duration, flags stalling). It targets skips/repeats/fabrications, not timbre glitches. VERIFIED (PDF read): https://arxiv.org/pdf/2609.12855. Also reports pMOS from WhiSQA (MIT repo, see F8) as a utterance-level metric.

**F4. Duration-only hallucination heuristic.** Qwen3-TTS study (Oct 2026): flag a clip if duration/words > 1 s or duration/reference-duration > 1.5; on 100+100 audited clips it missed 3 of 57 hallucinations (recall 94.7%, F1 68.8%; flagged rates overestimate true rate). Cheap, free, utterance-level. VERIFIED (PDF read): https://arxiv.org/pdf/2610.23678. Same paper: speaker-embedding similarity did not track human realism (rho -0.70 vs fooling rate across systems), and DNSMOS background and SQUIM SI-SDR tracked recording conditions, not clone quality. These are system-level results on a different task, so they do not settle per-word use.

**F5. ASR checks inherit ASR error; use several recognizer families.** "Verifier's Floor" (Oct 2026, ICASSP 2027 submission): the evaluation recognizer misses 33-67% of very rare words even on human speech; checking each word with two more recognizer families cut apparent TTS error 2-3x (very rare LibriSpeech words 10-13% -> 3-5%); about half of remaining adjudicated errors may be spelling variants; a listening test is still needed. VERIFIED (abstract read): https://arxiv.org/abs/2610.31470. Names (your "Emperor Wu") are the hardest class. Whisper word `probability` is a usable but noisy flag; high probability does not prove correct pronunciation (REPORTED, snippet of https://aclanthology.org/2026.nlp4call-1.8.pdf, learner speech not TTS). Whisper word timings are approximate (REPORTED, https://github.com/linto-ai/whisper-timestamped).

**F6. The only direct "localise the bad span" model is not usable yet.** Vox-Evaluator (Oct 2025): 185M encoder-decoder localising mispronunciation/omission/repetition/pause/noise spans, IoU 0.782 on its own synthetic test set (authors' numbers). Release of code/weights: not found. VERIFIED (read): https://arxiv.org/html/2510.20210v1.

**F7. Phoneme-level GOP/PER.** Segmentation-free GOP (2025) reports state of the art phoneme-level results on speechocean762 (learner speech); no code link found. VERIFIED: https://arxiv.org/abs/2507.16838. Deepgram's "PER" blog (vendor, Sep 2026) gives no PER scores for any TTS and names no recognizer; it cites ASR round-trip false-alarm rate of 21-34% (unsourced). REPORTED: https://deepgram.com/blog/per-new-standard-measuring-tts-accuracy. wav2vec2-lv-60-espeak-cv-ft outputs phoneme strings, Apache-2.0, paper 2021: https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft (VERIFIED). No source found showing it detects mispronounced TTS names; learner-speech evidence only.

**F8. Component facts (VERIFIED from repo/model pages unless noted).** UTMOSv2: MIT, Python 3.9-3.13 badge, predicts naturalness MOS (https://github.com/sarulab-speech/UTMOSv2); last commit date not shown (REPORTED ~11 months before search via ecosyste.ms). SpeechMOS (UTMOS22 strong): MIT code (https://github.com/tarepan/SpeechMOS); weights licence not found. NISQA: code MIT, weights CC BY-NC-SA 4.0 = non-commercial (https://github.com/gabrielmittag/NISQA). WhiSQA: MIT repo, mono 16 kHz, git-lfs, Whisper-small encoder features (https://github.com/leto19/WhiSQA, paper https://arxiv.org/abs/2508.02210); weights licence not found. TorchAudio SQUIM: weights CC BY 4.0, trained on DNS 2020 (https://docs.pytorch.org/audio/main/generated/torchaudio.pipelines.SQUIM_OBJECTIVE.html). DNSMOS: aimed at noise suppression; licence not found on page. ECAPA SpeechBrain: Apache-2.0, EER 0.80% VoxCeleb1-clean, no guarantee outside VoxCeleb (https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb). Resemblyzer: Apache-2.0, 256-d embedding, claims ~1000x real time on a GTX 1080 (https://github.com/resemble-ai/Resemblyzer). Allosaurus: GPL-3.0, IPA phone output (https://github.com/xinjli/allosaurus). ctc-forced-aligner: BSD-2, default MMS model CC-BY-NC 4.0 (https://github.com/MahmoudAshraf97/ctc-forced-aligner). faster-whisper: MIT, `word_timestamps=True`, Python 3.9+ (https://github.com/SYSTRAN/faster-whisper).

**F9. Compatibility conflicts to resolve.** (a) TorchAudio docs for `forced_align` say "deprecated, will be removed from 2.9 release"; a Debian 2.9.1 README lists it as removed while 2.9.0 docs still show it: conflict, check your installed version (https://docs.pytorch.org/audio/2.9.0/generated/torchaudio.functional.forced_align.html). Your CTC check and SQUIM depend on torchaudio. Fix: use ctc-forced-aligner or your own Viterbi on logits. (b) VoxCPM2 README states Python >=3.10 and <3.13 (VERIFIED, https://github.com/OpenBMB/VoxCPM), so a 3.13 environment is itself a risk for the generator, not only for QC tools. (c) VoxCPM2 README: RTF ~0.30 on RTX 4090, examples use cfg 2.0, timesteps 10, seed 42; says to retry "1~3 times" for variable modes.

**F10. Production practice.** ElevenLabs Studio: regenerate at paragraph or selected words (recommends whole phrase/sentence); Auto-Regenerate checks for mispronunciations/artefacts and retries up to 2 times at export; project pronunciation dictionaries (.PLS); human QC only in the managed service. REPORTED (search summary; help page returned 403): https://help.elevenlabs.io/hc/en-us/articles/30204568681745-What-is-Auto-Regenerate. Papercup: human reviewers on top of automation (REPORTED, https://papercup.com/blog/human-in-the-loop). Audible/ACX: unauthorised third-party TTS barred from the human-narration portal; this is REPORTED from blogs, primary policy not read. Google, Microsoft, Amazon: no published audiobook QC loop found.
- ACX numbers (VERIFIED, ACX blog dated 2015-10-22, so possibly stale; the current help page did not load): "between -23dB and -18dB RMS", "-3dB peak values", "a maximum -60dB noise floor" (https://www.acx.com/mp/blog/mastering-audiobooks-with-alex-the-audio-scientist). Use as loudness/noise gate only; it says nothing about pronunciation. Check peak/noise-floor are met after your normalisation.

**F11. Open-source pipelines.** Chatterbox-TTS-Extended (MIT): per-chunk Whisper/faster-whisper transcription vs intended text, multiple candidates per chunk, retries per candidate, seed derived per chunk/candidate/attempt, fallback to highest-similarity or longest transcript, Auto-Editor cleanup; similarity metric and default thresholds not stated on the page (https://github.com/petermg/Chatterbox-TTS-Extended). audioslop (MIT, archived): F5-TTS + Whisper QA with word timestamps; thresholds not stated (https://github.com/jamditis/audioslop). Inworld toolkit (Aug 2026): WER/CER, ECAPA similarity, NISQAv2, clipping/silence ratio, loudness, tail-click and vowel-prolongation detection, configurable pass/warn/fail, no values or licence given (https://inworld.ai/blog/introducing-inworld-tts-open-evaluation-toolkit). Thresholds across projects: not found.

## Comparison table

Speed = UNVERIFIED estimate unless noted; no T4 RTF source found (only an unnamed-GPU n=1 faster-whisper small.en ~2.5 s for a ~2 min clip, REPORTED, a forum script). "Local" = can point at a single word.

| Detector | Catches | Evidence on TTS | Licence | Local? | Est. s per audio-min (T4) | False-alarm risk |
|---|---|---|---|---|---|---|
| Duration/pace ratios (Qwen3 paper) | stall, loop, skip | F4, 94.7% recall on hallucination | n/a | no | ~0 | high precision loss (F1 68.8%) |
| ASR word diff (have) | skip, repeat, wrong word | broad | MIT | yes | 2-4 | misses understandable mispronunciation; rare names flagged wrongly (F5) |
| Whisper word probability | uncertain words | learner speech only | MIT | yes, noisy | 0 extra | medium-high |
| 2nd ASR family disagreement | ASR-error filter, wrong words | F5 | varies | yes | +2-5 on flagged only | lowers false alarms |
| CTC forced-align word score (have) | skip, stall, garble | F3: 95% recall / 49% precision | BSD/Apache (model dependent) | yes | <1 | ~50% precision |
| Per-word duration z-score from alignment | stretched or clipped words | not found for TTS; AlignDPO stretch ratio is related | n/a | yes | ~0 | medium |
| Phoneme recogniser (espeak-cv-ft) PER on words | mispronounced names | not found for TTS | Apache-2.0 | yes | 1-3 on flagged | high on rare names |
| ECAPA/Resemblyzer windowed similarity | speaker drift, timbre jump | speaker-sim weak vs human realism (F4) | Apache-2.0 | 1-2 s windows | <1 | low-medium |
| UTMOSv2/UTMOS22/WhiSQA whole-paragraph | gross badness | MOS fine at utterance level | MIT (weights unclear) | no (F2) | 1-3 | misses single words |
| Windowed MOS on 1-2 s slices | possibly local glitch | not found | as above | maybe | 3-8 | unknown |
| NISQA | quality dims | yes | weights non-commercial: avoid | no | n/a | n/a |
| SQUIM / DNSMOS | noise, reverb | recording conditions only (F4) | CC BY 4.0 / unknown | no | ~1 | not a glitch detector |
| Vox-Evaluator | span localisation | authors only | not found | yes | n/a | n/a |
| Allosaurus | phones | learner/cross-lingual | GPL-3.0 | yes | n/a | weaker than wav2vec2; licence friction |

Maintenance status (last commit in 2026): not shown on any page I read; unknown for all. Python 3.13: UTMOSv2 badge says yes; faster-whisper 3.9+; others not stated.

## Layered plan

Principle: machines rank, a human confirms. Optimise for recall of suspicious words at a fixed review budget, not for a pass/fail verdict.

**L0, text side, 0 s audio cost.** Before synthesis, list rare words, names, numbers, dates in the script (word-frequency list). Add respelling/lexicon entries for names ("Wu"). Avoid chunks under about 40 characters (merge with neighbours), since short chunks are where you heard robotic words (your observation, n small). These words go on the human list regardless of detectors.

**L1, every paragraph (about 3-6 s per audio min, UNVERIFIED).** Keep ASR diff + CTC alignment. Add only cheap derived features from what you already compute: Whisper word probability; per-word duration vs expected (z-score on duration per phoneme or per character, using alignment); duration/words and duration/reference ratios (F4); windowed ECAPA similarity to the reference clip on 2 s windows; clipping, silence, peak/RMS vs the ACX figures above. Output one risk score per word, not per paragraph.

**L2, flagged paragraphs/words only (about +5-10 s per flagged minute, UNVERIFIED).** Second recogniser from a different family (F5) on the flagged span; espeak-cv-ft phoneme string vs script phonemes (espeak-ng) for flagged words; optional windowed MOS (experimental, see test below).

**Retry ladder, automatic, max 4 tries per chunk (design proposal, not tested).** 1) new seed; 2) new seed + cfg 1.6; 3) re-split at the flagged sentence with a longer neighbouring context so no chunk is short; 4) respell the word via lexicon. Choose among candidates by lowest risk score (Chatterbox-Extended picks by transcript similarity, F11). After 4 failures, mark "needs human". Log every try so you can measure which rung works. Keep the retry count small: VoxCPM2 itself advises 1-3 tries (F9c).

**Human review UI.** One list sorted by risk, each row: word in sentence context, risk reasons (ASR miss, low prob, long duration, phoneme mismatch, name list), waveform with word boundaries from project.json, play button for word +/- 1 s, A/B buttons for the previous take and the retry, actions accept / regenerate this sentence / respell. Plus a "random 5% control sample" of unflagged words so you can see the miss rate. Target 10-20 rows per finished hour; adjust thresholds to that.

**Uncatchable by machines (UNVERIFIED conclusion from F1, F5, F6):** subtle mispronunciation of rare names the recogniser also gets wrong or "corrects" (shared error), wrong stress/prosody that is still intelligible, tone of voice mismatched to the script, correct pronunciation of the wrong homograph, and robotic quality of a single word until a local detector is validated on your voice.

## Objections to my own conclusion

1. "Add many layers" can bury you in false alarms; AlignDPO shows ~49% precision for one layer. Answer: score per word and cap the review list; measure precision in the Colab test; drop layers that add no recall. Open.
2. My top picks (word duration z, windowed ECAPA, phoneme PER) have no TTS-glitch evidence at all (F1). Answer: they are cheap hypotheses, ranked by plausibility only; the experiment below is the falsifier. Open until run.
3. Generating 2-3 candidates and choosing the best by ASR score may beat all detectors for compute and reliability, and ElevenLabs/Chatterbox-Extended do versions of it. Answer: valid; it costs 2-3x generation time (VoxCPM2 RTF ~0.3 on a 4090 per README, T4 slower, not measured), so use it only on flagged chunks. Not tested.

Also: ACX numbers are from a 2015 post; Qwen3-TTS and AlignDPO numbers are other models/preprints, not VoxCPM2.

## Open questions for you

1. How many words did you hear as robotic, and in which chunk lengths? (decides if short-chunk merging is enough)
2. Review budget: minutes of listening per finished hour of video?
3. Is the YouTube channel monetised (commercial)? It rules out NISQA weights and CC-BY-NC models by default.
4. Which Python does the Colab run? VoxCPM2 README says <3.13.
5. OK to install packages in Colab for the test (rule 8)?
6. Can you provide ~30 known-bad and ~100 known-good words, with start/end times?

## Minimal Colab experiment (outline only)

1. Input: per-paragraph WAVs + project.json word times + your marks (paragraph, word, bad/ok). Include at least the "Wu" cases.
2. For every word compute features: Whisper word probability (faster-whisper small.en or your current model); CTC word posterior; word duration z-score (duration per char/phoneme relative to all words in the project); ECAPA cosine of the 1.5 s window around the word vs the reference clip; optional 1.5 s window UTMOSv2 score; optional espeak-cv-ft phoneme mismatch on the word.
3. Per feature: AUC and "recall if I review the top 10 words per audio minute" vs the marked bad words. Compare to your current pace/pitch and ASR flag (baseline).
4. Pick the best 2-3; falsification: if none beats the baseline at top-10/min, the machine layer is weak and the plan is "name lexicon + candidate re-rolls + human pass".
5. Time each stage on the same T4 so the second-per-minute table becomes measured (n=1).

## Sources

- https://arxiv.org/pdf/2609.12855 (AlignDPO, 2026-09)
- https://arxiv.org/pdf/2610.23678 (Qwen3-TTS failure modes, 2026-10-16)
- https://arxiv.org/abs/2610.31470 (Verifier's Floor, 2026-10-22)
- https://arxiv.org/html/2510.20210v1 (Vox-Evaluator, 2025-10-23)
- https://www.isca-archive.org/odyssey_2026/kuhlmann26_odyssey.pdf (2026-06)
- https://www.isca-archive.org/interspeech_2025/kuhlmann25_interspeech.pdf (snippet only)
- https://arxiv.org/abs/2507.16838 (segmentation-free GOP); https://arxiv.org/abs/2508.02210 (WhiSQA)
- https://arxiv.org/pdf/2609.16989 (Taming Long-form TTS; PDF unreadable, only snippet-level claims, not used for numbers)
- https://github.com/sarulab-speech/UTMOSv2, https://github.com/tarepan/SpeechMOS, https://github.com/leto19/WhiSQA, https://github.com/gabrielmittag/NISQA, https://github.com/resemble-ai/Resemblyzer, https://github.com/xinjli/allosaurus, https://github.com/MahmoudAshraf97/ctc-forced-aligner, https://github.com/SYSTRAN/faster-whisper, https://github.com/OpenBMB/VoxCPM
- https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb, https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft
- https://docs.pytorch.org/audio/2.9.0/generated/torchaudio.functional.forced_align.html, https://docs.pytorch.org/audio/main/generated/torchaudio.pipelines.SQUIM_OBJECTIVE.html
- https://www.acx.com/mp/blog/mastering-audiobooks-with-alex-the-audio-scientist (2015-10-22)
- https://github.com/petermg/Chatterbox-TTS-Extended, https://github.com/jamditis/audioslop, https://inworld.ai/blog/introducing-inworld-tts-open-evaluation-toolkit, https://deepgram.com/blog/per-new-standard-measuring-tts-accuracy
- https://help.elevenlabs.io/hc/en-us/articles/30204568681745-What-is-Auto-Regenerate (not opened, 403; from search), https://papercup.com/blog/human-in-the-loop (snippet)
