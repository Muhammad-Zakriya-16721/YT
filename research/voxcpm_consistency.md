# VoxCPM2 chunk-to-chunk consistency (research, 2026-11-29)

Labels: VERIFIED = official source/docs/release/repo code. REPORTED = issue/forum comment (a710128 is labelled "Contributor" on GitHub, not maintainer; I treat their replies as the closest thing to official, still REPORTED unless in code/docs). n=1 = your T4 numbers.

## Findings

### 1. How the three inputs interact (source: src/voxcpm/model/voxcpm2.py @main, fetched 2026-11-29)
- F1 VERIFIED: build_prompt_cache encodes reference_wav_path (right-padded) into `ref_audio_feat` and prompt_wav_path (left-padded) into `audio_feat` + `prompt_text`. Modes: reference only / continuation (prompt only) / ref_continuation (both).
- F2 VERIFIED: sequence is rebuilt from scratch every call. ref_continuation = `[ref prefix (special tokens 103/104 + ref latents) | prompt_text+target_text tokens + audio-start token | prompt audio latents]`. Generation continues after the prompt audio. The prompt audio is NOT cached across calls and is NOT updated with generated audio; each call re-reads the same file.
- F4 VERIFIED (code), cost UNVERIFIED: each call prefills ref 22 s + prompt 22 s + text; no per-call timing found, measure on T4.
- F5 VERIFIED: no text chunking inside the library; the whole text goes to the tokenizer. Only length controls: `max_len`, and a retry-derived cap `min(6*target_tokens+10, max_len)`.
- F6 VERIFIED: retry_badcase triggers only if generated latent frames >= target_text_tokens * ratio_threshold (default 6.0), max 3 tries, seed +1 per retry in main; returns the LAST attempt even if still flagged. It detects runaway/too-long output only. It does not detect skipped words, pace drift, or timbre drift. Disabled in streaming.
- F7 VERIFIED: defaults cfg 2.0, steps 10, normalize/denoise False, retry 3x ratio 6.0; max_len 4096 in core.py vs 2000 in voxcpm2.py docstring (conflict, unresolved).
- F9 VERIFIED: v2.0.1 (2026-04-08) removed auto-trim of reference audio (releases page).
- F8 VERIFIED: README says for best similarity pass the same clip to both reference_wav_path and prompt_wav_path with exact transcript (github.com/OpenBMB/VoxCPM, README, fetched 2026-11-29).

