# TTS alternatives to VoxCPM2 for long-form narration (researched 2026-11-29)

Labels: VERIFIED = primary page (repo/model card/license text) read today. REPORTED = secondary. UNVERIFIED = other. Nothing here was run or downloaded. Web fetches were summarised by a fetch tool, so exact wording of licenses should be re-read before money depends on it.

## Findings

### VoxCPM2 (current choice)
- VERIFIED: Apache-2.0, "free for commercial use", 2B, ~8 GB VRAM, RTF ~0.30 on RTX 4090 (0.13 with Nano-vLLM). Max sequence 8192 tokens. Card says "very long or highly expressive inputs can cause occasional instability" and says AI content should be labeled and impersonation is forbidden. https://huggingface.co/openbmb/VoxCPM2 (card undated)
- VERIFIED: Official guide: long text gives speed-up/buzzing/OOM/never-ending output; fix is split into segments and concatenate; reuse the same reference audio every time; lower `cfg_value` to 1.5-1.6 if buzzy; LoRA fine-tuning for "production-grade consistency"; `prompt_wav_path`+`prompt_text` = continuation-style cloning. https://voxcpm.readthedocs.io/en/latest/usage_guide.html (undated)
- REPORTED: arXiv 2609.16989 "Taming Long-form TTS": VoxCPM2 failures common at 1000-1300 words input, more beyond; Qwen3-TTS-0.6B worst-of-10 WER 5.4% (<500 words) to 35.2% (>1500 words). Their fix (LACI) is inference-only, code NOT yet released. https://huggingface.co/papers/2609.16989.md (date not on page). Note: this is about one giant input, not sentence-chunking, which is what we do.
- REPORTED: HF Open TTS Leaderboard (launched 2026-09-30): VoxCPM2 has the highest speaker similarity (75.19) of 7 ranked models in the 9-language cloning view, #5 on WER, Apache-2.0. https://www.creativeainews.com/articles/open-tts-leaderboard-license-cpu-test-2026/ (secondary; I could not open the live board).
- Measured by us (n=1, from your brief, not re-measured): ~2 s generation per 1 s audio at 10 steps on T4. That is RTF ~2, about 7x slower than the 4090 claim. A 10 min video = ~20 min GPU.

### Other models
- Qwen3-TTS (0.6B/1.7B Base clone): VERIFIED Apache-2.0, released 2026-01-22; cloning needs ref audio + transcript (x_vector_only_mode drops transcript, may lower quality); no length limit stated; examples use bf16; FlashAttention 2 only fp16/bf16 and "compatible hardware". https://github.com/QwenLM/Qwen3-TTS , https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base . REPORTED: English cloning WER 1.81 / SIM 69.33 (below VoxCPM2 on SIM). Same degradation-with-length paper as above. T4 behaviour (fp16 stability, speed): not found.
- MOSS-TTS family (OpenMOSS): VERIFIED Apache-2.0; v1.5 8B (2026-05-26), Local-Transformer-v1.5 4B (2026-06-18), Local 1.7B, Nano ~0.1B; claims "stable long-form over tens of minutes" but no numbers on the page; llama.cpp path says 8B fits in 8 GB. https://github.com/OpenMOSS/MOSS-TTS . REPORTED (DEV blog): best cloning in family. No T4 speed found. Newest candidate and worth one listening test.
- IndexTTS-2.5 (2026-08-10) / IndexTTS-2 (2025-09-08): VERIFIED custom "bilibili Model Use License": royalty-free limited license; separate written license only if >100M MAU or >RMB 1B revenue; may not use it to improve other AI models; indemnity clause. So commercial use at our scale is allowed per the text. RTF 0.21-0.33 on 4090, fp16/bf16. Duration control "not yet enabled" in IndexTTS-2. No long-text handling described (benchmarks 7-200 chars). https://github.com/index-tts/index-tts , LICENSE raw file.
- Fish Audio: VERIFIED Drama 3 (35B-A3B, newest) and S2-Pro (4B). Code+weights under Fish Audio Community License v1.0: commercial use free while annual revenue < USD 500,000 (output-only voiceovers exempt from the third-party test), no hosted TTS service, no training other models, "Built with Fish Audio" on distribution; S2-Pro weights stay under a separate Research License (so commercial use needs a written agreement). https://github.com/fishaudio/fish-speech (+LICENSE). REPORTED (Artificial Analysis): Drama 3 ranks #1 open weights, Elo 1280. https://artificialanalysis.ai/text-to-speech/leaderboard/selected-voice/open-weights . Drama 3 at 35B will not fit a T4 (UNVERIFIED inference from parameter count). S2-Pro RTF 0.195 on H200 only.
- Chatterbox: VERIFIED retired. README: "As of August 2026, Chatterbox is retired research and is no longer maintained." MIT, still downloadable; Turbo 350M, Multilingual V3 500M; Perth watermark in every output. https://github.com/resemble-ai/chatterbox . Low-risk to use as is, but no fixes will come.
- F5-TTS: VERIFIED code MIT, pretrained weights CC-BY-NC (Emilia data). Not usable for a monetized channel. Last dated news 2025-03-12 (stale). https://github.com/SWivid/F5-TTS
- Higgs Audio v3 (4B): VERIFIED "Research and Non-Commercial License"; production/revenue use needs separate license. REPORTED: a "Creator Use Grant" allows monetized creator content with credit; not read by me. https://github.com/boson-ai/higgs-audio , creativeainews link above.
- OmniVoice: REPORTED weights CC-BY-NC. Not usable. (creativeainews link)
- CosyVoice (Fun-CosyVoice3-0.5B-2512, Dec 2025): VERIFIED Apache-2.0; streaming-oriented, no long-form guidance, no VRAM/RTF stated. https://github.com/FunAudioLLM/CosyVoice
- Dia: VERIFIED Apache-2.0, ~4.4 GB bf16/fp16 on 4090; dialogue model; inputs >~20 s of audio sound "unnaturally fast"; 2-person team; Dia2 announced 11/19 (year not on page). Poor fit for narration. https://github.com/nari-labs/dia
- Kokoro-82M: REPORTED Apache-2.0, no cloning, last commit Aug 2025 (AssemblyAI table, a vendor). Elo 1061 on AA open-weights list. Fine as a fallback fixed-voice narrator only. https://www.assemblyai.com/blog/free-open-source-text-to-speech
- Sesame CSM-1B: REPORTED Apache-2.0, last commit May 2025, gated. Orpheus: license conflict (Apache vs Llama-based terms); not verified. XTTS-v2: model card says CPML, text not on page; Elo 918 (Nov 2023). Stale; skip. Orpheus/CSM/XTTS not read at primary source.
- Not found: any independent head-to-head of long-form (10 min) consistency between VoxCPM2, Qwen3-TTS, IndexTTS-2.5, MOSS. Leaderboards score short utterances (WER/SIM), not pace drift. VoxCPM2 absent from the first 20 rows of the AA open-weights page I could read (page truncated; unclear).

