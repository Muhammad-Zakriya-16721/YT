# ASR check for TTS narration: small.en vs medium.en vs alternatives
Date: 2026-11-30. VERIFIED = primary source opened this session; REPORTED = secondary; UNVERIFIED/ESTIMATE = inference. HF cards show no per-model date. Nothing measured on the user's T4/L4.

## Findings

### 1. Models, sizes, licences, accuracy
- F1 VERIFIED. OpenAI README table (github.com/openai/whisper, no date on page): small.en 244M, ~2 GB VRAM, ~4x speed; medium.en 769M, ~5 GB, ~2x; large 1550M, ~10 GB, 1x; turbo 809M, ~6 GB, ~8x (turbo has no .en). Speeds are relative to large; the README's VRAM figures are for the reference implementation (precision not stated on page), not Transformers fp16.
- F2 VERIFIED. Repos exist: `openai/whisper-small.en` and `openai/whisper-medium.en` (HF cards: Apache-2.0; page shows no date, the Whisper release collection says updated Sep 13, 2023). The GitHub repo says MIT for code and weights. Conflict: HF card Apache-2.0 vs GitHub MIT; both permissive, so not decision-relevant. `openai/whisper-large-v3-turbo` and `distil-whisper/distil-large-v3.5`: MIT (HF cards).
- F3 VERIFIED (Whisper paper, arXiv 2212.04356, 6 Dec 2022, Tables 8 and 9, which I extracted from the PDF). English WER %, LibriSpeech test-clean / test-other:
  - greedy (Table 8): small.en 3.1 / 7.4; medium.en 3.1 / 6.3; large-v2 2.7 / 5.2.
  - beam+temperature fallback (Table 9): small.en 3.2 / 6.7; medium.en 3.0 / 5.7; large-v2 2.5 / 4.9.
  So on clean read speech small.en and medium.en are within 0.2 points; the gap shows on harder audio (test-other, ~1 point; CHiME6 / CallHome-type sets in the same tables). Our TTS audio resembles test-clean, so the expected gain from medium.en is small on acoustics. This says nothing about rare names.
- F4 VERIFIED. Open ASR Leaderboard paper (arXiv 2510.06961 v3, data as of 8 Oct 2025, A100 80GB, batch 64): avg WER / RTFx: whisper-large-v3 7.44 / 145.51; distil-large-v3.5 7.21 / 202.03. Leaderboard-card figures: large-v3-turbo 7.83 avg, RTFx 200.19 (HF card, undated). Distil v3.5 card (undated; collection updated 25 Mar 2025), short-form avg: large-v3 7.14, v3.5 7.10, v3 7.41; but LS clean 2.01 (large-v3) vs 2.37 (v3.5), LS other 3.91 vs 5.04. small.en and medium.en rows on the leaderboard: NOT FOUND (the Space page did not render; paper table lists neither).
- F5. Proper names: NOT FOUND. I found no source reporting entity or rare-word error rate by Whisper size. So "which is better on names" is unanswered by literature; it must be measured (section 6).