### 2. Versions
- F10 VERIFIED: latest PyPI/GitHub release is 2.0.3, 2026-05-11 (pypi.org/project/voxcpm; releases page). Nothing newer found as of 2026-11-29 (PyPI page could be cached; not independently confirmed).
- F12 VERIFIED: the `seed` argument is NOT in tag 2.0.3 (raw core.py at tag 2.0.3: no seed). It was merged to main 2026-06-29 (PR #327 "feat-add-seed", commits list). README on main shows seed=42. So with pip 2.0.3 any "seed" you vary must be a torch/np seed you set yourself, and last_successful_seed does not exist. If your notebook passes seed= to generate(), it would go into **kwargs and fail or be ignored; check.
- F13 VERIFIED: PR #313 (generate_long_form, splits text, reuses first generated segment as fixed prompt when no reference) is OPEN/unmerged; reviewer requested changes 2026-06-24 (splitter breaks English text; defaults 90/55/120 inconsistent; seed prompt re-sent each segment). github.com/OpenBMB/VoxCPM/pull/313.
- F14 VERIFIED: issue #302 (long-form drift, voice-anchor patch) open, no maintainer comment, fix only in a fork (github.com/OpenBMB/VoxCPM/issues/302, fetched 2026-11-29).
- Conclusion: no upstream fix for long-form consistency exists in a release. Install from main only gives seed; do not install without asking you.

### 3. Community and issue evidence
Official docs (usage guide, voxcpm.readthedocs.io/en/latest/usage_guide.html, undated, fetched 2026-11-29):
- F15 VERIFIED: long text can cause "gradual speed-up or buzzing", OOM, never stopping; fix: split into shorter segments and concatenate. No chars/seconds number given.
- F16 VERIFIED: cfg range 1.0-3.0, default 2.0; if long-form is noisy/buzzy lower to 1.5-1.6. Steps default 10, range 4-30.
- F17 VERIFIED: reference clip 5-30 s; for consistent voice reuse the same reference; for production consistency consider LoRA. denoise can alter voice, leave off for clean clips. normalize expands numbers/dates; abbreviations not covered; model/product names may need manual preprocessing.

Contributor statements (REPORTED):
- a710128 on #281 (2026-04-27): splitting is "the recommended way" for long text; for consistency: longer reference, Hi-Fi cloning mode, or LoRA with ~10+ min of audio.
- a710128 on #234 (2026-04-10): >100 Chinese chars with reference degrades into howling; split into sentences, cfg ~1.5, cleaner reference.
- a710128 on #244 (date 2026): hypothesis that the model learned to stop around 30 s total (prompt audio + generated audio) because of Whisper-based annotation. Hypothesis, no fix shipped. HIGHLY relevant to your 22 s prompt (see Conflicts).

User reports (REPORTED):
- #302: drift late in a long single call; chunk-boundary "re-entry" energy jump; seed choice changes severity (pacificcoasthellway-ux, 2026-05-24/25). PR #313 author: last seconds of some chunks still drift even with fixed first-segment prompt.
- #234: pitch variation in the reference raises howl probability; flat reference works (cheng358, 2026-05-22).
- #272: chirp/click at segment starts in ultimate-cloning; 0.5-1.0 s trailing silence on the reference helped several users, one found padding worse; clips 6-20 s inconsistent (2026-04 to 2026-09).
- #231: slight voice variation across texts even with same prompt, cfg 3 (2026-04-10).
- Third-party app (Hangry Labs, affiliated commenter on #234, 2026-10-10): split at a sentence end after ~50 words, same reference+seed per segment. UNVERIFIED.
- Chaining previous generated chunk as prompt: no benchmark or maintainer statement found. Mechanism-based risk only (UNVERIFIED): #302 title itself says conditioning can become "self-generated latent conditioning" in a single long call; chaining would do that explicitly across calls. No drift-accumulation data found.

## Conflicts with our plan
- C1: Our "different seeds per chunk" test relied on a seed that pip 2.0.3 does not expose natively (F12). Confirm how seeds were set; if via torch.manual_seed before generate(), retry_badcase's seed+1 does not apply in 2.0.3 and runs are only reproducible if the RNG state is reset right before each call.
- C2: Docs say reference_wav_path alone is the documented consistency route; prompt-continuation is the Hi-Fi mode and carries a documented drift report (#302) and a ~30 s total-duration stop hypothesis (#244). A 22 s prompt leaves ~8 s of "budget" under that hypothesis; your 25 s merged chunk worked, so the hypothesis is not confirmed for you (n=1).
- C3: Larger chunks gave your best numbers (merged), but docs/issues say longer text -> speed-up/buzz. Direction of risk is opposite to your n=1 result. Both can be true: merged chunks lower the number of boundaries.
- C4: retry_badcase is not a QC for our actual failure modes (F6).
- C5: Prompt clip is 22 s with unknown tail. v2.0.1 removed auto-trim (F9); #272/#244 say a clip that does not end cleanly causes distortion.

## Ranked recommendations (each with falsifier)
1. Keep prompt-continuation (same clip as prompt+reference, exact transcript, same file every call; never chain). Reason: your listening + metrics favour it; chaining has no evidence and a plausible accumulation risk.
   Falsify: generate 8 consecutive chunks (a) fixed prompt vs (b) chained previous chunk; compare speaker-embedding similarity to the reference per chunk index. If (b) is not worse by chunk 8, chaining is fine and gets continuity gains.
2. Chunk cap: 2 sentences, target 300-400 chars (~20-25 s audio), always cut at sentence ends, hard cap 450 chars. Basis: only your n=1 plus F15/#234 (>100 CJK chars bad, not directly comparable to English). Not found: any official English number.
   Falsify: 12 chunks each at ~200, ~370, ~550 chars; pick the largest size where QC fail rate (rec 4) stays <=1/12 and pace spread <=8%.
3. cfg 2.0 default, 1.6 for any chunk that fails QC (retry ladder). Basis: docs (F16) and your data (cfg1.6 had lower pace spread, higher pitch spread; n=1).
   Falsify: A/B cfg 1.6/1.8/2.0 on the same 12 chunks, blind listening plus QC metrics.
4. Steps: stay at 10; test 16 only on QC-failed chunks (no consistency evidence found). Falsify: same chunk 10 vs 16 steps x5 seeds, compare spread and time.
5. Seed policy: one fixed base seed per project, reset RNG before every chunk; on QC fail retry with seed+1, +2, +3 (mirrors upstream retry). Basis: #281 user script and third-party app; effect on consistency is REPORTED, your own same-seed test gave worse pace spread (24.5%), so a fixed seed is not shown to help.
   Falsify: 6 chunks x {fixed seed, per-chunk random seed} in prompt-continuation mode; compare pace/pitch/embedding spread. Keep whichever is lower; if equal, use random + log seeds.
6. Prepare the reference clip: ensure it ends cleanly (end at a sentence boundary, 0.5 s trailing silence), transcript exact, no pitch swings, keep denoise False, normalise level. Basis: #244/#272/#234 (REPORTED).
   Falsify: generate the same 4 chunks with original vs trimmed/padded clip; count start-of-chunk clicks (energy in first 150 ms) and speaker similarity.
7. QC + retry (new, since F6 shows built-in retry is insufficient). Per chunk, after generation:
   a. ASR round trip (faster-whisper or equivalent; check license/ask before installing): word error vs the spoken-form text (normalise numbers first); fail if WER > ~10% or any missing/extra word run >= 2 words. Threshold is my proposal, UNVERIFIED.
   b. Duration: spoken words/sec within +/-15% of the reference's measured words/sec (spoken-word units, rule 14); also fail if duration > 1.5x expected.
   c. Speaker similarity: embedding cosine vs reference clip (ECAPA or similar); fail if below the lowest value seen on your approved takes minus margin; calibrate on the 2 conditions you liked.
   d. Artifacts: first-150 ms and last-150 ms RMS/clipping check; trailing silence <= 1 s; no sustained >3 dB loudness rise within the chunk (howl/buzz proxy).
   e. Retry ladder: seed+1, seed+2 at cfg 2.0 -> cfg 1.6 -> split chunk in two. Max 5 attempts, then flag for human.
   Falsify: inject known failures (truncate audio, speed up 20%, swap in other voice) and confirm each metric flags them; and run on all your listened-good takes to confirm false-positive rate < 10%.
9. LoRA on your voice (see below) only if 1-7 leave unacceptable spread.

## 5. Features probably unused
- LoRA fine-tune (Apache-2.0; code + weights Apache-2.0 per README and arXiv 2606.06928). Docs: single speaker 5-50 clips of 3-30 s, ~1000 steps, r=32; VoxCPM2 LoRA needs ~20 GB VRAM at batch 16 / 8192 tokens (usage docs, voxcpm.readthedocs.io finetuning page) -> does not fit a 15 GB T4 as configured; lower batch might fit, UNVERIFIED. Not found: any T4 LoRA run. Feasible on a larger GPU rented separately; the adapter then loads on T4 inference (`lora_weights_path`). Contributor recommendation of ~10+ min audio (#281); you have 22 s -> far too little, you would need to record more.
- normalize=True: use for digits/dates; check name/abbreviation handling manually (F17). Our lesson (rule 14) says spoken-form conversion should be done by us (explicit text rewrite) rather than trust the normalizer; test both.
- T4 precision: model card lists bf16 and ~8 GB VRAM; T4 has no native bf16. I found no T4-specific report. Not found, so check what dtype your notebook actually runs and whether fp16/fp32 changes quality (possible cause of artifacts, UNVERIFIED).

## Three objections to my own conclusion
1. n=1, 4 paragraphs: spreads of 4-13% may be noise. Answer: open; rec 2/3/5 tests use 12 chunks and repeated seeds.
2. "Never chain" rests on mechanism, not data; chaining may improve continuity and the HackWare snippet uses it. Answer: open; test in rec 1.
3. ~30 s total limit hypothesis (#244) vs your 22 s prompt + 25 s output working. Answer: the hypothesis may be wrong or soft; if long chunks later truncate, shorten the prompt clip to ~10-12 s (but #231/#281 say longer clips are more stable: tension, test it).

## Open questions for the user
- How exactly were seeds set in the notebook (pip 2.0.3 has no seed arg)? Which dtype does it run?
- OK to install faster-whisper and a speaker-embedding model (needed for QC)? Ask first per rules.
- Does the 22 s clip end cleanly at a sentence end, and does it contain pitch swings?
- Are you willing to record 10+ min for a LoRA, and to rent a >=24 GB GPU once?
- Target narration language(s) and chars per video (English only?).

## Sources (all fetched 2026-11-29)
- github.com/OpenBMB/VoxCPM (README, news dated 2026.04), /releases, /commits/main, raw core.py (main), raw voxcpm2.py (main), raw core.py tag 2.0.3
- github.com/OpenBMB/VoxCPM/pull/313; issues 302, 281, 272, 244, 234, 231, 297, 357; (titles only: 394, 465)
- pypi.org/project/voxcpm (2.0.3, 2026-05-11)
- voxcpm.readthedocs.io/en/latest/usage_guide.html; .../faq.html; .../finetuning/finetune.html
- arxiv.org/abs/2606.06928 (2026-06-05); huggingface.co/openbmb/VoxCPM2/discussions/17
- miloserdov.org/?p=8626 (403, search snippet only)