## Table (T4 16 GB column = my estimate unless noted)

| Model | Commercial (YouTube) | T4 fit | Cloning evidence | Long-form evidence | Maintained |
|---|---|---|---|---|---|
| VoxCPM2 | Yes, Apache-2.0 (V) | Fits; RTF ~2 (measured n=1) | Top SIM on HF board (R) | Official: chunk it; drift (V) | 2026 (V) |
| Qwen3-TTS 1.7B | Yes, Apache-2.0 (V) | Likely; fp16 untested | SIM 69 EN (R) | Degrades with length (R paper) | Jan 2026 (V) |
| MOSS-TTS-Local 1.7B/4B | Yes, Apache-2.0 (V) | Likely; untested | Claimed (R) | Claimed tens of min, no numbers (V claim) | Jun 2026 (V) |
| IndexTTS-2.5 | Yes below huge thresholds (V) | Likely, fp16 | Not scored in my sources | Not described | Aug 2026 (V) |
| Fish S2-Pro (4B) | Needs written license for weights (V) | Unknown | Ranked high (R) | "Chunked generation" (V) | Mar 2026 |
| Fish Drama 3 | <$500k revenue (V) | No, 35B | #1 AA (R) | Claims long speech (V) | Oct 2026 |
| Chatterbox | Yes, MIT (V) | Yes | Older, Elo 1023 | No info | Retired Aug 2026 (V) |
| F5-TTS / OmniVoice / Higgs v3 | No (NC) | - | - | - | - |
| Kokoro | Yes, no cloning | Easy | none | segment by segment | stale |

## Recommendation
Stay with VoxCPM2 as the main narrator and fix consistency in the pipeline, not by switching. Reasons: only Apache-2.0 model with top reported similarity, already measured on your T4, and every candidate that is as permissive (Qwen3-TTS, MOSS) is either reported weaker on similarity or has no long-form numbers. Switching buys nothing proven. Run one cheap blind test of Qwen3-TTS-1.7B-Base and MOSS-TTS-Local-v1.5 as challengers; adopt only if they win on consistency, not just timbre.

Pipeline (REPORTED/VERIFIED sources above): sentence or ~200-400 character chunks (Deepgram advice, REPORTED); same reference clip + exact transcript every call (VERIFIED, VoxCPM guide); prompt-continuation from the previous chunk's tail (paper arXiv 2410.00767, REPORTED, https://arxiv.org/html/2410.00767v1); cfg 1.5-1.6; `retry_badcase=True`; then measure pace per chunk in SPOKEN words (rule 14) and regenerate outliers rather than time-stretching; optional LoRA on your voice (guide says this is the production route; untested by us).