### 2. Runtime
- F6 VERIFIED (faster-whisper README, version 1.1.0 benchmark, RTX 3070 Ti, CUDA 12.4, large-v2, fp16, beam 5, 13-min audio): openai/whisper 2m23s, Transformers SDPA 1m52s, whisper.cpp FA 1m05s, faster-whisper 1m03s (4525 MB), faster-whisper batch 8 17s. Transformers vs faster-whisper is ~1.8x. Different GPU from ours.
- F7 REPORTED (faster-whisper issue #1030, Oct 2024, 13-min audio, GPU unnamed in the first post, fp16): faster-whisper large-v3 52 s (4521 MB), distil-large-v3 26 s (2409 MB), large-v3-turbo 19 s (2537 MB); openai-whisper turbo 39 s. Turbo is a 4-decoder-layer model, so it decodes about as cheaply as small, not like medium.
- F8 NOT FOUND: any measured T4/L4 RTF for medium.en / turbo / distil with Transformers (whisper.cpp issue #89 has no T4 results; the HF L4 post of 13 May 2025 gives only a chart).
- F9 VERIFIED. faster-whisper latest on PyPI: 1.2.1, 31 Oct 2025 (requires-python >=3.9; no newer release in 13 months). Its README requires cuBLAS for CUDA 12 + cuDNN 9; "latest ctranslate2 only support CUDA 12 and cuDNN 9". ctranslate2 4.9.1 (PyPI, 22 Nov 2026): wheels for CPython 3.13 and 3.14, CUDA classifier 12.4 only. Release notes never mention CUDA 13 (v4.9.1: "Add Blackwell targets to the CUDA 12 release builds").
- F10 VERIFIED (maintainer jordimas, CTranslate2 issue #1933, open, comment 15 Nov 2026): "My goal is to keep shipping CUDA 12 and let users build CUDA 13 from source." REPORTED in the same thread: workaround = pip `nvidia-cublas-cu12` (+ cudnn cu12) on LD_LIBRARY_PATH alongside a CUDA 13 stack.  Consequence for us: with torch 2.14.1+cu130, faster-whisper is an install-and-hope path needing cu12 libraries next to cu130; UNVERIFIED on Colab. Torch cu130 itself supports T4 (sm_75, Turing) per PyTorch forum statements (REPORTED); CUDA 13 drops architectures below sm_75 only.
- F11 VERIFIED (Transformers whisper docs, main): `generate` takes `condition_on_prev_tokens`, `temperature` (tuple), `compression_ratio_threshold`, `logprob_threshold`, `no_speech_threshold`, `return_segments`, `return_token_timestamps`, `return_dict_in_generate`; these thresholds are "only relevant for long-form" (audio >30 s). For a paragraph over 30 s through the pipeline with chunk_length_s=30, the chunk path is a different algorithm (the card says sequential long-form is up to 0.5% WER better).
- F12 VERIFIED. HF cards (small.en, medium.en, turbo) warn of hallucination and repetition. arXiv 2501.11378 (20 Jan 2025, large-v3): ~40% of non-speech clips produced text; silence/noise and clips near 1 s or 30 s hallucinate most; Silero VAD cut hallucination and WER. For TTS audio the risk is leading/trailing silence and long pauses between sentences; trim or VAD-segment them.

### 3. How TTS work measures intelligibility
- F14 VERIFIED. Seed-TTS-eval (github.com/BytedanceSpeech/seed-tts-eval, undated): English WER uses Whisper-large-v3, Chinese Paraformer-zh; no thresholds; normalisation not described on the page. F5-TTS eval (github.com/SWivid/F5-TTS, src/f5_tts/eval): English uses faster-whisper large-v3 (Systran/faster-whisper-large-v3); normalisation not described. CosyVoice 2 (arXiv 2412.10117, Dec 2024) and CV3-Eval: Whisper-large-v3 for English, Paraformer for Chinese (REPORTED via search snippets, not read in full).
- Implication: large-v3 is the de facto research reference for English TTS WER. No published per-paragraph threshold found; papers rank systems on corpora. A small.en gate is weaker than the reference, so its misses on hard names (wrong word) are ASR errors, not TTS errors; it is fine as a screen for skips and hallucinations if flagged items are then listened to.

### 4. Normalisation
- F15 VERIFIED (whisper/normalizers/english.py). EnglishTextNormalizer: lowercase; drops bracketed text and fillers (um, uh, hmm...); expands titles and contractions (`mr` -> "mister"); EnglishNumberNormalizer turns spoken numbers into digits ("twenty six" -> 26, "nineteen fifty three" -> 1953, "twenty third" -> 23rd); British -> American spelling via english.json. "b c e" is left as three tokens; "twenty-six" with a hyphen is not parsed by the number step (what basic.py does to the hyphen first was not read: UNVERIFIED).
- Pitfalls for us: (a) ASR may emit "BCE" or "B.C.E." which normalise to `bce` vs script `b c e`; (b) ASR may write "1453" while the script says "fourteen fifty three": normaliser maps both to digits only if both sides pass through it identically; (c) diacritics are stripped by the normaliser (Nāgārjuna -> nagarjuna), good for matching ; (d) name variants (Ferghana/Fergana) need fuzzy matching.
- Our approach (expand script numbers to words; compare word lists; soft = spelling variants) is sound if ASR output is also mapped to the same form. Use Whisper's normaliser on both sides (it also removes the number mismatch from the ASR side, which our expand-script approach cannot). Add a character-level similarity (e.g. ratio >= ~0.8, our choice, not sourced) for soft name matches and a merged-token check ("b c e" vs "bce").

### 5. Difficulty signals for two tiers
- F16. Signals available without extra models: (i) script-side, free and deterministic: proper-noun count, number count, rare-token flags (a lexicon of the names you already know); (ii) small-model-side: count of hard diffs after normalisation; (iii) Whisper's own confidence: avg_logprob, compression ratio, no_speech_prob. REPORTED (arXiv 2606.23060 states these three are Whisper's internal heuristics). In Transformers they are reachable via `generate(..., return_dict_in_generate=True, output_scores=True)` / `return_segments` for long-form; the doc page I read has no occurrence of the strings avg_logprob or no_speech_prob (0 matches), so the exact field names in v5 are NOT VERIFIED; test before relying on them. Word-level confidence is not a pipeline output; `return_timestamps="word"` gives times only.
- F17. Escalation is a published idea: "Big model only for hard audios" (arXiv 2309.12712) routes tiny vs small using a decider (encoder features, or logits-based confidence with a validation-tuned threshold). I found no study of small->large Whisper cascades with a paragraph-level gate for TTS. Escalation by "hard diff count > 0" is straightforward and needs no confidence plumbing.

## Table (times are ESTIMATES unless stated; 10 min audio, 25 paragraphs, batch 1)
Basis: F6 Transformers large-v2 fp16 on 3070 Ti ~7x real time (780 s/112 s); scaled by OpenAI relative speeds (F1: medium ~2x, small ~4x large); T4 assumed ~0.5-0.7x of a 3070 Ti, L4 ~0.8-1.0x (UNVERIFIED assumption). Model load time (~5-30 s from cache) excluded.

| Config | Weights fp16 | Est. VRAM (ESTIMATE) | Est. check time T4 | Est. check time L4 | Accuracy evidence |
|---|---|---|---|---|---|
| small.en (current) | ~0.5 GB | 1-2 GB | 15-40 s | 10-30 s | LS other 6.7-7.4 (F3) |
| medium.en all | ~1.5 GB | 3-4 GB | 40-120 s | 30-90 s | LS other 5.7-6.3; clean same as small.en |
| Option 1 (small + medium on ~20-30% flagged) | both ~2 GB | 3-4 GB | 25-70 s | 20-50 s | = medium on flagged only |
| large-v3-turbo (Transformers, language="en") | ~1.6 GB | 3-4 GB | 20-60 s (ESTIMATE; F7 says decode is cheap) | 15-45 s | avg 7.83 vs large-v3 7.44 (F4) |
| faster-whisper medium/turbo | ~1-1.5 GB | 2-3 GB | ~1.8x faster than Transformers (F6, other GPU) | same | blocked by CUDA 13 (F10) |
| large-v3 (Transformers) | ~3 GB | 5-7 GB | 90-250 s | 60-180 s | reference standard (F14) |

Memory next to VoxCPM2 (user states 6-10 GB; UNVERIFIED by me): 10 GB + 4 GB = 14 GB on a 15 GB T4 leaves no margin. Check runs after generation anyway, so unload TTS first (`del model; gc.collect(); torch.cuda.empty_cache()`), then load ASR. Both fit on a 24 GB L4.

## Verdict
1. The whole-script cost is small in every case (under ~2-4 minutes even for medium.en on a T4, by estimate). Option 1's complexity (flagging logic, two models, two code paths) saves under ~1 minute; it is not worth building. Prefer Option 2-style single-model check.
2. Which single model is a measurement question, not settled by sources: on clean speech small.en ~ medium.en (F3). Test three candidates via the existing Transformers pipeline (no new install): small.en, medium.en, large-v3-turbo (set language="en", task="transcribe"; it is multilingual so a wrong language guess is its main risk). Default pick if the test shows no difference: medium.en (English-only, known to the user, 769M, cheap). Do not adopt faster-whisper on Colab now (CUDA 13 unsupported upstream, F10).
3. Escalation, if wanted, should be keyed on "small.en reports >=1 hard diff" (re-check only those with the larger model), which reduces false alarms caused by small.en's own name errors without any confidence plumbing.
4. FALSIFIER: if medium.en (or turbo) does not reduce hard diffs on known-good audio by a meaningful share versus small.en, or does not catch injected faults small.en misses, keep small.en. Cheapest test below.

## Benchmark outline (run in Colab on audio already generated; code not written here)
- Inputs: ~25 existing WAVs + scripts. Set A = correct script. Set B = same audio with a corrupted script: per paragraph, one name swapped for a near-sound name, one word deleted, one number changed (known ground truth of 50-75 injected faults).
- Models: small.en, medium.en, large-v3-turbo, optionally large-v3 as the reference. Same pipeline settings (fp16, greedy, same chunking, same normaliser on both sides, same trimming/VAD of long silence).
- Time per model: after a warm-up on one paragraph, wrap each paragraph in `torch.cuda.synchronize()` timers; report total seconds, RTF = compute s / audio s, and `torch.cuda.max_memory_allocated()` after the run; record GPU name (T4 vs L4) and loading time separately. Repeat 2-3 times; report median.
- Accuracy on Set A: hard-diff count per paragraph and per model; list the diffs that differ between models; a human listens to those diff words in the audio (ground truth) and labels each as TTS error or ASR error. Report false-alarm count per model and the number of true TTS errors found.
- Detection on Set B: recall of injected faults per model; plus compare against large-v3 as an arbiter.
- Decision rule (ours, adjust): choose the cheapest model whose recall on Set B is within 1 fault of the best and whose false alarms on Set A are no more than the best + 2.

## Three objections to this conclusion
1. "Your times are estimates, not measured." True; they extrapolate a different GPU and relative speeds. Open; the benchmark resolves it.
2. "medium.en may not fix names; the real issue may be the script-side normaliser, not model size." Likely partly true: F3 shows no clean-speech gain and there is no entity-level source (F5). Open until the test lists which diffs are ASR vs TTS errors.
3. "Research uses large-v3; your gate is below the standard." True (F14). Papers do not gate single paragraphs ; large-v3 is the arbiter in the test.

## Open questions for the user
- What fraction of current small.en alarms were ASR mistakes on names vs real TTS faults? (The most decisive number.)
- Typical paragraph length (seconds)? Above 30 s changes the Transformers code path (F11).

## Sources
- github.com/openai/whisper (undated); huggingface.co/openai/whisper-small.en, whisper-medium.en, whisper-large-v3-turbo; huggingface.co/distil-whisper/distil-large-v3.5
- arxiv.org/abs/2212.04356 (6 Dec 2022; tables from PDF); arxiv.org/html/2510.06961v3 (Open ASR Leaderboard, data as of 8 Oct 2025); huggingface.co/blog/open-asr-leaderboard (21 Nov 2025); huggingface.co/blog/fast-whisper-endpoints (13 May 2025)
- github.com/SYSTRAN/faster-whisper (README); pypi.org/project/faster-whisper (1.2.1, 31 Oct 2025); github.com/SYSTRAN/faster-whisper/issues/1030 (Oct 2024)
- pypi.org/project/ctranslate2 (4.9.1, 22 Nov 2026); github.com/OpenNMT/CTranslate2/releases; github.com/OpenNMT/CTranslate2/issues/1933 (open; Nov 2026)
- huggingface.co/docs/transformers/main/en/model_doc/whisper
- arxiv.org/html/2501.11378v1 (20 Jan 2025); github.com/openai/whisper/discussions/679; arxiv.org/pdf/2606.23060; arxiv.org/pdf/2309.12712
- github.com/BytedanceSpeech/seed-tts-eval; github.com/SWivid/F5-TTS/tree/main/src/f5_tts/eval; arxiv.org/pdf/2412.10117; raw.githubusercontent.com/FunAudioLLM/CV3-Eval/main/readme.md
- raw.githubusercontent.com/openai/whisper/main/whisper/normalizers/english.py
- deepgram.com/blog/whisper-v3-results