Falsifier: if on 20 chunks of one script VoxCPM2 + continuation has equal or lower pace variance (words/sec std) and equal or fewer retake-worthy chunks than the challenger, keep it. If a challenger wins blind ratings on >=14/20 pairs with lower pace variance, switch or mix per chapter.

### Cheapest listening test (Colab T4 cell outline, not run)
1. One 90-second history paragraph (about 20 sentences) and your 10-20 s clip with exact transcript.
2. For each model M in [VoxCPM2+continuation, Qwen3-TTS-1.7B-Base fp16, MOSS-TTS-Local-1.7B]: loop sentences, `generate()` with the same ref, save wav per sentence, record time.
3. Per sentence: spoken-word count (expand digits first) / duration = pace; print std per model; flag ASR (faster-whisper tiny, only if you accept installing it) WER > 10%.
4. Concatenate with 30-50 ms crossfade, loudnorm to -14 LUFS (ffmpeg `loudnorm=I=-14:TP=-1`), name files A/B/C shuffled; listen blind. Ask first before installing anything (rule 8). Record fp16 NaN/garbage as a fail for Qwen3 (T4 has no bf16).

## Loudness and ethics
- Loudness: REPORTED -14 LUFS integrated, true peak <= -1 dBTP; louder is turned down, quiet is not raised. https://youlean.co/?p=30813 , https://www.sweetwater.com/insync/how-to-master-audio-for-youtube/ . No narration-specific or YouTube-official source found; treat -14 as a common default, not a rule. Crossfade length and pace normalisation: not found in any source (my 30-50 ms is UNVERIFIED).
- YouTube: VERIFIED help page lists "Cloning one's own voice to create voice overs or dubs" as minor, no disclosure needed; disclosure is needed for realistic content that makes a real person appear to say something they did not. https://support.google.com/youtube/answer/14328491 (no date on page). Cloning your own voice for your own narration therefore needs no label under that page, but narration that reads like quotes from real historical people should not imply real recordings. Check the Studio altered-content question each upload.
- Model terms: VoxCPM2 card forbids impersonation/fraud/disinformation and asks that AI content be clearly labeled (VERIFIED). Labeling is a request, not a YouTube requirement for self-cloning; adding a description line is cheap compliance. Fish license adds consent and watermark-removal rules; Chatterbox embeds a Perth watermark (VERIFIED). Voice consent: you are the speaker, so fine. Don't let collaborators' clips into the pipeline without written consent.
- I am not a lawyer; local publicity/voice rights not researched.

## Objections to my conclusion
1. "Qwen3-TTS/MOSS may be more stable and I have no data." True; no independent long-form head-to-head exists in what I found. Hence the 3-way blind test, not a switch.
2. "RTF 2 on T4 may be the bottleneck; a faster model avoids retakes." Open. Retake cost doubles GPU time; IndexTTS-2.5 (RTF 0.2 on 4090) was not tested on T4. Fewer steps (4-10) on VoxCPM2 is the cheap lever.
3. "Leaderboards are short-utterance (WER/SIM) and secondary; my VoxCPM2 'best similarity' is from one blog." Yes, REPORTED only; AA's open-weights list did not show VoxCPM2 in rows I could read. Similarity is not narration naturalness.
Additional: arXiv drift finding concerns long single inputs; sentence chunking avoids most of it but loses cross-sentence prosody, which is the drift you see.

## Open questions for the user
- Do you want to accept a Fish or Higgs written license/creator grant for possibly better quality, or stay Apache/MIT only?
- Is installing faster-whisper (or other packages) on Colab for the WER check acceptable?
- Is one voice for all channels, or do you need emotional range per scene?
- Willing to LoRA-fine-tune VoxCPM2 on your own recordings (needs ~how much clean audio: not found)?

## Sources
https://huggingface.co/openbmb/VoxCPM2 ; https://voxcpm.readthedocs.io/en/latest/usage_guide.html ; https://huggingface.co/papers/2609.16989.md ; https://www.creativeainews.com/articles/open-tts-leaderboard-license-cpu-test-2026/ ; https://artificialanalysis.ai/text-to-speech/leaderboard/selected-voice/open-weights ; https://github.com/QwenLM/Qwen3-TTS ; https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base ; https://github.com/OpenMOSS/MOSS-TTS ; https://github.com/index-tts/index-tts ; https://github.com/fishaudio/fish-speech ; https://github.com/resemble-ai/chatterbox ; https://github.com/SWivid/F5-TTS ; https://github.com/boson-ai/higgs-audio ; https://github.com/FunAudioLLM/CosyVoice ; https://github.com/nari-labs/dia ; https://www.assemblyai.com/blog/free-open-source-text-to-speech ; https://support.google.com/youtube/answer/14328491 ; https://youlean.co/?p=30813 ; https://www.sweetwater.com/insync/how-to-master-audio-for-youtube/ ; https://arxiv.org/html/2410.00767v1 ; https://developers.deepgram.com/docs/tts-text-chunking
